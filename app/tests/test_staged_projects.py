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
        self.assertIn('CORRIJA: main.py', client.calls[-1]['user_content'])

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


class ForgetfulClient:
    """Resposta única que abre uma tela e não a escreve (o projeto de estacionamento do modelo local, 26/12/2026)."""
    APP = ("from flask import Flask, render_template\n\napp = Flask(__name__)\n\n\n"
           "@app.route('/vaga/<int:id>')\ndef vaga(id):\n    return render_template('vaga.html', vaga=id)\n")

    def __init__(self, screen='<h1>Vaga {{ vaga }}</h1>\n', first=None, path='templates/vaga.html'):
        self.screen, self.path, self.metrics, self.calls = screen, path, {'truncated': 0}, []
        self.first = first or {'app.py': self.APP}

    def message(self, **kwargs):
        self.calls.append(kwargs)
        if kwargs['system'] != project_planner.FILES:
            return json.dumps({'name': 'estacionamento',
                               'files': [{'path': p, 'content': c} for p, c in self.first.items()]})
        return json.dumps({'files': [{'path': self.path, 'content': self.screen}]})


class ReferencedFiles(unittest.TestCase):
    ASK = 'crie um sistema em python para o estacionamento'

    def test_a_screen_the_code_opens_but_nobody_wrote_is_written_once(self):
        client = ForgetfulClient()
        params = plan(client, self.ASK)['steps'][0]['params']
        self.assertEqual([f['path'] for f in params['manifest']['files']], ['app.py', 'templates/vaga.html'])
        self.assertNotIn('pending', params)
        self.assertEqual(len(client.calls), 2)
        self.assertIn("render_template('vaga.html', vaga=id)", client.calls[-1]['user_content'])

    def test_screens_left_out_by_a_small_model_are_asked_one_at_a_time(self):
        app = "render_template('a.html')\nrender_template('b.html')\nrender_template('c.html')\nrender_template('d.html')\n"

        class OneAtATime(ForgetfulClient):
            def message(self, **kwargs):
                if kwargs['system'] != project_planner.FILES:
                    return super().message(**kwargs)
                self.calls.append(kwargs)
                first = kwargs['user_content'].split('ESCREVA AGORA: ')[1].split('\n')[0].split(', ')[0]
                return json.dumps({'files': [{'path': first, 'content': '<h1>ok</h1>\n'}]})

        client = OneAtATime(first={'app.py': 'from flask import render_template\n' + app})
        params = plan(client, self.ASK)['steps'][0]['params']
        self.assertEqual(sorted(f['path'] for f in params['manifest']['files']),
                         ['app.py'] + [f'templates/{n}.html' for n in 'abcd'])
        self.assertNotIn('pending', params)
        self.assertIn('CITADOS PELO CÓDIGO', client.calls[-2]['user_content'])

    def test_what_still_does_not_come_is_declared_incomplete(self):
        params = plan(ForgetfulClient(screen=''), self.ASK)['steps'][0]['params']
        self.assertEqual(params['pending'], ['templates/vaga.html: citado em app.py e não foi entregue'])

    def test_a_name_used_without_import_is_found_and_the_file_is_rewritten(self):
        code = ('import os\nfrom sqlite3 import connect\n\nTOTAL = 0\n\n\ndef registrar(placa):\n    global ULTIMA\n'
                '    ULTIMA = [c for c in placa if c.isalnum()]\n    with connect(os.devnull) as banco:\n'
                '        return datetime.now(), banco, ULTIMA, TOTAL, __file__\n')
        self.assertEqual(project_planner.undefined_names(code), ['datetime'])
        self.assertEqual(project_planner.undefined_names('from datetime import datetime\n' + code), [])
        self.assertEqual(project_planner.undefined_names('from tkinter import *\nTk()\n'), [])
        client = ForgetfulClient(first={'app.py': 'def agora():\n    return datetime.now()\n'})
        params = plan(client, self.ASK)['steps'][0]['params']
        self.assertIn('usa sem importar nem definir: datetime', ' '.join(params['pending']))
        self.assertIn('CORRIJA: app.py', client.calls[-1]['user_content'])

    def test_a_readme_that_runs_a_program_which_did_not_come_gets_the_program(self):
        readme = {'README.md': '# Estacionamento\n\n```bash\npython app.py\n```\n'}
        client = ForgetfulClient(screen='print("vagas")\n', first=readme, path='app.py')
        params = plan(client, self.ASK)['steps'][0]['params']
        self.assertEqual([f['path'] for f in params['manifest']['files']], ['README.md', 'app.py'])
        self.assertNotIn('pending', params)

    def test_only_text_is_not_a_finished_program_but_is_a_finished_documentation(self):
        text = {'README.md': '# Estacionamento\n'}
        params = plan(ForgetfulClient(first=text), self.ASK)['steps'][0]['params']
        self.assertEqual(params['pending'], ['o projeto veio só com texto, sem nenhum arquivo de código'])
        params = plan(ForgetfulClient(first=text), 'crie o README do estacionamento')['steps'][0]['params']
        self.assertNotIn('pending', params)

    def test_only_local_files_that_are_really_absent_are_reported(self):
        files = {
            'web/index.html': ('<link rel="stylesheet" href="style.css"><script src="/src/main.js"></script>\n'
                               '<script src="https://cdn.exemplo/x.js"></script><link href="//cdn.exemplo/y.css">\n'
                               '<script src="dist/bundle.js"></script><img src="foto.png">\n'),
            'web/style.css': '', 'src/main.js': '',
            'app.py': "render_template('inicio.html')\nurl_for('static', filename='app.js')\n",
            'templates/inicio.html': ('{% extends "base.html" %}<a href="/sair">Sair</a>\n'
                                      '<link href="{{ url_for(\'static\', filename=\'site.css\') }}">\n'),
        }
        self.assertEqual(sorted(project_planner.missing_files(files)),
                         ['static/app.js', 'static/site.css', 'templates/base.html'])
        self.assertEqual(sorted(project_planner.missing_files({'site/index.html': '<script src="app.js"></script>'})),
                         ['site/app.js'])


