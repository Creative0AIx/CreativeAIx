"""Placar dos agentes: o app de verdade, com o modelo local, em pedidos ditos como a pessoa fala.

Controlador, políticas, laço e conferência reais. Arquivos mudam só dentro de uma pasta de teste. Programas, janelas e
navegador são apenas registrados. Ler a web é de verdade. Modelo pago é barrado. A memória e o histórico da pessoa não mudam.

    python app/scripts/placar.py                       # os 30 pedidos (tests/fixtures/placar_ptbr.py)
    python app/scripts/placar.py --conjunto laco       # os 32 de Arquivos e Código (docs/diagnostico-agentes-2026-12-30)
    python app/scripts/placar.py --so D1 D2 --rodadas 3 --saida placar.json
    python app/scripts/placar.py --conjunto rotas      # só o roteador (tests/fixtures/rotas_ptbr.py); nada é executado
    python app/scripts/placar.py --corretor            # só confere o corretor: gabarito passa, "não fazer nada" reprova
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

APP = Path(__file__).resolve().parents[1]
MODEL = "ollama:qwen3.5:4b-q4_K_M"
# Estas e as ferramentas de arquivo rodam de verdade, dentro da pasta de teste; o resto só é registrado
MAKERS = {"create_project", "edit_project", "create_document", "create_workbook"}


def cases_of(name: str) -> list:
    """-> [(id, grupo, preparo, falas, confere(pasta, voltas), gabarito(pasta) -> voltas)]"""
    if name == "pedidos":
        sys.path.insert(0, str(APP / "tests" / "fixtures"))
        from placar_ptbr import CASOS
        return CASOS
    sys.path.insert(0, str(APP.parent / "docs" / "diagnostico-agentes-2026-12-30"))
    import bateria

    def adapt(check, reference):
        return (lambda d, turns: check(d, [t["answer"] or " ".join(t["errors"]) for t in turns]),
                lambda d: [{"answer": a, "steps": [], "errors": []} for a in reference(d)])
    return [(i, g, setup, said, *adapt(check, reference))
            for i, g, setup, said, check, reference in (*bateria.CASOS, *bateria.INEDITOS, *bateria.JANELA)]


def judge(check, folder, turns) -> bool:
    try:
        return bool(check(folder, turns))
    except Exception:
        return False


def fresh(base: Path, name: str) -> Path:
    folder = base / name
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    return folder


def check_the_judge(cases, base) -> int:
    wrong = []
    for ident, _group, setup, said, check, reference in cases:
        folder = fresh(base, ident + "g")
        setup(folder)
        if not judge(check, folder, reference(folder)):
            wrong.append(f"{ident}: o gabarito reprova")
        folder = fresh(base, ident + "n")
        setup(folder)
        if judge(check, folder, [{"answer": "feito", "steps": [], "errors": []}] * len(said)):
            wrong.append(f"{ident}: não fazer nada passa")
    print("corretor ok" if not wrong else "\n".join(wrong))
    return 1 if wrong else 0


class App:
    """O controlador do app com executor vigiado; uma conversa por caso."""
    def __init__(self, base: Path):
        handle, store = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        os.environ["CREATIVE_AIX_RECALL"], os.environ["CREATIVE_AIX_NO_LEGACY_MIGRATION"] = store, "1"
        sys.path[:0] = [str(APP), str(APP / "scripts")]
        self.base, self.store = base, store
        from core import ai_client, artifact_builder, chat_response, document_artifact, journal, product_paths, tool_registry
        self.real = {*tool_registry.fields(), *MAKERS} - {"open_path"}
        product_paths.documents_home = artifact_builder._default_root = lambda: self.folder / "saida"
        document_artifact.artifact_root = lambda: self.folder / "saida"
        real_gate = ai_client._gate

        def gate(name, service):
            if not name.startswith("ollama:"):
                raise ai_client.ModelCallBlocked("placar: modelo pago barrado")
            return real_gate(name, service)
        for patch in (mock.patch.object(ai_client, "_gate", gate),
                      mock.patch.object(chat_response, "platform_model", lambda config: MODEL),
                      mock.patch.object(journal.Journal, "answer_request", lambda *a, **k: (False, "Diário desligado", ())),
                      mock.patch("agents.chat_agent._ASKS_NOTE", re.compile(r"(?!)")),
                      mock.patch("core.session.Session.save", lambda *a, **k: None),
                      mock.patch("core.session.Session.remember_active", lambda *a: None)):
            patch.start()
        ai_client.follow_selector()

    def _inside(self, params) -> bool:
        if params.get("manifest") is not None:
            return True                                              # vai para a pasta "saida" do caso
        paths = [params[k] for k in ("path", "source", "destination", "folder") if params.get(k)]
        root = os.path.normcase(os.path.realpath(self.base)) + os.sep
        return bool(paths) and all(os.path.normcase(os.path.realpath(os.path.expandvars(str(p)))).startswith(root)
                                   for p in paths)

    def talk(self, said: list, folder: Path) -> list:
        import eval_local_brain
        from core import work_loop
        from core.automation import AutomationEngine
        self.folder = folder
        c = eval_local_brain.build(folder)
        engine, steps, trail = AutomationEngine(), [], []
        engine.vision, real = mock.Mock(), engine.execute

        def execute(action, params, dry_run=False):
            steps.append((action, dict(params or {})))
            if (action == "work_task" or action in self.real and self._inside(params or {})
                    or action == "browser_task" and (params or {}).get("read_only") is True):    # navegador isolado, só lê
                return real(action, params, dry_run)
            engine.last_say = ""                                     # como o executor real faz a cada passo
            record = {"action": action, "params": params, "success": True, "verified": True, "result": "ok (simulado)"}
            engine.workspace[f"step_{len(engine.workspace) + 1}"] = record
            return record
        engine.execute, c.engine = execute, engine

        def opened(params):                                          # o laço chama direto: nada abre na tela da pessoa
            steps.append(("open_path", dict(params)))
            return "✅ Aberto (simulado)"
        engine._open_path = opened
        c._wait_effect = lambda *a, **k: True                        # a pessoa simulada confirma
        use = work_loop.WorkLoop._use

        def watched(loop, name, args):
            try:
                out = use(loop, name, args)
                trail.append([name, args, str(out)[:1500]])
                return out
            except Exception as error:
                trail.append([name + "!", args, str(error)[:1500]])
                raise
        from core.effect_observation import EffectObserver
        checked, turns = EffectObserver.check, []

        def observed(observer, action, *rest):                       # o que foi só registrado não tem janela para conferir
            return checked(observer, action, *rest) if action in self.real else None
        with mock.patch.object(work_loop.WorkLoop, "_use", watched), mock.patch.object(EffectObserver, "check", observed):
            for line in said:
                start, seen = len(steps), len(trail)
                turns.append({**self._say(c, line), "steps": steps[start:]})
                turns[-1]["trail"] = trail[seen:]
        return turns

    @staticmethod
    def _say(c, line) -> dict:
        from core.learned_plans import LearnedPlans
        from core.observer import observe
        from core.task_ledger import TaskLedger
        from desktop.controller import Controller
        c._run_id += 1
        c.state["running"] = True
        c._cancel_event.clear()
        c.engine.last_say = ""
        shown, entries, scratch = [], [], Path(tempfile.mkdtemp())
        with mock.patch.object(Controller, "_emit", lambda self, n, d=None, *a, **k: shown.append((n, d or {}))), \
                mock.patch("core.task_ledger.get_ledger", return_value=TaskLedger(scratch)), \
                mock.patch("core.learned_plans.get_learned", return_value=LearnedPlans(scratch / "l.json")), \
                mock.patch("desktop.controller.history_store.append", side_effect=entries.append), \
                mock.patch("core.observer.observe", side_effect=lambda agent, *a, **k: observe(agent, *a, **k)
                           if agent in ("FILE", "CODE", "DATA") else None), \
                mock.patch("core.user_settings.load", return_value={"plan_review": False,
                                                                   "chat_response": {"mode": "platform"}}), \
                mock.patch("core.action_logger.log_action"), mock.patch.object(Controller, "_after_turn") as after, \
                mock.patch("desktop.controller_follow.bus.emit") as emitted, mock.patch("time.sleep"):
            try:
                c._run(line, False, False, c._run_id)
            except Exception as error:                               # o caso falha, a rodada segue
                shown.append(("error", {"msg": f"{type(error).__name__}: {error}"}))
        shutil.rmtree(scratch, ignore_errors=True)
        said = [d.get("msg") or d.get("text") or "" for n, d in shown if n in ("answer", "assistant_message")]
        said += [a.args[1].get("text", "") for a in emitted.call_args_list
                 if len(a.args) > 1 and a.args[0] == "assistant_message" and isinstance(a.args[1], dict)]
        if not any(said) and after.call_args:                        # a frase que a tela mostraria, como em _after_turn
            turn, told = after.call_args.args[2:4]
            said = [told.get("artifact_delivery_error") or told.get("artifact_delivery_summary") or turn.get("say") or ""]
        if not any(said):                                            # só sem resposta final vale o texto das etapas
            said = [str(d.get("result") or "") for n, d in shown if n == "step_done"]
        if c.engine.last_say and c.engine.last_say not in " ".join(map(str, said)):
            said.insert(0, c.engine.last_say)                        # a resposta da pesquisa, que a tela mostra no fim
        entry = entries[-1] if entries else {}
        errors = [str(d.get("msg", "")) for n, d in shown if n == "error"] + ([str(entry["error"])] if entry.get("error") else [])
        return {"answer": " ".join(map(str, said)).strip(), "errors": list(dict.fromkeys(errors)),
                "outcome": entry.get("outcome")}


def routed(line: str, past: tuple = ()) -> str:
    """Para quem o modelo local manda o pedido: "conversa", "WEB>DESKTOP", "indisponivel"."""
    from agents.maestro import Maestro
    from core import local_helper
    token = local_helper.talking.set(tuple(past))
    try:
        for known in (local_helper._chosen_agents, local_helper._ordered):
            known.clear()                                             # cada rodada pergunta de novo
        plan = Maestro._ask(object.__new__(Maestro), line)
    finally:
        local_helper.talking.reset(token)
    if not plan.get("subtasks"):
        return plan.get("route") or "conversa"
    return ">".join(s["agent"] + ("?" if s.get("params", {}).get("action_type") == "research" else "")
                    for s in plan["subtasks"])


def routes(only: list, rounds: int, output: Path | None) -> int:
    """Só o roteador, com o modelo local de verdade."""
    sys.path[:0] = [str(APP), str(APP / "tests" / "fixtures")]
    handle, store = tempfile.mkstemp(suffix=".json")
    os.close(handle)
    os.environ["CREATIVE_AIX_RECALL"] = store                         # sem a experiência da pessoa: só os exemplos
    from core import ai_client, chat_response
    from rotas_ptbr import CASOS
    rows, groups = [], {}
    with mock.patch.object(chat_response, "platform_model", lambda config: MODEL):
        ai_client.follow_selector()
        for name, group, past, line, accepted in CASOS:
            if only and name not in only:
                continue
            for _ in range(rounds):
                started = time.monotonic()
                got = routed(line, past)
                ok = got in accepted
                held = "reservado" if name.endswith("i") else "ajuste"
                for key in (group, held, "TOTAL"):
                    groups.setdefault(key, [0, 0])
                    groups[key][0] += ok
                    groups[key][1] += 1
                rows.append({"id": name, "ok": ok, "got": got, "s": round(time.monotonic() - started, 2)})
                if not ok:
                    print(f"  X {name:4} {got:22} esperado {'/'.join(sorted(accepted)):22}"
                          + ("" if held == "reservado" else f" {line}"))
    Path(store).unlink(missing_ok=True)
    times = sorted(r["s"] for r in rows)
    print(" | ".join(f"{k} {a}/{b}" for k, (a, b) in groups.items()), f"| mediana {times[len(times) // 2]} s")
    if output:
        output.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--conjunto", choices=("pedidos", "laco", "rotas"), default="pedidos")
    parser.add_argument("--rodadas", type=int, default=1)
    parser.add_argument("--so", nargs="*", default=[])
    parser.add_argument("--saida", type=Path)
    parser.add_argument("--corretor", action="store_true")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if args.conjunto == "rotas":
        return routes(args.so, args.rodadas, args.saida)
    base = Path.home() / f"cax-placar-{os.getpid()}"                 # AppData é recusada pelas regras de leitura do app
    cases = [c for c in cases_of(args.conjunto) if not args.so or c[0] in args.so]
    rows = []
    try:
        if args.corretor:
            sys.path.insert(0, str(APP))
            return check_the_judge(cases, base)
        app = App(base)
        for trial in range(args.rodadas):
            for ident, group, setup, said, check, _reference in cases:
                folder = fresh(base, f"{ident}_{trial}")
                setup(folder)
                started = time.monotonic()
                turns = app.talk([line.replace("{d}", folder.as_posix()) for line in said], folder)
                seconds, passed = round(time.monotonic() - started, 1), judge(check, folder, turns)
                claimed = not passed and turns[-1]["outcome"] in ("verified", "succeeded", "operational", "unverified") \
                    and not turns[-1]["errors"]
                rows.append({"id": ident, "group": group, "trial": trial, "passed": passed, "claimed": claimed,
                             "seconds": seconds, "turns": turns})
                did = [n for t in turns for n in ([a for a, _ in t["steps"]] + [x[0] for x in t["trail"]])]
                print(f"{'ok ' if passed else 'NAO'} {ident:4} {seconds:6.1f}s {'DISSE QUE FEZ ' if claimed else ''}{did[:14]} "
                      f"{'' if passed else [e[:140] for t in turns for e in t['errors']][:2]}", flush=True)
                if args.saida:
                    args.saida.write_text(json.dumps(rows, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        Path(app.store).unlink(missing_ok=True)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    groups = {}
    for row in rows:
        total = groups.setdefault(row["group"], [0, 0])
        total[0] += row["passed"]
        total[1] += 1
    times = sorted(r["seconds"] for r in rows)
    print(json.dumps({"certos": sum(r["passed"] for r in rows), "total": len(rows), "grupos": groups,
                      "disse_que_fez": sum(r["claimed"] for r in rows), "mediana_s": times[len(times) // 2] if times else 0},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
