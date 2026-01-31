# pages/debrief.py
from nicegui import app, ui

from survey import theme
from survey.db import get_db, save_feedback, check_user
import survey.config as config
from survey.ui_helpers import progress_reroute, validate_user

PAGE_PROGRESS = 5


def create() -> None:
    @ui.page("/debrief")
    def debrief_page() -> None:
        feedback_enabled = getattr(config, "FEEDBACK_ENABLED", True)

        # check valid user
        validate_user(app)
        pid = app.storage.browser["PID"]
        session_id = app.storage.browser["SESSION_ID"]

        with get_db(config.DATABASE_PATH) as db:
            check_user(db, pid)

        # check user progress and reroute
        progress, _ = progress_reroute(pid, PAGE_PROGRESS)
        if progress != PAGE_PROGRESS:
            return

        with theme.frame():
            ui.markdown("# Feedback")

            if feedback_enabled:
                ui.label(
                    "Please share your feedback and experience with the tool. In particular, tell us what you liked or disliked. Did you encounter any bugs? Was anything confusing or hard to understand?"
                ).classes("text-sm text-gray-600")
                ta = (
                    ui.textarea(
                        label="Tell us what worked, what was confusing, and any bugs you saw...",
                        placeholder="Your feedback…",
                    )
                    .props("autogrow outlined")
                    .classes("w-full")
                )
                status = ui.label().classes("text-sm mt-1")

                def submit_feedback() -> None:
                    text = (ta.value or "").strip()
                    if not text:
                        status.set_text("Please enter some feedback before submitting.")
                        return
                    # Store feedback; ok if session/pid are None
                    with get_db(config.DATABASE_PATH) as conn:
                        save_feedback(conn, session_id, text)
                    ta.disable()
                    submit_btn.disable()
                    status.set_text(
                        "Thanks! Your feedback has been recorded. You can close the tab or window now!"
                    )
                    with get_db(config.DATABASE_PATH) as conn:
                        conn.execute(
                            "UPDATE sessions SET progress=6 WHERE session_id=?",
                            (session_id,),
                        )
                    ui.navigate.to("/thanks")

                submit_btn = (
                    ui.button(
                        "Submit feedback",
                        on_click=submit_feedback,
                    )
                    .props("color=primary unelevated")
                    .classes("mt-2")
                )

            if not feedback_enabled:

                def complete_survey() -> None:
                    with get_db(config.DATABASE_PATH) as conn:
                        conn.execute(
                            "UPDATE sessions SET progress=6 WHERE session_id=?",
                            (session_id,),
                        )
                    ui.navigate.to("/prolific-complete")

                ui.button(
                    "Return to Prolific",
                    on_click=complete_survey,
                ).props(
                    "color=primary"
                ).classes("mt-4")
