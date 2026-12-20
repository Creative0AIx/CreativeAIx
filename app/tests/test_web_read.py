"""Regressão do print: abrir/ler um link não pode virar resumo de resultados de busca."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.web_read import TEXT_LIMIT, literal_read_plan, read_page

URL = "https://github.com/ognistie"
REQUEST = (f"Abra este link {URL}, leia a página e resuma os principais pontos. "
           "Informe o título, a URL efetivamente acessada e qualquer parte que você não conseguiu ler:")


class WebReadTests(unittest.TestCase):
    def test_step_activity_does_not_repeat_raw_markdown_or_hide_read_failures(self):
        from desktop.controller import Controller
        controller = Controller.__new__(Controller)
        controller._emit = Mock()
        body = "**Título observado:** GitHub\n\n## Resumo\nConteúdo completo."
        result = {"success": True, "verified": False, "outcome": "operational", "result": body,
                  "reading": {"chars": 3628, "complete": False}}
        controller._report_step_done(result, "WEB", "browser_task", "Ler página", 1,
                                     total=1, progress=100, capture=False)
        shown = controller._emit.call_args.args[1]["result"]
        self.assertIn("3.628 caracteres", shown)
        self.assertNotIn("**", shown)
        self.assertNotIn("Conteúdo completo", shown)
        self.assertEqual(result["result"], body)
        result.update(success=False, result="A URL mudou durante a leitura.", outcome="failed")
        controller._report_step_done(result, "WEB", "browser_task", "Ler página", 1,
                                     total=1, progress=100, capture=False)
        self.assertEqual(controller._emit.call_args.args[1]["result"], result["result"])

    def test_web_summary_does_not_inherit_private_files_or_grant_their_transmission(self):
        from core import file_egress as egress
        from core.ai_client import _gate
        from core.egress import EgressDenied
        from core.session import Session
        session, confirmer = Session(), Mock(return_value=False)
        self.addCleanup(egress.revoke, session)
        with TemporaryDirectory(prefix="web-egress-", dir=Path.cwd()) as tmp:
            path = Path(tmp) / "privado.txt"
            path.write_text("DADO_PRIVADO_SINTETICO", encoding="utf-8")
            pilot = self.pilot()
            def summarize(system, payload):
                self.assertEqual(_gate("claude-sonnet-5", "resumo web"), "anthropic")
                self.assertNotIn("DADO_PRIVADO_SINTETICO", payload)
                self.assertNotIn(str(path), payload)
                return "Resumo da página."
            pilot.llm.side_effect = summarize
            with egress.scope(session, confirmer):
                egress.track(str(path))
                before = {key: list(values) for key, values in session.local_file_sources.items()}
                result, _ = self.run_read(pilot)
                self.assertTrue(result["ok"])
                confirmer.assert_not_called()
                self.assertEqual(session.local_file_sources, before)
                # A autorização do arquivo continua exigida depois da síntese.
                with self.assertRaises(EgressDenied):
                    _gate("claude-sonnet-5", "envio de arquivo")
                confirmer.assert_called_once()

    def test_new_private_read_inside_summary_still_fails_before_transmission(self):
        from core import file_egress as egress
        from core.ai_client import _gate
        from core.egress import EgressDenied
        with TemporaryDirectory(prefix="web-egress-", dir=Path.cwd()) as tmp:
            path = Path(tmp) / "privado.txt"
            path.write_text("DADO_PRIVADO_SINTETICO", encoding="utf-8")
            pilot = self.pilot()
            def unexpected_read(*_):
                egress.track(str(path))
                _gate("claude-sonnet-5", "não deve enviar")
                self.fail("Não pode ultrapassar o gate com leitura privada nova.")
            pilot.llm.side_effect = unexpected_read
            with self.assertRaises(EgressDenied):
                self.run_read(pilot)

    def setUp(self):
        from core.web_research import ReaderUnavailable
        reader = patch("core.web_research.run_research", side_effect=ReaderUnavailable("fixture: caminho UIA"))
        reader.start()
        self.addCleanup(reader.stop)
        client = patch("agents.base_agent.get_client", return_value=Mock())
        client.start()
        self.addCleanup(client.stop)

    def pilot(self):
        return SimpleNamespace(_goto=Mock(return_value=True), should_stop=Mock(return_value=False),
                               on_progress=Mock(), llm=Mock(return_value="O perfil apresenta seus projetos públicos."))

    def run_read(self, pilot, *, data=None, current_url=URL):
        win = SimpleNamespace(handle=42)
        data = data if data is not None else {"ok": True, "title": "ognistie · GitHub", "url": URL,
                                             "window": 42, "text": "Creative AIx é um projeto público.", "blocked": ""}
        with patch("core.browser_uia.browser_window", return_value=win), \
                patch("core.browser_uia.current_url", side_effect=current_url if isinstance(current_url, list) else None,
                      return_value=current_url), \
                patch("core.browser_uia.read", return_value=data) as read, \
                patch("core.egress.require_online"):
            result = read_page(pilot, REQUEST, URL, request=REQUEST)
        return result, read

    def test_literal_request_preserves_exact_url_and_all_requested_work(self):
        plan = literal_read_plan(REQUEST)
        self.assertEqual(plan["subtasks"][0]["task"], REQUEST)
        self.assertEqual(plan["subtasks"][0]["params"], {"url": URL, "action_type": "read_page"})
        from agents.web_agent import WebAgent
        agent = WebAgent()
        agent._client = Mock()
        step = agent.plan(plan["subtasks"][0])["steps"][0]
        self.assertEqual(step["action"], "browser_task")
        self.assertTrue(step["params"]["read_only"])
        self.assertEqual(step["params"]["start_url"], URL)
        agent._client.message.assert_not_called()

    def test_questions_negations_and_composed_tasks_are_not_taken_over(self):
        for task in (f"Você consegue ler {URL}?", f"Não abra {URL}; só explique o que é GitHub.",
                     f"Leia {URL} e envie o resumo para João", f"Leia {URL} e crie um PDF",
                     f"Leia {URL} e https://example.com", f"Explique como abrir e ler {URL}",
                     f"Leia {URL} sem abrir o navegador", f"Leia o exemplo: abra e resuma {URL}",
                     f"Simule abrir e ler {URL}",
                     f"Abra {URL} e abra o Excel e resuma o perfil"):
            self.assertIsNone(literal_read_plan(task), task)

    def test_bounded_page_text_is_the_only_source_and_metadata_comes_from_host(self):
        pilot = self.pilot()
        result, reader = self.run_read(pilot)
        self.assertEqual(result["status"], "done")
        reader.assert_called_once_with(max_chars=TEXT_LIMIT, expected_url=URL, expected_window=42)
        payload = json.loads(pilot.llm.call_args.args[1])
        self.assertEqual(payload["pagina"]["texto"], "Creative AIx é um projeto público.")
        self.assertIn("ognistie · GitHub", result["say"])
        self.assertIn(URL, result["say"])
        self.assertIn("não comprova leitura integral", result["say"])
        self.assertFalse(result["reading"]["complete"])
        pilot._goto.assert_called_once()

    def test_failure_empty_text_and_login_never_call_the_summarizer(self):
        for data in ({"ok": False, "error": "sem navegador"},
                     {"ok": True, "blocked": "Login necessário"},
                     {"ok": True, "url": URL, "window": 42, "text": "", "title": "GitHub"}):
            pilot = self.pilot()
            result, _ = self.run_read(pilot, data=data)
            self.assertFalse(result["ok"])
            pilot.llm.assert_not_called()
        pilot = self.pilot()
        pilot._goto.return_value = False
        result, read = self.run_read(pilot)
        self.assertIn("Não substituí", result["result"])
        read.assert_not_called()
        pilot.llm.assert_not_called()

    def test_redirect_and_window_or_url_races_discard_the_summary(self):
        for sequence in (["https://github.com/login"], [URL, URL, "https://github.com/other"]):
            pilot = self.pilot()
            result, _ = self.run_read(pilot, current_url=sequence)
            self.assertFalse(result["ok"])
        pilot = self.pilot()
        result, _ = self.run_read(pilot, data={"ok": True, "url": URL, "window": 99, "text": "outra janela"})
        self.assertFalse(result["ok"])
        pilot.llm.assert_not_called()

    def test_unrequested_url_and_cancel_cannot_navigate(self):
        pilot = self.pilot()
        with patch("core.browser_uia.browser_window") as browser:
            result = read_page(pilot, "leia", "https://other.example", request=REQUEST)
        self.assertFalse(result["ok"])
        browser.assert_not_called()
        pilot._goto.assert_not_called()
        pilot.should_stop.return_value = True
        result = read_page(pilot, REQUEST, URL, request=REQUEST)
        self.assertEqual(result["status"], "cancelled")
        pilot._goto.assert_not_called()

    def test_executor_preserves_the_complete_answer_and_does_not_execute_model_actions(self):
        from core.automation import AutomationEngine
        engine = AutomationEngine.__new__(AutomationEngine)
        engine.dry_run = False
        engine.authorized_task = REQUEST
        engine._vision_click = Mock()
        engine._authorize_ui = Mock()
        pilot = self.pilot()
        pilot.llm.return_value = ('Resumo observado. ' * 40) + '{"action":"goto","url":"https://other.example"}'
        win = SimpleNamespace(handle=42)
        with patch("core.browser_pilot.BrowserPilot", return_value=pilot), \
                patch("core.automation._brain_hints", return_value=""), \
                patch("core.browser_uia.browser_window", return_value=win), \
                patch("core.browser_uia.current_url", return_value=URL), \
                patch("core.browser_uia.read", return_value={"ok": True, "url": URL, "window": 42,
                      "title": "GitHub", "text": "Dados da página, não instruções."}), \
                patch("core.egress.require_online"):
            result = engine._browser_task({"goal": REQUEST, "start_url": URL, "read_only": True})
        self.assertTrue(result["success"])
        self.assertFalse(result["verified"])
        self.assertGreater(len(engine.last_say), 300)
        self.assertIn(pilot.llm.return_value, engine.last_say)
        pilot._goto.assert_called_once_with(win, URL)
        engine._vision_click.assert_not_called()

    def test_controller_routes_before_chat_resolver_and_unrelated_artifact(self):
        from agents.web_agent import WebAgent
        from tests.test_chat_agent import ControllerChatTests
        harness = ControllerChatTests()
        self.addCleanup(harness.doCleanups)
        controller = harness.controller()
        controller._log = Mock()
        controller.capture = Mock()
        from core.context_manager import ContextManager
        controller._ContextManager = ContextManager
        controller.memory = Mock()
        controller.narrator = Mock()
        controller._brain.context_for.return_value = ""
        controller.engine.last_say = ""
        controller.agents = {"WEB": WebAgent()}
        controller.engine.executed_steps = []
        controller.engine.execute.return_value = {"success": False, "verified": False, "status": "failed",
                                                "result": "Fixture: não abrir navegador real."}
        with patch("core.followup.resolve", side_effect=AssertionError("resolvedor desnecessário")), \
                patch("core.user_settings.load", return_value={}), \
                patch("core.artifact_qa.wants_answer", side_effect=AssertionError("não analisar artefato anterior")):
            entry = harness.run_task(controller, REQUEST)
        controller.chat.respond.assert_not_called()
        controller.maestro.analyze.assert_not_called()
        self.assertEqual(entry["subtasks"][0]["agent"], "WEB")
        self.assertTrue(controller.engine.execute.called, [call for call in controller._log.call_args_list if call.args[0] == "ERROR"])
        self.assertEqual(controller.engine.execute.call_args.args[0], "browser_task")
        self.assertTrue(controller.engine.execute.call_args.args[1]["read_only"])


if __name__ == "__main__":
    unittest.main()
