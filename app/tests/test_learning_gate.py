"""O que pode virar aprendizado: parar, recusar ou estourar limite nao desensina um plano (fluxo real do controlador,
agentes simulados, sem modelo)."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import goal, memory_gate, suggestions
from tests import test_follow_through as flow

REFUSED = {"success": False, "status": "rejected", "result": "a pessoa recusou"}
BROKEN = {"success": False, "status": "failed", "result": "o aplicativo nao abriu"}


class ControllerGate(unittest.TestCase):
    run_request = flow.FollowThroughTest.run_request

    def lessons(self, results, **extra):
        """Chamadas ao passo de aprendizado numa execução real do controlador."""
        with patch.object(flow.Controller, "_learn_from_run", autospec=True, return_value=None) as learn:
            self.run_request([flow.act("abrir o editor"), flow.answer("Não consegui abrir.")], results, **extra)
        return learn.call_args_list

    def test_refusal_by_the_person_teaches_nothing(self):
        calls = self.lessons([REFUSED])
        self.assertEqual(self.entries[0]["outcome"], "policy_stop")
        self.assertEqual(calls, [])

    def test_stopping_the_task_teaches_nothing(self):
        calls = self.lessons([BROKEN], during=lambda c: c._cancel_event.set())
        self.assertEqual(self.entries[0]["outcome"], "cancelled")
        self.assertEqual(calls, [])

    def test_a_real_failure_still_reaches_learning_as_a_failure(self):
        calls = self.lessons([BROKEN])
        self.assertEqual(self.entries[0]["outcome"], "failed")
        self.assertIs(calls[0].kwargs["all_success"], False)


class MemoryGate(unittest.TestCase):
    ENTRY = {"task": "organize a pasta de estudos", "success": False, "error": "cancelado pelo usuario",
             "subtasks": [{"agent": "FILE"}], "reference_evidence": []}

    def test_conclusive_outcomes_only(self):
        for outcome in ("partial", "uncertain", "cancelled", "policy_stop", "budget_limit", "action_limit", "timeout", "paused"):
            self.assertFalse(goal.teaches(outcome), outcome)
        for outcome in ("failed", "objective", "verified", "observed", "operational"):
            self.assertTrue(goal.teaches(outcome), outcome)

    def test_cancelled_run_queues_no_lesson_and_counts_against_no_reference(self):
        cancelled = {**self.ENTRY, "outcome": "cancelled", "status": "cancelled"}
        self.assertIsNone(suggestions.from_execution(cancelled, [], False))
        with tempfile.TemporaryDirectory() as vault:
            self.assertIsNone(memory_gate.record_outcome(Path(vault), cancelled))
        failed = suggestions.from_execution({**self.ENTRY, "outcome": "failed", "error": "a pasta nao existe"}, [], False)
        self.assertEqual(failed["kind"], "licao")


if __name__ == "__main__":
    unittest.main()
