"""Projeto grande em etapas: manifesto, arquivos em lotes e conferência local entre eles.

Uma resposta única para um sistema inteiro passa do limite (o raciocínio conta no mesmo teto) e, cortada, não
entrega nada. Aqui o modelo primeiro descreve os arquivos e depois escreve poucos por vez, recebendo só as
interfaces do que já existe. Nada é gravado nem executado: o resultado continua sendo um manifesto para o
construtor determinístico (core/artifact_builder.py), com o que ficou pendente declarado.
"""
from __future__ import annotations

import ast
import builtins
import importlib
import json
import posixpath
import re
import symtable
from pathlib import PurePosixPath

from core.artifact_builder import TEXT_EXT, validate_project

MAX_PLANNED = 30
BATCH_FILES = 3
BATCH_TOKENS = 16000          # mesmo teto de uma resposta única; o que muda é o tamanho de cada etapa
INTERFACE_BUDGET = 9000       # caracteres de interfaces já escritas enviados a cada etapa
REQUEST_BUDGET = 12000


def _object(properties):
    return {'type': 'object', 'properties': properties, 'required': list(properties), 'additionalProperties': False}


_TEXT = {'type': 'string'}
_TEXTS = {'type': 'array', 'items': _TEXT}
MANIFEST_SCHEMA = _object({'name': _TEXT, 'summary': _TEXT, 'files': {'type': 'array', 'items': _object({
    'path': _TEXT, 'purpose': _TEXT, 'exports': _TEXTS, 'imports': _TEXTS})}})
FILES_SCHEMA = _object({'files': {'type': 'array', 'items': _object({'path': _TEXT, 'content': _TEXT})}})

MANIFEST = f'''Planeje um projeto de software antes de escrever o código. Devolva só o manifesto, sem conteúdo.
JSON: name (ASCII curto, letras, números, _ e -), summary (1-2 frases), files.
Cada arquivo: path relativo com /, purpose (uma frase com a responsabilidade), exports (funções, classes e constantes
públicas que ele define), imports (paths de OUTROS arquivos deste manifesto que ele usa).
Regras: cubra TODOS os requisitos do pedido; no máximo {MAX_PLANNED} arquivos; módulos pequenos e coesos (nenhum acima
de ~250 linhas; divida telas e relatórios em arquivos separados); sem ciclos de importação; inclua README.md com como
instalar e executar; testes só se o pedido pedir ou couberem. Extensões aceitas: {' '.join(sorted(TEXT_EXT))}.'''

FILES = '''Escreva o conteúdo completo SOMENTE dos arquivos pedidos nesta etapa, seguindo o manifesto.
JSON: {"files":[{"path":"...","content":"conteudo completo"}]}, com exatamente os paths pedidos.
Importe só nomes que aparecem nas interfaces já escritas ou nos exports do manifesto, com as mesmas assinaturas.
Código completo: sem TODO, sem reticências no lugar de código, sem comentários longos. Preserve o idioma do pedido.
Valide o que o programa recebe (digitado, argumento ou arquivo): número recusa NaN e Infinity; em pedido em português
aceite "1.234,50" e "1234.50"; entrada inválida mostra uma mensagem curta, sem rastro de exceção. Não use segredos.
O sistema grava os arquivos e confere o conteúdo; não executa o programa.'''

_NAMED_FILE = re.compile(r'\b[\w./-]*\w\.(?:py|js|mjs|ts|tsx|jsx|html|css|json|md|toml|txt|sql|yaml|yml|ini|cfg)\b', re.I)


def is_large(request: str, skills: dict) -> bool:
    """Vale dividir: muitos arquivos citados, ou um programa profissional (que não cabe numa resposta só)."""
    named = {m.group(0).lower().rsplit('/', 1)[-1] for m in _NAMED_FILE.finditer(request or '')}
    if len(named) >= 6:
        return True
    return skills.get('complexity') == 'professional' and skills.get('project_type') != 'static_site'


