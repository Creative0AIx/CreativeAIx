"""Depois de agir, a conversa confere o resultado e continua: sem segundo executor, com limite e sem insistir."""
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from agents.chat_agent import ChatAgent, ChatResult
from core import action_result
from core.learned_plans import LearnedPlans
from core.session import Session
from core.task_ledger import TaskLedger
from desktop.controller import Controller

SAID = "consegue organizar isso para mim?"
OK = {"success": True, "verified": True, "result": "feito"}
FAIL = {"success": False, "verified": False, "effect_started": False, "result": "não encontrei a janela"}


def act(task, follow=False):
    return ChatResult("act", "", task=task, follow=follow)


def answer(text):
    return ChatResult("answer", text)


class FollowThroughTest(unittest.TestCase):
    def run_request(self, chat, results, *, source="text", setting=True, approve=True, action="open_app",
                    dry_run=False, during=None, external=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        ledger = TaskLedger(Path(tmp.name))
        c = Controller.__new__(Controller)
        c.state, c._lock, c._run_id, c._tls = {"running": True}, threading.Lock(), 1, threading.local()
        c._tls.source = source
        c._cancel_event, c._plan_gate = threading.Event(), threading.Event()
        c._plan_ok, c._plan_token, c._voice_hints = False, "", {}
        c._start_watchdog = Mock()
        c._ai_client = Mock(metrics={})
        c._config = Mock(get=lambda key, default=None: default, get_model=lambda tier: "claude-opus-5-5")
        c._brain = Mock(last_skills={}, write_plan=Mock(return_value=None), context_for=Mock(return_value=""))
        c.capture, c.memory, c.narrator = Mock(), Mock(), Mock()
        c.session = Session()
        c.session.save = lambda *a, **k: None
        c._ContextManager = lambda: Mock(prepare_subtask=lambda s, i: s, extract=Mock(return_value={}),
                                         extract_from_results=Mock(return_value={}), after_subtask=Mock(),
                                         has_folder=False)
        worker = Mock(spec=["plan"])
        worker.plan.return_value = {"steps": [{"action": action, "params": {}, "description": "passo"}]}
        c.agents = {"SYSTEM": worker, "DESKTOP": worker}
        c.maestro = Mock(analyze=Mock(side_effect=lambda task, **_: {"analysis": task, "skills": [], "subtasks": [
            {"agent": "SYSTEM", "task": task, "params": {}, "original_task": task}]}))
        outcomes = iter(results)

        def execute(name, params, dry_run=False):
            if during:
                during(c)
            return {"action": name, "params": params, **next(outcomes)}

        c.engine = Mock(execute=Mock(side_effect=execute), workspace={}, last_say="")
        c.engine.vision = Mock()
        c.chat = Mock(respond=Mock(side_effect=list(chat)))
        c._after_turn, c._store_reply = Mock(), Mock()
        c._metrics_delta, c._emit_usage = (lambda before, after: {}), (lambda: None)
        c._wait_effect = Mock(return_value=approve)
        self.events, self.entries = [], []
        c._emit = lambda name, payload=None: self.events.append((name, payload or {}))
        with patch("core.learned_plans.get_learned", return_value=LearnedPlans(ledger.root / "learned.json")), \
                patch("core.task_ledger.get_ledger", return_value=ledger), \
                patch("desktop.controller.history_store.append", side_effect=self.entries.append), \
                patch("core.observer.observe", return_value=None), \
                patch("core.plan_validator.validate_steps", return_value=Mock(approved=True)), \
                patch("core.followup.resolve", return_value={"task": SAID, "kind": "new", "target": None}), \
                patch("core.followup.from_hint", return_value=None), \
                patch("agents.maestro.vault_plan", return_value=None), \
                patch("agents.maestro.continue_plan", return_value=None), \
                patch("core.existing_targets.existing_plan", return_value=None), \
                patch("core.user_settings.load", return_value={"plan_review": False, "follow_through": setting}), \
                patch("desktop.controller_follow.bus.emit") as emitted, \
                patch("time.sleep"), patch("core.action_logger.log_action"):
            if external is None:
                c._run(SAID, dry_run, False, 1)
            else:                                   # o caminho do MCP inteiro, com a thread de verdade
                c.state["running"] = False
                self.assertTrue(c.execute_task(external["goal"], source="mcp", external_plan=external["plan"]))
                limit = time.monotonic() + 20
                while c.state["running"] and time.monotonic() < limit:
                    threading.Event().wait(0.02)
                self.assertFalse(c.state["running"])
        self.replies = [call.args[1] for call in emitted.call_args_list if call.args[0] == "assistant_message"]
        return c

    def names(self):
        return [name for name, _ in self.events]

    def assert_finished_once(self, c):
        self.assertEqual(self.names().count("execution_finished"), 1)
        self.assertFalse(c.state["running"])

    def test_success_without_follow_keeps_the_direct_reply(self):
        c = self.run_request([act("abrir o editor")], [OK])
        self.assertEqual(c.chat.respond.call_count, 1)
        c._after_turn.assert_called_once()
        self.assertEqual(self.replies, [])
        self.assert_finished_once(c)

    def test_follow_flag_returns_the_result_to_the_conversation(self):
        c = self.run_request([act("abrir o editor", follow=True), answer("Abri o editor e conferi.")], [OK])
        second = c.chat.respond.call_args_list[1].kwargs
        self.assertIn('"estado": "executado"', second["followup"])
        self.assertEqual([r["text"] for r in self.replies], ["Abri o editor e conferi."])
        c._after_turn.assert_not_called()
        self.assertEqual(c._store_reply.call_args.args[2], "Abri o editor e conferi.")
        self.assertEqual([t.said for t in c.session.turns], [SAID])
        self.assertLess(self.names().index("answer"), self.names().index("execution_finished"))
        self.assert_finished_once(c)

    def test_failure_returns_even_without_the_flag_and_the_next_action_is_a_normal_execution(self):
        c = self.run_request([act("abrir o editor"), act("abrir o bloco de notas"), answer("Abri no bloco de notas.")],
                             [FAIL, OK])
        self.assertEqual([call.args[0] for call in c.maestro.analyze.call_args_list],
                         ["abrir o editor", "abrir o bloco de notas"])
        self.assertEqual(len(self.entries), 2)
        self.assertEqual((self.entries[1]["leg"], self.entries[1]["follow_up_of"]), (2, self.entries[0]["id"]))
        self.assertEqual([t.said for t in c.session.turns], [SAID])
        self.assertTrue(c.session.turns[-1].success)
        self.assertEqual([r["text"] for r in self.replies], ["Abri no bloco de notas."])
        self.assert_finished_once(c)

    def test_the_last_allowed_action_closes_the_chain_and_done_effects_are_not_repeated(self):
        from core.action_result import MAX_ACTIONS
        steps = [act(f"passo {n}", follow=True) for n in range(1, MAX_ACTIONS + 1)]
        c = self.run_request([*steps, answer("Todos os passos foram feitos.")], [OK] * MAX_ACTIONS)
        calls = c.chat.respond.call_args_list
        self.assertEqual([call.kwargs["allow_actions"] for call in calls[1:]], [True] * (MAX_ACTIONS - 1) + [False])
        self.assertIn(f"limite de {MAX_ACTIONS}", calls[MAX_ACTIONS].kwargs["check_action"]("passo extra"))
        self.assertEqual(c.engine.execute.call_count, MAX_ACTIONS)
        self.assert_finished_once(c)

    def test_every_execution_keeps_the_standard_state_and_remembers_an_unconfirmed_effect(self):
        from desktop.mcp_gateway import _summary
        c = self.run_request([act("abrir o editor")],
                             [{"success": False, "status": "uncertain", "effect_started": True, "result": "sem prova"}])
        self.assertEqual(self.entries[0]["action_state"],
                         {"estado": "incerto", "efeito": "desconhecido", "pode_repetir": False})
        summary = _summary(self.entries[0])
        self.assertEqual((summary["state"], summary["effect"], summary["may_repeat"]), ("incerto", "unknown", False))
        self.assertTrue(c.session.turns[-1].summary.startswith("[efeito não confirmado"))

    def test_voice_mcp_dry_run_and_the_setting_off_never_follow(self):
        for options in ({"source": "voice"}, {"source": "mcp"}, {"source": None}, {"setting": False}):
            with self.subTest(options=options):
                c = self.run_request([act("abrir o editor", follow=True)], [FAIL], **options)
                self.assertEqual(c.chat.respond.call_count, 1)
                c._after_turn.assert_called_once()
                self.assert_finished_once(c)

    def test_person_denial_stops_without_another_model_call(self):
        def deny(controller):
            controller._denied_run = 1
        c = self.run_request([act("enviar a mensagem", follow=True)],
                             [{"success": False, "status": "rejected", "effect_started": False, "result": "negado"}],
                             during=deny)
        self.assertEqual(c.chat.respond.call_count, 1)
        c._after_turn.assert_called_once()
        self.assert_finished_once(c)

    def test_cancel_during_the_action_ends_the_request(self):
        c = self.run_request([act("abrir o editor", follow=True)], [OK], during=lambda x: x._cancel_event.set())
        self.assertEqual(c.chat.respond.call_count, 1)
        self.assertEqual(self.replies, [])
        self.assert_finished_once(c)

    def test_next_step_after_reading_external_content_needs_approval(self):
        c = self.run_request([act("ler a página", follow=True), act("enviar o resumo")], [OK], approve=False,
                             action="web_read")
        self.assertIn("enviar o resumo", c._wait_effect.call_args.args[0])
        self.assertEqual(c.engine.execute.call_count, 1)
        self.assertIn("Parei antes do próximo passo", self.replies[0]["text"])
        self.assert_finished_once(c)

    def test_external_plan_runs_without_any_model_call(self):
        from core import ai_client
        from core.external_plan import build
        with patch("core.plan_validator.validate_steps", return_value=Mock(approved=True)):
            plan = build("aguarde um segundo", "espera", [
                {"agent": "DESKTOP", "task": "esperar", "steps": [{"action": "wait", "params": {"seconds": 1}}]}])
        blocked = []
        c = self.run_request([], [OK], external={"goal": "aguarde um segundo", "plan": plan},
                             during=lambda _: blocked.append(ai_client.models_blocked()))
        self.assertEqual(blocked, [True])          # uma chamada escondida nesta thread falharia
        self.assertFalse(ai_client.models_blocked())
        c.maestro.analyze.assert_not_called()
        c.chat.respond.assert_not_called()
        worker = c.agents["DESKTOP"]
        worker.plan.assert_not_called()            # os passos vêm prontos do cérebro externo
        self.assertEqual(c.engine.execute.call_args.args[0], "wait")
        self.assert_finished_once(c)

    def test_model_failure_still_tells_what_happened(self):
        c = self.run_request([act("abrir o editor", follow=True), RuntimeError("fora do ar")], [OK])
        self.assertIn("sem conferência independente", self.replies[0]["text"])
        self.assert_finished_once(c)


class ActionResultTest(unittest.TestCase):
    def build(self, rows, **entry):
        return action_result.build("abrir", entry, rows)

    def test_effect_states_decide_whether_it_may_repeat(self):
        unknown = self.build([{"action": "web_click", "success": False, "outcome": "uncertain",
                               "effect_started": True}], success=False)
        self.assertEqual((unknown["estado"], unknown["efeito"], unknown["pode_repetir"]),
                         ("incerto", "desconhecido", False))
        untouched = self.build([{"action": "open_app", "success": False, "effect_started": False,
                                 "outcome": "pre_effect_failure"}], success=False, error="não abriu")
        self.assertEqual((untouched["estado"], untouched["efeito"], untouched["pode_repetir"]),
                         ("falhou", "nao_iniciado", True))
        denied = action_result.build("enviar", {"success": False}, [], denied=True)
        self.assertEqual(denied["estado"], "recusado")
        self.assertFalse(action_result.should_follow(denied, asked=True, leg=1))

    def test_done_or_unknown_effect_is_not_repeated_and_a_clean_failure_may_be(self):
        done = [{"pedido": "Criar a pasta", "efeito": "feito"}, {"pedido": "abrir o site", "efeito": "nao_iniciado"}]
        self.assertIn("já foi executada", action_result.repeat_error("criar a pasta.", done))
        self.assertEqual(action_result.repeat_error("abrir o site", done), "")
        self.assertEqual(action_result.repeat_error("outra coisa", done), "")

    def test_packet_is_bounded_and_marks_external_reads_only_when_they_worked(self):
        rows = [{"action": "web_read", "success": True, "result": "x" * 900} for _ in range(40)]
        packet = self.build(rows, success=True)
        self.assertLessEqual(len(action_result.to_text(packet)), action_result.MAX_PACKET)
        self.assertTrue(action_result.external_content(rows))
        self.assertFalse(action_result.external_content([{"action": "web_read", "success": False}]))


class ChatAgentFollowUpTest(unittest.TestCase):
    def test_result_goes_as_app_data_without_web_tools_and_the_flag_is_read(self):
        from tests.test_chat_agent import FakeClient, config, reply, tool as tool_use
        from agents.chat_agent import ACT
        client = FakeClient(reply(tool_use(ACT, {"pedido": "abrir o relatório", "acompanhar": True})))
        result = ChatAgent(client=client, config=config()).respond(
            SAID, Session(), followup='{"estado": "falhou"}', check_action=lambda task: "")
        self.assertTrue(result.follow)
        sent = client.calls[0]["messages"][-1]["content"]
        self.assertIn("<resultado_da_acao>", sent)
        self.assertIn('{"estado": "falhou"}', sent)
        self.assertNotIn("pesquisar_na_web", [t.get("name") for t in client.calls[0]["tools"]])

    def test_refused_repeat_goes_back_to_the_model_as_a_tool_error(self):
        from tests.test_chat_agent import FakeClient, config, reply, text, tool as tool_use
        from agents.chat_agent import ACT
        client = FakeClient(reply(tool_use(ACT, {"pedido": "criar a pasta"})), reply(text("Já estava criada.")))
        result = ChatAgent(client=client, config=config()).respond(
            SAID, Session(), followup="{}", check_action=lambda task: "essa ação já foi executada")
        self.assertEqual((result.kind, result.text), ("answer", "Já estava criada."))
        self.assertIn("já foi executada", client.calls[1]["messages"][-1]["content"][0]["content"])


if __name__ == "__main__":
    unittest.main()
