from __future__ import annotations

import sqlite3
from pathlib import Path
from survey.utils import now_iso
from fastapi import HTTPException

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS participants (
    pid TEXT PRIMARY KEY,
    level INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    pid TEXT NOT NULL REFERENCES participants(pid),
    study_id TEXT NOT NULL,
    consent INTEGER NOT NULL DEFAULT 0,
    progress INTEGER NOT NULL DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS answers (
    id INTEGER PRIMARY KEY,          -- answer_id, checkbox questions can have multiple answers
    session_id TEXT NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    question_id TEXT NOT NULL,
    answer_int INTEGER,              -- e.g., Likert score, yes/no, etc. (nullable)
    answer_text TEXT,                -- e.g., label or free text (nullable)
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_answers_session ON answers(session_id);
CREATE TABLE IF NOT EXISTS hazard_info (
    session_id TEXT PRIMARY KEY REFERENCES sessions(session_id) ON DELETE CASCADE,
    prompt TEXT NOT NULL,
    generated_info TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_hazard_info_session ON hazard_info(session_id);

CREATE TABLE IF NOT EXISTS feedback (
    session_id TEXT PRIMARY KEY,
    feedback   TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT
);
"""


def get_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str) -> None:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = get_db(db_path)
    with conn:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(SCHEMA_SQL)
        # seed from CSV if empty
        cur = conn.execute("SELECT COUNT(*) FROM participants")
        count = cur.fetchone()[0]
        csv_path = Path(__file__).resolve().parent.parent / "seeds" / "participants.csv"
        if count == 0 and csv_path.exists():
            import csv

            with open(csv_path, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                rows = [
                    (
                        row.get("pid", "").strip(),
                        row.get("level", "").strip(),
                    )
                    for row in reader
                ]
                rows = [r for r in rows if r[1]]
                if rows:
                    conn.executemany(
                        "INSERT OR IGNORE INTO participants(pid, level) VALUES (?, ?)",
                        rows,
                    )


def create_participant(
    conn: sqlite3.Connection, pid: str, level: int | None = None
) -> None:
    """
    Insert a new participant if not already present.
    If level is None, choose the least-used level among {1,2,3}, breaking ties randomly.
    """

    # Enforce valid manual input early (optional but handy)
    if level is not None and level not in (1, 2, 3):
        raise ValueError("level must be 1, 2, or 3")

    conn.execute("PRAGMA foreign_keys=ON")

    # Make selection + insert atomic to avoid race conditions in concurrent usage.
    # IMMEDIATE takes a RESERVED lock for writes without blocking reads unnecessarily.
    conn.execute("BEGIN IMMEDIATE")

    try:
        if level is None:
            # Count participants per level; treat missing levels as 0; break ties randomly.
            row = conn.execute(
                """
                WITH levels(level) AS (VALUES (1),(2),(3))
                SELECT l.level
                FROM levels l
                LEFT JOIN participants p ON p.level = l.level
                GROUP BY l.level
                ORDER BY COUNT(p.level) ASC, RANDOM()
                LIMIT 1
                """
            ).fetchone()
            level = row[0] if row else 1  # ultra-defensive fallback

        conn.execute(
            """
            INSERT OR IGNORE INTO participants (pid, level)
            VALUES (:pid, :level)
            """,
            {"pid": pid, "level": level},
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def check_user(db: sqlite3.Connection, pid: str) -> int:
    db.execute("PRAGMA foreign_keys=ON")
    cur = db.execute(
        "SELECT pid FROM participants WHERE pid = ?",
        (pid,),
    )
    row = cur.fetchone()
    if not row:
        raise HTTPException(403, f"Unknown participant with id {pid}")


def get_session_id(conn: sqlite3.Connection, pid: str) -> str | None:
    with conn:  # transaction
        cur = conn.execute(
            "SELECT session_id FROM sessions WHERE pid = :pid",
            {"pid": pid},
        )
        row = cur.fetchone()
        if not row:
            return None
        else:
            return row[0]


def get_expected_page(conn: sqlite3.Connection, pid: str) -> int:
    with conn:  # transaction
        cur = conn.execute(
            "SELECT progress FROM sessions WHERE pid = :pid",
            {"pid": pid},
        )
        row = cur.fetchone()
        if not row:
            return 0
        else:
            return int(row[0])


def get_expected_level(conn: sqlite3.Connection, pid: str) -> int:
    with conn:  # transaction
        cur = conn.execute(
            "SELECT level FROM participants WHERE pid = :pid",
            {"pid": pid},
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(
                403, f"get_expected_level: Unknown participant with hash {pid}"
            )
        else:
            return int(row[0])


def load_prompt(conn: sqlite3.Connection, session_id: str) -> str | None:
    cur = conn.execute(
        "SELECT prompt FROM hazard_info WHERE session_id = :session_id",
        {"session_id": session_id},
    )
    row = cur.fetchone()
    return row[0] if row and row[0] is not None else None


def save_prompt(conn: sqlite3.Connection, session_id: str, prompt: str) -> None:
    """
    Insert (first time) or overwrite the prompt for this session.
    If the prompt changes, also clear any previous generated_info.
    """
    sql = """
        INSERT INTO hazard_info (session_id, prompt, created_at)
        VALUES (:session_id, :prompt, :created_at)
        ON CONFLICT(session_id) DO UPDATE SET
            prompt = excluded.prompt,
            generated_info = ""
        WHERE prompt <> excluded.prompt
    """
    with conn:
        conn.execute(
            sql,
            {
                "session_id": session_id,
                "prompt": prompt,
                "created_at": now_iso(),
            },
        )


def save_info(conn: sqlite3.Connection, session_id: str, generated_info: str) -> None:
    sql = """
        UPDATE hazard_info
        SET generated_info = :generated_info
        WHERE session_id = :session_id
    """
    with conn:
        cur = conn.execute(
            sql, {"generated_info": generated_info, "session_id": session_id}
        )
        if cur.rowcount == 0:
            raise RuntimeError(
                f"No hazard_info row for session {session_id}; save_prompt must be called first."
            )


def save_hazard_info(
    conn: sqlite3.Connection, session_id: str, prompt: str, hazard_info: str
) -> None:
    """
    Persist answers for a session.
    rows: iterable of (question_text, answer_int, answer_text)
    """
    with conn:  # transaction
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute(
            """
            INSERT INTO hazard_info(session_id, prompt, generated_info, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(session_id) DO UPDATE SET
                prompt   = excluded.prompt,
                generated_info = excluded.generated_info,
                created_at = excluded.created_at
            """,
            (session_id, prompt, hazard_info, now_iso()),
        )


def save_answers(
    conn: sqlite3.Connection,
    session_id: str,
    rows: Iterable[Tuple[str, int, str]],
) -> None:
    """
    Persist answers for a session.
    rows: iterable of (question_text, answer_int, answer_text)
    """
    with conn:  # transaction
        conn.execute("PRAGMA foreign_keys=ON")
        for q_id, answer_int, answer_text in rows:
            conn.execute(
                """
                INSERT INTO answers(session_id, question_id, answer_int, answer_text, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (session_id, q_id, answer_int, answer_text, now_iso()),
            )


def score_of(label: str, options: list[str], high_on_left: bool = True) -> int:
    """
    Convert a chosen label into a Likert score.
    If high_on_left=True, leftmost option gets the highest score (len(options)).
    """
    i = options.index(
        label
    )  # raises if label not in options (good: signals config bug)
    return (len(options) - i) if high_on_left else (i + 1)


def save_feedback(conn: sqlite3.Connection, session_id: str, feedback: str) -> None:
    """Insert or update feedback for this session."""
    from survey.utils import now_iso

    sql = """
        INSERT INTO feedback (session_id, feedback, created_at, updated_at)
        VALUES (:sid, :feedback, :ts, :ts)
        ON CONFLICT(session_id) DO UPDATE SET
            feedback   = excluded.feedback,
            updated_at = excluded.updated_at
    """
    with conn:
        conn.execute(sql, {"sid": session_id, "feedback": feedback, "ts": now_iso()})
