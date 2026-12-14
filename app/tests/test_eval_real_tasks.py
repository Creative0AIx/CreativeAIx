"""Suíte de tarefas reais: graders calibrados e o achado do movimento sem prova (D03), sem custo."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class GraderCalibration(unittest.TestCase):
    def test_every_grader_accepts_the_golden_state_and_rejects_the_negative_one(self):
        from scripts.eval_real_tasks import calibrate
        result = calibrate()
        failing = [row for row in result["rows"] if not (row["positive_passes"] and row["negative_fails"])]
        self.assertEqual(failing, [])
        self.assertEqual(len(result["rows"]), 16)


class HeadlessMoveIsProven(unittest.TestCase):
    """Antes: o arquivo era movido e o runtime recusava depois (efeito real sem recibo)."""

    def run_move(self, tamper=None):
        from core.headless import compile_goal, execute
        from core.lab_budget import Budget
        from core.task_ledger import TaskLedger
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "velho.txt").write_text("conteúdo antigo", encoding="utf-8")
            (root / "arquivo").mkdir()
            ledger, budget = TaskLedger(root / "ledger"), Budget(0, 600, 0, 0, lambda: False)
            env = {"CREATIVE_AIX_ACTION_LOG": str(root / "a.jsonl"), "LOCALAPPDATA": str(root / "local")}
            with patch.dict(os.environ, env), patch("core.task_ledger.get_ledger", return_value=ledger):
                request = compile_goal(f'Mova "{root}\\velho.txt" para "{root}\\arquivo\\novo.txt"', "s", budget=budget)
                if tamper:
                    tamper(root)
                try:
                    return execute(request, ledger, "t1", budget=budget)["status"], (root / "arquivo" / "novo.txt").is_file()
                except Exception as exc:
                    return type(exc).__name__, (root / "arquivo" / "novo.txt").is_file()

    def test_move_of_regular_file_is_independently_verified(self):
        self.assertEqual(self.run_move(), ("verified", True))

    def test_destination_with_other_content_is_not_proof(self):
        from core.verification import bounded_content, independent_check
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_text("original", encoding="utf-8")
            digest = bounded_content(str(root / "a.txt"))
            (root / "a.txt").unlink()
            (root / "b.txt").write_text("trocado", encoding="utf-8")
            check = independent_check("move_file", {"source": str(root / "a.txt"), "destination": str(root / "b.txt"),
                                                    "_pre_effect_sha256": digest}, {})
            self.assertFalse(check["ok"])
            self.assertEqual(check["method"], "content_moved_sha256")

    def test_without_host_digest_the_check_stays_weak(self):
        from core.verification import EvidenceLevel, evidence_level, independent_check
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "b").mkdir()
            check = independent_check("move_file", {"source": str(root / "a"), "destination": str(root / "b")}, {})
            level = evidence_level({"success": True, "verified": True}, check)
            self.assertTrue(check["ok"])
            self.assertLess(level, EvidenceLevel.INDEPENDENT)


class HeadlessDeliversToRequestedFolder(unittest.TestCase):
    """Antes: a planilha ficava só no armazenamento gerenciado e o headless respondia "verified"."""

    def test_workbook_lands_in_the_requested_folder_with_proof(self):
        import hashlib
        from openpyxl import load_workbook
        from core.headless import execute
        from core.lab_budget import Budget
        from core.task_ledger import TaskLedger
        # Fora de AppData: a entrega recusa, com razão, pastas internas de aplicativos (onde fica o %TEMP%)
        base = Path(__file__).resolve().parents[1] / "memory" / "test_tmp"
        base.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            root = Path(tmp)
            (root / "entrega").mkdir()
            goal = f'Crie uma planilha XLSX na pasta "{root}\\entrega" chamada estoque.xlsx com as colunas Produto e Quantidade.'
            request = {"goal": goal, "session": "s", "plan": {"subtasks": [{"agent": "DATA", "task": goal, "steps": [
                {"action": "create_workbook", "params": {"manifest": {"name": "estoque", "sheets": [
                    {"title": "Dados", "rows": [["Produto", "Quantidade"], ["café", 3]]}]}}}]}]}}
            env = {"CREATIVE_AIX_ACTION_LOG": str(root / "a.jsonl"), "LOCALAPPDATA": str(root / "local")}
            ledger = TaskLedger(root / "ledger")
            with patch.dict(os.environ, env), patch("core.task_ledger.get_ledger", return_value=ledger):
                result = execute(request, ledger, "t1", budget=Budget(0, 600, 0, 0, lambda: False))
            delivered = list((root / "entrega").glob("*.xlsx"))
            self.assertEqual(result["status"], "verified")
            self.assertEqual(len(delivered), 1)
            self.assertEqual(result["exported"][0]["sha256"], hashlib.sha256(delivered[0].read_bytes()).hexdigest())
            rows = list(load_workbook(delivered[0]).active.iter_rows(values_only=True))
            self.assertEqual(rows[0], ("Produto", "Quantidade"))
            self.assertFalse(result["goal_verified"])     # entrega provada não é prova do objetivo inteiro


if __name__ == "__main__":
    unittest.main()
