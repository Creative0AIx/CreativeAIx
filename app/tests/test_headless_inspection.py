"""Inspeção só leitura (list_files, find_files): prova independente no app e decisão de rollback no headless.

Critérios fixados antes da implementação (2026-12-14):
- a listagem é conferida de novo no disco, e uma listagem forjada pelo executor é recusada;
- inspeção não cria, altera nem apaga nada.
A ativação no headless (commit 2524f04) foi medida e revertida: ver docs/architecture/eval-real-tasks.md.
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


class HeadlessInspectionRolledBack(unittest.TestCase):
    """A ativação no headless foi medida e revertida (eval-real-tasks.md): sem ganho para o nano.

    Este teste fixa a decisão: o headless recusa a inspeção antes de qualquer leitura e nomeia a ação.
    """

    def test_headless_refuses_inspection_and_names_the_action(self):
        from core.headless import prepare
        with sandbox() as tmp:
            goal = f'Veja a pasta "{tmp}" e crie a pasta "{Path(tmp) / "nova"}"'
            for action, params in (("list_files", {"path": tmp}), ("find_files", {"path": tmp, "pattern": "*"})):
                with self.assertRaisesRegex(ValueError, action):
                    prepare({"goal": goal, "session": "s", "plan": {"subtasks": [
                        {"agent": "FILE", "task": goal, "steps": [{"action": action, "params": params}]}]}})


if __name__ == "__main__":
    unittest.main()
