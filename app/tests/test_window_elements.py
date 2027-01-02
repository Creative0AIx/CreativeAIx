"""Controles sem nome: o piloto da Janela não os via (plano, fase 3, item 3). Sem tela: UIA de mentira."""
import unittest

from core import browser_uia
from core.action_risk import label_risk


class UnnamedControls(unittest.TestCase):
    def test_an_identifier_made_of_words_names_the_control(self):
        self.assertEqual(browser_uia._spoken_id("btnSalvarCopia"), "btn Salvar Copia")
        self.assertEqual(browser_uia._spoken_id("play_pause"), "play pause")

    def test_numbers_and_codes_stay_unnamed(self):
        for code in ("", "1007", "{3F2A-11}", "num5Button", "a", None):
            self.assertEqual(browser_uia._spoken_id(code), "", code)

    def test_the_words_still_count_for_risk(self):
        self.assertEqual(label_risk(browser_uia._spoken_id("DeleteButton")), "excluir")


if __name__ == "__main__":
    unittest.main()
