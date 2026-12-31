"""Run the wine tasting web app."""
import argparse
import os


def main():
    parser = argparse.ArgumentParser(description="Run the wine tasting app.")
    parser.add_argument("--event", default=os.environ.get("WINE_TASTING_EVENT", "test3"),
                        help="Event folder under data/ (default: test3)")
    parser.add_argument("--host", default="127.0.0.1", help="Server bind address")
    parser.add_argument("--port", type=int, default=8000, help="Server port")
    args = parser.parse_args()
    os.environ["WINE_TASTING_EVENT"] = args.event
    from wineapp.app import run_app

    run_app(host=args.host, port=args.port)


if __name__ == "__main__":
    main()
