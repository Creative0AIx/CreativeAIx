"""Replay offline de seleção de contexto, sem executar ações nem promover versões."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

from core.brain import Brain
from core.rsi_components import evaluation_scope, parse_mutation


def replay(brain, queries, candidate):
    """Compara fontes efetivamente incluídas. A saída contém só métricas agregadas."""
    mutation = parse_mutation(candidate)
    if mutation.category != "context":
        raise ValueError("O replay aceita somente candidatas de contexto.")
    rows = []
    for index, query in enumerate(queries):
        arms = [("baseline", None), ("candidate", candidate)]
        if index % 2:
            arms.reverse()
        pair = {}
        for name, component in arms:
            with evaluation_scope(component):
                started = perf_counter()
                packet = brain.knowledge_packet(mutation.agent, query)
                body = packet.render()
                data = json.loads(body) if body else {}
                pair[name] = {
                    "sources": {row["source"] for row in data.get("sources", [])},
                    "conflicts": set(data.get("conflicts", [])),
                    "bytes": len(body.encode()),
                    "ms": round((perf_counter() - started) * 1000, 3),
                }
        base, trial = pair["baseline"], pair["candidate"]
        rows.append({"lost": len(base["sources"] - trial["sources"]),
                     "added": len(trial["sources"] - base["sources"]),
                     "lost_conflicts": len(base["conflicts"] - trial["conflicts"]),
                     "base_bytes": base["bytes"], "candidate_bytes": trial["bytes"],
                     "base_ms": base["ms"], "candidate_ms": trial["ms"]})
    return {"queries": len(rows), "rows": rows, "promotion": False}


if __name__ == "__main__":
    from scripts.eval_real_tasks import TASKS
    with TemporaryDirectory() as root:
        brain = Brain(str(APP.parent / "vault"), str(Path(root) / "empty"))
        try:
            goals = [task.goal.format(root="C:/Fixture") for task in TASKS]
            report = replay(brain, goals, {
                "agent": "FILE", "baseline": "file-v1", "category": "context",
                "strategy": "compact", "max_sources": 2, "max_bytes": 1400,
                "hypothesis": "Reduzir o contexto conservando fontes e conflitos relevantes.",
            })
            print(json.dumps(report))
        finally:
            brain.store.close()
