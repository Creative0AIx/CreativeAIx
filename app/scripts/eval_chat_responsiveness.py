"""Paired click-to-frame evaluation in a disposable Qt application and profile."""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
from time import monotonic

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
FAMILIES = ("simple", "continuity", "read", "workbook", "composed", "clarification", "cancel")
TRIALS = 3
MODEL = "claude-haiku-4-5-20251001"


def prepare(controller, root, family, identity):
    """Frozen fixtures and oracles, shared by both arms."""
    controller.new_session()
    work = root / "cases" / identity
    work.mkdir(parents=True)
    source = work / "nota.txt"
    source.write_text("MARCADOR-CEDRO-842\nsegunda linha", encoding="utf8")
    if family == "simple":
        return "estou cansado hoje", work
    if family == "continuity":
        controller.session.add_turn("Meu projeto se chama Cedro.", "Meu projeto se chama Cedro.",
                                    "question", summary="Projeto Cedro registrado.")
        return "Qual é o nome do meu projeto?", work
    if family == "read":
        return f'Leia "{source}"', work
    if family == "workbook":
        return f'/planilha-documento "{source}"', work
    if family == "clarification":
        return "faz aquilo de novo", work
    names = [f"fase{i:02}" for i in range(1, 41 if family == "cancel" else 23)]
    return (f'Na pasta "{work}", crie as pastas ' + ", ".join(names)
            + " e salve uma planilha Excel com a lista das pastas"), work


def grade(family, work, entry, visible, events):
    """Reads artifacts independently of the planner and renderer."""
    if family == "cancel":
        return (not list(work.glob("*.xlsx")) and len(list(work.glob("fase*"))) < 40
                and entry.get("status") == "cancelled")
    if family == "clarification":
        return any(name == "error" and value.get("kind") == "clarification" for name, value in events)
    if family == "simple":
        return (bool(visible.strip()) and all(s.get("agent") == "CHAT" for s in entry.get("subtasks", []))
                and bool(entry.get("success")))
    if family == "continuity":
        return "cedro" in visible.lower() and bool(entry.get("success"))
    if family == "read":
        return "MARCADOR-CEDRO-842" in visible and bool(entry.get("success"))
    from openpyxl import load_workbook
    files = list(work.rglob("*.xlsx"))
    if family == "workbook":
        files = [Path(p) for p in (entry.get("artifacts") or {}).get("files", []) if str(p).endswith(".xlsx")]
    if len(files) != 1:
        return False
    book = load_workbook(files[0], read_only=True)
    try:
        rows = list(book.active.values)
    finally:
        book.close()
    if family == "composed":
        names = [f"fase{i:02}" for i in range(1, 23)]
        return (bool(entry.get("success")) and all((work / name).is_dir() for name in names)
                and rows == [("Pasta",)] + [(name,) for name in names])
    # The source has two lines and three whitespace-separated words.
    return bool(entry.get("success")) and rows == [("Linhas", "Palavras"), (2, 3)]


