"""Declarative FILE plans. No shell, Python or executable-open tool in this domain."""
import contextvars
import os
import re

from core import tool_registry

FIELDS = tool_registry.fields()
_LITERAL = tool_registry.literals()                                # parâmetros que são texto, não caminho
_FORMATS = tool_registry.formats()                                 # (ação, parâmetro) -> formatos aceitos

# Pastas que a conversa ja liberou (o Controller define por execucao, na thread dela). "abra o relatorio para
# mim" nao cita caminho: sem isto o agente de Arquivos recusava ("nao vou inferir um escopo") o arquivo que o
# proprio app tinha acabado de criar ou que estava na pasta que a pessoa citou duas falas antes.
CONVERSATION_ROOTS: contextvars.ContextVar = contextvars.ContextVar("file_conversation_roots", default=())
# Pastas autorizadas do agente do Lab dono da conversa (None = sem restrição). Só restringe: vale a interseção com
# o escopo do pedido, no planejamento, na validação e na execução (core/agent_profiles.py).
AGENT_ROOTS: contextvars.ContextVar = contextvars.ContextVar("file_agent_roots", default=None)


def _within(path: str, roots) -> bool:
    for root in roots:
        try:
            if os.path.commonpath([root, path]) == root:
                return True
        except ValueError:
            continue
    return False


def _real(path) -> str:
    return os.path.normcase(os.path.realpath(path))


def outside_agent(path: str) -> str:
    """'' quando cabe nas pastas que a pessoa escolheu para o agente desta conversa. Fora delas ele não lê nem muda
    nada, mesmo que o pedido cite o lugar."""
    allowed = AGENT_ROOTS.get()
    if allowed is None or _within(_real(path), [_real(r) for r in allowed]):
        return ''
    return f"fora das pastas autorizadas deste agente: {path}. Ele só trabalha em: {'; '.join(allowed) or 'nenhuma'}"


def conversation_roots(session) -> list:
    """Escopo da conversa = pastas que a PESSOA citou nas falas + pastas que o app criou ou abriu nela
    (projeto, pasta aberta, arquivos criados). Nunca o que um modelo descobriu lendo arquivos."""
    from core.paths import existing_prefix, extract_path, is_network_path
    found = []
    from core.context_engine import session_allowed, session_turns
    if not session_allowed(session):
        return []
    turns = session_turns(session)
    for turn in turns if isinstance(turns, (list, tuple)) else []:
        cited = extract_path(getattr(turn, 'said', '') or '')
        path = existing_prefix(cited) if cited else None
        if path:
            found.append(path if os.path.isdir(path) else os.path.dirname(path))
    code = getattr(session, 'code', None) or {}
    if isinstance(code, dict) and code.get('folder'):
        found.append(code['folder'])
    if isinstance(getattr(session, 'folder', None), str):
        found.append(session.folder)
    files = getattr(session, 'files', None)
    found.extend(os.path.dirname(f) for f in (files if isinstance(files, (list, tuple)) else []) if isinstance(f, str) and f)
    return sorted({os.path.realpath(p) for p in found if p and not is_network_path(p) and os.path.isdir(p)})


_TRANSFER_VERB = re.compile(r'\b(?:mov[ae]|mover|copi[ae]|copiar)\b', re.I)


def _cited_root(task, cited):
    """Caminho citado sem aspas com a frase continuando ("mova C:\\x\\a.txt para uma subpasta antigos"): o escopo
    é o que existe no disco, não a frase inteira. Para mover ou copiar um arquivo vale a pasta dele, como a conversa
    já faz com um arquivo citado. Sem nada que exista, o texto segue como veio (e nada fica dentro dele).

    O corte vale para qualquer palavra minúscula ("em C:\\x\\casa uma pasta Cliente"), se nada ao lado tem nome maior:
    aqui se decide só o escopo, e cada passo ainda precisa cair dentro dele. Com o corte estrito, a frase inteira virava
    o escopo: o arquivo citado ficava "fora do pedido", ou nascia uma pasta com a frase como nome."""
    from core.paths import existing_prefix, is_network_path, resolve_path, without_paths
    if is_network_path(cited):
        return cited
    found = existing_prefix(cited, reading=True)
    if not found or os.path.isdir(found) and os.path.normcase(found) == os.path.normcase(resolve_path(cited)):
        return cited
    return os.path.dirname(found) if os.path.isfile(found) and _TRANSFER_VERB.search(without_paths(task)) else found


