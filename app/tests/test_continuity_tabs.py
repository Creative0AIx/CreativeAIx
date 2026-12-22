"""Continuidade com várias janelas, abas e fala: o alvo lembrado é o que foi escrito, não o que está na frente."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from core.chat_targets import replace_notepad
from core.observer import observe, observe_web
from core.session import Session

WRITTEN = {"pid": 1, "started": 1.0, "runtime_id": [42]}
OTHER = {"pid": 1, "started": 1.0, "runtime_id": [99]}
CONT = {"type": "app", "key": "notepad", "hwnd": 10, "title": "rascunho - Bloco de Notas"}


class RememberedTarget(unittest.TestCase):
    def remember(self, params, *, written=None, front=(10, "segredo.txt - Bloco de Notas"), selected=OTHER):
        session = Session()
        with patch("core.observer._foreground", return_value=front), \
             patch("core.observer._app_window", return_value=front), \
             patch("core.desktop_identity.selected_tab", return_value=selected):
            observe("DESKTOP", params, {}, session, written=written)
        return session.apps["notepad"]

    def test_tab_switched_after_writing_is_not_adopted(self):
        target = self.remember({"app": "notepad", "text": "olá"}, written={"hwnd": 10, "tab": WRITTEN})
        self.assertEqual(target["tab_identity"], WRITTEN)

    def test_window_switched_after_writing_is_not_adopted(self):
        target = self.remember({"app": "notepad", "text": "olá"}, written={"hwnd": 10, "tab": WRITTEN},
                               front=(77, "outro.txt - Bloco de Notas"))
        self.assertEqual((target["hwnd"], target["tab_identity"]), (10, WRITTEN))
        self.assertNotIn("outro", target["title"])

    def test_confirmed_tab_of_the_conversation_survives_a_later_switch(self):
        target = self.remember({"app": "notepad", "continue": {**CONT, "tab_identity": WRITTEN}})
        self.assertEqual(target["tab_identity"], WRITTEN)

    def test_without_any_write_the_visible_tab_is_recorded_as_before(self):
        self.assertEqual(self.remember({"app": "notepad"}, selected=WRITTEN)["tab_identity"], WRITTEN)


class RememberedTab(unittest.TestCase):
    """A aba só é anotada se for a que o pedido abriu, mas sites redirecionam ao abrir."""

    def noted(self, asked, shown):
        snap = SimpleNamespace(url=shown, title="Página", elements=[])
        with patch("core.browser_uia.browser_window", return_value=SimpleNamespace(handle=5)), \
             patch("core.browser_uia.snapshot", return_value=snap):
            return observe_web(Session(), asked)

    def test_the_usual_redirects_of_the_opened_site_are_the_same_tab(self):
        for asked, shown in (("https://youtube.com", "https://www.youtube.com/"),
                             ("https://mail.google.com", "https://mail.google.com/mail/u/0/#inbox"),
                             ("https://netflix.com", "https://www.netflix.com/browse"),
                             ("http://github.com/openai/", "https://github.com/openai"),
                             ("https://www.google.com/search?q=notebooks+baratos",
                              "https://www.google.com/search?q=notebooks+baratos&sca_esv=1a2b")):
            with self.subTest(asked=asked):
                self.assertTrue(self.noted(asked, shown))

    def test_another_tab_of_the_person_is_not_adopted(self):
        for asked, shown in (("https://youtube.com", "https://notyoutube.com/"),
                             ("https://google.com", "https://mail.google.com/mail/u/0/"),
                             ("https://github.com/openai", "https://github.com/anthropics"),
                             ("https://www.google.com/search?q=notebooks", "https://www.google.com/search?q=senha"),
                             ("https://exemplo.com", "http://exemplo.com/")):
            with self.subTest(asked=asked, shown=shown):
                self.assertFalse(self.noted(asked, shown))


class Engine(unittest.TestCase):
    def engine(self):
        from core.automation import AutomationEngine
        engine = AutomationEngine.__new__(AutomationEngine)
        engine.dry_run, engine.written = False, None
        engine.document_tabs = {10: WRITTEN}
        return engine

    def test_typing_records_window_and_tab_before_pasting(self):
        engine = self.engine()
        with patch("core.automation._activate_hwnd", return_value="rascunho - Bloco de Notas"), \
             patch("core.desktop_identity.selected_tab", return_value=WRITTEN), \
             patch("core.automation._paste_front", return_value=True) as paste:
            paste.side_effect = lambda *_: engine.written == {"hwnd": 10, "tab": WRITTEN}
            result = engine._app_type({"hwnd": 10, "text": "x", "expect_title": "rascunho - Bloco de Notas",
                                       "tab_identity": WRITTEN, "window_title": "Bloco de Notas"})
        self.assertTrue(result.startswith("✅"), result)

    def test_replacement_refuses_when_another_tab_is_active(self):
        engine = self.engine()
        with patch("core.automation._activate_hwnd", return_value="segredo - Bloco de Notas"), \
             patch("core.desktop_identity.selected_tab", return_value=OTHER), \
             patch("core.automation._paste_front") as paste:
            result = engine._replace_document_literal({"hwnd": 10, "text": "x", "tab_identity": WRITTEN})
        self.assertTrue(result.startswith("⛔"), result)
        paste.assert_not_called()


class Shortcuts(unittest.TestCase):
    """A janela é exigida para atalhos que agem nela, não para os do próprio Windows."""

    def press(self, keys):
        from core.automation import AutomationEngine
        engine = AutomationEngine.__new__(AutomationEngine)
        engine._target_hwnd, engine.authorized_task = None, "aumentar volume"
        with patch("pyautogui.hotkey") as sent:
            return engine._hotkey({"keys": keys}), sent

    def test_system_shortcuts_planned_without_a_window_are_sent(self):
        for keys in (["win", "d"], ["win", "e"], ["win", "l"], ["alt", "tab"],
                     ["volumeup"], ["volumedown"], ["volumemute"]):
            with self.subTest(keys=keys):
                self.press(keys)[1].assert_called_once_with(*keys)

    def test_a_shortcut_that_acts_on_a_window_still_needs_a_confirmed_one(self):
        for keys in (["alt", "f4"], ["ctrl", "s"], ["enter"]):
            with self.subTest(keys=keys):
                result, sent = self.press(keys)
                self.assertIn("não confirmada", result)
                sent.assert_not_called()


class SpokenRequests(unittest.TestCase):
    def test_politeness_is_not_written_into_the_document(self):
        for said in ("Apague o texto e deixe apenas bom dia por favor.",
                     "apague todo o texto e deixe somente bom dia pra mim"):
            self.assertEqual(replace_notepad(said), "bom dia", said)

    def test_spoken_second_command_is_not_swallowed_as_text(self):
        for said in ("apague o texto e deixe apenas bom dia e salva",
                     "apague o texto e deixe apenas bom dia e manda para a Ana"):
            self.assertIsNone(replace_notepad(said), said)

    def test_quoted_text_stays_literal(self):
        self.assertEqual(replace_notepad('substitua o texto por "bom dia por favor"'), "bom dia por favor")


if __name__ == "__main__":
    unittest.main()
