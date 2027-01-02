"""Destinos vinculados ao pedido original e ao projeto desta conversa."""
import os
import re
import stat
from pathlib import Path

from core.paths import _ALIASES, _norm, is_network_path, known_folder

_COURTESY = re.compile(r'(?:,?\s+(?:por favor|por gentileza|pra mim|para mim))+$', re.I)
_AT = r'(?:em|na|no|nos|nas|dentro d[aeo]s?)\s+(?:(?:minha|minhas|meu|meus)\s+)?(?:pasta\s+(?:d[aeo]s?\s+)?)?'
# "Projetos na área de trabalho" e "na área de trabalho chamada Projetos".
_KNOWN_PLACE = (rf'"?(?P<name>[\w -]+?)"?\s+{_AT}(?P<place>[\w ]+)',
                rf'{_AT}(?P<place>[\w ]+?)\s+(?:chamada|com o nome|de nome)\s+"?(?P<name>[\w -]+?)"?')
_FOLDER = re.compile(r'(?:agora\s+)?cri(?:e|a|ar)\s+(?:(?:uma|a)\s+)?(?:nova\s+)?(?:sub)?pasta\s+(.+)', re.I)
_EDIT = re.compile(r'^(?:agora[ ,]+)?(?:melhor|adicion|inclu|acrescent|alter|modifi|atualiz|corrij|ajust|mud|refaç|reformul)\w*\b', re.I)
_SITE = re.compile(r'\b(?:site|página|cabeçalho|rodapé|html|css|layout|navbar|header|footer)\b', re.I)
# Documento de escritório também tem página, cabeçalho e layout, e não é um site: quem resolve é a conversa
_DOCUMENT = re.compile(r'\b(?:planilhas?|documentos?|apresentaç(?:ão|ões)|slides?|word|excel|powerpoint|pdf|textos?|notas?|'
                       r'diário|currículo|contrato)\b', re.I)


def local_path(raw):
    if not isinstance(raw, str) or not raw or is_network_path(raw) or not re.match(r'^[a-zA-Z]:[\\/]', raw):
        return None
    parts = re.split(r'[\\/]', raw[3:])
    if any(not part or part.endswith((' ', '.')) or re.search(r'[<>:"|?*\x00-\x1f%]', part)
           or Path(part).is_reserved() for part in parts):
        return None
    path = Path(raw)
    for item in [*reversed(path.parents), path]:
        try:
            if item.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                return None
        except FileNotFoundError:
            break
        except OSError:
            return None
    return path


def identity(folder):
    path = local_path(folder)
    if path:
        try:
            info = path.stat()
            if stat.S_ISDIR(info.st_mode) and info.st_ino:
                return [info.st_dev, info.st_ino, info.st_ctime_ns]
        except OSError:
            pass
    return None


def project(folder, files):
    folder = os.fspath(folder)
    result = dict(folder=folder, name=os.path.basename(folder), identity=identity(folder))
    for file in [*files, 'index.html', 'index.htm']:
        if not isinstance(file, str) or not file.lower().endswith((".html", ".htm")):
            continue
        path = local_path(os.path.join(folder, file))
        if path and path.parent == Path(folder) and path.suffix.lower() in ('.html', '.htm') and path.is_file():
            result['artifact'] = str(path)
            if path.stem.lower() == 'index':
                break
    return result


def known_destination(raw):
    """Nome de pasta + pasta conhecida do Windows -> caminho real. None: o local precisa ser perguntado."""
    for pattern in _KNOWN_PLACE:
        match = re.fullmatch(pattern, raw, re.I)
        key = match and _ALIASES.get(_norm(match['place']))
        if key and not re.search(r'\b(em|no|na|dentro|e)\b', match['name'], re.I):
            return os.path.join(known_folder(key), match['name'].strip())
    return None


