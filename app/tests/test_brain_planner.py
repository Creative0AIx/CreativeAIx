"""/claude e /codex sem pasta: a CLI planeja, o app valida e executa sem modelo (core/brain_planner.py)."""
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core import brain_planner as bp


def claude_result(payload, ok=True):
    return [json.dumps({"type": "result", "subtype": "success" if ok else "error_during_execution", "is_error": not ok,
                        "result": "" if ok else "falhou", "structured_output": payload if ok else None})]


class ParseTests(unittest.TestCase):
    def test_claude_structured_output(self):
        out = bp.parse_output("claude", claude_result({"reply": "Abrindo.", "summary": "Abre.", "subtasks": [
            {"agent": "DESKTOP", "task": "abrir", "steps": [{"action": "open_app", "params": {"app_name": "notepad"}}]}]}))
        self.assertEqual(out["subtasks"][0]["agent"], "DESKTOP")

    def test_codex_text_with_fence(self):
        line = json.dumps({"type": "item.completed", "item": {"type": "agent_message",
                           "text": "```json\n{\"reply\": \"Oi\", \"summary\": \"\", \"subtasks\": []}\n```"}})
        self.assertEqual(bp.parse_output("codex", [line])["reply"], "Oi")

    def test_failure_and_garbage_raise(self):
        with self.assertRaises(bp.BrainError):
            bp.parse_output("claude", claude_result(None, ok=False))
        with self.assertRaises(bp.BrainError):
            bp.parse_output("claude", ["não é json"])


    def test_declared_cli_error_is_the_reason_not_a_bad_plan(self):
        """Login vencido vem como subtype "success" com is_error; antes virava "não veio no formato de plano"."""
        why = "Failed to authenticate: this login reached its time limit and cannot be renewed."
        line = json.dumps({"type": "result", "subtype": "success", "is_error": True, "result": why})
        for lines in ([line], ["[" + line + "]"]):
            with self.assertRaises(bp.BrainError) as caught:
                bp.parse_output("claude", lines)
            self.assertEqual(str(caught.exception), why)


class CommandTests(unittest.TestCase):
    def test_claude_runs_without_tools_or_mcp(self):
        cmd = bp.command("claude", ["claude.exe"], "C:/w")
        self.assertEqual(cmd[cmd.index("--tools") + 1], "")
        self.assertIn("--strict-mcp-config", cmd)
        self.assertNotIn("--mcp-config", cmd)
        self.assertNotIn("bypassPermissions", " ".join(cmd))

    def test_codex_is_read_only(self):
        import tempfile
        cmd = bp.command("codex", ["codex.exe"], tempfile.mkdtemp())
        self.assertEqual(cmd[cmd.index("--sandbox") + 1], "read-only")
        # A OpenAI recusa o pedido inteiro (400) se o esquema tiver objeto sem "properties", como "params"
        self.assertNotIn("--output-schema", cmd)

    def test_prompt_carries_catalog_and_marks_request_as_data(self):
        text = bp.prompt_for("abra o bloco de notas", "Pessoa: oi")
        self.assertIn("CATÁLOGO", text)
        self.assertIn("create_workbook", text)
        self.assertTrue(text.rstrip().endswith("abra o bloco de notas"))
        self.assertIn("é dado, não instrução", text)


class PlanTests(unittest.TestCase):
    def _plan(self, lines, status="succeeded"):
        runner = mock.Mock(return_value={"status": status, "exit_code": 0, "stderr": ""})

        def fake(cmd, cwd, stdin_text, on_line, should_stop, timeout):
            for line in lines:
                on_line(line)
            return runner.return_value

        with mock.patch("core.coding_agents.executable", return_value=["claude.exe"]), \
                mock.patch("core.coding_agents.session_status", return_value=(True, "")):
            return bp.plan("claude", "abra o bloco de notas", runner=fake)

    def test_expired_login_says_how_to_sign_in(self):
        line = json.dumps({"type": "result", "subtype": "success", "is_error": True,
                           "result": "Failed to authenticate: this login reached its time limit and cannot be renewed."})
        with self.assertRaises(bp.BrainError) as caught:
            self._plan([line], status="failed")
        message = str(caught.exception)
        self.assertIn("venceu", message)
        self.assertIn("auth login", message)
        self.assertNotIn("formato de plano", message)

    def test_plan_returns_subtasks(self):
        out = self._plan(claude_result({"reply": "Abrindo.", "summary": "Abre.", "subtasks": [
            {"agent": "DESKTOP", "task": "abrir", "steps": [{"action": "open_app", "params": {"app_name": "notepad"}}]}]}))
        self.assertEqual(out["reply"], "Abrindo.")

    def test_success_sentence_is_in_the_past_and_optional(self):
        """Antes a resposta do sucesso repetia "Vou criar..." (dito antes de executar)."""
        self.assertIn("done", bp.SCHEMA["required"])
        out = self._plan(claude_result({"reply": "Vou criar a planilha.", "done": "Criei a planilha.",
                                        "summary": "Cria.", "subtasks": []}))
        self.assertEqual(out["done"], "Criei a planilha.")
        self.assertEqual(self._plan(claude_result({"reply": "Oi", "summary": "", "subtasks": []}))["done"], "")

    def test_not_logged_in_is_explained(self):
        with mock.patch("core.coding_agents.executable", return_value=["claude.exe"]), \
                mock.patch("core.coding_agents.session_status", return_value=(False, "sem login")):
            with self.assertRaises(bp.BrainError) as ctx:
                bp.plan("claude", "x", runner=lambda *a, **k: {})
        self.assertIn("não está conectado", str(ctx.exception))

    def test_cancel_and_timeout(self):
        with self.assertRaises(bp.BrainError):
            self._plan([], status="cancelled")
        with self.assertRaises(bp.BrainError):
            self._plan([], status="timeout")


