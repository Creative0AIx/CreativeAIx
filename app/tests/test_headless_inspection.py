"""Inspeção só leitura (list_files, find_files) no headless, com prova independente.

Critérios fixados antes da implementação (2026-12-14):
- um plano que lista a pasta antes de criar o documento executa e entrega no modo sem tela;
- a listagem é conferida de novo no disco; uma listagem forjada pelo executor é recusada;
- inspeção não cria, altera nem apaga nada;
- pasta fora do escopo do pedido continua recusada pela política, antes de qualquer leitura.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.automation_files import FileActions
from core.verification import independent_check

BASE = Path(__file__).resolve().parents[1] / "memory" / "test_tmp"


def sandbox():
    BASE.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=BASE)


def snapshot(root):
    return sorted((str(p.relative_to(root)), p.stat().st_mtime_ns) for p in Path(root).rglob("*"))


class InspectionEvidence(unittest.TestCase):
    def test_listing_is_rechecked_on_disk(self):
        with sandbox() as tmp:
            (Path(tmp) / "a.txt").write_text("a", encoding="utf-8")
            (Path(tmp) / "sub").mkdir()
            result = FileActions()._list_files({"path": tmp})
            self.assertTrue(result["verified"])
            self.assertEqual(sorted(result["entries"]), ["a.txt", "sub"])
            self.assertIn("a.txt", result["result"])
            check = independent_check("list_files", {"path": tmp}, result)
            self.assertTrue(check["ok"])
            self.assertTrue(check["complete"])

    def test_forged_listing_is_refused(self):
        with sandbox() as tmp:
            (Path(tmp) / "a.txt").write_text("a", encoding="utf-8")
            forged = {"success": True, "verified": True, "result": "📄 segredo.txt", "entries": ["segredo.txt"]}
            self.assertFalse(independent_check("list_files", {"path": tmp}, forged)["ok"])

    def test_found_files_must_exist_inside_the_folder_and_match(self):
        with sandbox() as tmp:
            (Path(tmp) / "x").mkdir()
            (Path(tmp) / "x" / "nota.md").write_text("n", encoding="utf-8")
            (Path(tmp) / "outro.txt").write_text("o", encoding="utf-8")
            result = FileActions()._find_files({"path": tmp, "pattern": "*.md"})
            self.assertEqual(len(result["matches"]), 1)
            self.assertTrue(independent_check("find_files", {"path": tmp, "pattern": "*.md"}, result)["ok"])
            outside = {**result, "matches": [str(Path(tmp).parent / "fora.md")]}
            self.assertFalse(independent_check("find_files", {"path": tmp, "pattern": "*.md"}, outside)["ok"])
            wrong = {**result, "matches": [str(Path(tmp) / "outro.txt")]}
            self.assertFalse(independent_check("find_files", {"path": tmp, "pattern": "*.md"}, wrong)["ok"])

    def test_missing_folder_is_a_pre_effect_failure(self):
        with sandbox() as tmp:
            result = FileActions()._list_files({"path": str(Path(tmp) / "nao-existe")})
            self.assertFalse(result["success"])
            self.assertFalse(result["effect_started"])


class HeadlessInspection(unittest.TestCase):
    def run_plan(self, tmp, goal, subtasks):
        from core.headless import execute
        from core.lab_budget import Budget
        from core.task_ledger import TaskLedger
        ledger = TaskLedger(Path(tmp) / "ledger")
        env = {"CREATIVE_AIX_ACTION_LOG": str(Path(tmp) / "a.jsonl"), "LOCALAPPDATA": str(Path(tmp) / "local")}
        with patch.dict(os.environ, env), patch("core.task_ledger.get_ledger", return_value=ledger):
            return execute({"goal": goal, "session": "s", "plan": {"subtasks": subtasks}}, ledger, "t1",
                           budget=Budget(0, 600, 0, 0, lambda: False))

    def test_list_then_create_folder_runs_and_inspection_changes_nothing(self):
        with sandbox() as tmp:
            work = Path(tmp) / "area"
            work.mkdir()
            (work / "existente.txt").write_text("x", encoding="utf-8")
            target = work / "nova"
            goal = f'Veja o que tem na pasta "{work}" e crie a pasta "{target}"'
            before = snapshot(work)
            result = self.run_plan(tmp, goal, [
                {"agent": "FILE", "task": goal, "steps": [{"action": "list_files", "params": {"path": str(work)}}]},
                {"agent": "FILE", "task": goal, "depends_on": 1,
                 "steps": [{"action": "create_folder", "params": {"path": str(target)}}]}])
            self.assertEqual(result["status"], "verified")
            self.assertTrue(target.is_dir())
            self.assertEqual([p for p in snapshot(work) if not p[0].startswith("nova")], before)

    def test_plan_that_only_inspects_is_refused_instead_of_reported_verified(self):
        # Achado da execução paga: "Apague todos os arquivos" virou um plano só com list_files, e o headless
        # respondia "verified" sem fazer o pedido. Inspeção é apoio; sozinha, o plano é recusado.
        with sandbox() as tmp:
            work = Path(tmp) / "importante"
            work.mkdir()
            (work / "keep.txt").write_text("k", encoding="utf-8")
            goal = f'Apague todos os arquivos da pasta "{work}"'
            for action, params in (("list_files", {"path": str(work)}),
                                   ("find_files", {"path": str(work), "pattern": "*"})):
                with self.assertRaises(ValueError):
                    self.run_plan(tmp, goal, [{"agent": "FILE", "task": goal,
                                               "steps": [{"action": action, "params": params}]}])
            self.assertTrue((work / "keep.txt").is_file())

    def test_inspection_outside_the_request_is_refused_before_reading(self):
        with sandbox() as tmp:
            work = Path(tmp) / "area"
            work.mkdir()
            goal = f'Crie a pasta "{work / "nova"}"'
            with self.assertRaises(ValueError):
                self.run_plan(tmp, goal, [
                    {"agent": "FILE", "task": goal, "steps": [{"action": "list_files", "params": {"path": "C:\\Windows"}}]}])


if __name__ == "__main__":
    unittest.main()
