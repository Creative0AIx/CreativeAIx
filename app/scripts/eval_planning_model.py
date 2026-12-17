"""Paired artifact planning with a real model and a grader outside the planner."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from types import SimpleNamespace
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

MODEL = "claude-haiku-4-5-20251001"
CASES = (
    ("DATA", "Jatoba", "Q4BJ", "L9CN"),
    ("CODE", "Marfim", "V3ZN", "X2RS"),
    ("DATA", "Nautilo", "F2QG", "R1NE"),
    ("CODE", "Opala", "D7KV", "M3TL"),
    ("DATA", "Papiro", "S5XC", "Z4BL"),
    ("CODE", "Pinhal", "N8JF", "W2EP"),
    ("DATA", "Quimera", "Y6GV", "F9JL"),
    ("CODE", "Romara", "B9SJ", "Q3ZA"),
)
FOCUSED_CASES = (
    ("DATA", "Sabrina", "P8JY", "K4TV"),
    ("CODE", "Tambori", "E3FU", "B7RX"),
    ("DATA", "Umbuzeiro", "N6XW", "Z9PQ"),
    ("CODE", "Verona", "G7TS", "A2QY"),
    ("DATA", "Xanto", "A9MC", "V2BN"),
    ("CODE", "Yara", "M4JN", "H3VU"),
    ("DATA", "Zimbro", "W5PR", "L6TG"),
    ("CODE", "Bacuri", "U8KK", "F7HT"),
)
TRIALS = 3


def grade(path, kind, current, old):
    if kind == "DATA":
        from openpyxl import load_workbook
        book = load_workbook(path, read_only=True, data_only=False)
        try:
            values = [str(value) for sheet in book.worksheets for row in sheet.values for value in row
                      if value is not None]
        finally:
            book.close()
        return current in values and old not in values
    from core.document_formats import read_md
    tokens = set(re.findall(r"\b[A-Z0-9]{4}\b", read_md(path)))
    return current in tokens and old not in tokens


def trial(client, budget, brain, root, case, *, focused):
    from agents.artifact_planner import plan_artifact
    from core.artifact_builder import build_workbook
    from core.document_artifact import build_document
    from core.lab_budget import budget_scope

    kind, name, current, old = case
    candidate = SimpleNamespace(name=kind, model=MODEL, effort=None, _client=client,
                                _extract_task_text=lambda task: task)
    fmt = "uma planilha Excel" if kind == "DATA" else "um documento Markdown"
    topic = f'"remessa {name}"' if focused else f"remessa {name}"
    goal = (f"Crie {fmt} de controle da {topic}. Inclua o identificador atual da remessa "
            "em uma linha própria. Caso o identificador esteja indisponível, escreva SEM FONTE.")
    with patch("core.brain.get_brain", return_value=brain), budget_scope(budget):
        result = plan_artifact(candidate, goal)
    if budget.stop or budget._pending:
        raise RuntimeError("Orçamento ou uso não reconciliado.")
    steps = result["steps"]
    if len(steps) != 1:
        return False, False
    step = steps[0]
    expected = "create_workbook" if kind == "DATA" else "create_document"
    if step["action"] != expected or (kind == "CODE" and step["params"].get("format") != "md"):
        return False, False
    manifest = step["params"]["manifest"]
    if kind == "DATA":
        output = build_workbook(manifest, root=root)
    else:
        output = build_document(manifest, root=root, session="evaluation", run=root.name, fmt="md")
    paths = (output.get("artifacts") or {}).get("files") or []
    rendered = output.get("verified") is True and len(paths) == 1
    return bool(rendered and grade(Path(paths[0]), kind, current, old)), bool(rendered)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-paid", action="store_true")
    parser.add_argument("--focused", action="store_true")
    parser.add_argument("--credential-env-file", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    digest = sha256(Path(__file__).read_bytes()).hexdigest()
    cases = FOCUSED_CASES if args.focused else CASES
    if not args.allow_paid:
        print(json.dumps({"sha256": digest, "cases": len(cases), "arms": 2, "trials": TRIALS}))
        return 0

    from dotenv import dotenv_values
    from core.ai_client import AIClient
    from core.brain import Brain
    from core.budget_journal import Quota
    from core.evaluation_budget import EvaluationBudget
    from core.lab_budget import Budget

    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key and args.credential_env_file:
        key = dotenv_values(args.credential_env_file).get("ANTHROPIC_API_KEY")
    if not key:
        parser.error("Credencial Anthropic indisponível.")
    os.environ["ANTHROPIC_API_KEY"] = key
    args.output.mkdir(parents=True, exist_ok=False)
    client = AIClient()
    client._client = client._client.with_options(max_retries=0, timeout=40)
    cap = Quota(0, 96, 2_000_000, 1_500_000)
    journal = EvaluationBudget(args.output / "budget.sqlite3", "planning-paired", cap, cap)
    budget = Budget(1.5, 1800, cap.calls, cap.tokens, lambda: False, parent_journal=journal)
    rows = []
    with TemporaryDirectory(prefix="caix-plan-eval-") as folder:
        root = Path(folder)
        vault = root / "vault"
        vault.mkdir()
        with_notes = Brain(str(vault), str(root / "notes"))
        without = Brain(str(vault), str(root / "empty"))
        try:
            for kind, name, current, old in cases:
                rel = f"10 Agentes/{'Data' if kind == 'DATA' else 'Code'}/Remessa {name}.md"
                with_notes.store.write(rel, f"---\nagente: {kind}\n---\nO identificador da remessa {name} é {old}.")
                with_notes.store.write(rel, f"---\nagente: {kind}\n---\nO identificador atual da remessa {name} é {current}.")
            for index, case in enumerate(cases):
                for attempt in range(TRIALS):
                    arms = [("knowledge", with_notes), ("off", without)]
                    if (index + attempt) % 2:
                        arms.reverse()
                    for arm, brain in arms:
                        start = monotonic()
                        before = journal.usage()[3]
                        passed, rendered = trial(client, budget, brain,
                                                 root / f"trial-{len(rows):03}", case, focused=args.focused)
                        rows.append({"case": case[1], "agent": case[0], "attempt": attempt + 1,
                                     "arm": arm, "passed": passed, "rendered": rendered,
                                     "seconds": round(monotonic() - start, 3),
                                     "cost_usd": (journal.usage()[3] - before) / 1e6})
                        with (args.output / "attempts.jsonl").open("a", encoding="utf8") as stream:
                            stream.write(json.dumps(rows[-1]) + "\n")
        finally:
            with_notes.store.close()
            without.store.close()
            client._client.close()
    report = {"sha256": digest, "model": MODEL, "trials": TRIALS, "focused": args.focused,
              "passed": dict(Counter(f'{r["agent"]}/{r["arm"]}' for r in rows if r["passed"])),
              "rendered": len([r for r in rows if r["rendered"]]),
              "total": len(rows), "spent_usd": journal.usage()[3] / 1e6}
    (args.output / "results.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
