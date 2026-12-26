"""Projeto grande em etapas, sem modelo: o incidente do sistema de estacionamento (24/12/2026).

Três ações seguidas na mesma mensagem: duas falharam porque o projeto não cabia numa resposta, a terceira entregou
só a base e o cartão dizia "Concluído" com o custo apenas dela."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agents import project_planner
from agents.artifact_planner import plan_artifact
from core import action_result

REQUEST = ('crie um sistema profissional de estacionamento em Python com models.py, database.py, services.py, '
           'pricing.py, reports.py, cli.py e main.py')
MANIFEST = {'name': 'estacionamento', 'summary': 'núcleo', 'files': [
    {'path': 'main.py', 'purpose': 'entrada', 'exports': ['main'], 'imports': ['estacionamento/services.py']},
    {'path': 'README.md', 'purpose': 'uso', 'exports': [], 'imports': []},
    {'path': 'estacionamento/services.py', 'purpose': 'regras', 'exports': ['entrar'],
     'imports': ['estacionamento/models.py']},
    {'path': 'estacionamento/models.py', 'purpose': 'dados', 'exports': ['Vaga'], 'imports': []},
    {'path': 'estacionamento/__init__.py', 'purpose': 'pacote', 'exports': [], 'imports': []},
]}
SOURCES = {
    'estacionamento/__init__.py': '',
    'estacionamento/models.py': ('from dataclasses import dataclass\n\n\n@dataclass\nclass Vaga:\n    numero: int\n'
                                 '    ocupada: bool = False\n'),
    'estacionamento/services.py': 'from .models import Vaga\n\n\ndef entrar(numero: int) -> Vaga:\n    return Vaga(numero)\n',
    'main.py': 'from estacionamento.services import entrar\n\n\ndef main():\n    print(entrar(1))\n',
    'README.md': '# Estacionamento\n',
}


class Client:
    """Responde manifesto e lotes; `fail` diz quando cortar ou devolver algo errado."""

    def __init__(self, sources=None, fail=None):
        self.sources = dict(SOURCES, **(sources or {}))
        self.fail = fail or (lambda wanted, call: None)
        self.metrics = {'truncated': 0}
        self.calls = []

    def message(self, **kwargs):
        self.calls.append(kwargs)
        if kwargs['system'] == project_planner.MANIFEST:
            return json.dumps(MANIFEST)
        if kwargs['system'] != project_planner.FILES:      # a tentativa de resposta única
            self.metrics = {'truncated': self.metrics['truncated'] + 1}
            return '{"name": "estacionamento", "files": [{"path": "mai'
        wanted = kwargs['user_content'].split('ESCREVA AGORA: ')[1].split('\n')[0].split(', ')
        problem = self.fail(wanted, len(self.calls))
        if problem == 'truncated':
            self.metrics = {'truncated': self.metrics['truncated'] + 1}
            return '{"files": [{"path": "ma'
        return json.dumps({'files': [{'path': p, 'content': self.sources[p]} for p in wanted if p in self.sources]})


def agent(client):
    return SimpleNamespace(name='CODE', model='fixture', effort='high', _client=client,
                           _extract_task_text=lambda task: task['task'] if isinstance(task, dict) else task)


def plan(client, task=REQUEST):
    with patch('agents.artifact_planner.brain_guide', return_value=''), \
            patch('core.agent_knowledge.consult', return_value=(None, None)), \
            patch('core.rsi_components.procedure_guidance', return_value=''):
        return plan_artifact(agent(client), task)


class StagedGeneration(unittest.TestCase):
    def test_large_project_is_planned_and_written_in_steps_without_shrinking_the_request(self):
        client = Client()
        result = plan(client)
        step = result['steps'][0]
        self.assertEqual(step['action'], 'create_project')
        self.assertEqual({f['path'] for f in step['params']['manifest']['files']}, set(SOURCES))
        self.assertNotIn('pending', step['params'])
        written = [c['user_content'].split('ESCREVA AGORA: ')[1].split('\n')[0] for c in client.calls[1:]]
        # Dependências antes de quem importa; documentação por último
        self.assertLess(written[0].find('models.py'), written[0].find('services.py'))
        self.assertIn('README.md', written[-1])
        # A etapa seguinte recebe a assinatura do que já existe, não o arquivo inteiro
        self.assertIn('def entrar(numero: int) -> Vaga', client.calls[-1]['user_content'])
        self.assertIn('PEDIDO: ' + REQUEST[:40], client.calls[-1]['user_content'])

    def test_truncated_single_answer_switches_to_steps(self):
        client = Client()
        result = plan(client, 'crie um programa em python para somar gastos')
        self.assertEqual(client.calls[1]['system'], project_planner.MANIFEST)
        self.assertEqual(result['steps'][0]['action'], 'create_project')

    def test_truncated_batch_is_split_and_missing_file_is_declared(self):
        def fail(wanted, call):
            if len(wanted) > 1 or wanted == ['main.py']:
                return 'truncated'
        result = plan(Client(fail=fail))
        params = result['steps'][0]['params']
        self.assertEqual(params['pending'], ['main.py'])
        self.assertNotIn('main.py', [f['path'] for f in params['manifest']['files']])

    def test_import_of_a_missing_name_gets_one_repair_and_stays_declared_if_still_wrong(self):
        wrong = {'main.py': 'from estacionamento.services import sair\n'}
        client = Client(sources=wrong)
        params = plan(client)['steps'][0]['params']
        self.assertIn("'sair' não existe", ' '.join(params['pending']))
        self.assertIn('CORRIJA os imports', client.calls[-1]['user_content'])

    def test_local_import_check(self):
        self.assertEqual(project_planner.import_problems(SOURCES), {})
        broken = dict(SOURCES, **{'estacionamento/services.py': 'from .database import salvar\n'})
        problems = project_planner.import_problems(broken)
        self.assertIn('estacionamento/services.py', problems)
        self.assertIn('main.py', problems)          # main importava `entrar`, que sumiu

    def test_small_request_stays_a_single_call(self):
        self.assertFalse(project_planner.is_large('crie um script que soma um csv', {'complexity': 'small'}))
        self.assertTrue(project_planner.is_large('site profissional', {'complexity': 'professional',
                                                                       'project_type': 'python_gui'}))
        self.assertFalse(project_planner.is_large('site profissional', {'complexity': 'professional',
                                                                        'project_type': 'static_site'}))


class Delivery(unittest.TestCase):
    def test_pending_files_make_the_objective_incomplete(self):
        from core.automation_files import FileActions
        from core.goal import assess
        from core.run_context import RunContext
        with tempfile.TemporaryDirectory() as tmp:
            manifest = {'name': 'parcial', 'files': [{'path': 'a.py', 'content': 'x = 1\n'}]}
            built = FileActions()._create_project({'manifest': manifest, 'pending': ['b.py'],
                                                   '_project_folder': str(Path(tmp) / 'parcial')})
            self.assertEqual(built['artifacts']['pending'], ['b.py'])
            self.assertIn('Incompleto', built['result'])
            run = RunContext('crie um projeto', lambda: False, None, None)
            run.evidence.append({**built, 'action': 'create_project'})
            checked = assess(run, True)
        self.assertEqual(checked.outcome, 'partial')
        self.assertFalse(checked.success)

    def test_a_smaller_scope_after_a_failed_creation_is_not_a_finished_request(self):
        failed = {'estado': 'falhou', 'artefato': True, 'pedido': 'sistema completo'}
        smaller = {'estado': 'verificado', 'artefato': True, 'pedido': 'só a parte 1'}
        self.assertTrue(action_result.reduced_delivery([failed, failed, smaller]))
        self.assertFalse(action_result.reduced_delivery([failed, dict(smaller, pedido='sistema completo')]))
        # Errar o nome de uma pasta e corrigir não é entregar menos
        self.assertFalse(action_result.reduced_delivery([dict(failed, artefato=False), smaller]))
        self.assertFalse(action_result.reduced_delivery([smaller]))


if __name__ == '__main__':
    unittest.main()