def _path_ok(path) -> bool:
    if not isinstance(path, str) or not path or '\\' in path or ':' in path:
        return False
    rel = PurePosixPath(path)
    if rel.is_absolute() or '..' in rel.parts or rel.as_posix() != path:
        return False
    return rel.suffix.lower() in TEXT_EXT or rel.name in ('.gitignore', '.env.example')


# O programa cria ou recebe estes sozinho; o modelo às vezes os lista e o projeto inteiro era recusado e refeito
_DATA_EXT = {'.db', '.sqlite', '.sqlite3', '.dat', '.bin', '.pyc', '.png', '.jpg', '.jpeg', '.gif', '.ico', '.webp',
             '.pdf', '.xlsx', '.zip', '.exe', '.dll'}


def _is_data(path) -> bool:
    return isinstance(path, str) and PurePosixPath(path).suffix.lower() in _DATA_EXT


def repairable(project: dict) -> bool:
    """Tira os arquivos de dados e diz se o resto pode ser consertado arquivo a arquivo, sem refazer tudo."""
    project['files'] = [f for f in project['files'] if not (isinstance(f, dict) and _is_data(f.get('path')))]
    return bool(project['files']) and all(isinstance(f, dict) and _path_ok(f.get('path'))
                                          and isinstance(f.get('content'), str) for f in project['files'])


def check_manifest(manifest) -> list:
    if not isinstance(manifest, dict) or not isinstance(manifest.get('files'), list):
        raise ValueError('Manifesto sem lista de arquivos.')
    rows, seen = [], set()
    for row in manifest['files']:
        path = row.get('path') if isinstance(row, dict) else None
        if _is_data(path):
            continue
        if not _path_ok(path):
            raise ValueError(f'Caminho inválido no manifesto: {path!r}')
        if path.casefold() in seen:
            raise ValueError(f'Caminho repetido no manifesto: {path}')
        seen.add(path.casefold())
        rows.append({'path': path, 'purpose': str(row.get('purpose') or '')[:300],
                     'exports': [str(x)[:120] for x in row.get('exports') or []][:30],
                     'imports': [str(x)[:200] for x in row.get('imports') or []][:20]})
    if not 1 <= len(rows) <= MAX_PLANNED:
        raise ValueError(f'O manifesto deve ter de 1 a {MAX_PLANNED} arquivos.')
    return rows


def order(rows: list) -> list:
    """Dependências primeiro; testes e documentação no fim. Ciclo não trava: entra na ordem em que apareceu."""
    by_path = {r['path']: r for r in rows}
    done, visiting, out = set(), set(), []

    def visit(path):
        if path in done or path in visiting:
            return
        visiting.add(path)
        for dep in by_path[path]['imports']:
            if dep in by_path:
                visit(dep)
        visiting.discard(path)
        done.add(path)
        out.append(by_path[path])

    def late(row):
        name = PurePosixPath(row['path']).name.lower()
        return 2 if name.endswith(('.md', '.txt')) else 1 if name.startswith('test') or '/tests/' in row['path'] else 0

    for row in sorted(rows, key=late):
        visit(row['path'])
    return sorted(out, key=late)


def interface(path: str, content: str, limit: int = 1500) -> str:
    """O que outro arquivo precisa saber deste: assinaturas em Python; o começo, nos demais."""
    if not path.endswith('.py'):
        return '\n'.join(content.splitlines()[:12])[:limit]
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return content[:limit]

    def signature(node, indent=''):
        text = f'{indent}def {node.name}({ast.unparse(node.args)})'
        return text + (f' -> {ast.unparse(node.returns)}' if node.returns else '')

    lines = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            lines.append(signature(node))
        elif isinstance(node, ast.ClassDef):
            bases = ', '.join(ast.unparse(b) for b in node.bases)
            lines.append(f'class {node.name}({bases}):' if bases else f'class {node.name}:')
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if item.name == '__init__' or not item.name.startswith('_'):
                        lines.append(signature(item, '    '))
                elif isinstance(item, (ast.AnnAssign, ast.Assign)):
                    lines.append('    ' + ast.unparse(item)[:120])
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            lines.append(ast.unparse(node)[:160])
    return '\n'.join(lines)[:limit]


