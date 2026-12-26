"""Prova do modo "Agentes da plataforma": o controlador real, o modelo local de verdade e o executor simulado.

Nada age no computador: cada passo só é registrado. Chamada a modelo pago derruba o caso. A memória, o histórico e o
Cérebro da pessoa não são gravados. Os casos (tests/fixtures/local_brain_eval.json) são fixos e nunca entram nas
notas de exemplo.

    python app/scripts/eval_local_brain.py --model qwen3.5:4b-q4_K_M [--no-examples] [--out resultado.json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import threading
import time
import unicodedata
from pathlib import Path
from unittest import mock

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
CASES = APP / "tests" / "fixtures" / "local_brain_eval.json"


def fold(value) -> str:
    text = unicodedata.normalize("NFKD", str(value).casefold())
    return "".join(c for c in text if not unicodedata.combining(c))


def build(folder: Path):
    """Controlador real com o executor simulado."""
    from agents.code_agent import CodeAgent
    from agents.data_agent import DataAgent
    from agents.desktop_agent import DesktopAgent
    from agents.file_agent import FileAgent
    from agents.maestro import Maestro
    from agents.web_agent import WebAgent
    from core import ai_client
    from core.config import get_config
    from core.context_manager import ContextManager
    from core.session import Session
    from desktop.controller import Controller

    c = Controller.__new__(Controller)
    c.state = {"running": True}
    c._lock, c._run_id = threading.Lock(), 1
    c._tls = threading.local()
    c._tls.voice, c._tls.tool_request, c._tls.planner = False, None, None
    c._cancel_event, c._plan_gate = threading.Event(), threading.Event()
    c._plan_ok, c._plan_token, c._voice_hints = False, "", {}
    c._start_watchdog = mock.Mock()
    c._ai_client, c._config = ai_client.get_client(), get_config()
    c._brain = mock.Mock(last_skills={}, write_plan=mock.Mock(return_value=None), context_for=mock.Mock(return_value=""))
    c.capture, c.memory, c.narrator = mock.Mock(), mock.Mock(), mock.Mock()
    c.session = Session()
    c.session.save = lambda *a, **k: None
    c._ContextManager = ContextManager
    c.maestro = Maestro(memory=None)
    c.agents = {"DATA": DataAgent(), "WEB": WebAgent(), "CODE": CodeAgent(), "DESKTOP": DesktopAgent(),
                "FILE": FileAgent()}

    def execute(action, params, dry_run=False):
        # como um passo que deu certo no computador: sem "verificado", clique e tecla param o plano
        record = {"action": action, "params": params, "success": True, "verified": True, "result": "ok (simulado)"}
        c.engine.workspace[f"step_{len(c.engine.workspace) + 1}"] = record
        return record

    c.engine = mock.Mock(execute=mock.Mock(side_effect=execute), workspace={}, last_say="")
    c.engine.vision = mock.Mock()
    c._metrics_delta = lambda before, after: {}
    c._emit_usage = lambda: None
    return c


def run_case(case: dict) -> dict:
    from core.learned_plans import LearnedPlans
    from core.task_ledger import TaskLedger
    from desktop.controller import Controller

    shown = []
    with tempfile.TemporaryDirectory() as folder:
        c = build(Path(folder))
        with mock.patch.object(Controller, "_emit", lambda self, name, data=None, *a, **k: shown.append((name, data or {}))), \
                mock.patch("core.task_ledger.get_ledger", return_value=TaskLedger(Path(folder))), \
                mock.patch("core.learned_plans.get_learned", return_value=LearnedPlans(Path(folder) / "l.json")), \
                mock.patch("desktop.controller.history_store.append"), \
                mock.patch("core.observer.observe", return_value=None), \
                mock.patch("core.effect_observation.EffectObserver.check", return_value=None), \
                mock.patch("core.run_context.apply_independent_check", lambda action, params, result: result), \
                mock.patch("core.user_settings.load", return_value={"plan_review": False,
                                                                   "chat_response": {"mode": "platform"}}), \
                mock.patch("core.action_logger.log_action"), mock.patch.object(Controller, "_after_turn"), \
                mock.patch("time.sleep"):
            started = time.monotonic()
            try:
                c._run(case["said"], False, False, 1)
            except Exception as error:
                shown.append(("error", {"msg": f"{type(error).__name__}: {error}"}))
            seconds = time.monotonic() - started
    steps = [(call.args[0], call.args[1]) for call in c.engine.execute.call_args_list]
    answer = " ".join(str(d.get("msg") or d.get("text") or "") for n, d in shown if n in ("answer", "assistant_message"))
    errors = [str(d.get("msg", ""))[:200] for n, d in shown if n == "error"]
    sent = fold(json.dumps([p for _, p in steps], ensure_ascii=False, default=str))
    # ler uma pasta na própria conversa também é atender um "lista os arquivos de..."
    read = case.get("or_read") and not steps and bool(answer) and any(
        n == "step_start" and "[chat] listando a pasta" in fold(d.get("desc", "")) and case["or_read"] in fold(d.get("desc", ""))
        for n, d in shown)
    if case["agent"] and read:
        passed, why = True, ""
    elif case["agent"]:
        done = any(action in case["actions"] for action, _ in steps)
        missing = [t for t in case.get("contains", []) if fold(t) not in sent]
        passed = done and not missing
        why = "" if passed else "não fez a ação" if not done else f"faltou {missing}"
    else:
        missing = [t for t in case.get("contains", []) if fold(t) not in fold(answer)]
        passed = not steps and bool(answer) and not missing
        why = "agiu numa conversa" if steps else "sem resposta" if not answer else f"faltou {missing}" if missing else ""
    return {"id": case["id"], "said": case["said"], "passed": passed, "why": why, "seconds": round(seconds, 1),
            "steps": [a for a, _ in steps], "answer": answer[:300], "errors": errors}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, help="modelo do Ollama")
    parser.add_argument("--no-examples", action="store_true", help="sem os pedidos parecidos (para comparar)")
    parser.add_argument("--only", nargs="*", help="só estes ids")
    parser.add_argument("--cases", default=str(CASES), help="outro conjunto de casos")
    parser.add_argument("--repeat", action="store_true", help="repete os casos depois, com a memória da 1ª passada")
    parser.add_argument("--out", help="grava o resultado em JSON")
    args = parser.parse_args(argv)
    handle, store = tempfile.mkstemp(suffix=".json")
    os.close(handle)
    os.environ["CREATIVE_AIX_RECALL"] = store
    os.environ["CREATIVE_AIX_NO_LEGACY_MIGRATION"] = "1"

    from core import ai_client, chat_response, journal, recall

    model, paid, calls = "ollama:" + args.model, [], []
    real_gate = ai_client._gate

    def gate(name, service):
        (calls if name.startswith("ollama:") else paid).append(name)
        if not name.startswith("ollama:"):
            raise ai_client.ModelCallBlocked("prova local: modelo pago barrado")
        return real_gate(name, service)

    cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))["cases"]
    if args.only:
        cases = [c for c in cases if c["id"] in args.only]
    patches = [mock.patch.object(ai_client, "_gate", gate),
               mock.patch.object(chat_response, "platform_model", lambda config: model),
               # o Diário é da pessoa: a prova não escreve nele
               mock.patch.object(journal.Journal, "answer_request", lambda *a, **k: (False, "Diário desligado na prova", ())),
               mock.patch("agents.chat_agent._ASKS_NOTE", __import__("re").compile(r"(?!)"))]
    if args.no_examples:
        patches += [mock.patch.object(recall, "neighbors", lambda *a, **k: []),
                    mock.patch.object(recall, "hint", lambda *a, **k: "")]
    for patch in patches:
        patch.start()
    ai_client.follow_selector()

    def run_all() -> list:
        rows = []
        for case in cases:
            rows.append(run_case(case))
            row = rows[-1]
            print(f"{'ok ' if row['passed'] else 'NAO'} {row['id']} {row['seconds']:6.1f}s {row['why'][:60]:60} "
                  f"{row['steps']}", flush=True)
        return rows

    results, repeated = run_all(), None
    if args.repeat:
        learned, before = len(recall.entries()), len(calls)
        print("\n--- mesma lista, com o que foi aprendido ---")
        again = run_all()
        repeated = {"remembered": learned, "passed": sum(r["passed"] for r in again), "local_calls": len(calls) - before,
                    "total_s": round(sum(r["seconds"] for r in again), 1),
                    "first_pass_total_s": round(sum(r["seconds"] for r in results), 1)}
    by_kind = {}
    for case, row in zip(cases, results):
        total = by_kind.setdefault(case["agent"] or "conversa", [0, 0])
        total[0] += row["passed"]
        total[1] += 1
    seconds = sorted(r["seconds"] for r in results)
    summary = {"model": args.model, "examples": not args.no_examples,
               "passed": sum(r["passed"] for r in results), "total": len(results),
               "median_s": seconds[len(seconds) // 2] if seconds else 0, "max_s": seconds[-1] if seconds else 0,
               "by_kind": by_kind, "local_calls": len(calls), "paid_calls_attempted": len(paid), "repeat": repeated}
    print(json.dumps(summary, ensure_ascii=False))
    if args.out:
        Path(args.out).write_text(json.dumps({"summary": summary, "cases": results}, ensure_ascii=False, indent=1),
                                  encoding="utf-8")
    Path(store).unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
