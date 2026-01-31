from fastapi import HTTPException
from nicegui import ui, app
import json
from datetime import datetime
from datetime import date

from survey import theme
from survey.pages.consent import PAGE_PROGRESS
from survey.ui_helpers import group_card, progress_reroute, validate_user
from survey import config
from survey.widgets.geoapify_autocomplete import GeoapifyAutocomplete
from survey.widgets.photon_autocomplete import PhotonAutocomplete
from survey.widgets.photon_week_calendar import WeekCalendar, ensure_calendar_assets
from survey.widgets.week_calendar import (
    GeoapifyWeekCalendar,
    geoapify_ensure_calendar_assets,
)
from survey.db import get_db, check_user, get_expected_level

PAGE_PROGRESS = 2
PERSONALIZATION_LEVEL = 4
DEFAULT_GECODER = "photon"


def create() -> None:
    @ui.page("/level4")
    def level4_page() -> None:
        if config.GEOCODER == DEFAULT_GECODER:
            ensure_calendar_assets()  # loads Toast UI CSS and Geoapify assets
        else:
            geoapify_ensure_calendar_assets()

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
                    "What is your home address or primary location (i.e., where do you spend most of your time and would like to receive natural hazard preparation information for)?"
                )
                if config.GEOCODER == DEFAULT_GECODER:
                    ac = PhotonAutocomplete()
                else:
                    ac = GeoapifyAutocomplete()

                if config.GEOCODER == DEFAULT_GECODER:
                    cal = WeekCalendar(
                        require_complete=True, allow_manual_fallback=False
                    )
                else:
                    cal = GeoapifyWeekCalendar(
                        require_complete=True, allow_manual_fallback=False
                    )

                ui.separator()

                ui.label("Transportation").classes("text-bold")
                ui.html(
                    "<small>How many of the following vehicles do you possess?</small>"
                )

                with ui.column().classes("w-full gap-2"):
                    v_none = ui.checkbox("None")
                    with ui.row().classes("items-center"):
                        v_bike = ui.checkbox("Bicycle")
                        v_bike_num = ui.number(
                            label="How many bicycles?", value=1, min=1
                        ).classes("w-32")
                    with ui.row().classes("items-center"):
                        v_car = ui.checkbox("Car")
                        v_car_num = ui.number(
                            label="How many cars?", value=1, min=1
                        ).classes("w-32")
                    with ui.row().classes("items-center"):
                        v_truck = ui.checkbox("Truck")
                        v_truck_num = ui.number(
                            label="How many trucks?", value=1, min=1
                        ).classes("w-32")
                    with ui.row().classes("items-center"):
                        v_other = ui.checkbox("Other")
                        v_other_text = ui.input(
                            label="Type", placeholder="e.g., Scooter, Van"
                        ).classes("w-48")
                        v_other_num = ui.number(
                            label="How many?", value=1, min=1
                        ).classes("w-32")

                def toggle_vehicle_counts():
                    v_bike_num.set_visibility(v_bike.value)
                    v_car_num.set_visibility(v_car.value)
                    v_truck_num.set_visibility(v_truck.value)
                    v_other_text.set_visibility(v_other.value)
                    v_other_num.set_visibility(v_other.value)
                    if v_none.value:
                        for cb in (v_bike, v_car, v_truck, v_other):
                            cb.value = False

                for cb in (v_bike, v_car, v_truck, v_other, v_none):
                    cb.on_value_change(lambda e: toggle_vehicle_counts())
                toggle_vehicle_counts()

                ui.separator()
                ui.label("Evacuation needs & health").classes("text-bold")
                aids_txt = ui.textarea(
                    label="If evacuated for several days, what additional aids would you need (e.g., medical check-ups, medicines)?",
                    placeholder="Type N/A if not applicable.",
                ).classes("w-full")
                with ui.column().classes("w-full"):
                    need_assist = ui.checkbox("Yes, I need help to evacuate")
                    assist_details = ui.textarea(
                        label="Please elaborate on which assistance you would require (optional).",
                        placeholder="E.g., unable to take stairs, walk long distances, drive a car",
                    ).classes("w-full")

                    def toggle_assist():
                        assist_details.set_visibility(need_assist.value)

                    need_assist.on_value_change(lambda e: toggle_assist())
                    toggle_assist()

                ui.separator()
                ui.label("Dependents").classes("text-bold")
                dep_none = ui.checkbox("None")
                dep_small = ui.checkbox("Small children")
                dep_teen = ui.checkbox("Teenage children")
                dep_elderly = ui.checkbox("Elderly people")
                dep_pets = ui.checkbox("Pets")
                dep_details = ui.textarea(
                    label="If any dependents selected, please elaborate on assistance required (optional).",
                    placeholder="E.g., cannot take stairs; needs mobility aid; cannot walk long distances; cannot drive; pet carrier needed",
                ).classes("w-full")

                def toggle_dep_details():
                    any_dep = any(
                        cb.value for cb in (dep_small, dep_teen, dep_elderly, dep_pets)
                    )
                    dep_details.set_visibility(any_dep)
                    if dep_none.value and any_dep:
                        dep_none.value = False

                for cb in (dep_small, dep_teen, dep_elderly, dep_pets, dep_none):
                    cb.on_value_change(lambda e: toggle_dep_details())
                toggle_dep_details()

                ui.separator()
                ui.label("Medicine / medical supplies (3-day evacuation)").classes(
                    "text-bold"
                )
                med_yes = ui.checkbox("Yes")
                med_no = ui.checkbox("No")
                med_list = ui.textarea(
                    label="If yes, list all medicine and supplies needed.",
                    placeholder="E.g., insulin (3 days), inhaler, prescription X 10mg daily, bandages, etc.",
                ).classes("w-full")

                def toggle_med():
                    med_list.set_visibility(med_yes.value)
                    if med_yes.value and med_no.value:
                        med_no.value = False
                    if med_no.value and med_yes.value:
                        med_yes.value = False

                med_yes.on_value_change(lambda e: toggle_med())
                med_no.on_value_change(lambda e: toggle_med())
                toggle_med()

                # --- Actions ---
                def _parse_iso_no_tz(iso_str: str) -> datetime | None:
                    if not iso_str:
                        return None
                    try:
                        if iso_str.endswith("Z"):
                            iso_str = iso_str[:-1] + "+00:00"
                        return datetime.fromisoformat(iso_str)
                    except Exception:
                        return None

                def _fmt_day_time(dt: datetime | None) -> str | None:
                    if dt is None:
                        return None
                    day = dt.strftime("%a")
                    hour24 = dt.hour
                    hour12 = hour24 % 12 or 12
                    minute = dt.minute
                    suffix = "am" if hour24 < 12 else "pm"
                    time_str = (
                        f"{hour12}{suffix}"
                        if minute == 0
                        else f"{hour12}:{minute:02d}{suffix}"
                    )
                    return f"{day} {time_str}"

                async def get_schedule():
                    raw = await cal.collect()
                    processed = []
                    for ev in raw or []:
                        start_dt = _parse_iso_no_tz(ev.get("start_iso"))
                        end_dt = _parse_iso_no_tz(ev.get("end_iso"))
                        place = ev.get("place") or {}
                        location = {
                            k: place.get(k)
                            for k in ("street", "country", "city", "postcode")
                            if place.get(k)
                        } or None
                        formatted = ""
                        if location and location.get("street"):
                            formatted = formatted + " " + location.get("street")
                        if location and location.get("city"):
                            formatted = formatted + " " + location.get("city")
                        if location and location.get("postcode"):
                            formatted = formatted + " " + location.get("postcode")
                        if location and location.get("country"):
                            formatted = formatted + " " + location.get("country")
                        location["formatted"] = formatted
                        processed.append(
                            {
                                "title": ev.get("title", ""),
                                "start_iso": _fmt_day_time(start_dt),
                                "end_iso": _fmt_day_time(end_dt),
                                "location": location,
                            }
                        )

                    return processed

                def gather_user_profile() -> dict:
                    # --- Transportation ---
                    vehicles = []
                    if not v_none.value:
                        if v_bike.value:
                            vehicles.append(
                                {"type": "bicycle", "count": int(v_bike_num.value or 1)}
                            )
                        if v_car.value:
                            vehicles.append(
                                {"type": "car", "count": int(v_car_num.value or 1)}
                            )
                        if v_truck.value:
                            vehicles.append(
                                {"type": "truck", "count": int(v_truck_num.value or 1)}
                            )
                        if v_other.value:
                            other_type = (v_other_text.value or "").strip() or "other"
                            vehicles.append(
                                {
                                    "type": other_type,
                                    "count": int(v_other_num.value or 1),
                                }
                            )
                    transport = {
                        "has_vehicles": bool(vehicles),
                        "vehicles": vehicles or None,  # keep JSON compact
                    }

                    # --- Evacuation needs & health ---
                    aids = (aids_txt.value or "").strip() or None
                    assistance = {
                        "needs_assist": bool(need_assist.value),
                        "assist_details": (
                            (assist_details.value or "").strip() or None
                            if need_assist.value
                            else None
                        ),
                        "additional_aids": aids,  # e.g., medicines/medical check-ups when away for several days
                    }

                    # --- Dependents ---
                    dep_map = [
                        ("small_children", dep_small.value),
                        ("teenage_children", dep_teen.value),
                        ("elderly_people", dep_elderly.value),
                        ("pets", dep_pets.value),
                    ]
                    dependents_selected = [k for k, v in dep_map if v]
                    dependents = {
                        "has_dependents": bool(dependents_selected),
                        "categories": dependents_selected or None,
                        "details": (
                            (dep_details.value or "").strip() or None
                            if dependents_selected
                            else None
                        ),
                    }

                    # --- Medicine / medical supplies (3-day evacuation) ---
                    meds = {
                        "required_for_3_day_evac": (
                            True if med_yes.value else (False if med_no.value else None)
                        ),
                        "list": (
                            ((med_list.value or "").strip() or None)
                            if med_yes.value
                            else None
                        ),
                    }

                    return {
                        "transportation": transport,
                        "evacuation_and_health": assistance,
                        "dependents": dependents,
                        "medications": meds,
                    }

                async def send() -> None:
                    ok, props = (
                        await ac.validate()
                    )  # shows inline error + scrolls on failure
                    if not ok:
                        ui.notify(
                            "Please enter a complete street address.", type="warning"
                        )
                        return

                    schedule = await get_schedule()

                    if not schedule:
                        ui.notify(
                            "Please fill in at least one address in the calendar view!",
                            type="warning",
                        )
                        return

                    profile = gather_user_profile()

                    today = date.today()
                    prompt = ""

                    level = 0
                    with get_db(config.DATABASE_PATH) as db:
                        level = get_expected_level(db, pid)

                    purpose_primary = "Home (primary)"
                    locations = [
                        {
                            "address": props.get("formatted", ""),
                            "purpose": purpose_primary,
                            "is_primary": True,
                            # Optionally keep coordinates for downstream use:
                            # "lat": props.get("lat"),
                            # "lon": props.get("lon"),
                        }
                    ]

                    streets = []
                    streets.append(props.get("street"))
                    for ev in schedule:
                        location = ev.get("location")
                        if location.get("street"):
                            streets.append(location.get("street"))
                            locations.append(
                                {
                                    "address": location.get("formatted"),
                                    "purpose": ev.get("title", ""),
                                    "is_primary": False,
                                    # "lat": location.get("lat"),
                                    # "lon": location.get("lon"),
                                }
                            )

                    match level:
                        case 1:
                            prompt = (
                                "You are an expert in natural hazards and household preparedness. "
                                "Use the locations below to provide location-specific hazard awareness and preparation guidance.\n\n"
                                f"LOCATIONS_JSON = {props.get("formatted", "")}\n\n"
                                "INSTRUCTIONS:\n"
                                "- Consider local risks (e.g., flooding, river/coastal surge, wildfire, extreme heat/cold, storms, tornadoes, earthquakes, landslides).\n"
                                "- For EACH location, briefly list the relevant hazards and why, then give tailored preparation steps.\n"
                                "- Provide a consolidated go-kit checklist.\n"
                                "- Evacuation & meet-up planning: suggest rendezvous options, backup routes, and comms plan.\n"
                                "- Output with clear headings and bullet points; avoid filler; keep it practical.\n"
                                "- If data is uncertain, state assumptions briefly.\n"
                                "- Provide the top 3-5 resources.\n"
                            )
                        case 2:
                            prompt = (
                                "You are an expert in natural hazards and household preparedness. "
                                "Use the locations below to provide location-specific hazard awareness and preparation guidance."
                                "Note that the primary location might also be listed as an optional/non-primary location, but they are the same address."
                                "In that case ignore the duplicate entry.\n\n"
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
                        case 3:
                            prompt = (
                                "You are an expert in natural hazards and household preparedness. "
                                "Use the schedule/locations AND the user's profile to provide schedule- and location-specific "
                                "hazard awareness and preparation guidance.\n\n"
                                f"SCHEDULE_JSON = {json.dumps(schedule, ensure_ascii=False)}\n"
                                f"USER_PROFILE_JSON = {json.dumps(profile, ensure_ascii=False)}\n\n"
                                "INSTRUCTIONS:\n"
                                "- Consider local risks (e.g., flooding, river/coastal surge, wildfire, extreme heat/cold, storms, tornadoes, earthquakes, landslides).\n"
                                "- For EACH location, briefly list the relevant hazards and why, then give tailored preparation steps.\n"
                                f"- Highlight any hazards that are more likely or relevant in the current season/date ({today}).\n"
                                "- Factor in SCHEDULE_JSON, i.e., when and how long the user is at a location.\n"
                                "- Factor in USER_PROFILE_JSON:\n"
                                "  • Transportation: base evacuation/route options on available vehicles and counts; suggest alternatives if none.\n"
                                "  • Assistance needs: if needs_assist=true or additional_aids given, include concrete arrangements (who/what/when) and time buffers.\n"
                                "  • Dependents: tailor plans for small/teen children, elderly, and pets; list carrier/med/comfort items; note mobility constraints.\n"
                                "  • Medications: if required_for_3_day_evac is true, build a 3-day med plan from 'list' (storage, refills, labeling); if false, note N/A succinctly.\n"
                                "- Compare locations: where risks differ, note route/shelter implications between them.\n"
                                "- Provide a consolidated go-kit checklist; call out variations by location (e.g., workplace vs. home) and special items from meds/dependents.\n"
                                "- Evacuation & meet-up planning: suggest rendezvous options, backup routes, and comms plan. Tie transport assets to feasible routes.\n"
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
