# survey/theme.py
from contextlib import contextmanager
from nicegui import ui, app

from survey.db import get_db
import survey.config as config

PALETTE = {
    "primary": "#2563EB",  # blue-600
    "secondary": "#10B981",  # emerald-500
    "accent": "#111827",  # gray-900
    "positive": "#10B981",
    "negative": "#EF4444",
    "info": "#0EA5E9",
    "warning": "#F59E0B",
}

SYSTEM_FONT_STACK = (
    "system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, "
    "Apple Color Emoji, Segoe UI Emoji, Segoe UI Symbol, Noto Color Emoji, sans-serif"
)

# Base styles (needs f-string for SYSTEM_FONT_STACK)
GLOBAL_CSS = f"""
:root {{
  --page-bg: #FAFAFB;
  --page-fg: #111827;
  --muted-fg: #6B7280;
}}

html, body {{
  height: 100%;
  background: var(--page-bg);
  color: var(--page-fg);
  font-family: {SYSTEM_FONT_STACK};
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}}

/* Radio grid helpers (for non-matrix radio_group) */
.radio-grid .q-option {{
  width: 100%;
  align-items: flex-start;
}}
.radio-grid .q-option__label {{
  white-space: normal;
  line-height: 1.2;
}}
"""

# Matrix-specific rules appended as a plain string (no brace escaping needed)
GLOBAL_CSS += """
/* Likert matrix: container-query driven swap */
.likert-cq {
  container-type: inline-size;
  container-name: likert;
}

/* BASELINE (wide containers): show matrix, hide stacked */
.likert-cq .likert-matrix { display: grid !important; }
.likert-cq .likert-stack  { display: none !important; }

/* FLIP when container is narrow (tune 960px) */
@container likert (max-width: 960px) {
  .likert-cq .likert-matrix { display: none !important; }
  .likert-cq .likert-stack  { display: flex !important; }
}

/* Hide option labels ONLY in the matrix view on md+ */
@media (min-width: 768px) {
  .likert-matrix .q-option__label,
  .likert-matrix .q-radio__label { display: none !important; }
  .likert-matrix .q-option,
  .likert-matrix .q-radio { justify-content: center; }
}
"""

# HEADER_FOOTER_PAD = 'px-3 md:px-4 lg:px-6'
# CONTAINER_CLASSES = 'max-w-6xl w-full mx-auto px-2 md:px-4 lg:px-6 py-4 md:py-6 gap-4'
HEADER_FOOTER_PAD = "px-2 md:px-3 lg:px-4"  # narrower header/footer padding
# CONTAINER_CLASSES = "max-w-7xl w-full mx-auto px-2 md:px-3 lg:px-4 py-4 md:py-5 gap-4"  # wider container, slimmer padding
CONTAINER_CLASSES = (
    "max-w-screen-2xl w-full mx-auto " "px-2 md:px-3 lg:px-2 " "py-4 md:py-5 gap-4"
)


@contextmanager
def frame():
    ui.colors(**PALETTE)
    ui.add_css(GLOBAL_CSS)

    def abort_survey():
        session_id = app.storage.browser["SESSION_ID"]
        with get_db(config.DATABASE_PATH) as db:
            # set once per connection/engine
            db.execute("PRAGMA foreign_keys=ON")

            db.execute(
                "DELETE FROM sessions WHERE session_id = :sid",
                {"sid": session_id},
            )
            db.commit()
        ui.navigate.to("/debrief")

    # Header
    with ui.header().classes(f"bg-primary text-white {HEADER_FOOTER_PAD}"):
        with ui.row().classes("w-full items-center justify-between"):
            with ui.row().classes("items-center gap-2"):
                ui.icon("sym_o_shield_moon").classes("text-xl md:text-2xl")
                ui.label("PersonalizedHazardPrep").classes(
                    "text-xl md:text-2xl font-semibold tracking-tight"
                )
            with ui.row().classes("items-center gap-3"):
                # ui.label('Prestudy').classes('text-sm md:text-base opacity-90')
                ui.separator().props("vertical").classes(
                    "h-5 opacity-30 mx-1 hidden md:block"
                )

                abort_dlg = ui.dialog()
                with abort_dlg, ui.card().classes("w-[min(90vw,28rem)]"):
                    ui.label("Confirm Abort").classes("text-lg font-semibold")
                    ui.label(
                        "Are you sure that you want to abort the survey? "
                        "All data will be deleted!"
                    ).classes("mt-2")
                    with ui.row().classes("justify-end mt-4"):
                        ui.button("Close", on_click=abort_dlg.close).props(
                            "color=primary unelevated"
                        )
                        ui.button("Confirm", on_click=abort_survey).props(
                            "color=negative unelevated"
                        )

                help_dlg = ui.dialog()
                with help_dlg, ui.card().classes("w-[min(90vw,28rem)]"):
                    ui.label("About this survey").classes("text-lg font-semibold")
                    ui.label(
                        "This study explores disaster risk awareness and preparedness. "
                        "Your responses are anonymous and help improve public readiness."
                    ).classes("mt-2")
                    with ui.row().classes("justify-end mt-4"):
                        ui.button("Close", on_click=help_dlg.close).props(
                            "color=primary unelevated"
                        )
                ui.button(icon="sym_o_logout", on_click=lambda: abort_dlg.open()).props(
                    "flat round dense color=white"
                )
                ui.button(icon="sym_o_help", on_click=lambda: help_dlg.open()).props(
                    "flat round dense color=white"
                )

    # Main container
    with ui.column().classes(CONTAINER_CLASSES):
        yield

    # Footer (dark bg, white text)
    with ui.footer().classes(
        f'bg-[{PALETTE["accent"]}] text-white {HEADER_FOOTER_PAD}'
    ):
        with ui.row().classes(
            "w-full items-center justify-between text-white/90 text-sm"
        ):
            ui.label("© 2025 HazardPrep")
            # with ui.row().classes("items-center gap-4"):
            #    ui.link("Privacy", "#").classes("text-white/90 hover:text-white")
            #    ui.link("Terms", "#").classes("text-white/90 hover:text-white")
