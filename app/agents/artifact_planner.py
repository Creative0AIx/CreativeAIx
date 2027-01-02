"""One model call proposes data. Deterministic builders own all filesystem effects."""
import json
import re
from agents.base_agent import brain_guide
from agents.project_planner import finish, generate, is_large, repairable, resume, truncated
from core.artifact_builder import TEXT_EXT, validate_project, validate_workbook
from core.external_plan import _named
from core.document_artifact import requested_format, validate_document


def _object(properties):
    return {'type': 'object', 'properties': properties, 'required': list(properties), 'additionalProperties': False}


PROJECT_SCHEMA = _object({'name': {'type': 'string'}, 'files': {'type': 'array', 'items': _object({
    'path': {'type': 'string'}, 'content': {'type': 'string'}})}})
WORKBOOK_SCHEMA = _object({'name': {'type': 'string'}, 'sheets': {'type': 'array', 'items': _object({
    'title': {'type': 'string'},
    'rows': {'type': 'array', 'items': {'type': 'array', 'items': {'anyOf': [
        {'type': kind} for kind in ('string', 'number', 'boolean', 'null')]}}},
    'charts': {'type': 'array', 'items': _object({'type': {'type': 'string', 'enum': ['bar', 'line', 'pie']},
                                               'column': {'type': 'integer'}})}})}})
_TEXT = {'type': 'string'}
_TEXTS = {'type': 'array', 'items': _TEXT}


def _block(kind, **fields):
    """Uma variante por tipo de bloco, com todos os campos obrigatórios: campo opcional dobra a gramática da saída
    estruturada e 11 opcionais dentro de um array davam 400 "Schema is too complex" (incidente do agente CODE)."""
    return _object({'type': {'type': 'string', 'enum': [kind]}, **fields})


_BLOCK = {'anyOf': [
    _block('heading', level={'type': 'integer', 'enum': [1, 2, 3]}, text=_TEXT),
    *(_block(kind, text=_TEXT) for kind in ('paragraph', 'quote', 'note')),
    _block('list', ordered={'type': 'boolean'}, items=_TEXTS),
    _block('table', caption=_TEXT, header=_TEXTS, rows={'type': 'array', 'items': _TEXTS}),
    _block('chart', title=_TEXT, labels=_TEXTS, values={'type': 'array', 'items': {'type': 'number'}}, unit=_TEXT),
    _block('page_break')]}
# Campos sem valor vêm vazios ("" / false / []): normalize() os descarta
DOCUMENT_SCHEMA = _object({'name': _TEXT, 'title': _TEXT, 'subtitle': _TEXT, 'author': _TEXT, 'header': _TEXT,
                           'footer': _TEXT, 'toc': {'type': 'boolean'}, 'blocks': {'type': 'array', 'items': _BLOCK},
                           'references': _TEXTS})


def _bounded(schema, size=1500):
    """O mesmo esquema com teto por texto. O modelo pequeno começava a pensar em voz alta dentro de uma célula e repetia
    a frase até o limite da resposta (dois minutos perdidos). Só no modelo local: a API recusa maxLength."""
    if isinstance(schema, list):
        return [_bounded(item, size) for item in schema]
    if not isinstance(schema, dict):
        return schema
    if schema.get('type') == 'string' and 'enum' not in schema:
        return {**schema, 'maxLength': size}
    out = {key: _bounded(value, 160 if key in ('rows', 'header', 'name', 'title') else size)
           for key, value in schema.items()}
    if 'rows' in out:
        # Obrigado a abrir aspas onde ia escrever 370, o modelo saía do trilho ("], // 370"); _plain_cells volta a texto
        cells = out['rows']['items']
        cells['items'] = {'anyOf': [cells['items'], {'type': 'number'}]}
    return out


def _plain_cells(manifest) -> None:
    """Números das células viram texto, como o documento guarda (vírgula decimal, sem ".0")."""
    from core.tables import shown
    for block in manifest.get('blocks') or []:
        if block.get('type') == 'table':
            block['rows'] = [[shown(c) if type(c) in (int, float) else c for c in row] for row in block['rows']]


