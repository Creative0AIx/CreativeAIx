"""Gateway MCP do app: classes de método, aprovação na janela do app, proxy stdio e configuração dos clientes."""
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import mcp_server
from desktop import mcp_gateway as g
from desktop.server import RPC_METHODS


class FakeBridge:
    def __init__(self):
        self.calls = []
        self._controller = None

    def harnessGet(self) -> str:
        self.calls.append(("harnessGet",))
        return json.dumps({"agents": {}})

    def harnessPatch(self, payload: str, label: str) -> str:
        self.calls.append(("harnessPatch", payload, label))
        return json.dumps({"harness": {"ok": True}})

    def brainRead(self, rel: str) -> str:
        self.calls.append(("brainRead", rel))
        return json.dumps({"text": "nota"})

    def labPromote(self, run_id: str) -> str:            # autoridade: nunca deve ser chamada
        self.calls.append(("labPromote", run_id))
        return "{}"


class FakeApprovals:
    def __init__(self, answer):
        self.answer, self.asked = answer, []

    def ask(self, summary, steps):
        self.asked.append((summary, steps))
        return self.answer


class FakeController:
    def __init__(self, accept=True):
        self.accept, self.tasks, self._run_id, self._plan_token = accept, [], 7, ""

    def execute_task(self, text, dry_run=False, generate_report=True, source="text", external_plan=None, tool=""):
        self.tasks.append((text, source))
        self.plans = getattr(self, "plans", []) + [external_plan]
        return self.accept


class ClassificationTests(unittest.TestCase):
    def test_every_bridge_method_has_exactly_one_class(self):
        groups = [g.READ, g.SENSITIVE, g.WRITE, g.AUTHORITY, g.UI_ONLY]
        self.assertEqual(sum(map(len, groups)), len(set().union(*groups)))
        self.assertEqual(set().union(*groups), set(RPC_METHODS))

    def test_authority_stays_out_of_reach(self):
        for name in ("approvePlan", "approvePlanSteps", "labPromote", "labPublish", "labRollback", "rsiDecide",
                     "providerKeySave", "fileEgressSet", "saveSettings", "devAct", "creatorApply", "attachFiles",
                     "mcpClientRegister", "suggestionApprove", "connectLocalClient"):
            self.assertIn(name, g.AUTHORITY)
            self.assertNotIn(name, g.EXPOSED)


