"""O navegador escolhido pela pessoa: "abra meu Opera" → "entre no YouTube" abre no Opera (simulado).

Reproduz o caso de 23/12, em que o site abria no navegador de teste, sem login, no lugar do Opera.
"""
import json
import unittest
from unittest.mock import patch

from agents.web_agent import WebAgent
from core import quick_routes, user_browser
from core.action_policy import authorize
from core.automation import AutomationEngine
from core.effect_observation import EffectObserver
from core.goal import assess, receipt
from core.observer import observe
from core.run_context import RunContext
from core.session import Session

OPERA = r"C:\fixture\Opera\opera.exe"


def opened_opera(session):
    """O passo DESKTOP de "abra meu Opera": a janela do navegador ficou na frente."""
    with patch("core.observer._app_window", return_value=(7, "Discagem Rápida - Opera")), \
         patch("core.observer._foreground", return_value=(7, "Discagem Rápida - Opera")), \
         patch("core.observer.observe_web", return_value=False):
        observe("DESKTOP", {"app": "opera"}, {}, session)


def web_plan(subtask):
    with patch("agents.base_agent.get_client"):
        return WebAgent().plan(subtask)


class Requests(unittest.TestCase):
    def test_only_a_request_to_open_a_site_is_recognized(self):
        for said, expected in (
                ("entre no youtube", ("https://www.youtube.com", "")),
                ("abra o x no opera", ("https://x.com", "opera")),
                ("Abrir o site do X (Twitter) no navegador Opera, que já está aberto.", ("https://x.com", "opera")),
                ("No navegador Opera, que já está aberto, abra o site do X (Twitter).", ("https://x.com", "opera")),
                ("abra o GitHub.com/Abc no Google Chrome", ("https://GitHub.com/Abc", "chrome")),
                ("abre o gmail pra mim", ("https://mail.google.com", ""))):
            with self.subTest(said=said):
                found = user_browser.open_site_request(said)
                self.assertEqual((found["url"], found["browser"]), expected)
        for said in ("abra meu opera", "abra o excel", "abre a pasta downloads", "abra o bloco de notas",
                     "abra o youtube e pesquise gatos", "abra o instagram e o facebook"):
            with self.subTest(said=said):
                self.assertIsNone(user_browser.open_site_request(said))


class Conversation(unittest.TestCase):
    def test_the_chosen_browser_is_kept_and_restored(self):
        session = Session()
        opened_opera(session)
        self.assertEqual(session.browser, "opera")
        saved = json.loads(json.dumps(session.to_dict()))
        restored = Session()
        restored.load(saved)
        self.assertEqual(restored.browser, "opera")
        restored.load({**saved, "browser": r"C:\qualquer\programa.exe"})   # arquivo adulterado não escolhe programa
        self.assertEqual(restored.browser, "")

    def test_next_request_opens_in_the_chosen_browser_without_a_model(self):
        session = Session()
        opened_opera(session)
        with patch("core.user_browser.find", return_value=OPERA):
            plan, _ = quick_routes.direct_plan("entre no youtube", session)
        self.assertEqual(plan["fast_path"], "navegador_do_usuario")
        sub = plan["subtasks"][0]
        steps = web_plan(sub)["steps"]
        self.assertEqual([(s["action"], s["params"]) for s in steps],
                         [("open_url", {"url": "https://www.youtube.com", "browser": "opera"})])
        self.assertEqual(authorize("WEB", "entre no youtube", "open_url", steps[0]["params"]), "")

    def test_without_a_choice_the_shortcut_uses_the_persons_default_browser(self):
        self.assertIsNone(quick_routes.direct_plan("entre no youtube", Session())[0])
        steps = web_plan({"task": "abrir YouTube",
                          "params": {"url": "https://www.youtube.com", "action_type": "open"}})["steps"]
        self.assertEqual(steps[0]["action"], "open_url", "nunca o navegador de teste para só abrir um site")
        self.assertEqual(steps[0]["params"]["browser"], "")

    def test_a_missing_browser_is_asked_about_not_replaced(self):
        with patch("core.user_browser.find", return_value=""):
            plan, _ = quick_routes.direct_plan("abra o youtube no vivaldi", Session())
        self.assertTrue(plan["needs_clarification"])
        self.assertIn("Vivaldi", plan["question"])

    def test_a_task_that_needs_reading_stays_in_the_same_browser_window(self):
        with patch("core.user_browser.window_of", return_value=7):
            steps = web_plan({"task": "abra o gmail e clique no primeiro e-mail",
                              "params": {"browser": "opera"}})["steps"]
        self.assertEqual([s["action"] for s in steps], ["open_url", "browser_task"])
        self.assertEqual(steps[0]["params"]["browser"], "opera")
        self.assertEqual(steps[1]["params"]["resume"]["hwnd"], 7)


class Opening(unittest.TestCase):
    def run_step(self, shown):
        engine = AutomationEngine(headless=True)
        engine.authorized_task, engine.current_agent = "entre no youtube", "WEB"
        run = RunContext("entre no youtube", lambda: False)
        run.effect_observer = EffectObserver(engine)
        params = {"url": "https://www.youtube.com", "browser": "opera"}
        with patch("core.user_browser.find", return_value=OPERA), \
             patch("core.user_browser.shows", return_value=shown), \
             patch("core.user_browser.wait_for_page", return_value=shown), \
             patch("core.automation.subprocess.Popen") as popen, \
             patch("webbrowser.open_new_tab") as fallback:
            row = run.execute_step("WEB", "open_url", params, lambda p: engine.execute("open_url", p),
                                   authorize_patch=lambda _: False, allow_directory=lambda _: False)
        run.evidence.append(row)
        popen.assert_called_once_with([OPERA, "https://www.youtube.com"])
        fallback.assert_not_called()
        return run, row

    def test_the_page_shown_in_the_browser_is_the_proof(self):
        run, row = self.run_step(True)
        self.assertTrue(row["success"], row)
        self.assertEqual(row["independent_check"]["method"], "user_browser_page")
        self.assertIn("Opera", row["result"])
        self.assertEqual(run._receipts, [receipt(row)])
        self.assertTrue(assess(run, True).verified)

    def test_an_unconfirmed_page_is_uncertain_not_failed_nor_done(self):
        run, row = self.run_step(False)
        self.assertEqual(row["status"], "uncertain")
        self.assertIn("não confirmei", row["result"])
        self.assertEqual(assess(run, False).outcome, "uncertain")

    def test_a_missing_browser_opens_nothing(self):
        engine = AutomationEngine(headless=True)
        engine.authorized_task, engine.current_agent = "x", "WEB"
        with patch("core.user_browser.find", return_value=""), \
             patch("core.automation.subprocess.Popen") as popen, patch("webbrowser.open_new_tab") as fallback:
            row = engine.execute("open_url", {"url": "https://x.com", "browser": "opera"})
        self.assertFalse(row["success"])
        popen.assert_not_called()
        fallback.assert_not_called()


if __name__ == "__main__":
    unittest.main()