DOCUMENT = '''Produza o conteúdo final de um documento profissional, usando somente dados disponíveis no pedido e no CONTEXTO.
Se a pessoa já disse o texto ou os itens do documento, escreva exatamente eles e mais nada: sem introdução, resumo,
seções ou explicação a mais. Se ela disse só o assunto, escreva o documento completo.
JSON: name (ASCII curto), title, subtitle, author, header, footer (vazios quando não houver), toc (true para documentos
com 3+ seções), blocks e references. Blocos: heading (level 1-3, text), paragraph (text), list (items, ordered), table (header, rows,
caption), quote, note (destaque), chart (title, labels, values numéricos REAIS do contexto, unit), page_break.
Organize em seções com títulos, use tabelas para dados comparáveis e listas para itens. Cite as fontes do contexto
em references e marque [n] no texto. Sem HTML, Markdown, código, caminhos de arquivo ou instruções de instalação.
O runtime renderiza o PDF ou DOCX localmente e confere cada texto no arquivo final.
Não declare leitura ou análise que o CONTEXTO não comprove; diga o que ficou fora. Nunca entregue projeto,
tutorial, roteiro ou template no lugar do documento. Não inclua placeholders.
Só name é ASCII: título, cabeçalhos, células e textos mantêm a grafia e os acentos do pedido ("São Paulo", "Mês").'''

PROJECT = '''Crie um projeto como arquivos de texto completos. Nunca gere script criador nem execute codigo.
JSON: {"name":"nome_ascii_curto","files":[{"path":"index.html","content":"conteudo completo"}]}
Caminhos relativos; ate 40 arquivos e 1 MiB. Preserve o idioma e todos os requisitos do pedido.
Inclua instrucoes de instalacao/execucao num README quando necessario. Nao use segredos reais.
Valide o que o programa recebe (digitado, argumento ou arquivo): numero recusa NaN e Infinity; em pedido em portugues
aceite "1.234,50" e "1234.50"; entrada invalida mostra uma mensagem curta dizendo o que corrigir, sem rastro de excecao.
Extensoes aceitas: __EXTENSOES__.
O sistema grava os arquivos e confere seu conteudo; nao executa o programa. JSON puro.'''

PROJECT = PROJECT.replace('__EXTENSOES__', ' '.join(sorted(TEXT_EXT)))

WORKBOOK = '''Crie uma planilha como dados estruturados. Nunca gere Python, macros ou links externos.
JSON: {"name":"nome_ascii_curto","sheets":[{"title":"Dados","rows":[["Item","Valor"],["Exemplo",10]],"charts":[{"type":"bar","column":2}]}]}
A primeira linha e cabecalho. So name e ASCII: abas, cabecalhos e celulas mantem a grafia e os acentos do pedido ("Mês", "Preço"). Ate 6 abas, 5000 linhas por aba, 100 colunas e 1 MiB total.
Formulas locais usam =SUM/AVERAGE/MIN/MAX/COUNT/COUNTA/COUNTIF/SUMIF/IF/ROUND/ABS com virgulas.
Sem referencias externas ou entre abas. Graficos bar/line usam a primeira coluna como categorias.
Use os dados fornecidos pelo usuario. Identifique dados de exemplo como exemplos.
O sistema confere celulas e graficos, mas nao calcula formulas. JSON puro.'''


def _drop_broken_charts(manifest) -> None:
    """Gráfico que ninguém pediu e aponta coluna inexistente sai; a planilha não cai por um enfeite."""
    for sheet in manifest.get('sheets') or [] if isinstance(manifest, dict) else []:
        if not isinstance(sheet, dict) or not isinstance(sheet.get('charts'), list):
            continue
        width = min((len(row) for row in sheet.get('rows') or [] if isinstance(row, list)), default=0)
        sheet['charts'] = [chart for chart in sheet['charts'] if isinstance(chart, dict)
                           and type(chart.get('column')) is int and 2 <= chart['column'] <= width]