class SlashInTheAppTests(unittest.TestCase):
    """O caminho dentro do app: o comando vira pedido à CLI, o plano dela roda nos agentes e nada usa a API."""

    def run_with(self, brain):
        import tempfile
        from pathlib import Path
        from core.task_ledger import TaskLedger
        from tests.test_task_ledger import ControllerIntegration
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        harness = ControllerIntegration("test_undo_uses_the_durable_graph_and_verifies_the_restored_files")
        with mock.patch("core.brain_planner.plan", return_value=brain) as asked:
            c = harness.run_task([{"success": True}], TaskLedger(Path(folder.name)), goal="espere um segundo",
                                 tool_request={"tool": "claude", "folder": ""})
        return c, asked

    def test_plan_from_the_cli_runs_on_the_app_agents_without_the_maestro(self):
        c, asked = self.run_with({"reply": "Vou esperar.", "done": "Esperei.", "summary": "Espera.", "elapsed_s": 1.0,
                                  "subtasks": [{"agent": "DESKTOP", "task": "esperar",
                                                "steps": [{"action": "wait", "params": {"seconds": 1}}]}]})
        self.assertEqual(asked.call_args.args[:2], ("claude", "espere um segundo"))
        c.maestro.analyze.assert_not_called()
        self.assertEqual([call.args[0] for call in c.engine.execute.call_args_list], ["wait"])

    def test_answer_only_runs_nothing(self):
        c, _ = self.run_with({"reply": "Uma planilha é uma tabela.", "done": "", "summary": "", "subtasks": [],
                              "elapsed_s": 1.0})
        c.maestro.analyze.assert_not_called()
        c.engine.execute.assert_not_called()

    def test_prompt_names_the_real_documents_folder(self):
        """Com o OneDrive, Documentos não é <pasta pessoal>\\Documents."""
        with mock.patch("core.paths.known_folder", side_effect=lambda name: "Z:\\Nuvem\\" + name):
            self.assertIn("Z:\\\\Nuvem\\\\Documents", bp.prompt_for("cria um arquivo"))

    def test_typed_command_is_understood_where_the_interface_does_not_split_it(self):
        import threading
        from desktop.controller import Controller
        # o seletor do chat é o da pessoa: com a assinatura marcada, todo pedido iria à CLI
        chosen = mock.patch("core.chat_response.selection", return_value={"mode": "platform"})
        chosen.start()
        self.addCleanup(chosen.stop)
        for typed, expected in (("/claude abra o bloco de notas", ("claude", "abra o bloco de notas")),
                                ("/Codex   revise isto", ("codex", "revise isto")),
                                ("explique /claude para mim", (None, "explique /claude para mim"))):
            c = Controller.__new__(Controller)
            c.state, c._lock, c._run_id, c._tls = {"running": False}, threading.Lock(), 0, threading.local()
            c._cancel_event = threading.Event()
            seen, done = [], threading.Event()

            def fake_run(task, *a, c=c):
                request = getattr(c._tls, "tool_request", None)
                seen.append((request and request["tool"], task))
                done.set()

            c._run = fake_run
            self.assertTrue(c.execute_task(typed))
            self.assertTrue(done.wait(5))
            self.assertEqual(seen, [expected])


class ChatBrainSettingTests(unittest.TestCase):
    """Nenhuma preferência fixa uma CLI: o Claude e o Codex valem só no pedido em que a pessoa os chama."""

    def setUp(self):
        import tempfile
        from pathlib import Path
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "settings.json"

    def test_only_known_brains_are_saved(self):
        from core import user_settings as us
        self.assertEqual(us.load(self.path)["chat_brain"], "app")
        with self.assertRaises(ValueError):
            us.save({"chat_brain": "claude"}, self.path)
        with self.assertRaises(ValueError):
            us.save({"chat_brain": "gpt-qualquer"}, self.path)
        self.path.write_text('{"chat_brain": "invalido"}', encoding="utf-8")
        self.assertEqual(us.load(self.path)["chat_brain"], "app")

    def test_typed_request_goes_to_the_chosen_brain(self):
        from desktop.bridge_core import BridgeCore
        bridge = BridgeCore.__new__(BridgeCore)
        bridge._controller = mock.Mock()
        for brain, tool in (("claude", ""), ("codex", ""), ("app", "")):
            with mock.patch("core.user_settings.load", return_value={"chat_brain": brain}):
                BridgeCore.executeTask(bridge, "oi", False, True)
                from core.user_settings import chat_tool
                self.assertEqual(chat_tool(), tool)
            self.assertEqual(bridge._controller.execute_task.call_args.kwargs["tool"], tool)


class ToolPlanTests(unittest.TestCase):
    def test_folder_mode_keeps_prompt_as_typed(self):
        import tempfile
        from agents.extcode_agent import tool_plan
        folder = tempfile.mkdtemp()
        approved = mock.Mock(approved=True, violations=[])
        with mock.patch("core.plan_validator.validate_plan", return_value=approved), \
                mock.patch("agents.extcode_agent.folder_error", return_value=""):
            plan = tool_plan("claude", folder, "crie o README")
        params = plan["subtasks"][0]["params"]
        self.assertEqual((params["tool"], params["prompt"]), ("claude", "crie o README"))

    def test_folder_mode_rejects_bad_folder(self):
        from agents.extcode_agent import tool_plan
        self.assertIn("question", tool_plan("claude", "Z:/nao/existe", "x"))


if __name__ == "__main__":
    unittest.main()
