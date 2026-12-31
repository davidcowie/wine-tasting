"""Integration tests using a temporary event directory."""
import importlib
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

web = importlib.import_module("wineapp.app")
analysis = importlib.import_module("analysis.generate_analysis")


class EventLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        event = root / "data" / "example"
        event.mkdir(parents=True)
        (root / "analysis").mkdir()
        paths = {
            "DATA_SUBFOLDER": "example", "DATA_DIR": str(event),
            "RESPONSES_FILE": str(event / "responses.csv"),
            "WINES_FILE": str(event / "wines.csv"),
            "REVEALED_FILE": str(event / "revealed.json"),
            "SETTINGS_FILE": str(event / "settings.json"),
            "SCORES_OUT": str(event / "wine_score_summary.csv"),
            "TASTER_STATS_OUT": str(event / "taster_stats.json"),
            "OVERALL_OUT": str(event / "overall_stats.json"),
        }
        patches = [patch.multiple(web, **paths),
                   patch.object(analysis, "__file__", str(root / "analysis" / "generate_analysis.py")),
                   patch.object(web.app, "run")]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)
        web.run_app()
        self.client = web.app.test_client()
        self.event = event

    def test_publish_once_and_reveal(self):
        c = self.client
        self.assertIn("/waiting/", c.get("/submit").location)
        c.post("/manage_reveal", data={"password": web.MANAGE_PASSWORD})
        form = {"letter": ["A"], "wine_name": ["Example wine"], "grape": ["  MeRLoT  "],
                "year": ["2020"], "price": ["15"], "abv": [""]}
        self.assertEqual(c.post("/host/wines", data=form).status_code, 302)
        self.assertEqual(web.load_wines().iloc[0]["Grape"], "merlot")
        self.assertIn("merlot", (self.event / "wines.csv").read_text(encoding="utf-8"))
        c.post("/host/event/open")
        with patch.object(web, "run_analysis", wraps=web.run_analysis) as calculate:
            c.post("/submit/Alice", data={"A": "7"})
            self.assertEqual(calculate.call_count, 0)
            self.assertIn("/waiting/", c.get("/taster/alice/").location)
            self.assertIn("/waiting/", c.get("/").location)
            self.assertIn("/waiting/", c.get("/exports/event.png").location)
            self.assertIn("/waiting/", c.get("/exports/taster/alice.png").location)
            c.post("/host/event/publish")
            self.assertEqual(calculate.call_count, 1)
            self.assertEqual(c.get("/taster/alice/").status_code, 200)
            self.assertEqual(c.get("/awards/").status_code, 200)
            for url in ("/exports/event.png", "/exports/taster/alice.png"):
                response = c.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.mimetype, "image/png")
                self.assertIn("attachment", response.headers["Content-Disposition"])
                with Image.open(BytesIO(response.data)) as image:
                    self.assertEqual(image.width, 1200)
                    image.verify()
            self.assertEqual(c.get("/exports/taster/unknown.png").status_code, 404)
            self.assertEqual(web.published_card_data("alice")["rows"][0]["label"], "A")
            c.post("/submit/Bob", data={"A": "8"})
            web.run_app()
            self.assertEqual(calculate.call_count, 1)
        stats = json.loads((self.event / "taster_stats.json").read_text())
        self.assertEqual(stats["Alice"]["personality"], ["Tasting participant"])
        self.assertEqual(web.response_count(), 1)
        c.post("/reveal_all")
        self.assertTrue(web.load_revealed()["A"])
        self.assertIn("Example wine", web.published_card_data("alice")["rows"][0]["label"])
        self.assertIn(b"Example wine - A", c.get("/taster/alice/").data)
        c.post("/host/event/complete")
        self.assertEqual(web.event_state(), "completed")
        self.assertEqual(c.get("/").status_code, 200)


if __name__ == "__main__":
    unittest.main()