def _sum_totals(manifest) -> None:
    """Total escrito como número vira fórmula: o modelo pequeno somou 1300 + 300 + 850 = 1450."""
    number = lambda value: isinstance(value, (int, float)) and not isinstance(value, bool)
    for sheet in manifest.get('sheets') or [] if isinstance(manifest, dict) else []:
        rows = sheet.get('rows') if isinstance(sheet, dict) else None
        if not (isinstance(rows, list) and len(rows) >= 3 and all(isinstance(row, list) and row for row in rows)):
            continue
        last = rows[-1]
        if str(last[0]).strip().casefold() not in ('total', 'total geral', 'soma'):
            continue
        for column in range(1, min(len(last), 26)):
            above = [row[column] for row in rows[1:-1] if column < len(row)]
            if number(last[column]) and len(above) == len(rows) - 2 and all(map(number, above)):
                letter = chr(ord('A') + column)
                last[column] = f'=SUM({letter}2:{letter}{len(rows) - 1})'


_SLIDES = re.compile(r'\b(\d{1,2})\s+(?:slides?|l[âa]minas?)\b', re.I)


def _drop_unasked_frame(manifest, said: str) -> None:
    """Autor, cabeçalho e rodapé que não estão no pedido são inventados ("IA Assistente"); sumário só com 3 seções."""
    if not isinstance(manifest, dict):
        return
    for key in ('author', 'header', 'footer'):
        if not re.search(rf"(?<!\w){re.escape(str(manifest.get(key) or ''))}(?!\w)", said, re.I):
            manifest[key] = ''
    headings = [b for b in manifest.get('blocks') or [] if isinstance(b, dict) and b.get('type') == 'heading']
    manifest['toc'] = manifest.get('toc') is True and len(headings) >= 3


def _drop_invented_sources(manifest, said: str) -> None:
    """Sem nenhum endereço no pedido nem no contexto, a referência do modelo pequeno é inventada (saiu
    "relatórios globais (2023)" e um "[2]" solto no texto)."""
    if not isinstance(manifest, dict) or 'http' in said:
        return
    if 'references' in manifest:
        manifest['references'] = []
    for block in manifest.get('blocks') or []:
        if not isinstance(block, dict):
            continue
        if isinstance(block.get('text'), str):
            block['text'] = re.sub(r'\s*\[\d{1,2}\]', '', block['text'])
        if isinstance(block.get('items'), list):
            block['items'] = [re.sub(r'\s*\[\d{1,2}\]', '', x) if isinstance(x, str) else x for x in block['items']]


def _fit_slides(manifest, total: int, retry: bool) -> None:
    """A conta dos slides é do app: seção que sobra sai; faltando, o modelo tenta uma vez mais."""
    blocks = manifest.get('blocks') if isinstance(manifest, dict) else None
    sections = [i for i, b in enumerate(blocks or [])
                if isinstance(b, dict) and b.get('type') == 'heading' and b.get('level', 1) in (1, 2)]
    if re.search(r'\bslides?\b', str(manifest.get('subtitle') or '') if blocks is not None else '', re.I):
        manifest['subtitle'] = ''          # a capa repetia o pedido: "Apresentação em 5 slides"
    if len(sections) >= total:
        manifest['blocks'] = blocks[:sections[total - 1]]
    elif len(sections) < total - 1 and retry:
        raise ValueError(f'O pedido é de {total} slides: faça exatamente {total - 1} blocos heading de level 1.')


# Valor ditado em lista: "aluguel 1500, luz 230 e internet 120" (o número fecha o item)
_DICTATED = re.compile(r'([A-Za-zÀ-ÿ]{2,})\s*:?\s+(?:R\$\s*)?(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?)'
                       r'(?=\s*(?:,(?!\d)|;|\.(?!\d)|$|\be\b))')


def _missing_values(manifest, said: str) -> list:
    """Itens ditados pela pessoa que não estão em nenhuma célula. O modelo pequeno já entregou a planilha vazia."""
    cells = set()
    for sheet in manifest.get('sheets') or []:
        for row in sheet.get('rows') or []:
            for value in row:
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    cells.add(float(value))
    return [f'{label} {number}' for label, number in dictated_items(said)
            if _number(number) not in cells]


