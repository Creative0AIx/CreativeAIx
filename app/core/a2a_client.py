"""Delegação A2A mínima: enviar, consultar e cancelar uma tarefa em outro agente, com o ledger como verdade local.

Piloto restrito. Nenhum endpoint externo vem aprovado: só loopback (para o par local de teste) ou uma URL que o
host passe explicitamente em `approved`. Texto de página, nota ou resposta remota nunca aprova endpoint.

Invariantes, todas em código:
  - transmissão tem consentimento próprio, por envio; ler um arquivo nunca autoriza enviá-lo;
  - a intenção é gravada no ledger (durável) ANTES do envio; o id remoto, logo que chega;
  - resposta perdida não gera reenvio cego: sem id remoto vinculado, o envio fica incerto e é recusado de novo;
  - o artefato devolvido é dado, nunca instrução; só conta como entregue se o verificador local aprovar.

Métodos JSON-RPC 2.0 da especificação A2A: message/send, tasks/get, tasks/cancel.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
from urllib.parse import urlsplit
import urllib.request
import uuid

RESPONSE_LIMIT = 262_144
TEXT_LIMIT = 20_000
TERMINAL = ("completed", "canceled", "failed", "rejected")
STATES = ("submitted", "working", "input-required", "auth-required", *TERMINAL, "unknown")


class A2ADenied(PermissionError):
    pass


class A2AUncertain(RuntimeError):
    """O envio pode ter chegado ao par remoto; repetir seria duplicar a tarefa."""


def endpoint_allowed(url, approved=()):
    """Loopback http(s) ou URL idêntica a uma aprovada pelo host. Credencial embutida e outros esquemas, nunca."""
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
    except ValueError:
        return False
    if parts.scheme not in ("http", "https") or not host or parts.username or parts.password:
        return False
    if url in tuple(approved or ()):
        return parts.scheme == "https"
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _rpc(url, method, params, timeout):
    body = json.dumps({"jsonrpc": "2.0", "id": uuid.uuid4().hex, "method": method, "params": params}).encode()
    request = urllib.request.Request(url, data=body, method="POST",
                                     headers={"Content-Type": "application/json", "Accept": "application/json"})
    opener = urllib.request.build_opener(_NoRedirect, urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=timeout) as response:
        raw = response.read(RESPONSE_LIMIT + 1)
    if len(raw) > RESPONSE_LIMIT:
        raise ValueError("Resposta A2A acima do limite.")
    reply = json.loads(raw.decode("utf-8"))
    if not isinstance(reply, dict) or reply.get("jsonrpc") != "2.0":
        raise ValueError("Resposta A2A fora do protocolo.")
    if "error" in reply:
        error = reply["error"] if isinstance(reply["error"], dict) else {}
        raise ValueError(f"Par A2A recusou: {str(error.get('message', ''))[:160]}")
    result = reply.get("result")
    if not isinstance(result, dict):
        raise ValueError("Resposta A2A sem tarefa.")
    return result


def _task_view(result):
    """Só os campos que o host usa; o resto da resposta remota é descartado."""
    status = result.get("status") if isinstance(result.get("status"), dict) else {}
    state = status.get("state") if status.get("state") in STATES else "unknown"
    texts = []
    for artifact in result.get("artifacts") or []:
        for part in (artifact or {}).get("parts") or []:
            if isinstance(part, dict) and part.get("kind") == "text" and isinstance(part.get("text"), str):
                texts.append(part["text"])
    text = "\n".join(texts)[:TEXT_LIMIT]
    remote_id = result.get("id")
    if not isinstance(remote_id, str) or not 1 <= len(remote_id) <= 128:
        raise ValueError("Tarefa A2A sem identificador válido.")
    return {"remote_id": remote_id, "state": state, "text": text,
            "sha256": hashlib.sha256(text.encode()).hexdigest() if text else ""}


class A2ADelegation:
    """Uma delegação por tarefa local. O ledger guarda intenção, vínculo, estados e o digest do artefato, sem conteúdo."""

    def __init__(self, ledger, task_id, url, *, approved=(), timeout=15.0):
        if not endpoint_allowed(url, approved):
            raise A2ADenied("Endpoint A2A não autorizado: só loopback ou URL HTTPS aprovada pelo host.")
        self.ledger, self.task_id, self.url, self.timeout = ledger, task_id, url, timeout

    def _events(self):
        return [e for e in self.ledger.events(self.task_id) if e.get("type") == "note"
                and str(e.get("kind", "")).startswith("a2a_")]

    def state(self):
        """Estado local reconstruído só do ledger."""
        out = {"intent": None, "remote_id": None, "state": None, "artifact_sha256": None, "verified": False}
        for event in self._events():
            kind = event["kind"]
            if kind == "a2a_intent":
                out.update(intent=event.get("message_id"), remote_id=None, state="sending")
            elif kind == "a2a_bound":
                out.update(remote_id=event.get("remote_id"), state=event.get("state"))
            elif kind == "a2a_state":
                out["state"] = event.get("state")
            elif kind == "a2a_artifact":
                out.update(artifact_sha256=event.get("sha256"), verified=event.get("verified") is True)
        return out

    def send(self, text, *, consent, verify=None):
        """consent(pergunta) -> bool, do host. Sem consentimento, nada sai e nada é gravado como enviado."""
        current = self.state()
        if current["intent"] and not current["remote_id"]:
            raise A2AUncertain("Envio anterior sem resposta registrada; não será repetido. Consulte o par remoto.")
        if current["remote_id"] and current["state"] not in TERMINAL:
            raise A2AUncertain("Já existe tarefa remota em andamento para esta tarefa local.")
        if not isinstance(text, str) or not text.strip() or len(text) > TEXT_LIMIT:
            raise ValueError("Mensagem A2A vazia ou acima do limite.")
        host = urlsplit(self.url).netloc
        if consent(f"Enviar {len(text)} caracteres para o agente em {host}?") is not True:
            raise A2ADenied("Transmissão A2A não autorizada; nada foi enviado.")
        message_id = uuid.uuid4().hex
        # Intenção durável antes do efeito: uma queda daqui em diante deixa o envio incerto, nunca esquecido
        self.ledger.note(self.task_id, "a2a_intent", message_id=message_id, endpoint=host,
                         chars=len(text), required=True)
        result = _rpc(self.url, "message/send", {"message": {
            "role": "user", "messageId": message_id, "kind": "message",
            "parts": [{"kind": "text", "text": text}]}}, self.timeout)
        return self._absorb(result, verify, bind=True)

    def get(self, verify=None):
        remote = self._remote()
        return self._absorb(_rpc(self.url, "tasks/get", {"id": remote}, self.timeout), verify)

    def cancel(self):
        remote = self._remote()
        return self._absorb(_rpc(self.url, "tasks/cancel", {"id": remote}, self.timeout), None)

    def _remote(self):
        remote = self.state()["remote_id"]
        if not remote:
            raise A2AUncertain("Nenhuma tarefa remota vinculada a esta tarefa local.")
        return remote

    def _absorb(self, result, verify, *, bind=False):
        view = _task_view(result)
        known = self.state()["remote_id"]
        if not bind and view["remote_id"] != known:
            raise ValueError("Par A2A respondeu por outra tarefa.")
        self.ledger.note(self.task_id, "a2a_bound" if bind else "a2a_state",
                         remote_id=view["remote_id"], state=view["state"], required=True)
        verified = False
        if view["state"] == "completed" and view["text"]:
            # O artefato é dado: só o verificador do host decide se atende o pedido
            verified = bool(verify(view["text"])) if verify else False
            self.ledger.note(self.task_id, "a2a_artifact", sha256=view["sha256"], chars=len(view["text"]),
                             verified=verified, required=True)
        return {**view, "verified": verified}
