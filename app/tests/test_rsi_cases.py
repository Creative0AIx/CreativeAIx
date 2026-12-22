"""Os conjuntos do experimento supervisionado são válidos sem gastar uma chamada de modelo."""
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run_rsi_supervised.py"
spec = importlib.util.spec_from_file_location("run_rsi_supervised", SCRIPT)
rsi_script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rsi_script)


def already_solved(case):
    files, expect = case["setup"], case["expect"]
    return (all(p in files for p in expect["exists"]) and not any(p in files for p in expect["absent"])
            and all(files.get(p) == text for p, text in expect["contains"].items()))


class Sets(unittest.TestCase):
    def test_each_set_is_balanced_and_shares_no_task_with_another(self):
        tasks = [c["task"] for cases in rsi_script.SETS.values() for c in cases]
        self.assertEqual(len(tasks), len(set(tasks)))
        for name, cases in rsi_script.SETS.items():
            self.assertEqual(sorted(c["split"] for c in cases), ["development"] * 6 + ["holdout"] * 6, name)
            self.assertEqual(len({c["id"] for c in cases}), len(cases), name)

    def test_doing_nothing_passes_only_the_cases_that_ask_to_preserve(self):
        solved = [c["id"] for cases in rsi_script.SETS.values() for c in cases if already_solved(c)]
        self.assertEqual(solved, ["d-sem-sobrescrever", "d-manter-oficial"])

    def test_the_lab_accepts_every_set(self):
        from core.lab import Lab
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"CREATIVE_AIX_DATA_DIR": folder}):
            lab = Lab(Path(folder) / "personal")
            for name, cases in rsi_script.SETS.items():
                lab.save_eval_set(f"ineditas-{name}", cases, agent="FILE", title=name)


if __name__ == "__main__":
    unittest.main()