def cut_answer(files: dict, cut: str) -> str:
    """Resposta interrompida no limite: os arquivos de `files` vieram inteiros e `cut` ficou pela metade."""
    whole = json.dumps({'name': 'padaria', 'files': [{'path': p, 'content': c} for p, c in files.items()]})
    return whole[:-2] + ', {"path": "' + cut + '", "content": "body { color: re'


class CutClient:
    """Responde na ordem dada; (texto, True) conta como resposta cortada."""

    def __init__(self, *answers):
        self.answers, self.metrics, self.calls = list(answers), {'truncated': 0}, []

    def message(self, **kwargs):
        self.calls.append(kwargs)
        text, cut = self.answers.pop(0)
        if cut:
            self.metrics = {'truncated': self.metrics['truncated'] + 1}
        return text


class CutAnswer(unittest.TestCase):
    ASK = 'faz um site simples para uma padaria'
    PAGE = {'index.html': '<link rel="stylesheet" href="style.css">\n<h1>Padaria</h1>\n'}

    def rest(self, path='style.css', content='body { color: brown }\n'):
        return json.dumps({'name': 'padaria', 'files': [{'path': path, 'content': content}]}), False

    def test_finished_files_are_kept_and_only_the_rest_is_asked(self):
        client = CutClient((cut_answer(self.PAGE, 'style.css'), True), self.rest())
        params = plan(client, self.ASK)['steps'][0]['params']
        self.assertEqual({f['path'] for f in params['manifest']['files']}, {'index.html', 'style.css'})
        self.assertEqual(params['manifest']['name'], 'padaria')
        self.assertNotIn('pending', params)
        self.assertEqual(len(client.calls), 2)                    # sem plano de arquivos nem lotes
        self.assertNotIn(project_planner.MANIFEST, [c['system'] for c in client.calls])
        self.assertIn('começando por style.css', client.calls[1]['user_content'])
        self.assertIn('=== index.html ===', client.calls[1]['user_content'])
        self.assertIn('PEDIDO: ' + self.ASK, client.calls[1]['user_content'])

    def test_a_file_that_is_cut_twice_more_is_declared(self):
        again = cut_answer({'sobre.html': '<h1>Sobre</h1>\n'}, 'style.css'), True
        client = CutClient((cut_answer({'index.html': '<h1>Padaria</h1>\n'}, 'style.css'), True), again, again)
        params = plan(client, self.ASK)['steps'][0]['params']
        self.assertEqual(len(client.calls), 3)
        self.assertEqual({f['path'] for f in params['manifest']['files']}, {'index.html', 'sobre.html'})
        self.assertEqual(params['pending'], ['style.css: passou do limite de tamanho e não foi entregue'])

    def test_only_whole_and_valid_files_are_recovered(self):
        answer = cut_answer({'a.py': 'x = 1\n', 'quebrado.py': 'def (:\n', '../fora.py': 'x = 1\n'}, 'b.py')
        name, files, cut = project_planner.complete_files(answer)
        self.assertEqual((name, list(files), cut), ('padaria', ['a.py'], 'b.py'))
        self.assertEqual(project_planner.complete_files('{"name": "x", "files": [{"path": "a'), ('x', {}, ''))
        self.assertEqual(project_planner.complete_files('nada'), ('', {}, ''))
        whole = '{"name": "x", "files": [{"path": "a.py", "content": "y = 1"}'
        self.assertEqual(project_planner.complete_files(whole + ']}')[2], None)      # fechou
        self.assertEqual(project_planner.complete_files(whole + ', ')[2], '')        # cortada entre dois arquivos

    def test_a_cut_between_two_files_is_not_reported_as_complete(self):
        between = '{"name": "x", "files": [{"path": "index.html", "content": "<h1>Padaria</h1>"}, ', True
        client = CutClient(between, between, between)
        params = plan(client, self.ASK)['steps'][0]['params']
        self.assertEqual(params['pending'], ['a resposta passou do limite de tamanho: pode faltar arquivo'])


