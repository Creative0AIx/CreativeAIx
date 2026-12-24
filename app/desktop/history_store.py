"""
HistoryStore — persistencia append-only de execucoes.

Cada execucao vira UMA linha JSON em `desktop/data/history.jsonl`. Append
only para nunca corromper o arquivo no meio de uma escrita. Leitura le
todo o arquivo (sufuciente ate ~10k execucoes; depois rotaciona).

Schema de cada linha:

    {
      "id": "20260525_174203_a3f1",
      "task": "abra o vs code e crie um site sobre Muay Thai",
      "started_at": "2026-05-25T17:42:03",
      "ended_at":   "2026-05-25T17:42:21",
      "duration_ms": 18000,
      "success": true,
      "dry_run": false,
      "subtasks": [{"agent":"CODE","task":"..."}],
      "metrics": {"api_calls": 2, "tokens_est": 1500, "cost_usd": 0.003},
      "skills": ["html","css"],
      "artifacts": {
          "folder": "C:/Users/.../Desktop/site_muay_thai",
          "files":  ["index.html","style.css"],
          "url":    null
      },
      "report_path": "reports/report_20260525_174221.html",
      "error": null
    }
"""

from __future__ import annotations

import json
import secrets
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


from core.runtime_paths import state_path
HISTORY_FILE = state_path("desktop/history.jsonl", Path(__file__).parent / "data" / "history.jsonl")
_lock = threading.Lock()


def _ensure_file() -> None:
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not HISTORY_FILE.exists():
        HISTORY_FILE.touch()


def new_execution(task: str, dry_run: bool = False) -> Dict[str, Any]:
    """Cria registro inicial de execucao. Caller preenche e chama append()."""
    now = datetime.now()
    return {
        "id": f"{now.strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(2)}",
        "task": task,
        "started_at": now.isoformat(timespec="seconds"),
        "ended_at": None,
        "duration_ms": 0,
        "success": False,
        "dry_run": dry_run,
        "subtasks": [],
        "metrics": {"api_calls": 0, "tokens_est": 0, "cost_usd": 0.0},
        "skills": [],
        "artifacts": {"folder": None, "files": [], "url": None},
        "report_path": None,
        "error": None,
    }


def append(entry: Dict[str, Any], *, durable: bool = False) -> None:
    """Registra conclusão ou, em arquivo separado, um marcador durável de retomada."""
    _ensure_file()
    line = json.dumps(entry, ensure_ascii=False)
    with _lock:
        target = HISTORY_FILE.with_suffix(".read-checkpoints.jsonl") if durable else HISTORY_FILE
        with open(target, "a", encoding="utf-8") as f:
            f.write(line + "\n")
            if durable:
                import os
                f.flush()
                os.fsync(f.fileno())


def record_interrupted(tasks) -> int:
    """Tarefas que o app deixou sem fim (caiu ou foi fechado) entram no Historico: antes sumiam da vista.
    Nada e repetido; quem ja tem registro (inclusive ponto de retomada) fica como esta."""
    if not tasks:
        return 0
    known = {entry.get("id") for entry in list_all(limit=None)}
    added = 0
    for task in tasks:
        task_id, goal = task.get("id"), str(task.get("goal") or "")
        if not task_id or not goal or task.get("dry_run") or task_id in known:
            continue
        unsure = len(task.get("steps_uncertain") or [])
        entry = new_execution(goal)
        entry.update(id=task_id, started_at=task.get("started_at") or entry["started_at"], status="interrupted",
                     success=False, outcome="uncertain" if unsure else None,
                     error="O app fechou antes de esta tarefa terminar. Nada foi repetido."
                           + (f" {unsure} passo(s) sem resultado conhecido: confira antes de pedir de novo." if unsure else ""))
        append(entry)
        added += 1
    return added


def list_all(limit: Optional[int] = 100) -> List[Dict[str, Any]]:
    """Le todas as execucoes (mais recentes primeiro). None = sem limite."""
    _ensure_file()
    out: List[Dict[str, Any]] = []
    with _lock:
        for source in (HISTORY_FILE.with_suffix(".read-checkpoints.jsonl"), HISTORY_FILE):
            if not source.exists():
                continue
            with source.open(encoding="utf-8") as stream:
                out.extend(_history_rows(stream))
    out.reverse()
    seen = set()
    latest = []
    for entry in out:
        key = entry.get("id")
        if isinstance(key, str):
            if key in seen:
                continue
            seen.add(key)
        latest.append(entry)
    latest.sort(key=lambda entry: str(entry.get("started_at") or ""), reverse=True)
    latest = latest[:limit] if limit else latest
    from core.action_result import status_of
    for entry in latest:                        # calculado na leitura: vale também para registros antigos
        entry["result_state"] = status_of(entry)
    return latest


def _history_rows(stream):
    for line in stream:
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            yield value


def stats(items: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Estatisticas agregadas para o cabecalho do Historico. `items`: a lista ja lida (evita ler o arquivo de
    novo); None le tudo."""
    if items is None:
        items = list_all(limit=None)
    if not items:
        return {"total": 0, "success_rate": 0.0, "total_cost_usd": 0.0,
                "avg_duration_ms": 0}
    from collections import Counter
    from core.action_result import status_of
    states = Counter(status_of(it) for it in items)
    # Taxa sobre o que foi executado até o fim: esperar resposta, cancelar ou simular não é errar
    judged = [it for it in items if status_of(it) not in ("esclarecimento", "cancelado", "pausado",
                                                          "simulado", "andamento")]
    ok = sum(1 for it in judged if it.get("success"))
    from core.quality_metrics import measured_cost
    costs = [cost for it in items if (cost := measured_cost(it.get("metrics") or {})) is not None]
    dur = sum(int(it.get("duration_ms", 0)) for it in items)
    return {
        "total": len(items),
        "success_rate": round(ok / len(judged) * 100, 1) if judged else 0.0,
        "judged": len(judged),
        "states": dict(states),
        "total_cost_usd": round(sum(costs), 4),
        "unknown_cost_runs": len(items) - len(costs),
        "avg_duration_ms": round(dur / len(items)),
    }
