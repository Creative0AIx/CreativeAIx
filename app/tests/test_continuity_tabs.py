"""Continuidade com várias janelas, abas e fala: o alvo lembrado é o que foi escrito, não o que está na frente."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from core.chat_targets import replace_notepad
from core.observer import observe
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
