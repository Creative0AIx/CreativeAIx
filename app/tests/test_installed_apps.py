"""Abrir programas instalados (core/installed_apps.py): o nome do programa não é confundido com pasta."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core import installed_apps
from core.paths import is_open_folder_request

APPS = [("GitHub Desktop", "com.squirrel.GitHubDesktop.GitHubDesktop"),
        ("Navegador Opera", "OperaSoftware.OperaWebBrowser.1"),
        ("Fotos", "Microsoft.Windows.Photos_8wekyb3d8bbwe!App"),
        ("Docker Desktop", "Docker.DockerForWindows.Settings"),
        ("Visual Studio Code", "Microsoft.VisualStudioCode"),
        ("Git Bash", "{6D809377}\\Git\\git-bash.exe"),
        ("Documentation for Desktop Apps", "{7C5A40EF}\\Shortcuts\\DesktopAppsDocumentation.url"),
        ("Uninstall Node", "{7C5A40EF}\\node\\uninstall.exe")]


def catalog(apps=APPS):
    return installed_apps.Catalog(lambda: apps)


class FolderTests(unittest.TestCase):
    def test_program_names_with_folder_words_are_not_folders(self):
        for said in ("abra o github desktop", "abra meu github desktop", "abra o app do github desktop",
                     "abrir o docker desktop", "abra o google fotos", "abra o app fotos",
                     "abra a área de trabalho remota", "abra o claude desktop"):
            self.assertFalse(is_open_folder_request(said), said)

    def test_folders_keep_working(self):
        for said in ("abra a área de trabalho", "abra o desktop", "abre o desktop pra mim", "abra meus documentos",
                     "abra downloads", "abra os downloads de hoje", "mostre minhas imagens",
                     "abra o explorador em downloads", "abra a pasta projetos dentro de documentos"):
            self.assertTrue(is_open_folder_request(said), said)


class CatalogTests(unittest.TestCase):
    def test_finds_by_the_way_people_ask(self):
        source = catalog()
        for said, expected in (("o meu app do GitHub Desktop, por favor", "GitHub Desktop"), ("githubdesktop", "GitHub Desktop"),
                               ("git hub desktop", "GitHub Desktop"), ("o opera", "Navegador Opera"),
                               ("o docker", "Docker Desktop"), ("as fotos", "Fotos")):
            self.assertEqual([name for name, _ in source.find(said)], [expected], said)

    def test_does_not_guess_partial_or_documentation_entries(self):
        source = catalog()
        for said in ("o desktop", "git", "studio", "documentation for desktop apps", "node"):
            self.assertEqual(source.find(said), [], said)

    def test_only_listed_ids_are_launched(self):
        with mock.patch("subprocess.Popen") as popen:
            self.assertFalse(installed_apps.launch("cmd.exe /c del x", source=catalog()))
            popen.assert_not_called()
            self.assertTrue(installed_apps.launch("com.squirrel.GitHubDesktop.GitHubDesktop", source=catalog()))
        self.assertEqual(popen.call_args.args[0],
                         ["explorer.exe", "shell:AppsFolder\\com.squirrel.GitHubDesktop.GitHubDesktop"])

    def test_unreadable_list_is_unknown_not_empty(self):
        def broken():
            raise OSError("powershell")
        self.assertIsNone(installed_apps.Catalog(broken).apps())


class RouteTests(unittest.TestCase):
    def test_opens_the_installed_program_without_a_model(self):
        from agents import maestro
        with mock.patch.object(installed_apps, "catalog", return_value=catalog()):
            for said in ("abra o github desktop", "Abre meu GitHub Desktop.", "inicie o app do github desktop"):
                plan = maestro.shortcut_open_plan(said)
                self.assertIsNotNone(plan, said)
                sub = plan["subtasks"][0]
                self.assertEqual((sub["agent"], sub["params"]["app_name"]), ("DESKTOP", "GitHub Desktop"), said)

    def test_unknown_or_compound_requests_go_to_the_planner(self):
        from agents import maestro
        source = catalog()
        for said in ("abra o programa zxqv", "abra o github desktop e faça um commit"):
            self.assertIsNone(maestro.fast_installed_app_plan(said, catalog=source), said)

    def test_agent_opens_by_identifier(self):
        from agents.desktop_agent import DesktopAgent
        steps = DesktopAgent().plan({"task": "abrir GitHub Desktop",
                                     "params": {"app_name": "GitHub Desktop", "app_id": "com.squirrel.GitHubDesktop.GitHubDesktop"}})["steps"]
        self.assertEqual((steps[0]["action"], steps[0]["params"]["app_id"]),
                         ("app_search", "com.squirrel.GitHubDesktop.GitHubDesktop"))


class AutomationTests(unittest.TestCase):
    def engine(self):
        from core import automation as a
        engine = a.AutomationEngine.__new__(a.AutomationEngine)
        engine.dry_run, engine._expect, engine._target_hwnd, engine._user_message = False, None, None, ""
        return engine

    def test_program_outside_the_list_is_not_typed_into_start(self):
        from core import automation as a
        with mock.patch.object(a.installed_apps, "catalog", return_value=catalog()), \
                mock.patch.object(a.pyautogui, "press") as press:
            result = self.engine()._app_search({"name": "Programa Inexistente"})
        self.assertTrue(result.startswith("❌"), result)
        press.assert_not_called()


class ReplyTests(unittest.TestCase):
    def test_opened_folder_reply_says_what_was_opened(self):
        from desktop.controller_reply import step_reply
        turn = {"say": "", "summary": ""}
        step_reply(turn, {"action": "open_path", "success": True, "params": {"path": os.path.expanduser("~")},
                          "result": "📂 aberto"}, "")
        self.assertTrue(turn["say"].startswith("Abri a pasta "), turn)


if __name__ == "__main__":
    unittest.main()
