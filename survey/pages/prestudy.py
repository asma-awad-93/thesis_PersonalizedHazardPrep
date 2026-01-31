# survey/prestudy.py
from nicegui import ui, app
from fastapi import HTTPException
import sqlite3

from survey import theme
import survey.config as config
from survey.ui_helpers import (
    group_card,
    subsection,
    radio_group,
    checkbox_group,
    matrix_checkbox_group,
    matrix_radio_group,
    scroll_to,
    add_other_input,
    progress_reroute,
    validate_user,
)
from survey.db import save_answers, get_db, get_expected_level, check_user
from survey.questions import prestudy, q_helpers

PAGE_PROGRESS = 1


def create() -> None:
    @ui.page("/prestudy")
    def prestudy_page() -> None:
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

            # ===== Card: Demographic =====
            with group_card("Demographic", icon="sym_o_badge"):
                gender, gender_err = radio_group(
                    "Gender",
                    prestudy.gender["scale"],
                    qid=prestudy.gender["id"],
                    inline=True,
                )
                gender_other = ui.input("Please self-describe").bind_visibility_from(
                    gender,
                    "value",
                    backward=lambda v: v == prestudy.gender["other_label"],
                )
                gender_other_err = add_other_input(
                    gender_other, "gender_other", message="Please specify"
                )

                age, age_err = radio_group(
                    "Age",
                    prestudy.age["scale"],
                    qid=prestudy.age["id"],
                    inline=True,
                )

                education, education_err = radio_group(
                    "Education",
                    prestudy.education["scale"],
                    qid=prestudy.education["id"],
                    grid_cols=(1, 2, 3),
                )

                ethnicity, ethnicity_err = radio_group(
                    "Ethnicity",
                    prestudy.ethnicity["scale"],
                    qid=prestudy.ethnicity["id"],
                    grid_cols=(1, 2, 4),
                )
                ethnicity_other = ui.input("Please specify").bind_visibility_from(
                    ethnicity,
                    "value",
                    backward=lambda v: v == prestudy.ethnicity["other_label"],
                )
                ethnicity_other_err = add_other_input(
                    ethnicity_other, "ethnicity_other", message="Please specify"
                )

                disability, disability_err = radio_group(
                    "Do you have a disability or health condition?",
                    prestudy.disability["scale"],
                    qid=prestudy.disability["id"],
                    inline=True,
                )

                home, home_err = radio_group(
                    "Homeownership Status",
                    prestudy.home["scale"],
                    qid=prestudy.home["id"],
                    inline=True,
                )
                home_other = ui.input("Please specify").bind_visibility_from(
                    home,
                    "value",
                    backward=lambda v: v == prestudy.home["other_label"],
                )
                home_other_err = add_other_input(
                    home_other, "home_other", message="Please specify"
                )

                marital, marital_err = radio_group(
                    "What is your marital status?",
                    prestudy.marital["scale"],
                    qid=prestudy.marital["id"],
                    inline=True,
                )

                income, income_err = radio_group(
                    "What is your yearly household income?",
                    prestudy.income["scale"],
                    qid=prestudy.income["id"],
                    inline=True,
                )

                employment, employment_err = radio_group(
                    "Employment",
                    prestudy.employment["scale"],
                    qid=prestudy.employment["id"],
                    inline=False,
                    grid_cols=(1, 2, 4),
                )
                employment_other = ui.input("Please specify").bind_visibility_from(
                    employment,
                    "value",
                    backward=lambda v: v == prestudy.employment["other_label"],
                )
                employment_other_err = add_other_input(
                    employment_other, "employment_other", message="Please specify"
                )

            # ===== Card: Disaster Risk Awareness and Preparedness =====
            with group_card(
                "Disaster Risk Awareness and Preparedness",
                icon="sym_o_health_and_safety",
            ):
                # --- Subsection: Previous Exposure and Experience ---
                subsection("Previous Exposure and Experience")

                # Matrix for "country" vs "personal" using the same exposure options

                checks_map, other_map, matrix_errs = matrix_checkbox_group(
                    label=(
                        "Which of the following risks do you think your country or you personally "
                        "are most exposed to? Please answer for each sub-question separately "
                        "(multiple choices allowed)."
                    ),
                    row_label="Risk type",
                    options=prestudy.exposure_options,
                    columns=[
                        (
                            prestudy.country_checks["id"],
                            "I think my country is most exposed to:",
                        ),
                        (
                            prestudy.personal_checks["id"],
                            "I feel personally most exposed to:",
                        ),
                    ],
                    other_label=prestudy.country_checks["other_label"],
                    tooltips=prestudy.exposure_hints,
                )
                # Keep variable shapes identical to the old helpers so the rest of your code works unchanged:
                country_checks = checks_map[prestudy.country_checks["id"]]
                country_other = other_map[prestudy.country_checks["id"]]
                country_other_err = add_other_input(
                    country_other, "country_other", message="Please specify"
                )

                personal_checks = checks_map[prestudy.personal_checks["id"]]
                personal_other = other_map[prestudy.personal_checks["id"]]
                personal_other_err = add_other_input(
                    personal_other, "personal_other", message="Please specify"
                )

                exp_checks, exp_other, exp_err = checkbox_group(
                    "With the exception of COVID-19, have you personally experienced – directly or indirectly – a disaster in the past 10 years? (Multiple answers possible)",
                    prestudy.exp_checks["scale"],
                    show_other_text_for=prestudy.exp_checks["other_label"],
                    qid=prestudy.exp_checks["id"],
                )
                exp_other_err = add_other_input(
                    exp_other, "exp_other", message="Please specify"
                )

                # --- Subsection: Previous Readiness and Preparation ---
                subsection("Previous Readiness and Preparation")

                info_checks, info_other, info_err = checkbox_group(
                    "What sources of information would you use if you wanted to learn about disaster risks? (Multiple answers possible)",
                    prestudy.info_checks["scale"],
                    show_other_text_for=prestudy.info_checks["other_label"],
                    qid=prestudy.info_checks["id"],
                )
                info_other_err = add_other_input(
                    info_other, "info_other", message="Please specify"
                )

                info_radios, info_errs = matrix_radio_group(
                    label="To what extent do you agree or disagree with each of the following statements about information on disaster risks:",
                    row_label="Statement",
                    ids=prestudy.info_statements["ids"],
                    statements=prestudy.info_statements["text"],
                    scale=prestudy.info_statements["scale"],
                )

                prep_checks, prep_other, prep_err = checkbox_group(
                    "Below is a list of things you and your household can do yourself to be prepared for a disaster or emergency. Which of these measures do you currently have in place? (Multiple answers possible)",
                    prestudy.prep_checks["scale"],
                    show_other_text_for=prestudy.prep_checks["other_label"],
                    qid=prestudy.prep_checks["id"],
                )
                prep_other_err = add_other_input(
                    prep_other, "prep_other", message="Please specify"
                )

                prep_radios, prep_errs = matrix_radio_group(
                    label="Now a few statements about your personal preparedness… Please tell us your level of agreement:",
                    row_label="Statement",
                    ids=prestudy.prep_statements["ids"],
                    statements=prestudy.prep_statements["text"],
                    scale=prestudy.prep_statements["scale"],
                )

            # ===== Submit (outside cards) =====
            def on_submit():
                # Make sure all questios were answered
                errors = {
                    prestudy.gender["id"]: gender_err,
                    prestudy.age["id"]: age_err,
                    prestudy.education["id"]: education_err,
                    prestudy.ethnicity["id"]: ethnicity_err,
                    prestudy.disability["id"]: disability_err,
                    prestudy.home["id"]: home_err,
                    prestudy.marital["id"]: marital_err,
                    prestudy.income["id"]: income_err,
                    prestudy.employment["id"]: employment_err,
                    prestudy.exp_checks["id"]: exp_err,
                    prestudy.info_checks["id"]: info_err,
                    prestudy.prep_checks["id"]: prep_err,
                    **info_errs,  # per-statement qids
                    **prep_errs,  # per-statement qids
                    **matrix_errs,  # per-matrix-column qids
                    "ethnicity_other": ethnicity_other_err,
                    "gender_other": gender_other_err,
                    "home_other": home_other_err,
                    "employment_other": employment_other_err,
                    "country_other": country_other_err,
                    "personal_other": personal_other_err,
                    "exp_other": exp_other_err,
                    "info_other": info_other_err,
                    "prep_other": prep_other_err,
                }
                all_radio_groups = [
                    {prestudy.gender["id"]: gender},
                    {prestudy.age["id"]: age},
                    {prestudy.education["id"]: education},
                    {prestudy.ethnicity["id"]: ethnicity},
                    {prestudy.disability["id"]: disability},
                    {prestudy.home["id"]: home},
                    {prestudy.marital["id"]: marital},
                    {prestudy.income["id"]: income},
                    {prestudy.employment["id"]: employment},
                    info_radios,
                    prep_radios,
                ]
                all_checkbox_groups = [
                    (prestudy.info_checks["id"], info_checks),
                    (prestudy.prep_checks["id"], prep_checks),
                    (prestudy.exp_checks["id"], exp_checks),
                    (prestudy.personal_checks["id"], personal_checks),
                    (prestudy.country_checks["id"], country_checks),
                ]
                all_inputs = [
                    ("gender_other", gender_other),
                    ("ethnicity_other", ethnicity_other),
                    ("home_other", home_other),
                    ("employment_other", employment_other),
                    ("country_other", country_other),
                    ("personal_other", personal_other),
                    ("exp_other", exp_other),
                    ("info_other", info_other),
                    ("prep_other", prep_other),
                ]
                missing = []
                for group in all_radio_groups:
                    for stmt, radio in group.items():
                        if radio.value is None:
                            missing.append(stmt)

                for id, group in all_checkbox_groups:
                    if not any(check.value for check in group.values()):
                        missing.append(id)

                for id, input in all_inputs:
                    if input.visible and not input.value:
                        missing.append(id)
                for lbl in errors.values():
                    lbl.style("display:none;")
                if missing:
                    for qid in missing:
                        if qid in errors:
                            errors[qid].style("display:block;")
                    scroll_to(missing[0])
                    ui.notify(f"{len(missing)} items are unanswered.", type="warning")
                    return

                rows = []
                rows += q_helpers.gather_single(
                    prestudy.gender["id"],
                    gender,
                    prestudy.gender["scale"],
                    prestudy.gender["other_label"],
                    gender_other,
                )
                rows += q_helpers.gather_single(
                    prestudy.age["id"], age, prestudy.age["scale"]
                )
                rows += q_helpers.gather_single(
                    prestudy.education["id"], education, prestudy.education["scale"]
                )
                rows += q_helpers.gather_single(
                    prestudy.ethnicity["id"],
                    ethnicity,
                    prestudy.ethnicity["scale"],
                    prestudy.ethnicity["other_label"],
                    ethnicity_other,
                )
                rows += q_helpers.gather_single(
                    prestudy.disability["id"], disability, prestudy.disability["scale"]
                )
                rows += q_helpers.gather_single(
                    prestudy.home["id"],
                    home,
                    prestudy.home["scale"],
                    prestudy.home["other_label"],
                    home_other,
                )
                rows += q_helpers.gather_single(
                    prestudy.marital["id"], marital, prestudy.marital["scale"]
                )
                rows += q_helpers.gather_single(
                    prestudy.income["id"], income, prestudy.income["scale"]
                )
                rows += q_helpers.gather_single(
                    prestudy.employment["id"],
                    employment,
                    prestudy.employment["scale"],
                    prestudy.employment["other_label"],
                    employment_other,
                )
                rows += q_helpers.gather(
                    info_radios, prestudy.info_statements["scale"], True
                )
                rows += q_helpers.gather(
                    prep_radios, prestudy.prep_statements["scale"], True
                )
                rows += q_helpers.gather_checkbox_group(
                    prestudy.country_checks["id"],
                    country_checks,
                    prestudy.country_checks["other_label"],
                    country_other,
                )
                rows += q_helpers.gather_checkbox_group(
                    prestudy.personal_checks["id"],
                    personal_checks,
                    prestudy.personal_checks["other_label"],
                    personal_other,
                )
                rows += q_helpers.gather_checkbox_group(
                    prestudy.exp_checks["id"],
                    exp_checks,
                    prestudy.exp_checks["other_label"],
                    exp_other,
                )
                rows += q_helpers.gather_checkbox_group(
                    prestudy.info_checks["id"],
                    info_checks,
                    prestudy.info_checks["other_label"],
                    info_other,
                )
                rows += q_helpers.gather_checkbox_group(
                    prestudy.prep_checks["id"],
                    prep_checks,
                    prestudy.prep_checks["other_label"],
                    prep_other,
                )
                session_id = app.storage.browser["SESSION_ID"]
                try:
                    # Persist answers in database
                    with get_db(config.DATABASE_PATH) as conn:
                        save_answers(conn, session_id, rows)
                        conn.execute(
                            "UPDATE sessions SET progress=2 WHERE session_id=?",
                            (session_id,),
                        )
                        ui.notify("Pre-study answers submitted.", type="positive")

                        if config.ONE_LEVEL:
                            ui.navigate.to("/level4")
                        else:
                            pid = str(app.storage.browser["PID"])
                            level = get_expected_level(conn, pid)
                            if level == 1:
                                ui.navigate.to("/level1")
                            if level == 2:
                                ui.navigate.to("/level2")
                            if level == 3:
                                ui.navigate.to("/level3")
                except sqlite3.IntegrityError:
                    ui.notify("Pre-study answers already saved.", type="warning")

            with ui.row().classes("justify-end mt-4"):
                ui.button("Submit answers", on_click=on_submit).props(
                    "color=primary unelevated"
                ).classes("px-6 py-2")


if __name__ == "__main__":
    create()
    ui.run()
