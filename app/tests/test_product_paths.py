"""Nome do produto nas pastas da pessoa e destino dos projetos decidido pelo host."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import product_paths
from core.artifact_builder import build_project, project_target

BASE = Path(__file__).resolve().parents[1] / "memory" / "test_tmp"   # fora de AppData, como a pasta de uma pessoa
MANIFEST = {"name": "calc", "files": [{"path": "calc.py", "content": "def soma(a, b):\n    return a + b\n"}]}


def sandbox():
    BASE.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=BASE)


class LegacyFolderMigration(unittest.TestCase):
    def setUp(self):
        # O gate define a trava; estes testes exercitam a migração em pastas descartáveis
        guard = patch.dict(os.environ, {"CREATIVE_AIX_NO_LEGACY_MIGRATION": ""})
        guard.start()
        self.addCleanup(guard.stop)

    def homes(self, root):
        return patch.multiple(product_paths, _documents=lambda: root / "Docs", _local=lambda: root / "Local")

    def test_old_folder_is_renamed_once_and_nothing_is_copied_or_lost(self):
        with sandbox() as tmp, self.homes(Path(tmp)):
            root = Path(tmp)
            old = root / "Docs" / "AI Farm Agent" / "Cérebro"
            old.mkdir(parents=True)
            (old / "nota.md").write_text("minha nota", encoding="utf-8")
            self.assertEqual(product_paths.documents_home(), root / "Docs" / "AI Farm Agent")   # ler não migra
            rows = product_paths.migrate_legacy_folders()
            self.assertEqual([r["state"] for r in rows], ["migrated", "nothing"])
            self.assertEqual((root / "Docs" / "Creative AIx" / "Cérebro" / "nota.md").read_text(encoding="utf-8"), "minha nota")
            self.assertFalse((root / "Docs" / "AI Farm Agent").exists())
            self.assertEqual(product_paths.documents_home(), root / "Docs" / "Creative AIx")
            self.assertEqual(product_paths.migrate_legacy_folders()[0]["state"], "nothing")    # idempotente

    def test_tests_and_gate_never_migrate_real_folders(self):
        with sandbox() as tmp, self.homes(Path(tmp)), patch.dict(os.environ, {"CREATIVE_AIX_NO_LEGACY_MIGRATION": "1"}):
            (Path(tmp) / "Docs" / "AI Farm Agent").mkdir(parents=True)
            self.assertEqual({r["state"] for r in product_paths.migrate_legacy_folders()}, {"disabled"})
            self.assertTrue((Path(tmp) / "Docs" / "AI Farm Agent").is_dir())

    def test_both_folders_are_never_merged(self):
        with sandbox() as tmp, self.homes(Path(tmp)):
            root = Path(tmp)
            (root / "Docs" / "AI Farm Agent").mkdir(parents=True)
            (root / "Docs" / "Creative AIx").mkdir(parents=True)
            self.assertEqual(product_paths.migrate_legacy_folders()[0]["state"], "both_exist")
            self.assertTrue((root / "Docs" / "AI Farm Agent").is_dir())

    def test_junction_is_not_renamed(self):
        import _winapi
        with sandbox() as tmp, self.homes(Path(tmp)):
            root = Path(tmp)
            (root / "alvo").mkdir()
            (root / "Docs").mkdir()
            _winapi.CreateJunction(str(root / "alvo"), str(root / "Docs" / "AI Farm Agent"))
            self.assertEqual(product_paths.migrate_legacy_folders()[0]["state"], "refused_link_or_file")
            os.rmdir(root / "Docs" / "AI Farm Agent")


class ProjectDestination(unittest.TestCase):
    def test_requested_folder_rules(self):
        with sandbox() as tmp:
            root = Path(tmp)
            self.assertEqual(project_target("calc", str(root / "nova")), root / "nova")      # ainda não existe
            (root / "vazia").mkdir()
            self.assertEqual(project_target("calc", str(root / "vazia")), root / "vazia")    # vazia: usa ela
            (root / "cheia").mkdir()
            (root / "cheia" / "meu.txt").write_text("x", encoding="utf-8")
            self.assertEqual(project_target("calc", str(root / "cheia")), root / "cheia" / "calc")
            (root / "cheia" / "calc").mkdir()
            self.assertEqual(project_target("calc", str(root / "cheia")), root / "cheia" / "calc (2)")

    def test_refused_destinations(self):
        app = Path(__file__).resolve().parents[1]
        for bad in ("C:\\Windows\\proj", "\\\\servidor\\share\\proj", str(app / "novo"),
                    os.path.join(os.environ.get("LOCALAPPDATA", "C:\\x"), "proj"), "C:\\nao\\existe\\proj"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                project_target("calc", bad)

    def test_default_has_no_random_suffix(self):
        with sandbox() as tmp, patch("core.artifact_builder._default_root", return_value=Path(tmp) / "Creative AIx"):
            first = build_project(MANIFEST, folder=project_target("calc"))
            second = build_project(MANIFEST, folder=project_target("calc"))
            self.assertEqual(Path(first["artifacts"]["folder"]).name, "calc")
            self.assertEqual(Path(second["artifacts"]["folder"]).name, "calc (2)")

    def test_folder_that_filled_up_after_the_decision_is_not_written(self):
        with sandbox() as tmp:
            target = Path(tmp) / "alvo"
            target.mkdir()
            decided = project_target("calc", str(target))
            (target / "chegou.txt").write_text("x", encoding="utf-8")
            with self.assertRaises(ValueError):
                build_project(MANIFEST, folder=decided)
            self.assertEqual(sorted(p.name for p in target.iterdir()), ["chegou.txt"])


class HeadlessProjectInRequestedFolder(unittest.TestCase):
    def run_goal(self, goal, params):
        from core.headless import execute
        from core.lab_budget import Budget
        from core.task_ledger import TaskLedger
        request = {"goal": goal, "session": "s", "plan": {"subtasks": [
            {"agent": "CODE", "task": goal, "steps": [{"action": "create_project", "params": params}]}]}}
        ledger = TaskLedger(Path(self.tmp) / "ledger")
        env = {"CREATIVE_AIX_ACTION_LOG": str(Path(self.tmp) / "a.jsonl"), "LOCALAPPDATA": str(Path(self.tmp) / "local")}
        with patch.dict(os.environ, env), patch("core.task_ledger.get_ledger", return_value=ledger):
            return execute(request, ledger, "t1", budget=Budget(0, 600, 0, 0, lambda: False))

    def test_project_is_created_and_verified_in_the_requested_folder(self):
        with sandbox() as self.tmp:
            target = Path(self.tmp) / "calc"
            result = self.run_goal(f'Crie um projeto Python na pasta "{target}" com calc.py', {"manifest": MANIFEST})
            self.assertEqual(result["status"], "verified")
            self.assertEqual((target / "calc.py").read_text(encoding="utf-8"), MANIFEST["files"][0]["content"])

    def test_plan_cannot_choose_the_folder(self):
        with sandbox() as self.tmp:
            with self.assertRaises(ValueError):
                self.run_goal("Crie um projeto Python", {"manifest": MANIFEST, "_project_folder": "C:\\Windows"})


if __name__ == "__main__":
    unittest.main()