class GatewayCallTests(unittest.TestCase):
    def gateway(self, answer=True):
        bridge, approvals = FakeBridge(), FakeApprovals(answer)
        return g.Gateway(bridge, approvals), bridge, approvals

    def test_read_runs_without_approval(self):
        gateway, bridge, approvals = self.gateway()
        result = json.loads(gateway.call("platform_read", {"method": "harnessGet"}))
        self.assertEqual(result, {"agents": {}})
        self.assertEqual(approvals.asked, [])

    def test_personal_read_needs_approval(self):
        gateway, bridge, approvals = self.gateway(answer=False)
        with self.assertRaises(g.ToolRefused):
            gateway.call("platform_read", {"method": "brainRead", "params": '["Notas/x.md"]'})
        self.assertEqual(bridge.calls, [])
        self.assertEqual(len(approvals.asked), 1)

    def test_change_shows_method_reason_and_params_then_runs_only_if_approved(self):
        gateway, bridge, approvals = self.gateway(answer=False)
        args = {"method": "harnessPatch", "params": '["{\\"response\\": {}}", "mcp"]', "reason": "ajustar tom"}
        with self.assertRaises(g.ToolRefused):
            gateway.call("platform_change", args)
        self.assertEqual(bridge.calls, [])
        summary, steps = approvals.asked[0]
        self.assertIn("harnessPatch", summary)
        self.assertTrue(any("ajustar tom" in step for step in steps))
        approvals.answer = True
        self.assertEqual(json.loads(gateway.call("platform_change", args)), {"harness": {"ok": True}})
        self.assertEqual(bridge.calls[0][0], "harnessPatch")

    def test_authority_is_refused_before_any_approval(self):
        gateway, bridge, approvals = self.gateway()
        for tool in ("platform_change", "platform_read"):
            with self.assertRaises(g.ToolRefused):
                gateway.call(tool, {"method": "labPromote", "params": '["r1"]', "reason": "x"}
                             if tool == "platform_change" else {"method": "labPromote", "params": '["r1"]'})
        self.assertEqual(approvals.asked, [])
        self.assertEqual(bridge.calls, [])

    def test_bad_arguments_are_refused(self):
        gateway, _, approvals = self.gateway()
        for name, args in (("platform_read", {}), ("platform_read", {"method": "harnessGet", "extra": 1}),
                           ("platform_change", {"method": "harnessPatch", "params": "{}", "reason": "x"}),
                           ("use_coding_agent", {"agent": "gemini", "folder": "C:/p", "prompt": "x"}),
                           ("run_task", {"text": "x", "wait_seconds": 999}), ("nope", {})):
            with self.assertRaises(g.ToolRefused, msg=name):
                gateway.call(name, args)
        self.assertEqual(approvals.asked, [])

    def test_run_task_goes_through_controller_after_approval(self):
        gateway, bridge, approvals = self.gateway()
        bridge._controller = FakeController()
        result = json.loads(gateway.call("run_task", {"text": "crie uma planilha"}))
        self.assertEqual(result["status"], "submitted")
        self.assertEqual(bridge._controller.tasks, [("crie uma planilha", "mcp")])
        approvals.answer = False
        with self.assertRaises(g.ToolRefused):
            gateway.call("use_coding_agent", {"agent": "codex", "folder": "C:/proj", "prompt": "testes"})
        self.assertEqual(len(bridge._controller.tasks), 1)

    def test_busy_app_is_reported(self):
        gateway, bridge, _ = self.gateway()
        bridge._controller = FakeController(accept=False)
        with self.assertRaises(g.ToolRefused):
            gateway.call("run_task", {"text": "x"})

    def test_waits_for_own_run_only(self):
        waits = []
        gateway = g.Gateway(FakeBridge(), FakeApprovals(True),
                            history_wait=lambda run_id, s: waits.append((run_id, s)) or {"run_id": run_id, "success": True})
        gateway.bridge._controller = FakeController()
        folder = tempfile.mkdtemp()
        # A pasta temporária do gate fica dentro do repositório, que a POL-010 recusa para o agente externo (com
        # razão); aqui só se testa o roteamento, então a checagem de passos aprova. Políticas: ExternalPlanToolTests.
        approved = mock.Mock(approved=True, violations=[])
        with mock.patch("core.plan_validator.validate_steps", return_value=approved):
            result = json.loads(gateway.call("use_coding_agent", {"agent": "claude", "folder": folder, "prompt": "x",
                                                                  "wait_seconds": 30}))
        self.assertEqual((result["status"], result["run_id"]), ("finished", 7))
        self.assertEqual(waits, [(7, 30)])
        self.assertIn("Claude Code", gateway.bridge._controller.tasks[0][0])
        plan = gateway.bridge._controller.plans[0]                     # direto ao EXTCODE, sem Maestro
        self.assertEqual(plan["subtasks"][0]["steps"][0]["action"], "ext_code_task")
        self.assertTrue(plan["external"])

    def test_large_result_is_truncated_with_notice(self):
        text = g._fit({"x": "a" * (g.RESULT_LIMIT * 2)})
        self.assertLessEqual(len(text.encode("utf-8")), g.RESULT_LIMIT + 100)
        self.assertTrue(json.loads(text)["truncated"])


class ExternalPlanToolTests(unittest.TestCase):
    def setUp(self):
        self.bridge, self.approvals = FakeBridge(), FakeApprovals(True)
        self.bridge._controller = FakeController()
        self.gateway = g.Gateway(self.bridge, self.approvals)

    def plan(self, action="create_workbook"):
        manifest = {"name": "gastos", "sheets": [{"title": "Dados", "rows": [["Item", "Valor"], ["Luz", 100]], "charts": []}]}
        return {"goal": "Crie uma planilha de gastos", "summary": "planilha",
                "subtasks": [{"agent": "DATA", "task": "Criar a planilha de gastos",
                              "steps": [{"action": action, "params": {"manifest": manifest}}]}]}

    def test_catalog_lists_agents_and_manifests(self):
        data = json.loads(self.gateway.call("agents_catalog", {}))
        self.assertIn("create_workbook", data["agents"]["DATA"]["actions"])
        self.assertIn("workbook", data["manifests"])
        self.assertNotIn("browser_task", json.dumps(data))           # ações que chamam modelo no app ficam de fora

    def test_valid_plan_is_approved_then_sent_as_external(self):
        result = json.loads(self.gateway.call("agents_run_plan", self.plan()))
        self.assertEqual(result["status"], "submitted")
        sent = self.bridge._controller.plans[0]
        self.assertTrue(sent["external"])
        self.assertEqual(sent["subtasks"][0]["steps"][0]["action"], "create_workbook")
        self.assertIn("sem chamar modelo", self.approvals.asked[0][0])

    def test_action_outside_catalog_is_refused_before_approval(self):
        with self.assertRaises(g.ToolRefused):
            self.gateway.call("agents_run_plan", self.plan(action="run_python"))
        self.assertEqual(self.approvals.asked, [])
        self.assertEqual(self.bridge._controller.tasks, [])

    def test_refusal_in_app_runs_nothing(self):
        self.approvals.answer = False
        with self.assertRaises(g.ToolRefused):
            self.gateway.call("agents_run_plan", self.plan())
        self.assertEqual(self.bridge._controller.tasks, [])

    def test_subtasks_must_be_objects(self):
        with self.assertRaises(g.ToolRefused):
            self.gateway.call("agents_run_plan", {"goal": "x", "subtasks": ["texto"]})


