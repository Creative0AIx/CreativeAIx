"""Referências entre um pedido e o seguinte: "nela", "naquele site" e o resultado devolvido a quem pediu."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from agents.file_agent import FileAgent
from core import session as session_module
from core.followup import resolve
from core.observer import observe
from core.session import Session

URL = "https://example.org/produtos"


def closed_site():
    """Uma conversa que abriu um site cuja janela já não existe (fechada, ou o app reiniciou)."""
    session = Session()
    session.remember_web(999999, URL, "Produtos - Exemplo", ["Suporte"])
    session.add_turn("Abra o site example.org", "Abra o site example.org", "new", ["WEB"], True, "Site aberto")
    return session


class ConversationFolder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = os.path.join(tmp.name, "Projeto Alfa")
        os.makedirs(self.folder)
        self.report = os.path.join(self.folder, "relatorio.txt")
        Path(self.report).write_text("x", encoding="utf-8")

    def test_a_file_result_keeps_the_conversation_folder(self):
        session = Session()
        observe("FILE", {}, {"folder": self.folder}, session)
        elsewhere = os.path.join(os.path.dirname(self.folder), "solto.txt")
        Path(elsewhere).write_text("x", encoding="utf-8")
        observe("FILE", {}, {"primary_path": elsewhere, "files": [elsewhere]}, session)
        self.assertEqual(session.folder, self.folder)
        self.assertEqual(session.focus, "folder")
        self.assertIn(elsewhere, session.files)
        self.assertIn(elsewhere, session.context_block())

    def test_without_a_folder_the_file_points_to_its_folder(self):
        session = Session()
        observe("FILE", {}, {"primary_path": self.report}, session)
        self.assertEqual(session.folder, self.folder)
        self.assertEqual(session.files, [self.report])

    def test_file_agent_receives_the_conversation_folder(self):
        """"nela" chega a quem executa como a pasta da conversa e com o que foi feito nela, em caminhos exatos."""
        from core.file_contracts import CONVERSATION_ROOTS
        from core.session import Turn
        from core.work_loop import WorkLoop
        session = Session()
        session.turns.append(Turn(said="cria a pasta Projeto Alfa", resolved="", kind="new", success=True, summary="Pasta criada.",
                                  artifacts={"did": [f"criei a pasta {self.folder}"]}))
        token = CONVERSATION_ROOTS.set((self.folder,))
        self.addCleanup(CONVERSATION_ROOTS.reset, token)
        said = "colocar o relatório nela"
        agent = FileAgent()
        self.assertEqual([s["action"] for s in agent.plan({"task": said, "original_task": said})["steps"]], ["work_task"])
        loop = WorkLoop(Mock(), said, session.work_messages(), model="ollama:qwen3.5:4b")
        self.assertEqual([os.path.normcase(p) for p in loop.scope], [os.path.normcase(os.path.realpath(self.folder))])
        self.assertIn(self.folder, loop.history[1]["content"])


class ClosedReferences(unittest.TestCase):
    def test_closed_site_stays_as_a_reference_and_not_as_an_open_target(self):
        session = closed_site()
        block = session.context_block()
        self.assertNotIn("web", session.targets())
        self.assertIn("SITE VISITADO ANTES", block)
        self.assertIn(URL, block)

    def test_the_address_the_resolver_returns_is_accepted(self):
        task = f"abrir {URL} e consultar Suporte"
        model = Mock(return_value=json.dumps({"kind": "new", "task": task}))
        out = resolve("Continue naquele site e consulte a outra seção.", closed_site(), llm=model)
        self.assertEqual(out["task"], task)

    def test_contractions_count_as_references_when_nothing_is_open(self):
        for said in ("Abra o suporte naquele site", "Salve um resumo nessa pasta", "Continue a busca disso"):
            model = Mock(return_value=json.dumps({"kind": "new", "task": said}))
            resolve(said, closed_site(), llm=model)
            model.assert_called_once()

    def test_this_computer_is_not_a_reference(self):
        model = Mock()
        resolve("Crie uma pasta neste computador", closed_site(), llm=model)
        model.assert_not_called()

    def test_saved_conversation_keeps_the_references(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(session_module, "SESSIONS_DIR", Path(tmp)):
            session = closed_site()
            session.save()
            again = Session()
            again.load(Session.read_saved(session.id))
            self.assertIn(URL, again.context_block())


    def test_the_conversation_history_keeps_where_the_result_is(self):
        from agents.chat_agent import history_messages
        session = Session()
        turn = session.add_turn("Gere o relatório", "Gere o relatório", "new", ["DATA"], True, "Feito")
        turn.artifacts = {"folder": "C:\\p", "files": ["C:\\p\\relatorio.xlsx"], "url": URL}
        answer = history_messages(session.prompt_turns())[-1]["content"]
        self.assertIn("C:\\p\\relatorio.xlsx", answer)
        self.assertIn(URL, answer)


class ResultForTheCaller(unittest.TestCase):
    def summary(self, **row):
        from desktop.mcp_gateway import _summary
        return _summary(row)

    def test_uncertain_effect_warns_against_repeating(self):
        out = self.summary(outcome="uncertain", artifacts={"folder": "C:\\p", "url": URL})
        self.assertEqual((out["effect"], out["folder"], out["url"]), ("unknown", "C:\\p", URL))
        self.assertIn("antes de repetir", out["warning"])

    def test_confirmed_effect_and_no_claim_without_record(self):
        out = self.summary(outcome="failed", effects_done=["envio"], effects_note="Atenção: já enviei.")
        self.assertEqual((out["effect"], out["effects_done"]), ("confirmed", ["envio"]))
        self.assertNotIn("effect", self.summary(outcome="failed"))


if __name__ == "__main__":
    unittest.main()
