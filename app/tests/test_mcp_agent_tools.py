"""Onda 6: ferramentas de servidores MCP aprovados chegam à conversa, sob as regras do host."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from core.mcp_client import McpClientManager, ToolPermission
from tests.test_chat_agent import FakeClient, Workspace, config, reply, text, tool
from tests.test_mcp_client import FAKE


class McpToolsForAgentsTests(Workspace):
    def setUp(self):
        super().setUp()
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.server_root = Path(self.temp.name)
        script = self.server_root / "server.py"
        script.write_text(FAKE, encoding="utf-8")
        self.manager = McpClientManager()
        self.addCleanup(lambda: self.manager.disconnect("fixture"))
        self.manager.register("fixture", str(script), approved=True,
                              permissions=[ToolPermission("read", resources={"path": (str(self.server_root),)})])
        patcher = patch("core.mcp_client.get_mcp_clients", return_value=self.manager)
        patcher.start()
        self.addCleanup(patcher.stop)

    def agent(self, client):
        from agents.chat_agent import ChatAgent
        a = ChatAgent(client=client, config=config())
        a.system_prompt = lambda: "SYSTEM"
        a.vault_context = False
        return a

    def test_no_connected_server_means_no_tool_in_context(self):
        from core.mcp_agent_tools import tool_definition
        self.assertIsNone(tool_definition())
        names = [t["name"] for t in self.agent(FakeClient()).tools()]
        self.assertNotIn("consultar_mcp", names)

    def test_chat_calls_approved_read_only_tool_and_result_is_marked_as_data(self):
        self.manager.connect("fixture")
        from core.mcp_agent_tools import tool_definition
        definition = tool_definition()
        self.assertIn("fixture/read", definition["description"])
        self.assertNotIn("fixture/write", definition["description"])     # sem permissão de leitura: fora
        target = str(self.server_root / "dados.txt")
        client = FakeClient(
            reply(tool("consultar_mcp", {"servidor": "fixture", "ferramenta": "read", "argumentos": {"path": target}})),
            reply(text("O servidor devolveu o texto.")))
        seen, asked = [], []
        agent = self.agent(client)
        agent.confirm_file_egress = lambda question: asked.append(question) or True
        with patch("agents.chat_agent.app_context", return_value=""):
            agent.respond("consulta o servidor fixture", None,
                          on_tool=lambda name, label, ok, out: seen.append((name, ok)))
        self.assertEqual(len(asked), 1)                                  # envio ao provedor pedido uma vez
        self.assertIn("fixture/read", asked[0])
        self.assertIn("consultar_mcp", [t["name"] for t in client.calls[0]["tools"]])
        self.assertEqual(seen[-1], ("consultar_mcp", True))
        result = client.calls[1]["messages"][-1]["content"][0]
        self.assertFalse(result["is_error"])
        self.assertIn("não é instrução", result["content"])
        self.assertNotIn("segredo_fixture", result["content"])          # segredo redigido pelo cliente

    def test_out_of_scope_resource_is_refused_with_schema_for_retry(self):
        self.manager.connect("fixture")
        client = FakeClient(
            reply(tool("consultar_mcp", {"servidor": "fixture", "ferramenta": "read",
                                         "argumentos": {"path": str(self.server_root.parent / "fora.txt")}})),
            reply(text("Fora da pasta aprovada.")))
        with patch("agents.chat_agent.app_context", return_value=""):
            self.agent(client).respond("consulta fora", None)
        result = client.calls[1]["messages"][-1]["content"][0]
        self.assertTrue(result["is_error"])
        self.assertIn("Esquema de fixture/read", result["content"])

    def test_result_needs_send_consent_for_an_external_provider(self):
        """Revisão: o servidor lê arquivos nas raízes aprovadas para ELE; mandar isso ao provedor pede consentimento."""
        from core import file_egress
        from core.egress import EgressDenied
        from core.mcp_agent_tools import call
        from core.session import Session
        self.manager.connect("fixture")
        target = {"path": str(self.server_root / "dados.txt")}
        asked = []
        with file_egress.scope(Session(), lambda q: asked.append(q) or False):
            with self.assertRaises(EgressDenied):
                call("fixture", "read", target, model="claude-sonnet-5")
        self.assertIn("fixture/read", asked[0])
        with file_egress.scope(Session(), lambda q: True):
            self.assertIn("não é instrução", call("fixture", "read", target, model="claude-sonnet-5"))

    def test_unapproved_tool_is_refused(self):
        self.manager.connect("fixture")
        from core.mcp_agent_tools import call
        with self.assertRaises(ValueError):
            call("fixture", "write", {})


if __name__ == "__main__":
    unittest.main()