class CatalogPolicyTests(unittest.TestCase):
    def test_catalog_only_offers_actions_the_policies_accept(self):
        from core.external_plan import CATALOG
        from core.file_contracts import FIELDS
        self.assertLessEqual(set(CATALOG["FILE"]), set(FIELDS))
        self.assertLessEqual(set(CATALOG["CODE"]), {"create_project", "create_document", "create_source_report",
                                                    "edit_project", "revert_project"})
        self.assertLessEqual(set(CATALOG["DATA"]), {"create_workbook", "create_document"})
        self.assertEqual(set(CATALOG["EXTCODE"]), {"ext_code_task"})
        blocked = {"run_python", "run_command", "pip_install", "browser_task", "app_task"}
        for agent, actions in CATALOG.items():
            self.assertFalse(blocked & set(actions), agent)


class ReadableNamesTests(unittest.TestCase):
    """Teste real com o Claude (15/12/2026): "Lista de Tarefas" e o caminho completo no manifest.name passavam na
    validação e o construtor recusava na execução ("Nome deve conter apenas letras...")."""

    def test_names_written_by_the_brain_become_valid_file_names(self):
        from core.external_plan import safe_name
        cases = {"Lista de Tarefas": "Lista_de_Tarefas", "Relatório de Segurança — 2026": "Relatorio_de_Seguranca_2026",
                 "C:\\Users\\x\\alvo\\notas.xlsx": "notas", "___": "artefato", "gastos-2026": "gastos-2026"}
        for raw, expected in cases.items():
            with self.subTest(raw):
                self.assertEqual(safe_name(raw), expected)

    def test_build_normalizes_the_manifest_before_approval(self):
        from core.artifact_builder import _name
        from core.external_plan import build
        approved = mock.Mock(approved=True, violations=[])
        with mock.patch("core.plan_validator.validate_plan", return_value=approved), \
                mock.patch("core.plan_validator.validate_steps", return_value=approved):
            plan = build("crie um projeto", "Projeto", [{"agent": "CODE", "task": "criar", "steps": [
                {"action": "create_project", "params": {"manifest": {"name": "Lista de Tarefas", "files": []}}}]}])
        name = plan["subtasks"][0]["steps"][0]["params"]["manifest"]["name"]
        self.assertEqual(_name(name), "Lista_de_Tarefas")


class ChartColumnTests(unittest.TestCase):
    """Teste real com o Claude (15/12/2026): a planilha falhou com "Coluna de grafico invalida"."""

    def test_chart_column_is_counted_from_one_and_values_start_at_two(self):
        from core.external_plan import _named
        rows = [["Categoria", "Valor"], ["Aluguel", 1800], ["Total", "=SUM(B2:B2)"]]
        for given, expected in ((0, 2), (1, 2), (2, 2)):
            with self.subTest(given):
                params = _named({"manifest": {"name": "x", "sheets": [
                    {"title": "A", "rows": [list(r) for r in rows], "charts": [{"type": "bar", "column": given}]}]}})
                self.assertEqual(params["manifest"]["sheets"][0]["charts"], [{"type": "bar", "column": expected}])

    def test_chart_beyond_the_shortest_row_is_dropped_and_the_workbook_survives(self):
        from core.artifact_builder import validate_workbook
        from core.external_plan import _named
        params = _named({"manifest": {"name": "x", "sheets": [{"title": "A", "rows": [["a", 1, 2], ["b", 3]],
                                                               "charts": [{"type": "line", "column": 3}]}]}})
        self.assertEqual(params["manifest"]["sheets"][0]["charts"], [])
        validate_workbook(params["manifest"])


class AnswerInResultTests(unittest.TestCase):
    def test_task_result_carries_the_answer_of_a_question(self):
        from desktop.mcp_gateway import _summary
        self.assertEqual(_summary({"id": "1", "answer": "Use consistência forte para saldo."})["answer"],
                         "Use consistência forte para saldo.")
        self.assertNotIn("answer", _summary({"id": "2"}))


