"""Falar durante uma tarefa: parar e perguntar o andamento não esperam, e nada usa a vaga de execução."""
import threading
import unittest
from unittest.mock import Mock, patch

from desktop.controller_aside import _NOT_NOW, _SOON, AsideMixin


class _Now:
    """Thread que roda na hora, para a resposta entrar na lista do teste."""

    def __init__(self, target, args=(), **_):
        self.start = lambda: target(*args)


class _Controller(AsideMixin):
    def __init__(self, chat=True):
        self.state = {"running": True, "task": "abra o bloco de notas"}
        self._cancel_event = threading.Event()
        self.session = Mock(id="s1")
        self.force_stop = Mock()
        self._chat_enabled = lambda *_: chat


class Aside(unittest.TestCase):
    def say(self, controller, said, source="text"):
        replies = []
        with patch("desktop.controller_aside.bus.emit", side_effect=lambda name, payload: replies.append(payload["text"])):
            handled = controller._aside(said, source)
        return handled, replies

    def test_stop_words_cancel_at_once_by_text_or_voice(self):
        for source in ("text", "voice"):
            c = _Controller()
            self.assertEqual(self.say(c, "para", source), (True, ["Parando a tarefa."]))
            c.force_stop.assert_called_once_with()

    def test_status_question_is_answered_from_the_ledger(self):
        with patch("core.task_status.describe", return_value="Estou fazendo agora: X."):
            self.assertEqual(self.say(_Controller(), "o que você está fazendo?"), (True, ["Estou fazendo agora: X."]))

    def test_other_requests_never_stop_or_replace_the_task(self):
        c = _Controller(chat=False)
        handled, replies = self.say(c, "abra a calculadora")
        self.assertTrue(handled)
        self.assertIn("quando ela terminar", replies[0])
        c.force_stop.assert_not_called()

    def test_an_order_during_a_task_is_answered_by_the_app_not_improvised(self):
        with patch("core.ai_client.local_brain", return_value="ollama:x"), \
                patch("core.local_helper.orders", return_value=True), \
                patch("core.user_settings.load", return_value={}), \
                patch("desktop.controller_aside.threading.Thread", _Now):
            handled, replies = self.say(_Controller(), "abra a calculadora")
        self.assertEqual((handled, replies), (True, [_SOON, _NOT_NOW]))

    def test_connector_requests_keep_the_refusal(self):
        self.assertEqual(self.say(_Controller(), "para", "mcp"), (False, []))


if __name__ == "__main__":
    unittest.main()
