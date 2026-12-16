"""Long sequences, free of model calls, with an independently reopened delivery."""
from copy import deepcopy
import os
from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import patch

from openpyxl import load_workbook
from core.automation import AutomationEngine
from core.headless import compile_goal, execute, prepare
from core.task_ledger import LedgerUnavailable, TaskLedger


class InventoryTests(TestCase):
    def fixture(self, copy=False, count=22):
        base = Path(__file__).resolve().parents[1] / "memory" / "test_tmp"
        base.mkdir(parents=True, exist_ok=True)
        root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=base)))
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(root / "local"),
                                     CREATIVE_AIX_ACTION_LOG=str(root / "log.jsonl")))
        ledger = TaskLedger(root / "ledger")
        self.enterContext(patch("core.task_ledger.get_ledger", return_value=ledger))
        names = [f"item{i:02}" for i in range(count)]
        if copy:
            names = [name + ".txt" for name in names]
            (root / "lote").mkdir()
            for name in names:
                (root / name).write_text(name, encoding="utf8")
            task = "copie os arquivos " + ", ".join(names) + " para a subpasta lote"
        else:
            task = "crie as pastas " + ", ".join(names)
        goal = (f'Na pasta "{root}", {task} e salve uma planilha Excel com a lista d'
                + ("os arquivos copiados" if copy else "as pastas"))
        return root, ledger, names, goal

    def verify(self, root, names, copy):
        book_path, = list(root.glob("*.xlsx"))
        book = load_workbook(book_path, read_only=True)
        try:
            self.assertEqual(list(book.active.values), [("Arquivo" if copy else "Pasta",)] + [(n,) for n in names])
        finally:
            book.close()
        for name in names:
            if copy:
                self.assertEqual((root / "lote" / name).read_text(encoding="utf8"), name)
            else:
                self.assertTrue((root / name).is_dir())

    def test_resume_headless(self):
        for copy in (False, True):
            for split in (1, 12, 22):
                with self.subTest(copy=copy, split=split):
                    root, ledger, names, goal = self.fixture(copy)
                    req = compile_goal(goal, "A", budget=None)
                    engine = AutomationEngine(headless=True)
                    original = engine.execute
                    calls = []

                    def dispatch(action, params):
                        result = original(action, params)
                        calls.append(action)
                        return result

                    engine.execute = dispatch
                    with self.assertRaises(LedgerUnavailable):
                        execute(req, ledger, "sequence", executor=engine, cancelled=lambda: len(calls) >= split)
                    self.assertEqual(len(calls), split)
                    self.assertFalse(list(root.glob("*.xlsx")))
                    result = execute(req, ledger, "sequence", executor=engine, resume=True)
                    self.assertTrue(result["goal_verified"])
                    self.assertEqual(calls, ["copy_file" if copy else "create_folder"] * 22 + ["create_workbook"])
                    self.verify(root, names, copy)

    def test_incomplete_or_substituted_plan(self):
        root, ledger, names, goal = self.fixture()
        request = compile_goal(goal, "A", budget=None)
        for mutation in ("omit", "change", "dependency"):
            altered = deepcopy(request)
            files, data = altered["plan"]["subtasks"]
            if mutation == "omit":
                files["steps"].pop()
            elif mutation == "change":
                data["steps"][0]["params"]["manifest"]["sheets"][0]["rows"][1] = ["wrong"]
            else:
                del data["depends_on"]
            with self.assertRaises(ValueError):
                prepare(altered)
        self.assertFalse((root / names[0]).exists())

    def test_desktop_resume(self):
        from desktop.controller import Controller
        from tests.test_task_ledger import ControllerIntegration
        from core.conventional_resume import command
        from unittest.mock import Mock
        harness = ControllerIntegration("test_conventional_requests_run_three_graphs_through_shared_coordinator")
        for copy in (False, True):
            for split in (1, 12, 21):
                with self.subTest(copy=copy, split=split):
                    root, ledger, names, goal = self.fixture(copy)
                    engine = AutomationEngine(headless=True)
                    engine.should_stop = lambda: False
                    engine.authorized_task = goal
                    engine.effect_session = "A"
                    engine.effect_scope = "sequence"
                    calls = []

                    def dispatch(action, params):
                        engine.current_agent = "DATA" if action == "create_workbook" else "FILE"
                        calls.append(action)
                        return engine.execute(action, params)

                    def emit(controller, event, payload=None):
                        if event == "step_start" and payload["step"] == split:
                            self.assertTrue(controller.request_file_pause())

                    agents = {name: Mock(spec=["plan"]) for name in ("FILE", "DATA")}
                    voice = split == 12
                    with patch.object(Controller, "_emit", emit):
                        harness.run_task([], ledger, goal=goal, agents=agents, execute_step=dispatch,
                                         session_id="A", voice=voice)
                    task_id, = ledger.task_ids()
                    task = ledger.load(task_id)
                    self.assertEqual(task["state"], "interrupted", task.get("error"))
                    self.assertEqual(len(calls), split)
                    self.assertFalse(list(root.glob("*.xlsx")))
                    harness.run_task([], ledger, goal=command(task_id), agents=agents,
                                     execute_step=dispatch, session_id="A")
                    resumed, = [key for key in ledger.task_ids() if key != task_id]
                    result = ledger.load(resumed)
                    self.assertEqual(result["state"], "completed", result.get("error"))
                    self.assertTrue(result["goal_verified"])
                    self.assertEqual(calls, ["copy_file" if copy else "create_folder"] * 22 + ["create_workbook"])
                    self.verify(root, names, copy)

    def test_resume_after_published_workbook_with_missing_final_receipt(self):
        root, ledger, names, goal = self.fixture()
        request = compile_goal(goal, "A", budget=None)
        from core.artifact_export import export
        def interrupt(*args, **kwargs):
            export(*args, **kwargs)
            raise OSError("simulated stop after publication")
        with patch("core.artifact_export.export", side_effect=interrupt):
            with self.assertRaisesRegex(LedgerUnavailable, "Entrega"):
                execute(request, ledger, "sequence")
        self.verify(root, names, False)
        with patch("core.artifact_export.export", side_effect=AssertionError("duplicate export")):
            self.assertTrue(execute(request, ledger, "sequence", resume=True)["goal_verified"])
        self.verify(root, names, False)
        with self.assertRaisesRegex(LedgerUnavailable, "concluída"):
            execute(request, ledger, "sequence", resume=True)

    def test_changed_file_blocks_inventory_publication(self):
        root, ledger, names, goal = self.fixture(True)
        request = compile_goal(goal, "A", budget=None)
        engine = AutomationEngine(headless=True)
        original = engine.execute
        def dispatch(action, params):
            result = original(action, params)
            if action == "create_workbook":
                (root / names[0]).write_text("modified", encoding="utf8")
            return result
        engine.execute = dispatch
        with self.assertRaisesRegex(LedgerUnavailable, "Itens ou conteúdo"):
            execute(request, ledger, "sequence", executor=engine)
        self.assertFalse(list(root.glob("*.xlsx")))

    def test_independent_reviews_run_concurrently(self):
        from threading import Barrier
        from core.inventory_plan import parse, review
        root, _, _, goal = self.fixture()
        meet = Barrier(2, timeout=4)
        def observe(*_):
            meet.wait()
            return True
        with patch("agents.file_agent.verify_inventory_files", side_effect=observe), patch(
                "agents.data_agent.verify_inventory_sheet", side_effect=observe):
            self.assertEqual(review(parse(goal), root / "unused.xlsx", lambda: False), (True, True))

    def test_missing_copy_destination_causes_no_effect(self):
        root, ledger, _, goal = self.fixture(True)
        (root / "lote").rmdir()
        request = compile_goal(goal, "A", budget=None)
        from core.artifact_export import ExportRefused
        with self.assertRaises(ExportRefused):
            execute(request, ledger, "sequence")
        self.assertFalse((root / "lote").exists())

    def test_long_markdown_inventory_resumes_with_exactly_once_file_effects(self):
        from desktop.controller import Controller
        from unittest.mock import Mock
        from core.conventional_resume import command
        from tests.test_task_ledger import ControllerIntegration
        harness = ControllerIntegration("test_conventional_requests_run_three_graphs_through_shared_coordinator")
        for copy in (False, True):
            effect = "copy_file" if copy else "create_folder"
            for count, split in ((20, 1), (22, 12), (27, 21), (32, 31), (39, 37)):
                for desktop in (False, True):
                    with self.subTest(copy=copy, desktop=desktop, count=count, split=split):
                        root, ledger, names, original = self.fixture(copy, count)
                        goal = original.replace("uma planilha Excel", "um documento Markdown")
                        req = compile_goal(goal, "A", budget=None)
                        engine = AutomationEngine(headless=True)
                        engine.should_stop = lambda: False
                        engine.authorized_task = goal
                        engine.effect_session = "A"
                        engine.effect_scope = "inventory-md"
                        calls = []
                        original_dispatch = engine.execute

                        def dispatch(action, params):
                            engine.current_agent = "CODE" if action == "create_document" else "FILE"
                            result = original_dispatch(action, params)
                            calls.append(action)
                            return result

                        if desktop:
                            def emit(controller, event, payload=None):
                                if event == "step_start" and payload["step"] == split:
                                    self.assertTrue(controller.request_file_pause())
                            agents = {name: Mock(spec=["plan"]) for name in ("FILE", "CODE")}
                            with patch.object(Controller, "_emit", emit):
                                harness.run_task([], ledger, goal=goal, agents=agents,
                                                 execute_step=dispatch, session_id="A")
                            paused, = ledger.task_ids()
                            self.assertEqual(ledger.load(paused)["state"], "interrupted")
                            self.assertEqual(len(calls), split)
                            self.assertFalse(list(root.glob("*.md")))
                            harness.run_task([], ledger, goal=command(paused), agents=agents,
                                             execute_step=dispatch, session_id="A")
                            resumed, = [key for key in ledger.task_ids() if key != paused]
                            self.assertTrue(ledger.load(resumed)["goal_verified"])
                        else:
                            engine.execute = dispatch
                            with self.assertRaises(LedgerUnavailable):
                                execute(req, ledger, "inventory-md", executor=engine,
                                        cancelled=lambda: len(calls) >= split)
                            self.assertEqual(len(calls), split)
                            self.assertFalse(list(root.glob("*.md")))
                            result = execute(req, ledger, "inventory-md", executor=engine, resume=True)
                            self.assertTrue(result["goal_verified"])
                        self.assertEqual(calls, [effect] * count + ["create_document"])
                        target, = root.glob("*.md")
                        self.assertEqual(target.read_text(encoding="utf8").splitlines(),
                                         ["# Inventário", "", *("- " + name for name in names)])
