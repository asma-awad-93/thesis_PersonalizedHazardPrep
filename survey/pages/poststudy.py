# survey/poststudy.py
import sqlite3
from nicegui import ui, app

from survey import theme
from survey.db import save_answers, get_db, check_user
from survey.pages.consent import PAGE_PROGRESS
from survey.ui_helpers import (
    group_card,
    scroll_to,
    progress_reroute,
    matrix_radio_group,
    validate_user,
)
import survey.config as config
from survey.questions import poststudy, q_helpers

PAGE_PROGRESS = 4


def create() -> None:
    @ui.page("/poststudy")
    def poststudy_page() -> None:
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

            # ----- Card: Perceived Usefulness -----
            with group_card("Perceived Usefulness", icon="sym_o_insights"):
                usefulness_radios, usefulness_errs = matrix_radio_group(
                    label="How would you rate the following statements:",
                    row_label="Statement",
                    ids=poststudy.usefulness_statements["ids"],
                    statements=poststudy.usefulness_statements["text"],
                    scale=poststudy.usefulness_statements["scale"],
                )

            # ----- Card: Perceived Ease of Use -----
            with group_card("Perceived Ease of Use", icon="sym_o_touch_app"):
                ease_of_use_radios, ease_of_use_errs = matrix_radio_group(
                    label="How would you rate the following statements:",
                    row_label="Statement",
                    ids=poststudy.ease_of_use_statements["ids"],
                    statements=poststudy.ease_of_use_statements["text"],
                    scale=poststudy.ease_of_use_statements["scale"],
                )

            # ----- Card: Perceived Personalization -----
            with group_card("Perceived Personalization", icon="sym_o_tune"):
                personalization_radios, personalization_errs = matrix_radio_group(
                    label="Please rate your agreement with the following statements:",
                    row_label="Statement",
                    ids=poststudy.personalization_statements["ids"],
                    statements=poststudy.personalization_statements["text"],
                    scale=poststudy.personalization_statements["scale"],
                )

            # ----- Card: Information Comprehensibility, Usefulness & Actionability -----
            with group_card(
                "Information Comprehensibility & Actionability", icon="sym_o_lightbulb"
            ):
                action_radios, action_errs = matrix_radio_group(
                    label="Please rate your agreement with the following statements:",
                    row_label="Statement",
                    ids=poststudy.action_statements["ids"],
                    statements=poststudy.action_statements["text"],
                    scale=poststudy.action_statements["scale"],
                )

            # ----- Submit (global) -----
            def on_submit():
                errors = {
                    **usefulness_errs,
                    **ease_of_use_errs,
                    **personalization_errs,
                    **action_errs,
                }
                # Front-end check: ensure all statements in all cards are answered
                all_groups = [
                    usefulness_radios,
                    ease_of_use_radios,
                    personalization_radios,
                    action_radios,
                ]
                missing = []
                for group in all_groups:
                    for stmt, radio in group.items():
                        if radio.value is None:
                            missing.append(stmt)

                if missing:
                    for qid in missing:
                        if qid in errors:
                            errors[qid].style("display:block;")
                    scroll_to(missing[0])
                    ui.notify(f"{len(missing)} items are unanswered.", type="warning")
                    return

                conn = get_db(config.DATABASE_PATH)

                session_id = app.storage.browser["SESSION_ID"]
                rows = []
                rows += q_helpers.gather(
                    usefulness_radios, poststudy.usefulness_statements["scale"], True
                )
                rows += q_helpers.gather(
                    ease_of_use_radios, poststudy.ease_of_use_statements["scale"], True
                )
                rows += q_helpers.gather(
                    personalization_radios,
                    poststudy.personalization_statements["scale"],
                    True,
                )
                rows += q_helpers.gather(
                    action_radios, poststudy.action_statements["scale"], True
                )
                try:
                    save_answers(conn, session_id, rows)
                    ui.notify("Post-study answers submitted.", type="positive")
                except sqlite3.IntegrityError:
                    ui.notify("Post-study answers already saved.", type="warning")

                with conn:
                    conn.execute(
                        "UPDATE sessions SET progress=5 WHERE session_id=?",
                        (session_id,),
                    )

                ui.navigate.to("/debrief")

            with ui.row().classes("justify-end mt-4"):
                ui.button("Submit answers", on_click=on_submit).props(
                    "color=primary unelevated"
                ).classes("px-6 py-2")


if __name__ == "__main__":
    create()
    ui.run()