# Forma curta do mesmo pedido: texto entre aspas e o Bloco de Notas dito na frase. Sem aspas o modelo compõe o texto;
# qualquer palavra a mais ("... e salva", "agora ...") deixa o pedido com o modelo.
_QUOTED = r"(?P<quote>['\"])(?P<body>(?:(?!(?P=quote))[^\r\n]){1,4000})(?P=quote)"
_WRITE = r"(?:escreva|escreve|digite|digita) (?:o texto )?" + _QUOTED
_SHORT_NOTEPAD = (
    re.compile(r"(?:por favor,? )?(?:abra|abre|abrir) (?:o )?bloco de notas e " + _WRITE + r"(?: por favor)?[.!]?", re.I),
    re.compile(r"(?:por favor,? )?" + _WRITE + r" no (?:bloco de notas|notepad)(?: por favor)?[.!]?", re.I),
)


# "... e depois salva": o que vem a seguir é outra ordem, não texto a escrever
_THEN_DOES = re.compile(r"\b(?:e depois|(?:e|depois) (?:salv|abr|envi|mand|fech|apag)\w*)\b", re.I)


def literal_notepad(text):
    match = re.fullmatch(
        r"(?:abra|abre|abrir|volte ao|volte para o) (?:o )?bloco de notas e (?:escreva|adicione|digite) (?:o )?texto "
        r"(?P<quote>['\"])(?P<body>[^\r\n]{1,4000}?)(?P=quote) (?:em|num) (?:um )?(?:novo )?documento em branco[.!]?",
        text.strip(), re.I)
    for pattern in _SHORT_NOTEPAD:
        match = match or pattern.fullmatch(text.strip())
    return match["body"] if match else None


def replace_notepad(text):
    """Explicit whole-document replacement without interpreting embedded commands."""
    match = re.fullmatch(
        r"(?:retire|remova|apague|substitua) (?:todo )?(?:o )?texto(?: (?:do|no) bloco de notas)? "
        r"(?:deixando|e deixe|por) (?:apenas |somente )?(?P<quote>['\"])(?P<body>[^\r\n]{1,4000}?)(?P=quote)[.!]?",
        text.strip(), re.I)
    if match:
        return match["body"]
    plain = re.fullmatch(
        r"(?:retire|remova|apague|substitua) (?:todo )?(?:o )?texto(?: (?:do|no) bloco de notas)? "
        r"(?:deixando|e deixe) (?:apenas|somente) ([\w -]{1,120})[.]?", text.strip(), re.I)
    if plain and not _THEN_DOES.search(plain[1]):
        # Fala natural termina em cortesia; sem aspas, ela não faz parte do texto pedido.
        return re.sub(r"(?:\s+(?:por favor|por gentileza|pra mim|para mim))+$", "", plain[1].strip(), flags=re.I)
    return None


# O resolvedor de contexto reescreve a continuação como "no Bloco de Notas já aberto, ...": o prefixo só situa o alvo.
_CONTINUED = re.compile(r"^\s*(?:ainda\s+)?(?:no|na)\s+[^,]{2,80},\s*", re.I)
_BLANK_REQUEST = re.compile(
    r"(?:por favor,? )?(?:abra|abre|abrir|crie|cria|criar|faca|faz|fazer|inicie|iniciar)"
    r"(?: (?:pra|para) mim)? (?:um |uma )?(?P<new1>novo |nova )?(?:documento|aba|guia|nota|arquivo de texto|texto)"
    r"(?P<new2> novo| nova)?(?P<blank> em branco| vazio| vazia)?"
    r"(?: (?:no|na|nele|nela|dentro d(?:ele|ela|o|a))(?: (?:bloco de notas|notepad|word|editor))?)?(?: por favor)?[.!]?")
_CONTINUED_WRITE = re.compile(
    r"(?:por favor,? )?(?:escreva|escreve|escrever|digite|digita|digitar)(?P<marker> (?:o texto|a frase|a palavra))?"
    r"(?: (?:(?:no|na) (?:bloco de notas|notepad|documento)|nele|nela))?\s*(?P<colon>:)?,?\s+(?P<body>.+?)(?: por favor)?", re.I | re.S)
