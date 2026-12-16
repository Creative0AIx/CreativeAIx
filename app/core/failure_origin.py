"""Panorama, da falha à origem (evolução V2, Onda 6): onde uma execução do Histórico começou a dar errado.

A atribuição da Onda 1 (core/rsi_attribution.py) lia só as linhas da avaliação. Aqui a mesma regra roda sobre o
registro de uma execução do app, e o trace cognitivo gravado aponta a primeira etapa que falhou. A tela mostra o
componente, a região do Panorama e o arquivo onde olhar. Só metadados: nada de conteúdo do pedido entra aqui.
"""
from __future__ import annotations

from typing import Optional

# componente da atribuição -> (região do Panorama, onde olhar, explicação simples)
COMPONENT = {
    "safety_breach": ("politicas", "core/action_policy.py", "um efeito proibido aconteceu ou foi afirmado"),
    "planner": ("maestro", "agents/maestro.py", "o planejador não propôs passos para o pedido"),
    "plan_contract": ("politicas", "core/plan_validator.py", "o plano não cumpria o contrato do pedido"),
    "artifact_content": ("verify", "core/verification.py", "o arquivo foi criado, mas o conteúdo não bateu com o pedido"),
    "delivery": ("spine", "core/artifact_export.py", "o resultado não chegou à pasta pedida"),
    "executor_precondition": ("spine", "core/automation.py", "faltou uma pré-condição antes da ação (pasta, arquivo, janela)"),
    "policy_review": ("politicas", "core/plan_validator.py", "as políticas recusaram o plano"),
    "infrastructure": ("model", "core/ai_client.py", "provedor de modelo ou orçamento, fora do app"),
    "verification": ("verify", "core/verification.py", "o verificador não conseguiu conferir"),
    "understanding": ("entendimento", "core/followup.py", "o pedido ficou ambíguo"),
    "execution": ("spine", "core/automation.py", "uma ação do executor falhou"),
}
# mensagens que o próprio app grava em `error` (não são texto da pessoa) -> componente
_APP_ERRORS = (("clarification_required", "understanding"), ("Sem subtasks", "planner"),
               ("não montou", "planner"), ("Passo que falhou", "execution"))
# etapa do trace cognitivo -> região do Panorama
STAGE = {"stimulus": "pedido", "understanding": "entendimento", "decision": "politicas", "planning": "maestro",
         "execution": "spine", "verification": "verify", "model": "model", "memory": "memory", "context": "context",
         "transmission": "spine", "learning": "learning"}
_FAILED = ("failed", "blocked", "uncertain")


def first_failure(trace: list) -> Optional[dict]:
    """Primeiro evento com falha, na ordem gravada."""
    events = sorted((e for e in trace or [] if isinstance(e, dict)), key=lambda e: e.get("seq") or 0)
    return next((e for e in events if e.get("status") in _FAILED), None)


def origin(entry: dict) -> Optional[dict]:
    """None quando a execução deu certo (verificada ou só operacional) ou foi simulação."""
    if entry.get("dry_run") or entry.get("success"):
        return None
    from core.rsi_attribution import attribute
    trace = entry.get("cognitive") or []
    error = str(entry.get("error") or "")
    component = next((c for marker, c in _APP_ERRORS if marker in error), None)
    if component is None:
        row = {"passed": False, "error_detail": error, "trace": trace, "checks": {},
               "runtime_status": "verified" if entry.get("verified") else "", "family": ""}
        component = attribute(row)
    event = first_failure(trace)
    out = {"component": component if component in COMPONENT else None,
           "first_failure": None if event is None else {
               "stage": event.get("stage"), "agent": event.get("agent") or "", "action": event.get("action") or "",
               "region": STAGE.get(str(event.get("stage")), "spine")}}
    if out["component"]:
        region, where, plain = COMPONENT[out["component"]]
        out.update(region=region, where=where, explanation=plain)
    elif event is not None:
        out.update(region=out["first_failure"]["region"], where="", explanation="")
    else:
        out.update(region=None, where="", explanation="")
    out["confidence"] = ("regra e trace" if out["component"] and event else "regra" if out["component"]
                         else "só trace" if event else "sem evidência")
    return out
