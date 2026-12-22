"""Rotas que dispensam chamadas de modelo (core/quick_routes.py e o texto literal do Bloco de Notas)."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.chat_targets import desktop_plan, literal_notepad
from core.quick_routes import plain_command
from core.task_ledger import TaskLedger


class LiteralNotepad(unittest.TestCase):
    def test_short_forms_with_quoted_text_need_no_model(self):
        for said, text in (("escreve 'lista do mercado' no bloco de notas", "lista do mercado"),
                           ('Digite "reunião às 15h" no notepad.', "reunião às 15h"),
                           ("abre o bloco de notas e escreve 'oi'", "oi"),
                           ('por favor, escreva o texto "a, b e c" no bloco de notas', "a, b e c")):
            with self.subTest(said=said):
                self.assertEqual(literal_notepad(said), text)
                self.assertEqual(desktop_plan(said)["subtasks"][0]["params"]["text"], text)

    def test_anything_beyond_the_literal_write_stays_with_the_model(self):
        for said in ("escreve um poema sobre o mar no bloco de notas", "escreve 'oi'",
                     "escreve 'a' e 'b' no bloco de notas", "escreve 'oi' no bloco de notas e salva",
                     "agora escreve 'oi' no bloco de notas", "não escreve 'oi' no bloco de notas",
                     "escreve 'oi' na conversa"):
            with self.subTest(said=said):
                self.assertIsNone(literal_notepad(said))


class PlainCommand(unittest.TestCase):
    def test_commands_with_a_destination(self):
        for said in ("cria uma planilha de gastos do mês", "escreve um poema sobre o mar no bloco de notas",
                     "monta um documento sobre fotossíntese no word", "organiza a pasta downloads por tipo"):
            with self.subTest(said=said):
                self.assertTrue(plain_command(said))

    def test_questions_references_and_outward_effects_keep_the_conversation(self):
        for said in ("como eu crio uma planilha?", "cria uma planilha?", "faz um resumo desse texto no word",
                     "escreve outro poema no bloco de notas", "cria uma planilha com isso",
                     "escreve um email no word e manda pro Zé", "organiza a pasta downloads e apaga o resto",
                     "me explica o que é uma planilha", "cria coragem e responde"):
            with self.subTest(said=said):
                self.assertFalse(plain_command(said))


class AppPath(unittest.TestCase):
    """No app: a conversa não é chamada para um comando direto; o Maestro recebe a fala."""

    def run_app(self, goal, **config):
        from desktop.controller import Controller
        from tests.test_task_ledger import ControllerIntegration
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        harness = ControllerIntegration("test_undo_uses_the_durable_graph_and_verifies_the_restored_files")
        settings = Mock(get=lambda key, default=None: config.get(key, default))
        with patch.object(Controller, "_run_chat", return_value=None) as chat:
            c = harness.run_task([{"success": True}], TaskLedger(Path(folder.name)), goal=goal, config=settings)
        return c, chat

    def test_plain_command_goes_straight_to_the_planner(self):
        c, chat = self.run_app("cria uma planilha de gastos do mês")
        chat.assert_not_called()
        self.assertEqual(c.maestro.analyze.call_args.args[0], "cria uma planilha de gastos do mês")

    def test_other_requests_and_the_off_switch_still_ask_the_conversation(self):
        for goal, config in (("me dá uma ideia de presente", {}),
                             ("cria uma planilha de gastos do mês", {"chat.direct_commands": False})):
            with self.subTest(goal=goal, config=config):
                _c, chat = self.run_app(goal, **config)
                chat.assert_called_once()


if __name__ == "__main__":
    unittest.main()
