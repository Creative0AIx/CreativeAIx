"""Pedidos locais fechados. Nenhuma inferência de nomes, padrões ou destinos."""
from dataclasses import dataclass
from pathlib import Path
import re

from core.native_workflows import _plain_path
from core.verification import bounded_content, file_identity

_ROOT = r'"?(?P<root>[A-Za-z]:[\\/][\w.() -]+(?:[\\/][\w.() -]+)*?)"?'
_DIR = r'"?(?P<folder>[\w -]+?)"?'
_FILE = r'[\w-]+(?:\.[\w-]+)+'
_LIST = rf'{_FILE}(?:(?:, | e ){_FILE})*'
_MOVE = rf'(?P<files>{_LIST})'
_PATTERNS = (
    rf'crie a pasta {_DIR} dentro de {_ROOT}',
    rf'em {_ROOT} crie a subpasta {_DIR} e mova para ela (?:somente|apenas) {_MOVE}'
    rf'(?:\. não altere (?P<keep>{_FILE}(?: nem {_FILE})*))?(?:\. não apague nem sobrescreva nada)?',
    rf'mova (?:apenas|somente) {_MOVE} da pasta {_ROOT} para a subpasta {_DIR}'
    r'(?:\. preserve os demais arquivos e não sobrescreva nada)?',
)


@dataclass(frozen=True)
class Selection:
    root: Path
    folder: str
    create: bool
    files: tuple
    keep: tuple
    extension: str = ""

    @property
    def target(self):
        return self.root / self.folder

    def steps(self):
        ops = []
        if self.create:
            ops.append(("create_folder", {"path": str(self.target)}, f"Criar {self.folder}"))
        for name in self.files:
            ops.append(("move_file", {"source": str(self.root / name), "destination": str(self.target / name)},
                        f"Mover {name} para {self.folder}"))
        return [dict(step=i, action=a, params=p, description=d) for i, (a, p, d) in enumerate(ops, 1)]

    def inventory(self):
        # Bounded tree inventory. Directory identities and file contents remain local.
        state = {}
        total = 0
        queue = [self.root]
        seen = 0
        while queue:
            folder = queue.pop()
            if not _plain_path(folder):
                raise ValueError("Há um redirecionamento no caminho.")
            for path in folder.iterdir():
                seen += 1
                if seen > 128:
                    raise ValueError("Inventário acima do limite de verificação.")
                if not _plain_path(path):
                    raise ValueError("Há um redirecionamento no caminho.")
                identity = file_identity(str(path))
                if identity is None:
                    raise ValueError("O inventário mudou durante a conferência.")
                if path.is_dir():
                    queue.append(path)
                    if path != self.target:
                        state[path] = ("directory", identity[1:4])
                    continue
                if not path.is_file():
                    raise ValueError("Não posso comprovar a preservação de um item especial.")
                total += identity[4]
                if total > 32 * 1024**2:
                    raise ValueError("Inventário acima do limite de verificação.")
                digest = bounded_content(str(path))
                if not digest or file_identity(str(path)) != identity:
                    raise ValueError("O inventário mudou durante a conferência.")
                state[path] = (digest, identity)
        return state

    def check_step(self, step, expected):
        if step["action"] != "move_file":
            return
        source = Path(step["params"]["source"])
        destination = Path(step["params"]["destination"])
        if (not _plain_path(source) or not _plain_path(destination)
                or destination.exists() or not source.is_file()
                or bounded_content(str(source)) != (expected.get(destination) or (None,))[0]):
            raise ValueError("A origem selecionada mudou ou o destino ficou ocupado. Parei antes de mover.")

    def prepare(self):
        if not _plain_path(self.target) or not self.root.is_dir() or self.target.exists() == self.create:
            raise ValueError("Confira a pasta de origem e se o destino já existe.")
        if not self.files and not self.extension:
            return {}
        expected = self.inventory()
        if self.extension:
            actual = {p.name for p in expected if p.parent == self.root and p.suffix.casefold() == self.extension and expected[p][0] != "directory"}
            if actual != set(self.files):
                raise ValueError("A seleção por extensão mudou antes de escrever.")
        if any(self.root / name not in expected or expected[self.root / name][0] == "directory"
               for name in self.keep + self.files):
            raise ValueError("Arquivo solicitado ausente.")
        for name in self.files:
            if self.target / name in expected:
                raise ValueError("Destino ocupado. Nenhum arquivo será sobrescrito.")
            expected[self.target / name] = (expected.pop(self.root / name)[0], None)
        return expected

    def matches(self, expected):
        try:
            if expected is None or not _plain_path(self.target) or not self.target.is_dir():
                return False
            if not self.files and not self.extension:
                return True
            current = self.inventory()
            return current.keys() == expected.keys() and all(
                current[path][0] == digest and (identity is None or current[path][1] == identity)
                for path, (digest, identity) in expected.items())
        except (ValueError, OSError):
            return False


