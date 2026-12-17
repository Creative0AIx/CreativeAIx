"""Compare Code Agent outputs with and without catalog skills.

Default mode checks the rubric with local fixtures. Paid evaluation requires
an explicit allowance and reserves against the shared V2 campaign ceiling.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TASKS = [
    "faz um site de cafeteria com html css e js",
    "cria uma landing page para um estúdio de pilates com formulário de contato",
]

# criterio -> (descricao, funcao sobre o codigo gerado)
CHECKS = {
    "semantico": ("HTML semântico (header/nav/main/footer)",
                  lambda c: sum(t in c for t in ("<header", "<nav", "<main", "<footer")) >= 3),
    "responsivo": ("media query para celular", lambda c: "@media" in c),
    "tokens": ("cores em variáveis CSS (:root --x)", lambda c: ":root" in c and re.search(r"--[\w-]+\s*:", c) is not None),
    "foco": ("foco visível para teclado", lambda c: ":focus" in c),
    "sem_placeholder": ("sem lorem ipsum / TODO", lambda c: not re.search(r"lorem ipsum|\bTODO\b|título aqui", c, re.I)),
    "form_label": ("formulário com <label> (se houver form)", lambda c: "<form" not in c or "<label" in c),
    "img_fluida": ("imagens fluidas (max-width)", lambda c: "<img" not in c or "max-width" in c),
}


def plan_code(agent, task: str) -> str:
    plan = agent.plan({"task": task, "params": {}, "original_task": task})
    return "\n".join(str((s.get("params") or {}).get("code", "")) + str(s.get("params") or "")
                     for s in plan.get("steps", []))


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-paid", action="store_true")
    parser.add_argument("--budget-usd", type=float, default=0)
    parser.add_argument("--credential-env-file", type=Path)
    parser.add_argument("--model", help="Use the same model in all CODE planning calls.")
    parser.add_argument("--output", type=Path, help="Save the report and budget ledger in a new directory.")
    args = parser.parse_args(argv)
    if not args.allow_paid:
        good = ("<header><nav><main><footer><label><form><img>"
                ":root{--x:red} @media(max-width:40rem){img{max-width:100%}} button:focus{}")
        bad = "<form><img>lorem ipsum"
        positive = sum(bool(test(good)) for _, test in CHECKS.values())
        negative = sum(bool(test(bad)) for _, test in CHECKS.values())
        print(f"Calibração local: {positive}/{len(CHECKS)} no caso correto e {negative} no incorreto.")
        return int(positive != len(CHECKS) or negative != 0)
    if not (0 < args.budget_usd <= 1.5):
        parser.error("Informe um orçamento positivo de até US$ 1,50 para esta execução.")
    from dotenv import dotenv_values, load_dotenv
    load_dotenv(ROOT.parent / ".env")
    load_dotenv(ROOT / ".env")
    if not os.environ.get("ANTHROPIC_API_KEY") and args.credential_env_file:
        key = dotenv_values(args.credential_env_file).get("ANTHROPIC_API_KEY")
        if key:
            os.environ["ANTHROPIC_API_KEY"] = key
    if not os.environ.get("ANTHROPIC_API_KEY"):
        parser.error("Credencial Anthropic indisponível.")
    from contextlib import ExitStack
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from core.budget_journal import Quota
    from core.evaluation_budget import EvaluationBudget
    from core.lab_budget import Budget, budget_scope
    from core.brain import Brain
    from core.config import Config
    from agents.code_agent import CodeAgent
    import core.skills as skills_mod

    selected = skills_mod.skills_for
    original_model = Config.get_model
    cap = Quota(0, 72, 1_800_000, int(args.budget_usd * 1_000_000))

    def planner_model(config, agent):
        if args.model and agent.upper() in {"CODE", "PLANNER"}:
            return args.model
        return original_model(config, agent)

    with ExitStack() as contexts:
        root = Path(contexts.enter_context(TemporaryDirectory(prefix="caix-skills-")))
        evidence = args.output or root
        if args.output:
            evidence.mkdir(parents=True, exist_ok=False)
        journal = EvaluationBudget(evidence / "budget.sqlite3", "skills", cap, cap)
        budget = Budget(args.budget_usd, 1200, cap.calls, cap.tokens, lambda: False, parent_journal=journal)
        brain = Brain(str(ROOT.parent / "vault"), str(root / "personal"))
        contexts.callback(brain.store.close)
        contexts.enter_context(patch("core.brain.get_brain", return_value=brain))
        contexts.enter_context(patch.object(Config, "get_model", planner_model))
        contexts.enter_context(budget_scope(budget))
        rows = []
        arms = ("sem skills", "com skills")
        expected = len(TASKS) * 3 * len(arms)

        def report():
            result = {
                "model": args.model or "config",
                "expected": expected,
                "attempts": rows,
                "spent_or_reserved_usd": journal.usage()[3] / 1_000_000,
                "stop": budget.stop,
                "pending": len(budget._pending),
            }
            if args.output:
                (evidence / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2),
                                                       encoding="utf-8")
            return result

        for case, task in enumerate(TASKS, 1):
            for trial in range(3):
                order = arms if trial % 2 == 0 else arms[::-1]
                for variant in order:
                    with patch.object(skills_mod, "skills_for",
                                      selected if variant == "com skills" else lambda *a, **k: ("", [])):
                        code = plan_code(CodeAgent(), task)
                    criteria = [key for key, (_, check) in CHECKS.items() if code and check(code)]
                    rows.append({"case": case, "trial": trial + 1, "arm": variant,
                                 "planned": bool(code), "criteria": criteria})
                    result = report()
                    print(f"{case}.{trial + 1} {variant}: {len(criteria)}/{len(CHECKS)}", flush=True)
                    if budget.stop or budget._pending:
                        print(f"Comparação interrompida: {budget.stop or 'uso não conciliado'}.")
                        print(f"US$ {result['spent_or_reserved_usd']:.6f} contabilizados")
                        return 1
        for variant in arms:
            subset = [row for row in rows if row["arm"] == variant]
            print(f"{variant}: {sum(len(row['criteria']) for row in subset)}/{len(subset) * len(CHECKS)} critérios")
        print(f"US$ {result['spent_or_reserved_usd']:.6f} no journal da execução")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
