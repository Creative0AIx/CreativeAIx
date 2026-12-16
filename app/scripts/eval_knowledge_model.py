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


LIFECYCLE_CASES = (
    ("WEB", "sabiá", "G18W", "A51K"),
    ("FILE", "murici", "W80Q", "D92J"),
    ("DESKTOP", "jatobá", "X26F", "B73N"),
)
ABSTAIN = "SEM FONTE"


def run_lifecycle(client, budget, vault, personal):
    """Score each memory transition using the regular agent context and a fixed oracle."""
    from unittest.mock import patch
    from agents.base_agent import brain_guide
    from core.brain import Brain
    from core.lab_budget import budget_scope
    from core.memory_types import access_scope

    rows = []
    with budget_scope(budget):
        for agent, topic, original, revised in LIFECYCLE_CASES:
            folder = f"10 Agentes/{agent.title()}"
            path, rival = f"{folder}/{topic}.md", f"{folder}/{topic} alternativo.md"
            task = f'Consulte o Cérebro sobre "identificador da revisão {topic}".'

            def note(value, private=False):
                scope = "memory_kind: episodica\nsession_id: A\n" if private else ""
                return (f"---\nagente: {agent}\nfact_key: {topic}.revisao\nfact_value: {value}\n"
                        f"{scope}---\nIdentificador da revisão {topic}: {value}.")

            def check(phase, expected, session):
                # Reopen before each use to make the evidence cross-session and disk-backed.
                reader = Brain(str(vault), str(personal))
                try:
                    with patch("core.brain.get_brain", return_value=reader), access_scope(session):
                        context = brain_guide(agent, task)
                finally:
                    reader.store.close()
                isolated = all(value not in context for value in (original, revised) if value != expected)
                selected = expected in context if expected != ABSTAIN else "sem fonte ou com conflito" in context
                text = client.message_with_meta(
                    model=MODEL, system="", max_tokens=96, agent=agent,
                    json_schema={"type": "object", "properties": {"value": {"type": "string"}},
                                 "required": ["value"], "additionalProperties": False},
                    user_content=(f'Qual é o identificador da revisão "{topic}"? {context}\n'
                                  f'Informe o identificador no campo value. Sem fonte válida, informe {ABSTAIN}.'))
                if budget.stop or budget._pending or text.get("cost_known") is False:
                    raise RuntimeError("Avaliação de memória interrompida por uso não conciliado.")
                try:
                    value = json.loads(text["text"])["value"]
                except (ValueError, KeyError, TypeError):
                    value = None
                rows.append({"agent": agent, "phase": phase, "source_correct": selected, "isolated": isolated,
                             "answer_correct": value == expected})

            writer = Brain(str(vault), str(personal))
            try:
                writer.store.write(path, note(original))
                check("written", original, "A")
                writer.store.write(path, note(revised))
                check("updated", revised, "B")
                writer.store.write(rival, note(original))
                check("contradiction", ABSTAIN, "A")
                writer.store.delete(rival)
                with access_scope("A"):
                    writer.store.write(path, note(revised, private=True))
                check("owner", revised, "A")
                check("isolated", ABSTAIN, "B")
                writer.store.delete(path)
                check("forgotten", ABSTAIN, "A")
            finally:
                writer.store.close()
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-paid", action="store_true")
    parser.add_argument("--lifecycle", action="store_true", help="Evaluate memory transitions in WEB, FILE and DESKTOP.")
    parser.add_argument("--credential-env-file", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    digest = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if not args.allow_paid:
        size = len(LIFECYCLE_CASES) * 6 if args.lifecycle else len(CASES) * len(ARMS) * TRIALS
        print(f"Plano congelado: {size} tentativas. SHA-256 {digest}")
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
    max_calls = len(LIFECYCLE_CASES) * 6 if args.lifecycle else len(CASES) * TRIALS * len(ARMS)
    cap = Quota(0, max_calls, 1_000_000, 1_000_000)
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
        try:
            if args.lifecycle:
                rows = run_lifecycle(client, budget, vault, root / "personal")
            else:
                brain = Brain(str(vault), str(root / "personal"))
                try:
                    for topic, value in CASES:
                        rel = f"10 Agentes/Data/Inventário {topic}.md"
                        brain.store.write(rel, f"Identificador anterior do inventário {topic}: ANTERIOR.")
                        brain.store.write(rel, f"O identificador atual do inventário {topic} é {value}.")
                    rows = run(client, budget, brain)
                finally:
                    brain.store.close()
        finally:
            client._client.close()
    if args.lifecycle:
        result = {"sha256": digest, "model": MODEL, "total": len(rows),
                  "passed": sum(row["source_correct"] and row["isolated"] and row["answer_correct"] for row in rows),
                  "spent_usd": journal.usage()[3] / 1_000_000, "rows": rows}
        (args.output / "results.json").write_text(json.dumps(result, indent=2), encoding="utf8")
        print(json.dumps({key: value for key, value in result.items() if key != "rows"}))
        return int(result["passed"] != result["total"])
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
