"""An abandoned approval must fail closed and must not affect a later run."""
import threading
import unittest
from unittest.mock import Mock

from desktop.controller import Controller


class EffectWaitLifecycle(unittest.TestCase):
    def controller(self):
        c = Controller.__new__(Controller)
        c.state = {"running": True}
        c._lock, c._tls = threading.Lock(), threading.local()
        c._run_id = 1
        c._cancel_event = threading.Event()
        c._plan_gate = Mock(wait=Mock(return_value=False))
        c._plan_token, c._plan_ok = "", False
        c._effect_deadline, c._effect_sequence, c._effect_code = 0, 0, ""
        c._emit = Mock()
        return c

    def test_end_during_wait_denies_without_waiting_full_timeout(self):
        c = self.controller()
        def end_run(_timeout):
            c.state["running"] = False
            return False
        c._plan_gate.wait.side_effect = end_run
        self.assertFalse(c._wait_effect("Enviar fonte?", False, timeout=180))
        c._plan_gate.wait.assert_called_once_with(0.1)
        self.assertEqual(c._plan_token, "")
        self.assertEqual(c._effect_deadline, 0)

    def test_cancellation_denies_even_when_event_is_signaled(self):
        c = self.controller()
        def cancel(_timeout):
            c._cancel_event.set()
            c._plan_ok = True
            return True
        c._plan_gate.wait.side_effect = cancel
        self.assertFalse(c._wait_effect("Confirmar efeito?", False))

    def test_next_run_gate_is_not_approved_or_cleared_by_old_waiter(self):
        c = self.controller()
        def replace(_timeout):
            c._run_id = 2
            c._plan_token = "next-token"
            c._effect_code = "next-code"
            c._plan_ok = True
            return True
        c._plan_gate.wait.side_effect = replace
        self.assertFalse(c._wait_effect("Fonte anterior?", False))
        self.assertEqual(c._plan_token, "next-token")
        self.assertEqual(c._effect_code, "next-code")
        self.assertFalse(any(not call.args[1] for call in c._emit.call_args_list))

    def test_valid_approval_while_running_is_preserved(self):
        c = self.controller()
        def approve(_timeout):
            return c.approve_plan(True, c._plan_token)
        c._plan_gate.wait.side_effect = approve
        self.assertTrue(c._wait_effect("Confirmar efeito?", False))
        self.assertEqual(c._plan_token, "")

    def test_old_run_cannot_be_approved_before_waiter_cleans_up(self):
        c = self.controller()
        c._effect_run_id = 1
        c._effect_deadline = float("inf")
        c._plan_token = "old-token"
        c._run_id = 2
        self.assertFalse(c.approve_plan(True, "old-token"))
        c._plan_gate.set.assert_not_called()


if __name__ == "__main__":
    unittest.main()
