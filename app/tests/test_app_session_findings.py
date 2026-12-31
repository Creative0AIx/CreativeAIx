"""Falhas vistas usando o app em 25/12/2026. Nada aqui chama modelo nem abre programa."""
import tempfile
import os
import unittest
from unittest.mock import patch

from core import browser_uia, reply
from core.document_artifact import requested_format
from core.followup import resolve
from core.session import Session
from core.web_research import plain_query, topical


def no_model(*_):
    raise AssertionError("não deveria chamar o modelo")


class Conversation(unittest.TestCase):
    def test_elliptical_question_stays_a_conversation(self):
        session = Session()
        session.add_turn("qual é a capital da Austrália?", "qual é a capital da Austrália?", "question", [], True)
        result = resolve("e a da Nova Zelândia?", session, llm=no_model, chat_enabled=True)
        self.assertEqual((result["kind"], result["via"]), ("question", "chat"))

    def test_edit_after_a_document_keeps_the_original_request(self):
        session = Session()
        asked = "faz uma planilha de gastos: aluguel 1200, luz 300"
        session.add_turn(asked, asked, "new", ["DATA"], True)
        session.turns[-1].artifacts = {"files": [r"C:\x\gastos.xlsx"]}
        result = resolve("muda o aluguel para 1300", session, llm=no_model, chat_enabled=True)
        self.assertEqual(result["via"], "revisao")
        self.assertEqual(result["task"], "faz uma planilha de gastos: aluguel 1300, luz 300")
        from agents.artifact_planner import dictated_workbook
        rows = dictated_workbook(result["task"] + ", com o total")["sheets"][0]["rows"]
        self.assertEqual(rows[1:], [["Aluguel", 1300], ["Luz", 300], ["Total", "=SUM(B2:B3)"]])
        added = resolve("acrescenta uma coluna na planilha", session, llm=no_model, chat_enabled=True)
        self.assertIn(asked, added["task"])
        self.assertIn("acrescenta uma coluna", added["task"])
        other = resolve("muda o volume", session, llm=lambda *a: '{"kind":"new","task":"muda o volume"}')
        self.assertNotEqual(other["via"], "revisao")

    def test_numbered_slides_are_a_powerpoint(self):
        for said in ("faz uma apresentação de 3 slides sobre reciclagem", "monta uma apresentação de slides"):
            self.assertEqual(requested_format(said), "pptx", said)
        self.assertEqual(requested_format("o que faz um arquivo pptx"), "")

    def test_local_failure_reply_is_the_recorded_error(self):
        with patch("core.ai_client.local_brain", return_value="ollama:x"), \
                patch("core.reply._default_llm", side_effect=AssertionError):
            out = reply.compose("abra o site", "abra o site", "", False, "O navegador foi fechado.")
        self.assertEqual(out["text"], "Não consegui concluir. O navegador foi fechado.")


class Revision(unittest.TestCase):
    def test_value_change_runs_the_data_agent_instead_of_reading_the_file(self):
        """No app, "muda o aluguel para 1300" era respondido lendo a planilha antiga."""
        import sys
        import tempfile
        from pathlib import Path
        from unittest import mock
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        import eval_local_brain as harness
        from core.task_ledger import TaskLedger
        from desktop.controller import Controller

        asked = "faz uma planilha de gastos de uma oficina: aluguel 1200, luz 300, com o total"
        planned = []

        def plan(task, context=None):
            planned.append(task["task"])
            return {"agent": "DATA", "steps": [], "error": "fim do teste", "final": True}

        with tempfile.TemporaryDirectory() as folder:
            sheet = Path(folder) / "gastos.xlsx"
            sheet.write_bytes(b"x")
            c = harness.build(Path(folder))
            c.session.add_turn(asked, asked, "new", ["DATA"], True)
            c.session.turns[-1].artifacts = {"files": [str(sheet)]}
            c.session.remember_files([str(sheet)])
            c.agents["DATA"].plan = plan
            c._ai_client = mock.Mock(message=mock.Mock(side_effect=AssertionError("sem chamada de modelo")))
            c.maestro.analyze = mock.Mock(return_value={"analysis": "", "subtasks": [
                {"agent": "DATA", "task": asked.replace("1200", "1300"), "params": {}}]})
            with mock.patch.object(Controller, "_emit"), mock.patch.object(Controller, "_after_turn"), \
                    mock.patch("core.task_ledger.get_ledger", return_value=TaskLedger(Path(folder))), \
                    mock.patch("desktop.controller.history_store.append"), \
                    mock.patch("core.session.Session.save"), mock.patch("core.session.Session.remember_active"), \
                    mock.patch("core.user_settings.load", return_value={"plan_review": False}), \
                    mock.patch("core.action_logger.log_action"), \
                    mock.patch("core.artifact_qa.answer", return_value="lido do arquivo antigo") as read:
                c._run("muda o aluguel para 1300", False, False, 1)
        read.assert_not_called()
        self.assertEqual(len(planned), 1)
        self.assertIn("aluguel 1300", planned[0])