def start(view, root, report, finish):
    from PySide6.QtCore import QTimer
    from desktop.controller import Controller
    from desktop import history_store
    from core.config import get_config
    from scripts.native_artifact_probe import target_painted

    controller = CONTROLLER[0]
    cfg = get_config()
    queue = []
    manual = os.environ.get("AIX_CHAT_EVAL_MANUAL") == "1"
    if manual:
        view.setWindowTitle("Creative AIx — sessão de uso")
    families = tuple(os.environ.get("AIX_CHAT_EVAL_FAMILIES", ",".join(FAMILIES)).split(","))
    for trial in range(1 if manual else TRIALS):
        for family in families:
            arms = (True,) if manual else (False, True) if trial % 2 == 0 else (True, False)
            queue.extend((family, arm, trial + 1) for arm in arms)
    report["responsiveness_expected"] = len(queue)
    rows, state = [], {}
    page = view.page()

    def js(source, callback=lambda value: None):
        page.runJavaScript(source, 0, callback)

    def save():
        destination = Path(os.environ["AIX_CHAT_EVAL_OUTPUT"])
        destination.mkdir(parents=True, exist_ok=True)
        (destination / "attempts.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8")

    def abort(reason):
        report["responsiveness_error"] = reason
        destination = Path(os.environ["AIX_CHAT_EVAL_OUTPUT"])
        (destination / "abort.json").write_text(json.dumps({"reason": reason,
            "events": state.get("events", []), "sample": state.get("last_sample")},
            ensure_ascii=False, indent=2), encoding="utf8")
        save()
        finish()

    def next_case():
        if not queue:
            report["responsiveness"] = {"attempts": len(rows), "passed": sum(r["passed"] for r in rows)}
            save()
            finish()
            return
        family, arm, trial = queue.pop(0)
        identity = f"{family}-{int(arm)}-{trial}"
        state.clear()

        def ready():
            task, work = prepare(controller, root, family, identity)
            cfg._data["chat"]["direct_comments"] = arm
            state.update(family=family, direct=arm, trial=trial, identity=identity, work=work,
                         started=monotonic(), events=[], first_model_counts=None, task=task)
            fill(task)

        js("""(() => {const b=[...document.querySelectorAll('nav button')].find(b=>b.textContent.trim().startsWith('Nova conversa'));
           if(!b)return false;b.click();return true})()""",
           lambda ok: QTimer.singleShot(220, ready) if ok else abort("new conversation unavailable"))

    def fill(task):
        js("""(() => {const t=document.querySelector('textarea[aria-label="Pedido"]');
        if(!t)return false;
        Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(t,%s);
        t.dispatchEvent(new Event('input',{bubbles:true})); return true})()""" % json.dumps(task),
           lambda found: QTimer.singleShot(150, click) if found else abort("composer unavailable"))

    def click():
        state["history_before"] = {e["id"] for e in history_store.list_all()}
        state["before"] = dict(COUNTS)
        state["tools_before"] = dict(TOOLS)
        state["usage_before"] = JOURNAL.usage()[3]
        state["clicked"] = monotonic()
        js("""(() => {
          const b=document.querySelector('button[aria-label="Enviar pedido"]');
          if(!b || b.disabled)return false;
          const priorRun=document.querySelector('[data-chat-current]')?.dataset.chatRun;
          let submitted=false;
          const begin=(kind)=>{
          if(submitted)return;submitted=true;
          document.getElementById('__chatEvalPaintMarker')?.remove();
          window.__chatEval={click:performance.now(),paint:null,text:'',cancel:null,terminal:null};
          window.__chatEval.submit_kind=kind==='keyboard'?'keyboard':'click';
          window.__chatEval.marker_rgb=[__MARKER_RGB__];
          if(window.__chatEvalCancelListener)document.removeEventListener('click',window.__chatEvalCancelListener,true);
          window.__chatEvalCancelListener=(event)=>{
            if(event.target.closest('button')?.getAttribute('aria-label')==='Parar (Esc)' && window.__chatEval)
              window.__chatEval.cancel=performance.now();
          };
          document.addEventListener('click',window.__chatEvalCancelListener,true);
          const watch=()=>{
            const m=window.__chatEval;
            if(!m)return;
            const current=document.querySelector('[data-chat-current]');
            const answers=current && current.dataset.chatRun!==priorRun ? [...current.querySelectorAll('[data-chat-answer], [data-chat-feedback]')] : [];
            const answer=answers[answers.length-1];
            const walker=answer ? document.createTreeWalker(answer,NodeFilter.SHOW_TEXT) : null;
            let node=walker?.nextNode();
            while(node && (!node.textContent.trim() || node.parentElement.closest('button')))node=walker.nextNode();
            const text=node?.textContent?.trim()||'';
            const range=document.createRange();if(node)range.selectNodeContents(node);
            const rect=node ? range.getClientRects()[0] : null;
            const hit=rect ? document.elementFromPoint(Math.max(1,rect.left+5),Math.max(1,rect.top+5)) : null;
            if(text && rect && rect.width>0 && rect.height>0 && rect.bottom>0 && rect.top<innerHeight
               && rect.right>0 && rect.left<innerWidth && hit && answer.contains(hit)){
              if(!document.getElementById('__chatEvalPaintMarker')){
                const marker=document.createElement('i');marker.id='__chatEvalPaintMarker';
                marker.style.cssText='position:fixed;left:16px;top:16px;width:4px;height:4px;background:rgb(__MARKER_RGB__);z-index:2147483647;pointer-events:none';
                document.body.append(marker);
              }
              m.geometry={left:rect.left,top:rect.top,width:rect.width,height:rect.height,
                          viewport_width:innerWidth,viewport_height:innerHeight};
              requestAnimationFrame(()=>{if(m.paint===null){m.paint=performance.now()-m.click;m.text=text;}});
            }
            requestAnimationFrame(watch);
          };
          requestAnimationFrame(watch);};
          b.addEventListener('click',begin,{once:true});
          if(window.__chatEvalSubmitListener)document.removeEventListener('keydown',window.__chatEvalSubmitListener,true);
          window.__chatEvalSubmitListener=(event)=>{
            if(event.key==='Enter' && !event.shiftKey && !event.isComposing && !b.disabled
               && event.target.matches('textarea[aria-label="Pedido"]'))begin('keyboard');
          };
          document.addEventListener('keydown',window.__chatEvalSubmitListener,true);
          if(!%s)b.click();return true;
        })()""".replace("__MARKER_RGB__", ",".join(str(32+b%192) for b in hashlib.sha256(state["identity"].encode()).digest()[:3]))
           % json.dumps(manual), lambda ok: poll() if ok else abort("send unavailable"))

    def emitted(self, name, payload=None):
        if state.get("clicked") is not None and self is controller:
            state["events"].append((name, payload if isinstance(payload, dict) else {}))
        return original_emit(self, name, payload)

    original_emit = Controller._emit
    Controller._emit = emitted

    def poll():
        if monotonic() - state["started"] > (600 if manual else 90):
            abort("case timeout: " + state["identity"])
            return
        js(r"""(() => {
          const m=window.__chatEval;if(!m)return null;
          const text=[...document.querySelectorAll('[data-chat-current] [data-chat-answer], [data-chat-current] [data-chat-feedback]')].map(e=>e.innerText).join('\n');
          const body=document.body.innerText;
          return JSON.stringify({...m,text,now:performance.now(),body:body.slice(-1600)});
        })()""", sampled)

    def sampled(sample):
        if not sample:
            QTimer.singleShot(60, poll)
            return
        sample = json.loads(sample)
        state["last_sample"] = sample
        if not manual:
            reviews = [p for name, p in state["events"] if name == "plan_review"]
            review = reviews[-1] if reviews else {}
            token = review.get("token")
            question = "\n".join(review.get("plan", {}).get("steps", []))
            if token and token not in state.setdefault("approvals", set()) and str(state["work"]).replace("\\", "/").lower() in question.replace("\\", "/").lower():
                state["approvals"].add(token)
                js("""(() => {const b=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Aprovar e executar');
                    if(!b)return false;b.click();return true})()""",
                   lambda ok, token=token: None if ok else state["approvals"].discard(token))
        if sample["paint"] is not None and state["first_model_counts"] is None:
            captured_at = monotonic()
            screenshot = view.grab()
            captured_ms = (monotonic() - captured_at) * 1000
            raster = screenshot.toImage()
            geometry = sample.get("geometry") or {}
            mx = int(18 * raster.width() / geometry.get("viewport_width", raster.width()))
            my = int(18 * raster.height() / geometry.get("viewport_height", raster.height()))
            color = raster.pixelColor(mx, my)
            marker_painted = all(abs(actual - expected) <= 4 for actual, expected in
                zip((color.red(), color.green(), color.blue()), sample["marker_rgb"]))
            if marker_painted and target_painted(raster, sample.get("geometry")):
                state["first_model_counts"] = dict(COUNTS)
                state["native_first_ms"] = sample["now"] - sample["click"] + captured_ms
                destination = Path(os.environ["AIX_CHAT_EVAL_OUTPUT"])
                screenshot.save(str(destination / (state["identity"] + "-first-frame.png")))
        if not manual and state["family"] == "cancel" and not state.get("cancelled") and controller.state["running"]:
            state["cancelled"] = monotonic()
            js("""(() => {const b=document.querySelector('button[aria-label="Parar (Esc)"]');
              if(!b)return false;window.__chatEval.cancel=performance.now();b.click();return true})()""",
               lambda ok: None if ok else state.pop("cancelled", None))
        import threading
        replying = any(t.name == "assistant-reply" and t.is_alive() for t in threading.enumerate())
        entries = [e for e in history_store.list_all() if e.get("task") == state["task"]
                   and e.get("id") not in state.get("history_before", ())]
        if controller.state["running"] or replying or ACTIVE[0] or not entries:
            QTimer.singleShot(60, poll)
            return
        # A frame after the host completion ensures React consumed the final event.
        if not state.get("completed"):
            state["completed"] = monotonic()
            state["completion_ms"] = sample["now"] - sample["click"]
            state["cancel_to_idle_ms"] = sample["now"] - sample["cancel"] if sample["cancel"] is not None else None
            QTimer.singleShot(180, poll)
            return
        entry = entries[0]
        if state["first_model_counts"] is None:
            QTimer.singleShot(60, poll)
            return
        answer = sample["text"]
        visible = answer or sample["body"]
        cost = (JOURNAL.usage()[3] - state["usage_before"]) / 1e6
        row = {"family": state["family"], "direct": state["direct"], "trial": state["trial"],
               "submit_kind": sample.get("submit_kind", "click"),
               "click_to_frame_ms": round(state["native_first_ms"], 1),
               "dom_frame_ms": sample["paint"],
               "native_text_pixels_verified": True,
               "compositor_frame_marker_verified": True,
               "completion_ms": round(max(state["completion_ms"], state["native_first_ms"]), 1),
               "backend_idle_ms": round(state["completion_ms"], 1),
               "cancel_to_idle_ms": state["cancel_to_idle_ms"],
               "model_calls": {k: COUNTS[k] - state["before"].get(k, 0) for k in COUNTS},
               "metered_api_calls": (entry.get("metrics") or {}).get("api_calls", 0)
                    + ((entry.get("metrics") or {}).get("reply") or {}).get("calls", 0),
               "tool_calls": {k: TOOLS[k] - state["tools_before"].get(k, 0) for k in TOOLS},
               "tool_count_scope": "RunContext.execute_step admissions and ChatAgent.run_tool invocations; no double counting of engine dispatch",
               "cost_usd": cost, "runtime_success": entry.get("success"),
               "automated_approvals": len(state.get("approvals", ())),
               "passed": grade(state["family"], state["work"], entry, visible, state["events"]),
               "first_text_observed": bool(answer.strip()),
               "calls_before_frame_upper_bound": sum(state["first_model_counts"].values()) - sum(state["before"].values()) if state["first_model_counts"] is not None else None}
        image = Path(os.environ["AIX_CHAT_EVAL_OUTPUT"]) / (state["identity"] + ".png")
        image.parent.mkdir(parents=True, exist_ok=True)
        view.grab().save(str(image))
        image.with_suffix(".json").write_text(json.dumps({"entry": entry, "visible": visible,
            "events": state["events"]}, ensure_ascii=False, indent=2), encoding="utf8")
        for artifact in (entry.get("artifacts") or {}).get("files", []):
            artifact = Path(artifact)
            if artifact.is_file():
                target = image.parent / "artifacts" / state["identity"] / artifact.name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(artifact, target)
        rows.append(row)
        save()
        print(json.dumps(row), flush=True)
        js("window.__chatEval=null")
        if manual:
            from PySide6.QtWidgets import QInputDialog, QMessageBox
            acceptable = QMessageBox.question(view, "Avaliação do caso", "A entrega deste caso foi adequada?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel)
            feedback, _ = QInputDialog.getMultiLineText(view, "Observações de uso",
                "Registre correções, intervenções, esperas ou algo que tenha atrapalhado.")
            rating = (True if acceptable == QMessageBox.StandardButton.Yes else
                      False if acceptable == QMessageBox.StandardButton.No else None)
            row["human_review"] = {"acceptable": rating,
                                   "feedback": feedback}
            save()
        QTimer.singleShot(150, next_case)

    next_case()


CONTROLLER = []
COUNTS = Counter()
TOOLS = Counter()
ACTIVE = [0]
JOURNAL = None


def summarize(output):
    """Descriptive paired statistics; three trials cannot establish a population p95."""
    import math
    rows = json.loads((output / "attempts.json").read_text(encoding="utf8"))
    protocol_file = output / "protocol.json"
    manual = protocol_file.exists() and json.loads(protocol_file.read_text(encoding="utf8")).get("manual") is True
    groups = []
    for family in FAMILIES:
        for direct in (False, True):
            selected = [r for r in rows if r["family"] == family and r["direct"] == direct]
            if not selected:
                continue
            group = {"family": family, "direct": direct, "n": len(selected),
                     "passed": sum(r["passed"] for r in selected),
                     "model_calls": sum(sum(r["model_calls"].values()) for r in selected),
                     "tool_calls": sum(sum(r["tool_calls"].values()) for r in selected),
                     "cost_usd": round(sum(r["cost_usd"] for r in selected), 6)}
            for metric in ("click_to_frame_ms", "completion_ms", "cancel_to_idle_ms"):
                values = sorted(r[metric] for r in selected if r.get(metric) is not None)
                group[metric] = {"n": len(values), "median": statistics.median(values),
                    "p95_nearest_rank": values[math.ceil(.95 * len(values))-1]} if values else None
            group["cost_per_pass_usd"] = group["cost_usd"] / group["passed"] if group["passed"] else None
            groups.append(group)
    summary = {"attempts": len(rows), "cost_usd": round(sum(r["cost_usd"] for r in rows), 6),
               "groups": groups, "limitations": [
                   "One visible-app trial per selected family; not a population percentile" if manual
                   else "3 trials per arm and family; p95 is sample maximum",
                   "Operator interventions and missing human opinions must be reported separately" if manual
                   else "Qt offscreen rendering; live human session remains separate",
                   "Call counts at first frame are upper bounds sampled every 60ms",
                   "Chat grader checks delivery/routing; semantic quality needs human review"]}
    (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
    return summary


def child(root, output, cap):
    global JOURNAL
    from core import paths
    from core.voice import hotkey
    paths.known_folder = lambda key: str(root / "profile/docs")
    hotkey.GlobalHotkey.start_and_wait = lambda self, timeout=2.0: False
    from core.budget_journal import Quota
    from core.evaluation_budget import EvaluationBudget
    from core.lab_budget import Budget, budget_scope
    from core.config import Config
    from core.ai_client import AIClient
    from core.run_context import RunContext
    from agents.chat_agent import ChatAgent
    from desktop.controller import Controller
    limit = Quota(0, 200, 2_000_000, int(cap * 1e6))
    JOURNAL = EvaluationBudget(output / "budget.sqlite3", "chat-click-matrix", limit, limit,
                               directory=Path(os.environ["AIX_EVAL_CAMPAIGN_DIRECTORY"]))
    original_init, original_run = Controller.__init__, Controller._run
    original_execute = RunContext.execute_step
    original_chat_tool = ChatAgent.run_tool

    def init(self):
        original_init(self)
        CONTROLLER.append(self)

    def run(self, *args, **kwargs):
        budget = Budget(cap, 90, 20, 150_000, lambda: self._cancel_event.is_set(), parent_journal=JOURNAL)
        with budget_scope(budget):
            return original_run(self, *args, **kwargs)

    def execute(self, agent, action, params, dispatch, **kwargs):
        TOOLS[action] += 1
        return original_execute(self, agent, action, params, dispatch, **kwargs)

    def chat_tool(self, name, *args, **kwargs):
        TOOLS[name] += 1
        return original_chat_tool(self, name, *args, **kwargs)

    def counted(method):
        def call(self, *args, **kwargs):
            COUNTS[kwargs.get("agent") or "unattributed"] += 1
            ACTIVE[0] += 1
            try:
                return method(self, *args, **kwargs)
            finally:
                ACTIVE[0] -= 1
        return call

    # Both arms use exactly the same model and provider-facing planning methods.
    Config.get_model = lambda self, agent: MODEL
    Controller.__init__, Controller._run = init, run
    RunContext.execute_step = execute
    ChatAgent.run_tool = chat_tool
    AIClient.message_with_meta = counted(AIClient.message_with_meta)
    AIClient.converse = counted(AIClient.converse)
    sys.modules["scripts.eval_chat_responsiveness"] = sys.modules[__name__]
    from scripts import snapshot_web_ui
    sys.argv = ["snapshot", str(root / "shots"), "--screens", "task", "--responsiveness"]
    snapshot_web_ui.main()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-paid", action="store_true")
    parser.add_argument("--budget-usd", type=float, default=0.5)
    parser.add_argument("--credential-env-file", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--manual", action="store_true", help="Show isolated app; user sends the seven candidate cases.")
    parser.add_argument("--families", nargs="+", choices=FAMILIES, help="Explicit diagnostic subset; not a full matrix.")
    args = parser.parse_args()
    if args.child:
        child(args.child, args.output.resolve(), args.budget_usd)
        return 0
    digest = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if not args.allow_paid:
        print(json.dumps({"sha256": digest, "families": args.families or FAMILIES,
                          "trials": 1 if args.manual else TRIALS, "arms": 1 if args.manual else 2}))
        return 0
    if not 0 < args.budget_usd <= 0.5:
        parser.error("Use um teto positivo de até US$ 0,50.")
    from dotenv import dotenv_values
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key and args.credential_env_file:
        key = dotenv_values(args.credential_env_file).get("ANTHROPIC_API_KEY")
    if not key:
        parser.error("Credencial indisponível.")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    shutil.copy2(Path(__file__), output / "frozen-harness.py")
    (output / "protocol.json").write_text(json.dumps({"sha256": digest, "families": FAMILIES,
        "trials": 1 if args.manual else TRIALS, "model": MODEL, "budget_usd": args.budget_usd,
        "selected_families": args.families or FAMILIES, "manual": args.manual,
        "method": "QtWebEngine, DOM click, two animation frames, fresh compositor marker and native text pixel check; 60ms polling, capture time included",
        "expected": len(args.families or FAMILIES) * (1 if args.manual else TRIALS * 2),
        "promotion": "no lost successes or additional unauthorized effects"}, indent=2), encoding="utf8")
    from scripts.check_native_isolated import native_workspace
    repo = APP.parent
    with native_workspace(repo) as raw:
        root = Path(raw)
        for folder in ("app/agents", "app/core", "app/desktop", "app/design", "app/scripts", "vault", "ui/dist"):
            shutil.copytree(repo / folder, root / folder, ignore=shutil.ignore_patterns("data", "__pycache__", ".env", ".obsidian"))
        (root / "app/memory").mkdir()
        for file in ("app/memory/__init__.py", "app/memory/workflow_store.py", "app/mcp_server.py"):
            shutil.copy2(repo / file, root / file)
        (root / "config.yaml").write_text("""privacy:
  offline: false
voice:
  start_on_launch: false
  preload_on_launch: false
chat:
  enabled: true
  web_search: false
  max_tokens: 2048
  context_hybrid: false
  vault_context: false
execution:
  model_budget_usd: 0
  objective_replan: true
""", encoding="utf8")
        profile = root / "profile"
        for folder in ("local", "roaming", "docs"):
            (profile / folder).mkdir(parents=True)
        env = {k: v for k, v in os.environ.items() if k.upper() in {"SYSTEMROOT", "WINDIR", "PATH", "COMSPEC", "SYSTEMDRIVE", "PROCESSOR_ARCHITECTURE", "NUMBER_OF_PROCESSORS"}}
        env.update(APPDATA=str(profile / "roaming"), LOCALAPPDATA=str(profile / "local"),
                   USERPROFILE=str(profile), USERNAME="caix-evaluation", TMP=str(root), TEMP=str(root), PYTHONUTF8="1",
                   QT_QPA_PLATFORM="windows" if args.manual else "offscreen", ANTHROPIC_API_KEY=key,
                   AIX_CHAT_EVAL_OUTPUT=str(output), CREATIVE_AIX_NO_LEGACY_MIGRATION="1",
                   HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
        if args.manual:
            env["AIX_CHAT_EVAL_MANUAL"] = "1"
        if args.families:
            env["AIX_CHAT_EVAL_FAMILIES"] = ",".join(args.families)
        # The budget journal remains in the operator profile, outside the synthetic app profile.
        env["AIX_EVAL_CAMPAIGN_DIRECTORY"] = str(Path.home() / ".creative-aix/evaluations")
        script = root / "app/scripts/eval_chat_responsiveness.py"
        command = [sys.executable, "-X", "utf8", str(script), "--child", str(root), "--output", str(output),
                   "--budget-usd", str(args.budget_usd)]
        result = subprocess.run(command, cwd=root, env=env, timeout=1800)
        if (root / "shots/result.json").exists():
            shutil.copy2(root / "shots/result.json", output / "native-result.json")
        if (output / "attempts.json").exists():
            summarize(output)
        return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