class NoRegeneration(unittest.TestCase):
    """Na medição de 26/12/2026, um erro num arquivo ou um dados.db listado faziam gerar o projeto inteiro de novo."""
    ASK = 'crie um programa em python para somar gastos'

    def single(self, files):
        return json.dumps({'name': 'gastos', 'files': [{'path': p, 'content': c} for p, c in files.items()]}), False

    def test_a_data_file_in_the_list_is_dropped_without_asking_again(self):
        client = CutClient(self.single({'app.py': 'x = 1\n', 'dados.db': ''}))
        params = plan(client, self.ASK)['steps'][0]['params']
        self.assertEqual([f['path'] for f in params['manifest']['files']], ['app.py'])
        self.assertEqual(len(client.calls), 1)
        self.assertNotIn('pending', params)

    def test_a_syntax_error_rewrites_only_that_file(self):
        fixed = json.dumps({'files': [{'path': 'app.py', 'content': 'total = 1\n'}]}), False
        client = CutClient(self.single({'app.py': 'total( = 1\n', 'util.py': 'y = 2\n'}), fixed)
        params = plan(client, self.ASK)['steps'][0]['params']
        self.assertEqual({f['path']: f['content'] for f in params['manifest']['files']},
                         {'app.py': 'total = 1\n', 'util.py': 'y = 2\n'})
        self.assertEqual([c['system'] for c in client.calls][1:], [project_planner.FILES])
        self.assertIn('ESCREVA AGORA: app.py', client.calls[1]['user_content'])
        self.assertNotIn('pending', params)

    def test_the_file_list_of_a_large_project_skips_data_files(self):
        rows = project_planner.check_manifest({'files': [{'path': 'app.py'}, {'path': 'dados.sqlite'}]})
        self.assertEqual([r['path'] for r in rows], ['app.py'])


class ForgottenImport(unittest.TestCase):
    """Na medição de 26/12/2026, duas de três falhas eram `import os` e `import sqlite3` esquecidos."""

    def test_the_standard_import_is_added_without_asking_the_model(self):
        code = ('"""Rotas."""\nfrom __future__ import annotations\n\n'
                'def base():\n    return sqlite3.connect(os.path.join("dados", "x.db"))\n')
        client = CutClient((json.dumps({'name': 'vagas', 'files': [{'path': 'routes.py', 'content': code}]}), False))
        params = plan(client, 'crie um programa em python para vagas')['steps'][0]['params']
        content = params['manifest']['files'][0]['content']
        self.assertEqual(content.split('\n')[:4],
                         ['"""Rotas."""', 'from __future__ import annotations', 'import os', 'import sqlite3'])
        self.assertNotIn('pending', params)
        self.assertEqual(len(client.calls), 1)

    def test_a_name_that_needs_another_kind_of_import_is_left_for_the_repair(self):
        for code in ('print(datetime.now())\n', 'total = os + 1\n', 'print(dados.total)\n', 'x = math.nada(1)\n'):
            self.assertEqual(project_planner.add_imports(code), code, code)

    def test_the_shebang_stays_first(self):
        self.assertEqual(project_planner.add_imports('#!/usr/bin/env python3\nprint(sys.argv)\n'),
                         '#!/usr/bin/env python3\nimport sys\nprint(sys.argv)\n')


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