class FileName(unittest.TestCase):
    def test_readable_name_from_the_model_becomes_a_valid_file_name(self):
        import json
        from unittest import mock
        from agents.code_agent import CodeAgent
        agent = CodeAgent()
        manifest = {"name": "Apresentação Reciclagem", "title": "Reciclagem", "paragraphs": ["Separe o lixo."]}
        with mock.patch.object(agent, "_client") as client:
            client.message.return_value = json.dumps(manifest)
            plan = agent.plan("faz uma apresentação de 3 slides sobre reciclagem")
        self.assertEqual(plan.get("error"), None)
        self.assertEqual(plan["steps"][0]["params"]["manifest"]["name"], "Apresentacao_Reciclagem")
        self.assertEqual(plan["steps"][0]["params"]["format"], "pptx")


class Slides(unittest.TestCase):
    def test_extra_sections_leave_and_missing_ones_are_asked_again(self):
        from agents.artifact_planner import _drop_invented_sources, _fit_slides
        head = lambda n: {"type": "heading", "level": 1, "text": f"Seção {n}"}
        manifest = {"subtitle": "Apresentação em 3 slides",
                    "blocks": [head(1), {"type": "paragraph", "text": "a [2]"}, head(2), head(3)],
                    "references": ["relatórios globais (2023)"]}
        _fit_slides(manifest, 3, retry=True)
        self.assertEqual([b.get("text") for b in manifest["blocks"]], ["Seção 1", "a [2]", "Seção 2"])
        self.assertEqual(manifest["subtitle"], "")
        _drop_invented_sources(manifest, "faz uma apresentação sobre reciclagem")
        self.assertEqual((manifest["references"], manifest["blocks"][1]["text"]), ([], "a"))
        with self.assertRaisesRegex(ValueError, "3 slides"):
            _fit_slides({"blocks": [head(1)]}, 3, retry=True)
        kept = {"references": ["x"], "blocks": []}
        _drop_invented_sources(kept, "resuma https://exemplo.test/pagina")
        self.assertEqual(kept["references"], ["x"])


class OpenSite(unittest.TestCase):
    def test_open_request_starts_at_the_address(self):
        from agents.web_agent import pilot_steps
        self.assertEqual(pilot_steps("abra o site python.org")[0]["params"]["start_url"], "https://python.org")

    def test_blank_tab_opens_the_browser_itself_not_the_about_address(self):
        from unittest import mock
        from core import browser_pilot
        exe = r"C:\Programas\navegador.exe"
        with mock.patch("core.automation.AutomationEngine.default_browser_executable", return_value=exe), \
                mock.patch("core.runtime_paths.open_as_person", return_value=False), \
                mock.patch("webbrowser.open") as shell, mock.patch("subprocess.Popen") as launch, \
                mock.patch.object(browser_pilot.B, "browser_window", return_value="janela"), \
                mock.patch.object(browser_pilot.time, "sleep"):
            self.assertEqual(browser_pilot._open_browser("about:blank"), "janela")
        shell.assert_not_called()
        self.assertEqual(launch.call_args.args[0], [exe])