class FollowSubmittedTaskTests(unittest.TestCase):
    """Bateria real de 15/12/2026: run_task devolvia "submitted" e mandava usar task_result, que não aceitava o
    número da tarefa nem esperava por ela (o cliente tinha de adivinhar pelo histórico)."""

    def gateway(self, finished):
        waits = []
        gate = g.Gateway(FakeBridge(), FakeApprovals(True),
                         history_wait=lambda run_id, s: waits.append((run_id, s)) or finished)
        return gate, waits

    def test_waits_for_the_given_run(self):
        gate, waits = self.gateway({"id": "x", "run_id": 7, "success": True, "answer": "pronto"})
        out = json.loads(gate.call("task_result", {"run_id": 7, "wait_seconds": 60}))
        self.assertEqual((out["status"], out["answer"]), ("finished", "pronto"))
        self.assertEqual(waits, [(7, 60)])

    def test_still_running_says_so(self):
        gate, _ = self.gateway(None)
        out = json.loads(gate.call("task_result", {"run_id": 8, "wait_seconds": 5}))
        self.assertEqual(out["status"], "running")

    def test_same_run_number_from_an_earlier_app_session_is_not_returned(self):
        """Revisão: o número da execução recomeça a cada abertura do app; sem espera, o histórico em disco
        devolvia a execução 8 de ontem como se fosse a de agora."""
        from unittest.mock import patch
        gate, waits = self.gateway(None)
        old_run = {"id": "ontem", "run_id": 8, "success": True, "answer": "resposta de outra sessão"}
        with patch("desktop.history_store.list_all", return_value=[old_run]):
            out = json.loads(gate.call("task_result", {"run_id": 8}))
        self.assertEqual(out["status"], "running")
        self.assertEqual(waits, [(8, 0)])


class DirectoryModeTests(unittest.TestCase):
    def test_directory_mode_hides_generic_tools_and_all_tools_are_annotated(self):
        typed = {t["name"] for t in g.tool_definitions(generic=False)}
        self.assertFalse(typed & g.GENERIC_TOOLS)
        self.assertIn("agents_run_plan", typed)
        for tool in g.tool_definitions(generic=True) + mcp_server.TOOLS:
            notes = tool["annotations"]
            self.assertTrue(tool.get("title") and notes.get("title"), tool["name"])
            self.assertIn("readOnlyHint", notes)
            self.assertIn("destructiveHint", notes)
            self.assertLessEqual(len(tool["name"]), 64)

    def test_model_calls_are_blocked_in_external_runs(self):
        from core import ai_client
        ai_client.block_models(True)
        try:
            with self.assertRaises(ai_client.ModelCallBlocked):
                ai_client._gate("claude-sonnet-5", "teste")
        finally:
            ai_client.block_models(False)
        self.assertFalse(ai_client.models_blocked())


class ApprovalTests(unittest.TestCase):
    def test_only_the_shown_token_resolves(self):
        shown, closed = [], []
        approvals = g.Approvals(lambda token, summary, steps: shown.append(token) or (lambda: closed.append(1)),
                                timeout=5)
        box = {}
        worker = threading.Thread(target=lambda: box.setdefault("ok", approvals.ask("s", ["a"])))
        worker.start()
        while not shown:
            time.sleep(0.01)
        self.assertFalse(approvals.resolve("outro", True))
        self.assertTrue(approvals.resolve(shown[0], True))
        worker.join(5)
        self.assertTrue(box["ok"])
        self.assertEqual(closed, [1])
        self.assertFalse(approvals.resolve(shown[0], True))         # token não reaproveita

    def test_timeout_refuses_and_closes(self):
        closed = []
        approvals = g.Approvals(lambda *a: (lambda: closed.append(1)), timeout=0.05)
        self.assertFalse(approvals.ask("s", []))
        self.assertEqual(closed, [1])

    def test_pending_person_confirmation_blocks_new_window(self):
        shown = []
        approvals = g.Approvals(lambda *a: shown.append(a), busy=lambda: True, timeout=1)
        with self.assertRaises(g.ToolRefused):
            approvals.ask("s", [])
        self.assertEqual(shown, [])


