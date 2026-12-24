"""Abrir, criar documento e escrever em pedidos separados, num Bloco de Notas com várias abas (simulado).

Reproduz o caso de 23/12: o app abria a aba nova, a conversa guardava a anterior e o "escreva ..." era recusado.
"""
import unittest
from contextlib import contextmanager
from unittest.mock import patch

from agents.desktop_agent import continue_steps
from core.automation import AutomationEngine
from core.chat_targets import blank_document_request, continued_literal
from core.effect_observation import EffectObserver
from core.goal import Goal, assess
from core.observer import observe
from core.run_context import RunContext
from core.session import Session
from desktop.controller_reply import step_reply

HWND = 42


class Notepad:
    """Janela única com abas. Cada aba tem identidade própria e texto."""

    def __init__(self):
        self.tabs = {1: "anotações antigas", 2: "rascunho"}
        self.selected = 1
        self.next_id = 3

    def identity(self, _hwnd=HWND):
        return {"pid": 7, "started": 1.0, "runtime_id": [self.selected]}

    def state(self, _hwnd=HWND):
        # O Win11 devolve quebras como "\r"
        return {"pid": 7, "started": 1.0, "runtime_id": [500 + self.selected], "tab": self.identity(),
                "text": self.tabs[self.selected].replace("\n", "\r")}

    def ids(self, _hwnd=HWND):
        return {(tab,) for tab in self.tabs}

    def new_tab(self, *_):
        self.tabs[self.next_id] = ""
        self.selected = self.next_id
        self.next_id += 1

    def title(self, _hwnd=HWND):
        text = self.tabs[self.selected]
        return ("Sem título" if not text else "*" + text[:12]) + " - Bloco de Notas"

    def paste(self, _hwnd, text):
        self.tabs[self.selected] += text
        return True


@contextmanager
def desktop(pad):
    with patch("core.desktop_identity.selected_tab", side_effect=pad.identity), \
         patch("core.desktop_identity.document_state", side_effect=pad.state), \
         patch("core.desktop_identity.tab_ids", side_effect=pad.ids), \
         patch("core.automation._activate_hwnd", side_effect=pad.title), \
         patch("core.automation._window_title", side_effect=pad.title), \
         patch("core.automation._app_windows", return_value=[HWND]), \
         patch("core.automation._is_front", return_value=True), \
         patch("core.automation._paste_front", side_effect=pad.paste), \
         patch("core.automation._app_window", create=True, return_value=(HWND, "x")), \
         patch("core.observer._app_window", return_value=(HWND, "Bloco de Notas")), \
         patch("core.observer._foreground", return_value=(HWND, "Bloco de Notas")), \
         patch("core.automation.pyautogui.hotkey", side_effect=pad.new_tab), \
         patch("core.automation.time.sleep"):
        yield


def engine_for(session):
    engine = AutomationEngine(headless=True)
    engine.document_tabs = {v["hwnd"]: v["tab_identity"] for v in session.apps.values()
                            if v.get("hwnd") and v.get("tab_identity")}
    return engine


def cont_of(session):
    return {"type": "app", "key": "notepad", **session.apps["notepad"]}


