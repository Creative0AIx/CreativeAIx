"""Pedidos que falharam no uso real em 31/12/2026: agir no que já está aberto e só dizer o que foi conferido."""
from types import SimpleNamespace
import time
import unittest
from unittest.mock import patch

from agents import desktop_agent
from core import automation, local_helper, media_session, reply, user_browser
from core.verification import independent_check


class Player:
    def __init__(self, state, app="Spotify!App", obeys=True):
        self.state, self.app, self.obeys, self.sent, self.name = state, app, obeys, [], "Faixa 1"

    def track(self):
        return (self.name,)

    def send(self, command):
        self.sent.append(command)
        if self.obeys:
            self.state = {"play": media_session.PLAYING, "pause": media_session.PAUSED}.get(command, self.state)
            self.name = "Faixa 2" if command in ("next", "previous") else self.name
        return True


class Media(unittest.TestCase):
    def test_the_state_asked_for_is_reached_and_never_toggled(self):
        for do, start in (("pause", media_session.PLAYING), ("play", media_session.PAUSED)):
            player = Player(start)
            self.assertTrue(media_session.control(do, "spotify", lambda: [player])["ok"])
            again = media_session.control(do, "spotify", lambda: [player])
            self.assertEqual((again["ok"], again["sent"], player.sent), (True, False, [do]))

    def test_no_confirmation_is_not_reported_as_done(self):
        with patch.object(media_session, "WAIT_S", 0.2):
            got = media_session.control("pause", "", lambda: [Player(media_session.PLAYING, obeys=False)])
        self.assertEqual((got["ok"], got["sent"]), (False, True))

    def test_another_player_is_not_touched_when_one_is_named(self):
        other = Player(media_session.PLAYING, app="Chrome")
        self.assertEqual(media_session.control("pause", "spotify", lambda: [other])["reason"], "sem_player")
        self.assertEqual(other.sent, [])

    def test_the_track_changes_on_next(self):
        self.assertTrue(media_session.control("next", "", lambda: [Player(media_session.PLAYING)])["ok"])

    def test_the_result_is_read_again_from_outside(self):
        result = {"success": True, "verified": True, "player": "Spotify!App"}
        for playing, ok in ((False, True), (True, False)):
            with patch.object(media_session, "states", return_value=[("Spotify!App", playing)]):
                self.assertIs(independent_check("media", {"do": "pause"}, result)["ok"], ok)

    def test_phrases_about_other_things_are_left_alone(self):
        for said in ("toca a música do Queen", "volta para a tela anterior", "continua o texto", "para o computador"):
            self.assertIsNone(desktop_agent.media_step(said), said)
        step = desktop_agent.media_step("na janela Spotify Premium, despausar a música")
        self.assertEqual(step["params"], {"do": "play", "app": "spotify"})


