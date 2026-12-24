"""Build artifacts from bounded manifests. Model text is never executed.

Project files are written to a new directory. Spreadsheet manifests expose only
cells, local formulas, formatting and charts, never macros, links or Python.
"""
import ast
import hashlib
import json
import math
import os
import re
from pathlib import Path, PurePosixPath

MAX_FILES = 40
MAX_CONTENT = 1024 * 1024
MAX_ROWS = 5000
MAX_COLS = 100
# Texto que o construtor só grava, nunca executa: web, dados e as linguagens comuns. Scripts que o Windows abre
# direto (.bat, .cmd, .ps1, .vbs) e binários ficam de fora. Sem os dados, "inclua um CSV de exemplo" falhava.
TEXT_EXT = {'.py', '.html', '.htm', '.css', '.js', '.mjs', '.ts', '.tsx', '.jsx', '.json', '.md',
            '.txt', '.toml', '.yaml', '.yml', '.sql', '.svg', '.xml', '.ini', '.cfg', '.gitignore',
            '.csv', '.tsv', '.jsonl', '.vue', '.svelte', '.java', '.kt', '.go', '.rs', '.rb', '.php', '.c',
            '.h', '.cpp', '.hpp', '.cs', '.swift'}
# Função (SUM(, cmd|), referência de célula logo após o sinal (+A1, -$B$2) ou separadores de DDE/outra aba.
_FORMULA_LIKE = re.compile(r"[A-Za-z_][A-Za-z0-9_.]*\s*\(|^[+\-@]\s*\$?[A-Za-z]{1,3}\$?\d|[|!]")
FORMULAS = {'SUM','AVERAGE', 'MIN', 'MAX', 'COUNT', 'COUNTA', 'COUNTIF', 'SUMIF', 'IF', 'ROUND', 'ABS'}


def _name(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}', value):
        raise ValueError('Nome deve conter apenas letras, numeros, _ e - (ate 64 caracteres).')
    return value


def _file_name(value):
    _name(value)
    if re.fullmatch(r'(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])', value, re.I):
        raise ValueError('Nome reservado pelo sistema de arquivos do Windows.')
    return value


def _inert_table(path, content):
    """CSV abre no Excel: campo que viraria fórmula é recusado, como nas planilhas (número negativo passa)."""
    for line in content.splitlines():
        for field in re.split(r'[;,\t]', line):
            value = field.strip().strip('"').strip()
            if value.startswith('=') or (value.startswith(('+', '-', '@')) and _FORMULA_LIKE.search(value)):
                raise ValueError(f'{path}: o campo "{value[:40]}" viraria formula no Excel; escreva como texto comum.')


def validate_project(manifest):
    if not isinstance(manifest, dict):
        raise ValueError('Manifesto deve ser um objeto.')
    _name(manifest.get('name'))
    files = manifest.get('files')
    if not isinstance(files, list) or not 1 <= len(files) <= MAX_FILES:
        raise ValueError('Projeto deve conter de 1 a 40 arquivos.')
    seen, total = set(), 0
    for entry in files:
        if not isinstance(entry, dict):
            raise ValueError('Arquivo invalido.')
        path, content = entry.get('path'), entry.get('content')
        if not isinstance(path, str) or not isinstance(content, str):
            raise ValueError('path/content devem ser texto.')
        rel = PurePosixPath(path)
        if ('\\' in path or ':' in path or rel.is_absolute() or '..' in rel.parts
                or not rel.parts or rel.as_posix() != path
                or any((p.startswith('.') and p not in ('.gitignore', '.env.example', '.github')) or p.endswith((' ', '.')) for p in rel.parts)
                or any(re.match(r'^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)', p, re.I) for p in rel.parts)):
            raise ValueError(f'Caminho invalido: {path}')
        if rel.suffix.lower() not in TEXT_EXT and rel.name not in ('.gitignore', '.env.example'):
            # A lista vai no erro: a segunda tentativa do modelo corrige em vez de repetir o mesmo arquivo
            raise ValueError(f'Tipo de arquivo nao suportado: {path}. Extensoes aceitas: {" ".join(sorted(TEXT_EXT))}')
        if rel.suffix.lower() in ('.csv', '.tsv'):
            _inert_table(path, content)
        key = path.casefold()
        if key in seen or any(key.startswith(old + '/') or old.startswith(key + '/') for old in seen):
            raise ValueError('Caminhos duplicados ou conflitantes.')
        seen.add(key)
        total += len(content.encode('utf-8'))
        if total > MAX_CONTENT:
            raise ValueError('Projeto excede 1 MiB.')
        if rel.suffix.lower() == '.py':
            ast.parse(content, filename=path)
        if rel.suffix.lower() == '.json':
            json.loads(content)
    return manifest


