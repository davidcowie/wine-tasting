"""Check event selection without starting a server or writing event data."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]

# Replace only the server entry point until main has resolved its arguments.
CHECK = """
import importlib, json, runpy, sys, types
stub = types.ModuleType("wineapp.app")
def run_app(**kwargs):
    del sys.modules["wineapp.app"]
    web = importlib.import_module("wineapp.app")
    analysis = importlib.import_module("analysis.generate_analysis")
    from unittest.mock import patch
    with patch.object(analysis, "load_responses", side_effect=RuntimeError) as load:
        try:
            analysis.run_analysis()
        except RuntimeError:
            pass
    print(json.dumps([web.DATA_SUBFOLDER, str(web.DATA_DIR), str(load.call_args.args[0])]))
stub.run_app = run_app
sys.modules["wineapp.app"] = stub
runpy.run_module("main", run_name="__main__")
"""


class EventConfigTests(unittest.TestCase):
    def test_cli_environment_and_default(self):
        for env_event, args, expected in (
            (None, [], "test3"),
            ("env_event", [], "env_event"),
            ("env_event", ["--event", "cli_event"], "cli_event"),
            (None, ["--event", "cli_event"], "cli_event"),
            (None, ["--event", "2027-1"], "2027-1"),
            (None, ["--event", "First Wine Tasting"], "First Wine Tasting"),
        ):
            with self.subTest(env=env_event, args=args):
                env = os.environ.copy()
                env.pop("WINE_TASTING_EVENT", None)
                if env_event:
                    env["WINE_TASTING_EVENT"] = env_event
                result = subprocess.run([sys.executable, "-c", CHECK, *args], cwd=ROOT,
                                        env=env, text=True, capture_output=True, check=True)
                name, web_dir, analysis_file = json.loads(result.stdout)
                self.assertEqual(name, expected)
                self.assertEqual(Path(web_dir).resolve(), ROOT / "data" / expected)
                self.assertEqual(Path(analysis_file).resolve(), ROOT / "data" / expected / "responses.csv")


if __name__ == "__main__":
    unittest.main()
