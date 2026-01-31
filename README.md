# PersonalizedHazardPrep (NiceGUI survey)

Python/NiceGUI survey used in a master thesis at TU Darmstadt to study how different personalization levels affect perceived usefulness and actionability of natural-hazard preparation guidance.

## Overview
- FastAPI/NiceGUI app with pages for consent → prestudy (demographics/risk awareness) → personalized info task (levels 1–3) → poststudy ratings → feedback.
- LLM backends: local Ollama (default, `LLM_INFERENCE=ukp`) or OpenAI-compatible API (e.g., `kisski`).
- Geocoding: Photon (default) or Geoapify proxy endpoints served by the app.
- SQLite persistence for participants, sessions, answers, generated hazard info, and feedback with street anonymization before storage.

## Prerequisites
- Python managed via `uv` (recommended) or system Python 3.10+.
- SQLite client (`sqlite3`) for inspecting the DB.
- If using OpenAI/Geoapify, network access and API keys.
- If using Photon, access to the Photon instance

## Quickstart
1) Install uv (optional but easiest)
```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```
2) Install deps and activate venv
```sh
uv sync
source .venv/bin/activate
```
3) Configure environment
```sh
cp .env.example .env
# fill in LLM_MODEL and any API keys
```
4) Run
```sh
python run_app.py --no-reload
```

### Minimal test
- Start the app, open `/start-local`, complete consent and prestudy.
- App auto-routes you to the assigned personalization level (1–3). Enter address data and continue to `/results` to stream LLM output.
- Proceed to `/poststudy` and `/debrief` to ensure answer saving works.
- Results can be looked up using `sqlite3 survey.db`

## Environment variables (.env)
See `.env.example` for a full list. Key ones:
- `LLM_MODEL` (required) – Ollama model name (e.g., `llama3`) or OpenAI model id.
- `LLM_INFERENCE` – `ukp` (Ollama) or `openai` (default: ukp).
- `OPENAI_API_KEY` / `OPENAI_BASE_URL` – required if `LLM_INFERENCE=openai`.
- `GEOCODER` – `photon` (default) or `geoapify`; set `GEOAPIFY_API_KEY` if geoapify.
- `PHOTON_BASE_URL` – Photon instance base URL.
- `DATABASE_PATH` – SQLite file path (default `survey.db`).
- `REQUIRED_PARAMS`, `STUDY_ID`, `COMPLETION_CODE` – ID plumbing and completion code shown on the thanks page.
- `ONE_LEVEL` – set `True` to always use the combined level4 flow.

## Data & schema
- Schema lives in `survey/db.py` (`participants`, `sessions`, `answers`, `hazard_info`, `feedback`).
- On startup, the DB is created if missing. Provide a `seeds/participants.csv` (pid,level) if you need predefined participants; otherwise, `/start-local` creates one ad hoc.
- Street strings are stripped from prompts/responses before storing (`survey/address_anonymizer.py`).

## Personalization levels (participant-level assignment)
- Level 1: Single address → state-of-the art hazard guidance.
- Level 2: Primary + optional addresses with seasonal notes and comparisons.
- Level 3: Weekly schedule + transport/dependents/medication profile → schedule-aware guidance.

## Geocoding widgets
- Photon (default): `survey/widgets/photon_autocomplete.py` and `photon_week_calendar.py`.
- Geoapify: switch `GEOCODER=geoapify` to use `survey/widgets/geoapify_autocomplete.py` and `week_calendar.py`; requires `GEOAPIFY_API_KEY`.

## LLM backends
- Ollama: set `LLM_INFERENCE=ukp`, `LLM_MODEL=<model>`; default host is `http://10.167.31.201:11434` (change in `survey/pages/results.py` if needed).
- OpenAI-compatible: set `LLM_INFERENCE=openai`, `LLM_MODEL`, `OPENAI_API_KEY`, and optionally `OPENAI_BASE_URL`.

## Manual QA checklist
- Address entry validates required fields; optional addresses can be empty but must be complete if filled (level 2/3).
- Schedule view (level 3) collects at least one entry; form enforces progress gating.
- LLM output streams and buttons (copy/download/continue) enable on completion; data stored anonymized.
- Poststudy answers saved; feedback recorded; completion code shown.

## Privacy considerations
- Raw addresses stay in browser storage; saved prompts/responses are anonymized.
- `/start-local` is for local testing; production uses Prolific/Testable params (`REQUIRED_PARAMS`).
- Example URL for production uses: `http://localhost:8080/testable?STUDY_ID=STUDY_ID&participant=M123456`
