"""Destinos vinculados ao pedido original e ao projeto desta conversa."""
import os
import re
import stat
from pathlib import Path

from core.paths import is_network_path

_FOLDER = re.compile(r'(?:agora\s+)?cri(?:e|a|ar)\s+(?:(?:uma|a)\s+)?(?:nova\s+)?(?:sub)?pasta\s+(.+)', re.I)
_EDIT = re.compile(r'^(?:agora[ ,]+)?(?:melhor|adicion|inclu|acrescent|alter|modifi|atualiz|corrij|ajust|mud|refaç|reformul)\w*\b', re.I)
_SITE = re.compile(r'\b(?:site|página|cabeçalho|rodapé|html|css|layout|navbar|header|footer)\b', re.I)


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
    edit = _EDIT.search(text) and _SITE.search(text)
    if not match and not edit:
        return None
    code = session.code or {}
    folder = code.get('folder')
    def ask():
        return dict(kind='clarify', task=text, question='Qual é o caminho completo do projeto ou da pasta de destino?')
    if match:
        raw = re.sub(r'^(?:chamada|com o nome|de nome)\s+', '', match[1], flags=re.I)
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