class OpenWindows(unittest.TestCase):
    def engine(self, task):
        engine = automation.AutomationEngine.__new__(automation.AutomationEngine)
        engine.dry_run, engine._expect, engine._target_hwnd, engine.authorized_task = False, None, None, task
        return engine

    def test_a_window_is_recognised_by_its_program_when_the_title_is_something_else(self):
        windows = [SimpleNamespace(visible=True, title="Projeto 3.37", _hWnd=7),
                   SimpleNamespace(visible=True, title="Cursor de texto - Navegador", _hWnd=8)]
        with patch.object(automation.gw, "getAllWindows", return_value=windows), \
                patch.object(automation, "_process_name", side_effect=lambda hwnd: {7: "cursor", 8: "opera"}[hwnd]):
            self.assertEqual(automation._app_windows("Cursor"), [7])

    def open_twice(self, task):
        entry = ("Navegador Opera", "opera-id")
        source = SimpleNamespace(find=lambda name: [entry], by_id=lambda app_id: entry, apps=lambda: [entry])
        with patch.object(automation.installed_apps, "catalog", return_value=source), \
                patch.object(automation.installed_apps, "launch", return_value=False) as launch, \
                patch.object(automation, "_app_windows", return_value=[7]), \
                patch.object(automation, "_bring_to_front", return_value=True), \
                patch.object(automation, "_is_front", return_value=True):
            engine = self.engine(task)
            return engine._open_installed("opera"), engine._target_hwnd, launch

    def test_an_open_program_comes_forward_instead_of_opening_again(self):
        said, hwnd, launch = self.open_twice("abre pra mim o meu opera")
        self.assertIn("já estava aberto", said)
        self.assertEqual(hwnd, 7)
        launch.assert_not_called()

    def test_another_window_is_opened_when_asked(self):
        self.open_twice("abra outra janela do opera")[2].assert_called_once()

    def test_a_new_note_stays_in_the_open_notepad(self):
        window = {"hwnd": 1, "title": "Sem título - Bloco de notas", "key": "notepad"}
        for said in ("abra uma nova nota dentro dele", "na janela Bloco de notas já aberta, abrir uma nova nota"):
            steps = desktop_agent.continue_steps(window, said, {})
            self.assertEqual([s["action"] for s in steps], ["focus_window", "blank_document"], said)
            self.assertTrue(steps[1]["params"].get("require_new"), said)

    def test_dictated_words_go_to_the_same_document_without_a_model(self):
        window = {"hwnd": 1, "title": "Sem título - Bloco de notas", "key": "notepad"}
        for said in ("escreva nele Ola Mundo", "no Bloco de notas, escrever Ola Mundo"):
            steps = desktop_agent.continue_steps(window, said, {})
            self.assertEqual([s["action"] for s in steps], ["focus_window", "app_type"], said)
            self.assertEqual((steps[1]["params"]["text"], steps[1]["params"]["hwnd"]), ("Ola Mundo", 1))
        composed = desktop_agent.continue_steps(window, "escreva um poema sobre o mar", {})
        self.assertEqual(composed[0]["action"], "app_task")


class WhatIsSaid(unittest.TestCase):
    def test_missing_proof_is_not_told_as_failure(self):
        """Quem decide é o estado do pedido, não as palavras do motivo."""
        for said in ("Interação enviada. Efeito não confirmado.", "Cliquei em “X”, mas não conferi que é o que você pediu."):
            self.assertEqual(reply.failure_text(said, state="incerto"), said)
        self.assertEqual(reply.failure_text("⛔ Antes de comprar preciso da sua confirmação.", state="recusado"),
                         "Antes de comprar preciso da sua confirmação.")
        self.assertEqual(reply.failure_text("❌ Arquivo ausente."), "Não consegui concluir. Arquivo ausente.")

    def test_a_known_site_is_called_by_name(self):
        self.assertEqual(user_browser.site_name("https://mail.google.com"), "Gmail")
        self.assertEqual(user_browser.site_name("https://exemplo.com/a"), "")


class WholeRequest(unittest.TestCase):
    PAST = (("abra meu gmail no navegador", "WEB"),)

    def completes(self, said, asked):
        return local_helper._completes(said, asked, self.PAST)

    def test_the_previous_request_never_replaces_the_new_one(self):
        self.assertFalse(self.completes("clique no email do banco", "abra meu gmail no navegador"))
        self.assertFalse(self.completes("desce a página", "abra meu gmail no navegador"))

    def test_completing_and_repeating_still_work(self):
        self.assertTrue(self.completes("escreva nele bom dia", "escreva bom dia no bloco de notas"))
        self.assertTrue(self.completes("fechei sem querer, abra novamente", "abra meu gmail no navegador"))


class Echo(unittest.TestCase):
    def test_only_a_short_piece_of_its_own_speech_is_ignored(self):
        from desktop import voice
        owner = next(c for c in vars(voice).values() if isinstance(c, type) and hasattr(c, "_is_echo"))
        talk = owner.__new__(owner)
        talk._recent, talk._said_at = ["Gmail aberto no Opera."], time.monotonic()
        self.assertTrue(talk._is_echo("gmail is an"))
        for said in ("abre o gmail", "clica no email da faculdade", "sim", "o gmail abriu?"):
            self.assertFalse(talk._is_echo(said), said)
        talk._said_at -= 60
        self.assertFalse(talk._is_echo("gmail is an"))


if __name__ == "__main__":
    unittest.main()
