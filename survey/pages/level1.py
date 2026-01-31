from fastapi import HTTPException
from nicegui import ui, app

from survey import config
from survey import theme
from survey.pages.consent import PAGE_PROGRESS
from survey.pages.level2 import DEFAULT_GECODER
from survey.ui_helpers import group_card, progress_reroute, validate_user
from survey.db import get_db, check_user
from survey.widgets.geoapify_autocomplete import GeoapifyAutocomplete
from survey.widgets.photon_autocomplete import PhotonAutocomplete

PAGE_PROGRESS = 2
PERSONALIZATION_LEVEL = 1
DEFAULT_GECODER = "photon"


def create() -> None:
    @ui.page("/level1")
    def level1_page() -> None:
        # check valid user
        validate_user(app)
        pid = app.storage.browser["PID"]

        with get_db(config.DATABASE_PATH) as db:
            check_user(db, pid)

        # check user progress and reroute
        progress, level = progress_reroute(pid, PAGE_PROGRESS, PERSONALIZATION_LEVEL)
        if not (progress == PAGE_PROGRESS and level == PERSONALIZATION_LEVEL):
            return
        with theme.frame():
            with group_card(
                "Personalized Natural Hazard Preparation", icon="sym_o_search"
            ):

                ui.label(
                    "For which place do you want to receive natural hazard preparation information?"
                )
                ui.label(
                    "The address will not be saved in our database. "
                    "It will be used only temporarily for generating personalized hazard information on secure university infrastructure."
                ).style("color: #2563EB;")

                if config.GEOCODER == DEFAULT_GECODER:
                    ac = PhotonAutocomplete()
                else:
                    ac = GeoapifyAutocomplete()

                async def send() -> None:
                    ok, props = (
                        await ac.validate()
                    )  # shows inline error + scrolls on failure
                    if not ok:
                        ui.notify(
                            "Please enter a complete street address.", type="warning"
                        )
                        return

                    address_label = props.get("formatted", "")
                    # If you prefer, persist the full JSON instead of a string:
                    # address_json = json.dumps(props, ensure_ascii=False)

                    prompt = (
                        "You are an expert in natural hazards and household preparedness. "
                        "Use the locations below to provide location-specific hazard awareness and preparation guidance.\n\n"
                        f"LOCATIONS_JSON = {address_label}\n\n"
                        "INSTRUCTIONS:\n"
                        "- Consider local risks (e.g., flooding, river/coastal surge, wildfire, extreme heat/cold, storms, tornadoes, earthquakes, landslides).\n"
                        "- For EACH location, briefly list the relevant hazards and why, then give tailored preparation steps.\n"
                        "- Provide a consolidated go-kit checklist.\n"
                        "- Evacuation & meet-up planning: suggest rendezvous options, backup routes, and comms plan.\n"
                        "- Output with clear headings and bullet points; avoid filler; keep it practical.\n"
                        "- If data is uncertain, state assumptions briefly.\n"
                        "- Provide the top 3-5 resources.\n"
                    )

                    app.storage.tab["STREETS"] = [props.get("street")]
                    app.storage.tab["PROMPT"] = prompt
                    with get_db(config.DATABASE_PATH) as conn:
                        session_id = app.storage.browser["SESSION_ID"]
                        conn.execute(
                            "UPDATE sessions SET progress=3 WHERE session_id=?",
                            (session_id,),
                        )
                    ui.navigate.to("/results")

                ui.button("Continue", on_click=send)
