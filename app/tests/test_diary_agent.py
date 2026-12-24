"""Diário para o agente: busca e leitura valem o que está salvo agora, sem privadas e sem texto sem permissão."""
import json
import os
import sys
import tempfile
import unittest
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
    def test_finds_new_edited_and_forgets_deleted(self):
        found = self.journal.search_for_agent("minha nota de pensamento")
        self.assertEqual([e["titulo"] for e in found["entradas"]], ["Pensamento sobre o produto"])
        self.assertNotIn("texto", json.dumps(found))
        self.journal.save(self.note["id"], title="Plano de lançamento", body="Segredo do roteiro azul.")
        self.assertEqual(self.journal.search_for_agent("lançamento")["entradas"][0]["versao"], 2)
        self.journal.delete(self.note["id"])
        self.assertEqual(self.journal.search_for_agent("lançamento")["entradas"], [])
        self.assertIsNone(self.journal.entry_for_agent(self.note["id"]))

    def test_no_match_lists_what_exists_instead_of_saying_nothing(self):
        found = self.journal.search_for_agent("zxqv")
        self.assertFalse(found["bateu_com_a_busca"])
        self.assertEqual(found["total_disponivel"], 1)

    def test_private_and_switched_off_entries_stay_out(self):
        self.assertIsNone(self.journal.entry_for_agent(self.hidden["id"]))
        self.journal.set_use_in_brain(False)
        self.assertIsNone(self.journal.entry_for_agent(self.note["id"]))
        for_agents = self.journal.save(title="Para o agente", body="x", folder="agentes")
        self.assertEqual(self.journal.entry_for_agent(for_agents["id"])[0]["title"], "Para o agente")


class ToolTests(Base):
    def run_tool(self, name, args, allowed):
        agent = ChatAgent.__new__(ChatAgent)
        agent.model = "claude-sonnet-5"
        brain = mock.Mock(journal=self.journal)
        with mock.patch("core.brain.get_brain", return_value=brain), \
                mock.patch("core.file_egress.consent", return_value=allowed) as consent:
            return agent._diary_tool(name, args), consent

    def test_text_needs_permission(self):
        out, consent = self.run_tool("ler_nota_do_diario", {"id": self.note["id"]}, allowed=False)
        self.assertNotIn("roteiro azul", out)
        consent.assert_called_once()
        out, _ = self.run_tool("ler_nota_do_diario", {"id": self.note["id"]}, allowed=True)
        self.assertIn("roteiro azul", out)

    def test_search_never_returns_text(self):
        out, consent = self.run_tool("buscar_no_diario", {"consulta": "pensamento"}, allowed=True)
        self.assertNotIn("roteiro azul", out)
        self.assertNotIn("privado", out)
        consent.assert_not_called()


class LocalRouteTests(unittest.TestCase):
    def test_asking_if_it_can_read_a_note_is_a_local_recall(self):
        for said, words in (("voce consegue ler minha nota de pensamento?", "pensamento"),
                            ("veja meu assunto importante", "importante"),
                            ("você pode abrir minha nota sobre a viagem?", "a viagem")):
            kind, key = Journal.local_request(said)
            self.assertEqual(kind, "recall", said)
            self.assertIn(words.split()[-1], key[1], said)
        for said in ("abra minha pasta de notas", "voce consegue ler meu arquivo?", "leia meu site"):
            self.assertIsNone(Journal.local_request(said), said)


if __name__ == "__main__":
    unittest.main()