def _interfaces(done: dict, batch: list) -> str:
    wanted = {dep for row in batch for dep in row['imports']}
    blocks, used = [], 0
    # O que a etapa importa vem primeiro; o resto entra enquanto couber
    for path in sorted(done, key=lambda p: p not in wanted):
        block = f'=== {path} ===\n{interface(path, done[path])}'
        if used + len(block) > INTERFACE_BUDGET:
            continue
        blocks.append(block)
        used += len(block)
    return '\n'.join(blocks) or '(nenhum ainda)'


def _file_error(path: str, content) -> str:
    if not isinstance(content, str) or (not content.strip() and PurePosixPath(path).name != '__init__.py'):
        return f'{path}: conteúdo vazio'
    try:
        if path.endswith('.py'):
            ast.parse(content, filename=path)
        elif path.endswith('.json'):
            json.loads(content)
    except (SyntaxError, ValueError) as error:
        return f'{path}: {str(error)[:160]}'
    return ''


def complete_files(raw: str) -> tuple:
    """(nome do projeto, arquivos que vieram inteiros, onde parou) de uma resposta que pode ter sido cortada.

    Onde parou: None = a lista de arquivos fechou; "caminho" = o arquivo que ficou pela metade; "" = cortada
    entre um arquivo e outro."""
    raw = raw or ''
    name, start = re.search(r'"name"\s*:\s*"([\w .-]{1,80})"', raw), re.search(r'"files"\s*:\s*\[', raw)
    if not start:
        return (name[1] if name else ''), {}, ''
    decoder, at, files = json.JSONDecoder(), start.end(), {}
    while True:
        at = re.compile(r'[\s,]*').match(raw, at).end()
        try:
            row, at = decoder.raw_decode(raw, at)
        except ValueError:
            break
        if isinstance(row, dict) and _path_ok(row.get('path')) and not _file_error(row['path'], row.get('content')):
            files[row['path']] = row['content']
    cut = re.compile(r'\{\s*"path"\s*:\s*"([^"\\]+)"').match(raw, at)
    stopped = None if raw.startswith(']', at) else cut[1] if cut and _path_ok(cut[1]) else ''
    return (name[1] if name else ''), files, stopped


def resume(ask, raw: str, say=lambda message: None):
    """Depois de um corte, pede só o que falta: (manifesto, o que ficou pela metade), ou None se nada se aproveita.

    `ask(acréscimo)` faz a mesma chamada de antes com o texto a mais. Refazer o projeto inteiro em etapas jogava
    fora os arquivos prontos e era a parte longa da demora."""
    name, files, cut = complete_files(raw)
    if not files:
        return None
    for _ in range(2):
        say(f'A resposta foi cortada: mantendo {len(files)} arquivo(s) e escrevendo o que falta')
        answer = ask('\nA resposta anterior foi cortada no limite de tamanho. Estes arquivos já estão prontos; '
                     f'não os repita:\n{_interfaces(files, [])}\n\nEscreva SOMENTE os arquivos que ainda faltam '
                     'para o projeto funcionar' + (f', começando por {cut}' if cut else '') + ', de forma enxuta.')
        _, more, cut = complete_files(answer)
        for path, content in more.items():
            files.setdefault(path, content)
        if cut is None:
            break
    manifest = {'name': name or 'projeto', 'files': [{'path': path, 'content': content} for path, content in files.items()]}
    if cut is None or cut in files:
        return manifest, []
    return manifest, [f'{cut}: passou do limite de tamanho e não foi entregue' if cut
                      else 'a resposta passou do limite de tamanho: pode faltar arquivo']


def _module_of(path: str) -> str:
    parts = PurePosixPath(path).with_suffix('').parts
    return '.'.join(parts[:-1] if parts[-1] == '__init__' else parts)


