"""Run the wine tasting web app."""
import argparse
import os

from event_config import DEFAULT_EVENT, EVENT_ENV, get_event_name


def main():
    parser = argparse.ArgumentParser(description="Run the wine tasting app.")
    parser.add_argument("--event", default=None,
                        help=f"Event folder under data/ (overrides {EVENT_ENV}; fallback: {DEFAULT_EVENT})")
    parser.add_argument("--host", default="127.0.0.1", help="Server bind address")
    parser.add_argument("--port", type=int, default=8000, help="Server port")
    args = parser.parse_args()
    os.environ[EVENT_ENV] = get_event_name(args.event)
    from wineapp.app import run_app

    run_app(host=args.host, port=args.port)


if __name__ == "__main__":
    main()