def _cell(value):
    if value is None or isinstance(value, bool):
        return
    if isinstance(value, (float, int)):
        if not math.isfinite(value):
            raise ValueError('Numero invalido.')
        return
    if not isinstance(value, str) or len(value) > 10000:
        raise ValueError('Celula invalida ou longa demais.')
    if value.startswith('='):
        # Deliberately small formula grammar: no external reference, DDE or dynamic functions.
        # Text literals ("Alimentação", "Atenção!") are data: they are blanked before checking the grammar.
        # Before, accents inside a literal rejected =SUMIF(B:B,"Alimentação",D:D) and every pt-BR spreadsheet
        # with totals per category failed after two attempts.
        if value.count('"') % 2:
            raise ValueError('Formula com aspas desbalanceadas.')
        body = re.sub(r'"(?:[^"]|"")*"', '""', value)
        if not re.fullmatch(r'[=A-Za-z0-9$():,+*/.<>&%^" _\-]+', body):
            raise ValueError('Formula contem recurso nao permitido.')
        if body.count('(') != body.count(')'):
            raise ValueError('Formula com parenteses desbalanceados.')   # o Excel abriria em modo de reparo
        functions = {m.upper() for m in re.findall(r'([A-Za-z_][A-Za-z_0-9]*)\s*\(', body)}
        if functions - FORMULAS:
            raise ValueError('Funcao de formula nao permitida.')
        if '!' in body or len(value) > 1000:
            raise ValueError('Formula deve usar apenas referencias da propria aba.')
    elif value.startswith(('+', '-', '@')) and _FORMULA_LIKE.search(value):
        # Gravado como texto, mas vira fórmula viva se a pessoa editar a célula no Excel (F2 + Enter).
        raise ValueError('Texto que pode ser interpretado como formula deve ser reformulado.')
    # Demais textos com + - @ ("+55 (11) 9999-0000", "-urgente", "@bia") são gravados como string e ficam;
    # a recusa ampla derrubava planilhas de contatos. O CSV continua escapando esses prefixos (document_formats).


def validate_workbook(manifest):
    if not isinstance(manifest, dict):
        raise ValueError('Manifesto deve ser objeto.')
    _file_name(manifest.get('name'))
    sheets = manifest.get('sheets')
    if not isinstance(sheets, list) or not 1 <= len(sheets) <= 6:
        raise ValueError('Planilha deve conter de 1 a 6 abas.')
    seen = set()
    for sheet in sheets:
        if not isinstance(sheet, dict):
            raise ValueError('Aba invalida.')
        title, rows = sheet.get('title'), sheet.get('rows')
        if (not isinstance(title, str) or not 1 <= len(title) <= 31 or re.search(r'[\\/*?:\[\]]', title)
                or title.casefold() in seen):
            raise ValueError('Titulo de aba invalido ou duplicado.')
        seen.add(title.casefold())
        if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ROWS:
            raise ValueError('Quantidade de linhas invalida.')
        for row in rows:
            if not isinstance(row, list) or not 1 <= len(row) <= MAX_COLS:
                raise ValueError('Linha invalida.')
            for value in row:
                _cell(value)
        charts = sheet.get('charts', [])
        if not isinstance(charts, list) or len(charts) > 4:
            raise ValueError('Graficos invalidos.')
        for chart in charts:
            if not isinstance(chart, dict) or chart.get('type') not in CHART_TYPES:
                raise ValueError('Tipo de grafico invalido.')
            col = chart.get('column')
            if type(col) is not int or not 2 <= col <= min(len(row) for row in rows):
                raise ValueError('Coluna de grafico invalida.')
    if len(json.dumps(manifest, ensure_ascii=False).encode('utf-8')) > MAX_CONTENT:
        raise ValueError('Manifesto excede 1 MiB.')
    return manifest


def _default_root():
    from core.product_paths import documents_home
    return documents_home()


