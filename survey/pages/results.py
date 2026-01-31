from nicegui import ui, app
import asyncio
from openai import AsyncOpenAI
from ollama import AsyncClient as OllamaAsyncClient  # new

from survey import config
from survey import theme
from survey.address_anonymizer import build_street_patterns, anonymize_text
from survey.pages.consent import PAGE_PROGRESS
from survey.ui_helpers import group_card, progress_reroute, validate_user
from survey.db import get_db, check_user, save_hazard_info

PAGE_PROGRESS = 3


def create() -> None:
    @ui.page("/results", response_timeout=15.0)
    async def results_page() -> None:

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
            with group_card("Results", icon=""):

                ui.label(
                    "In the following, we will compile personalized natural hazards preparation information for you. "
                    "Please be patient as this might take a few minutes."
                )
                ui.label(
                    "Please read it carefully to evaluate its relevance and usefulness."
                )
                output = ui.markdown("")
                spinner = ui.spinner(type="dots").props("size=md")
                spinner.set_visibility(True)

                session_id = app.storage.browser["SESSION_ID"]

                def copy_output() -> None:
                    # uses NiceGUI's clipboard helper
                    ui.clipboard.write(output.content)
                    ui.notify("Copied to clipboard", position="top-right")

                def download_output() -> None:
                    # ui.download can take raw bytes or a path/URL
                    ui.download(
                        output.content.encode("utf-8"),
                        filename="hazard_information.md",
                    )

                def continue_action() -> None:
                    with get_db(config.DATABASE_PATH) as conn:
                        conn.execute(
                            "UPDATE sessions SET progress=4 WHERE session_id=?",
                            (session_id,),
                        )
                    ui.navigate.to("/poststudy")

                with ui.row().classes("items-center gap-2"):
                    copy_btn = ui.button(
                        "Copy Info", icon="content_copy", on_click=copy_output
                    )
                    copy_btn.set_visibility(False)
                    copy_btn.disable()

                    download_btn = ui.button(
                        "Download Info", icon="download", on_click=download_output
                    )
                    download_btn.set_visibility(False)
                    download_btn.disable()

                    continue_btn = ui.button("Continue", on_click=continue_action)
                    continue_btn.set_visibility(False)
                    continue_btn.disable()

                # Capture NiceGUI client for later background use
                page_client = (
                    ui.context.client
                )  # capture while we're in the page context

                # LLM client
                if config.LLM_INFERENCE.lower() == "ukp":
                    llm_client = OllamaAsyncClient(host="http://10.167.31.201:11434")
                else:
                    llm_client = AsyncOpenAI(
                        api_key=config.OPENAI_API_KEY, base_url=config.OPENAI_BASE_URL
                    )

                # Wait for client to connect to access tab storage
                await page_client.connected(timeout=30.0)
                streets = app.storage.tab.get("STREETS", [])

                async def stream_generation(prompt_text: str) -> None:
                    if not prompt_text:
                        spinner.set_visibility(False)
                        return

                    # 1) wait for websocket, but outside page build time
                    try:
                        await page_client.connected(timeout=30.0)
                    except TimeoutError:
                        # client never fully connected; nothing to do
                        return

                    try:
                        # 2) stream depending on backend
                        if config.LLM_INFERENCE.lower() == "ukp":
                            # Async Ollama streaming
                            message = {"role": "user", "content": prompt_text}
                            chat = await llm_client.chat(
                                model=config.LLM_MODEL,
                                messages=[message],
                                stream=True,
                            )
                            async for part in chat:
                                if not page_client.has_socket_connection:
                                    break
                                token = part["message"]["content"]
                                with page_client:
                                    output.set_content(output.content + token)
                                    ui.run_javascript(
                                        "window.scrollTo(0, document.body.scrollHeight)"
                                    )
                                await asyncio.sleep(0)
                        else:
                            # OpenAI streaming
                            stream = await llm_client.responses.create(
                                model=config.LLM_MODEL,
                                input=prompt_text,
                                stream=True,
                                store=False,
                            )
                            async for event in stream:
                                if not page_client.has_socket_connection:
                                    break

                                if (
                                    getattr(event, "type", None)
                                    == "response.output_text.delta"
                                ):
                                    delta = event.delta or ""
                                    with page_client:
                                        output.set_content(output.content + delta)
                                        ui.run_javascript(
                                            "window.scrollTo(0, document.body.scrollHeight)",
                                        )
                                    await asyncio.sleep(0)
                                elif getattr(event, "type", None) == "error":
                                    with page_client:
                                        ui.notify(
                                            f"OpenAI error: {getattr(event, 'error', '')}",
                                            color="negative",
                                        )
                                    break

                        # 3) post-processing & DB save
                        if not page_client.has_socket_connection:
                            return  # user left, skip UI changes

                        hazard_info = output.content
                        prompt = prompt_text
                        patterns = build_street_patterns(streets)
                        prompt = anonymize_text(prompt, patterns)
                        hazard_info = anonymize_text(hazard_info, patterns)

                        with get_db(config.DATABASE_PATH) as conn:
                            session_id = app.storage.browser["SESSION_ID"]
                            save_hazard_info(conn, session_id, prompt, hazard_info)

                        # 4) final UI updates
                        with page_client:
                            for btn in (copy_btn, download_btn, continue_btn):
                                btn.set_visibility(True)
                                btn.enable()

                    except Exception as e:
                        if page_client.has_socket_connection:
                            with page_client:
                                ui.notify(
                                    f"Failed to generate/save result: {e}",
                                    color="negative",
                                )
                    finally:
                        if page_client.has_socket_connection:
                            with page_client:
                                spinner.set_visibility(False)

                # ---------- load prompt FIRST; only schedule streaming on success ----------
                try:
                    session_id = str(app.storage.browser["SESSION_ID"])
                except KeyError:
                    spinner.set_visibility(False)
                    ui.notify("Missing session. Please start over.", color="negative")
                    return

                conn = get_db(config.DATABASE_PATH)
                if "PROMPT" in app.storage.tab:
                    prompt_text = app.storage.tab["PROMPT"]
                else:
                    prompt_text = ""
                # prompt_text = load_prompt(conn, session_id)

                if not prompt_text:
                    print(
                        f"No prompt text found in browser storage for pid {pid}, session_id {session_id}"
                    )
                    spinner.set_visibility(False)
                    with get_db(config.DATABASE_PATH) as conn:
                        session_id = app.storage.browser["SESSION_ID"]
                        conn.execute(
                            "UPDATE sessions SET progress=2 WHERE session_id=?",
                            (session_id,),
                        )
                    ui.notify(f"Please reload the page", color="negative")
                    return

                # Schedule ONLY now, and pass the prompt explicitly (no stale closure)
                ui.timer(
                    0.05,
                    lambda: asyncio.create_task(stream_generation(prompt_text)),
                    once=True,
                )
