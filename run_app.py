from nicegui import ui, app
from survey.main import startup
import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Prolific Survey NiceGUI app")
    parser.add_argument("--host", default="localhost", help="Host interface to bind")
    parser.add_argument("--port", type=int, default=8080, help="Port to listen on")
    # Python 3.9+: gives you --reload / --no-reload
    parser.add_argument(
        "--reload",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Enable auto-reload (use --no-reload to disable)",
    )
    parser.add_argument(
        "--storage-secret", default="atasdt", help="NiceGUI storage_secret"
    )
    args = parser.parse_args()

    app.on_startup(startup)
    try:
        ui.run(
            title="PersonalizedHazardPrep - Survey",
            host=args.host,
            port=args.port,
            reload=args.reload,
            storage_secret=args.storage_secret,
        )
    except KeyboardInterrupt:
        # clean, no traceback
        print("\n[CTRL+C] Shutting down gracefully…")


if __name__ in {"__main__", "__mp_main__"}:
    main()
