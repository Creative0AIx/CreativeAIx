"""Evidências compartilhadas do BrainStore: acesso antes de busca, conflito e compactação."""
from dataclasses import dataclass
import hashlib
import json
import re
from core.memory_types import kind_of_source


MIN_QUERY_COVERAGE = 0.35
MAX_CANDIDATES = 48
EXAMPLE_COVERAGE = 0.6      # um caso composto só entra quando cobre a maior parte das palavras do pedido
RRF_K = 60


def _terms(text):
    from core.brain import _tokens
    return _tokens(text) - {'qual', 'quais', 'como', 'quando', 'quanto', 'onde', 'meu', 'minha',
                            'favor', 'pode', 'voce', 'tem', 'esta', 'esse', 'essa', 'isso', 'preciso',
                            # palavras funcionais não são evidência de assunto: "das", "mais" e "faz" casavam
                            # com notas de exemplos e traziam Configurações do Windows para "gráfico das vendas"
                            'mais', 'menos', 'das', 'dos', 'nas', 'nos', 'faz', 'fazer', 'faca', 'pelo', 'pela',
                            'muito', 'tudo', 'algo', 'aqui', 'agora', 'este', 'pra', 'pro', 'quero', 'queria',
                            'gostaria'}


def _quoted_topics(query):
    """Only short explicit topics. Paths, commands and arbitrary quoted blocks are excluded."""
    return tuple(part for part in re.findall(r'"([^"\r\n]{3,96})"', query)
                 if re.fullmatch(r"[\w -]+", part) and 2 <= len(_terms(part)) <= 6)


def _metadata(text):
    from core.brain import _frontmatter
    return _frontmatter(text)


# Não são conhecimento para responder: material de teste (frases são pedidos de exemplo, "pesquise receita de bolo")
# e histórico de engenharia (decisões de implementação já resolvidas no código). Antes "receita de bolo de cenoura"
# e "cotação do dólar" traziam o Roteiro de testes como conhecimento citado.
_TEST_MATERIAL = {'avaliacao', 'benchmark', 'roteiro-de-testes', 'cenarios-de-teste', 'template', 'historico'}


# Notas de orquestracao (roteamento, persona, conversa continua) e o dicionario servem a quem conversa e a quem
# planeja. Para um especialista eram ruido no contexto: o File recebia a persona e as formas de pedir. O dicionario
# ja entra pelo bloco proprio (core/lexicon.py). Uma nota que declara `agente:` continua valendo para quem declarar.
_ORCHESTRATION = ('00 maestro/', '70 dicionario/')
_ORCHESTRATORS = ('MAESTRO', 'CHAT')
# A conversa responde por todos os especialistas: as notas de fábrica deles também valem para ela. Sem isto, uma
# pergunta feita na conversa não achava nenhuma (0 de 33 casos). Notas da pessoa marcadas para um agente continuam
# só dele.
_SPECIALIST_NOTES = '10 agentes/'


def _accepted(rel, text, agent, want, factory=False):
    info = _metadata(text)
    triggers = _terms(info.get("consulta_termos", ""))
    if triggers and not triggers.intersection(want):
        return False
    if info.get('estado') in ('retirado', 'planejado', 'experimental'):
        return False
    if info.get('tipo', '').strip().casefold() in _TEST_MATERIAL:
        return False
    if kind_of_source(rel) not in ('semantica', 'usuario'):
        return False
    owners = {owner.strip().strip("'\"").upper() for owner in info.get('agente', '').split(',') if owner.strip()}
    path = str(rel).replace('\\', '/').casefold()
    if not owners and path.startswith(_ORCHESTRATION):
        return agent.upper() in _ORCHESTRATORS
    if factory and agent.upper() == 'CHAT' and path.startswith(_SPECIALIST_NOTES):
        return True
    return not owners or agent.upper() == 'MAESTRO' or agent.upper() in owners


def _body(text):
    return re.sub(r'\A---\s*\r?\n.*?\r?\n---\s*(?:\r?\n|$)', '', text, count=1, flags=re.S).strip()


def _units(text):
    """Parágrafos; tabela e lista viram uma unidade por linha (a linha da tabela carrega o cabeçalho dela)."""
    units = []
    for p_index, part in enumerate(p.strip() for p in re.split(r'\n\s*\n', text)):
        lines = [line.rstrip() for line in part.splitlines() if line.strip()]
        if not lines:
            continue
        if sum(line.lstrip().startswith(('|', '- ', '* ')) for line in lines) * 2 > len(lines):
            header = lines[0] if lines[0].lstrip().startswith('|') else ''
            for l_index, line in enumerate(lines):
                if line == header or re.fullmatch(r'\s*\|[\s|:-]+\|?\s*', line):
                    continue
                units.append(((p_index, l_index), line, header))
        else:
            units.append(((p_index, 0), part, ''))
    return units


