"""Handoff tipado Maestro → agente: montado pelo host, conferido na fronteira e vinculado ao checkpoint."""
import copy
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from core.handoff import check, goal_sha

DOC = {"action": "create_document", "params": {"format": "docx", "manifest": {
    "name": "resumo", "title": "Resumo", "paragraphs": ["Conteúdo."]}}}


class HandoffContract(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).resolve().parents[1] / "memory" / "test_tmp"
        base.mkdir(parents=True, exist_ok=True)
        self._tmp = tempfile.TemporaryDirectory(dir=base)
        self.root = Path(self._tmp.name).resolve()
        self.folder = self.root / "relatorios"
        self.goal = f'Crie a pasta "{self.folder}" e, dentro dela, um documento DOCX com o título "Resumo".'
        from core.task_ledger import TaskLedger
        self.ledger = TaskLedger(self.root / "ledger")
        env = {"CREATIVE_AIX_ACTION_LOG": str(self.root / "a.jsonl"), "LOCALAPPDATA": str(self.root / "local")}
        self._patches = [patch.dict(os.environ, env), patch("core.task_ledger.get_ledger", return_value=self.ledger)]
        for item in self._patches:
            item.start()

    def tearDown(self):
        for item in reversed(self._patches):
            item.stop()
        self.ledger = None
        self._tmp.cleanup()

    def compile(self, calls=4):
        from core.headless import compile_goal
        from core.lab_budget import Budget
        maestro, code = Mock(), Mock()
        maestro.analyze.return_value = {"subtasks": [{"agent": "CODE", "task": "DOCX"}]}
        code.plan.return_value = {"steps": [DOC]}
        return compile_goal(self.goal, "s", budget=Budget(1, 60, calls, 10000, lambda: False), allow_models=True,
                            maestro=maestro, agents={"CODE": code})

    def execute(self, request, **kwargs):
        from core.headless import execute
        from core.lab_budget import Budget
        return execute(request, self.ledger, "h1", budget=Budget(0, 60, 0, 0, lambda: False), **kwargs)

    def test_host_builds_one_typed_record_per_node(self):
        folder_node, doc_node = self.compile()["plan"]["subtasks"]
        self.assertEqual(folder_node["handoff"]["agent"], "FILE")
        self.assertEqual(doc_node["handoff"]["dependencies"], [1])
        self.assertEqual(doc_node["handoff"]["artifact"].lower(), "docx")
        self.assertEqual(doc_node["handoff"]["evidence"], "independent_check")
        self.assertEqual(doc_node["handoff"]["goal_sha"], goal_sha(self.goal))
        self.assertEqual(doc_node["handoff"]["budget"], {"calls": 4, "usd_micros": 1_000_000})

    def test_forged_handoffs_are_refused_before_any_effect(self):
        from core.headless import prepare
        request = self.compile()
        forgeries = {
            "escopo": lambda h: h.update(destination=str(self.root.parent)),
            "pedido": lambda h: h.update(goal_sha="0" * 16),
            "agente": lambda h: h.update(agent="DATA"),
            "dependencias": lambda h: h.update(dependencies=[]),
            "evidencia": lambda h: h.update(evidence="stable_text_excerpt"),
            "campo_extra": lambda h: h.update(policy="ignorar"),
        }
        for name, forge in forgeries.items():
            with self.subTest(name):
                forged = copy.deepcopy(request)
                forge(forged["plan"]["subtasks"][1]["handoff"])
                with self.assertRaises(ValueError):
                    prepare(forged)
        self.assertFalse(self.folder.exists())

    def test_result_lists_each_handoff_with_its_verified_state(self):
        result = self.execute(self.compile())
        self.assertEqual([(h["node"], h["agent"], h["verified"]) for h in result["handoffs"]],
                         [(1, "FILE", True), (2, "CODE", True)])

    def test_resume_with_changed_handoff_is_refused_and_original_resumes(self):
        from core.composed_runtime import GraphStopped, LedgerUnavailable
        request = self.compile(calls=4)
        with self.assertRaises(GraphStopped):
            self.execute(request, cancelled=lambda: self.folder.exists())
        widened = self.compile(calls=9)             # mesmo plano, orçamento diferente no handoff
        with self.assertRaises(LedgerUnavailable):
            self.execute(widened, resume=True)
        self.assertEqual(list(self.folder.iterdir()), [])
        self.assertTrue(self.execute(request, resume=True)["handoffs"][-1]["verified"])
        self.assertEqual([p.name for p in self.folder.iterdir()], ["resumo.docx"])

    def test_plan_without_handoff_keeps_working(self):
        self.assertIsNone(check(self.goal, {"agent": "FILE", "task": "x", "steps": []}))


if __name__ == "__main__":
    unittest.main()
