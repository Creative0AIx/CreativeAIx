"""Compare Code Agent outputs with and without catalog skills.

Default mode checks the rubric with local fixtures. Paid evaluation requires
an explicit allowance and reserves against the shared V2 campaign ceiling.
"""

from __future__ import annotations

import argparse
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
    from dotenv import load_dotenv
    load_dotenv(ROOT.parent / ".env")
    load_dotenv(ROOT / ".env")
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from core.budget_journal import Quota
    from core.evaluation_budget import EvaluationBudget
    from core.lab_budget import Budget, budget_scope
    from core.brain import Brain
    from agents.code_agent import CodeAgent
    import core.skills as skills_mod

    selected = skills_mod.skills_for
    cap = Quota(0, 24, 500_000, int(args.budget_usd * 1_000_000))
    with TemporaryDirectory(prefix="caix-skills-") as tmp:
        root = Path(tmp)
        journal = EvaluationBudget(root / "run.sqlite3", "skills", cap, cap)
        budget = Budget(args.budget_usd, 600, cap.calls, cap.tokens, lambda: False, parent_journal=journal)
        brain = Brain(str(ROOT.parent / "vault"), str(root / "personal"))
        rows = {"sem skills": [], "com skills": []}
        try:
            with patch("core.brain.get_brain", return_value=brain), budget_scope(budget):
                for task in TASKS:
                    for trial in range(3):
                        order = list(rows)
                        if trial % 2:
                            order.reverse()
                        for variant in order:
                            with patch.object(skills_mod, "skills_for",
                                              selected if variant == "com skills" else lambda *a, **k: ("", [])):
                                code = plan_code(CodeAgent(), task)
                            if not code or budget.stop or budget._pending:
                                print("Comparação incompleta: sem plano válido ou orçamento disponível.")
                                return 1
                            rows[variant].append(sum(bool(test(code)) for _, test in CHECKS.values()))
        finally:
            brain.store.close()
        for variant, scores in rows.items():
            print(f"{variant}: {sum(scores)}/{len(scores) * len(CHECKS)} critérios")
        print(f"US$ {journal.usage()[3] / 1_000_000:.6f} no journal da execução")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
