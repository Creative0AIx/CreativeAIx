"""Regra do dono (25/12/2026): sem um modelo de API marcado no chat, quem pensa são os agentes com o modelo local.

Nenhuma API paga entra nesse caminho, em nenhuma thread; o modelo de API só responde quando é o marcado."""
import json
import socket
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

import httpx

from core import ai_client
from core.model_provider import OllamaProvider

LOCAL = "ollama:qwen3.5:2b-q4_K_M"


def selected(**source):
    return mock.patch("core.user_settings.load", return_value={"chat_response": source})


def configured(value=LOCAL):
    return mock.patch("core.config.get_config", return_value=mock.Mock(
        get=lambda key, default=None: value if key == "chat.platform_model" else default))


class Rule(unittest.TestCase):
    def setUp(self):
        self.addCleanup(ai_client.follow_selector, False)
        self.addCleanup(ai_client.force_model, "")
        ai_client.follow_selector()

    def test_platform_and_mcp_answer_with_the_local_model_in_every_thread(self):
        for source in ({"mode": "platform"}, {"mode": "mcp", "server": "s", "tool": "t"}):
            with selected(**source), configured():
                seen = []
                worker = threading.Thread(target=lambda: seen.append(ai_client._chosen("claude-opus-5-5")))
                worker.start()
                worker.join()
                self.assertEqual(seen, [LOCAL])
                with self.assertRaises(ai_client.ModelCallBlocked):
                    ai_client._gate("claude-opus-5-5", "modelo remoto")

    def test_only_the_marked_api_model_answers_in_api_mode(self):
        with selected(mode="api", model="claude-haiku-5-5"), configured():
            ai_client.force_model("claude-haiku-5-5")
            self.assertEqual(ai_client.local_brain(), "")
            self.assertEqual(ai_client._chosen("claude-opus-5-5"), "claude-haiku-5-5")

    def test_lab_work_keeps_its_own_model_and_scripts_are_not_affected(self):
        with selected(mode="platform"), configured():
            with ai_client.own_model():
                self.assertEqual(ai_client._chosen("claude-opus-5-5"), "claude-opus-5-5")
            ai_client.follow_selector(False)
            self.assertEqual(ai_client._chosen("claude-opus-5-5"), "claude-opus-5-5")

    def test_empty_setting_keeps_the_configured_models(self):
        with selected(mode="platform"), configured(""):
            self.assertEqual(ai_client._chosen("claude-sonnet-5"), "claude-sonnet-5")

    def test_a_failure_says_how_to_ask_a_bigger_model(self):
        from desktop.controller import local_limit
        with selected(mode="platform"), configured(), mock.patch("core.ollama_server.problem", return_value=""):
            message = local_limit("JSON irrecuperável.")
        self.assertIn("modelo local", message)
        self.assertIn("seletor do chat", message)
        with selected(mode="api", model="claude-haiku-5-5"), configured():
            self.assertEqual(local_limit("JSON irrecuperável."), "JSON irrecuperável.")


class SmallModelTools(unittest.TestCase):
    """O 2B gravou uma nota quando pediram para abrir o Bloco de Notas: gravar só quando a pessoa pede."""

    def offered(self, said):
        from agents.chat_agent import ChatAgent
        from tests.test_chat_agent import FakeClient, config, reply, text
        client = FakeClient(reply(text("ok")))
        agent = ChatAgent(client=client, config=config())
        agent.system_prompt = lambda: "SYSTEM"
        with mock.patch("core.ai_client.local_brain", return_value=LOCAL):
            agent.respond(said, None)
        self.assertEqual(agent.model, LOCAL)
        return {tool.get("name") for tool in client.calls[0]["tools"]}

    def test_write_tools_only_on_request(self):
        names = self.offered("abre o bloco de notas")
        self.assertIn("executar_no_computador", names)
        self.assertNotIn("anotar_no_diario", names)
        self.assertNotIn("abrir_no_computador", names)
        self.assertNotIn("web_search", names)
        self.assertIn("anotar_no_diario", self.offered("anota aí que a chave ficou com a vizinha"))


