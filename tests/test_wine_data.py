import tempfile
from pathlib import Path
import unittest

from analysis.generate_analysis import load_wines
from wine_data import normalize_grape


class GrapeNormalizationTests(unittest.TestCase):
    def test_labels_and_missing_values(self):
        self.assertEqual(normalize_grape("  MeRLoT "), "merlot")
        self.assertEqual(normalize_grape(" Pinot   Noir / Syrah "), "pinot noir / syrah")
        self.assertEqual(normalize_grape(None), "")

    def test_manual_csv_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wines.csv"
            path.write_text("Letter,Grape\nA,Merlot\nB,merlot\n", encoding="utf-8")
            self.assertEqual(load_wines(path)["Grape"].tolist(), ["merlot", "merlot"])


if __name__ == "__main__":
    unittest.main()