# Palavras que antecedem um número que não é item de lista ("para 2026", "de 2025", "dia 10")
_NOT_ITEMS = {'para', 'de', 'do', 'da', 'em', 'no', 'na', 'ano', 'anos', 'dia', 'dias', 'ate', 'até', 'com', 'por',
              'e', 'os', 'as', 'um', 'uma', 'mes', 'mês', 'semana', 'versão', 'versao'}


def _number(text: str) -> float:
    return float(text.replace('.', '').replace(',', '.'))


def dictated_items(said: str) -> list:
    """Itens ditados em lista ("aluguel 1500, luz 230"). Um número solto não é lista: exige pelo menos dois."""
    pairs = [(label, number) for label, number in _DICTATED.findall(said) if label.lower() not in _NOT_ITEMS]
    return pairs if len(pairs) >= 2 else []


_LIST_HEAD = re.compile(r'(?::|\bcom\b)\s*', re.I)
_ITEM = re.compile(r'^(?P<label>[^\d:]{2,60}?)\s*:?\s+(?:R\$\s*)?(?P<number>\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?)'
                   r'(?:\s*(?:reais|unidades?|horas?|h))?$', re.I)
_SUM_ASKED = re.compile(r'\b(?:soma\w*|total\w*|somat[óo]ri\w*)\b', re.I)
_CHART_ASKED = re.compile(r'gr[aá]fico|chart|dashboard', re.I)
_NOT_TOPIC = {'faz', 'faça', 'faca', 'cria', 'crie', 'monta', 'monte', 'gera', 'gere', 'quero', 'preciso', 'pode', 'pra',
              'para', 'mim', 'uma', 'um', 'planilha', 'tabela', 'excel', 'controlar', 'no', 'na', 'em', 'me', 'minha',
              'minhas', 'meu', 'meus', 'de', 'do', 'da', 'das', 'dos', 'com', 'o', 'a', 'as', 'os', 'por', 'favor'}


def dictated_workbook(said: str):
    """Lista ditada inteira no pedido ("...: água 90, gás 120 e feira 800") vira planilha sem modelo: os dados já
    estão ali e a soma é fórmula. Qualquer trecho que não seja item devolve None e o modelo decide."""
    said = ' '.join(str(said or '').split()).rstrip(' .!?')
    for head in _LIST_HEAD.finditer(said):
        items = []
        for chunk in re.split(r',(?!\d)|;|\s+e\s+', said[head.end():]):
            chunk = chunk.strip()
            if not chunk or items and not re.search(r'\d', chunk) and (_SUM_ASKED.search(chunk) or _CHART_ASKED.search(chunk)):
                continue                       # "com a soma", "total no final", "e um gráfico"
            item = _ITEM.match(chunk)
            if not item:
                items = []
                break
            items.append((item['label'].strip(), _number(item['number'])))
        if len(items) >= 2:
            break
    else:
        return None
    from core.external_plan import safe_name
    topic = [word for word in re.findall(r'[\wÀ-ÿ]+', said[:head.start()].lower()) if word not in _NOT_TOPIC]
    name = safe_name(' '.join(topic[:4]) or 'planilha')
    rows = [['Item', 'Valor']] + [[label[:1].upper() + label[1:], int(value) if value.is_integer() else value]
                                  for label, value in items]
    if _SUM_ASKED.search(said):
        rows.append(['Total', f'=SUM(B2:B{len(items) + 1})'])
    sheet = {'title': 'Dados', 'rows': rows,
             'charts': [{'type': 'bar', 'column': 2}] if _CHART_ASKED.search(said) else []}
    return {'name': name, 'sheets': [sheet]}


def dictated_document(said: str, found: tuple) -> dict:
    """O texto ditado já é o documento: entra como a pessoa disse, sem passar pelo modelo, que trocava as palavras
    ("Decidimos adiar" virou "Decisão de adiamento") ou acrescentava seções."""
    from core.external_plan import safe_name
    title, *rest = found if len(found) > 1 else (None, *found)
    blocks = []
    for text in rest:
        items = [item.strip() for item in text.split(',')]
        listed = len(items) > 2 and all(items) and re.search(r'\b(?:lista|itens)\b', said, re.I)
        blocks.append({'type': 'list', 'ordered': False, 'items': items} if listed else {'type': 'paragraph', 'text': text})
    return {'name': safe_name(' '.join((title or rest[0]).split()[:6])), 'title': title, 'blocks': blocks}


