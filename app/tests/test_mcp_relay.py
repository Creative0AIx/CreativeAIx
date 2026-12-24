"""Cliente do relé MCP: RPC pelo mesmo handle do gateway, login só com aprovação no app, reconexão."""
import json
import queue
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from desktop import mcp_relay


class FakeSocket:
    """Fila de mensagens do relé para o app; o que o app envia fica em `sent`."""

    def __init__(self):
        self.incoming, self.sent, self.closed = queue.Queue(), [], False

    def __iter__(self):
        while True:
            item = self.incoming.get()
            if item is None:
                return
            yield item

    def send(self, text):
        self.sent.append(text)

    def close(self):
        self.closed = True
        self.incoming.put(None)

    def messages(self, kind):
        return [json.loads(t) for t in self.sent if t != "ping" and json.loads(t).get("type") == kind]


def wait(predicate, seconds=5):
    deadline = time.time() + seconds
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return False


SETTINGS = {"url": "https://relay.example.workers.dev", "secret": "s" * 48}


class RelayClientTests(unittest.TestCase):
    def make(self, approve=lambda s, st: True, handle=None):
        sockets, opened = [], []

        def connect(url, secret):
            opened.append((url, secret))
            socket = FakeSocket()
            sockets.append(socket)
            return socket
        relay = mcp_relay.Relay(SETTINGS, handle or (lambda m: {"jsonrpc": "2.0", "id": m.get("id"), "result": {"ok": 1}}),
                                approve, connect=connect).start()
        self.addCleanup(relay.close)
        self.assertTrue(wait(lambda: relay.connected))
        return relay, sockets, opened

    def test_connects_with_secret_to_wss(self):
        _, _, opened = self.make()
        self.assertEqual(opened[0], ("wss://relay.example.workers.dev/connect", "s" * 48))

    def test_rpc_goes_through_handle_and_back(self):
        seen = []
        relay, sockets, _ = self.make(handle=lambda m: seen.append(m) or {"jsonrpc": "2.0", "id": m["id"], "result": {}})
        sockets[0].incoming.put(json.dumps({"type": "rpc", "id": "r1", "message": {"jsonrpc": "2.0", "id": 4, "method": "tools/list"}}))
        self.assertTrue(wait(lambda: sockets[0].messages("rpc_result")))
        self.assertEqual(sockets[0].messages("rpc_result")[0], {"type": "rpc_result", "id": "r1",
                                                                "message": {"jsonrpc": "2.0", "id": 4, "result": {}}})
        self.assertEqual(seen[0]["method"], "tools/list")

    def test_handle_failure_becomes_jsonrpc_error(self):
        def boom(_):
            raise RuntimeError("detalhe interno")
        relay, sockets, _ = self.make(handle=boom)
        sockets[0].incoming.put(json.dumps({"type": "rpc", "id": "r2", "message": {"jsonrpc": "2.0", "id": 1, "method": "x"}}))
        self.assertTrue(wait(lambda: sockets[0].messages("rpc_result")))
        reply = sockets[0].messages("rpc_result")[0]["message"]
        self.assertEqual(reply["error"]["code"], -32603)
        self.assertNotIn("detalhe", json.dumps(reply))

    def test_login_needs_approval_showing_code_and_destination(self):
        asked = []
        relay, sockets, _ = self.make(approve=lambda s, steps: asked.append((s, steps)) or False)
        sockets[0].incoming.put(json.dumps({"type": "pair", "id": "p1", "code": "ABC-123", "client": "Claude",
                                            "redirect_host": "claude.ai"}))
        self.assertTrue(wait(lambda: sockets[0].messages("pair_result")))
        self.assertEqual(sockets[0].messages("pair_result")[0], {"type": "pair_result", "id": "p1", "ok": False})
        text = json.dumps(asked[0], ensure_ascii=False)
        self.assertIn("ABC-123", text)
        self.assertIn("claude.ai", text)

    def test_approval_error_is_a_refusal(self):
        def broken(*_):
            raise RuntimeError()
        relay, sockets, _ = self.make(approve=broken)
        sockets[0].incoming.put(json.dumps({"type": "pair", "id": "p2", "code": "X", "client": "c", "redirect_host": "h"}))
        self.assertTrue(wait(lambda: sockets[0].messages("pair_result")))
        self.assertFalse(sockets[0].messages("pair_result")[0]["ok"])

    def test_garbage_is_ignored(self):
        relay, sockets, _ = self.make()
        for raw in ("pong", "{", "[]", json.dumps({"type": "rpc", "id": 3, "message": {}}), json.dumps({"type": "x", "id": "a"})):
            relay.dispatch(raw)
        time.sleep(0.1)
        self.assertEqual([t for t in sockets[0].sent if t != "ping"], [])

    def test_reconnect_uses_updated_settings(self):
        sockets, opened = [], []
        fresh = {"url": "https://mcp.novo.workers.dev", "secret": "n" * 48}

        def connect(url, secret):
            opened.append((url, secret))
            socket = FakeSocket()
            sockets.append(socket)
            return socket
        relay = mcp_relay.Relay(SETTINGS, lambda m: None, lambda s, st: False, connect=connect,
                                reload=lambda: fresh if opened else None).start()
        self.addCleanup(relay.close)
        self.assertTrue(wait(lambda: sockets))
        sockets[0].incoming.put(None)
        self.assertTrue(wait(lambda: len(opened) >= 2, seconds=8))
        self.assertEqual(opened[1], ("wss://mcp.novo.workers.dev/connect", "n" * 48))

    def test_reconnects_after_drop(self):
        relay, sockets, opened = self.make()
        sockets[0].incoming.put(None)
        self.assertTrue(wait(lambda: len(opened) >= 2, seconds=8))

    def test_half_open_connection_is_replaced(self):
        # PC suspenso ou rede trocada: o envio "funciona", mas nada volta
        with mock.patch.object(mcp_relay, "PING_S", 0.1):
            relay, sockets, opened = self.make()
            self.assertTrue(wait(lambda: len(opened) >= 2, seconds=8))
        self.assertTrue(sockets[0].closed)

    def test_answered_pings_keep_the_connection(self):
        class Alive(FakeSocket):
            def send(self, text):
                super().send(text)
                if text == "ping":
                    self.incoming.put("pong")
        opened = []
        with mock.patch.object(mcp_relay, "PING_S", 0.1):
            relay = mcp_relay.Relay(SETTINGS, lambda m: None, lambda s, st: False,
                                    connect=lambda u, s: opened.append(u) or Alive()).start()
            self.addCleanup(relay.close)
            self.assertTrue(wait(lambda: relay.connected))
            time.sleep(1.0)
        self.assertEqual(len(opened), 1)

    def test_refused_secret_is_reported_apart_from_being_offline(self):
        class Refused(Exception):
            response = type("R", (), {"status_code": 401})()
        for error, expected in ((Refused(), "recusado"), (OSError(), "reconectando")):
            def connect(url, secret, error=error):
                raise error
            relay = mcp_relay.Relay(SETTINGS, lambda m: None, lambda s, st: False, connect=connect).start()
            self.addCleanup(relay.close)
            self.assertTrue(wait(lambda: relay.state == expected), expected)

    def test_authorized_clients_and_revocation(self):
        relay, sockets, _ = self.make()
        self.assertEqual((relay.state, relay.clients), ("conectado", None))
        relay.request_status()
        self.assertEqual(sockets[0].messages("status"), [{"type": "status", "id": "status"}])
        sockets[0].incoming.put(json.dumps({"type": "status", "id": "status", "clients": ["Claude", "x" * 200]}))
        self.assertTrue(wait(lambda: relay.clients == ["Claude", "x" * 80]))
        self.assertTrue(relay.revoke_all())
        sockets[0].incoming.put(json.dumps({"type": "revoked", "id": "revoke"}))
        self.assertTrue(wait(lambda: relay.clients == []))
        relay.close()
        self.assertTrue(wait(lambda: not relay.connected))
        self.assertFalse(relay.revoke_all())


class SettingsTests(unittest.TestCase):
    def test_only_https_and_strong_secret(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "relay.json"
            for data, valid in (({"url": "https://a.workers.dev/", "secret": "x" * 40}, True),
                                ({"url": "http://a.workers.dev", "secret": "x" * 40}, False),
                                ({"url": "https://a.workers.dev", "secret": "curto"}, False)):
                path.write_text(json.dumps(data), encoding="utf-8")
                self.assertEqual(mcp_relay.load_settings(path) is not None, valid, data)
            self.assertEqual(mcp_relay.load_settings(path.with_name("nada.json")), None)


class DeployScriptTests(unittest.TestCase):
    def test_multipart_carries_metadata_and_module(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        import deploy_relay
        body, kind = deploy_relay.multipart({"main_module": "worker.js"}, "export default {}")
        boundary = kind.split("boundary=")[1].encode()
        self.assertEqual(body.count(b"--" + boundary), 3)
        self.assertIn(b"application/javascript+module", body)
        self.assertIn(b'"main_module": "worker.js"', body)


if __name__ == "__main__":
    unittest.main()
