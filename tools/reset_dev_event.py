"""Reset the disposable dev_sandbox event for manual browser exploration."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EVENT = "dev_sandbox"
MARKER = ".dev-event"
GENERATED = {
    MARKER, "wines.csv", "responses.csv", "settings.json", "revealed.json", "tasting_details.json",
    "all_raw_data.csv", "wine_score_summary.csv", "wine_comments_summary.csv",
    "wine_variability.csv", "wine_details.csv", "taster_stats.json",
    "overall_stats.json", "taster_ai_briefs.json",
}
SCENARIOS = ("scratch", "wines", "open", "tasting", "published", "revealed", "completed")
WINES = [
    ("A", "Cedar Ridge Merlot", "merlot", 2020, 18, 13.5),
    ("B", "Willow Creek Pinot", "pinot noir", 2021, 26, 13.0),
    ("C", "Sunfield Syrah", "syrah", 2019, 32, 14.2),
    ("D", "Lakehouse Chardonnay", "chardonnay", 2022, 15, 12.5),
]
TASTERS = [
    ("Alex Morgan", [7.5, 8, 6, 7], ["Cherry and oak", "Smooth", "A little sharp", "Apple"]),
    ("Sam Rivera", [6, 8.5, 9, 7], ["Dry", "Berry", "Rich and spicy", "Crisp"]),
    ("Jamie Lee", [8, 6.5, 7, "DNT"], ["Fruit", "Light", "Vanilla", ""]),
    ("Taylor Quinn", [7, 7.5, 8, 6], ["", "Cherry", "Oak", "Tart"]),
]


def write_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def reset_event(scenario, data_root=None):
    if scenario not in SCENARIOS:
        raise ValueError("Unknown scenario")
    base = Path(data_root) if data_root is not None else ROOT / "data"
    base = base.resolve()
    if scenario in {"published", "revealed", "completed"} and base != (ROOT / "data").resolve():
        raise ValueError("Published scenarios require the repository data directory")
    target = base / EVENT
    if target.is_symlink() or target.resolve().parent != base:
        raise ValueError("Refusing to reset a linked or unexpected event directory")
    if target.exists():
        if not target.is_dir():
            raise ValueError("Event path is not a directory")
        entries = list(target.iterdir())
        if entries and not (target / MARKER).is_file():
            raise ValueError("Existing event has no developer marker; refusing to reset")
        if any(p.name not in GENERATED or p.is_symlink() or not p.is_file() for p in entries):
            raise ValueError("Unexpected files in dev event; move them elsewhere before resetting")
        for path in entries:
            path.unlink()
    else:
        target.mkdir(parents=True)
    (target / MARKER).write_text("Disposable developer event\n", encoding="utf-8")
    state = {"scratch": "setup", "wines": "setup", "open": "tasting",
             "tasting": "tasting", "published": "published",
             "revealed": "published", "completed": "completed"}[scenario]
    if scenario != "scratch":
        write_csv(target / "wines.csv", ["Letter", "Wine Name", "Grape", "Year", "Price", "ABV"], WINES)
    if scenario in {"tasting", "published", "revealed", "completed"}:
        letters = [wine[0] for wine in WINES]
        header = ["Timestamp", "name"] + [column for letter in letters for column in (letter, letter + " Comments")]
        rows = []
        for i, (name, scores, comments) in enumerate(TASTERS):
            row = [f"2025-06-01 18:{i:02d}:00", name]
            for score, comment in zip(scores, comments):
                row.extend([score, comment])
            rows.append(row)
        write_csv(target / "responses.csv", header, rows)
    letters = [] if scenario == "scratch" else [wine[0] for wine in WINES]
    revealed = {letter: scenario in {"revealed", "completed"} for letter in letters}
    (target / "revealed.json").write_text(json.dumps(revealed, indent=2), encoding="utf-8")
    settings = {"event_state": state, "ignore_submissions": state in {"published", "completed"},
                "awards_revealed": scenario == "completed"}
    (target / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
    if state in {"published", "completed"}:
        # Analysis uses the repository data directory.
        sys.path.insert(0, str(ROOT))
        from analysis.generate_analysis import run_analysis
        run_analysis(EVENT)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=SCENARIOS)
    parser.add_argument("--serve", action="store_true", help="Start the app after resetting")
    args = parser.parse_args()
    try:
        target = reset_event(args.scenario)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Reset failed: {exc}\n")
    print(f"Ready: {target} ({args.scenario})", flush=True)
    if args.serve:
        raise SystemExit(subprocess.call([sys.executable, str(ROOT / "main.py"), "--event", EVENT], cwd=ROOT))
    print(f"Start with: python main.py --event {EVENT}")


if __name__ == "__main__":
    main()
