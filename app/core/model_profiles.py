"""Perfis de capacidade dos modelos medidos no histórico real da pessoa (evolução V2, frente Modelos).

Antes a escolha de modelo era uma lista estática; nada dizia quanto cada modelo custou por pedido resolvido nem
quanto demorou. Aqui cada execução registrada vira uma observação, sem chamar modelo nenhum:

- uma execução conta para TODOS os modelos que fizeram chamadas nela (o custo vem de `metrics.by_model`);
- execuções sem chamada de modelo do app (atalhos, workflows, Claude/Codex da assinatura) formam o perfil
  "sem modelo do app", que é a referência de custo zero;
- sucesso = execução verificada; "operacional" (respondeu sem prova) aparece separado, nunca como acerto;
- só números medidos: custo desconhecido fica de fora da média e é contado à parte.

Só metadados entram aqui (modelo, status, tempo, custo); o texto dos pedidos não é lido.
"""
from __future__ import annotations

import math
from typing import Iterable

NO_MODEL = "sem modelo do app"
MIN_RUNS = 3                                   # abaixo disso o perfil aparece marcado como amostra pequena


def _percentile(values: list, q: float):
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, math.ceil(q * len(ordered)))         # posto mais próximo, como no estado da evolução V2
    return ordered[rank - 1]


def profiles(items: Iterable[dict]) -> list[dict]:
    rows: dict[str, dict] = {}
    for item in items:
        if not isinstance(item, dict) or item.get("dry_run") or item.get("status") in ("checkpoint_ready", "paused"):
            continue
        metrics = item.get("metrics") if isinstance(item.get("metrics"), dict) else {}
        by_model = metrics.get("by_model") if isinstance(metrics.get("by_model"), dict) else {}
        used = {m: v for m, v in by_model.items() if isinstance(v, dict) and v.get("calls")}
        if not used and metrics.get("api_calls"):
            continue                                     # chamadas sem o detalhe por modelo: não atribuível
        for model, usage in (used.items() if used else [(NO_MODEL, {})]):
            row = rows.setdefault(model, {"model": model, "runs": 0, "verified": 0, "operational": 0, "failed": 0,
                                          "cost": 0.0, "cost_runs": 0, "durations": [], "calls": 0})
            row["runs"] += 1
            outcome = "verified" if item.get("verified") else "operational" if item.get("success") else "failed"
            row[outcome] += 1
            row["calls"] += int(usage.get("calls") or 0)
            cost = usage.get("cost_usd") if used else 0.0
            if type(cost) in (int, float) and math.isfinite(cost) and (metrics.get("cost_known", True) or not used):
                row["cost"] += float(cost)
                row["cost_runs"] += 1
            duration = item.get("duration_ms")
            if type(duration) in (int, float) and duration >= 0:
                row["durations"].append(duration)
    out = []
    for row in rows.values():
        durations = row.pop("durations")
        verified = row["verified"]
        out.append({**row, "cost": round(row["cost"], 6),
                    "verified_rate": round(verified / row["runs"], 3) if row["runs"] else 0.0,
                    "cost_per_verified": round(row["cost"] / verified, 6) if verified and row["cost_runs"] else None,
                    "median_ms": _percentile(durations, 0.5), "p95_ms": _percentile(durations, 0.95),
                    "small_sample": row["runs"] < MIN_RUNS})
    out.sort(key=lambda r: (-r["runs"], r["model"]))
    return out