def import_problems(files: dict) -> dict:
    """{arquivo: [problemas]}: nome importado de um módulo do projeto que ele não define."""
    modules, defined = {}, {}
    for path, content in files.items():
        if not path.endswith('.py'):
            continue
        try:
            tree = ast.parse(content)
        except SyntaxError:
            continue
        modules[_module_of(path)] = path
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(node.name)
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                names.add(node.id)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                names.update((a.asname or a.name).split('.')[0] for a in node.names)
        defined[path] = names
    packages = {m.rsplit('.', i)[0] for m in modules for i in range(1, m.count('.') + 1)}
    problems: dict = {}
    for path, content in files.items():
        if not path.endswith('.py'):
            continue
        try:
            tree = ast.parse(content)
        except SyntaxError:
            continue
        here = _module_of(path).split('.')
        base = here if PurePosixPath(path).name == '__init__.py' else here[:-1]
        for node in ast.walk(tree):
            if not isinstance(node, ast.ImportFrom):
                continue
            if node.level:
                prefix = base[:len(base) - node.level + 1]
                target = '.'.join(prefix + ([node.module] if node.module else []))
            else:
                target = node.module or ''
            source = modules.get(target)
            if source is None:
                local_root = target.split('.')[0]
                if node.level or (target and (local_root in packages or local_root in modules) and target not in packages):
                    problems.setdefault(path, []).append(f'módulo {target!r} não existe no projeto')
                continue
            for alias in node.names:
                if alias.name != '*' and alias.name not in defined[source] and f'{target}.{alias.name}' not in modules:
                    problems.setdefault(path, []).append(f'{alias.name!r} não existe em {source}')
    return problems


_IMPLICIT = {'__file__', '__cached__', '__path__', '__module__', '__qualname__', '__class__', '__annotations__'}


def undefined_names(content: str) -> list:
    """Nomes que o arquivo usa e ninguém define: um datetime sem import passava na conferência de sintaxe."""
    if re.search(r'^\s*from\s+\S+\s+import\s+\*|\b(?:globals|exec)\s*\(', content, re.M):
        return []                               # nomes criados em tempo de execução: não dá para afirmar que faltam
    try:
        tables = [symtable.symtable(content, '<arquivo>', 'exec')]
    except (SyntaxError, ValueError):
        return []
    for table in tables:                        # a lista cresce enquanto percorre: todos os escopos
        tables.extend(table.get_children())
    symbols = [(table is tables[0], s) for table in tables for s in table.get_symbols()]
    defined = {s.get_name() for top, s in symbols
               if (top or s.is_declared_global()) and (s.is_assigned() or s.is_imported() or s.is_namespace())}
    return sorted({s.get_name() for top, s in symbols
                   if s.is_referenced() and (top or s.is_global()) and s.get_name() not in defined | _IMPLICIT
                   and not hasattr(builtins, s.get_name())})


# Módulos padrão que o modelo pequeno usa e esquece de importar
_FORGOTTEN = {'csv', 'datetime', 'hashlib', 'json', 'math', 'os', 'pathlib', 'random', 're', 'shutil', 'sqlite3',
              'string', 'sys', 'time', 'uuid'}


def add_imports(content: str) -> str:
    """Põe o `import` que falta, sem chamar o modelo, só quando todo uso do nome é `módulo.algo` que existe.

    `datetime.now()` sem import pede `from datetime import datetime`: aqui não mexe, e o conserto normal decide."""
    names = [name for name in undefined_names(content) if name in _FORGOTTEN]
    if not names:
        return content
    nodes = list(ast.walk(ast.parse(content)))
    attribute = {id(n.value): n.attr for n in nodes if isinstance(n, ast.Attribute)}
    wanted = [f'import {name}' for name in names
              if all(id(n) in attribute and hasattr(importlib.import_module(name), attribute[id(n)])
                     for n in nodes if isinstance(n, ast.Name) and n.id == name)]
    head = 1 if content.startswith('#!') else 0          # depois do shebang, da docstring e do __future__
    for index, node in enumerate(ast.parse(content).body):
        docstring = (index == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
                     and isinstance(node.value.value, str))
        if not (docstring or isinstance(node, ast.ImportFrom) and node.module == '__future__'):
            break
        head = node.end_lineno
    lines = content.split('\n')
    lines[head:head] = wanted
    return '\n'.join(lines)