# "escreva um poema", "escreva sobre gatos": é pedido de composição, não texto a repetir
_COMPOSE = re.compile(r"(?:um|uma|uns|umas|o|a|os|as|algo|alguma?|sobre|me|meus?|minhas?|seus?|suas?|isso|isto|"
                      r"aquilo|mais|outr[oa]s?|tudo|qualquer|como|que)\b", re.I)


def blank_document_request(text):
    """Pedido que é SÓ abrir um documento novo ou em branco. None quando há outra coisa junto.

    {"new": True} quando a pessoa disse "novo": cria outro mesmo que o atual já esteja vazio."""
    from core.lexicon import norm
    plain = norm(_CONTINUED.sub("", str(text or "").strip(), count=1)).strip()
    match = _BLANK_REQUEST.fullmatch(plain)
    if not match or not (match["new1"] or match["new2"] or match["blank"]):
        return None                       # "abra um documento" pode ser um que já existe
    return {"new": bool(match["new1"] or match["new2"])}


def continued_literal(text):
    """Texto que a pessoa mandou escrever, palavra por palavra ('' se não houver um literal no pedido).

    O que foi digitado precisa ser exatamente este trecho: serve para escrever sem modelo e para conferir depois."""
    body = _CONTINUED.sub("", str(text or "").strip(), count=1)
    match = _CONTINUED_WRITE.fullmatch(body)
    if not match:
        return ""
    literal = match["body"].strip()
    if len(literal) > 1 and literal[0] in "\"'“‘" and literal[-1] in "\"'”’":
        return literal[1:-1]
    if not (match["marker"] or match["colon"]) and _COMPOSE.match(literal):
        return ""
    return literal


def simple_write(text) -> bool:
    """Escrever um texto dado, e só isso."""
    literal = continued_literal(text)
    return bool(literal) and not _THEN_DOES.search(literal)


def desktop_plan(text):
    literal = literal_notepad(text)
    if literal is not None:
        return {"analysis": "Escrever texto literal em documento em branco", "fast_path": "notepad_literal", "skills": [],
                "subtasks": [{"agent": "DESKTOP", "task": text, "original_task": text,
                              "params": {"app": "notepad", "action_type": "write_text", "text": literal}}]}
    from core.lexicon import norm
    match = re.fullmatch(r"(?:por favor )?(?:abra|abre|abrir|inicie|iniciar)(?: (?:para|pra) mim)?(?: [oa])? (calculadora|paint|spotify|bloco de notas|excel|word)(?: por favor)?[.!]*", norm(text).strip())
    if not match:
        return browser_plan(text)
    return {"analysis": f"Abrir {match[1]}", "fast_path": "desktop_open", "skills": [],
            "subtasks": [{"agent": "DESKTOP", "task": text, "original_task": text,
                          "params": {"app": match[1], "action_type": "open"}}]}


def browser_plan(text):
    from core.lexicon import norm
    if not re.fullmatch(r"(?:por favor )?(?:abre|abra|abrir|inicie|iniciar|abram)(?: (?:pra|para) mim)?(?: o)?(?: meu)? (?:navegador|browser)(?: padrao)?(?: do windows)?(?: por favor)?[.!?]*", norm(text).strip()):
        return None
    return {"analysis": "Abrir o navegador padrão", "fast_path": "browser_default", "skills": [],
            "subtasks": [{"agent": "DESKTOP", "task": text, "original_task": text,
                          "params": {"app": "navegador padrão", "action_type": "open"}}]}


_WEBMAIL = ("mail.google.com", "outlook.live.com", "outlook.office.com", "outlook.office365.com", "mail.yahoo.com")
_MAIL_WORDS = {"email", "emails", "mail"}
_PICK_WORDS = {"clica", "clique", "clicar", "abre", "abra", "abrir", "entra", "entre", "entrar"}


