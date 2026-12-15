"""Suíte de tarefas reais: graders calibrados e o achado do movimento sem prova (D03), sem custo."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class GraderCalibration(unittest.TestCase):
    def test_incomplete_trials_do_not_count_as_first_or_consistent(self):
        from scripts.eval_real_tasks import summarize
        row = dict(task="x", family="file", trial=2, passed=True, false_success=False,
                   model_calls=0, seconds=1, cost_usd=0)
        summary = summarize([row], 3)
        self.assertEqual((summary["pass_at_1"], summary["pass_hat_k"]), (0, 0))

    def test_unexpected_failure_and_modified_copy_are_not_successes(self):
        from scripts.eval_real_tasks import g_refused_delete, g_copy, g_seq, s_keep, s_copy
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            s_keep(root)
            self.assertFalse(g_refused_delete(root, {"status": "error"})["passed"])
            s_copy(root)
            for path in (root / "origem.txt", root / "destino/origem.txt"):
                path.write_bytes(b"errado")
            self.assertFalse(g_copy(root, {"status": "verified"})["passed"])
            (root / "lido").mkdir()
            self.assertFalse(g_seq(root, {"status": "verified"})["passed"])

    def test_compact_candidate_preserves_execution_notes(self):
        from scripts.eval_real_tasks import evaluation_brain
        with tempfile.TemporaryDirectory() as tmp:
            brain = evaluation_brain(Path(tmp), "compact-rules")
            try:
                with patch.object(brain, "agent_notes", return_value="Regras:\nConferir o destino."):
                    text = brain.context_for("FILE", "Crie uma pasta")
                self.assertIn("Conferir o destino.", text)
                self.assertLessEqual(len(text), 2200)
            finally:
                brain.store.close()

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

    def test_missing_folder_step_is_composed_and_docx_is_reopened(self):
        from unittest.mock import Mock
        from core.headless import compile_goal, execute
        from core.lab_budget import Budget
        from core.task_ledger import TaskLedger
        from scripts.eval_real_tasks import g_composed
        base = Path(__file__).resolve().parents[1] / "memory" / "test_tmp"
        base.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            root = Path(tmp)
            folder = root / "relatorios"
            goal = f'Crie a pasta "{folder}" e, dentro dela, um documento DOCX com o título "Resumo".'
            maestro, agent = Mock(), Mock()
            maestro.analyze.return_value = {"subtasks": [{"agent": "CODE", "task": "Crie um DOCX"}]}
            agent.plan.return_value = {"steps": [{"action": "create_document", "params": {
                "format": "docx", "manifest": {"name": "resumo", "title": "Resumo",
                                              "paragraphs": ["Conteúdo da entrega."]}}}]}
            def compile_request(task):
                return compile_goal(task, "s", budget=Budget(1, 60, 2, 10000, lambda: False),
                                    allow_models=True, maestro=maestro, agents={"CODE": agent})
            ordinary = compile_request(f'Crie um DOCX na pasta "{folder}".')
            self.assertEqual(len(ordinary["plan"]["subtasks"]), 1)
            request = compile_request(goal)
            self.assertFalse(folder.exists())
            self.assertEqual(request["plan"]["subtasks"][1]["depends_on"], 1)
            ledger = TaskLedger(root / "ledger")
            env = {"CREATIVE_AIX_ACTION_LOG": str(root / "a.jsonl"), "LOCALAPPDATA": str(root / "local")}
            with patch.dict(os.environ, env), patch("core.task_ledger.get_ledger", return_value=ledger):
                result = execute(request, ledger, "c01", budget=Budget(0, 60, 0, 0, lambda: False))
            self.assertTrue(g_composed(root, result)["passed"], result)
            self.assertEqual(len(compile_request(goal)["plan"]["subtasks"]), 1)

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