_DRIVE_START = re.compile(r'(?<![A-Za-z0-9])[A-Za-z]:[\\/]')


def _other_cited(task) -> list:
    """Do segundo caminho em diante, os que existem: "move X para Y" e "compara X com Y" citam dois lugares, e só o
    primeiro entrava no escopo."""
    from core.paths import existing_prefix
    text = task or ''
    starts = [m.start() for m in _DRIVE_START.finditer(text)]
    pieces = [re.split(r'["\n“”]', text[a:b])[0] for a, b in zip(starts[1:], [*starts[2:], len(text)])]
    return [_cited_root(task, found) for found in (existing_prefix(piece, reading=True) for piece in pieces) if found]


def request_roots(task):
    from agents.subagents import PathResolver
    from core.paths import extract_path
    from core.file_objective import parse
    selection = parse(task)
    if selection:
        return [str(selection.root)]
    roots = PathResolver().run(task).data['folders']
    transfer = direct_roots(task)
    explicit = extract_path(task)
    if transfer:
        # Copiar/mover explícito: as duas pastas citadas; o item movido não vira raiz (mover a raiz é proibido).
        return sorted({os.path.realpath(p) for p in transfer + list(CONVERSATION_ROOTS.get()) if p})
    if explicit:
        roots += [_cited_root(task, explicit), *_other_cited(task)]
    # Lote explícito de leitura: cada arquivo citado concede somente seu próprio caminho.
    from core.resumable_reads import parse as parse_reads
    batch = parse_reads(task)
    if batch and batch[2] is None:
        roots.extend(batch[1])
    # Sequência nativa: só os parâmetros de caminhos extraídos do pedido inteiro.
    from core.native_workflows import compile_request
    native = compile_request(task)
    if native:
        roots.extend(native['bindings'])
    roots.extend(CONVERSATION_ROOTS.get())
    # Compactar ou extrair "X" para "Y": o destino que a pessoa escreveu também é do pedido
    packed = _PACK.search(task or '')
    if packed:
        roots.extend(path for path in packed.groups() if _DRIVE.match(path))
    return sorted({os.path.realpath(p) for p in roots if p})


def _beside_source(action: str, key: str, path: str, params: dict) -> bool:
    """Compactar e extrair criam algo novo ao lado da origem: "compacte a pasta X" não cita o destino, e o pedido só
    dá escopo à origem (conferida antes, na ordem de FIELDS). Nunca sobre algo que já existe."""
    if action not in ('zip_files', 'unzip_file') or key != 'destination' or os.path.lexists(path):
        return False
    source = os.path.realpath(os.path.expanduser(os.path.expandvars(params['source'])))
    return os.path.dirname(path) == os.path.normcase(os.path.dirname(source))


def _takes_cited(action: str, params: dict, roots) -> bool:
    """Renomear, mover ou copiar a própria pasta (ou arquivo) que a pessoa citou: para um nome livre ao lado dela, ou
    para dentro de outro lugar citado. Sem esta regra "renomeia a pasta X para Y" era "fora do escopo" e "move a pasta X
    para Y" era "operar a raiz". Pastas do Windows e da pessoa (Documentos, Área de Trabalho...) ficam de fora."""
    if action not in ('move_file', 'copy_file') or not all(isinstance(params.get(k), str) for k in ('source', 'destination')):
        return False
    source, target = (os.path.normcase(os.path.realpath(os.path.expanduser(os.path.expandvars(params[k]))))
                      for k in ('source', 'destination'))
    elsewhere = [root for root in roots if not _within(root, [source])]
    if source not in roots or os.path.lexists(target) or _within(target, [source]) or not (
            os.path.dirname(source) == os.path.dirname(target) or _within(target, elsewhere)):
        return False
    from core.paths import _KNOWN_GUIDS, known_folder
    home = os.path.realpath(os.path.expanduser('~'))
    fixed = [home, os.path.dirname(home), *(known_folder(key) for key in _KNOWN_GUIDS)]
    fixed = {os.path.normcase(os.path.realpath(folder)) for folder in fixed if folder}
    system = os.path.normcase(os.environ.get('SystemDrive', 'C:') + os.sep)
    return source not in fixed and os.path.dirname(source) != system