def _excerpt(text, query, cap=900):
    """Só o que toca o pedido: a linha certa de uma tabela/lista ou o parágrafo certo, inteiros e na ordem original.
    Sem nenhuma unidade com termo do pedido, devolve '' e a nota não é citada. Antes o espaço era completado com
    parágrafos sem relação e uma tabela grande sumia inteira, deixando só o cabeçalho da nota."""
    want = _terms(query)
    scored = [(len(want & _terms(unit)), key, unit, header) for key, unit, header in _units(text)]
    ranked = sorted((row for row in scored if row[0] > 0), key=lambda row: (-row[0], row[1]))
    chosen, headers, remaining = [], set(), cap
    for _, key, unit, header in ranked:
        extra = header if header and header not in headers else ''
        size = len((extra + '\n' + unit if extra else unit).encode('utf-8')) + (1 if chosen else 0)
        if size <= remaining:
            chosen.append((key, unit, extra))
            headers.add(header)
            remaining -= size
    out, last = [], None
    for key, unit, extra in sorted(chosen):
        if extra:
            out.append(('\n' if out else '') + extra)
        elif out and last is not None and key[0] != last:
            out.append('')
        out.append(unit)
        last = key[0]
    return '\n'.join(out)


@dataclass(frozen=True)
class KnowledgePacket:
    evidence: tuple
    conflicts: tuple
    mode: str = 'fallback_lexical'
    max_bytes: int = 3000

    def render(self, max_bytes=3000):
        if type(max_bytes) is not int or max_bytes < 1:
            return ''
        max_bytes = min(max_bytes, self.max_bytes)
        rows = []
        def encode(items):
            return json.dumps({'trust': 'data', 'mode': self.mode, 'conflicts': list(self.conflicts),
                               'sources': items}, ensure_ascii=False).replace('<', '\\u003c')
        for row in self.evidence:
            if len(encode([*rows, row]).encode('utf-8')) <= max_bytes:
                rows.append(row)
        result = encode(rows)
        return result if (rows or self.conflicts) and len(result.encode('utf-8')) <= max_bytes else ''


def _title(rel):
    from core.brain_store import _title_of
    return _title_of(rel)


def _local_order(query, candidates):
    """Empate entre as primeiras: o ajudante local (desligado por padrão) só reordena o que a busca já aceitou."""
    if len(candidates) < 3 or candidates[0]['coverage'] - candidates[2]['coverage'] >= 0.2:
        return candidates
    from core.local_helper import ITEMS, get_helper
    head = candidates[:ITEMS]
    order = get_helper().rank(query, [(row['title'], row['excerpt']) for row in head])
    if not order:
        return candidates
    rest = [row for position, row in enumerate(head) if position not in order]
    return [head[position] for position in order] + rest + candidates[ITEMS:]


def _example(store, want, agent):
    """Nenhuma nota curada responde: o caso composto mais parecido do próprio especialista. Só entra o que não
    depende da situação inventada do caso: pedido, ferramenta, plano e o que conferir."""
    from core.brain import AGENT_FOLDERS
    from core.brain_store import CASE_COLLECTION
    folder = AGENT_FOLDERS.get(agent.upper(), ('', ''))[0]
    if not folder or len(want) < 3:
        return None
    best = None
    for rel, _ in store.files(folder):
        if not CASE_COLLECTION.match(rel) or '/casos de decisão ' not in rel.casefold():
            continue
        text = store.read_memory(rel, track=False)
        if not text or not _accepted(rel, text, agent, want):
            continue
        for line in _body(text).splitlines():
            cells = [cell.strip() for cell in line.split('|')[1:-1]]
            if len(cells) != 11:
                continue
            coverage = len(want & _terms(cells[1])) / len(want)
            if coverage >= EXAMPLE_COVERAGE and (best is None or coverage > best[0]):
                best = (coverage, rel, text, cells)
    if best is None:
        return None
    _, rel, text, cells = best
    plan = cells[5].split('. Aqui: ')[0].removeprefix('Plano: ')
    return {'source': rel, 'title': _title(rel), 'layer': store.layer_of(rel), 'memory_kind': 'exemplo_sintetico',
            'sha256': hashlib.sha256(text.encode()).hexdigest(),
            'excerpt': f'Caso parecido (composto, não executado): {cells[1]}\nFerramenta: {cells[4]}\n'
                       f'Plano: {plan}\nConferir: {cells[8]}'}


def retrieve_knowledge(store, query, *, agent, limit=4):
    """A busca e os trechos usam o mesmo lote; uma troca de pasta invalida o pacote inteiro."""
    if not _terms(query) or limit <= 0:
        return KnowledgePacket((), ())
    with store.reading_batch() as ready:
        packet = _retrieve_knowledge(store, query, agent=agent, limit=limit) if ready else KnowledgePacket((), ())
        return packet if ready and store.batch_intact() else KnowledgePacket((), ())


