import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.artifact_builder import build_project, build_workbook, validate_project, validate_workbook


class ArtifactTests(unittest.TestCase):
    def project(self):
        return {'name': 'example', 'files': [{'path': 'main.py', 'content': "raise RuntimeError('must never execute')\n"},
                                            {'path': 'README.md', 'content': 'Example'}]}

    def workbook(self):
        return {'name': 'sales', 'sheets': [{'title': 'Sales', 'rows': [['Item', 'Value'], ['A', 10], ['B', 20], ['Total', '=SUM(B2:B3)']],
                                            'charts': [{'type': 'bar', 'column': 2}]}]}

    def test_project_written_without_execution_and_no_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = build_project(self.project(), tmp)
            second = build_project(self.project(), tmp)
            self.assertTrue(first['success'])
            self.assertTrue(first['verified'])
            self.assertNotEqual(first['artifacts']['folder'], second['artifacts']['folder'])
            self.assertEqual(Path(first['artifacts']['folder'], 'README.md').read_text(), 'Example')

    def test_project_may_carry_data_and_other_languages(self):
        # "Inclua um CSV de exemplo" e programas fora de Python/web eram recusados ao montar o plano
        manifest = self.project()
        manifest['files'] += [{'path': 'exemplo.csv', 'content': 'categoria;valor\nA;10,20\nA;-2,15\nx;invalida\n'},
                              {'path': 'dados.jsonl', 'content': '{"a": 1}\n'},
                              {'path': 'src/main.go', 'content': 'package main\n'}]
        validate_project(manifest)

    def test_table_formulas_and_double_click_scripts_stay_out(self):
        for path, content in (('a.csv', 'x;=HYPERLINK("u")'), ('a.tsv', 'x\t+cmd|calc'), ('a.csv', '"@SUM(A1)";2'),
                              ('run.bat', 'echo'), ('run.ps1', 'ls'), ('run.vbs', 'x'), ('app.exe', 'x')):
            with self.subTest(path=path, content=content):
                manifest = self.project()
                manifest['files'][0] = {'path': path, 'content': content}
                with self.assertRaises(ValueError): validate_project(manifest)

    def test_rejected_file_type_tells_what_is_accepted(self):
        manifest = self.project()
        manifest['files'][0]['path'] = 'data.parquet'
        with self.assertRaisesRegex(ValueError, r'Extensoes aceitas: .*\.csv'):
            validate_project(manifest)
        from agents.artifact_planner import PROJECT
        self.assertIn('.csv', PROJECT)

    def test_paths_syntax_and_collisions_rejected(self):
        for path in ('../outside.py', 'C:/outside.py', 'folder/../../x.py', 'CON.txt', '.env', 'script.exe', 'a\\b.py'):
            with self.subTest(path=path):
                manifest = self.project()
                manifest['files'][0]['path'] = path
                with self.assertRaises(ValueError): validate_project(manifest)
        manifest = self.project()
        manifest['files'].append({'path': 'MAIN.py', 'content': 'x=1'})
        with self.assertRaises(ValueError): validate_project(manifest)
        manifest = self.project()
        manifest['files'][0]['content'] = 'def invalid('
        with self.assertRaises(SyntaxError): validate_project(manifest)

    def test_workbook_values_formulas_and_charts_verified(self):
        from openpyxl import load_workbook
        with tempfile.TemporaryDirectory() as tmp:
            result = build_workbook(self.workbook(), tmp)
            self.assertTrue(result['verified'], result)
            wb = load_workbook(result['artifacts']['files'][0])
            try:
                self.assertEqual(wb['Sales']['B4'].value, '=SUM(B2:B3)')
                self.assertEqual(len(wb['Sales']._charts), 1)
            finally: wb.close()

    def test_chart_leaves_the_total_row_out(self):
        """Planilha de orçamento real (15/12/2026): a barra "Total" entrava no gráfico e achatava as outras."""
        from openpyxl import load_workbook
        with tempfile.TemporaryDirectory() as tmp:
            result = build_workbook(self.workbook(), tmp)
            wb = load_workbook(result['artifacts']['files'][0])
            try:
                series = wb['Sales']._charts[0].series[0]
                self.assertEqual(series.val.numRef.f, "'Sales'!$B$2:$B$3")
                self.assertEqual(series.cat.numRef.f, "'Sales'!$A$2:$A$3")
            finally: wb.close()

    def test_literal_total_becomes_checked_sum_formula(self):
        """Onda 4 (Data): o total literal do planejador vira =SUM e é conferido contra a soma das células."""
        from openpyxl import load_workbook
        rows = [['Categoria', 'Valor (R$)'], ['Aluguel', 1800], ['Mercado', 950], ['Lazer', 400], ['Total', 3000]]
        manifest = {'name': 'orc', 'sheets': [{'title': 'Orc', 'rows': rows, 'charts': [{'type': 'pie', 'column': 2}]}]}
        with tempfile.TemporaryDirectory() as tmp:
            result = build_workbook(manifest, tmp)
            self.assertTrue(result['verified'], result)
            self.assertEqual(result['evidence']['totals'],
                             [{'sheet': 'Orc', 'cell': 'B5', 'expected': 3150, 'written': 3000, 'status': 'corrigido'}])
            self.assertIn('corrigido', result['result'])
            wb = load_workbook(result['artifacts']['files'][0])
            try:
                ws = wb['Orc']
                self.assertEqual(ws['B5'].value, '=SUM(B2:B4)')
                self.assertEqual(ws['B2'].number_format, '"R$" #,##0.00')
                self.assertEqual(type(ws._charts[0]).__name__, 'PieChart')
            finally: wb.close()
        self.assertEqual(manifest['sheets'][0]['rows'][-1][1], 3000)     # o manifesto de quem chamou não muda

    def test_correct_total_is_marked_ok_and_text_columns_are_left_alone(self):
        from core.artifact_builder import reconcile_totals
        manifest = {'name': 'x', 'sheets': [{'title': 'A', 'rows': [['Item', 'Qtd', 'Obs'], ['a', 2, 'x'], ['b', 3, 'y'],
                                                                     ['Total', 5, '']]}]}
        fixed, checks = reconcile_totals(manifest)
        self.assertEqual(checks, [{'sheet': 'A', 'cell': 'B4', 'expected': 5, 'written': 5, 'status': 'ok'}])
        self.assertEqual(fixed['sheets'][0]['rows'][-1], ['Total', '=SUM(B2:B3)', ''])

    def test_blank_total_cell_stays_blank_so_unit_prices_are_never_summed(self):
        """Revisão: a soma de preços unitários não significa nada; só se confere a célula em que o planejador pôs número."""
        from core.artifact_builder import reconcile_totals
        manifest = {'name': 'x', 'sheets': [{'title': 'A', 'rows': [
            ['Item', 'Preço unitário', 'Qtd', 'Valor'], ['a', 10, 2, 20], ['b', 5, 4, 20], ['Total', '', 6, 40]]}]}
        fixed, checks = reconcile_totals(manifest)
        self.assertEqual(fixed['sheets'][0]['rows'][-1], ['Total', '', '=SUM(C2:C3)', '=SUM(D2:D3)'])
        self.assertEqual([c['cell'] for c in checks], ['C4', 'D4'])

    def test_external_formulas_and_oversize_rejected(self):
        for formula in ('=HYPERLINK("https://example.com","x")', '=WEBSERVICE("https://example.com")', "='[other.xlsx]Sheet'!A1", '@SUM(A1:A2)', '=SUM(Other!A1:A2)'):
            manifest = self.workbook()
            manifest['sheets'][0]['rows'][1][1] = formula
            with self.subTest(formula=formula), self.assertRaises(ValueError): validate_workbook(manifest)

    def test_agent_uses_manifest_only(self):
        import json
        from types import SimpleNamespace
        from agents.artifact_planner import plan_artifact
        agent = SimpleNamespace(name='CODE', model='fixture', effort='low', _extract_task_text=lambda task:task,
                                _client=SimpleNamespace(message=lambda **k:json.dumps(self.project())))
        with patch('agents.artifact_planner.brain_guide', return_value=''):
            result = plan_artifact(agent, 'make example')
        self.assertEqual(result['steps'][0]['action'], 'create_project')
        agent.name = 'DATA'
        agent._client.message = lambda **k: json.dumps(self.workbook())
        with patch('agents.artifact_planner.brain_guide', return_value=''):
            result = plan_artifact(agent, 'make workbook')
        self.assertEqual(result['steps'][0]['action'], 'create_workbook')

    def test_planner_gets_the_data_the_subtask_summary_left_out(self):
        # Caso real: o Maestro resumiu "parafuso 120 a 0,15..." para "criar planilha com cabeçalho" e o agente
        # gravou "Produto Exemplo A", com a conversa afirmando que os itens pedidos estavam no arquivo
        import json
        from types import SimpleNamespace
        from agents.artifact_planner import plan_artifact
        sent = []
        agent = SimpleNamespace(name='DATA', model='fixture', effort='low',
                                _extract_task_text=lambda task: task['task'],
                                _client=SimpleNamespace(message=lambda **k: sent.append(k['user_content'])
                                                        or json.dumps(self.workbook())))
        said = 'Planilha de estoque: parafuso 120 a 0,15; porca 80 a 0,10'
        with patch('agents.artifact_planner.brain_guide', return_value=''):
            plan_artifact(agent, {'task': 'criar planilha de estoque com cabeçalho', 'original_task': said})
            plan_artifact(agent, {'task': said, 'original_task': said})
        self.assertIn('parafuso 120 a 0,15', sent[0])
        self.assertEqual(sent[1].count('parafuso 120'), 1, 'sem repetir quando a subtarefa já é o pedido')

    def test_follow_up_sees_what_the_workbook_really_holds(self):
        from core import action_result
        from core.verification import independent_check
        with tempfile.TemporaryDirectory() as tmp:
            built = build_workbook(self.workbook(), tmp)
            check = independent_check('create_workbook', {'manifest': self.workbook()}, built)
        row = {'action': 'create_workbook', 'success': True, 'verified': True, 'independent_check': check}
        step = action_result.build('planilha', {'success': True, 'verified': True}, [row])['passos'][0]
        self.assertIn('A | 10', step['conteudo_do_arquivo'])


if __name__ == '__main__': unittest.main()