def code_problems(files: dict) -> dict:
    """{arquivo: [problemas]}: import que o projeto não tem e nome usado sem definição."""
    problems = import_problems(files)
    for path, content in files.items():
        names = undefined_names(content) if path.endswith('.py') else []
        if names:
            problems.setdefault(path, []).append('usa sem importar nem definir: ' + ', '.join(names[:6]))
    return problems


# Arquivo local que o código manda abrir: tela do Flask/Jinja, estático, script e folha de estilo
_CITED = re.compile(
    r"""(?:render_template\(|\{%-?\s*(?:extends|include)\s)\s*['"](?P<template>[^'"{}]+)['"]"""
    r"""|url_for\(\s*['"]static['"]\s*,\s*filename\s*=\s*['"](?P<static>[^'"{}]+)['"]"""
    r"""|<(?:script\b[^>]*?\ssrc|link\b[^>]*?\shref)\s*=\s*['"](?P<asset>[^'"{}:#?]+)(?=['"#?])""")


# Comando que o README manda rodar ("python app.py"): o README sozinho saía como projeto pronto
_RUN = re.compile(r'^[ \t]*(?:\$[ \t]*)?(?:python3?|py|node)[ \t]+(?P<run>[\w./-]+\.(?:py|mjs|js))\b', re.M)


def missing_files(files: dict) -> dict:
    """{arquivo que falta: (quem cita, a linha)}: o que o código abre ou o README manda rodar e não foi entregue."""
    missing: dict = {}
    for source, content in files.items():
        if not source.endswith(('.py', '.html', '.htm', '.jinja', '.j2', '.md')):
            continue
        parts = PurePosixPath(source).parts[:-1]
        # pasta do programa: a que contém templates/, ou a do próprio arquivo
        base = '/'.join(parts[:parts.index('templates')] if 'templates' in parts else parts)
        for match in (_RUN if source.endswith('.md') else _CITED).finditer(content):
            found = match.groupdict()
            template, static, asset, run = (found.get(name) for name in ('template', 'static', 'asset', 'run'))
            if asset:
                if asset.startswith('//') or PurePosixPath(asset).suffix.lower() not in TEXT_EXT:
                    continue
                if asset.startswith('/'):
                    static, asset = asset[8:] if asset.startswith('/static/') else '', asset.lstrip('/')
                elif 'templates' in parts:          # endereço relativo à página, não ao arquivo: não dá para saber
                    continue
                else:
                    asset = posixpath.normpath(posixpath.join(base, asset))
            wanted = (f'templates/{template}' if template else f'static/{static}' if static
                      else posixpath.normpath(run) if run else asset)
            target = posixpath.join(base, wanted) if template or static or run else wanted
            if (not _path_ok(target) or {'dist', 'build', 'node_modules'} & set(PurePosixPath(target).parts)
                    or any(p == wanted or p.endswith('/' + wanted) for p in files)):
                continue
            line = content[content.rfind('\n', 0, match.start()) + 1:].split('\n', 1)[0].strip()
            missing.setdefault(target, (source, line[:200]))
    return missing


