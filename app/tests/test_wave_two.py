"""Interrupt a real sequence of filesystem effects through both graph adapters."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from core.automation import AutomationEngine
from core.conventional_resume import analyze, command
from core.headless import execute
from core.task_ledger import LedgerUnavailable, TaskLedger


class FileParity(TestCase):
    def scenario(self, root):
        names = [f"fase{i:02}" for i in range(1, 23)]
        goal = f'Na pasta "{root}", crie as pastas ' + ", ".join(names)
        steps = [{"action": "create_folder", "params": {"path": str(root / name)}} for name in names]
        return goal, steps

    def desktop(self, root, split, tamper=False):
        from desktop.controller import Controller
        from tests.test_task_ledger import ControllerIntegration
        harness = ControllerIntegration("test_conventional_requests_run_three_graphs_through_shared_coordinator")
        ledger = TaskLedger(root / "ledger")
        goal, steps = self.scenario(root)
        from core.followup import resolve
        from core.session import Session
        from agents.maestro import shortcut_open_plan
        self.assertEqual(resolve(goal, Session(), llm=lambda *_: self.fail("model called"))["kind"], "new")
        from core.file_contracts import explicit_steps
        self.assertEqual(shortcut_open_plan(goal)["subtasks"][0]["agent"], "FILE")
        steps = explicit_steps(goal)
        calls = []

        def effect(action, params):
            path = Path(params["path"])
            path.mkdir()
            calls.append(path.name)
            return {"success": True, "verified": True}

        def emit(controller, event, payload=None):
            if event == "step_start" and payload["step"] == split:
                self.assertTrue(controller.request_file_pause())

        with patch.object(Controller, "_emit", emit):
            controller = harness.run_task([], ledger, goal=goal, domain="FILE", session_id="A",
                                          steps=steps, execute_step=effect)
        self.assertFalse(controller.request_file_pause())
        task_id, = ledger.task_ids()
        task = ledger.load(task_id)
        self.assertEqual(task["state"], "interrupted", task.get("error"))
        self.assertEqual(len(calls), split)
        self.assertEqual(task["file_pause"], {"completed": split, "total": 22})
        self.assertFalse(analyze(ledger, task_id, session="B").resumable)
        if tamper:
            (root / calls[0]).rmdir()
            self.assertFalse(analyze(ledger, task_id, session="A").resumable)
            return
        self.assertTrue(analyze(ledger, task_id, session="A").resumable)
        harness.run_task([], ledger, goal=command(task_id), domain="FILE", session_id="A",
                         steps=steps, execute_step=effect)
        resumed, = [key for key in ledger.task_ids() if key != task_id]
        result = ledger.load(resumed)
        self.assertEqual(result["state"], "completed", result.get("error"))
        self.assertFalse(analyze(ledger, task_id, session="A").resumable)
        return calls

    def headless(self, root, split):
        goal, steps = self.scenario(root)
        from core.headless import compile_goal
        request = compile_goal(goal, "A", budget=None)
        self.assertEqual(request["plan"]["subtasks"][0]["steps"], steps)
        engine = AutomationEngine(headless=True)
        original = engine.execute
        calls = []

        def dispatch(action, params):
            result = original(action, params)
            calls.append(Path(params["path"]).name)
            return result

        engine.execute = dispatch
        ledger = TaskLedger(root / "ledger")
        with self.assertRaises(LedgerUnavailable):
            execute(request, ledger, "sequence", executor=engine, cancelled=lambda: len(calls) >= split)
        self.assertEqual(len(calls), split)
        result = execute(request, ledger, "sequence", resume=True, executor=engine)
        self.assertEqual(result["status"], "verified")
        return calls

    def test_long_sequence(self):
        for split in (1, 12, 21):
            for adapter in (self.desktop, self.headless):
                with self.subTest(split=split, adapter=adapter.__name__), TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    calls = adapter(root, split)
                    self.assertEqual(calls, [f"fase{i:02}" for i in range(1, 23)])
                    self.assertTrue(all((root / name).is_dir() for name in calls))

    def test_changed_resource_blocks_pause_recovery(self):
        with TemporaryDirectory() as tmp:
            self.desktop(Path(tmp), 12, tamper=True)

    def test_ambiguous_or_unsafe_list_never_uses_shortcut(self):
        from core.file_contracts import explicit_steps
        for names in ("a, A", "a, ../b", "a, CON", "a, b e apague c", "a, b:c",
                      ", ".join("p" + str(i) for i in range(41))):
            self.assertIsNone(explicit_steps(f'Na pasta "C:/base", crie as pastas {names}'))