class OllamaContext(unittest.TestCase):
    """Sem num_ctx o Ollama corta o prompt dos agentes em 4.096 tokens e o plano sai inválido."""

    def test_agent_calls_get_a_large_context_and_no_thinking(self):
        sent = []

        def server(request):
            sent.append(json.loads(request.content))
            return httpx.Response(200, text=json.dumps(
                {"message": {"content": "ok"}, "done": True, "prompt_eval_count": 1, "eval_count": 1}) + "\n")

        OllamaProvider(httpx.MockTransport(server)).generate(LOCAL, "s", [{"role": "user", "content": "u"}],
                                                             max_tokens=64)
        self.assertEqual(sent[0]["options"]["num_ctx"], OllamaProvider.CONTEXT_TOKENS)
        self.assertIs(sent[0]["think"], False)

    def test_only_short_structured_answers_are_deterministic(self):
        sent = []

        def server(request):
            sent.append(json.loads(request.content))
            return httpx.Response(200, text=json.dumps(
                {"message": {"content": "{}"}, "done": True, "prompt_eval_count": 1, "eval_count": 1}) + "\n")

        provider = OllamaProvider(httpx.MockTransport(server))
        for tokens in (64, 16000):     # em código longo, temperatura 0 fez o 2B repetir até o limite
            provider.generate(LOCAL, "s", [{"role": "user", "content": "u"}], max_tokens=tokens,
                              schema={"type": "object"})
        self.assertEqual([row["options"]["temperature"] for row in sent], [0, 0.3])
        self.assertEqual({row["options"]["presence_penalty"] for row in sent}, {0})


class SlowLocalModel(unittest.TestCase):
    """Carga, fila ou placa ocupada deixam o Ollama mudo por mais de um minuto: isso não é falha, mas o "para" vale."""

    def test_the_call_waits_as_long_as_the_whole_call_may_take(self):
        provider = mock.Mock(generate=mock.Mock(return_value=None))
        client = ai_client.AIClient(transport=mock.Mock(), local_provider=provider)
        with self.assertRaises(ai_client.LLMCancelled):
            client.message(model=LOCAL, system="s", user_content="u", max_tokens=64, agent="CODE")
        self.assertEqual(provider.generate.call_args.kwargs["timeout"], ai_client.call_limit_s())

    def test_cancel_is_heard_while_the_server_says_nothing(self):
        silent = socket.create_server(("127.0.0.1", 0))          # aceita a conexão e nunca responde
        self.addCleanup(silent.close)
        provider = OllamaProvider()
        provider.url = f"http://127.0.0.1:{silent.getsockname()[1]}/api/chat"
        stop = threading.Event()
        threading.Timer(0.7, stop.set).start()
        started = time.monotonic()
        reply = provider.generate(LOCAL, "s", [{"role": "user", "content": "u"}], max_tokens=64, timeout=30,
                                  cancelled=stop.is_set)
        self.assertIsNone(reply)
        self.assertLess(time.monotonic() - started, 8)

    def test_cancel_is_only_asked_on_the_task_thread(self):
        """A conferência do app usa estado da thread da tarefa: fora dela respondia "cancelado" e derrubava a geração."""
        slow = socket.create_server(("127.0.0.1", 0))
        self.addCleanup(slow.close)
        body = (json.dumps({"message": {"content": "pronto"}, "done": True, "prompt_eval_count": 1,
                            "eval_count": 1}) + "\n").encode()

        def serve():
            connection, _ = slow.accept()
            with connection:
                time.sleep(1.2)                                   # mais que o intervalo da conferência
                connection.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\nConnection: close\r\n\r\n" % len(body)
                                   + body)
                connection.shutdown(socket.SHUT_WR)
                while connection.recv(65536):                     # fechar com pedido por ler derruba no Windows
                    pass

        threading.Thread(target=serve, daemon=True).start()
        provider = OllamaProvider()
        provider.url = f"http://127.0.0.1:{slow.getsockname()[1]}/api/chat"
        task = threading.current_thread()
        reply = provider.generate(LOCAL, "s", [{"role": "user", "content": "u"}], max_tokens=64, timeout=30,
                                  cancelled=lambda: threading.current_thread() is not task)
        self.assertEqual(reply.content[0].text, "pronto")


