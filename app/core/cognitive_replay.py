"""Cognitive Replay (evolução V2, Onda 5): refazer as decisões de uma execução gravada, sem efeito real.

Antes só existia o replay de seleção de contexto (scripts/replay_context.py). Agora uma execução do histórico
pode ser refeita trocando uma variável, para responder "o que o app decidiria se...":

- refaz o que o host decide sem modelo: rotina aprendida, atalho sem IA e nível de raciocínio (mudança D);
- cada passo do plano refeito passa pela autorização do executor em modo simulado (nenhuma ação roda);
- sem mudança, o replay precisa reproduzir a rota registrada: `fidelity` mede isso no histórico real e a
  tolerância fica em `TOLERANCE`;
- decisões que dependem do modelo (Maestro, conversa) aparecem como "modelo": refazê-las exige chamada paga e
  não acontece aqui. O replay nunca apresenta como resultado o que não refez.
"""
from __future__ import annotations

from typing import Optional

CHANGES = {
    "nenhuma": "como foi gravada",
    "sem_rotinas": "sem rotinas aprendidas",
    "sem_atalhos": "sem atalhos sem IA",
    "computacao_fixa": "com esforço fixo (sem computação adaptativa)",
}
TOLERANCE = 0.9                    # replay sem mudança deve reproduzir ao menos 90% das rotas registradas
MODEL = "modelo"                   # rota decidida por modelo (Maestro ou conversa): não refeita sem chamada paga


def recorded_route(entry: dict) -> Optional[str]:
    """Rota gravada, na mesma escala do replay. None: execução antiga sem rota."""
    route = entry.get("route")
    if not isinstance(route, str) or not route:
        return None
    route = route.split("→")[-1]
    if route == "externo":
        return None                # plano escrito fora do app: não é decisão do host para refazer
    return route if route in ("atalho", "aprendido", "continuar") else MODEL


def decide(task: str, *, change: str = "nenhuma", learned=None) -> dict:
    """Decisões do host para o pedido, na ordem do Controller, com ferramentas simuladas."""
    if change not in CHANGES:
        raise ValueError(f"mudança desconhecida: {change}")
    from agents.maestro import shortcut_open_plan
    from core.action_policy import authorize
    from core.compute_policy import Decision, assess
    from core.panorama import route_of
    plan = None
    if change != "sem_rotinas":
        if learned is None:
            from core.learned_plans import get_learned
            learned = get_learned()
        plan = learned.plan_for(task)
    if plan is None and change != "sem_atalhos":
        plan = shortcut_open_plan(task)
    compute = Decision("normal", 0, "esforço configurado") if change == "computacao_fixa" else assess(task)
    steps = []
    for sub in (plan or {}).get("subtasks") or []:
        for step in sub.get("steps") or []:
            refused = authorize(sub.get("agent"), task, step.get("action"), step.get("params") or {})
            steps.append({"agent": sub.get("agent"), "action": step.get("action"),
                          "simulated": True, "allowed": not refused, "refusal": refused or ""})
    return {"route": route_of(plan) if plan else MODEL, "compute": compute.to_dict(), "steps": steps,
            "change": change, "change_label": CHANGES[change]}


def replay(entry: dict, change: str = "nenhuma", *, learned=None) -> dict:
    """Refaz a execução gravada. `reproduces` só vale sem mudança e com rota gravada."""
    task = str(entry.get("resolved") or entry.get("task") or "")
    out = decide(task, change=change, learned=learned)
    recorded = recorded_route(entry)
    out["recorded_route"] = recorded
    out["recorded_compute"] = (entry.get("compute") or {}).get("difficulty")
    out["route_changed"] = recorded is not None and out["route"] != recorded
    if change == "nenhuma":
        out["reproduces"] = None if recorded is None else not out["route_changed"]
    return out


def fidelity(entries: list[dict], *, learned=None) -> dict:
    """Replay sem mudança contra o histórico: quantas rotas gravadas ele reproduz. Só metadados na saída."""
    rows = [replay(e, learned=learned) for e in entries if not e.get("dry_run") and recorded_route(e)]
    same = sum(1 for r in rows if r["reproduces"])
    mismatches: dict[str, int] = {}
    for r in rows:
        if not r["reproduces"]:
            key = f"{r['recorded_route']}→{r['route']}"
            mismatches[key] = mismatches.get(key, 0) + 1
    rate = same / len(rows) if rows else None
    return {"runs": len(rows), "reproduced": same, "rate": rate, "tolerance": TOLERANCE,
            "within_tolerance": rate is not None and rate >= TOLERANCE, "mismatches": mismatches}


def interventions(entry: dict, *, learned=None) -> list[dict]:
    """Atribuição por intervenção: cada variável trocada sozinha e o que ela muda na decisão gravada.

    Só decisões do host; o efeito de uma decisão diferente sobre o resultado exige reexecutar (com efeito ou
    chamada paga) e não é afirmado aqui."""
    base = replay(entry, learned=learned)
    out = []
    for change in CHANGES:
        if change == "nenhuma":
            continue
        trial = replay(entry, change, learned=learned)
        changed = [k for k in ("route", "compute") if trial[k] != base[k]]
        out.append({"change": change, "label": CHANGES[change], "changes": changed,
                    "route": trial["route"], "effort_shift": trial["compute"]["shift"]})
    return out