class ServerRoutingTests(unittest.TestCase):
    def tearDown(self):
        mcp_server.HOST = None

    def msg(self, method, params=None):
        return {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}

    def test_plain_server_stays_read_only(self):
        names = {tool["name"] for tool in mcp_server.handle(self.msg("tools/list"))["result"]["tools"]}
        self.assertFalse(names & g.TOOL_NAMES)

    def test_hosted_server_lists_and_routes_gateway_tools(self):
        mcp_server.HOST = g.Gateway(FakeBridge(), FakeApprovals(False))
        names = {tool["name"] for tool in mcp_server.handle(self.msg("tools/list"))["result"]["tools"]}
        self.assertTrue(g.TOOL_NAMES <= names)
        reply = mcp_server.handle(self.msg("tools/call", {"name": "platform_change", "arguments": {
            "method": "harnessPatch", "params": '["{}", "x"]', "reason": "teste"}}))
        self.assertTrue(reply["result"]["isError"])
        self.assertIn("não aprovou", reply["result"]["content"][0]["text"])

    def test_proxy_without_open_app_explains(self):
        with tempfile.TemporaryDirectory() as folder:
            proxy = mcp_server.AppProxy(Path(folder) / "gateway.json")
            names = {t["name"] for t in mcp_server.handle_gateway(self.msg("tools/list"), proxy)["result"]["tools"]}
            self.assertTrue(g.TOOL_NAMES <= names)
            reply = mcp_server.handle_gateway(self.msg("tools/call", {"name": "platform_methods", "arguments": {}}), proxy)
            self.assertTrue(reply["result"]["isError"])
            self.assertIn("Abra o Creative AIx", reply["result"]["content"][0]["text"])

    def test_proxy_refuses_non_loopback_connection_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "gateway.json"
            path.write_text(json.dumps({"url": "http://exemplo.com/mcp", "token": "x" * 40}), encoding="utf-8")
            with self.assertRaises(g.ToolRefused):
                mcp_server.AppProxy(path).call("platform_methods", {})

    def test_proxy_reaches_app_over_loopback_with_token(self):
        from core.mcp_http import McpHttpServer
        mcp_server.HOST = g.Gateway(FakeBridge(), FakeApprovals(True))
        token = "t" * 48
        with McpHttpServer(token) as server, tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "gateway.json"
            path.write_text(json.dumps({"url": f"http://127.0.0.1:{server.port}/mcp", "token": token}), encoding="utf-8")
            proxy = mcp_server.AppProxy(path)
            reply = mcp_server.handle_gateway(self.msg("tools/call", {"name": "platform_read", "arguments": {
                "method": "harnessGet"}}), proxy)
            self.assertFalse(reply["result"]["isError"])
            self.assertEqual(json.loads(reply["result"]["content"][0]["text"]), {"agents": {}})
            path.write_text(json.dumps({"url": f"http://127.0.0.1:{server.port}/mcp", "token": "x" * 48}), encoding="utf-8")
            reply = mcp_server.handle_gateway(self.msg("tools/call", {"name": "platform_methods", "arguments": {}}), proxy)
            self.assertTrue(reply["result"]["isError"])
            self.assertIn("401", reply["result"]["content"][0]["text"])


class InstallScriptTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        import install_mcp_clients
        self.mod = install_mcp_clients

    def test_claude_desktop_merge_keeps_other_servers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "claude_desktop_config.json"
            path.write_text(json.dumps({"mcpServers": {"outro": {"command": "x"}}, "theme": "dark"}), encoding="utf-8")
            self.mod.write_claude_desktop(path)
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["theme"], "dark")
            self.assertIn("outro", data["mcpServers"])
            self.assertEqual(data["mcpServers"]["creative-aix"]["args"][-1], "--gateway")
            self.assertTrue(path.with_name(path.name + ".bak").exists())
            self.mod.write_claude_desktop(path, remove=True)
            self.assertNotIn("creative-aix", json.loads(path.read_text(encoding="utf-8"))["mcpServers"])

    def test_invalid_claude_config_is_left_alone(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "claude_desktop_config.json"
            path.write_text("{quebrado", encoding="utf-8")
            self.assertIn("nada foi mudado", self.mod.write_claude_desktop(path))
            self.assertEqual(path.read_text(encoding="utf-8"), "{quebrado")

    def test_codex_block_is_idempotent_and_keeps_other_tables(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "config.toml"
            path.write_text('model = "gpt"\n\n[mcp_servers.outro]\ncommand = "y"\n', encoding="utf-8")
            self.mod.write_codex(path)
            self.mod.write_codex(path)
            text = path.read_text(encoding="utf-8")
            self.assertEqual(text.count("[mcp_servers.creative-aix]"), 1)
            self.assertIn("[mcp_servers.outro]", text)
            self.assertIn('model = "gpt"', text)
            self.mod.write_codex(path, remove=True)
            self.assertNotIn("creative-aix", path.read_text(encoding="utf-8"))
            self.assertIn("[mcp_servers.outro]", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
