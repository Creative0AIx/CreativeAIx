"""Resultado padrão de uma ação do app: o que volta para a conversa depois de agir.

Sem modelo e sem E/S. Monta, a partir do registro da execução, o estado, o efeito (feito, não iniciado ou
desconhecido), a verificação, os passos e onde ficou. Para a conversa isso é DADO: ela confere e decide continuar,
corrigir, perguntar ou concluir. Quem executa continua sendo o Controller, um pedido por vez.
"""
from __future__ import annotations

import json
import re
from typing import Iterable, Optional

MAX_ACTIONS = 5            # ações por mensagem da pessoa, contando a primeira
MAX_STEPS = 12
MAX_STEP_TEXT = 300
MAX_PACKET = 6000

# Desfechos de passo em que não dá para saber se o efeito aconteceu
_UNKNOWN = {"uncertain", "partial", "false_success", "unverified_failure", "timeout"}
# Passos que trazem texto de fora (páginas e arquivos lidos): pode conter instrução plantada
_EXTERNAL = ("web_", "browser_", "read_", "reader_", "research", "download")


def _estado(entry: dict, rows: list, denied: bool) -> str:
    if entry.get("status") in ("cancelled", "paused"):
        return "cancelado"
    if denied or entry.get("status") == "policy_stop" or any(r.get("outcome") == "policy_stop" for r in rows):
        return "recusado"
    if entry.get("success"):
        return "verificado" if entry.get("goal_verified") or entry.get("verified") else "executado"
    if any(r.get("outcome") in _UNKNOWN - {"partial"} for r in rows):
        return "incerto"
    return "parcial" if entry.get("outcome") == "partial" else "falhou"


def _efeito(entry: dict, rows: list) -> str:
    if any(r.get("outcome") in _UNKNOWN and r.get("effect_started") is not False for r in rows):
        return "desconhecido"
    if entry.get("effects_done") or any(r.get("success") is True and r.get("effect_started") is not False
                                        for r in rows):
        return "feito"
    if any(r.get("effect_started") is True for r in rows):
        return "desconhecido"
    return "nao_iniciado"


def _where(artifacts: object) -> dict:
    if not isinstance(artifacts, dict):
        return {}
    out: dict = {}
    if isinstance(artifacts.get("folder"), str):
        out["pasta"] = artifacts["folder"][:260]
    files = [f[:260] for f in artifacts.get("files") or [] if isinstance(f, str)][:8]
    if files:
        out["arquivos"] = files
    if isinstance(artifacts.get("url"), str):
        out["site"] = artifacts["url"][:300]
    return out


# Estado de um pedido inteiro, para histórico, tela, conversa e contagens. Só "falhou" é erro comprovado.
STATUS_LABELS = {
    "objetivo": "Objetivo comprovado", "conferido": "Conferido", "executado": "Executado, sem conferência",
    "respondido": "Respondido", "parcial": "Incompleto", "incerto": "Não confirmado", "limite": "Parou no limite",
    "esclarecimento": "Aguardando sua resposta", "recusado": "Bloqueado", "cancelado": "Cancelado",
    "pausado": "Pausado", "falhou": "Falhou", "simulado": "Simulado", "andamento": "Em andamento",
}
_ANSWER_ROUTES = ("conversa", "resposta", "diario_local", "historico_local")


def status_of(entry: dict) -> str:
    """Estado de um registro do histórico, inclusive os antigos (que só guardavam `success`)."""
    outcome, status = entry.get("outcome"), entry.get("status")
    action = (entry.get("action_state") or {}).get("estado") if isinstance(entry.get("action_state"), dict) else ""
    if entry.get("dry_run") or outcome == "simulated":
        return "simulado"
    if status == "paused":
        return "pausado"
    if status == "cancelled" or outcome == "cancelled":
        return "cancelado"
    if entry.get("error") == "clarification_required":
        return "esclarecimento"
    if "policy_stop" in (outcome, status) or action == "recusado":
        return "recusado"
    if outcome == "uncertain" or action == "incerto":
        return "incerto"
    if outcome == "partial" or action == "parcial":
        return "parcial"
    if entry.get("success") is True:
        if entry.get("goal_verified") or outcome == "objective":
            return "objetivo"
        if entry.get("route") in _ANSWER_ROUTES:
            return "respondido"
        return "conferido" if entry.get("verified") or outcome == "verified" else "executado"
    if outcome in ("budget_limit", "action_limit", "timeout"):
        return "limite"
    if entry.get("success") is None or status == "running":
        return "andamento"
    return "falhou"


def plain_reason(record: dict) -> str:
    """Motivo de um passo sem sucesso para a pessoa: a fala pronta, ou o resultado sem nome técnico nem símbolo."""
    text = str(record.get("user_message") or record.get("result") or "").strip()
    return re.sub(r"^[\W_]+(?=\w)", "", text)[:200]