@dataclass(frozen=True)
class EmptySelection:
    root: Path
    files: tuple

    @property
    def target(self):
        return self.root

    def steps(self):
        return [dict(step=i, action="create_empty_file", params={"path": str(self.root / name)},
                     description=f"Criar arquivo vazio {name}") for i, name in enumerate(self.files, 1)]

    def prepare(self):
        if not self.root.is_dir() or not _plain_path(self.root):
            raise ValueError("Pasta de destino não localizada ou redirecionada.")
        if any((self.root / name).exists() or not _plain_path(self.root / name) for name in self.files):
            raise ValueError("Destino ocupado ou redirecionado. Nenhum arquivo será sobrescrito.")
        return tuple(self.files)

    def matches(self, expected):
        import hashlib
        return expected == self.files and all(
            _plain_path(self.root / name) and bounded_content(str(self.root / name)) == hashlib.sha256(b"").hexdigest()
            for name in self.files)


def parse_empty(task):
    text = task.strip().translate(str.maketrans({"“": '"', "”": '"'}))
    # Delimit the path at the operation verb, or at the end of the request.
    root_pattern = r'(?:"([^"\r\n]+)"|([A-Za-z]:[\\/][\w.() \\/-]+?))'
    action = r'crie (?:(?:os|um|uma) |(\d{1,2}) )?(?:arquivos vazios|arquivos em branco)(?: com (?:os )?nomes:?| chamados?)? '
    match = re.fullmatch(r'(?:na pasta|em) '+root_pattern+r'[, ]+'+action+r'(.+?)[.]?', text, re.I)
    if match:
        quoted, unquoted, count, names = match.groups()
    else:
        match = re.fullmatch(action+r'(.+?) (?:na pasta|em) '+root_pattern+r'[.]?', text, re.I)
        if not match:
            return None
        count, names, quoted, unquoted = match.groups()
    path = Path((quoted or unquoted).strip())
    # Only the explicit file list. A conjunction inside a filename is preserved
    # unless it follows an extension, where it separates two names.
    if re.fullmatch(r'"[^"]+"(?:\s*,\s*"[^"]+"|\s+e\s+"[^"]+")*', names):
        files = tuple(re.findall(r'"([^"]+)"', names))
    elif '"' not in names:
        item = r'([\w ()-]+?\.[\w-]+)'
        if not re.fullmatch(item + r'(?:\s*,\s*' + item + r'|\s+e\s+' + item + r')*', names):
            return None
        files = tuple(match[1] for match in re.finditer(item + r'(?:\s*,\s*|\s+e\s+|$)', names))
    else:
        return None
    if (not path.is_absolute() or '..' in path.parts or not 1 <= len(files) <= 20
            or (count and int(count) != len(files))
            or len(set(name.casefold() for name in files)) != len(files)
            or any(not re.fullmatch(r"[\w ()-]+\.[\w-]+", name)
                   or Path(name).is_reserved() or Path(name).suffix.casefold() not in {".txt", ".md", ".csv", ".json"}
                   for name in files)):
        return None
    return EmptySelection(path, files)