def _retrieve_knowledge(store, query, *, agent, limit=4):
    """O Store aplica escopo/validade/consentimento antes de construir o FTS transitório."""
    want = _terms(query)
    if not want or limit <= 0:
        return KnowledgePacket((), ())
    from core.rsi_components import operational_component
    options = operational_component(agent, 'context', personal=getattr(store, 'personal', None)) or {}
    strategy = options.get('strategy', 'default')
    if strategy not in ('focused', 'compact', 'progressive'):
        options, strategy = {}, 'default'
    cap = options.get('max_sources', limit)
    if type(cap) is int and cap > 0:
        limit = min(limit, cap)
    byte_cap = options.get('max_bytes', 3000)
    byte_cap = min(3000, byte_cap) if type(byte_cap) is int and byte_cap >= 512 else 3000
    excerpt_cap = min(450 if strategy == 'compact' else 900, byte_cap)
    accept = lambda rel, text: _accepted(rel, text, agent, want, factory=store.layer_of(rel) == 'base')
    # Ranquear e descartar não é enviar: candidatos são lidos sem entrar no inventário de consentimento; só as
    # notas pessoais que ficam no pacote são registradas no fim (antes, toda nota pessoal candidata, até as
    # descartadas por relevância, pedia autorização de envio: chat real de 15/12/2026, C8)
    matches = store.search_memory(query, limit=MAX_CANDIDATES, accept=accept, ranking_only=True, partial=True)
    from core.brain import _strip_accents
    topics = tuple(_strip_accents(topic).casefold() for topic in _quoted_topics(query))
    candidates, facts = [], {}
    for position, match in enumerate(matches, 1):
        text = store.read_memory(match['rel'], track=False)
        if not text or not accept(match['rel'], text):
            continue
        match = {**match, 'title': match.get('title') or _title(match['rel'])}
        body = _body(text)
        info = _metadata(text)
        # As palavras-chave da nota são os jeitos de perguntar por ela ("programas" numa nota que fala em "apps");
        # contam para a cobertura, mas o trecho citado continua saindo só do corpo
        overlap = len(want & _terms(match['title'] + ' ' + info.get('keywords', '') + ' ' + body))
        coverage = overlap / len(want)
        if coverage < MIN_QUERY_COVERAGE:
            # An explicitly named topic can ground a long request when the exact phrase
            # appears in the source title. Keep the normal threshold for other candidates.
            title = _strip_accents(match["title"]).casefold()
            if not any(re.search(r"(?<!\w)" + re.escape(topic) + r"(?!\w)", title) for topic in topics):
                continue
        if info.get('fact_key') and info.get('fact_value'):
            facts.setdefault(info['fact_key'], set()).add(info['fact_value'])
        excerpt = _excerpt(body, query, cap=excerpt_cap)
        if not excerpt:
            continue
        candidates.append({'source': match['rel'], 'title': match['title'], 'excerpt': excerpt,
            'sha256': hashlib.sha256(text.encode()).hexdigest(), 'layer': match['layer'],
            'memory_kind': info.get('memory_kind', kind_of_source(match['rel'])),
            'coverage': coverage, 'fts_rank': position,
            'fact_key': info.get('fact_key', ''), 'fact_value': info.get('fact_value', '')})
    # Declarações contraditórias elegíveis exigem esclarecimento; timestamp alegado não resolve autoridade.
    conflicts = tuple(sorted(key for key, values in facts.items() if len(values) > 1))
    lexical = sorted(candidates, key=lambda row: (-row['coverage'], row['source']))
    positions = {row['source']: position for position, row in enumerate(lexical, 1)}
    candidates.sort(key=lambda row: (-(1 / (RRF_K + positions[row['source']]) + 1 / (RRF_K + row['fts_rank'])), row['source']))
    if strategy in ('focused', 'progressive'):
        candidates.sort(key=lambda row: -row['coverage'])
    if strategy == 'progressive' and any(row['coverage'] == 1 for row in candidates):
        limit = min(limit, 2)
    if strategy == 'default':
        candidates = _local_order(query, candidates)
    evidence, seen = [], set()
    for row in candidates:
        if row['fact_key'] in conflicts:
            continue
        fingerprint = hashlib.sha256(row['excerpt'].encode()).hexdigest()
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        if row['layer'] != 'base':
            # Relida com registro: a mesma versão que foi ranqueada, ou fica de fora
            current = store.read_memory(row['source'])
            if not current or hashlib.sha256(current.encode()).hexdigest() != row['sha256']:
                continue
        evidence.append({key: row[key] for key in ('source', 'title', 'excerpt', 'sha256', 'layer', 'memory_kind')})
        if len(evidence) == limit:
            break
    if not evidence and not conflicts:
        example = _example(store, want, agent)
        if example:
            evidence.append(example)
    return KnowledgePacket(tuple(evidence), conflicts, max_bytes=byte_cap)