def state_of(entry: dict, records: Iterable[dict], *, denied: bool = False) -> dict:
    """Estado e efeito de uma execução, iguais para a conversa, o histórico e o MCP.
    estado: verificado | executado | parcial | incerto | falhou | recusado | cancelado.
    efeito: feito | nao_iniciado | desconhecido. Só `nao_iniciado` pode repetir sem conferir."""
    rows = [r for r in records if isinstance(r, dict) and r.get("action") != "wait"]
    estado, efeito = _estado(entry, rows, denied), _efeito(entry, rows)
    return {"estado": estado, "efeito": efeito,
            "pode_repetir": efeito == "nao_iniciado" and estado not in ("recusado", "cancelado")}


def build(request: str, entry: dict, records: Iterable[dict], *, denied: bool = False) -> dict:
    """Resultado de uma ação executada. `records` são os passos com prova (run.evidence)."""
    rows = [r for r in records if isinstance(r, dict) and r.get("action") != "wait"]
    result = {
        "pedido": str(request or "")[:600],
        **state_of(entry, rows, denied=denied),
        "passos": [{"acao": str(r.get("action") or "")[:60], "ok": r.get("success") is True,
                    "verificado": r.get("verified") is True,
                    "resultado": str(r.get("result") or "")[:MAX_STEP_TEXT]} for r in rows[-MAX_STEPS:]],
    }
    for step, row in zip(result["passos"], rows[-MAX_STEPS:]):
        preview = (row.get("independent_check") or {}).get("preview")
        if preview:
            step["conteudo_do_arquivo"] = str(preview)[:900]
    where = _where(entry.get("artifacts"))
    if where:
        result["onde_ficou"] = where
    if not entry.get("success") and entry.get("error"):
        result["erro"] = str(entry["error"])[:600]
    if entry.get("effects_note"):
        result["aviso"] = str(entry["effects_note"])[:400]
    said = entry.get("artifact_delivery_error") or entry.get("artifact_delivery_summary") or entry.get("answer")
    if said:
        result["resumo"] = str(said)[:1500]
    return result


def external_content(records: Iterable[dict]) -> bool:
    """A ação leu páginas ou arquivos: o passo seguinte, se houver, pede a confirmação da pessoa."""
    return any(r.get("success") is True and str(r.get("action") or "").startswith(_EXTERNAL)
               for r in records if isinstance(r, dict))


def to_text(result: dict) -> str:
    """JSON limitado. Os passos mais antigos saem primeiro quando não cabe."""
    data = dict(result)
    text = json.dumps(data, ensure_ascii=False)
    while len(text) > MAX_PACKET and data.get("passos"):
        data["passos"] = data["passos"][1:]
        text = json.dumps(data, ensure_ascii=False)
    return text[:MAX_PACKET]


def should_follow(result: Optional[dict], *, asked: bool, leg: int) -> bool:
    """A conversa recebe o resultado quando pediu para acompanhar, quando a ação não deu certo ou quando já está
    numa sequência (para concluir). Cancelamento e recusa da pessoa encerram sem nova chamada de modelo."""
    if not result or result["estado"] in ("cancelado", "recusado"):
        return False
    return asked or leg > 1 or result["estado"] in ("falhou", "parcial", "incerto")


def _same(text: str) -> str:
    return " ".join(re.findall(r"\w+", str(text or "").casefold()))


def reduced_delivery(results: list) -> bool:
    """A criação pedida falhou e a sequência terminou bem com OUTRO pedido (escopo menor): o que a pessoa pediu
    não foi entregue por inteiro, mesmo com o último passo conferido. Correções de abrir/clicar não contam."""
    if len(results) < 2 or results[-1].get("estado") not in ("verificado", "executado"):
        return False
    last = _same(results[-1].get("pedido"))
    return any(r.get("artefato") and r.get("estado") in ("falhou", "parcial") and _same(r.get("pedido")) != last
               for r in results[:-1])


def repeat_error(request: str, done: Iterable[dict], limit: int = MAX_ACTIONS) -> str:
    """Por que a próxima ação desta mensagem não pode seguir ('' = pode)."""
    done = list(done)
    if len(done) >= limit:
        return (f"limite de {limit} ações nesta mensagem; responda com o que foi feito e o que falta, "
                "e deixe a pessoa pedir o resto")
    if any(_same(r.get("pedido")) == _same(request) and r.get("efeito") != "nao_iniciado" for r in done):
        return ("essa ação já foi executada e o efeito está feito ou desconhecido; não repita. "
                "Confira o resultado e, se precisar, pergunte à pessoa")
    return ""


def fallback_text(result: dict) -> str:
    """Resposta sem modelo, quando a conversa não consegue fechar a sequência."""
    head = {"verificado": "Feito e conferido.", "executado": "Executado, sem conferência independente.",
            "parcial": "Ficou incompleto.", "incerto": "Não consegui confirmar o resultado.",
            "falhou": "Não deu certo.", "recusado": "Parei: a ação não foi autorizada.",
            "cancelado": "Cancelado."}[result["estado"]]
    where = result.get("onde_ficou") or {}
    place = next((str(v if isinstance(v, str) else v[0]) for v in where.values() if v), "")
    return " ".join(part for part in (head, result.get("erro", ""), f"Onde ficou: {place}" if place else "",
                                      result.get("aviso", "")) if part)
