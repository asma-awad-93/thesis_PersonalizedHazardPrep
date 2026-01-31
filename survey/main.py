from __future__ import annotations
import uuid
import hashlib
import httpx

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse

from nicegui import app, ui

from survey.pages import (
    home,
    consent,
    debrief,
    thanks,
    prestudy,
    poststudy,
    level1,
    level2,
    level3,
    level4,
    results,
)
import survey.config as config
from survey.db import init_db
from survey.db import get_db, create_participant


def startup() -> None:
    init_db(config.DATABASE_PATH)


# -----------------------------
# Frontend
# -----------------------------
consent.create()
prestudy.create()
level1.create()
level2.create()
level3.create()
level4.create()
results.create()
poststudy.create()
# home.create()
debrief.create()
thanks.create()

# -----------------------------
# Backend
# -----------------------------


# ------------- FastAPI routes (work with Prolific redirect) -------------
@app.get("/start-local")
def start_local():
    """
    Create a new local participant and session, store them in browser storage,
    and redirect to /consent.
    """
    pid = f"local-{uuid.uuid4().hex}"
    session_id = uuid.uuid4().hex
    study_id = "local"

    # create participant entry
    with get_db(config.DATABASE_PATH) as conn:
        create_participant(conn, pid)

    # populate browser storage
    app.storage.browser["PID"] = pid
    app.storage.browser["SESSION_ID"] = session_id
    app.storage.browser["STUDY_ID"] = study_id

    return RedirectResponse("/consent", status_code=303)


@app.get("/prolific")
def start(request: Request):
    params = request.query_params
    # required_params = ["PID", "SESSION_ID", "STUDY_ID"]
    required_params = config.REQUIRED_PARAMS.replace(" ", "").split(",")
    for param in required_params:
        if params.get(param):
            app.storage.browser[param] = params.get(param)
        else:
            raise HTTPException(status_code=400, detail=f"Missing param {param}")
    return RedirectResponse("/consent")


@app.get("/testable")
def start(request: Request):
    params = request.query_params
    # required_params = ["STUDY_ID"]
    required_params = config.REQUIRED_PARAMS.replace(" ", "").split(",")
    # populate browser storage
    for param in required_params:
        if params.get(param):
            app.storage.browser[param] = params.get(param)
        else:
            print(
                f"Missing parameter in reqeust {request.url} with params {request.query_params}"
            )
            raise HTTPException(status_code=400, detail=f"Missing param {param}")

    # See https://help.testable.org/kb/guide/en/using-variables-custom-native-and-url-gb6dX6jQbY/Steps/1774822,1774993,2030018,2030016,2030017,1774992,1775185,1775260
    pid = params.get("participant")
    app.storage.browser["PID"] = pid
    app.storage.browser["SESSION_ID"] = app.storage.browser["id"]
    if app.storage.browser["STUDY_ID"] != config.STUDY_ID:
        raise HTTPException(status_code=400, detail=f"Invalid study id")

    with get_db(config.DATABASE_PATH) as conn:
        create_participant(conn, pid)

    return RedirectResponse("/consent")


@app.get("/complete")
def complete():
    url = "https://minds.testable.org/result/complete/TYVDWN-LAUHE"
    return RedirectResponse(url)
    # return JSONResponse({"ok": True})


@app.get("/api/hazard-info")
def gen_hazard_info():
    from openai import OpenAI

    client = OpenAI(api_key=config.OPENAI_API_KEY)

    response = client.responses.create(
        model="gpt-4.1",
        input="you have the following information: home post code = 64291 Darmstadt Germany, work post code = 64289 Darmstadt Germany, 1 car, 2 bicycles, "
        "no need physical assistance during evacuation, have 2 small children, 1 child need Asthma inhaler in case of evacuation."
        "give me information about natural hazard and preperation for the hazard based on the given information",
        stream=False,
    )
    return JSONResponse(response.output_text)


# ------------- Geoapify proxy endpoints -------------
@app.get("/api/geocode/autocomplete")
async def proxy_geocode(
    text: str,
    limit: int = 7,
    lang: str = "en",
    type: str | None = None,
    filter: str | None = None,
    bias: str | None = None,
    format: str | None = None,
):
    """Proxy for the widget's autocomplete requests.
    The widget will call this with query params like text, limit, lang, type, filter, bias.
    We forward them to Geoapify and append the server-side API key.
    """
    params: dict[str, str] = {
        "text": text,
        "limit": str(limit),
        "lang": lang,
        "apiKey": config.GEOAPIFY_API_KEY,
    }
    # Pass-through optional params if provided
    if type:
        params["type"] = type
    if filter:
        params["filter"] = filter
    if bias:
        params["bias"] = bias
    if format:
        params["format"] = format

    async with httpx.AsyncClient(timeout=8) as client:
        r = await client.get(
            "https://api.geoapify.com/v1/geocode/autocomplete", params=params
        )
        r.raise_for_status()
        # Return JSON as-is so the widget gets the exact shape it expects
        return r.json()


@app.get("/api/place-details")
async def proxy_place_details(
    id: str | None = None,
    lon: float | None = None,
    lat: float | None = None,
    features: str | None = None,
):
    """Proxy for place-details. Widget may pass either id or lon+lat."""
    params: dict[str, str] = {"apiKey": config.GEOAPIFY_API_KEY}
    if id:
        params["id"] = id
    else:
        if lon is None or lat is None:
            return {"error": "Provide id or lon+lat"}
        params["lon"] = str(lon)
        params["lat"] = str(lat)
    if features:
        params["features"] = features

    async with httpx.AsyncClient(timeout=8) as client:
        r = await client.get("https://api.geoapify.com/v2/place-details", params=params)
        r.raise_for_status()
        return r.json()


@app.get("/api/photon")
async def photon_autocomplete(
    q: str,
    lang: str = "en",
    limit: int = 10,
    lon: float | None = None,
    lat: float | None = None,
    location_bias_scale: float | None = None,
):
    """
    Proxy to your Photon server's /api endpoint.
    Browser calls /photon/api?... (same origin), we forward to PHOTON_BASE_URL/api.
    """
    params: dict[str, str] = {
        "q": q,
        "lang": lang,
        "limit": str(limit),
    }
    if lon is not None and lat is not None:
        params["lon"] = str(lon)
        params["lat"] = str(lat)
    if location_bias_scale is not None:
        params["location_bias_scale"] = str(location_bias_scale)

    try:
        async with httpx.AsyncClient(
            base_url=config.PHOTON_BASE_URL,
            timeout=8.0,
            # If your Photon host is HTTPS with a proper cert, keep verify=True (default).
            # If it's a self-signed cert, FIX the cert. Avoid verify=False in production.
        ) as client:
            r = await client.get(
                "/api", params=params, headers={"Accept": "application/json"}
            )
            r.raise_for_status()
            return r.json()
    except httpx.HTTPStatusError as e:
        # Bubble up Photon status with some context
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Photon error: {e.response.text}",
        ) from e
    except httpx.RequestError as e:
        # Network / DNS / TLS errors end up here; this is what yields "Status code: (null)" in the browser
        raise HTTPException(status_code=502, detail=f"Photon unreachable: {e!s}")


if __name__ == "__main__":
    app.on_startup(startup)
    ui.run(
        title="PersonalizedHazardPrep - Survey",
        host="localhost",
        reload=False,
        storage_secret="atasdt",
    )