def open_mail_target(session, text) -> str:
    """"Clica no e-mail da faculdade" sem alvo na conversa, com o webmail na aba da frente: a ação é nessa aba
    ('web'; '' se não for o caso). Sem isto o planejador lia "e-mail" e abria o Outlook."""
    from urllib.parse import urlsplit
    from core.lexicon import norm
    words = set(re.findall(r"\w+", norm(text)))
    if not words & _MAIL_WORDS or not words & _PICK_WORDS:
        return ""
    from core import browser_uia
    window = browser_uia.browser_window()
    url = browser_uia.current_url(window) if window is not None else ""
    host = urlsplit(url).hostname or ""
    if host not in _WEBMAIL or ("outlook" in words and "outlook" not in host):
        return ""
    session.remember_web(window.handle, url, browser_uia.page_title(window), [])
    return "web"


def resolve_native(text, session, roots):
    text = text.strip().rstrip('!.')
    if re.match(r'^(?:crie|criar|cria|faça|desenvolva|monte)\s+(?:um\s+)?(?:novo\s+)?site\b', text, re.I):
        if len(re.findall(r'[a-zA-Z]:[\\/]', text)) > 1:
            return dict(kind='clarify', task=text, question='Em qual pasta devo criar o site?')
        return dict(kind='new', task=text, via='new_site')
    # A edição de um arquivo existente nunca autoriza criar o projeto ausente.
    cited = re.search(r'\b(?:corrig\w*|corrij\w*|edit\w*|alter\w*|atualiz\w*)\b.+?\bna pasta\s+"?([A-Za-z]:[\\/][^"]+)"?$', text, re.I)
    if cited and not identity(cited[1]):
        return dict(kind='clarify', task=text, question='Não encontrei essa pasta local. Qual é o caminho do projeto existente?')
    match = _FOLDER.fullmatch(text)
    edit = _EDIT.search(text) and _SITE.search(text) and not (
        _DOCUMENT.search(text) and not re.search(r'\b(?:site|html|css)\b', text, re.I))
    if not match and not edit:
        return None
    code = session.code or {}
    folder = code.get('folder')
    def ask():
        return dict(kind='clarify', task=text, question='Qual é o caminho completo do projeto ou da pasta de destino?')
    if match:
        raw = re.sub(r'^(?:chamada|com o nome|de nome)\s+', '', _COURTESY.sub('', match[1]), flags=re.I)
        raw = known_destination(raw) or raw
        if "{" in raw or "}" in raw or re.search(r'\s+ou\s+', raw, re.I) or len(re.findall(r'[a-zA-Z]:[\\/]', raw)) > 1:
            return ask()
        if re.search(r'\s+e\s+(?:cri|cop|mov|salv|abr|ger)', raw, re.I):
            return None
        named = re.fullmatch(r'"?([\w -]+)"?\s+(?:em|na pasta|dentro de)\s+"?([A-Za-z]:[\\/][^"]+)"?', raw, re.I)
        if named:
            raw = os.path.join(named[2], named[1])
        elif raw.startswith('"') and raw.endswith('"'):
            raw = raw[1:-1]
        if re.match(r'^[a-zA-Z]:[\\/]', raw):
            path = local_path(raw)
            return dict(kind='new', task=f'Crie a pasta "{path}"', via='folder') if path else ask()
        if not re.fullmatch(r'[\w-]+(?:[ ][\w-]+)*', raw) or re.search(r'\b(em|no|na|dentro|e)\b', raw, re.I):
            return ask()
    if not folder or not code.get('identity') or identity(folder) != code['identity'] or Path(folder) not in map(Path, roots):
        return ask()
    if match:
        other = getattr(session, "folder", None)
        if other and Path(other) != Path(folder) and Path(other) in map(Path, roots):
            return ask()
        path = local_path(os.path.join(folder, raw))
        return dict(kind='new', task=f'Crie a pasta "{path}"', via='folder') if path else ask()
    artifact = local_path(code.get('artifact'))
    if re.search(r"\bsite (?:da|do)\s+", text, re.I):
        name = re.sub(r"[\W_]+", "", code.get("name", "")).casefold().removesuffix("site")
        if not name or name not in re.sub(r"[\W_]+", "", text).casefold():
            return ask()
    if not artifact or artifact.parent != Path(folder) or not artifact.is_file() or re.search(r'[a-z]:[\\/]|https?://|\boutro\b', text, re.I):
        return ask()
    return dict(kind='continue', target='code', task=text, via='site')
