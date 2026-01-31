# pages/debrief.py
from nicegui import app, ui

from survey import theme
import survey.config as config
from survey.db import get_db, check_user
from survey.ui_helpers import progress_reroute, validate_user

PAGE_PROGRESS = 6


def create() -> None:
    @ui.page("/thanks")
    def debrief_page() -> None:

        # check valid user
        validate_user(app)
        pid = app.storage.browser["PID"]

        with get_db(config.DATABASE_PATH) as db:
            check_user(db, pid)

        # check user progress and reroute
        progress, _ = progress_reroute(pid, PAGE_PROGRESS)
        if progress != PAGE_PROGRESS:
            return

        with theme.frame():
            ui.markdown("# Thank You!")
            ui.markdown(
                "Thanks for completing the survey. You can close this tab or window!"
            )
            ui.markdown(f"This is your completion code: **{config.COMPLETION_CODE}**")
