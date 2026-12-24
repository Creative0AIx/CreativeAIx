"""O cliente do relé contra um relé em OUTRO processo, com sockets de verdade: queda, reinício e volta sozinho.

Cobre o lado do app. A autorização dos clientes fica no relé (relay/test/worker.test.mjs).
"""
import json
import queue
import subprocess
import sys
import threading
import time
import unittest

from desktop import mcp_relay

SECRET = "s" * 48

# Relé mínimo: confere quem chegou, pede uma chamada ao app e mostra a resposta
SERVER = r'''
import json, sys
from websockets.sync.server import serve

def handler(socket):
    print(json.dumps({"auth": socket.request.headers.get("Authorization")}), flush=True)
    socket.send(json.dumps({"type": "rpc", "id": "r1", "message": {"jsonrpc": "2.0", "id": 7, "method": "ping"}}))
    for raw in socket:
        if raw == "ping":
            socket.send("pong")
        else:
            print(json.dumps({"got": json.loads(raw)}), flush=True)

with serve(handler, "127.0.0.1", int(sys.argv[1])) as server:
    print(json.dumps({"port": server.socket.getsockname()[1]}), flush=True)
    server.serve_forever()
'''


def wait(predicate, seconds=30):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return False


class RelayProcess:
    def __init__(self, port=0):
        self.process = subprocess.Popen([sys.executable, "-c", SERVER, str(port)], stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, encoding="utf-8")
        self.lines = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()
        self.port = self.next()["port"]

    def _read(self):
        for line in self.process.stdout:
            self.lines.put(json.loads(line))

    def next(self):
        return self.lines.get(timeout=30)

    def stop(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait(10)
        self.process.stdout.close()


class RelayBetweenProcesses(unittest.TestCase):
    def server(self, port=0):
        server = RelayProcess(port)
        self.addCleanup(server.stop)
        return server

    def test_tool_call_survives_a_relay_restart_with_the_same_authorization(self):
        first = self.server()
        relay = mcp_relay.Relay({"url": "https://relay.invalid", "secret": SECRET},
                                lambda message: {"jsonrpc": "2.0", "id": message["id"], "result": {"ok": True}},
                                lambda summary, steps: False)
        relay._url = f"ws://127.0.0.1:{first.port}/connect"       # sem TLS só aqui; o resto é o caminho real
        self.addCleanup(relay.close)
        relay.start()
        expected = {"type": "rpc_result", "id": "r1", "message": {"jsonrpc": "2.0", "id": 7, "result": {"ok": True}}}
        self.assertEqual(first.next(), {"auth": "Bearer " + SECRET})
        self.assertEqual(first.next(), {"got": expected})

        first.stop()                                              # o relé cai (rede fora, deploy, reinício)
        self.assertTrue(wait(lambda: not relay.connected and relay.state == "reconectando"))

        second = self.server(first.port)
        self.assertEqual(second.next(), {"auth": "Bearer " + SECRET})     # volta sozinho, sem autorizar de novo
        self.assertEqual(second.next(), {"got": expected})
        self.assertTrue(wait(lambda: relay.connected and relay.state == "conectado"))


if __name__ == "__main__":
    unittest.main()