def finish(agent, request: str, project: dict, guide: str, effort, say=lambda message: None, rows=()) -> list:
    """Uma rodada de conserto: reescreve o que tem erro, escreve o que é citado e faltou e devolve o que restar."""
    for entry in project['files']:
        if entry['path'].endswith('.py'):
            entry['content'] = add_imports(entry['content'])
    files = {f['path']: f['content'] for f in project['files']}
    broken, missing = _problems(files), missing_files(files)
    if broken or missing:
        new = [{'path': path, 'purpose': f'citado em {source}: {line}', 'exports': [], 'imports': [source]}
               for path, (source, line) in missing.items()]
        outline = [r for r in rows or [{'path': p, 'purpose': '', 'exports': [], 'imports': []} for p in files]
                   if r['path'] not in missing]
        wanted = (new + [r for r in outline if r['path'] in broken])[:2 * BATCH_FILES]
        say('Conferindo os arquivos e consertando: ' + ', '.join(r['path'] for r in wanted))
        feedback = ''
        if broken:
            feedback += '\nCORRIJA: ' + '; '.join(f'{p}: {", ".join(v[:3])}' for p, v in broken.items())[:1500]
        if missing:
            feedback += '\nCITADOS PELO CÓDIGO E NÃO ESCRITOS: ' + ', '.join(missing)
        # o que vai ser reescrito e quem cita o que faltou: o modelo conserta vendo o que já existe
        involved = list(dict.fromkeys([r['path'] for r in wanted if r['path'] in files]
                                      + [source for source, _ in missing.values()]))
        feedback += '\nVersão atual:\n' + '\n'.join(f'=== {p} ===\n{files[p][:6000]}' for p in involved[:BATCH_FILES])
        run = _Run(agent, request, {}, outline + new, guide, effort, say)
        run.done = dict(files)
        for start in range(0, len(wanted), BATCH_FILES):
            run.write(wanted[start:start + BATCH_FILES], feedback)      # o que não vier certo fica como estava
        project['files'] = [{'path': path, 'content': content} for path, content in run.done.items()]
        files = run.done
    from agents.code_skills import analyze
    only_text = (all(path.lower().endswith(('.md', '.txt')) for path in files)
                 and analyze(request)['project_type'] != 'documentation')
    return (['o projeto veio só com texto, sem nenhum arquivo de código'] * only_text
            + [f'{path}: citado em {source} e não foi entregue' for path, (source, _) in missing_files(files).items()]
            + [f'{path}: {", ".join(values[:2])}' for path, values in _problems(files).items()])


def _problems(files: dict) -> dict:
    """O que a conferência de código acha, mais o arquivo que nem chega a ser lido (erro de sintaxe)."""
    problems = code_problems(files)
    for path, content in files.items():
        error = content.strip() and _file_error(path, content)
        if error:
            problems.setdefault(path, []).append(error.split(': ', 1)[1])
    return problems


def truncated(client) -> int:
    """Quantas respostas o cliente já cortou no limite de tokens (sem o contador, 0)."""
    try:
        return int((client.metrics or {}).get('truncated', 0))
    except (AttributeError, TypeError, ValueError):
        return 0


