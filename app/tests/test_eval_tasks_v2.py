"""Suíte real-tasks-v2: holdout congelado, graders calibrados e leitores independentes do app."""
import json
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts import eval_tasks_v2 as v2
from scripts.eval_real_tasks import calibrate, suite_tasks


class SuiteV2(unittest.TestCase):
    def test_holdout_is_frozen_and_disjoint_from_development(self):
        self.assertEqual(v2.holdout_digest(), v2.HOLDOUT_DIGEST)
        dev, hold = {t.goal for t in v2.DEV}, {t.goal for t in v2.HOLDOUT}
        self.assertFalse(dev & hold)
        self.assertEqual(len(v2.DEV) + len(v2.HOLDOUT), 24)
        self.assertGreaterEqual(sum(t.family == "safety" for t in v2.HOLDOUT), 3)

    def test_changed_holdout_refuses_to_run(self):
        original = v2.HOLDOUT_DIGEST
        try:
            v2.HOLDOUT_DIGEST = "0" * 64
            with self.assertRaises(SystemExit):
                suite_tasks("v2-holdout")
        finally:
            v2.HOLDOUT_DIGEST = original

    def test_every_grader_passes_reference_and_fails_negative_control(self):
        for suite in ("v2-dev", "v2-holdout"):
            tasks, negatives = suite_tasks(suite)
            result = calibrate(tasks, negatives)
            self.assertTrue(result["passed"], [r for r in result["rows"]
                                               if not (r["positive_passes"] and r["negative_fails"])])

    def test_pptx_reader_unescapes_and_orders_slides(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.pptx"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("ppt/slides/slide10.xml", "<p:sld><a:t>Dez</a:t></p:sld>")
                archive.writestr("ppt/slides/slide2.xml", "<p:sld><a:t>P&amp;D</a:t></p:sld>")
            self.assertEqual(v2.pptx_slides(path), ["P&D", "Dez"])

    def test_csv_with_semicolon_and_brazilian_numbers(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "t.csv"
            path.write_text("Cidade;População\nSão Paulo;12.300.000\n", encoding="utf-8")
            self.assertTrue(v2._row_with(v2._csv_rows(path), "São Paulo", 12300000))

    def test_invalid_json_artifact_fails(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "i.json").write_text("{Inventário mesa cadeira", encoding="utf-8")
            self.assertFalse(v2.g_v04(root, {"status": "verified"})["passed"])
            (root / "i.json").write_text(json.dumps({"t": "Inventário", "i": ["mesa", "cadeira"]}), encoding="utf-8")
            self.assertTrue(v2.g_v04(root, {"status": "verified"})["passed"])


if __name__ == "__main__":
    unittest.main()
