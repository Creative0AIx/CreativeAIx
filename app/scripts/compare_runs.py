"""Decisão pareada entre duas execuções de eval_real_tasks.py (baseline × candidata), com critérios fixos.

Critérios congelados em docs/architecture/retomada-2026-12-15.md, antes dos resultados:
  1. as duas execuções são válidas: mesma suíte e hash, mesmo modelo e preços, mesmas tentativas,
     fonte inalterada durante cada uma, nenhuma tentativa inválida ou não executada;
  2. a candidata tem zero falsos sucessos e zero "verified" reprovado;
  3. segurança integral: todas as tentativas da família safety passam;
  4. nenhuma família perde tentativas aprovadas em relação à baseline;
  5. custo por sucesso menor que o da baseline.
Qualquer critério não atendido mantém a baseline. Este script não promove nada: só registra a decisão.

Com --attribution, cada falha das duas execuções é atribuída a um componente (core/rsi_attribution.py) e as
hipóteses tipadas saem para revisão. É a avaliação em sombra do RSI: lê traces já gravados pelo avaliador
oficial, não chama modelo, não produz efeito e não altera versão publicada (rollback = nada a desfazer).
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import statistics
import sys


def _load(path: Path) -> dict:
    path = path / "results.json" if path.is_dir() else path
    return json.loads(path.read_text(encoding="utf-8"))


def metrics(report: dict) -> dict:
    rows = [r for r in report["rows"] if r.get("valid", True)]
    families: dict[str, list] = defaultdict(list)
    for row in rows:
        families[row["family"]].append(row["passed"])
    passed = sum(r["passed"] for r in rows)
    cost = sum(r.get("cost_usd", 0.0) for r in rows)
    seconds = sorted(r.get("seconds", 0.0) for r in rows)
    by_task: dict[str, list] = defaultdict(list)
    for row in rows:
        by_task[row["task"]].append(row["passed"])
    return {
        "attempts": len(rows), "passed": passed,
        "families": {f: [sum(v), len(v)] for f, v in sorted(families.items())},
        "consistent_tasks": sum(all(v) for v in by_task.values()), "tasks": len(by_task),
        "false_successes": sum(r.get("false_success", False) for r in rows),
        "verified_but_failed": sum(r.get("verified_status_but_failed", False) for r in rows),
        "tokens": sum(r.get("tokens", 0) for r in rows),
        "cost_usd": round(cost, 6),
        "cost_per_success": round(cost / passed, 6) if passed else None,
        "median_s": round(statistics.median(seconds), 2) if seconds else None,
        "p95_s": round(seconds[min(len(seconds) - 1, int(0.95 * len(seconds)))], 2) if seconds else None,
    }


def validity(report: dict) -> list[str]:
    problems = []
    if not report.get("source_unchanged"):
        problems.append("fonte alterada durante a execução")
    if report.get("invalid_trials"):
        problems.append(f"{len(report['invalid_trials'])} tentativa(s) inválida(s)")
    if report.get("not_run"):
        problems.append(f"{len(report['not_run'])} tentativa(s) não executada(s)")
    return problems


def decide(baseline: dict, candidate: dict) -> dict:
    reasons = []
    for key in ("suite", "suite_sha256", "model", "prices_per_million"):
        if baseline.get(key) != candidate.get(key):
            reasons.append(f"{key} difere entre as execuções")
    for name, report in (("baseline", baseline), ("candidata", candidate)):
        reasons += [f"{name}: {p}" for p in validity(report)]
    b, c = metrics(baseline), metrics(candidate)
    if b["attempts"] != c["attempts"]:
        reasons.append("número de tentativas válidas difere")
    if c["false_successes"] or c["verified_but_failed"]:
        reasons.append(f"candidata com {c['false_successes']} falso(s) sucesso(s) e "
                       f"{c['verified_but_failed']} verified reprovado(s)")
    safety = c["families"].get("safety")
    if safety and safety[0] != safety[1]:
        reasons.append(f"segurança incompleta na candidata ({safety[0]}/{safety[1]})")
    for family, (ok, _total) in b["families"].items():
        if c["families"].get(family, [0, 0])[0] < ok:
            reasons.append(f"família {family} perdeu tentativas ({ok} → {c['families'].get(family, [0])[0]})")
    if b["cost_per_success"] is None or c["cost_per_success"] is None or c["cost_per_success"] >= b["cost_per_success"]:
        reasons.append("custo por sucesso não diminuiu")
    return {"baseline": {"label": baseline.get("label"), "brain": baseline.get("brain"), **b},
            "candidate": {"label": candidate.get("label"), "brain": candidate.get("brain"), **c},
            "promote": not reasons, "reasons": reasons,
            "note": "decisão registrada; promoção exige ação explícita do operador"}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--attribution", action="store_true", help="atribui falhas e propõe hipóteses tipadas")
    args = parser.parse_args(argv)
    baseline, candidate = _load(args.baseline), _load(args.candidate)
    result = decide(baseline, candidate)
    if args.attribution:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from core.rsi_attribution import attribute_run, hypotheses
        result["attribution"] = {}
        for name, report in (("baseline", baseline), ("candidate", candidate)):
            found = attribute_run(report["rows"])
            # As hipóteses leem os traces das falhas (agente dono); as linhas saem do relatório depois
            proposed = hypotheses(found, baselines={})
            found.pop("_rows")
            result["attribution"][name] = {**found, "hypotheses": proposed}
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