MAX_SAME_NAME = 50
_APP_REPO = Path(__file__).resolve().parents[2]
# Rascunho dos testes e da avaliação (ignorados pelo git): únicas pastas do repositório que recebem projetos
_SCRATCH = tuple(_APP_REPO / 'app' / 'memory' / name for name in ('test_tmp', 'eval_tmp'))


def _free_name(base: Path, name: str) -> Path:
    """Nome limpo; se já existe, "nome (2)", "nome (3)"... Nunca reaproveita uma pasta existente."""
    for attempt in range(1, MAX_SAME_NAME + 1):
        candidate = base / (name if attempt == 1 else f"{name} ({attempt})")
        if not os.path.lexists(candidate):
            return candidate
    raise ValueError(f"Já existem {MAX_SAME_NAME} pastas com o nome {name}.")


def project_target(name: str, requested: str = "") -> Path:
    """Pasta final do projeto, decidida pelo host ANTES do efeito (nunca pelo plano do modelo).

    Pedido cita uma pasta: ela mesma, se ainda não existe ou está vazia; se já tem arquivos, uma subpasta
    nova com o nome do projeto dentro dela. Sem pasta no pedido: Documentos/Creative AIx/<nome>.
    Destinos de rede, com link, do sistema, internos de aplicativos ou dentro do próprio Creative AIx são recusados.
    """
    from core.artifact_export import ExportRefused, check_destination
    if not requested:
        return _free_name(_default_root(), name)
    path = Path(os.path.expandvars(os.path.expanduser(requested)))
    try:
        if os.path.lexists(path):
            folder = check_destination(str(path))
            target = folder if not any(folder.iterdir()) else _free_name(folder, name)
        else:
            check_destination(str(path.parent))
            target = path
    except ExportRefused as error:
        raise ValueError(str(error).replace("documentos", "projetos")) from error
    resolved = target.resolve()
    scratch = any(root.resolve() in resolved.parents for root in _SCRATCH)
    if (resolved == _APP_REPO or _APP_REPO in resolved.parents) and not scratch:
        raise ValueError("A pasta do próprio Creative AIx não recebe projetos.")
    return target


def build_project(manifest, root=None, folder=None):
    validate_project(manifest)
    if folder is not None:
        folder = Path(folder)
        if folder.exists():
            # Só a pasta vazia decidida pelo host; nunca escreve dentro de um projeto existente
            if not folder.is_dir() or any(folder.iterdir()):
                raise ValueError("A pasta de destino deixou de estar vazia antes da criação.")
        else:
            if folder.parent == _default_root():
                folder.parent.mkdir(parents=True, exist_ok=True)
            folder.mkdir()                       # pai precisa existir: não cria árvores fora do pedido
    else:
        root = Path(root) if root is not None else _default_root()
        root.mkdir(parents=True, exist_ok=True)
        folder = _free_name(root, manifest['name'])
        folder.mkdir()
    hashes = {}
    for entry in manifest['files']:
        target = folder / entry['path']
        target.parent.mkdir(parents=True, exist_ok=True)
        data = entry['content'].encode('utf-8')
        with target.open('xb') as stream:
            stream.write(data)
        hashes[entry['path']] = hashlib.sha256(data).hexdigest()
    verified = all(hashlib.sha256((folder / path).read_bytes()).hexdigest() == digest for path, digest in hashes.items())
    return {'success': verified, 'verified': verified, 'status': 'succeeded' if verified else 'failed',
            'result': 'Arquivos criados e conteudo conferido; o programa nao foi executado.\nPasta: ' + str(folder),
            'artifacts': {'folder': str(folder), 'files': [str(folder / path) for path in hashes]},
            'evidence': {'verifier': 'filesystem', 'checks': hashes, 'scope': 'artifact_content'}}


_TOTAL_ROW = re.compile(r'^\s*(?:sub)?tota(?:l|is)(?:\s+geral)?\s*:?\s*$|^\s*soma\s*:?\s*$', re.I)