_WHOLE = ('Operar a raiz inteira do pedido não é permitido aqui. Não apague nem mova os arquivos de dentro no lugar dela: '
          'diga à pessoa que isso ela faz no Explorador.')


def validate(steps, roots, allow_delete=False):
    roots = [os.path.normcase(os.path.realpath(r)) for r in roots]
    if not isinstance(steps, list) or not 1 <= len(steps) <= 40:
        return 'Plano FILE deve conter de 1 a 40 operacoes.'
    if not roots:
        return 'Informe a pasta ou caminho a operar; nao vou inferir um escopo.'
    for step in steps:
        if not isinstance(step, dict):
            return 'Operacao invalida.'
        action, params = step.get('action'), step.get('params')
        if action not in FIELDS or not isinstance(params, dict):
            return 'FILE aceita apenas ferramentas de arquivo declarativas.'
        if action == 'delete_file' and not allow_delete:
            target = os.path.realpath(os.path.expanduser(os.path.expandvars(str(params.get('path') or ''))))
            if os.path.normcase(target) in roots and os.path.isdir(target):
                return _WHOLE                                   # confirmar não resolveria: não manda a pessoa repetir
            return 'Para apagar, a pessoa precisa repetir o pedido com a palavra confirmo ("apaga X, confirmo"). Diga isso a ela.'
        whole = _takes_cited(action, params, roots)
        for key in FIELDS[action]:
            value = params.get(key)
            if not isinstance(value, str) or not value.strip():
                return f'Parametro obrigatorio: {key}.'
            if key in _LITERAL:
                if len(value) > 20000:
                    return 'O plano traz um texto grande demais para um arquivo novo.'
                continue
            formats = _FORMATS.get((action, key))
            if formats and not value.lower().endswith(formats):
                return f'Formato não aceito em {action}: use ' + ', '.join(formats) + '.'
            if key == 'pattern':
                if '/' in value or '\\' in value or '..' in value:
                    return 'Pattern deve ser apenas um nome, sem caminho.'
                continue
            if not os.path.isabs(os.path.expanduser(os.path.expandvars(value))):
                return 'Caminhos devem ser absolutos.'
            if '*' in value or '?' in value.removeprefix('\\\\?\\'):
                return f'Caminho não aceita * nem ? ({value}): um passo para cada arquivo, com o nome real.'
            path = os.path.normcase(os.path.realpath(os.path.expanduser(os.path.expandvars(value))))
            if not whole and not _within(path, roots) and not _beside_source(action, key, path, params):
                return f'Caminho fora do escopo do pedido: {value}'
            if outside_agent(path):
                return outside_agent(path)
            # Apagar o arquivo que a pessoa citou é o próprio pedido; uma pasta citada inteira, não
            if not whole and path in roots and (action == 'move_file' or action == 'delete_file' and not os.path.isfile(path)):
                return _WHOLE
        if action in ('copy_file', 'move_file'):
            source, target = (os.path.normcase(os.path.realpath(os.path.expanduser(os.path.expandvars(params[key]))))
                              for key in ('source', 'destination'))
            if target == source or target.startswith(source + os.sep):
                return ('O destino é a própria origem ou fica dentro dela: indique o nome real de cada arquivo, '
                        'um passo por arquivo.')
        if action == 'sum_table':
            from core.tables import check
            reason = check(os.path.expanduser(os.path.expandvars(params['path'])), params)
            if reason:
                return reason
        if action == 'append_rows':
            from core.file_tools import unsplit_row
            reason = unsplit_row(os.path.expanduser(os.path.expandvars(params['path'])), params['content'])
            if reason:
                return reason
    return ''