class ModelLoadsWhileTyping(unittest.TestCase):
    def warm(self, model):
        from core.config import get_config
        from desktop.bridge_core import BridgeCore
        with mock.patch("core.chat_response.local_model", return_value=model), \
                mock.patch("desktop.bridge_core.threading.Thread") as thread:
            BridgeCore.warmModel(None)
        return thread

    def test_only_the_local_model_is_loaded_and_never_on_an_api_choice(self):
        self.assertEqual(self.warm(LOCAL).call_args.kwargs["args"], (LOCAL,))
        self.assertFalse(self.warm("").called)

    def test_the_load_uses_the_context_the_agents_use(self):
        from core import ollama_server
        sent = []
        client = mock.MagicMock()
        client.__enter__.return_value.post = lambda url, json: sent.append((url, json))
        with mock.patch.object(ollama_server, "ensure", return_value=True), \
                mock.patch.object(ollama_server.httpx, "Client", return_value=client):
            ollama_server.load(LOCAL)
            ollama_server.load("claude-opus-5-5")
        self.assertEqual([(url.rsplit("/", 1)[-1], body["model"], body["options"]["num_ctx"]) for url, body in sent],
                         [("generate", "qwen3.5:2b-q4_K_M", OllamaProvider.CONTEXT_TOKENS)])


class RequestsWithoutACommandVerb(unittest.TestCase):
    def test_noun_phrase_request_is_marked_for_the_local_model(self):
        from core.followup import resolve
        from core.session import Session
        loose = resolve("planilha de horas extras da equipe", Session(), chat_enabled=True)
        asked = resolve("o que é uma planilha?", Session(), chat_enabled=True)
        self.assertTrue(loose.get("sem_verbo"))
        self.assertFalse(asked.get("sem_verbo"))

    def test_code_agent_accepts_a_noun_phrase_but_not_a_compliment(self):
        from agents.code_agent import _CREATE, _asks_to
        self.assertTrue(_asks_to(_CREATE, "um programa em python que converta temperaturas"))
        self.assertTrue(_asks_to(_CREATE, "queria um sitezinho para a oficina"))
        self.assertFalse(_asks_to(_CREATE, "gostei do site que você fez"))

    def test_changed_is_not_mute(self):
        from agents.desktop_agent import _utility_steps
        self.assertIsNone(_utility_steps("anota que a reunião mudou para sexta"))
        self.assertEqual(_utility_steps("coloca no mudo")[0]["params"], {"keys": ["volumemute"]})

    def test_dictated_text_only_keeps_the_words_of_the_request(self):
        from agents import desktop_agent
        said = "coloca no bloco de notas: leite e ovos"
        for answer, expected in (("leite e ovos", "leite e ovos"), ("leite, ovos e um bolo", "")):
            client = mock.Mock(message=mock.Mock(return_value=json.dumps({"texto": answer})))
            with mock.patch.object(desktop_agent, "get_client", return_value=client), \
                    mock.patch("core.ai_client.local_brain", return_value=LOCAL):
                self.assertEqual(desktop_agent._dictated(said), expected)


class OneModelAtATime(unittest.TestCase):
    def test_follow_up_uses_the_platform_model_instead_of_loading_a_second_one(self):
        from core.local_helper import LocalHelper
        helper = LocalHelper(config={"local_helper.model": "qwen3.5:2b-q4_K_M"})
        with mock.patch("core.ai_client.local_brain", return_value="ollama:qwen3.5:4b-q4_K_M"):
            self.assertEqual(helper._tag(), "qwen3.5:4b-q4_K_M")
        with mock.patch("core.ai_client.local_brain", return_value=""):
            self.assertEqual(helper._tag(), "qwen3.5:2b-q4_K_M")


