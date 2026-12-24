"""Conexão de saída do app com o relé MCP na Cloudflare (relay/worker.js).

    Claude / ChatGPT ──HTTPS + OAuth──> relé ──WebSocket aberto pelo app──> este módulo ──> mcp_server.handle

O app abre a conexão (nenhuma porta do PC fica aberta) com o segredo gravado por scripts/deploy_relay.py no estado
local do usuário. Cada mensagem JSON-RPC do relé passa pelo mesmo `mcp_server.handle` do gateway: as mesmas
ferramentas, classes de método e aprovações na janela do app. Um login novo (OAuth) no relé só termina depois
que a pessoa confere o código e aprova na janela do app.

A autorização dos clientes mora no relé (só hashes); fechar o app não a apaga. Aqui ficam o transporte e o seu
estado: "conectando", "conectado", "reconectando" ou "recusado" (o segredo deste PC não vale no relé). Conexão
meio aberta (PC suspenso, rede trocada) não avisa ninguém: sem resposta por STALE_PINGS pings, ela é refeita.
"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import threading
import time
from typing import Callable, Optional

PING_S = 25
STALE_PINGS = 3
MAX_BACKOFF_S = 60
MAX_MESSAGE = 1 << 20


def relay_file() -> Path:
    from core.runtime_paths import state_path
    return Path(state_path("mcp/relay.json", Path(__file__).resolve().parents[1] / "memory" / "mcp_relay.json"))


def load_settings(path: Optional[Path] = None) -> Optional[dict]:
    try:
        data = json.loads((path or relay_file()).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    url, secret = data.get("url"), data.get("secret")
    if not (isinstance(url, str) and url.startswith("https://") and isinstance(secret, str) and len(secret) >= 32):
        return None
    return {"url": url.rstrip("/"), "secret": secret}


class Relay:
    """Mantém a conexão com o relé e responde a RPC e pedidos de login. `handle`: mcp_server.handle;
    `approve(summary, steps) -> bool`: janela de aprovação do app."""

    def __init__(self, settings: dict, handle: Callable[[dict], Optional[dict]],
                 approve: Callable[[str, list], bool], connect=None,
                 reload: Optional[Callable[[], Optional[dict]]] = None):
        self._apply(settings)
        self._reload = reload
        self._handle, self._approve = handle, approve
        self._connect = connect
        self._stop = threading.Event()
        self._pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="mcp-relay")
        self._send_lock = threading.Lock()
        self._socket = None
        self._last_rx = 0.0
        self.connected = False
        self.state = "conectando"
        self.clients: Optional[list] = None       # quem o relé diz estar autorizado; None = ainda não informou
        self._thread: Optional[threading.Thread] = None

    def _apply(self, settings: dict) -> None:
        self._url = settings["url"].replace("https://", "wss://", 1) + "/connect"
        self._secret = settings["secret"]

    def start(self) -> "Relay":
        self._thread = threading.Thread(target=self._loop, daemon=True, name="mcp-relay")
        self._thread.start()
        return self

    def close(self) -> None:
        self._stop.set()
        socket = self._socket
        if socket is not None:
            try:
                socket.close()
            except Exception:
                pass
        self._pool.shutdown(wait=False, cancel_futures=True)

    def _open(self):
        if self._connect is not None:
            return self._connect(self._url, self._secret)
        from websockets.sync.client import connect
        return connect(self._url, additional_headers={"Authorization": "Bearer " + self._secret},
                       max_size=MAX_MESSAGE, open_timeout=15, ping_interval=None, proxy=None,
                       user_agent_header="CreativeAIx-relay/1.0")      # UA padrão do Python é bloqueado na Cloudflare

    def _loop(self) -> None:
        backoff = 1
        while not self._stop.is_set():
            try:
                if self._reload is not None:      # novo deploy ou subdomínio trocado: vale sem reiniciar o app
                    fresh = self._reload()
                    if fresh is not None:
                        self._apply(fresh)
                self._socket = self._open()
            except Exception as error:
                refused = getattr(getattr(error, "response", None), "status_code", None) == 401
                self.state = "recusado" if refused else "reconectando"
                print(f"[mcp-relay] sem conexão com o relé: {type(error).__name__}")
                self._stop.wait(backoff)
                backoff = min(backoff * 2, MAX_BACKOFF_S)
                continue
            backoff, self.connected, self.state = 1, True, "conectado"
            self._last_rx = time.monotonic()
            print("[mcp-relay] conectado")
            pinger = threading.Thread(target=self._ping, args=(self._socket,), daemon=True, name="mcp-relay-ping")
            pinger.start()
            try:
                for raw in self._socket:
                    self._last_rx = time.monotonic()
                    self.dispatch(raw)
            except Exception as error:
                print(f"[mcp-relay] conexão caiu: {type(error).__name__}")
            finally:
                self.connected = False
                self._socket = None
                self.state = "reconectando"
            self._stop.wait(1)

    def _ping(self, socket) -> None:
        # O relé responde "pong" sem acordar o Durable Object; a conexão não fica ociosa nos proxies.
        while not self._stop.is_set() and self._socket is socket:
            try:
                if time.monotonic() - self._last_rx > PING_S * STALE_PINGS:
                    print("[mcp-relay] sem resposta do relé; reconectando")
                    socket.close()
                    return
                self._send_raw("ping")
            except Exception:
                return
            self._stop.wait(PING_S)

    def _send_raw(self, text: str) -> None:
        socket = self._socket
        if socket is None:
            raise ConnectionError("sem conexão")
        with self._send_lock:
            socket.send(text)

    def _send(self, payload: dict) -> None:
        try:
            self._send_raw(json.dumps(payload, ensure_ascii=False))
        except Exception as error:
            print(f"[mcp-relay] falha ao responder: {type(error).__name__}")

    def dispatch(self, raw) -> None:
        if not isinstance(raw, str) or raw == "pong" or len(raw) > MAX_MESSAGE:
            return
        try:
            msg = json.loads(raw)
        except ValueError:
            return
        if not isinstance(msg, dict) or not isinstance(msg.get("id"), str):
            return
        if msg.get("type") == "status" and isinstance(msg.get("clients"), list):
            self.clients = [str(name)[:80] for name in msg["clients"][:20]]     # nomes vêm do cliente: são dados
        elif msg.get("type") == "revoked":
            self.clients = []
        elif msg.get("type") == "rpc" and isinstance(msg.get("message"), dict):
            self._pool.submit(self._rpc, msg["id"], msg["message"])
        elif msg.get("type") == "pair":
            self._pool.submit(self._pair, msg)

    def _rpc(self, rid: str, message: dict) -> None:
        try:
            reply = self._handle(message)
        except Exception:
            reply = {"jsonrpc": "2.0", "id": message.get("id"), "error": {"code": -32603, "message": "Falha interna no app."}}
        self._send({"type": "rpc_result", "id": rid, "message": reply})

    def _pair(self, msg: dict) -> None:
        code = str(msg.get("code") or "")[:12]
        client = str(msg.get("client") or "Cliente MCP")[:80]
        host = str(msg.get("redirect_host") or "?")[:120]
        try:
            ok = self._approve(f"Conectar \"{client}\" ao Creative AIx pela internet?",
                               [f"Código na página de login: {code} (confira que é o mesmo)",
                                f"Destino do login: {host}",
                                "Depois de conectado, cada mudança ainda pede aprovação aqui. Recuse se não foi você."])
        except Exception:
            ok = False
        self._send({"type": "pair_result", "id": msg["id"], "ok": ok is True})

    def request_status(self) -> None:
        if self.connected:
            self._send({"type": "status", "id": "status"})

    def revoke_all(self) -> bool:
        """Pede ao relé para apagar todos os tokens. False sem conexão (nada foi pedido)."""
        if not self.connected:
            return False
        self._send({"type": "revoke_all", "id": "revoke"})
        return True


def start(running_gateway) -> Optional[Relay]:
    """Liga o relé se mcp.relay estiver ativo e o deploy já tiver gravado a conexão. Nunca derruba o app."""
    from core.config import get_config
    if running_gateway is None or get_config().get("mcp.relay", False) is not True:
        return None
    settings = load_settings()
    if settings is None:
        print("[mcp-relay] relé ainda não configurado (rode scripts/deploy_relay.py)")
        return None
    import mcp_server
    from desktop.mcp_gateway import ToolRefused

    def approve(summary, steps):
        try:
            return running_gateway.approvals.ask(summary, steps)
        except ToolRefused:
            return False
    try:
        return Relay(settings, mcp_server.handle, approve, reload=load_settings).start()
    except Exception as error:
        print(f"[mcp-relay] indisponível: {type(error).__name__}")
        return None