def _keep_dictated(manifest, found: tuple) -> None:
    """O modelo escreveu o resto do documento; o que foi ditado precisa estar lá, palavra por palavra."""
    from core.dictated import carries
    from core.document_model import normalize, texts
    words = ' '.join(texts(normalize(manifest)))
    manifest['blocks'][:0] = [{'type': 'paragraph', 'text': part} for part in found if not carries(words, part)]


def plan_artifact(agent, task, context=None, *, lab=None):
    kind = agent.name.upper()
    task_text = agent._extract_task_text(task)
    original = str(task.get('original_task') or '') if isinstance(task, dict) else ''
    document_format = requested_format(task_text + ' ' + original)
    system, validator, action = (PROJECT, validate_project, 'create_project') if kind == 'CODE' else (WORKBOOK, validate_workbook, 'create_workbook')
    schema = PROJECT_SCHEMA if kind == 'CODE' else WORKBOOK_SCHEMA
    from core.document_artifact import formats_of, is_document
    if is_document(document_format):
        from core.source_report import request as source_request, requires_sources
        source = (source_request(task_text + ' ' + original)
                  if kind == 'CODE' and document_format in ('pdf', 'docx') else None)
        if source:
            return {'agent': kind, 'steps': [{'action': 'create_source_report',
                                             'params': {'source': source, 'format': document_format},
                                             'description': 'Ler e analisar as fontes e entregar o relatório '
                                                            + document_format.upper()}]}
        if kind == 'CODE' and requires_sources(task_text + ' ' + original):
            return {'agent': kind, 'steps': [], 'error': 'A análise requer uma origem local explícita e acessível. Nenhum relatório de fontes foi gerado.'}
        system, validator, action, schema = DOCUMENT, validate_document, 'create_document', DOCUMENT_SCHEMA
    effort = agent.effort
    guide = ""
    consulted = False
    if lab is None:
        from core.agent_knowledge import consult
        query, packet = consult(original or task_text, kind)
        if query is not None:
            if packet is None:
                return {"agent": kind, "steps": [],
                        "error": "Consulta ao Cérebro ambígua, sem fonte acessível ou com fatos em conflito."}
            guide = brain_guide(kind, task_text, focused=True) + packet
            consulted = True
    if lab is None and not consulted:
        guide = brain_guide(kind, task_text)
    if lab is not None:
        system += '\n\nInstruções da versão avaliada: ' + lab['instructions']
    else:
        from core.rsi_components import procedure_guidance
        procedure = procedure_guidance(kind)
        if procedure:
            system += '\n\n' + procedure
    skills = {}
    if kind == 'CODE' and lab is None:
        from agents.code_skills import analyze
        skills = analyze(task_text)
        # Site estatico nao ganha com raciocinio longo: ele so gastava o limite antes do JSON
        # (um "site profissional" truncou duas vezes, ~2 min cada)
        if skills.get('project_type') == 'static_site' or (
                skills.get('project_type') == 'python_script' and skills.get('complexity') in ('prototype', 'small')):
            effort = 'medium'
    # A subtarefa do Maestro resume o pedido: sem o texto completo os dados se perdiam e o modelo inventava
    # ("Produto Exemplo A" no lugar dos itens que a pessoa ditou)
    request = task_text
    if original.strip() and original.strip() != task_text.strip():
        request += ('\nPEDIDO COMPLETO DA PESSOA (use os dados e requisitos daqui; entregue só a parte do PEDIDO): '
                    + original.strip()[:12000])
    if lab is None:
        from core.tables import context_for
        request += context_for(original or task_text, code=action == 'create_project')
        from core.followup import CHANGED
        if action != 'create_project' and CHANGED not in request:
            from core.document_artifact import source_files, sources_text
            missing = source_files(original or task_text)[1]
            if missing:
                return {'agent': kind, 'steps': [], 'error': f"Não encontrei {', '.join(missing)}. Nada foi criado."}
            try:
                request += sources_text(original or task_text)
            except ValueError as error:
                return {'agent': kind, 'steps': [], 'error': f"{error} Nada foi criado."}
    slides = _SLIDES.search(request) if 'pptx' in formats_of(document_format) else None
    if slides:
        total = max(2, int(slides[1]))
        request += (f'\nTAMANHO: o slide de capa é montado pelo app com o title; não crie bloco de capa. Em blocks faça '
                    f'exatamente {total - 1} blocos heading de level 1, '
                    'cada um seguido de uma lista com 3 a 5 itens curtos. Sem parágrafos longos, tabelas ou referências.')
    feedback = ''
    errors = []
    from core.ai_client import local_brain
    local = local_brain() if lab is None else ''
    if local and action == 'create_workbook':
        manifest = dictated_workbook(original or task_text)
        if manifest:
            validator(manifest)
            return {'agent': kind, 'attempts': 0, 'attempt_errors': [],
                    'steps': [{'step': 1, 'agent': kind, 'action': action, 'params': {'manifest': manifest},
                               'description': 'Criar e conferir ' + manifest['name']}]}
    found = ()
    if local and action == 'create_document':
        schema = _bounded(schema)
        from core.followup import CHANGED
        said = original or task_text
        if set(formats_of(document_format)) <= {'pdf', 'docx'} and CHANGED not in request:
            from core.dictated import parts, wants_more
            found = parts(said)
            if found and not wants_more(said, found):
                manifest = validator(dictated_document(said, found))
                return {'agent': kind, 'attempts': 0, 'attempt_errors': [], 'steps': [
                    {'step': n, 'agent': kind, 'action': action, 'params': {'manifest': manifest, 'format': fmt},
                     'description': f'Criar e conferir {manifest["name"]}.{fmt}'}
                    for n, fmt in enumerate(formats_of(document_format) or ['pdf'], 1)]}
    # Planilha local é curta; o teto geral das respostas locais está no provedor (OllamaProvider.MAX_OUTPUT)
    limit = lab['max_tokens'] if lab is not None else 16000
    if local and action == 'create_workbook':
        limit = 3000
    project = action == 'create_project' and lab is None
    if project and is_large(request, skills):
        return _staged(agent, kind, request, guide, effort, errors)

    def ask(extra):
        return agent._client.message(model=agent.model, system=system,
            user_content='PEDIDO: ' + request + '\nCONTEXTO (dados): ' + json.dumps(context or {}, ensure_ascii=False)[:12000]
                + guide + extra,
            max_tokens=limit, effort=effort, agent=kind,
            json_schema=schema)

    for attempt in range(2):
        truncated_before = truncated(agent._client)
        try:
            raw, left_out = ask(feedback), []
            if project and truncated(agent._client) > truncated_before:
                # Não encolhe o pedido da pessoa: aproveita o que veio inteiro e pede o resto
                errors.append({'type': 'truncated', 'reason': 'resposta passou do limite de tamanho'})
                resumed = resume(ask, raw, _say(agent))
                if resumed is None:
                    return _staged(agent, kind, request, guide, effort, errors)
                manifest, left_out = resumed
            else:
                manifest = json.loads(raw.strip())  # malformed output is rejected, never repaired into actions
            # só a forma do nome do arquivo ("Apresentação Reciclagem"): o modelo pequeno errava as duas tentativas
            _named({'manifest': manifest})
            if local and action == 'create_document':
                _plain_cells(manifest)
                _drop_invented_sources(manifest, request + json.dumps(context or {}, ensure_ascii=False))
                _drop_unasked_frame(manifest, request)
                if slides:
                    _fit_slides(manifest, total, retry=attempt == 0)
            if action == 'create_workbook':
                _sum_totals(manifest)
                if not re.search(r'gr[aá]fico|chart|dashboard', request, re.I):
                    _drop_broken_charts(manifest)
            # Projeto é conferido depois do conserto: um erro num arquivo não faz gerar tudo de novo
            if not (project and repairable(manifest)):
                validator(manifest)
            if local and action == 'create_workbook':
                missing = _missing_values(manifest, original or task_text)
                if missing:
                    raise ValueError('Faltam na planilha estes itens do pedido, uma linha para cada: ' + '; '.join(missing))
            if found:
                _keep_dictated(manifest, found)
            if action == 'create_document':
                # Um manifesto, um arquivo conferido por formato pedido ("PDF e Word" = dois passos)
                steps = [{'step': n, 'agent': kind, 'action': action,
                          'params': {'manifest': manifest, 'format': fmt},
                          'description': f'Criar e conferir {manifest["name"]}.{fmt}'}
                         for n, fmt in enumerate(formats_of(document_format) or ['pdf'], 1)]
            else:
                params = {'manifest': manifest}
                if project:
                    pending = left_out + finish(agent, request, manifest, guide, effort, _say(agent))
                    validator(manifest)
                    if pending:
                        params['pending'] = pending[:20]
                steps = [{'step': 1, 'agent': kind, 'action': action, 'params': params,
                          'description': 'Criar e conferir ' + manifest['name']}]
            return {'agent': kind, 'effort_used': effort, 'attempts': attempt + 1, 'attempt_errors': errors,
                    'steps': steps}
        except (ValueError, TypeError, KeyError, SyntaxError) as error:
            if truncated(agent._client) > truncated_before and not project:
                errors.append({'type': 'truncated', 'reason': 'resposta passou do limite de tamanho'})
                feedback = ('\nA resposta anterior passou do limite de tamanho e foi cortada. Gere uma versao mais '
                            'enxuta e completa, sem perder os dados e requisitos do pedido.')
                if lab is None:
                    effort = 'low'
                continue
            errors.append({'type': type(error).__name__, 'reason': str(error)[:300]})
            feedback = '\nManifesto anterior reprovado: ' + str(error)[:400] + '. Corrija o JSON completo.'
        except Exception as error:
            from core.ai_client import api_error_reason
            errors.append({'type': type(error).__name__, 'status_code': getattr(error, 'status_code', None)})
            return {'agent': kind, 'steps': [], 'attempt_errors': errors,
                    'error': 'Falha ao gerar artefato: ' + api_error_reason(error)}
    if errors and errors[-1].get('type') == 'truncated':
        return {'agent': kind, 'steps': [], 'attempt_errors': errors,
                'error': 'A resposta passou do limite de tamanho nas duas tentativas e nada foi gravado.'}
    return {'agent': kind, 'steps': [], 'attempt_errors': errors, 'error': feedback.strip()}


