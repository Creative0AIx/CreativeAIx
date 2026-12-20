"""Escolha da conversa não altera executores; MCP nunca vira execução ou fallback pago."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from core.chat_response import respond_mcp


class ChatResponseTests(unittest.TestCase):
    def test_api_planner_is_a_copy_and_original_model_is_preserved(self):
        from core.chat_response import selected_planner
        from types import SimpleNamespace
        original = SimpleNamespace(model="claude-sonnet-5", marker=object())
        with patch("core.user_settings.load", return_value={"chat_response": {"mode": "api", "model": "openai:gpt-5-mini"}}):
            candidate = selected_planner(original)
        self.assertIsNot(candidate, original)
        self.assertEqual(candidate.model, "openai:gpt-5-mini")
        self.assertEqual(original.model, "claude-sonnet-5")
        self.assertIs(candidate.marker, original.marker)

    def test_mcp_plan_is_admitted_only_for_actions_and_validated_by_the_host(self):
        manager = self.manager()
        manager.call.return_value = {"result": {"content": [], "structuredContent": {"plan": {
            "subtasks": [{"agent": "DESKTOP", "task": "abrir o bloco de notas", "params": {"app": "notepad"}}]}}}}
        self.assertEqual(self.respond(manager, allow_actions=False).kind, "failed")
        from core.plan_validator import validate_plan
        with patch("core.plan_validator.validate_plan", wraps=validate_plan) as validate:
            result = self.respond(manager, allow_actions=True)
        self.assertEqual(result.kind, "act")
        validate.assert_called_once()
        manager.call.return_value["result"]["structuredContent"]["plan"]["subtasks"][0]["agent"] = "ROOT_SHELL"
        self.assertEqual(self.respond(manager, allow_actions=True).kind, "failed")

    def test_no_authorized_roots_means_no_filesystem_tools_offered_to_chat(self):
        from agents.chat_agent import ChatAgent
        from tests.test_chat_agent import FakeClient, config, reply, text
        client = FakeClient(reply(text("Não tenho acesso aos seus arquivos sem um caminho autorizado. Qual relatório você quer atualizar?")))
        agent = ChatAgent(client=client, config=config())
        agent.system_prompt = lambda: "SYSTEM"
        with patch("agents.chat_agent.app_context", return_value=""), \
                patch("agents.chat_agent._mcp_tool", return_value=None):
            result = agent.respond("Atualiza aquele relatório.")
        offered = {tool.get("name") for tool in client.calls[0]["tools"]}
        self.assertFalse(offered & {"listar_pasta", "buscar_arquivos", "ler_arquivo", "ver_imagem"})
        self.assertEqual(result.kind, "answer")
        self.assertIn("nenhuma", str(client.calls[0]["messages"]))
        self.assertEqual(len(client.calls), 1)

    def test_api_selection_is_persisted_without_changing_execution_models(self):
        from core.user_settings import load, save
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            save({"models": {"strong": "claude-sonnet-5"}}, path)
            save({"chat_response": {"mode": "api", "model": "openai:gpt-5-mini"}}, path)
            result = load(path)
            self.assertEqual(result["models"], {"strong": "claude-sonnet-5"})
            self.assertEqual(result["chat_response"]["model"], "openai:gpt-5-mini")
            save({"chat_response": {"mode": "platform"}}, path)
            self.assertEqual(load(path)["models"], result["models"])
            with self.assertRaises(ValueError):
                save({"chat_response": {"mode": "mcp", "server": "fake"}}, path)
            self.assertEqual(load(path)["chat_response"], {"mode": "platform"})

    def manager(self, **tool_changes):
        tool = {"name": "chat", "permitted": True, "resources": {}, "inputSchema": {
            "type": "object", "properties": {"prompt": {"type": "string"}}, "required": ["prompt"]}}
        tool.update(tool_changes)
        return Mock(list_servers=Mock(return_value=[{"id": "fixture", "status": "conectado"}]),
                    tools=Mock(return_value={"tools": [tool]}),
                    call=Mock(return_value={"result": {"content": [{"type": "text", "text": "Resposta externa."}]}}))

    def respond(self, manager, **kwargs):
        with patch("core.mcp_client.get_mcp_clients", return_value=manager), \
                patch("core.egress.offline", return_value=False):
            return respond_mcp({"mode": "mcp", "server": "fixture", "tool": "chat"}, "Olá", **kwargs)

    def test_mcp_reply_sends_only_current_message_and_never_executes_returned_text(self):
        manager = self.manager()
        manager.call.return_value = {"result": {"content": [{"type": "text", "text": "Abra o navegador."}]}}
        on_text = Mock()
        result = self.respond(manager, on_text=on_text)
        self.assertEqual((result.kind, result.plan), ("answer", None))
        self.assertEqual(result.text, "Abra o navegador.")
        manager.call.assert_called_once_with("fixture", "chat", {"prompt": "Olá"})
        on_text.assert_called_once_with(result.text)

    def test_revoked_or_resource_scoped_tools_cannot_receive_chat(self):
        for changes in ({"permitted": False}, {"resources": {"prompt": ["C:/private"]}},
                        {"inputSchema": {"type": "object", "properties": {"prompt": {"type": "string"}},
                                         "required": ["prompt", "path"]}}):
            manager = self.manager(**changes)
            self.assertEqual(self.respond(manager).kind, "failed")
            manager.call.assert_not_called()

    def test_disconnect_error_and_cancel_never_fall_back_to_a_model(self):
        manager = self.manager()
        manager.list_servers.return_value = []
        self.assertEqual(self.respond(manager).kind, "failed")
        manager.call.assert_not_called()
        manager = self.manager()
        manager.call.return_value = {"result": {"isError": True, "content": []}}
        self.assertEqual(self.respond(manager).kind, "failed")
        manager = self.manager()
        self.assertEqual(self.respond(manager, should_stop=lambda: True).kind, "cancelled")
        manager.call.assert_not_called()

    def test_controller_uses_selected_api_only_for_chat(self):
        from agents.chat_agent import ChatResult
        from tests.test_chat_agent import ControllerChatTests
        harness = ControllerChatTests()
        self.addCleanup(harness.doCleanups)
        controller = harness.controller(ChatResult("answer", "Uma resposta."))
        with patch("core.user_settings.load", return_value={"chat_response": {"mode": "api", "model": "openai:gpt-5-mini"}}):
            entry = harness.run_task(controller, "me explique o que é uma API")
        self.assertEqual(controller.chat.model, "openai:gpt-5-mini")
        self.assertEqual(entry["chat_response"]["mode"], "api")
        controller.maestro.analyze.assert_not_called()
        controller.engine.execute.assert_not_called()

    def test_missing_web_source_reaches_chat_before_creating_a_pdf(self):
        from agents.chat_agent import ChatResult
        from core.document_artifact import artifact_route
        from tests.test_chat_agent import ControllerChatTests
        request = "Faça meu currículo profissional com base em meu perfil do LinkedIn (arquivo PDF) https://www.linkedin.com/in/fixture/"
        self.assertIsNone(artifact_route(request))
        harness = ControllerChatTests()
        self.addCleanup(harness.doCleanups)
        controller = harness.controller(ChatResult("answer", "Anexe o PDF do perfil para eu montar o currículo."))
        with patch("core.user_settings.load", return_value={}):
            entry = harness.run_task(controller, request)
        controller.chat.respond.assert_called_once()
        controller.engine.execute.assert_not_called()
        controller.maestro.analyze.assert_not_called()
        self.assertIn("Anexe", entry["answer"])


if __name__ == "__main__":
    unittest.main()