def parse(task):
    if not isinstance(task, str) or len(task) > 1500:
        return None
    empty = parse_empty(task)
    if empty:
        return empty
    extension = re.fullmatch(
        rf'(?:em|na pasta) {_ROOT},? crie (?:a subpasta|uma subpasta|uma pasta chamada|a pasta chamada|uma pasta) {_DIR} e mova (?:para ela )?(?:somente|apenas) (?:os )?arquivos (?P<ext>\.[a-z0-9]{{1,8}})(?:,? preservando os demais(?: arquivos)?|\. não altere os demais arquivos)?[.]?',
        task.strip(), re.I)
    if extension:
        root = Path(extension["root"].strip())
        suffix = extension["ext"].casefold()
        if not root.is_absolute() or '..' in root.parts or not _plain_path(root):
            return None
        try:
            names = tuple(sorted(p.name for p in root.iterdir() if p.is_file() and p.suffix.casefold() == suffix))
        except OSError:
            names = ()
        if len(names) > 20 or Path(extension["folder"]).is_reserved():
            return None
        return Selection(root, extension["folder"], True, names, (), suffix)
    for index, pattern in enumerate(_PATTERNS):
        m = re.fullmatch(pattern + r'\.?', task.strip(), re.I)
        if not m:
            continue
        root = Path(m["root"].strip())
        files = tuple(re.split(', | e ', m['files'], flags=re.I)) if index else ()
        keep = tuple(re.split(' nem ', m['keep'], flags=re.I)) if m.groupdict().get('keep') else ()
        names = files + keep
        if (not root.is_absolute() or len(root.parts) < 2 or len(files) > 20
                or len(set(n.casefold() for n in names)) != len(names)
                or any(p.endswith('.') or Path(p).is_reserved() for p in (*root.parts[1:], m['folder'], *names))):
            return None
        return Selection(root, m["folder"], index != 2, files, keep)


def resolve_named(task, roots):
    """Resolve an exact directory name only inside already authorized roots.
    A partial search never establishes uniqueness.
    """
    match = re.fullmatch(
        r'(?:(?:localize|encontre|procure) a pasta|na pasta) "?([\w ()-]+?)"?(?: no computador| (?:na|nos|em) (?:minha |meus )?(?P<scope>área de trabalho|area de trabalho|desktop|documentos|downloads))?(?:,? e |,\s*|\s+)crie (?:a subpasta|uma subpasta|uma pasta chamada|a pasta chamada|uma pasta) ([\w -]+?) e mova (?:para ela )?(?:somente|apenas) (?:os )?arquivos (\.[a-z0-9]{1,8})(?:,? preservando os demais(?: arquivos)?)?[.]?',
        task.strip(), re.I)
    if not match:
        return None
    name, scope, destination, extension = match.groups()
    if scope:
        from core.lexicon import norm
        from core.paths import _ALIASES, known_folder
        roots = (known_folder(_ALIASES[norm(scope)]),)
    if not roots:
        return None, "Qual pasta devo usar como escopo para localizar esse nome? Informe o caminho completo ou uma pasta já autorizada."
    import os
    queue = [Path(r) for r in roots]
    seen = set()
    candidates = set()
    incomplete = False
    visited_entries = 0
    while queue:
        folder = queue.pop()
        key = os.path.normcase(str(folder))
        if key in seen:
            continue
        seen.add(key)
        if len(seen) > 1000:
            incomplete = True
            break
        if not _plain_path(folder):
            incomplete = True
            continue
        if folder.name.casefold() == name.casefold() and folder.is_dir():
            candidates.add(str(folder))
        try:
            for child in folder.iterdir():
                visited_entries += 1
                if visited_entries > 10000:
                    incomplete = True
                    queue.clear()
                    break
                if child.is_dir() and not child.is_symlink() and _plain_path(child):
                    queue.append(child)
        except OSError:
            incomplete = True
    if incomplete or len(candidates) != 1:
        details = "\n".join(sorted(candidates)[:8]) or "Nenhuma correspondência no escopo pesquisado."
        if incomplete:
            return None, "Busca incompleta. Informe o caminho exato da pasta."
        if not candidates:
            return None, details + " Informe outro escopo ou o caminho exato."
        return None, "Encontrei pastas com o mesmo nome. Qual caminho devo usar?\n" + details
    path = next(iter(candidates))
    return f'Em "{path}" crie a subpasta "{destination}" e mova somente os arquivos {extension}, preservando os demais.', None