# ── o que só o laço faz (core/work_loop): gravar texto ou código e rodar um programa na cópia isolada ──────────────
_RUNS_ALONE = ('.exe', '.dll', '.bat', '.cmd', '.ps1', '.vbs', '.lnk', '.scr', '.msi', '.reg')


def protected(path: str) -> str:
    """Windows, credenciais e perfis de programas: nem lidos nem mudados, mesmo citados."""
    from pathlib import Path
    from core.chat_tools import DENIED_DIRS, _inside, _windows_dir
    real, windows = Path(os.path.realpath(path)), _windows_dir()
    inside = windows and _inside(real, windows) or any(part.lower() in DENIED_DIRS for part in real.parts)
    return f"pasta protegida, não mexo nela: {path}" if inside else ""


def reading_roots(roots) -> list:
    """Onde o laço lê: o pedido e, num arquivo citado, a pasta dele (o programa importa os vizinhos); só na parte que
    cabe nas pastas do agente."""
    folders = [r if os.path.isdir(r) else os.path.dirname(r) for r in roots]
    allowed = AGENT_ROOTS.get()
    if allowed is not None:
        real = [_real(f) for f in folders]
        folders = [f for f in folders if not outside_agent(f)] + [a for a in allowed if _within(_real(a), real)]
    return [f for f in folders if os.path.isdir(f)]


def written_out(real: str, task: str) -> bool:
    """Caminho que ainda não existe e que a pessoa escreveu por extenso no pedido ("copia para C:/x/novo")."""
    said = os.path.normcase(task.replace("/", os.sep))
    return not os.path.lexists(real) and bool(re.search(re.escape(real) + r"(?![\w\\-]|\.\w)", said))


def named(path: str, said: str) -> bool:
    """A pessoa disse o nome deste arquivo ou pasta? O nome inteiro: "11.txt" não é o 1.txt."""
    name = re.escape(os.path.basename(path.rstrip("\\/")).casefold())
    return bool(re.search(rf"(?<![\w.-]){name}(?![\w-]|\.\w)", said.casefold()))


def _beside_cited(real: str, roots, task: str) -> bool:
    """Arquivo NOVO na pasta de um arquivo citado ("lê notas.csv e salva em medias.csv"). O vizinho que já existe
    só muda se a pessoa escreveu o nome dele."""
    if written_out(real, task):
        return True
    folders = {os.path.dirname(_real(r)) for r in roots if os.path.isfile(r)}
    return os.path.dirname(real) in folders and (
        not os.path.lexists(real) or named(real, task))


def validate_work(action: str, path: str, roots, task: str) -> str:
    """write_file = texto ou código escrito pelo modelo; save_result = arquivo que um programa gerou; run_code = rodar
    um programa nesta pasta. '' = pode."""
    if outside_agent(path):
        return outside_agent(path)
    real = _real(path)
    if action == 'run_code':
        return '' if _within(real, [_real(r) for r in reading_roots(roots)]) else f"fora do pedido: {path}"
    if not _within(real, [_real(r) for r in roots]) and not _beside_cited(real, roots, task):
        return f"fora do pedido: {path}. Pode mudar em: {', '.join(map(str, roots))}"
    if action == 'save_result':
        return "o Windows executa esse tipo de arquivo sozinho" if path.lower().endswith(_RUNS_ALONE) else ''
    from core.project_versions import TEXT_EXT
    if not path.lower().endswith((*TEXT_EXT, ".csv", ".log")):
        return "escrever só grava texto e código; para planilha use as ferramentas de planilha ou python"
    return ''


_QUOTED = r'"([^"\r\n]+)"'
_DRIVE = re.compile(r'[A-Za-z]:[\\/]')
_PACK = re.compile(r'\b(?:(?:des)?compact\w+|zip[ae]r?|extra(?:ia|i|ir))\b[^"\r\n]*' + _QUOTED
                   + r'[^"\r\n]*?\b(?:em|para|no|na)\b[^"\r\n]*' + _QUOTED, re.I)
