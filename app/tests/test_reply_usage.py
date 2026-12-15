"""A resposta final sai depois do registro: o custo dela entra no histórico regravando a mesma execução."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.panorama import ActivityTrace, activity, activity_scope
from core.quality_metrics import latest_by_id
from desktop import history_store
from desktop.controller_reply import ReplyMixin


class ReplyUsageTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        file = Path(self.temp.name) / "history.jsonl"
        patcher = patch.object(history_store, "HISTORY_FILE", file)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_reply_cost_and_events_complement_the_same_run(self):
        entry = {"id": "r1", "started_at": "2026-12-15T12:00:00", "success": False,
                 "metrics": {"cost_usd": 0.001, "api_calls": 1, "cost_known": True}}
        trace = ActivityTrace("r1")
        with activity_scope(trace):
            activity("model", agent="MAESTRO", status="completed", action="m", count=100)
            history_store.append({**entry, "cognitive": list(trace.events)})
            budget = SimpleNamespace(spent=0.0004, tokens=500, calls=2)
            before = (budget.spent, budget.tokens, budget.calls)
            activity("model", agent="REPLY", status="completed", action="m", count=730)
            budget.spent, budget.tokens, budget.calls = 0.0035, 1230, 3
            ReplyMixin._record_reply_usage(entry, budget, before)
        rows = history_store.list_all()
        self.assertEqual(1, len(rows))
        self.assertEqual({"calls": 1, "tokens": 730, "cost_usd": 0.0031}, rows[0]["metrics"]["reply"])
        self.assertAlmostEqual(0.0041, rows[0]["metrics"]["cost_usd"])
        self.assertEqual(["MAESTRO", "REPLY"], [e["agent"] for e in rows[0]["cognitive"]])
        self.assertEqual(1, history_store.stats(rows)["total"])

    def test_reply_without_model_call_does_not_rewrite(self):
        entry = {"id": "r2", "started_at": "2026-12-15T12:00:00", "metrics": {"cost_usd": 0.0}}
        history_store.append(entry)
        budget = SimpleNamespace(spent=0.0, tokens=0, calls=1)
        ReplyMixin._record_reply_usage(entry, budget, (0.0, 0, 1))
        ReplyMixin._record_reply_usage(entry, None, None)
        self.assertEqual(1, len(history_store.HISTORY_FILE.read_text(encoding="utf-8").splitlines()))

    def test_raw_readers_keep_last_row_per_id(self):
        rows = [{"id": "a", "v": 1}, {"x": 1}, {"id": "b"}, {"id": "a", "v": 2}]
        self.assertEqual([{"x": 1}, {"id": "b"}, {"id": "a", "v": 2}], latest_by_id(rows))


if __name__ == "__main__":
    unittest.main()
