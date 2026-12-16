"""Onda 4 (Artefatos/Data): revisão renderizada da planilha pelo Excel e correção pelo que a pessoa veria."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from openpyxl import load_workbook

from core import artifact_render_review as rr
from core.artifact_builder import build_workbook

SALES = {'name': 'vendas', 'sheets': [{'title': 'Vendas', 'rows': [
    ['Mês', 'Valor (R$)', 'Qtd'], ['Jan', 1234567.89, 10], ['Fev', 2345678.12, 20], ['Mar', 3456789.5, 5],
    ['Total', 7037035.51, 35]], 'charts': [{'type': 'bar', 'column': 2}]}]}


def clean(**extra):
    return {'available': True, 'issues': [], 'totals': [], 'charts': 1, 'engine': 'excel', **extra}


class RenderReviewLoop(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        patcher = patch.object(rr, 'ENABLED', True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def build(self, *reviews):
        with patch.object(rr, 'review_workbook', side_effect=list(reviews)) as review:
            out = build_workbook(SALES, root=self.temp.name)
        return out, review

    def test_width_comes_from_the_displayed_currency_text(self):
        """Antes: largura pelo número cru (10 caracteres) e "R$ 1.234.567,89" aparecia como ####."""
        out, _ = self.build(clean())
        ws = load_workbook(out['artifacts']['files'][0])['Vendas']
        self.assertGreaterEqual(ws.column_dimensions['B'].width, len('R$ 7,037,035.51') + 2)

    def test_cut_value_widens_only_that_column_and_is_checked_again_keeping_the_chart(self):
        narrow = {'available': True, 'issues': [{'kind': 'coluna_estreita', 'sheet': 'Vendas', 'cell': 'C2', 'column': 3}],
                  'totals': [], 'charts': 1, 'engine': 'excel'}
        out, review = self.build(narrow, clean())
        self.assertEqual(review.call_count, 2)
        self.assertEqual(out['evidence']['render']['widened'], {'Vendas': [3]})
        book = load_workbook(out['artifacts']['files'][0])
        self.assertEqual(book['Vendas'].column_dimensions['C'].width, 18)          # 12 x 1,5
        self.assertEqual(len(book['Vendas']._charts), 1)                           # reescrita preservou o gráfico
        self.assertTrue(out['verified'])

    def test_formula_error_or_blank_chart_visible_on_open_is_not_verified(self):
        for kind in ('erro_formula', 'grafico_vazio'):
            with self.subTest(kind=kind):
                out, _ = self.build({**clean(), 'issues': [{'kind': kind, 'sheet': 'Vendas', 'cell': 'B5'}]})
                self.assertFalse(out['verified'])
                self.assertIn('Revisão visual no Excel encontrou', out['result'])

    def test_total_recalculated_by_excel_must_match_the_expected_sum(self):
        out, _ = self.build(clean(totals=[{'sheet': 'Vendas', 'cell': 'B5', 'calculated': 7037035.51},
                                          {'sheet': 'Vendas', 'cell': 'C5', 'calculated': 34.0}]))
        checks = {t['cell']: t for t in out['evidence']['totals']}
        self.assertTrue(checks['B5']['excel_ok'])
        self.assertFalse(checks['C5']['excel_ok'])
        self.assertFalse(out['verified'])

    def test_unavailable_excel_keeps_structural_verification_and_says_so(self):
        out, _ = self.build({'available': False, 'reason': 'Excel indisponível neste sistema'})
        self.assertTrue(out['verified'])
        self.assertEqual(out['evidence']['render']['status'], 'nao_rodou')
        self.assertIn('Revisão visual não rodou', out['result'])

    def test_library_use_never_opens_excel(self):
        with patch.object(rr, 'ENABLED', False), patch.object(rr, 'review_workbook') as review:
            out = build_workbook(SALES, root=self.temp.name)
        review.assert_not_called()
        self.assertEqual(out['evidence']['render'], {'status': 'desligada'})


@unittest.skipUnless(os.environ.get('AIX_OFFICE_TESTS') == '1', 'Excel real: AIX_OFFICE_TESTS=1')
class RealExcel(unittest.TestCase):
    def test_excel_recalculates_and_sees_no_cut_values(self):
        with TemporaryDirectory() as root, patch.object(rr, 'ENABLED', True):
            out = build_workbook(SALES, root=root)
        render = out['evidence']['render']
        self.assertEqual(render['status'], 'conferida')
        self.assertEqual(render['issues'], [])
        self.assertIn({'sheet': 'Vendas', 'cell': 'B5', 'calculated': 7037035.51}, render['totals'])


if __name__ == '__main__':
    unittest.main()
