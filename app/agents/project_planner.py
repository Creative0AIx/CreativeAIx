"""Projeto grande em etapas: manifesto, arquivos em lotes e conferência local entre eles.

Uma resposta única para um sistema inteiro passa do limite (o raciocínio conta no mesmo teto) e, cortada, não
entrega nada. Aqui o modelo primeiro descreve os arquivos e depois escreve poucos por vez, recebendo só as
interfaces do que já existe. Nada é gravado nem executado: o resultado continua sendo um manifesto para o
construtor determinístico (core/artifact_builder.py), com o que ficou pendente declarado.
"""
from __future__ import annotations

import ast
import json
import re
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


def check_manifest(manifest) -> list:
    if not isinstance(manifest, dict) or not isinstance(manifest.get('files'), list):
        raise ValueError('Manifesto sem lista de arquivos.')
    rows, seen = [], set()
    for row in manifest['files']:
        path = row.get('path') if isinstance(row, dict) else None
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
        """Escreve um lote; cortado, divide em dois; reprovado, tenta mais uma vez com o motivo."""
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
                missing.append(row)
                failure = problem
            else:
                self.done[path] = files[path]
        if missing and attempt == 1:
            self.write(missing, f'\nA tentativa anterior foi reprovada: {failure}. Corrija.', effort, 2)
        elif missing:
            self.errors.append(failure)

    def repair_imports(self) -> dict:
        """Uma rodada para os arquivos que importam o que não existe; devolve o que continuar errado."""
        problems = import_problems(self.done)
        if not problems:
            return {}
        rows = [r for r in self.rows if r['path'] in problems][:BATCH_FILES]
        notes = '; '.join(f'{p}: {", ".join(v[:3])}' for p, v in problems.items())
        previous = {row['path']: self.done[row['path']] for row in rows}
        self.say(f'Conferindo os imports entre os arquivos ({len(problems)} para corrigir)')
        self.write(rows, f'\nCORRIJA os imports destes arquivos ({notes[:1500]}). Versão atual:\n'
                   + '\n'.join(f'=== {p} ===\n{c[:6000]}' for p, c in previous.items()), attempt=2)
        return import_problems(self.done)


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
    broken = run.repair_imports()
    project = {'name': manifest.get('name'),
               'files': [{'path': r['path'], 'content': run.done[r['path']]} for r in rows if r['path'] in run.done]}
    validate_project(project)
    pending = [r['path'] for r in rows if r['path'] not in run.done]
    notes = [f'{path}: {", ".join(values[:2])}' for path, values in broken.items()]
    return {'manifest': project, 'pending': pending, 'notes': notes, 'planned': len(rows),
            'errors': run.errors[:6]}
