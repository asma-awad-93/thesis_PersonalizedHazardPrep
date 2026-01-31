# pages/home.py
from nicegui import ui
from survey import theme


def create() -> None:
    @ui.page("/")
    def index():
        with theme.frame():
            ui.markdown(
                """
                # Welcome to PersonalizedHazardPrep

                ##### Please use a laptop to complete this survey. When you’re ready, click the button below to begin.
                """
            ).classes("prose max-w-none")

            ui.button(
                "Start survey",
                on_click=lambda: ui.navigate.to("/start-local"),
            ).props("color=primary unelevated size=lg").classes("w-full mt-2")
