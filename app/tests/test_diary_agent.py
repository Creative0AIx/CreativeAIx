"""Diário para o agente: busca e leitura valem o que está salvo agora, sem privadas e sem texto sem permissão."""
import json
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agents.chat_agent import ChatAgent
from core.journal import Journal


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.journal = Journal(self.dir.name)
        self.journal.set_use_in_brain(True)
        self.note = self.journal.save(title="Pensamento sobre o produto", body="Segredo do roteiro azul.",
                                      folder="notas")
        self.hidden = self.journal.save(title="Pensamento privado", body="não mostrar", folder="notas", private=True)
        self.addCleanup(self.dir.cleanup)


class SearchTests(Base):
    def titles(self, subject):
        return [e["title"] for e in self.journal.find_for_agent(subject)]

    def test_finds_new_edited_and_forgets_deleted(self):
        self.assertEqual(self.titles("minha nota de pensamento"), ["Pensamento sobre o produto"])
        self.journal.save(self.note["id"], title="Plano de lançamento", body="Segredo do roteiro azul.")
        self.assertEqual(self.titles("lançamento"), ["Plano de lançamento"])
        self.journal.delete(self.note["id"])
        self.assertEqual(self.titles("lançamento"), [])

    def test_private_and_switched_off_entries_stay_out(self):
        self.assertEqual(self.titles("privado"), [])
        self.journal.set_use_in_brain(False)
        self.assertEqual(self.titles("pensamento"), [])
        self.journal.save(title="Para o agente", body="x", folder="agentes")
        self.assertEqual(self.titles(""), ["Para o agente"])


class ToolTests(Base):
    def read(self, subject, allowed):
        agent = ChatAgent.__new__(ChatAgent)
        agent.model = "claude-sonnet-5"
        brain = mock.Mock(journal=self.journal)
        with mock.patch("core.brain.get_brain", return_value=brain), \
                mock.patch("core.file_egress.consent", return_value=allowed) as consent:
            return agent._diary_tool(subject), consent

    def test_text_needs_permission(self):
        out, consent = self.read("pensamento", allowed=False)
        self.assertNotIn("roteiro azul", out)
        self.assertNotIn("sobre o produto", out, "sem permissão nem o título sai")
        consent.assert_called_once()
        self.assertIn("roteiro azul", self.read("pensamento", allowed=True)[0])

    def test_private_is_never_offered_and_nothing_found_asks_nobody(self):
        out, consent = self.read("zxqv", allowed=True)
        self.assertIn("Nenhuma entrada", out)
        consent.assert_not_called()
        self.assertNotIn("não mostrar", self.read("", allowed=True)[0])


class LocalRouteTests(unittest.TestCase):
    def test_asking_if_it_can_read_a_note_is_a_local_recall(self):
        for said, word in (("voce consegue ler minha nota de pensamento?", "pensamento"),
                           ("veja meu assunto importante", "importante"),
                           ("você pode abrir minha nota sobre a viagem?", "viagem")):
            self.assertIn(word, Journal.local_request(said).topic, said)
        for said in ("abra minha pasta de notas", "voce consegue ler meu arquivo?", "leia meu site"):
            self.assertIsNone(Journal.local_request(said), said)


class WriteTests(Base):
    """Anotar por conversa: grava de verdade e a confirmação mostra o que ficou salvo."""

    def respond(self, *replies, allow_actions=True):
        client = mock.Mock()
        queue, offered = list(replies), []

        def converse(model, system, messages, tools, on_text=None, **kwargs):
            offered.append([t.get("name") for t in tools])
            return queue.pop(0)

        client.converse.side_effect = converse
        values = {"chat.max_tool_rounds": 4}
        config = mock.Mock(get=lambda key, default=None: values.get(key, default),
                           get_model=lambda name: "claude-sonnet-5", get_effort=lambda name: "medium")
        agent = ChatAgent(client=client, config=config)
        agent.system_prompt = lambda: "S"
        brain = mock.MagicMock(journal=self.journal)
        brain.context_packet.return_value = ("", [])
        with mock.patch("core.brain.get_brain", return_value=brain):
            result = agent.respond("anota aí no diário que a chave ficou com a vizinha", None,
                                   allow_actions=allow_actions)
        return result, client, offered

    @staticmethod
    def reply(*blocks):
        return SimpleNamespace(content=list(blocks), stop_reason="tool_use" if blocks else "end_turn")

    @staticmethod
    def use(name, args, tid="t1"):
        return SimpleNamespace(type="tool_use", id=tid, name=name, input=args)

    def bodies(self):
        return [self.journal.get(e["id"])["body"] for e in self.journal.list()]

    def test_saves_and_confirms_without_a_second_model_call(self):
        note = self.use("anotar_no_diario", {"titulo": "Chave", "texto": "Ficou com a vizinha."})
        result, client, _ = self.respond(self.reply(note))
        self.assertEqual(result.kind, "answer")
        self.assertIn("Anotado no Diário, em Notas", result.text)
        self.assertIn("Ficou com a vizinha.", result.text)
        self.assertIn("Ficou com a vizinha.", self.bodies())
        self.assertEqual(client.converse.call_count, 1)

    def test_comment_turn_cannot_write(self):
        note = self.use("anotar_no_diario", {"titulo": "Chave", "texto": "Ficou com a vizinha."})
        done = SimpleNamespace(content=[SimpleNamespace(type="text", text="ok")], stop_reason="end_turn")
        _, _, offered = self.respond(self.reply(note), done, allow_actions=False)
        self.assertNotIn("anotar_no_diario", offered[0])
        self.assertNotIn("Ficou com a vizinha.", self.bodies())

    def test_note_is_saved_before_an_action_in_the_same_turn(self):
        note = self.use("anotar_no_diario", {"titulo": "Chave", "texto": "Ficou com a vizinha."}, "n")
        act = self.use("executar_no_computador", {"pedido": "abrir a calculadora"}, "a")
        result, client, _ = self.respond(self.reply(note, act), self.reply(act))
        self.assertIn("Ficou com a vizinha.", self.bodies())
        self.assertEqual((result.kind, result.task), ("act", "abrir a calculadora"))
        self.assertEqual(client.converse.call_count, 2)

    def test_note_requests_are_requests_not_searches_or_comments(self):
        from core.followup import _asks_action
        from core.quick_routes import plain_command
        for said in ("anota ai no diario que a reuniao com a ana ficou para as 15 horas",
                     "registra no diario que paguei o aluguel", "guarda no diario a ideia"):
            with self.subTest(said=said):
                self.assertTrue(_asks_action(said))
                self.assertIsNone(Journal.local_request(said))
        self.assertIsNotNone(Journal.local_request("o que anotei sobre o produto?"))
        self.assertFalse(plain_command("cria uma nota no diário na pasta rotinas"))


if __name__ == "__main__":
    unittest.main()
