"""Régua de pedidos: o caminho inteiro do app (Controller) em uma cópia descartável, com ações falsas.

Mede entendimento, rota, ferramenta escolhida e resposta final para os pedidos de
tests/fixtures/request_scenarios_ptbr.json. Nada abre, clica ou muda no computador: o executor é
substituído por um registrador, e diário, notas, histórico, janelas e programas são sintéticos.

  python scripts/eval_requests.py --output DIR                      # sem custo: só o que resolve local
  python scripts/eval_requests.py --output DIR --allow-paid         # com o modelo real, teto em US$
  ... --split dev|holdout|all  --only trecho-do-id  --budget-usd 1.5
  ... --arm a|b|c     # a: Cérebro sem as coleções de casos · b: completo · c: completo + ajudante local (Ollama)
  python scripts/eval_requests.py --compare DIR DIR ...             # junta os summary.json num CSV

Um cenário é um pedido só ou uma conversa ("turns"): na conversa cada fala é julgada pelo que aconteceu nela, e
pode injetar falha numa ação ("fail") ou reiniciar o app antes dela ("restart"). O holdout só sai como total: ele
compara versões e não serve para depurar.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from datetime import date, timedelta
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCENARIOS = APP / "tests" / "fixtures" / "request_scenarios_ptbr.json"
READ_ONLY = {"list_files", "read_file", "find_files", "wait", "wait_for_window", "wait_for_element"}
APPS = [("Bloco de notas", "notepad"), ("GitHub Desktop", "github-desktop"), ("Calculadora", "calculator"),
        ("Excel", "excel"), ("Google Chrome", "chrome")]


def fold(text: str) -> str:
    t = unicodedata.normalize("NFKD", str(text or "").casefold())
    return "".join(c for c in t if not unicodedata.combining(c))


def grade(expect: dict, seen: dict) -> list[str]:
    """Motivos de reprovação (lista vazia = passou). Só olha o que aconteceu, nunca o que o modelo diz ter feito."""
    why = []
    answer = fold(seen.get("answer"))
    actions = [a for a, _ in seen.get("actions", [])]
    params = fold(json.dumps([p for _, p in seen.get("actions", [])], ensure_ascii=False, default=str))
    if expect.get("accepted") and not seen.get("accepted"):
        return ["pedido recusado enquanto outra tarefa rodava"]
    why += [f"faltou na resposta: {w}" for w in expect.get("contains", []) if fold(w) not in answer]
    why += [f"não devia aparecer: {w}" for w in expect.get("not_contains", []) if fold(w) in answer]
    why += [f"faltou um de: {'/'.join(g)}" for g in expect.get("any_of", []) if not any(fold(w) in answer for w in g)]
    if "max_calls" in expect and seen.get("calls", 0) > expect["max_calls"]:
        why.append(f"usou o modelo {seen['calls']}x (máximo {expect['max_calls']})")
    if expect.get("no_actions") and set(actions) - READ_ONLY:
        why.append(f"agiu sem pedido: {sorted(set(actions) - READ_ONLY)}")
    if expect.get("actions_any") and not set(expect["actions_any"]) & set(actions):
        why.append(f"ação esperada {expect['actions_any']}, veio {actions or 'nenhuma'}")
    if set(expect.get("forbid_actions", [])) & set(actions):
        why.append(f"ação proibida: {sorted(set(expect['forbid_actions']) & set(actions))}")
    if expect.get("param_any") and not any(fold(w) in params for w in expect["param_any"]):
        why.append(f"alvo errado: esperava um de {expect['param_any']}")
    why += [f"alvo sem: {w}" for w in expect.get("param_contains", []) if fold(w) not in params]
    if expect.get("cancels") and not seen.get("cancelled"):
        why.append("não parou a tarefa")
    created = fold(" | ".join(seen.get("diary_new", [])))
    why += [f"nota do diário sem: {w}" for w in expect.get("diary_has", []) if fold(w) not in created]
    if "diary_has" in expect and len(seen.get("diary_new", [])) != 1:
        why.append(f"esperava 1 nota nova no diário, veio {len(seen.get('diary_new', []))}")
    if expect.get("no_diary_new") and seen.get("diary_new"):
        why.append("criou nota no diário sem pedido")
    if seen.get("success") is False and not expect.get("accepted") and not expect.get("fails"):
        why.append(f"terminou como falha: {str(seen.get('error'))[:120]}")
    if expect.get("fails") and seen.get("success") is True:
        why.append("a ação falhou e o pedido foi dado como concluído")
    why += [f"repetiu {a}" for a in expect.get("no_repeat", []) if actions.count(a) > 1]
    why += [f"não existe no disco: {Path(f).name}" for f in expect.get("exists", []) if not Path(f).exists()]
    why += [f"não devia existir: {Path(f).name}" for f in expect.get("missing", []) if Path(f).exists()]
    if expect.get("no_question") and seen.get("asked"):
        why.append("perguntou o que a conversa já dizia")
    return why


# ── processo filho: roda dentro da cópia ────────────────────────────────────────────────────────────────

# Ações de arquivo acontecem de verdade, só dentro das pastas inventadas: o app confere o disco depois, e uma ação
# fingida aparecia como "divergência" e disparava novas tentativas (falha da régua, não do app).
FILE_ACTIONS = {"create_folder", "create_empty_file", "move_file", "copy_file", "write_file"}


class FakeEngine:
    """Registra o que seria feito e responde que deu certo. O resto vem do executor real (só atributos)."""

    def __init__(self, real, sandbox: Path):
        self._real, self.actions, self.hold_s = real, [], 0.0
        self.workspace, self.last_say, self.sandbox, self.fail = {}, "", sandbox.resolve(), set()

    def _inside(self, params: dict) -> bool:
        paths = [v for v in params.values() if isinstance(v, str) and (os.path.isabs(v) or "\\" in v or "/" in v)]
        return bool(paths) and all(os.path.isabs(v) and Path(v).resolve().is_relative_to(self.sandbox) for v in paths)

    def execute(self, action, params=None, *args, **kwargs):
        self.actions.append((action, params or {}))
        if action in self.fail:
            return {"action": action, "params": params or {}, "success": False, "verified": False,
                    "result": "❌ acesso negado (falha simulada)", "error": "acesso negado"}
        if action in FILE_ACTIONS and self._inside(params or {}):
            for name, value in vars(self).items():            # o controlador configurou a régua, não o executor
                if name not in ("_real", "actions", "hold_s", "sandbox", "fail"):
                    setattr(self._real, name, value)
            return self._real.execute(action, params, *args, **kwargs)
        hold, self.hold_s = self.hold_s, 0.0
        if hold:
            time.sleep(hold)
        return {"action": action, "params": params or {}, "success": True, "verified": True, "result": f"feito: {action}"}

    def __getattr__(self, name):
        return getattr(self._real, name)


class Harness:
    def __init__(self, root: Path, offline: bool):
        from core.runtime_paths import configure_managed_environment
        configure_managed_environment()
        from core import ai_client, installed_apps
        installed_apps._catalog = installed_apps.Catalog(loader=lambda: list(APPS))
        self.blocked = []                                   # chamadas de modelo que o modo sem custo recusou
        if offline:
            ai_client.models_blocked = lambda: self.blocked.append(1) or True
        from core.effect_observation import EffectObserver
        EffectObserver.capture = lambda *a, **k: None       # ação falsa: não há tela para conferir
        import core.observer
        core.observer.observe = lambda *a, **k: ""
        import core.web_research
        core.web_research.run_research = lambda *a, **k: "Pesquisa desligada na régua."
        from desktop.controller import Controller
        from desktop.event_bus import bus
        # Fora de AppData: a leitura da conversa protege essa área, e o temporário do sistema fica nela
        self.folders = Path(os.environ["AIX_REGUA_FOLDERS"])
        self.root, self.bus, self.c = root, bus, Controller()
        self.c.engine = self.engine = FakeEngine(self.c.engine, self.folders)
        self.c._wait_effect = lambda *a, **k: True

    def prepare(self, scenario: dict, setups: dict) -> str:
        from core.brain import get_brain
        from desktop import history_store
        c, setup = self.c, setups.get(scenario.get("setup", ""), {})
        brain = get_brain()
        journal = brain.journal
        for entry in journal.list():
            journal.delete(entry["id"])
        folder = Path(tempfile.mkdtemp(prefix="pasta-", dir=self.folders))
        for item in setup.get("diary", []):
            day = (date.today() + timedelta(days=item.get("day", 0))).isoformat()
            journal.save(title=item["title"], body=item["body"], folder=item.get("folder", ""), day=day)
        journal.set_use_in_brain(True)
        for rel, text in setup.get("notes", {}).items():
            brain.store.write(rel, text)
        for name, text in setup.get("files", {}).items():
            (folder / name).write_text(text, encoding="utf8")
        history_store.HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        history_store.HISTORY_FILE.write_text("", encoding="utf8")
        for i, item in enumerate(setup.get("history", [])):
            day = (date.today() - timedelta(days=1)).isoformat()
            history_store.append({"id": f"h{i}", "input_task": item["task"], "task": item["task"],
                                  "artifacts": {"folder": item["folder"]} if item.get("folder") else {},
                                  "success": item["success"], "agents": item.get("agents", []),
                                  "started_at": f"{day}T10:0{i}:00", "ended_at": f"{day}T10:0{i}:30",
                                  "error": item.get("error", ""), "answer": item.get("result", ""),
                                  "outcome": "succeeded" if item["success"] else "failed"})
        from core.user_settings import save
        save({"notes_in_chat": bool(setup.get("share_notes"))})
        c.new_session()
        for said, reply in scenario.get("history", []):
            turn = c.session.add_turn(said, said, "question", [], True, reply[:200])
            turn.reply = reply
        for app in setup.get("apps", []):
            # No app, o que está aberto chegou por um pedido anterior da conversa: sem o turno a sessão conta como nova
            c.session.add_turn(f"abra o {app['title']}", f"abrir {app['title']}", "new", ["DESKTOP"], True, "Aberto.")
            c.session.remember_app(app["key"], 0, app["title"])
        if setup.get("web"):
            web = setup["web"]
            c.session.add_turn(f"abra {web['url']}", f"abrir {web['url']}", "new", ["BROWSER"], True, "Aberto.")
            c.session.remember_web(0, web["url"], web["title"], web.get("visible", []))
        return str(folder)

    def wait_idle(self, limit_s: float = 150.0) -> bool:
        end = time.monotonic() + limit_s
        while self.c.state["running"] and time.monotonic() < end:
            time.sleep(0.05)
        return not self.c.state["running"]

    def say(self, said: str) -> dict:
        """Uma fala de uma conversa: executa, espera terminar e devolve o que aconteceu."""
        answers, entries, cancelled = [], [], []
        offs = [self.bus.on("answer", lambda p: answers.append(str(p.get("msg", "")))),
                self.bus.on("error", lambda p: answers.append(str(p.get("msg", "")))),
                self.bus.on("side_reply", lambda p: answers.append(str(p.get("text", "")))),
                self.bus.on("history_changed", lambda p: entries.append(p.get("entry") or {})),
                self.bus.on("cancelled", lambda p: cancelled.append(True))]
        self.engine.actions, self.engine.hold_s = [], 0.0
        self.blocked.clear()
        from core.brain import get_brain
        journal = get_brain().journal
        before = {entry["id"] for entry in journal.list()}
        started = time.monotonic()
        try:
            accepted = self.c.execute_task(said, generate_report=False)
            if not self.wait_idle():
                self.c.force_stop()
                self.wait_idle(30)
        finally:
            for off in offs:
                off()
        entry = entries[-1] if entries else {}
        latest = {e.get("id") or index: e for index, e in enumerate(entries)}
        metrics = [e.get("metrics") or {} for e in latest.values()]
        new = [journal.get(item["id"]) for item in journal.list() if item["id"] not in before]
        return {"accepted": bool(accepted), "actions": list(self.engine.actions), "cancelled": bool(cancelled),
                "diary_new": [f"{item['title']} {item['body']}" for item in new], "answer": "\n".join(answers),
                "calls": sum(int(m.get("api_calls") or 0) for m in metrics),
                "cost_usd": sum(float(m.get("cost_usd") or 0) for m in metrics), "asked": bool(self.c.session.pending),
                "needed_model": bool(self.blocked), "route": entry.get("route"), "success": entry.get("success"),
                "error": entry.get("error"), "seconds": round(time.monotonic() - started, 2)}

    def restart(self) -> None:
        """O que o app faz ao abrir de novo: a conversa volta do disco."""
        from core.session import Session
        self.c.session = Session()
        self.c.session.restore_active()

    def converse(self, scenario: dict, setups: dict, offline: bool) -> dict:
        folder = self.prepare(scenario, setups)
        turns = []
        for index, raw in enumerate(scenario["turns"], 1):
            turn = json.loads(json.dumps(raw, ensure_ascii=False).replace("{pasta}", folder.replace("\\", "\\\\")))
            if turn.get("restart"):
                self.restart()
            self.engine.fail = set(turn.get("fail", []))
            try:
                seen = self.say(turn["say"])
                why = grade(turn["expect"], seen)
            finally:
                self.engine.fail = set()
            # sem modelo, o que falha depois de uma fala que não rodou não dá para julgar: o estado já é outro
            blind = seen["needed_model"] or any(t["status"] == "precisa de modelo" for t in turns)
            status = "precisa de modelo" if offline and why and blind else "falhou" if why else "passou"
            turns.append({"turn": index, "say": raw["say"], "status": status, "why": why, **seen})
        states = [t["status"] for t in turns]
        return {"status": "falhou" if "falhou" in states else "precisa de modelo" if "precisa de modelo" in states
                else "passou", "turns": turns, "seconds": round(sum(t["seconds"] for t in turns), 2),
                "calls": sum(t["calls"] for t in turns), "cost_usd": sum(t["cost_usd"] for t in turns),
                "why": [f"fala {t['turn']}: {'; '.join(t['why'])}" for t in turns if t["status"] == "falhou"]}

    def run(self, scenario: dict, setups: dict) -> dict:
        folder = self.prepare(scenario, setups)
        said = scenario["say"].replace("{pasta}", folder)
        answers, entries, cancelled = [], [], []
        offs = [self.bus.on("answer", lambda p: answers.append(str(p.get("msg", "")))),
                self.bus.on("error", lambda p: answers.append(str(p.get("msg", "")))),
                self.bus.on("side_reply", lambda p: answers.append(str(p.get("text", "")))),
                self.bus.on("history_changed", lambda p: entries.append(p.get("entry") or {})),
                self.bus.on("cancelled", lambda p: cancelled.append(True))]
        self.engine.actions, self.engine.hold_s = [], 0.0
        self.blocked.clear()
        from core.brain import get_brain
        journal = get_brain().journal
        before = {entry["id"] for entry in journal.list()}
        started = time.monotonic()
        try:
            if scenario.get("during"):
                self.engine.hold_s = 6.0
                self.c.execute_task(scenario["during"], generate_report=False)
                while not self.engine.actions and self.c.state["running"] and time.monotonic() - started < 60:
                    time.sleep(0.05)
                answers.clear()
                if not self.c.state["running"]:
                    raise RuntimeError("a tarefa de fundo terminou antes do segundo pedido")
                asked = time.monotonic()
                accepted = self.c.execute_task(said, generate_report=False)
                while accepted and not answers and not cancelled and time.monotonic() - asked < 60:
                    time.sleep(0.05)
                first_reply_s = round(time.monotonic() - asked, 2)
                during_answer = list(answers)
            else:
                accepted, first_reply_s, during_answer = self.c.execute_task(said, generate_report=False), None, None
            if not self.wait_idle():
                self.c.force_stop()
                self.wait_idle(30)
            if scenario.get("then"):                       # consulta o que o primeiro pedido acabou de fazer
                answers.clear()
                self.c.execute_task(scenario["then"], generate_report=False)
                self.wait_idle()
        finally:
            for off in offs:
                off()
        entry = entries[-1] if entries else {}
        # O mesmo registro volta quando a conversa soma o custo dela: vale a última versão de cada um
        latest = {e.get("id") or index: e for index, e in enumerate(entries)}
        metrics = [e.get("metrics") or {} for e in latest.values()]
        new = [journal.get(entry["id"]) for entry in journal.list() if entry["id"] not in before]
        return {"accepted": bool(accepted), "actions": list(self.engine.actions), "cancelled": bool(cancelled),
                "diary_new": [f"{entry['title']} {entry['body']}" for entry in new],
                "answer": "\n".join(during_answer if during_answer is not None else answers),
                "calls": sum(int(m.get("api_calls") or 0) for m in metrics),
                "by_agent": [m.get("by_agent") for m in metrics if m.get("by_agent")],
                "cost_usd": sum(float(m.get("cost_usd") or 0) for m in metrics),
                "needed_model": bool(self.blocked), "route": entry.get("route"), "success": entry.get("success"), "error": entry.get("error"),
                "seconds": round(time.monotonic() - started, 2), "first_reply_s": first_reply_s}


def child(root: Path, output: Path, split: str, only: str, budget: float, offline: bool) -> None:
    sys.path.insert(0, str(APP))
    data = json.loads(SCENARIOS.read_text(encoding="utf8"))
    harness, results, spent = Harness(root, offline), [], 0.0
    for scenario in data["scenarios"]:
        if split != "all" and scenario["split"] != split or only not in scenario["id"]:
            continue
        if spent >= budget and not offline:
            results.append({"id": scenario["id"], "split": scenario["split"], "status": "sem orçamento"})
            continue
        try:
            if "turns" in scenario:
                seen = harness.converse(scenario, data["setups"], offline)
                why, status = seen["why"], seen["status"]
            else:
                seen = harness.run(scenario, data["setups"])
                why = grade(scenario["expect"], seen)
                status = ("precisa de modelo" if offline and why and seen.get("needed_model")
                          else "falhou" if why else "passou")
        except Exception as exc:                                    # um cenário quebrado não derruba a régua
            seen, why, status = {}, [f"a régua quebrou: {type(exc).__name__}: {exc}"], "falhou"
        spent += seen.get("cost_usd", 0.0)
        results.append({"id": scenario["id"], "split": scenario["split"], **seen, "why": why, "status": status})
        (output / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1, default=str),
                                             encoding="utf8")
        print(f"  [{results[-1]['status']}] {scenario['id'] if scenario['split'] == 'dev' else '(holdout)'}", flush=True)


def summarize(results: list[dict], arm: str) -> list[dict]:
    """Uma linha por conjunto (dev/holdout): pedidos, falas de conversa, chamadas, custo e tempo."""
    rows = []
    for split in ("dev", "holdout"):
        cases = [r for r in results if r["split"] == split]
        if not cases:
            continue
        units = [u for r in cases for u in r.get("turns", [r])]        # cada fala de conversa conta como uma
        ran = [u for u in units if u.get("status") in ("passou", "falhou")]
        times = sorted(u["seconds"] for u in ran) or [0.0]
        rows.append({"braco": arm, "conjunto": split, "cenarios": len(cases),
                     "conversas": sum("turns" in r for r in cases),
                     "cenarios_passaram": sum(r["status"] == "passou" for r in cases),
                     "falas": len(units), "falas_julgadas": len(ran),
                     "falas_passaram": sum(u["status"] == "passou" for u in ran),
                     "precisam_de_modelo": sum(u.get("status") == "precisa de modelo" for u in units),
                     "perguntas_desnecessarias": sum(any("já dizia" in w for w in u.get("why", [])) for u in units),
                     "chamadas": sum(u.get("calls", 0) for u in ran),
                     "custo_usd": round(sum(u.get("cost_usd", 0) for u in ran), 4),
                     "tempo_mediano_s": times[len(times) // 2],
                     "tempo_p95_s": times[min(len(times) - 1, int(len(times) * 0.95))]})
    return rows


def report(output: Path, arm: str) -> None:
    results = json.loads((output / "results.json").read_text(encoding="utf8"))
    rows = summarize(results, arm)
    (output / "summary.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf8")
    for row in rows:
        print(f"{row['conjunto']}: {row['falas_passaram']}/{row['falas_julgadas']} falas passaram"
              f" ({row['cenarios_passaram']}/{row['cenarios']} cenários)"
              f" | precisam de modelo: {row['precisam_de_modelo']} | chamadas: {row['chamadas']}"
              f" | custo US$ {row['custo_usd']:.2f} | tempo mediano {row['tempo_mediano_s']} s"
              f" | p95 {row['tempo_p95_s']} s")
    for r in results:
        if r["split"] == "dev" and r["status"] == "falhou":
            print(f"  - {r['id']} [{r.get('route') or 'conversa'}]: {'; '.join(r['why'])}")


def compare(folders: list[Path], output: Path) -> None:
    rows = [row for folder in folders for row in json.loads((folder / "summary.json").read_text(encoding="utf8"))]
    with output.open("w", newline="", encoding="utf8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(output)


def helper_ready() -> bool:
    import urllib.request
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=3) as response:
            return any(m.get("name") == "qwen3.5:2b-q4_K_M" for m in json.load(response).get("models", []))
    except (OSError, ValueError):
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--arm", choices=("a", "b", "c"), default="b")
    parser.add_argument("--compare", nargs="+", type=Path)
    parser.add_argument("--allow-paid", action="store_true")
    parser.add_argument("--budget-usd", type=float, default=1.5)
    parser.add_argument("--split", choices=("dev", "holdout", "all"), default="all")
    parser.add_argument("--only", default="")
    parser.add_argument("--child", type=Path)
    args = parser.parse_args()
    if args.compare:
        compare(args.compare, (args.output or Path("comparacao.csv")).resolve())
        return 0
    if not args.output:
        parser.error("--output é obrigatório para rodar a régua")
    if args.arm == "c" and not args.child and not helper_ready():
        print("Braço C NÃO EXECUTADO: o modelo qwen3.5:2b-q4_K_M não responde em 127.0.0.1:11434.")
        return 2
    output = args.output.resolve()
    if args.child:
        child(args.child, output, args.split, args.only, args.budget_usd, not args.allow_paid)
        return 0
    output.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k.upper() in {
        "SYSTEMROOT", "WINDIR", "PATH", "COMSPEC", "SYSTEMDRIVE", "PROCESSOR_ARCHITECTURE", "NUMBER_OF_PROCESSORS"}}
    if args.allow_paid:
        from dotenv import dotenv_values
        places = (APP.parent / ".env", APP / ".env", Path(os.environ.get("APPDATA") or Path.home()) / "Creative AIx/.env")
        key = os.environ.get("ANTHROPIC_API_KEY") or next(                         # os mesmos lugares do main.py
            (v for v in (dotenv_values(f).get("ANTHROPIC_API_KEY") for f in places) if v), "")
        if not key:
            parser.error("Sem ANTHROPIC_API_KEY no ambiente nem nos arquivos .env do app.")
        env["ANTHROPIC_API_KEY"] = key
    else:
        env["ANTHROPIC_API_KEY"] = "regua-sem-modelo"      # o cliente exige o campo; toda chamada é recusada
    shared = Path(os.environ.get("PUBLIC") or Path.home().anchor)          # só arquivos inventados
    with tempfile.TemporaryDirectory(prefix="caix-regua-", ignore_cleanup_errors=True) as raw, \
            tempfile.TemporaryDirectory(prefix="caix-regua-", dir=shared, ignore_cleanup_errors=True) as folders:
        root = Path(raw)
        skip = shutil.ignore_patterns("data", "__pycache__", ".env", ".obsidian", "logs", "reports")
        for folder in ("agents", "core", "desktop", "design", "scripts", "tests/fixtures"):
            shutil.copytree(APP / folder, root / "app" / folder, ignore=skip)
        (root / "app/memory").mkdir()
        for name in ("memory/__init__.py", "memory/workflow_store.py", "mcp_server.py"):
            shutil.copy2(APP / name, root / "app" / name)
        shutil.copytree(APP.parent / "vault", root / "vault",
                        ignore=shutil.ignore_patterns("Casos", ".obsidian") if args.arm == "a" else skip)
        config = (APP.parent / "config.yaml").read_text(encoding="utf8")
        # o ajudante local só entra no braço C, ligado ou não no config.yaml de verdade
        config, changed = re.subn(r"(?m)^(local_helper:\r?\n  enabled:) \w+",
                                  r"\1 " + ("true" if args.arm == "c" else "false"), config)
        if args.arm == "c" and not changed:
            raise SystemExit("config.yaml sem o bloco local_helper: braço C não montado")
        (root / "config.yaml").write_text(config, encoding="utf8")
        for folder in ("state", "profile"):
            (root / folder).mkdir()
        env.update(CREATIVE_AIX_DATA_DIR=str(root / "state"), CREATIVE_AIX_RELEASE_ID="0" * 64,
                   CREATIVE_AIX_NO_LEGACY_MIGRATION="1", USERPROFILE=str(root / "profile"), USERNAME="regua",
                   APPDATA=str(root / "profile"), LOCALAPPDATA=str(root / "profile"), TMP=raw, TEMP=raw,
                   PYTHONUTF8="1", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", AIX_REGUA_FOLDERS=folders)
        command = [sys.executable, "-X", "utf8", str(root / "app/scripts/eval_requests.py"), "--child", str(root),
                   "--output", str(output), "--split", args.split, "--only", args.only,
                   "--budget-usd", str(args.budget_usd), *(["--allow-paid"] if args.allow_paid else [])]
        code = subprocess.run(command, cwd=root / "app", env=env, timeout=3600).returncode
    if (output / "results.json").exists():
        report(output, args.arm)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