class Totals(unittest.TestCase):
    def test_numeric_total_becomes_a_formula(self):
        from agents.artifact_planner import _sum_totals
        rows = [["Item", "Valor"], ["Aluguel", 1300], ["Luz", 300], ["Total", 1450]]
        _sum_totals({"sheets": [{"rows": rows}]})
        self.assertEqual(rows[-1], ["Total", "=SUM(B2:B3)"])
        mixed = [["Item", "Nota"], ["a", "boa"], ["b", "ruim"], ["Total", 2]]
        _sum_totals({"sheets": [{"rows": mixed}]})
        self.assertEqual(mixed[-1], ["Total", 2])


class Search(unittest.TestCase):
    def test_question_words_are_not_the_topic(self):
        asked = "qual é a versão mais nova do Python"
        self.assertTrue(topical(asked, "Download Python | Python.org downloads/"))
        self.assertFalse(topical(asked, "Versão - Dicionário Online de Português"))
        self.assertTrue(plain_query(asked).startswith("Python "))


class Window:
    def __init__(self, title, minimized=None):
        self.title, self.minimized = title, minimized

    def window_text(self):
        return self.title

    def is_visible(self):
        return True

    def is_minimized(self):
        if self.minimized is None:          # barra de tarefas do segundo monitor
            raise RuntimeError("sem padrão de janela")
        return self.minimized


class Browser(unittest.TestCase):
    def test_broken_window_above_does_not_hide_the_browser(self):
        opera = Window("Python - Opera", minimized=False)
        desktop = type("D", (), {"windows": lambda self: [Window(""), opera]})()
        with patch.object(browser_uia, "_desktop", return_value=desktop), \
                patch("pygetwindow.getActiveWindow", return_value=None):
            self.assertIs(browser_uia.browser_window(), opera)


class NamedFileQuestion(unittest.TestCase):
    """No app, "o que faz o converter.py dessa pasta?" criou um projeto novo em vez de ler o arquivo."""

    def test_a_question_about_a_file_of_the_folder_reads_it(self):
        from core.artifact_qa import wants_answer
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "converter.py")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("print(1)")
            self.assertEqual(wants_answer("o que faz o converter.py dessa pasta?", [], folder=folder), path)
            for other in ("muda o converter.py para kelvin", "pode rodar o converter.py?",
                          "o que faz o outro.py?", "o que faz o meuconverter.py?"):
                self.assertIsNone(wants_answer(other, [], folder=folder), other)

    def test_listing_a_folder_makes_it_the_folder_of_the_conversation(self):
        from types import SimpleNamespace
        from core.automation_files import FileActions
        from core.context_manager import ContextManager
        from core.observer import observe
        from core.session import Session
        with tempfile.TemporaryDirectory() as folder:
            listed = FileActions._list_files(SimpleNamespace(LIST_LIMIT=50, _fmt=str), {"path": folder})
            extracted = ContextManager().extract(0, "FILE", [listed["result"]], {"step_1": listed}, {})
            session = Session()
            observe("FILE", {}, extracted, session)
            self.assertEqual(os.path.normpath(session.folder), os.path.normpath(folder))
            self.assertEqual(session.files, [])      # ver a pasta não torna os arquivos "da conversa"


