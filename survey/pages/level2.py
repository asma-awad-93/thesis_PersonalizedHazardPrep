from fastapi import HTTPException
from nicegui import ui, app
import json
from datetime import date

from survey import config
from survey import theme
from survey.pages.consent import PAGE_PROGRESS
from survey.ui_helpers import group_card, scroll_to, progress_reroute, validate_user
from survey.db import get_db, check_user
from survey.widgets.geoapify_autocomplete import GeoapifyAutocomplete
from survey.widgets.photon_autocomplete import PhotonAutocomplete

PAGE_PROGRESS = 2
PERSONALIZATION_LEVEL = 2
DEFAULT_GECODER = "photon"


def create() -> None:
    @ui.page("/level2")
    def level2_page() -> None:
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
                    "For which primary place do you want to receive natural hazard preparation information?"
                )
                ui.label(
                    "The addresses will not be saved in our database. "
                    "They will be used only temporarily for generating personalized hazard information on secure university infrastructure."
                ).style("font-style: italic; color: #2563EB;")

                # --- PRIMARY (HOME) LOCATION (required & must be complete)
                ui.label("Primary location (home)").classes("text-bold")
                if config.GEOCODER == DEFAULT_GECODER:
                    ac_primary = PhotonAutocomplete(
                        qid="primary_address",
                        error_text="Please select a COMPLETE primary address (street, postal code, city, country).",
                    )
                else:
                    ac_primary = GeoapifyAutocomplete(
                        qid="primary_address",
                        error_text="Please select a COMPLETE primary address (street, postal code, city, country).",
                    )

                purpose_primary = "Home (primary)"

                MAX_OTHER = 3  # up to 3 optional addresses
                optionals: list[tuple[PhotonAutocomplete, "ui.input"]] = []

                ui.separator()
                ui.label(
                    "Enter up to 3 additional optional places (e.g., work, school, parents, etc.) to optimise your results."
                )

                # --- OPTIONAL LOCATIONS 1..3 (if present, must be complete)
                for i in range(1, MAX_OTHER + 1):
                    with ui.expansion(
                        f"Optional location #{i}", icon="add_location_alt"
                    ).classes("w-full"):
                        if config.GEOCODER == DEFAULT_GECODER:
                            ac = PhotonAutocomplete(
                                qid=f"optional_address_{i}",
                                error_text="Please select a COMPLETE address or leave this optional field empty.",
                            )
                        else:
                            ac = GeoapifyAutocomplete(
                                qid=f"optional_address_{i}",
                                error_text="Please select a COMPLETE address or leave this optional field empty.",
                            )

                        purpose = ui.input(
                            placeholder="Purpose (e.g., Work, School, Parents)"
                        ).classes("w-full")
                        optionals.append((ac, purpose))

                async def send() -> None:
                    # --- Validate primary (required)
                    ok_primary, props_primary = await ac_primary.validate()
                    if not ok_primary:
                        ui.notify(
                            "Please enter your complete primary (home) address.",
                            type="warning",
                        )
                        return

                    streets = [props_primary.get("street")]
                    locations = [
                        {
                            "address": props_primary.get("formatted", ""),
                            "purpose": purpose_primary,
                            "is_primary": True,
                            # Optionally keep coordinates for downstream use:
                            # "lat": props_primary.get("lat"),
                            # "lon": props_primary.get("lon"),
                        }
                    ]

                    # --- Validate optionals (only if user selected something)
                    first_invalid_qid = None
                    for idx, (ac, purpose) in enumerate(optionals, start=1):
                        label = await ac.get_label()
                        if not label:
                            # user left it empty: hide any previous error & skip
                            ac.clear_error()
                            continue

                        ok, props = await ac.validate(show_error=True, scroll=False)
                        if not ok:
                            if not first_invalid_qid:
                                first_invalid_qid = ac.qid
                            continue  # don't include incomplete optional

                        streets.append(props.get("street"))
                        locations.append(
                            {
                                "address": props.get("formatted", label),
                                "purpose": purpose.value or f"Optional location #{idx}",
                                "is_primary": False,
                                # "lat": props.get("lat"),
                                # "lon": props.get("lon"),
                            }
                        )

                    if first_invalid_qid:
                        scroll_to(first_invalid_qid)
                        ui.notify(
                            "Please complete or clear the highlighted optional address(es).",
                            type="warning",
                        )
                        return

                    today = date.today()

                    prompt = (
                        "You are an expert in natural hazards and household preparedness. "
                        "Use the locations below to provide location-specific hazard awareness and preparation guidance.\n\n"
                        f"LOCATIONS_JSON = {json.dumps(locations, ensure_ascii=False)}\n\n"
                        "INSTRUCTIONS:\n"
                        "- Consider local risks (e.g., flooding, river/coastal surge, wildfire, extreme heat/cold, storms, tornadoes, earthquakes, landslides).\n"
                        "- For EACH location, briefly list the relevant hazards and why, then give tailored preparation steps.\n"
                        f"- Highlight any hazards that are more likely or relevant in the current season/date ({today}).\n"
                        "- Compare locations: where risks differ, note route/shelter implications between them.\n"
                        "- Provide a consolidated go-kit checklist; note variations by location (e.g., workplace vs. home).\n"
                        "- Evacuation & meet-up planning: suggest rendezvous options, backup routes, and comms plan.\n"
                        "- Output with clear headings and bullet points; avoid filler; keep it practical.\n"
                        "- If data is uncertain, state assumptions briefly.\n"
                        "- Provide the top 3–5 authoritative resources (e.g., local government emergency pages, weather alert systems, or preparedness organizations).\n"
                    )

                    app.storage.tab["STREETS"] = streets
                    app.storage.tab["PROMPT"] = prompt
                    with get_db(config.DATABASE_PATH) as conn:
                        session_id = app.storage.browser["SESSION_ID"]
                        conn.execute(
                            "UPDATE sessions SET progress=3 WHERE session_id=?",
                            (session_id,),
                        )
                    ui.navigate.to("/results")

                ui.button("Continue", on_click=send)