class ThreeTurns(unittest.TestCase):
    def opened(self, pad):
        """Turno 1, "abra meu bloco de notas": a aba que estava na frente fica na conversa."""
        session = Session()
        with desktop(pad):
            observe("DESKTOP", {"app": "bloco de notas"}, {}, session)
        session.focus = "app:notepad"
        self.assertEqual(session.apps["notepad"]["tab_identity"]["runtime_id"], [1])
        return session

    def run_steps(self, pad, session, request, steps):
        """Executa como o controller: observa, mede o efeito e anota a sessão."""
        engine = engine_for(session)
        engine.authorized_task = request
        engine.current_agent = "DESKTOP"
        run = RunContext(request, lambda: False)
        run.effect_observer = EffectObserver(engine)
        rows = []
        for step in steps:
            rows.append(run.execute_step("DESKTOP", step["action"], dict(step["params"]),
                                         lambda params, action=step["action"]: engine.execute(action, params),
                                         authorize_patch=lambda _: False, allow_directory=lambda _: False))
            run.evidence.append(rows[-1])          # o recibo já é gravado por execute_step
            if not rows[-1]["success"]:
                break
        observe("DESKTOP", {"app": "notepad", "continue": cont_of(session),
                            "text": next((s["params"].get("text", "") for s in steps), "")},
                {}, session, written=engine.written)
        return run, rows

    def blank_then_write(self, pad):
        session = self.opened(pad)
        blank = "no Bloco de Notas já aberto, abrir um novo documento em branco"
        with desktop(pad):
            steps = continue_steps(cont_of(session), blank, {})
            self.assertEqual([s["action"] for s in steps], ["focus_window", "blank_document"])
            run, rows = self.run_steps(pad, session, blank, steps)
        self.assertTrue(all(r["success"] for r in rows), rows)
        self.assertTrue(assess(run, True).goal_verified)
        self.assertEqual(session.apps["notepad"]["tab_identity"]["runtime_id"], [3],
                         "a conversa passa a mirar a aba que o app abriu")
        return session

    def test_the_tab_opened_by_the_app_receives_the_next_text_exactly_once(self):
        pad = Notepad()
        session = self.blank_then_write(pad)
        write = "no Bloco de Notas já aberto, escrever o texto 'Ola mundo'"
        with desktop(pad):
            steps = continue_steps(cont_of(session), write, {"text": "Ola mundo"})
            run, rows = self.run_steps(pad, session, write, steps)
        self.assertTrue(all(r["success"] for r in rows), rows)
        self.assertEqual(pad.tabs, {1: "anotações antigas", 2: "rascunho", 3: "Ola mundo"})
        outcome = assess(run, True)
        self.assertTrue(outcome.goal_verified, outcome)

    def test_a_tab_switched_by_the_person_is_still_refused_with_a_clear_reason(self):
        pad = Notepad()
        session = self.blank_then_write(pad)
        pad.selected = 1                       # a pessoa trocou de aba entre os pedidos
        write = "escreva Ola mundo"
        with desktop(pad):
            steps = continue_steps(cont_of(session), write, {"text": "Ola mundo"})
            run, rows = self.run_steps(pad, session, write, steps)
        self.assertFalse(rows[-1]["success"])
        self.assertIs(rows[-1].get("effect_started"), False)
        self.assertEqual(pad.tabs, {1: "anotações antigas", 2: "rascunho", 3: ""}, "nada foi digitado")
        turn = {}
        step_reply(turn, rows[-1], "")
        self.assertIn("aba ativa não é a que esta conversa usava", turn["say"])
        self.assertIn("continua aberta", turn["say"])
        self.assertFalse(assess(run, False).success)

    def test_duplicated_text_is_never_reported_as_proven(self):
        pad = Notepad()
        session = self.blank_then_write(pad)
        write = "escreva Ola mundo"
        with desktop(pad):
            steps = continue_steps(cont_of(session), write, {"text": "Ola mundo"})
            with patch("core.automation._paste_front", side_effect=lambda h, t: pad.paste(h, t + t)):
                run, rows = self.run_steps(pad, session, write, steps)
        self.assertFalse(rows[-1]["success"])
        self.assertEqual(rows[-1]["status"], "uncertain")
        self.assertFalse(assess(run, False).goal_verified)

    def test_the_pilot_that_opens_a_tab_also_rebinds_it(self):
        pad = Notepad()
        session = self.opened(pad)

        class Pilot:
            def __init__(self, **_):
                pass

            def run(self, *_, **__):
                pad.new_tab()
                return {"ok": True, "status": "done", "trail": ["press ctrl+n"], "result": "feito", "say": "feito"}

        with desktop(pad), patch("core.app_pilot.AppPilot", Pilot):
            engine = engine_for(session)
            engine._app_task({"goal": "abra um documento", "hwnd": HWND, "title": "Bloco de Notas"})
            observe("DESKTOP", {"app": "notepad", "continue": cont_of(session)}, {}, session,
                    written=engine.written)
        self.assertEqual(session.apps["notepad"]["tab_identity"]["runtime_id"], [3])

    def test_a_pilot_that_did_nothing_keeps_the_remembered_tab(self):
        pad = Notepad()
        session = self.opened(pad)

        class Idle:
            def __init__(self, **_):
                pass

            def run(self, *_, **__):
                pad.selected = 2                # a pessoa trocou enquanto o piloto só olhava
                return {"ok": True, "status": "done", "trail": [], "result": "nada a fazer", "say": ""}

        with desktop(pad), patch("core.app_pilot.AppPilot", Idle):
            engine = engine_for(session)
            engine._app_task({"goal": "confira", "hwnd": HWND, "title": "Bloco de Notas"})
            self.assertIsNone(engine.written)


class Requests(unittest.TestCase):
    def test_only_a_request_for_a_new_or_blank_document_takes_the_direct_route(self):
        for said, new in (("abra um documento em branco", False),
                          ("Abra um novo documento em branco.", True),
                          ("no Bloco de Notas já aberto, abrir um novo documento em branco", True),
                          ("crie uma nova aba", True),
                          ("abre uma aba nova no bloco de notas", True),
                          ("abra um documento vazio, por favor", False)):
            with self.subTest(said=said):
                self.assertEqual(blank_document_request(said), {"new": new})
        for said in ("abra um documento", "abra o documento em branco que eu salvei ontem",
                     "abra um documento em branco e escreva oi", "crie um documento novo sobre gatos",
                     "crie um novo arquivo de texto na pasta Projetos", "apague o documento em branco"):
            with self.subTest(said=said):
                self.assertIsNone(blank_document_request(said))

    def test_the_literal_to_check_comes_from_the_request_itself(self):
        for said, literal in (("escreva Ola mundo", "Ola mundo"),
                              ("no Bloco de Notas já aberto, escrever o texto 'Ola mundo'", "Ola mundo"),
                              ("digite: bom dia por favor", "bom dia"),
                              ("escreva “linha um”", "linha um")):
            with self.subTest(said=said):
                self.assertEqual(continued_literal(said), literal)
        self.assertEqual(continued_literal("abra o bloco de notas"), "")
        for said in ("escreva um poema sobre o mar", "escreva sobre gatos", "digite minha lista de compras"):
            with self.subTest(composed=said):
                self.assertEqual(continued_literal(said), "")
        self.assertEqual(continued_literal("escreva o texto um dia de cada vez"), "um dia de cada vez")

    def test_file_deliveries_are_not_turned_into_editor_goals(self):
        for said in ("escreva um relatório em PDF sobre vendas", "escreva vendas do mês em um arquivo pdf",
                     r"escreva oi no arquivo C:\dados\nota.txt"):
            with self.subTest(said=said):
                self.assertNotEqual(Goal.parse(said).intent, "editor_literal")
        self.assertEqual(Goal.parse("escreva Ola mundo").intent, "editor_literal")


if __name__ == "__main__":
    unittest.main()