CHART_TYPES = ('bar', 'line', 'pie')
_MONEY_HEADER = re.compile(r'(?:R\$|US\$|€|\b(?:valor|preço|preco|custo|receita|despesa|saldo)\b)', re.I)


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def reconcile_totals(manifest):
    """Linha de total no fim de uma aba vira =SUM do intervalo acima, conferida contra a soma das células.

    O valor literal escrito pelo planejador podia estar errado e a planilha saía "verificada" (o verificador
    comparava com o próprio manifesto). Devolve (manifesto novo, conferências); a planilha continua viva no Excel.
    """
    from copy import deepcopy
    from openpyxl.utils import get_column_letter
    manifest, checks = deepcopy(manifest), []
    for sheet in manifest['sheets']:
        rows = sheet['rows']
        if len(rows) < 4 or not _TOTAL_ROW.match(str(rows[-1][0] if rows[-1] else '')):
            continue
        last = len(rows)
        for c in range(1, len(rows[-1])):
            body = [row[c] if c < len(row) else None for row in rows[1:-1]]
            numbers = [v for v in body if _number(v)]
            if not numbers or len(numbers) < len([v for v in body if v not in (None, '')]):
                continue                     # coluna com texto: não é soma
            written, expected = rows[-1][c], round(math.fsum(numbers), 10)
            if not _number(written):
                continue                     # vazio (preço unitário não se soma) ou fórmula já escrita
            letter = get_column_letter(c + 1)
            rows[-1][c] = f'=SUM({letter}2:{letter}{last - 1})'
            checks.append({'sheet': sheet['title'], 'cell': f'{letter}{last}', 'expected': expected,
                           'written': written if _number(written) else None,
                           'status': 'ok' if _number(written) and abs(written - expected) <= 0.005 else 'corrigido'})
    return manifest, checks


def _money_columns(ws):
    """Colunas de dinheiro pelo cabeçalho ("Valor (R$)", "Custo"): formato de moeda nas células numéricas."""
    for c in range(2, ws.max_column + 1):
        if _MONEY_HEADER.search(str(ws.cell(1, c).value or '')):
            symbol = 'US$' if 'US$' in str(ws.cell(1, c).value) else ('€' if '€' in str(ws.cell(1, c).value) else 'R$')
            for r in range(2, ws.max_row + 1):
                cell = ws.cell(r, c)
                if _number(cell.value) or (isinstance(cell.value, str) and cell.value.startswith('=')):
                    cell.number_format = f'"{symbol}" #,##0.00'


def _shown_len(cell, column_sum):
    """Largura do texto que o Excel exibe: moeda com separadores, e a soma da coluna na fórmula de total."""
    value, fmt = cell.value, str(cell.number_format or '')
    if isinstance(value, str) and value.startswith('=SUM(') and column_sum is not None:
        value = column_sum
    if _number(value) and '#,##0.00' in fmt:
        symbol = fmt.split('"')[1] if fmt.count('"') >= 2 else ''
        return len(f'{symbol} {abs(value):,.2f}') + (1 if value < 0 else 0)
    if _number(value) and isinstance(value, float):
        return len(f'{value:.10g}')
    return len(str(value if value is not None else ''))


def _fit_widths(ws, widen=()):
    """Largura pelo texto exibido (antes: pelo número cru, e "R$ 1.234.567,89" virava "####")."""
    from openpyxl.utils import get_column_letter
    for c in range(1, ws.max_column + 1):
        numbers = [ws.cell(r, c).value for r in range(2, ws.max_row + 1) if _number(ws.cell(r, c).value)]
        column_sum = math.fsum(abs(v) for v in numbers) if numbers else None
        longest = max(_shown_len(ws.cell(r, c), column_sum) for r in range(1, ws.max_row + 1))
        width = min(60, max(12, longest + 2))
        if c in widen:
            width = min(80, width * 1.5)
        ws.column_dimensions[get_column_letter(c)].width = width


def _render_review(path):
    """Revisão no Excel quando ligada: no app (main.py) e com artifacts.render_review diferente de false. None = desligada."""
    from core import artifact_render_review
    if not artifact_render_review.ENABLED:
        return None
    try:
        from core.config import get_config
        if get_config().get('artifacts.render_review', True) is False:
            return None
    except Exception:
        pass
    return artifact_render_review.review_workbook(path)


def _narrow_columns(render):
    if not render or not render.get('available'):
        return {}
    from core.artifact_render_review import issues_by_column
    return issues_by_column(render)


def _render_evidence(render):
    if render is None:
        return {'status': 'desligada'}
    if not render.get('available'):
        return {'status': 'nao_rodou', 'reason': render.get('reason', '')}
    return {'status': 'conferida', 'engine': render.get('engine'), 'charts': render.get('charts', 0),
            'issues': (render.get('issues') or [])[:20], 'totals': render.get('totals') or [],
            'widened': render.get('widened') or {}}


