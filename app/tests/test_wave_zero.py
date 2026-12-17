"""Probes for the offline evaluation. No model or live desktop required."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


class WaveZeroTests(unittest.TestCase):
    def test_long_chat_keeps_outcomes_separate(self):
        from core.session import Session
        session = Session()
        for i in range(40):
            session.add_turn(f"tema {i}", f"tema {i}", "chat", [], True, "")
        session.add_turn("abrir", "abrir projeto azul", "new", ["FILE"], False, "erro")
        session.add_turn("oi", "conversa sem efeito", "chat", [], True, "")
        self.assertNotIn("conversa sem efeito", session.done_log())
        self.assertIn("abrir projeto azul", session.context_block(4800))
        self.assertIn("[falhou]", session.context_block(4800))

    def test_twenty_step_contract_recovers_prefix(self):
        from core.conventional_resume import analyze, record_graph
        from core.node_progress import record_contract, record_receipt, restore_step
        from core.task_ledger import TaskLedger
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = TaskLedger(root / "ledger")
            task = "20261215_103000_abcd"
            goal = "Criar vinte pastas"
            steps = [{"action": "create_folder", "params": {"path": str(root / str(i))}}
                     for i in range(20)]
            ledger.begin(task, goal, session_id="A")
            record_graph(ledger, task, [{"agent": "FILE", "task": goal}])
            record_contract(ledger, task, 1, steps, "A", "FILE")
            ledger.checkpoint(task, 1, None, "ready")
            for index, step in enumerate(steps[:12], 1):
                ledger.step_started(task, index, "FILE", step["action"], step["params"], node=1)
                Path(step["params"]["path"]).mkdir()
                record_receipt(ledger, task, 1, index, index, steps, {
                    "success": True, "verified": True, "evidence_level": 3, "complete": True})
            ledger._write(task, {"type": "interrupted"}, required=True)
            recovered = analyze(TaskLedger(root / "ledger"), task, session="A")
            self.assertTrue(recovered.resumable, recovered.reason)
            for index in range(1, 13):
                self.assertTrue(restore_step(recovered.prefixes[1], steps, index)["verified"])
            self.assertFalse((root / "12").exists())
            (root / "5").rmdir()
            self.assertFalse(analyze(ledger, task, session="A").resumable)