_CREATE = re.compile(r'(?:crie|criar|cria)\s+(?:a\s+|uma\s+)?(?:nova\s+)?pasta\s+' + _QUOTED, re.I)
_TRANSFER = re.compile(r'(copie|copiar|copia|mova|mover|move)\s+(?:o\s+arquivo\s+|a\s+pasta\s+)?' + _QUOTED
                       + r'\s+para\s+(a\s+pasta\s+)?' + _QUOTED, re.I)


def explicit_steps(task):
    """Compile only a fully specified local list. Never infer names or ranges."""
    from core.file_objective import parse
    selection = parse(task)
    return selection.steps() if selection else folder_sequence(task) or direct_steps(task)


def folder_sequence(task):
    from core.paths import is_network_path
    match = re.fullmatch(r'Na pasta "([^"\r\n]+)", crie as pastas ([^\r\n]+)', (task or '').strip(), re.I)
    if not match:
        return None
    root, names = match.groups()
    if (not _DRIVE.match(root) or is_network_path(root) or any(c in root for c in '{}')
            or '..' in re.split(r'[\\/]', root)):
        return None
    parts = re.split(r'\s*,\s*|\s+e\s+', names, flags=re.I)
    if not 2 <= len(parts) <= 40 or len({part.casefold() for part in parts}) != len(parts):
        return None
    if any(not re.fullmatch(r'[\w-]{1,64}', part)
           or re.fullmatch(r'con|prn|aux|nul|(?:com|lpt)[0-9¹²³]', part, re.I) for part in parts):
        return None
    return [{'step': i, 'action': 'create_folder', 'params': {'path': os.path.join(root, name)},
             'description': f'Criar a pasta {name}'} for i, name in enumerate(parts, 1)]


def direct_steps(task):
    """Pedido de UMA operação com caminhos absolutos entre aspas -> passos declarativos, sem modelo.
    "Crie a pasta "C:\\x"", "Copie "C:\\a.txt" para a pasta "C:\\b"", "Mova "C:\\a" para "C:\\c"". Composto,
    relativo, de rede ou ambíguo devolve None e segue para o planejamento normal."""
    from core.paths import is_network_path
    text = (task or '').strip().rstrip('.!')
    created = _CREATE.fullmatch(text)
    if created:
        paths = [created[1]]
        steps = [{'step': 1, 'action': 'create_folder', 'params': {'path': created[1]},
                  'description': f'Criar a pasta {created[1]}'}]
    else:
        moved = _TRANSFER.fullmatch(text)
        if not moved:
            return None
        verb, source, into, target = moved.groups()
        # Recusar rede e entradas não locais antes de qualquer consulta ao sistema de arquivos.
        if any(not _DRIVE.match(path) or is_network_path(path) or '{' in path for path in (source, target)):
            return None
        # lstat de cada ancestral antes de isdir: uma junção local também pode apontar para rede.
        import stat
        from pathlib import Path
        try:
            candidate = Path(target)
            for node in (*reversed(candidate.parents), candidate):
                try:
                    info = node.lstat()
                except FileNotFoundError:
                    break
                if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                    return None
        except OSError:
            return None
        action = 'copy_file' if verb.lower().startswith('cop') else 'move_file'
        # "para a pasta X" ou X que já é pasta: o item entra nela com o mesmo nome; senão X é o novo caminho.
        name = os.path.basename(source.rstrip('\\/'))
        destination = os.path.join(target, name) if (into or os.path.isdir(target)) and name else target
        paths = [source, target]
        steps = [{'step': 1, 'action': action, 'params': {'source': source, 'destination': destination},
                  'description': f'{"Copiar" if action == "copy_file" else "Mover"} {name or source}'}]
    if any(not _DRIVE.match(path) or is_network_path(path) or '{' in path for path in paths):
        return None
    return steps


def direct_roots(task):
    """Escopo de uma transferência explícita: a pasta da origem e a do destino, ambas citadas pela pessoa."""
    steps = direct_steps(task)
    if not steps or steps[0]['action'] not in ('copy_file', 'move_file'):
        return []
    params = steps[0]['params']
    return [os.path.dirname(params['source'].rstrip('\\/')), os.path.dirname(params['destination'])]