def _chart_last_row(ws):
    """Última linha do gráfico: a linha de total no fim fica de fora (uma barra "Total" achata as outras;
    planilha de orçamento real de 15/12/2026)."""
    last = ws.max_row
    if last > 3 and _TOTAL_ROW.match(str(ws.cell(last, 1).value or '')):
        return last - 1
    return last


def build_workbook(manifest, root=None):
    validate_workbook(manifest)
    manifest, totals = reconcile_totals(manifest)
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.chart import BarChart, LineChart, PieChart, Reference
    from openpyxl.utils import get_column_letter
    root = Path(root) if root is not None else _default_root()
    root.mkdir(parents=True, exist_ok=True)
    folder = _free_name(root, manifest['name'])
    folder.mkdir()
    path = folder / (manifest['name'] + '.xlsx')

    def write(widen):
        """Escreve a planilha inteira a partir do manifesto (reabrir com openpyxl descartaria os gráficos)."""
        wb = Workbook()
        wb.remove(wb.active)
        try:
            for sheet in manifest['sheets']:
                ws = wb.create_sheet(sheet['title'])
                for row in sheet['rows']:
                    ws.append(row)
                for cell in ws[1]:
                    cell.font = Font(bold=True, color='FFFFFF')
                    cell.fill = PatternFill('solid', fgColor='263238')
                ws.freeze_panes = 'A2'
                ws.auto_filter.ref = ws.dimensions
                _money_columns(ws)
                _fit_widths(ws, widen.get(sheet['title'], ()))
                for i, spec in enumerate(sheet.get('charts', [])):
                    chart = {'bar': BarChart, 'line': LineChart, 'pie': PieChart}[spec['type']]()
                    last = _chart_last_row(ws)
                    chart.add_data(Reference(ws, min_col=spec['column'], max_col=spec['column'], min_row=1, max_row=last), titles_from_data=True)
                    chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=last))
                    ws.add_chart(chart, f'{get_column_letter(ws.max_column + 2)}{i * 16 + 2}')
            wb.save(path)
        finally:
            wb.close()

    write({})
    render = _render_review(path)
    narrow = _narrow_columns(render)
    if narrow:                                   # valor exibido como "####": alarga só essas colunas e confere de novo
        write(narrow)
        render = {**_render_review(path), 'widened': {k: sorted(v) for k, v in narrow.items()}}
    checked = load_workbook(path, data_only=False)
    try:
        verified = checked.sheetnames == [s['title'] for s in manifest['sheets']]
        for sheet in manifest['sheets']:
            ws = checked[sheet['title']]
            verified = verified and len(ws._charts) == len(sheet.get('charts', []))
            for r, row in enumerate(sheet['rows'], 1):
                for c, value in enumerate(row, 1):
                    verified = verified and ws.cell(r, c).value == (None if value == '' else value)
    finally:
        checked.close()
    fixed = [t for t in totals if t['status'] == 'corrigido']
    note = ''.join(f"\nTotal em {t['sheet']}!{t['cell']} corrigido: escrito {t['written']}, soma {t['expected']:.10g}; "
                   "agora é fórmula." for t in fixed)
    if render is not None:
        from core.artifact_render_review import summary
        note += '\n' + summary(render)
        calculated = {(t['sheet'], t['cell']): t['calculated'] for t in render.get('totals') or []}
        for check in totals:                    # gabarito: o Excel recalculou a fórmula e chegou à soma esperada?
            value = calculated.get((check['sheet'], check['cell']))
            if value is not None:
                check['excel'] = value
                check['excel_ok'] = abs(value - check['expected']) <= 0.005
                verified = verified and check['excel_ok']
        broken = [i for i in render.get('issues') or [] if i.get('kind') in ('erro_formula', 'grafico_vazio')]
        verified = verified and not broken      # erro visível ao abrir não é entrega verificada
    return {'success': verified, 'verified': verified, 'status': 'succeeded' if verified else 'failed',
            'result': 'Planilha criada; celulas, formulas e graficos conferidos. Formulas serao calculadas no Excel.'
                      + note + '\n' + str(path),
            'artifacts': {'folder': str(folder), 'files': [str(path)]},
            'evidence': {'verifier': 'filesystem', 'scope': 'workbook_structure_and_cells', 'path': str(path),
                         'totals': totals, 'render': _render_evidence(render)}}
