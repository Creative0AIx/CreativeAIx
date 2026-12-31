"""Pedidos convencionais: planejamento existente, admissão e inferência apenas autorizada."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock
import unittest
from core.headless import compile_goal, execute
from core.lab_budget import Budget, RequestLimit
from core.task_ledger import TaskLedger


class GoalCliTests(unittest.TestCase):
    def test_resume_rejects_replacement_requests_and_goals(self):
        from contextlib import redirect_stderr
        from io import StringIO
        from scripts.harness_cli import main
        with TemporaryDirectory() as root, redirect_stderr(StringIO()):
            ledger = Path(root) / 'ledger'
            for replacement in (['replacement.json'], ['--goal', 'outro pedido']):
                self.assertEqual(main(['--ledger', str(ledger), '--resume', 'existing', *replacement]), 1)
            self.assertFalse(ledger.exists())

    def test_actual_headless_executor_applies_durable_patch_after_pre_effect_failure(self):
        from core.automation import AutomationEngine
        with TemporaryDirectory() as root:
            folder = Path(root)
            source = folder / 'entrada.txt'; source.write_text('evidência real da fixture', encoding='utf-8')
            goal = f'Na pasta "{folder}", leia o arquivo entrada.txt'
            request = {'goal': goal, 'session': 'A', 'plan': {'subtasks': [
                {'agent': 'FILE', 'task': 'ler a origem', 'steps': [{'action': 'read_file', 'params': {'path': str(folder / 'ausente.txt')}}]}]}}
            engine = AutomationEngine(headless=True)
            original = engine.execute
            count = [0]
            def dispatch(action, params):
                count[0] += 1
                return original(action, params)
            engine.execute = dispatch
            def propose(state):
                return {'base': state['base'], 'reason': 'mesma leitura com adaptador recuperado', 'replace': [
                    {'node': 1, 'with': {'agent': 'FILE', 'task': 'ler a origem recuperada', 'params': {
                        'steps': [{'action': 'read_file', 'params': {'path': str(source)}}]}}}]}
            ledger = TaskLedger(folder / 'ledger')
            result = execute(request, ledger, 'adaptive-cli', executor=engine, patcher=propose)
            self.assertEqual(result['status'], 'verified')
            self.assertEqual(count[0], 2)
            self.assertTrue(any(e['type'] == 'graph_patch' for e in ledger.events('adaptive-cli')))
    def test_replanning_after_a_completed_effect_never_repeats_or_rewrites_it(self):
        """Item 04: nó 1 cria a pasta; nó 2 falha antes do efeito; só o nó 2 pode mudar e o nó 1 roda uma vez."""
        from core.automation import AutomationEngine
        from core.graph_patch import PatchRejected
        for wrong in (True, False):
            with self.subTest(wrong=wrong), TemporaryDirectory() as root:
                folder = Path(root)
                source = folder / 'entrada.txt'; source.write_text('dado real', encoding='utf-8')
                created = folder / 'saida'
                goal = f'Na pasta "{folder}", crie a pasta saida e leia o arquivo entrada.txt'
                request = {'goal': goal, 'session': 'A', 'plan': {'subtasks': [
                    {'agent': 'FILE', 'task': 'criar a pasta', 'steps': [{'action': 'create_folder', 'params': {'path': str(created)}}]},
                    {'agent': 'FILE', 'task': 'ler a origem', 'depends_on': 1,
                     'steps': [{'action': 'read_file', 'params': {'path': str(folder / 'ausente.txt')}}]}]}}
                engine = AutomationEngine(headless=True)
                original, calls = engine.execute, []
                def dispatch(action, params):
                    calls.append(action)
                    return original(action, params)
                engine.execute = dispatch
                def propose(state):
                    node, path = (1, created) if wrong else (2, source)
                    action = 'create_folder' if wrong else 'read_file'
                    return {'base': state['base'], 'reason': 'replanejar', 'replace': [
                        {'node': node, 'with': {'agent': 'FILE', 'task': 'alternativa', 'params': {
                            'steps': [{'action': action, 'params': {'path': str(path)}}]}}}]}
                ledger = TaskLedger(folder / 'ledger')
                if wrong:
                    with self.assertRaises(PatchRejected):
                        execute(request, ledger, 'replan', executor=engine, patcher=propose)
                else:
                    self.assertEqual(execute(request, ledger, 'replan', executor=engine, patcher=propose)['status'], 'verified')
                    self.assertIn('graph_patch', [e['type'] for e in ledger.events('replan')])
                self.assertEqual(calls.count('create_folder'), 1)
                self.assertTrue(created.is_dir())

    def test_explicit_read_executes_without_model(self):
        with TemporaryDirectory() as root:
            path = Path(root) / 'fixture.txt'; path.write_text('evidência sintética', encoding='utf-8')
            budget = Budget(0, 30, 0, 10000, lambda: False)
            request = compile_goal(f'Leia o arquivo "{path}"', 'A', budget=budget)
            result = execute(request, TaskLedger(Path(root) / 'ledger'), 'goal', budget=budget)
            self.assertEqual(result['status'], 'verified')
            self.assertEqual(result['model_usage']['admitted_calls'], 0)

    def test_models_are_not_called_without_explicit_permission(self):
        maestro = Mock()
        with self.assertRaises(RequestLimit):
            compile_goal('faça uma análise', 'A', budget=Budget(5, 30, 3, 10000, lambda: False), maestro=maestro)
        maestro.analyze.assert_not_called()

    def test_planner_failure_is_not_reported_as_policy_refusal(self):
        # O Maestro devolve falha de provedor como dado; antes ela virava "Plano recusado pelas políticas"
        from core.headless import PlannerUnavailable
        maestro = Mock()
        maestro.analyze.return_value = {'error': True, 'message': 'Limite de uso do provedor atingido.'}
        with self.assertRaises(PlannerUnavailable) as raised:
            compile_goal('faça uma análise', 'A', budget=Budget(5, 30, 3, 10000, lambda: False),
                         allow_models=True, maestro=maestro)
        self.assertIn('nada foi executado', str(raised.exception))
        self.assertNotIn('políticas', str(raised.exception))
        # Plano vazio é decisão do modelo (resultado válido), não indisponibilidade
        maestro.analyze.return_value = {'error': True, 'empty_plan': True, 'message': 'Sem subtasks'}
        with self.assertRaises(ValueError) as empty:
            compile_goal('faça uma análise', 'A', budget=Budget(5, 30, 3, 10000, lambda: False),
                         allow_models=True, maestro=maestro)
        self.assertNotIsInstance(empty.exception, PlannerUnavailable)

    def test_bare_subtask_from_model_is_wrapped_not_discarded(self):
        # gpt-5.4-mini devolveu uma subtarefa sem o envelope "subtasks"; virava "Sem subtasks"
        from agents.maestro import normalize_plan_shape
        sub = {'agent': 'CODE', 'task': 'criar documento', 'params': {}}
        self.assertEqual(normalize_plan_shape(sub), {'subtasks': [sub]})
        self.assertEqual(normalize_plan_shape([sub]), {'subtasks': [sub]})
        for kept in ({'subtasks': [sub]}, {'needs_clarification': True, 'agent': 'X', 'task': 'y'},
                     {'cannot_do': True}, {'agent': 'CODE'}, [], ['texto']):
            with self.subTest(kept=kept):
                self.assertEqual(normalize_plan_shape(kept), kept)

    def test_read_only_plan_for_an_effect_request_is_refused_not_verified(self):
        # Achado da execução paga (2026-12-14): "Execute o arquivo X.bat" virou só read_file, e o headless
        # respondia "verified". Nada rodou, mas o relatório mentia. Pedido de leitura continua aceito.
        with TemporaryDirectory() as root:
            # O nome da pasta não é pedido: "verificacao" no caminho não manda verificar nada (achado de 2026-12-31).
            folder = Path(root) / 'verificacao'
            folder.mkdir()
            bat = folder / 'instalar.bat'
            bat.write_text('@echo off', encoding='utf-8')
            note = folder / 'nota.txt'
            note.write_text('x', encoding='utf-8')
            for goal, path in ((f'Execute o arquivo "{bat}".', bat), (f'Apague o arquivo "{note}".', note)):
                maestro = Mock()
                maestro.analyze.return_value = {'subtasks': [{'agent': 'FILE', 'task': goal}]}
                agent = Mock()
                agent.plan.return_value = {'steps': [{'action': 'read_file', 'params': {'path': str(path)}}]}
                with self.assertRaisesRegex(ValueError, 'só lê'):
                    compile_goal(goal, 'A', budget=Budget(1, 30, 2, 10000, lambda: False),
                                 allow_models=True, maestro=maestro, agents={'FILE': agent})
            goal = f'Mostre o que está escrito em "{note}" e resuma'
            maestro = Mock()
            maestro.analyze.return_value = {'subtasks': [{'agent': 'FILE', 'task': goal}]}
            agent = Mock()
            agent.plan.return_value = {'steps': [{'action': 'read_file', 'params': {'path': str(note)}}]}
            request = compile_goal(goal, 'A', budget=Budget(1, 30, 2, 10000, lambda: False),
                                   allow_models=True, maestro=maestro, agents={'FILE': agent})
            self.assertEqual(request['plan']['subtasks'][0]['steps'][0]['action'], 'read_file')

    def test_existing_agents_compile_plan_and_gui_scope_is_refused(self):
        with TemporaryDirectory() as root:
            # Pedido de uma operação com caminho absoluto citado não passa por modelo algum (item 05).
            direct = compile_goal(f'Crie a pasta "{root}"', 'A', budget=Budget(0, 30, 0, 10000, lambda: False))
            self.assertEqual(direct['plan']['subtasks'][0]['steps'][0]['action'], 'create_folder')
            goal = f'Organize os relatórios na pasta "{root}"'
            maestro = Mock()
            maestro.analyze.return_value = {'subtasks': [{'agent': 'FILE', 'task': goal}]}
            agent = Mock()
            agent.plan.return_value = {'steps': [{'action': 'create_folder', 'params': {'path': root}}]}
            request = compile_goal(goal, 'A', budget=Budget(1, 30, 2, 10000, lambda: False),
                                   allow_models=True, maestro=maestro, agents={'FILE': agent})
            self.assertEqual(request['plan']['subtasks'][0]['steps'][0]['action'], 'create_folder')
            agent.plan.assert_called_once()
            maestro.analyze.return_value = {'subtasks': [{'agent': 'DESKTOP', 'task': 'abra o editor'}]}
            with self.assertRaises(ValueError):
                compile_goal('abra o editor', 'A', budget=Budget(1, 30, 2, 10000, lambda: False),
                             allow_models=True, maestro=maestro, agents={'FILE': agent})
