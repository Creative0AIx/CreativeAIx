import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

from core.verification import apply_independent_check


class WorkbookGoal(unittest.TestCase):
    goal = 'Crie uma planilha Excel com as notas Ana 8, Bruno 6 e Carla 10 e uma linha "Média" com a média das notas.'

    def check(self, rows, goal=None):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'data.xlsx'
            wb = Workbook()
            for row in rows:
                wb.active.append(row)
            wb.save(path)
            wb.close()
            params = {'_source_request': goal or self.goal, 'manifest': {
                'sheets': [{'title': 'Sheet', 'rows': rows}]}}
            return apply_independent_check('create_workbook', params, {
                'success': True, 'verified': True, 'artifacts': {'files': [str(path)]}})

    def test_wrong_manifest_cannot_certify_itself(self):
        for rows in [
            [['Ana', 6], ['Bruno', 8], ['Carla', 10], ['Média', 8]],
            [['Ana', 8], ['Carla', 10], ['Média', 8]],
            [['Ana', 8], ['Bruno', 6], ['Carla', 10], ['Média', '=AVERAGE(B1:B2)']],
            [['Ana', 8], ['Bruno', 6], ['Carla', 10], ['Média', 9]],
            [['Ana', 8], ['Bruno', 6], ['Carla', 10], ['Ana', 5], ['Média', 8]],
        ]:
            with self.subTest(rows=rows):
                result = self.check(rows)
                self.assertFalse(result['verified'])
                self.assertTrue(result['false_success'])

    def test_correct_range_and_literal(self):
        for mean in ('=AVERAGE($B$2:$B$4)', 8):
            rows = [['Nome', 'Nota'], ['Carla', 10], ['Bruno', 6], ['Ana', 8], ['Média', mean]]
            self.assertTrue(self.check(rows)['verified'])

    def test_variation_and_formula_requirement(self):
        goal = 'Excel com notas Luís 7,5 e Lia 8,5 e média com fórmula'
        rows = [['Luís', 7.5], ['Lia', 8.5], ['Média', 8]]
        self.assertFalse(self.check(rows, goal)['verified'])
        rows[-1][-1] = '=AVERAGE(B1:B2)'
        self.assertTrue(self.check(rows, goal)['verified'])

    def step(self, first):
        return {"action": "create_workbook", "params": {"manifest": {
            "name": "notas", "sheets": [{"title": "Notas", "rows": [
                ["Nome", "Nota"], ["Ana", first], ["Bruno", 6], ["Carla", 10], ["Média", 8]]}]}}}

    def test_headless_original_goal_survives_shortened_plan(self):
        import os
        from unittest.mock import patch
        from core.headless import execute
        from core.lab_budget import Budget
        from core.task_ledger import LedgerUnavailable, TaskLedger
        base = Path(__file__).resolve().parents[1] / "memory" / "test_tmp"
        base.mkdir(parents=True, exist_ok=True)
        for first in (8, 9):
            with self.subTest(first=first), tempfile.TemporaryDirectory(dir=base) as tmp:
                root = Path(tmp)
                ledger = TaskLedger(root / "ledger")
                folder = root / "entrega"
                folder.mkdir()
                goal = self.goal.replace("Excel", f'Excel na pasta "{folder}"')
                request = {"goal": goal, "session": "s", "plan": {"subtasks": [
                    {"agent": "DATA", "task": "planilha", "steps": [self.step(first)]}]}}
                with patch.dict(os.environ, LOCALAPPDATA=str(root / "local"),
                                CREATIVE_AIX_ACTION_LOG=str(root / "a.jsonl")), patch(
                        "core.task_ledger.get_ledger", return_value=ledger):
                    budget = Budget(0, 600, 0, 0, lambda: False)
                    if first == 8:
                        self.assertEqual(execute(request, ledger, "t1", budget=budget)["status"], "verified")
                    else:
                        with self.assertRaisesRegex(LedgerUnavailable, "false_success"):
                            execute(request, ledger, "t1", budget=budget)
                self.assertEqual(len(list(folder.glob("*.xlsx"))), int(first == 8))

    def test_controller_blocks_wrong_data(self):
        from tests.test_task_ledger import ControllerIntegration
        from core.task_ledger import TaskLedger
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = TaskLedger(root / "ledger")
            step = self.step(9)
            book = Workbook()
            book.active.title = "Notas"
            for row in step["params"]["manifest"]["sheets"][0]["rows"]:
                book.active.append(row)
            path = root / "notas.xlsx"
            book.save(path)
            book.close()
            harness = ControllerIntegration("test_conventional_requests_run_three_graphs_through_shared_coordinator")
            harness.run_task([{"success": True, "verified": True, "artifacts": {"files": [str(path)]}}],
                             ledger, goal=self.goal, domain="DATA", steps=[step])
            task = ledger.load(ledger.task_ids()[0])
            self.assertNotEqual(task["state"], "completed")
            self.assertIn("B2", task["error"])
            import json
            from unittest.mock import patch
            from desktop.bridge_core import BridgeCore
            with patch("core.task_ledger.get_ledger", return_value=ledger):
                detail = json.loads(BridgeCore.historyDetail(None, ledger.task_ids()[0]))
            checks = detail["steps"][0]["requirements"]
            self.assertEqual([c["state"] for c in checks], ["refuted", "proved", "proved", "proved"])
            self.assertIn("B2", checks[0]["detail"])

    def test_ambiguous_request_is_not_a_proven_mismatch(self):
        result = self.check([["Ana", 8]], "notas Ana 8 e Ana 9 com média")
        self.assertEqual(result["status"], "uncertain")
        self.assertFalse(result["verified"])
        self.assertFalse(result["false_success"])