def _say(agent):
    """Avisa na tela o que está sendo escrito, quando o agente tem como."""
    def say(message):
        progress = getattr(agent, 'progress', None)
        if callable(progress):
            progress(message)

    return say


def _staged(agent, kind, request, guide, effort, errors):
    """Projeto em etapas (agents/project_planner.py): um passo só de gravação, com o que ficou pendente declarado."""

    try:
        result = generate(agent, request, guide, effort, _say(agent))
    except (ValueError, TypeError, KeyError, SyntaxError) as error:
        errors.append({'type': type(error).__name__, 'reason': str(error)[:300]})
        return {'agent': kind, 'steps': [], 'attempt_errors': errors,
                'error': 'Não consegui gerar o projeto mesmo dividindo em etapas: ' + str(error)[:300]}
    except Exception as error:
        from core.ai_client import api_error_reason
        errors.append({'type': type(error).__name__, 'status_code': getattr(error, 'status_code', None)})
        return {'agent': kind, 'steps': [], 'attempt_errors': errors,
                'error': 'Falha ao gerar o projeto: ' + api_error_reason(error)}
    manifest = result['manifest']
    params = {'manifest': manifest}
    pending = result['pending'] + result['notes']
    if pending:
        params['pending'] = pending[:20]
    step = {'step': 1, 'agent': kind, 'action': 'create_project', 'params': params,
            'description': f'Criar e conferir {manifest["name"]} ({len(manifest["files"])} de {result["planned"]} arquivos)'}
    return {'agent': kind, 'effort_used': effort, 'attempts': 1, 'attempt_errors': errors, 'staged': True,
            'steps': [step]}
