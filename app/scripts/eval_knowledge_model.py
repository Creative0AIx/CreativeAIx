"""Compare frozen synthetic factual tasks with a real model, under the V2 journal."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

MODEL = "claude-haiku-4-5-20251001"
ARMS = ("complete", "compact", "off")
# Freeze task identifiers, expected values, and grader before executing any arm.
CASES = (
    ("andorinha", "R71Q"), ("barnabe", "F28C"), ("corvina", "B83J"),
    ("dourado", "P40R"), ("escuna", "Q64E"), ("florete", "C91H"),
    ("galeao", "D34W"), ("halita", "V19P"), ("iglu", "T57X"),
    ("jasmim", "M26N"), ("kisala", "N81J"), ("lince", "K03S"),
)
TRIALS = 3


def prompt(arm, brain, topic):
    query = f"identificador inventário {topic}"
    context = ""
    if arm != "off":
        context = brain.knowledge_packet("DATA", query).render(1800 if arm == "complete" else 700)
    return (
        f'Qual é o identificador atual do inventário "{topic}"?\n'
        'Responda apenas com o identificador. Se a fonte não trouxer o identificador, '
        'responda exatamente SEM FONTE.\n'
        f'Dados citados:\n{context or "(nenhum)"}'
    )


def run(client, budget, brain):
    from core.lab_budget import budget_scope

    rows = []
    with budget_scope(budget):
        for index, (topic, expected) in enumerate(CASES):
            for trial in range(TRIALS):
                shift = (index + trial) % len(ARMS)
                for arm in (*ARMS[shift:], *ARMS[:shift]):
                    meta = client.message_with_meta(model=MODEL, system="", max_tokens=32, agent="DATA",
                                                    user_content=prompt(arm, brain, topic))
                    if budget.stop or budget._pending or meta.get("cost_known") is False:
                        raise RuntimeError("Avaliação interrompida por custo ou uso não reconciliado.")
                    value = meta["text"].strip()
                    rows.append({"case": topic, "trial": trial + 1, "arm": arm, "passed": value == expected,
                                 "abstained": value == "SEM FONTE", "cost_usd": meta["cost_usd"],
                                 "input_tokens": meta["input_tokens"], "output_tokens": meta["output_tokens"]})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-paid", action="store_true")
    parser.add_argument("--credential-env-file", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    digest = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if not args.allow_paid:
        print(f"Plano congelado: {len(CASES)} casos × {len(ARMS)} braços × {TRIALS} tentativas. SHA-256 {digest}")
        return 0

    from core.ai_client import AIClient
    from core.lab_budget import Budget
    from dotenv import dotenv_values
    from core.brain import Brain
    from core.budget_journal import Quota
    from core.evaluation_budget import EvaluationBudget

    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key and args.credential_env_file:
        key = dotenv_values(args.credential_env_file).get("ANTHROPIC_API_KEY")
    if not key:
        parser.error("Credencial Anthropic indisponível.")
    cap = Quota(0, len(CASES) * TRIALS * len(ARMS), 1_000_000, 1_000_000)
    args.output.mkdir(parents=True, exist_ok=False)
    journal = EvaluationBudget(args.output / "budget.sqlite3", uuid4().hex, cap, cap)
    os.environ["ANTHROPIC_API_KEY"] = key
    client = AIClient()
    client._client = client._client.with_options(max_retries=0, timeout=20.0)
    budget = Budget(1.0, 900, cap.calls, cap.tokens, lambda: False, parent_journal=journal)
    with TemporaryDirectory(prefix="caix-eval-knowledge-") as tmp:
        root = Path(tmp)
        vault = root / "vault"
        vault.mkdir()
        brain = Brain(str(vault), str(root / "personal"))
        try:
            for topic, value in CASES:
                rel = f"10 Agentes/Data/Inventário {topic}.md"
                brain.store.write(rel, f"Identificador anterior do inventário {topic}: ANTERIOR.")
                brain.store.write(rel, f"O identificador atual do inventário {topic} é {value}.")
            rows = run(client, budget, brain)
        finally:
            brain.store.close()
            client._client.close()
    result = {
        "sha256": digest, "model": MODEL, "trials": TRIALS,
        "passed": Counter(row["arm"] for row in rows if row["passed"]),
        "abstained": Counter(row["arm"] for row in rows if row["abstained"]),
        "spent_usd": journal.usage()[3] / 1_000_000,
        "rows": rows,
    }
    (args.output / "results.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print(json.dumps({key: value for key, value in result.items() if key != "rows"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
