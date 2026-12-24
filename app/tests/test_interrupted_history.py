"""Tarefa que o app deixou sem fim aparece no Histórico, sem repetir nada."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from desktop import history_store
from core.action_result import status_of
from core.task_ledger import TaskLedger


class InterruptedTasks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        patch = mock.patch.object(history_store, "HISTORY_FILE", self.root / "history.jsonl")
        patch.start()
        self.addCleanup(patch.stop)
        self.ledger = TaskLedger(root=self.root / "tasks")

    def lost(self, task_id, *, step=False):
        self.ledger.begin(task_id, "copie o relatório para a pasta", source="texto")
        if step:
            self.ledger.step_started(task_id, 1, "FILE", "copy_file", {"a": 1}, "copiar")
        with mock.patch("os.getpid", return_value=-1), mock.patch("core.task_ledger._pid_alive", return_value=False):
            return [t for t in self.ledger.recover() if t["id"] == task_id]

    def test_effect_without_result_is_uncertain_and_recorded_once(self):
        lost = self.lost("20261223_101010_aaaa", step=True)
        self.assertEqual(1, history_store.record_interrupted(lost))
        self.assertEqual(0, history_store.record_interrupted(lost))
        entry = history_store.list_all()[0]
        self.assertEqual("incerto", status_of(entry))
        self.assertIn("Nada foi repetido", entry["error"])

    def test_interruption_before_any_effect_is_a_failure_not_running(self):
        history_store.record_interrupted(self.lost("20261223_101011_bbbb"))
        self.assertEqual("falhou", history_store.list_all()[0]["result_state"])


if __name__ == "__main__":
    unittest.main()