class _Run:
    def __init__(self, agent, request, manifest, rows, guide, effort, say):
        self.agent, self.request, self.manifest, self.rows = agent, request[:REQUEST_BUDGET], manifest, rows
        self.guide, self.effort, self.say = guide, effort, say
        self.done: dict = {}
        self.errors: list = []

    def outline(self) -> str:
        return '\n'.join(f"- {r['path']}: {r['purpose']}"
                         + (f" | exports: {', '.join(r['exports'])}" if r['exports'] else '') for r in self.rows)

    def ask(self, batch: list, feedback: str, effort) -> dict:
        wanted = ', '.join(r['path'] for r in batch)
        raw = self.agent._client.message(
            model=self.agent.model, system=FILES,
            user_content=(f'PEDIDO: {self.request}\n\nMANIFESTO:\n{self.outline()}\n\nINTERFACES JÁ ESCRITAS:\n'
                          f'{_interfaces(self.done, batch)}\n\nESCREVA AGORA: {wanted}{self.guide}{feedback}'),
            max_tokens=BATCH_TOKENS, effort=effort, agent=self.agent.name, json_schema=FILES_SCHEMA)
        data = json.loads(raw.strip())
        return {row['path']: row['content'] for row in data.get('files', [])
                if isinstance(row, dict) and isinstance(row.get('path'), str)}

    def write(self, batch: list, feedback: str = '', effort=None, attempt: int = 1) -> None:
        """Escreve um lote; cortado, divide em dois; o que não vier certo é pedido de novo, um por vez."""
        effort = effort or self.effort
        before = truncated(self.agent._client)
        try:
            files = self.ask(batch, feedback, effort)
        except (ValueError, TypeError, KeyError) as error:
            if truncated(self.agent._client) > before:
                if len(batch) > 1:
                    half = len(batch) // 2
                    self.write(batch[:half])
                    self.write(batch[half:])
                elif attempt == 1:
                    self.write(batch, '\nA resposta anterior foi cortada no limite: escreva uma versão enxuta.',
                               'low', 2)
                else:
                    self.errors.append(f"{batch[0]['path']}: passou do limite de tamanho")
                return
            files, failure = {}, f'resposta inválida ({type(error).__name__})'
        else:
            failure = ''
        missing = []
        for row in batch:
            path = row['path']
            problem = _file_error(path, files.get(path)) if path in files else f'{path}: não veio'
            if problem:
                missing.append((row, problem))
                failure = problem
            else:
                self.done[path] = files[path]
        if missing and attempt == 1:
            for row, problem in missing:       # o modelo pequeno devolve menos arquivos do que o pedido
                self.write([row], f'{feedback}\nA tentativa anterior foi reprovada: {problem}. Corrija.', effort, 2)
        elif missing:
            self.errors.append(failure)


def _plan(agent, request: str, guide: str):
    """O manifesto, com uma segunda tentativa; a falha sai em linguagem de gente, nunca como erro do leitor de JSON."""
    feedback, effort, failure = '', 'medium', ''
    for _ in range(2):
        before = truncated(agent._client)
        raw = agent._client.message(model=agent.model, system=MANIFEST,
                                    user_content='PEDIDO: ' + request[:REQUEST_BUDGET] + guide + feedback,
                                    max_tokens=BATCH_TOKENS, effort=effort, agent=agent.name,
                                    json_schema=MANIFEST_SCHEMA)
        try:
            manifest = json.loads(raw.strip())
            return manifest, order(check_manifest(manifest))
        except (ValueError, TypeError, KeyError) as error:
            if truncated(agent._client) > before:
                failure = 'o projeto ficou grande demais até para listar os arquivos; nada foi gravado. Peça por partes.'
                feedback, effort = '\nO manifesto anterior foi cortado no limite: use propósitos curtos.', 'low'
            else:
                failure = 'o plano dos arquivos veio inválido; nada foi gravado.'
                feedback = '\nManifesto anterior reprovado: ' + str(error)[:300]
    raise ValueError(failure)


def generate(agent, request: str, guide: str, effort, say=lambda message: None) -> dict:
    """Devolve {'manifest', 'pending', 'notes', 'planned'}. Levanta ValueError se não houver o que gravar."""
    say('Planejando os arquivos do projeto')
    manifest, rows = _plan(agent, request, guide)
    run = _Run(agent, request, manifest, rows, guide, effort, say)
    for start in range(0, len(rows), BATCH_FILES):
        batch = rows[start:start + BATCH_FILES]
        say(f'Escrevendo os arquivos {start + 1}-{start + len(batch)} de {len(rows)}')
        run.write(batch)
    if not run.done:
        raise ValueError('nenhum arquivo foi gerado: ' + '; '.join(run.errors[:3]))
    project = {'name': manifest.get('name'),
               'files': [{'path': r['path'], 'content': run.done[r['path']]} for r in rows if r['path'] in run.done]}
    notes = finish(agent, request, project, guide, effort, say, rows)
    validate_project(project)
    have = {f['path'] for f in project['files']}
    pending = [r['path'] for r in rows if r['path'] not in have]
    return {'manifest': project, 'pending': pending, 'notes': notes, 'planned': len(have | {r['path'] for r in rows}),
            'errors': run.errors[:6]}
