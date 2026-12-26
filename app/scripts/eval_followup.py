"""Mede a resolução de continuação (core/followup.resolve) com o ajudante local, sem custo de API.

    python app/scripts/eval_followup.py                  # conjunto de desenvolvimento
    python app/scripts/eval_followup.py --split holdout  # reservado: não usar para ajustar o prompt
    python app/scripts/eval_followup.py --json
    python app/scripts/eval_followup.py --split blind3 --remote only       # PAGO: só o modelo principal
    python app/scripts/eval_followup.py --split blind3 --remote fallback   # PAGO: ajudante e, na dúvida, o principal

Cada caso monta uma conversa fictícia, roda o resolvedor de verdade (regras + modelo local) e confere tipo,
alvo e o que o pedido reescrito precisa conter. Caso resolvido só por regra não conta como mérito do modelo.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

FIXTURE = APP / "tests" / "fixtures" / "followup_ptbr.json"


def build_session(spec: dict):
    from core.session import Session
    session = Session()
    for row in spec.get("turns", []):
        turn = session.add_turn(row["said"], row["said"], "new", row.get("agents"), True,
                                row.get("summary", ""), row.get("content", ""))
        turn.reply = row.get("reply", "")
    for key, app in spec.get("apps", {}).items():
        session.remember_app(key, 1, app["title"], app.get("last_text", ""))
    if web := spec.get("web"):
        session.remember_web(1, web["url"], web["title"], web["visible"])
    if code := spec.get("code"):
        session.remember_code(code["folder"], code["files"])
    if folder := spec.get("folder"):
        session.remember_folder(folder)
    return session


def judge(case: dict, got: dict) -> list[str]:
    """Motivos de erro; lista vazia = certo."""
    wrong = []
    if got["kind"] != case["kind"] and not (case["kind"] == "chat" and got["kind"] == "question"):
        wrong.append(f"tipo {got['kind']}")           # o resolvedor devolve conversa como "question"
    if "target" in case and case["kind"] not in ("question", "chat") and got.get("target") != case["target"]:  # quem só responde não age em alvo
        wrong.append(f"alvo {got.get('target')}")
    for needle in case.get("contains", []):
        if needle.casefold() not in str(got.get("task", "")).casefold():
            wrong.append(f"pedido sem '{needle}'")
    delegated = got.get("via") == "chat" and not got.get("answer")    # quem responde é o agente de conversa
    for needle in [] if delegated else case.get("answer_contains", []):
        if needle.casefold() not in str(got.get("answer", "")).casefold():
            wrong.append(f"resposta sem '{needle}'")
    return wrong


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", choices=("cases", "holdout", "fresh", "blind", "blind2", "blind3"), default="cases")
    parser.add_argument("--remote", choices=("off", "only", "fallback"), default="off",
                        help="off: nenhuma chamada paga (abstenção conta como 'iria ao modelo')")
    parser.add_argument("--max-usd", type=float, default=0.40, help="teto das chamadas pagas desta execução")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))

    with tempfile.TemporaryDirectory() as tmp:
        os.environ.setdefault("CREATIVE_AIX_ACTIONS_LOG", str(Path(tmp) / "actions.jsonl"))
        from core import followup, local_helper, session as session_module
        session_module._alive = lambda hwnd: True                    # janelas fictícias
        paid = None
        if args.remote != "off":
            from dotenv import load_dotenv
            for env in (APP.parent / ".env", APP / ".env", Path(os.environ.get("APPDATA") or Path.home()) / "Creative AIx" / ".env"):
                load_dotenv(env)
            from core.ai_client import get_client
            paid, real_llm = get_client(), followup._default_llm
        helper = local_helper.LocalHelper(config={"local_helper.enabled": args.remote != "only",
                                                  "local_helper.roles": ["continuacao"],
                                                  "local_helper.timeout_s": 60})
        if args.remote != "only" and not helper.digest():
            print(f"Modelo {local_helper.MODEL} não está no Ollama deste computador; nada foi medido.")
            return 2
        local_helper._shared = helper
        rows = []
        for case in data[args.split]:
            asked = []

            def remote(system, user):                              # sem --remote, nunca chama API paga
                asked.append("remoto")
                if paid is not None:
                    if paid.metrics["total_cost_usd"] >= args.max_usd:
                        raise SystemExit("teto de gasto atingido")
                    return real_llm(system, user)
                return json.dumps({"kind": "question", "answer": "(iria ao modelo remoto)"}, ensure_ascii=False)

            followup._default_llm = remote
            before, spent = helper.stats["calls"], paid.metrics["total_cost_usd"] if paid else 0.0
            session = build_session(data["sessions"][case["session"]])
            started = time.monotonic()
            got = followup.resolve(case["said"], session, chat_enabled=True)
            seconds = time.monotonic() - started
            wrong = judge(case, got)
            rows.append({"id": case["id"], "said": case["said"], "ok": not wrong, "wrong": wrong,
                         "model": helper.stats["calls"] > before or bool(asked), "abstained": bool(asked),
                         "seconds": round(seconds, 2), "via": got.get("via"),
                         "cost_usd": round((paid.metrics["total_cost_usd"] - spent) if paid else 0.0, 6),
                         "got": {key: got.get(key) for key in ("kind", "target", "task", "answer", "question")}})

    asked = [row for row in rows if row["model"]]
    local = [row for row in asked if not row["abstained"]]           # decididos pelo ajudante, sem modelo principal
    times = sorted(row["seconds"] for row in asked)
    summary = {
        "remote": args.remote, "correct": sum(row["ok"] for row in rows), "cost_usd": round(sum(r["cost_usd"] for r in rows), 4),
        "model": local_helper.MODEL, "digest": helper.digest()[:12], "split": args.split, "cases": len(rows),
        "by_rule": len(rows) - len(asked), "by_rule_ok": sum(row["ok"] for row in rows if not row["model"]),
        "asked_model": len(asked), "local_decided": len(local), "local_decided_ok": sum(row["ok"] for row in local),
        "abstained_to_main": len(asked) - len(local),
        "median_s": statistics.median(times) if times else 0, "max_s": times[-1] if times else 0,
        "helper": helper.stats,
    }
    if args.json:
        print(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=1))
    else:
        for row in rows:
            if not row["ok"] and (args.remote != "off" or not row["abstained"]):
                print(f"ERRO {row['id']} [{'modelo' if row['model'] else 'regra'}] {row['said']!r}: "
                      f"{'; '.join(row['wrong'])} -> {row['got']['task'] or row['got']['answer']!r}")
        print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