class QuestionNeverActs(unittest.TestCase):
    """No app, "o que está aparecendo na minha tela agora?" abriu o Paint e tentou desenhar."""

    def test_the_question_is_a_screen_question(self):
        from core.screen_question import is_screen_question
        for said in ("o que está aparecendo na minha tela agora?", "o que tá rolando na tela?",
                     "o que está aberto na minha tela?"):
            self.assertTrue(is_screen_question(said), said)

    def test_a_question_never_goes_to_an_agent_that_changes_things(self):
        """Quem diz se é ordem é o modelo: a regra pela primeira palavra vetava ordens ("o que eu quero é que
        você abra a calculadora") e a conversa dizia que tinha aberto."""
        from core import local_helper
        model = "ollama:teste"
        for said, chosen, order, expected in (
                ("como abro o paint?", "DESKTOP", False, ""),
                ("como se faz um bolo?", "CODE", False, ""),
                ("o que eu quero é que você abra a calculadora", "DESKTOP", True, "DESKTOP"),
                ("o que tem na pasta Fotos?", "FILE", False, ""),          # pergunta: a conversa só lê
                ("tem como organizar fotos por data?", "FILE", False, ""),   # o agente de arquivos movia
                ("abre o paint", "DESKTOP", True, "DESKTOP")):
            with patch.dict(local_helper._chosen_agents, {(model, said, local_helper.talking.get()): chosen}), \
                    patch.dict(local_helper._ordered, {(model, said, local_helper.talking.get()): order}):
                self.assertEqual(local_helper.local_agent(said, model=model), expected, said)

    def test_without_an_answer_from_the_model_nothing_changes(self):
        from core import local_helper
        with patch.object(local_helper, "_decide", side_effect=ValueError("sem JSON")):
            self.assertFalse(local_helper.orders("abre o paint", model="ollama:sem-resposta"))


class ExternalToolName(unittest.TestCase):
    """Um caminho com a pasta "claude" mandou "cria a pasta..." para o Claude Code, que é pago."""

    def test_only_the_loose_word_calls_the_external_tool(self):
        from core.coding_agents import tool_in
        for said in (r"cria a pasta x dentro de C:\Temp\claude\s", "leia o CLAUDE.md", "apaga a pasta .claude",
                     "qual a diferença para o claude-opus?", "abra C:/projetos/codex"):
            self.assertIsNone(tool_in(said), said)
        for said, tool in (("revise o projeto com o claude.", "claude"), ("/codex rode os testes", "codex"),
                           ("peça ao Claude Code para revisar", "claude")):
            self.assertEqual(tool_in(said), tool, said)


class LocalQuestionInChat(unittest.TestCase):
    """O modelo pequeno chamava a ação fora da lista; a chamada era descartada e o pedido caía no executor. E,
    recusada a ação, ele respondia "a planilha foi salva"."""

    def _ask(self, said, *replies, order=False, **kwargs):
        from agents.chat_agent import ChatAgent
        from tests.test_chat_agent import FakeClient, config
        client = FakeClient(*replies)
        with patch("core.ai_client.local_brain", return_value="ollama:teste"), \
                patch("core.local_helper.orders", return_value=order):
            return ChatAgent(client=client, config=config()).respond(said, None, **kwargs), client

    def test_the_refusal_goes_back_to_the_model_and_the_app_says_nothing_ran(self):
        from agents.chat_agent import ACT, NOTHING_RAN
        from tests.test_chat_agent import reply, text, tool
        result, client = self._ask("como abro o paint?", reply(tool(ACT, {"pedido": "abra o paint"})),
                                   reply(text("Abri o Paint para você.")))
        self.assertEqual(result.kind, "answer")
        self.assertEqual(result.text, "Abri o Paint para você.\n\n" + NOTHING_RAN)
        self.assertIn(ACT, [t.get("name") for t in client.calls[0]["tools"]])

    def test_an_order_that_was_only_narrated_is_marked(self):
        from agents.chat_agent import NOTHING_RAN
        from tests.test_chat_agent import reply, text
        result, _ = self._ask("cria a pasta Fotos", reply(text("Criei a pasta Fotos.")), order=True)
        self.assertTrue(result.text.endswith(NOTHING_RAN), result.text)

    def test_a_plain_answer_gets_no_note(self):
        from agents.chat_agent import NOTHING_RAN
        from tests.test_chat_agent import reply, text
        result, _ = self._ask("como abro o paint?", reply(text("Aperte Win e digite paint.")))
        self.assertEqual(result.text, "Aperte Win e digite paint.")
        self.assertNotIn(NOTHING_RAN, result.text)

    def test_an_order_reaches_the_executor(self):
        from agents.chat_agent import ACT
        from tests.test_chat_agent import reply, tool
        result, _ = self._ask("o que eu quero é que abra o paint", reply(tool(ACT, {"pedido": "abra o paint"})),
                              order=True)
        self.assertEqual((result.kind, result.task), ("act", "abra o paint"))
