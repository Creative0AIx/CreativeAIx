"""Conversa direta reduz uma chamada sem ampliar autorização de execução."""
import unittest
from unittest.mock import Mock, patch

from core.followup import resolve
from core.session import Session


class DirectChatRouteTests(unittest.TestCase):
    def test_independent_comment_skips_resolver_only_when_chat_is_enabled(self):
        for enabled in (False, True):
            model = Mock(return_value='{"kind":"chat","answer":"Entendi."}')
            result = resolve("estou cansado hoje", Session(), model, chat_enabled=enabled)
            self.assertEqual(result["kind"], "question")
            self.assertEqual(model.call_count, 0 if enabled else 1)
            self.assertIsNone(result["target"])

    def test_reference_preserves_model_resolution(self):
        model = Mock(return_value='{"kind":"chat","answer":"Entendi."}')
        resolve("agora estou cansado", Session(), model, chat_enabled=True)
        model.assert_called_once()

    def test_pending_answer_preserves_original_task(self):
        session = Session()
        session.set_pending("Qual cor?", "crie um site", None)
        model = Mock(side_effect=AssertionError("modelo desnecessário"))
        result = resolve("azul", session, model, chat_enabled=True)
        self.assertEqual(result["via"], "pending")
        self.assertIn("crie um site", result["task"])
        self.assertIn("azul", result["task"])

    def test_action_is_not_converted_to_comment(self):
        result = resolve("crie uma planilha", Session(), chat_enabled=True)
        self.assertEqual(result["kind"], "new")

    def test_open_target_preserves_context_resolution(self):
        session = Session()
        session.remember_folder("C:/projeto-fixture")
        model = Mock(return_value='{"kind":"chat","answer":"Entendi."}')
        resolve("estou cansado hoje", session, model, chat_enabled=True)
        model.assert_called_once()

    def test_first_answer_includes_queue_and_is_recorded_once(self):
        from core.phase_timing import PhaseClock
        with patch("core.phase_timing.time.perf_counter", return_value=10):
            clock = PhaseClock(queued_at=9)
        self.assertIsNone(clock.first_answer_ms)
        with patch("core.phase_timing.time.perf_counter", return_value=12):
            clock.answer_emitted()
        with patch("core.phase_timing.time.perf_counter", return_value=15):
            clock.answer_emitted()
        self.assertEqual(clock.first_answer_ms, 3000)

    def test_controller_marks_only_current_nonempty_answer(self):
        import threading
        from desktop.controller import Controller
        from core.phase_timing import PhaseClock

        controller = Controller.__new__(Controller)
        controller._tls = threading.local()
        controller._tls.run_id = 3
        controller._run_id = 3
        clock = controller._tls.phase_clock = PhaseClock()
        with patch.object(controller, "_touch"), patch("desktop.controller.bus.emit"):
            controller._emit("phase", {"msg": "Pensando"})
            controller._emit("answer_delta", {"text": " "})
            self.assertIsNone(clock.first_answer_ms)
            controller._tls.run_id = 2
            controller._emit("answer_delta", {"text": "resposta antiga"})
            self.assertIsNone(clock.first_answer_ms)
            controller._tls.run_id = 3
            controller._emit("answer_delta", {"text": "Resposta atual"})
            self.assertIsNotNone(clock.first_answer_ms)