class RunawayAnswer(unittest.TestCase):
    def answer(self, pieces, max_tokens=16000):
        sent = []

        def server(request):
            sent.append(json.loads(request.content))
            rows = [{"message": {"content": piece}, "done": False} for piece in pieces]
            rows.append({"message": {"content": ""}, "done": True, "done_reason": "stop",
                         "prompt_eval_count": 1, "eval_count": len(pieces)})
            return httpx.Response(200, content="\n".join(json.dumps(r) for r in rows))

        response = OllamaProvider(httpx.MockTransport(server)).generate(
            LOCAL, "s", [{"role": "user", "content": "u"}], max_tokens=max_tokens)
        return response, sent[0]["options"]["num_predict"]

    def test_the_same_line_over_and_over_is_cut_at_once(self):
        start = "<style>\n"
        response, limit = self.answer([start] + ["  color: red;\n"] * 2000)
        text = response.content[0].text
        self.assertEqual(response.stop_reason, "max_tokens")
        self.assertLess(len(text), 1200)                     # ficou uma volta do trecho, não as 2.000
        self.assertTrue(text.startswith(start))
        self.assertLess(response.usage.output_tokens, 500)
        self.assertEqual(limit, 8000)                        # teto geral das respostas locais

    def test_a_whole_block_over_and_over_is_cut_too(self):
        # na medição de 26/12/2026 o modelo repetiu blocos de 2.000 e de 4.700 caracteres até o teto
        block = "".join(f"const item{n} = document.querySelector('#item-{n}');\n" for n in range(40))
        response, _ = self.answer([block] * 12)
        self.assertEqual(response.stop_reason, "max_tokens")
        self.assertLess(len(response.content[0].text), 2 * len(block) + 500)
        self.assertTrue(response.content[0].text.startswith(block))

    def test_a_block_written_twice_is_not_a_loop(self):
        block = "".join(f"linha {n} do mesmo bloco\n" for n in range(200))
        response, _ = self.answer([block, block])
        self.assertEqual(response.stop_reason, "end_turn")
        self.assertEqual(response.content[0].text, block * 2)

    def test_similar_but_not_identical_lines_are_not_a_loop(self):
        response, limit = self.answer([f"<li>Item {n}</li>\n" for n in range(800)], max_tokens=300)
        self.assertEqual(response.stop_reason, "end_turn")
        self.assertEqual(response.content[0].text.count("<li>"), 800)
        self.assertEqual(limit, 300)


class OllamaClosed(unittest.TestCase):
    def test_app_starts_the_service_and_retries_once(self):
        from core import ollama_server
        from core.model_provider import ProviderError
        provider = OllamaProvider()
        refused = ProviderError("x")
        refused.__cause__ = httpx.ConnectError("recusou")
        with mock.patch.object(provider, "_generate", side_effect=[refused, "ok"]) as call, \
                mock.patch.object(ollama_server, "ensure", return_value=True):
            self.assertEqual(provider.generate(LOCAL, "s", [], max_tokens=8), "ok")
        self.assertEqual(call.call_count, 2)

    def test_tells_the_person_what_is_missing(self):
        from core import ollama_server
        for names, expected in ((None, "está fechado"), ([], "ollama pull"), ([LOCAL.removeprefix("ollama:")], "")):
            with mock.patch.object(ollama_server, "installed_models", return_value=names):
                text = ollama_server.problem(LOCAL)
            self.assertIn(expected, text)
            self.assertEqual(bool(text), bool(expected))

    def test_nothing_is_launched_without_the_program(self):
        from core import ollama_server
        with mock.patch.object(ollama_server, "installed_models", return_value=None), \
                mock.patch.object(ollama_server, "_executable", return_value=None), \
                mock.patch.object(ollama_server, "_listening", return_value=False), \
                mock.patch.object(ollama_server, "_failed_at", None), \
                mock.patch.object(ollama_server.subprocess, "Popen") as launch:
            self.assertFalse(ollama_server.ensure())
        launch.assert_not_called()


class PortCheck(unittest.TestCase):
    """Com porta de verdade: a versão simulada escondeu que, no Windows, o app nunca ligava o Ollama."""

    def listening_on(self, port):
        from core import ollama_server
        with mock.patch.object(ollama_server, "URL", f"http://127.0.0.1:{port}"):
            return ollama_server._listening()

    def test_empty_port_is_not_a_service_starting(self):
        import socket
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        self.assertFalse(self.listening_on(port))

    def test_busy_service_that_has_not_answered_is_one(self):
        import socket
        with socket.socket() as server:
            server.bind(("127.0.0.1", 0))
            server.listen(1)
            self.assertTrue(self.listening_on(server.getsockname()[1]))


class ServerSearch(unittest.TestCase):
    def test_local_model_has_no_provider_search(self):
        from core.web_research import PublicWebReader
        with mock.patch("core.ai_client.local_brain", return_value=LOCAL):
            self.assertEqual(PublicWebReader._server_search(SimpleNamespace(), "preço"), [])


if __name__ == "__main__":
    unittest.main()
