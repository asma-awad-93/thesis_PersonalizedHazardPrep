from nicegui import app, ui

from survey import theme
from survey.db import get_db, check_user
from survey.utils import now_iso
from survey.ui_helpers import group_card, progress_reroute, validate_user
import survey.config as config

PAGE_PROGRESS = 0


def create() -> None:
    @ui.page("/consent")
    def consent_page() -> None:
        # check valid user
        validate_user(app)
        pid = app.storage.browser["PID"]
        session_id = app.storage.browser["SESSION_ID"]
        study_id = app.storage.browser["STUDY_ID"]

        with get_db(config.DATABASE_PATH) as db:
            check_user(db, pid)

        # check user progress and reroute
        progress, _ = progress_reroute(pid, PAGE_PROGRESS)
        if progress != PAGE_PROGRESS:
            return

        with theme.frame():
            with group_card("Information Consent", icon="sym_o_info"):
                ui.markdown(
                    """
Please read the following explanations carefully and agree to the declaration of consent before you take part in the study.

Please use a laptop or desktop computer to complete the survey.

#### Subject of the study
Finding relevant information on natural hazards and extreme weather conditions has become increasingly critical for residents and tourists, given the rising number of wildfires, floods, and thunderstorms.
Yet, most of the available information is generic, accounting for various personal backgrounds (e.g., families vs. singles), which makes it difficult for users to find information relevant to their specific situation.
Therefore, this study aims to gain insights into whether additional information personalization can 
effectively increase information accessibility and user experience.

#### Process of the study
The process consists of four steps:

1. First, each participant's background information will be gathered.
2. A randomly selected personalization level will determine further questions to personalize information on relevant natural hazards for the user.
3. The user will be presented with the personalized natural hazard information and asked to read it carefully.
4. The user will be asked multiple questions to assess the perceived helpfulness and accessibility of the information.
5. You will be asked to provide feedback on the study in general (structure, flow, design, etc.)

#### Duration and compensation for participation
Participation in the study will require approximately 30 minutes. Each participant will be compensated as specified in the recruitment platform.

#### Possible benefit of the study/the experiment
This experiment allows us to understand (i) what personalization factors effectively increase information accessibility and user experience, and (ii) whether the additional personalization increases user-perceived information relevance compared to a solely location-based customization. The overall vision of our work is to help communities prepare better for natural hazards.

#### Experiences and risks associated with participation in the study/experiment
The participants in the study do not face any risks that are greater than those they encounter in their daily lives or while using a web application.
Experimenting does not require any extensive movement.
Furthermore, no special devices are needed beyond a personal computer.
Please do not take part in this study if you have experienced traumatic events related to natural hazards and feel that reading about such events may be distressing.
""",
                    extras=["fenced-code-blocks", "tables", "strike"],
                )

            with group_card("Privacy Statement", icon="sym_o_fingerprint"):
                ui.markdown(
                    """
Data processing in the context of this study is performed in accordance with the General Data Protection Regulation (GDPR) and the Privacy and Freedom of Information law of the State of Hessen (HDSIG). The participating researchers will use data only for the purposes described on the Information Sheet.

In the context of this study, the following information will be collected:

- Answers to the interview questions
- Generated personalized natural hazard preparation information

Personal data requested includes:

- Age
- Gender (for gender-disaggregated data collection)
- Ethnicity (for ethnicity-disaggregated data collection)
- Highest level of education (for education-disaggregated data collection)
- Marital status (for disaggregated data collection and potential information personalization)
- Employment status (for disaggregated data collection and potential information personalization)
- Previous experience with natural hazards and the duration of any potential evacuation
- Previous knowledge of natural hazards and appropriate behavior during such events
- Previous experience with preparing for natural hazards (e.g., knowing where to find relevant information)
- Location information, such as home or school/work address and frequently visited places (for potential information personalization, street-level information is not stored)
- Information about the personal situation, such as family situation and possession of pets (for potential information personalization)
- Purpose and time of travel or stay (for potential information personalization)

#### Confidentiality
All data collected during the study are naturally confidential and will only be used in pseudonymized form. Demographic data, such as age or sex, do not provide unambiguous information about an individual. Similarly, location information will be generalized to a city/region level before storing it on disk to prevent deducing unambiguous information.


#### Data storage
Collected data will be stored in Germany, and the raw data will be deleted after 3 months. Within three months after study completion, raw data (including names, exact addresses, and employer names) will be manually processed by the TU Darmstadt research team to remove personally identifying information. Techniques such as generalization and deletion of direct identifiers will be applied to produce an anonymized dataset. After this step, the raw data will be deleted. Only the anonymized and coded data (e.g., themes, scores, anonymized quotes) will be retained and used exclusively for research analysis. Anonymized and pseudonymized data will be deleted after a 10-year period. This declaration of consent will be stored separately from the data that is collected during the study and will be destroyed after 10 years.

#### Voluntariness & Rights of the test persons
Your participation in this study is voluntary. You can withdraw from participation at any point or withdraw your consent by clicking on the "Exit" button on the top right of each page. If you withdraw, you will not face any disadvantages. However, no compensation will be paid in this case (withdrawal). If you withdraw from participation, no data related to your person will be stored, and any previously collected data will be deleted. 
You have the right to request information about which data about you has been stored and, if necessary, demand that it be either corrected or deleted. 
In case of dissent, you have the right to complain to the Data Protection Office of [TU Darmstadt](https://www.tu-darmstadt.de/datenschutz/) and the [State Hesse](https://datenschutz.hessen.de/service/beschwerde-uebermitteln).
"""
                )
            with group_card("Declaration of Consent", icon="sym_o_edit_square"):
                ui.markdown(
                    """
I have read the explanations regarding the experiment, and I hereby agree to participate in the user study.

I am over 18 years old, and I do not have any pre-existing conditions.

I agree that any data collected during the experiment will be analyzed for scientific purposes and stored in a pseudonymized or anonymized form. I am aware that my participation is voluntary and that I can withdraw from participation at any time, without providing reasons (by clicking the exit button in the top right).

I agree that the collected and pseudonymized data from this study will be published publicly and will be available after the deletion period.
"""
                )
            agree_cb = ui.checkbox(
                "I have read the information above and I consent to participate."
            )
            status = ui.label()

            def confirm_consent() -> None:
                consent = agree_cb.value
                if consent:
                    with get_db(config.DATABASE_PATH) as db:
                        db.execute(
                            "INSERT INTO sessions(session_id, pid, study_id, consent, created_at) "
                            "VALUES (?, ?, ?, ?, ?) "
                            "ON CONFLICT(session_id) DO UPDATE SET consent=excluded.consent",
                            (
                                session_id,
                                pid,
                                study_id,
                                1 if consent else 0,
                                now_iso(),
                            ),
                        )
                        db.execute(
                            "UPDATE sessions SET progress=1 WHERE session_id=?",
                            (session_id,),
                        )
                        db.commit()
                    ui.navigate.to("/prestudy")
                else:
                    status.set_text("Please check the consent box to proceed.")

            ui.button("Submit", on_click=confirm_consent).props("color=primary")
            ui.separator()
            ui.label(
                "Your Prolific ID is only used to derive a hash on your device. We do not store your raw ID."
            ).classes("text-sm text-gray-500")
