"""Ferramentas de arquivo além de criar, copiar e mover: acrescentar texto ou linhas, trocar um texto, mudar uma
célula, somar uma tabela, compactar, descompactar, achar repetidos e organizar uma pasta por tipo.

Cada ação devolve como se desfaz (core/undo_files) e `check` a confere no disco, sem confiar no que ela disse.
Planilha com linhas novas, .zip e pasta extraída são sempre arquivos novos; trocar texto e mudar célula alteram o
próprio arquivo, com uma cópia de antes guardada para o "desfaz". O caminho já passou
pelo escopo do pedido (core/file_contracts) antes de chegar aqui.
"""
from __future__ import annotations

import csv
import hashlib
import io
import os
import re
import shutil
import stat
import zipfile
from copy import copy
from pathlib import Path

from core import undo_files

ACTIONS = ("append_text", "append_rows", "zip_files", "unzip_file", "find_duplicates", "organize_folder",
           "replace_text", "set_cell", "sum_table")
APPENDABLE = (".txt", ".md", ".csv", ".log")
MAX_BYTES = 1024 ** 3
MAX_FILES = 5000
MAX_TEXT_FILE = 5 * 1024 ** 2
MAX_ROWS = 500

# Categorias da organização por tipo; o que não está aqui fica onde está
CATEGORIES = {
    "Imagens": (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".heic"),
    "Documentos": (".pdf", ".docx", ".doc", ".txt", ".md", ".rtf", ".odt"),
    "Planilhas": (".xlsx", ".xls", ".csv", ".ods", ".tsv"),
    "Apresentacoes": (".pptx", ".ppt", ".odp", ".key"),
    "Videos": (".mp4", ".avi", ".mov", ".mkv", ".webm", ".wmv"),
    "Audio": (".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac"),
    "Compactados": (".zip", ".rar", ".7z", ".tar", ".gz"),
    "Codigo": (".py", ".js", ".ts", ".html", ".css", ".json", ".xml", ".java", ".cpp", ".c", ".h", ".rs", ".go"),
    "Instaladores": (".exe", ".msi"),
}
_PROJECT_MARKS = (".git", "package.json", "pyproject.toml", "requirements.txt")
_BAD_NAME = re.compile(r'[<>:"|?*\x00-\x1f]|[. ]$|^(?:con|prn|aux|nul|(?:com|lpt)\d)(?:\..*)?$', re.I)
_NUMBER = re.compile(r"(?:R\$\s*)?(-?(?:\d{1,3}(?:\.\d{3})+|\d+))(,\d+)?")


def _fail(message: str) -> dict:
    return {"success": False, "status": "failed", "effect_started": False, "result": message}


def _done(message: str, **extra) -> dict:
    return {"success": True, "verified": True, "result": message, **extra}


def _size(count: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if count < 1024 or unit == "GB":
            return f"{count:.0f} {unit}" if unit == "B" else f"{count:.1f} {unit}".replace(".", ",")
        count /= 1024


def _is_link(path) -> bool:
    """Atalho simbólico ou junção. Arquivo do OneDrive também é "reparse point", por isso vale o tipo."""
    info = os.lstat(path)
    return stat.S_ISLNK(info.st_mode) or getattr(info, "st_reparse_tag", 0) in (0xA0000003, 0xA000000C)


def _walk(root: str) -> list:
    """Arquivos da árvore, sem seguir atalhos nem junções. Árvore grande demais é recusada, nunca cortada."""
    found = []
    for folder, folders, files in os.walk(root):
        folders[:] = sorted(d for d in folders if not _is_link(os.path.join(folder, d)))
        for name in sorted(files):
            path = os.path.join(folder, name)
            if not _is_link(path):
                found.append(path)
        if len(found) > MAX_FILES:
            raise ValueError(f"A pasta tem mais de {MAX_FILES} arquivos; escolha uma subpasta.")
    return found


def _digest(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


# ── texto e planilha ─────────────────────────────────────────────────────────────────────────

def append_text(path: str, content: str) -> dict:
    name = os.path.basename(path)
    if not os.path.isfile(path) or not path.lower().endswith(APPENDABLE):
        return _fail(f"Não encontrei o arquivo de texto {name}; para um arquivo novo, peça para criar.")
    if os.path.getsize(path) > MAX_TEXT_FILE:
        return _fail(f"{name} é grande demais para eu alterar.")
    data = Path(path).read_bytes()
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return _fail(f"{name} não está em UTF-8; não mexi para não estragar os acentos.")
    eol = "\r\n" if b"\r\n" in data else "\n"
    addition = content.replace("\r\n", "\n").strip("\n").replace("\n", eol) + eol
    if data and not data.endswith(b"\n"):
        addition = eol + addition
    was = undo_files.mark(path)
    with open(path, "ab") as stream:
        stream.write(addition.encode("utf-8"))
    lines = len(content.strip("\n").splitlines())
    return _done(f"Acrescentei {lines} " + ("linha" if lines == 1 else "linhas") + f" no fim de {name}.",
                 start=len(data), undo=undo_files.appended(path, len(data), was))


def _cell(text: str):
    """"1.234,50" e "R$ 80" viram número; "007" continua texto."""
    found = _NUMBER.fullmatch(text)
    if found and not (len(found[1].lstrip("-")) > 1 and found[1].lstrip("-").startswith("0")):
        whole = found[1].replace(".", "")
        return float(whole + "." + found[2][1:]) if found[2] else int(whole)
    if re.fullmatch(r"-?(?:0|[1-9]\d*)\.\d{1,2}", text):
        return float(text)
    return text


def _csv_text(path: str) -> tuple | None:
    """-> (texto, codificação para regravar, separador, fim de linha). None = codificação desconhecida."""
    data = Path(path).read_bytes()
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            text = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        return None
    if encoding == "utf-8-sig" and not data.startswith(b"\xef\xbb\xbf"):
        encoding = "utf-8"
    head = text.splitlines()[0] if text.strip() else ""
    return text, encoding, max((";", ",", "\t"), key=head.count), "\r\n" if "\r\n" in text else "\n"


def _safe_cell(text: str) -> str:
    """Célula que começa com = + - @ e não é número abriria como fórmula no Excel."""
    return "'" + text if text[:1] in tuple("=+-@") and isinstance(_cell(text), str) else text


def _next_name(path: str) -> str | None:
    stem, suffix = os.path.splitext(path)
    stem = re.sub(r" \(\d{1,2}\)$", "", stem)
    return next((f"{stem} ({n}){suffix}" for n in range(2, 100) if not os.path.lexists(f"{stem} ({n}){suffix}")), None)


def _append_csv(path: str, target: str, rows: list) -> list | str:
    opened = _csv_text(path)
    if opened is None:
        return "Não reconheci a codificação do CSV."
    text, encoding, delimiter, eol = opened
    safe = [[_safe_cell(c) for c in row] for row in rows]
    buffer = io.StringIO()
    csv.writer(buffer, delimiter=delimiter, lineterminator=eol).writerows(safe)
    if text and not text.endswith(("\n", "\r")):
        text += eol
    with open(target, "xb") as stream:
        stream.write((text + buffer.getvalue()).encode(encoding))
    return safe


def _append_xlsx(path: str, target: str, rows: list) -> tuple | str:
    from openpyxl import load_workbook
    book = load_workbook(path)
    try:
        sheet = book.active
        last = next((r for r in range(sheet.max_row, 0, -1)
                     if any(c.value not in (None, "") for c in sheet[r])), 0)
        width = sheet.max_column if last else max(map(len, rows))
        if max(map(len, rows)) > width:
            return f"A planilha tem {width} colunas e a linha nova tem mais que isso."
        total = last if last > 1 and str(sheet.cell(last, 1).value or "").strip().casefold() in ("total", "totais") \
            else 0
        start = total or last + 1
        if total:
            sheet.insert_rows(total, len(rows))
        written = []
        for offset, row in enumerate(rows):
            values = [_cell(c) for c in row]
            for column, value in enumerate(values, 1):
                cell = sheet.cell(start + offset, column)
                if start > 2:
                    cell._style = copy(sheet.cell(start - 1, column)._style)
                cell.value = value
                if isinstance(value, str) and value.startswith("="):
                    cell.data_type = "s"                   # texto, nunca fórmula
            written.append(values)
        if total:                                          # a soma do fim passa a incluir as linhas novas
            end = total + len(rows)
            for cell in sheet[end]:
                formula = re.fullmatch(r"=(SUM|AVERAGE|MIN|MAX|COUNT)\(([A-Z]+)(\d+):([A-Z]+)(\d+)\)",
                                       str(cell.value or ""))
                if formula and int(formula[5]) == total - 1:
                    cell.value = f"={formula[1]}({formula[2]}{formula[3]}:{formula[4]}{end - 1})"
        book.save(target)
        return start, written
    finally:
        book.close()


def unsplit_row(path: str, content: str) -> str:
    """Linha sem separar as colunas ("linha água 80" numa planilha de duas): o motivo volta ao modelo, que refaz.
    Só a contagem de colunas sai daqui, nunca o que está no arquivo. '' = sem o que reclamar."""
    try:
        if not os.path.isfile(path) or os.path.getsize(path) > MAX_TEXT_FILE * 4:
            return ""
        if path.lower().endswith(".csv"):
            with open(path, "rb") as stream:
                head = stream.readline(4000).decode("utf-8-sig", errors="replace").strip()
            width = max(head.count(d) for d in (";", ",", "\t")) + 1 if head else 1
        else:
            from openpyxl import load_workbook
            book = load_workbook(path, read_only=True)
            try:
                width = book.active.max_column or 1
            finally:
                book.close()
    except Exception:
        return ""                                           # a execução diz o que há de errado com o arquivo
    lines = [line for line in content.splitlines() if line.strip()]
    if width < 2 or all(";" in line or "\t" in line for line in lines):
        return ""
    return f"A planilha tem {width} colunas: cada linha do content leva um valor por coluna, separados por ';'."


def beside(action: str, source: str) -> str:
    """Destino de compactar e extrair quando ninguém disse: ao lado da origem, com o mesmo nome."""
    source = source.rstrip("\\/")
    if action == "zip_files":
        return source + ".zip"
    stem, extension = os.path.splitext(source)
    return stem if extension.lower() == ".zip" else source + " extraido"


def append_rows(path: str, content: str) -> dict:
    name = os.path.basename(path)
    if not os.path.isfile(path) or not path.lower().endswith((".xlsx", ".csv")):
        return _fail(f"Não encontrei a planilha {name}.")
    if os.path.getsize(path) > MAX_TEXT_FILE * 4:
        return _fail(f"{name} é grande demais para eu alterar.")
    rows = [[c.strip() for c in line.split("\t" if "\t" in line else ";")]
            for line in content.splitlines() if line.strip()]
    if not rows or len(rows) > MAX_ROWS:
        return _fail(f"Informe de 1 a {MAX_ROWS} linhas, uma por linha, com as colunas separadas por ';'.")
    target = _next_name(path)
    if not target:
        return _fail(f"Já há versões demais de {name} nessa pasta.")
    note, start = "", 0
    try:
        if path.lower().endswith(".csv"):
            written = _append_csv(path, target, rows)
        else:
            with zipfile.ZipFile(path) as package:
                rich = any(n.startswith(("xl/charts/", "xl/drawings/", "xl/pivotTables/", "xl/media/"))
                           for n in package.namelist())
            written = _append_xlsx(path, target, rows)
            if not isinstance(written, str):
                start, written = written
                note = " Confira gráficos e imagens na cópia: podem não ter vindo ou não incluir as linhas novas." \
                    if rich else ""
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return _fail(f"Não consegui abrir {name}; o arquivo não foi alterado.")
    if isinstance(written, str):
        return _fail(written)
    count = f"{len(rows)} " + ("linha" if len(rows) == 1 else "linhas")
    # O que entrou vai na resposta: um valor trocado pelo modelo aparece na hora, não só ao abrir a planilha
    shown = " | ".join(str(value) for value in written[0])[:120] + ("…" if len(written) > 1 else "")
    return _done(f"Criei {os.path.basename(target)} com {count} a mais ({shown}); o original {name} ficou como "
                 "estava." + note,
                 written=written, start=start, undo=undo_files.trash([target]),
                 artifacts={"folder": os.path.dirname(target), "files": [target]})


# ── mudar o que já está escrito ──────────────────────────────────────────────────────────────

def replace_text(path: str, find: str, replace: str) -> dict:
    """Troca todas as ocorrências de um texto. Palavra inteira: trocar "Ana" não mexe em "banana"."""
    name = os.path.basename(path)
    if not os.path.isfile(path) or not path.lower().endswith((*APPENDABLE, ".json")):
        return _fail(f"Não encontrei o arquivo de texto {name}.")
    if os.path.getsize(path) > MAX_TEXT_FILE:
        return _fail(f"{name} é grande demais para eu alterar.")
    try:
        text = Path(path).read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return _fail(f"{name} não está em UTF-8; não mexi para não estragar os acentos.")
    pattern = (r"\b" if re.match(r"\w", find) else "") + re.escape(find) + (r"\b" if re.search(r"\w$", find) else "")
    changed, count = re.subn(pattern, lambda _: replace, text)
    if not count or changed == text:
        return _fail(f'Não encontrei "{find[:80]}" em {name}; nada foi alterado.')
    undo = undo_files.rewrite(path, changed.encode("utf-8"))
    return _done(f'Troquei "{find[:80]}" por "{replace[:80]}" em {name}: {count} '
                 + ("ocorrência." if count == 1 else "ocorrências."), sha256=hashlib.sha256(changed.encode("utf-8")).hexdigest(), undo=undo)


def write_file(path: str, data: bytes) -> dict:
    """Cria ou regrava um arquivo inteiro. O que havia antes fica guardado para o "desfaz"."""
    name, new = os.path.basename(path), not os.path.lexists(path)
    if _BAD_NAME.search(name) or not new and (not os.path.isfile(path) or _is_link(path)):
        return _fail(f"{name} não é um arquivo que eu possa gravar.")
    if len(data) > MAX_TEXT_FILE * 4:
        return _fail(f"{name} ficaria grande demais.")
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if new:
            with open(path, "xb") as stream:
                stream.write(data)
            undo = undo_files.trash([path])
        else:
            undo = undo_files.rewrite(path, data)
    except OSError as error:
        return _fail(f"Não consegui gravar {name} ({error.strerror or type(error).__name__}).")
    digest = hashlib.sha256(data).hexdigest()
    if _digest(path) != digest:
        return _fail(f"{name} não ficou como deveria no disco.")
    return _done(f"Gravei {name}.", sha256=digest, undo=undo)


def _find_cell(rows: list, row: str, column: str) -> tuple | str:
    """-> (índice da linha, índice da coluna) ou o motivo, com as colunas que existem."""
    from core.tables import _key, column as column_of
    try:
        at = column_of([str(v if v is not None else "").strip() for v in rows[0]] if rows else [], column)
    except ValueError as error:
        return str(error)
    found = [i for i, line in enumerate(rows) if i and any(_key(v) == _key(row) for v in line if v not in (None, ""))]
    if len(found) == 1:
        return found[0], at
    return (f"A tabela não tem uma linha com {row}." if not found
            else f"A tabela tem {len(found)} linhas com {row}; diga qual delas.")


def set_cell(path: str, row: str, column: str, value: str) -> dict:
    """Muda uma célula: a linha que contém `row`, na coluna de nome `column`."""
    name = os.path.basename(path)
    if not os.path.isfile(path) or not path.lower().endswith((".xlsx", ".csv")):
        return _fail(f"Não encontrei a planilha {name}.")
    if os.path.getsize(path) > MAX_TEXT_FILE * 4:
        return _fail(f"{name} é grande demais para eu alterar.")
    try:
        if path.lower().endswith(".csv"):
            opened = _csv_text(path)
            if opened is None:
                return _fail("Não reconheci a codificação do CSV.")
            text, encoding, delimiter, eol = opened
            rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
            place = _find_cell(rows, row, column)
            if isinstance(place, str):
                return _fail(place)
            line = rows[place[0]]
            line += [""] * (place[1] + 1 - len(line))
            before, line[place[1]] = line[place[1]], _safe_cell(value.strip())
            buffer = io.StringIO()
            csv.writer(buffer, delimiter=delimiter, lineterminator=eol).writerows(rows)
            written, data = line[place[1]], buffer.getvalue().encode(encoding)
        else:
            from openpyxl import load_workbook
            with zipfile.ZipFile(path) as package:
                if any(n.startswith(("xl/charts/", "xl/drawings/", "xl/pivotTables/", "xl/media/"))
                       for n in package.namelist()):
                    return _fail(f"{name} tem gráfico ou imagem, que eu perderia ao regravar; mude essa célula no Excel.")
            book = load_workbook(path)
            try:
                sheet = book.active
                place = _find_cell([[c.value for c in line] for line in sheet.iter_rows()], row, column)
                if isinstance(place, str):
                    return _fail(place)
                cell = sheet.cell(place[0] + 1, place[1] + 1)
                before, written = cell.value, _cell(value.strip())
                if isinstance(before, str) and before.startswith("="):
                    return _fail(f"Essa célula de {name} é uma fórmula ({before[:60]}); não troquei por um valor fixo.")
                cell.value = written
                if isinstance(written, str) and written.startswith("="):
                    cell.data_type = "s"
                buffer = io.BytesIO()
                book.save(buffer)
                data = buffer.getvalue()
            finally:
                book.close()
        undo = undo_files.rewrite(path, data)
    except (OSError, ValueError, KeyError, csv.Error, zipfile.BadZipFile):
        return _fail(f"Não consegui alterar {name}; se ele estiver aberto no Excel, feche e peça de novo.")
    return _done(f"Mudei {column} de {row} em {name}: de {before if before not in (None, '') else 'vazio'} para {written}.",
                 place=list(place), written=written, undo=undo)


def sum_table(path: str, column: str, by: str = "", how: str = "") -> dict:
    from core import tables
    try:
        how = tables.how_of(how)
        found = tables.summarize(path, column, by, how)
    except ValueError as error:
        return _fail(str(error))
    return _done(tables.describe(path, found, how))


# ── compactar e descompactar ─────────────────────────────────────────────────────────────────

def zip_files(source: str, destination: str) -> dict:
    if not os.path.exists(source) or _is_link(source):
        return _fail(f"Não encontrei {os.path.basename(source)}.")
    if os.path.lexists(destination) or not destination.lower().endswith(".zip") \
            or not os.path.isdir(os.path.dirname(destination)):
        return _fail("O destino precisa ser um .zip novo numa pasta que existe.")
    folder = os.path.isdir(source)
    if folder and os.path.normcase(os.path.abspath(destination)).startswith(
            os.path.normcase(os.path.abspath(source)) + os.sep):
        return _fail("O .zip não pode ficar dentro da pasta que está sendo compactada.")
    try:
        files = _walk(source) if folder else [source]
    except ValueError as error:
        return _fail(str(error))
    total = sum(os.path.getsize(f) for f in files)
    if not files or total > MAX_BYTES:
        return _fail("Não há arquivos para compactar." if not files else "Passa de 1 GB; compacte em partes.")
    base = os.path.dirname(os.path.abspath(source))
    try:
        with zipfile.ZipFile(destination, "x", zipfile.ZIP_DEFLATED) as package:
            for path in files:
                package.write(path, os.path.relpath(path, base))
    except OSError:
        Path(destination).unlink(missing_ok=True)          # criado agora por esta ação
        return _fail("Não consegui ler todos os arquivos; nenhum .zip foi deixado.")
    return _done(f"Compactei {len(files)} " + ("arquivo" if len(files) == 1 else "arquivos")
                 + f" em {os.path.basename(destination)} ({_size(total)} → {_size(os.path.getsize(destination))}).",
                 count=len(files), undo=undo_files.trash([destination]),
                 artifacts={"folder": os.path.dirname(destination), "files": [destination]})


def _safe_parts(info: zipfile.ZipInfo) -> list | None:
    name = info.filename.replace("\\", "/")
    parts = [p for p in name.split("/") if p]
    if (not parts or name.startswith("/") or info.flag_bits & 1 or stat.S_ISLNK(info.external_attr >> 16)
            or any(p == ".." or _BAD_NAME.search(p) for p in parts)):
        return None
    return parts


def unzip_file(source: str, destination: str) -> dict:
    name = os.path.basename(source)
    if not os.path.isfile(source):
        return _fail(f"Não encontrei {name}.")
    if os.path.lexists(destination) or not os.path.isdir(os.path.dirname(destination)):
        return _fail("O destino precisa ser uma pasta nova dentro de uma pasta que existe.")
    try:
        package = zipfile.ZipFile(source)
    except (OSError, zipfile.BadZipFile):
        return _fail(f"{name} não é um .zip válido.")
    with package:
        infos = package.infolist()
        if len(infos) > MAX_FILES or sum(i.file_size for i in infos) > MAX_BYTES:
            return _fail(f"{name} é grande demais para extrair (mais de {MAX_FILES} itens ou 1 GB).")
        entries = [(info, _safe_parts(info)) for info in infos]
        if any(parts is None for _, parts in entries):
            return _fail(f"{name} tem senha, atalho ou um nome que sairia da pasta; não extraí nada.")
        try:                                               # "baixado da internet" acompanha o que sai do .zip
            with open(source + ":Zone.Identifier", "rb") as stream:
                zone = stream.read(4096)
        except OSError:
            zone = b""
        root, files, folders = Path(destination), [], [Path(destination)]
        try:
            root.mkdir()
            for info, parts in entries:
                target = root.joinpath(*parts)
                folder = target if info.is_dir() else target.parent
                for parent in reversed([folder, *folder.parents]):
                    if root in parent.parents and not parent.is_dir():
                        parent.mkdir()
                        folders.append(parent)
                if info.is_dir():
                    continue
                with package.open(info) as incoming, open(target, "xb") as out:
                    shutil.copyfileobj(incoming, out)
                if zone:
                    with open(str(target) + ":Zone.Identifier", "wb") as stream:
                        stream.write(zone)
                files.append(str(target))
        except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError):
            shutil.rmtree(destination, ignore_errors=True)      # só o que esta ação acabou de criar
            return _fail(f"Não consegui extrair {name}; nada ficou pela metade.")
    undo = [op for path in sorted(folders, key=lambda p: len(p.parts)) for op in undo_files.folder(str(path))]
    return _done(f"Extraí {len(files)} " + ("arquivo" if len(files) == 1 else "arquivos")
                 + f" de {name} para a pasta {root.name}.", undo=undo + undo_files.trash(files),
                 artifacts={"folder": destination, "files": files})


# ── repetidos e organização ──────────────────────────────────────────────────────────────────

def find_duplicates(path: str) -> dict:
    if not os.path.isdir(path):
        return _fail(f"Não encontrei a pasta {path}.")
    try:
        files = _walk(path)
    except ValueError as error:
        return _fail(str(error))
    sizes: dict = {}
    for name in files:
        sizes.setdefault(os.path.getsize(name), []).append(name)
    same = [(size, names) for size, names in sizes.items() if size and len(names) > 1]
    if sum(size * len(names) for size, names in same) > MAX_BYTES * 2:
        return _fail("Há arquivos demais do mesmo tamanho para comparar; escolha uma subpasta.")
    groups = []
    try:
        for size, names in same:
            digests: dict = {}
            for name in names:
                digests.setdefault(_digest(name), []).append(name)
            groups += [(size * (len(copies) - 1), copies) for copies in digests.values() if len(copies) > 1]
    except OSError:
        return _fail("Não consegui ler todos os arquivos (algum pode estar aberto ou só na nuvem).")
    groups.sort(key=lambda g: -g[0])
    if not groups:
        return _done(f"Nenhum arquivo repetido em {os.path.basename(path) or path} ({len(files)} conferidos).",
                     groups=[])
    lines = ["- " + " = ".join(os.path.relpath(c, path) for c in copies) for _, copies in groups[:15]]
    more = f"\n... e mais {len(groups) - 15} grupos." if len(groups) > 15 else ""
    return _done(f"{len(groups)} " + ("grupo" if len(groups) == 1 else "grupos") + " de arquivos idênticos ("
                 + f"{_size(sum(g[0] for g in groups))} repetidos). Não apaguei nada.\n" + "\n".join(lines) + more,
                 groups=[copies for _, copies in groups[:50]])


def organize_folder(path: str) -> dict:
    name = os.path.basename(path.rstrip("\\/")) or path
    if not os.path.isdir(path):
        return _fail(f"Não encontrei a pasta {path}.")
    real = os.path.normcase(os.path.realpath(path))
    system = [os.path.normcase(os.environ.get(v, "")) for v in ("WINDIR", "PROGRAMFILES", "PROGRAMFILES(X86)",
                                                                "APPDATA", "LOCALAPPDATA")]
    if os.path.dirname(real) == real or real == os.path.normcase(os.path.expanduser("~")) \
            or any(s and (real == s or real.startswith(s + os.sep)) for s in system):
        return _fail("Essa é uma pasta do sistema ou a raiz; escolha uma pasta sua.")
    if any(os.path.exists(os.path.join(path, mark)) for mark in _PROJECT_MARKS):
        return _fail(f"{name} parece um projeto de programação; mover arquivos quebraria o projeto.")
    kinds = {suffix: kind for kind, suffixes in CATEGORIES.items() for suffix in suffixes}
    moves, made, counts, kept = [], [], {}, 0
    for entry in sorted(os.listdir(path)):
        source = os.path.join(path, entry)
        if not os.path.isfile(source):
            continue
        kind = kinds.get(os.path.splitext(entry)[1].lower())
        if not kind or entry.startswith((".", "~$")) or _is_link(source):
            kept += 1
            continue
        folder = os.path.join(path, kind)
        target = os.path.join(folder, entry)
        if os.path.lexists(target) or os.path.isfile(folder):
            kept += 1
            continue
        try:
            if not os.path.isdir(folder):
                os.mkdir(folder)
                made += undo_files.folder(folder)
            os.rename(source, target)
        except OSError:                                    # aberto em outro programa: fica onde está
            kept += 1
            continue
        moves.append((source, target))
        counts[kind] = counts.get(kind, 0) + 1
    stayed = f" Deixei {kept} como " + ("estava." if kept == 1 else "estavam.") if kept else ""
    if not moves:
        return _done(f"Não há arquivos soltos para organizar em {name}." + stayed, moves=[], undo=made)
    return _done(f"Organizei {len(moves)} " + ("arquivo" if len(moves) == 1 else "arquivos") + f" em {name}: "
                 + ", ".join(f"{kind} {n}" for kind, n in sorted(counts.items())) + "." + stayed,
                 moves=[list(m) for m in moves],
                 undo=made + [op for source, target in moves for op in undo_files.move(source, target)],
                 artifacts={"folder": path, "files": [t for _, t in moves]})


# ── conferência ──────────────────────────────────────────────────────────────────────────────

def check(action: str, params: dict, result: dict, expand) -> tuple:
    """-> (recurso, método, conferiu, frase). Relê o disco; nunca repete o efeito."""
    files = (result.get("artifacts") or {}).get("files") or []
    if action == "append_text":
        path = expand(params.get("path", ""))
        tail = Path(path).read_bytes()[int(result["start"]):].decode("utf-8").replace("\r\n", "\n")
        ok = tail.strip("\n") == str(params.get("content", "")).replace("\r\n", "\n").strip("\n")
        return path, "appended_tail_equal", ok, "trecho conferido no fim do arquivo" if ok else "trecho divergente"
    if action == "append_rows":
        written = result["written"]
        if files[0].lower().endswith(".csv"):
            text = Path(files[0]).read_bytes()
            text = text.decode("utf-8-sig", errors="replace")
            ok = all(any(cell in text for cell in row if cell) or not any(row) for row in written)
        else:
            from openpyxl import load_workbook
            book = load_workbook(files[0])
            try:
                start = int(result["start"])
                ok = all(book.active.cell(start + i, c).value == (None if v == "" else v)
                         for i, row in enumerate(written) for c, v in enumerate(row, 1))
            finally:
                book.close()
        return files[0], "new_rows_reread", ok, "linhas novas conferidas" if ok else "linhas divergentes"
    if action == "replace_text":
        path = expand(params.get("path", ""))
        ok = _digest(path) == result["sha256"]
        return path, "replaced_text_reread", ok, "texto trocado conferido" if ok else "texto divergente"
    if action == "set_cell":
        path = expand(params.get("path", ""))
        line, at = result["place"]
        if path.lower().endswith(".csv"):
            text, _encoding, delimiter, _eol = _csv_text(path)
            value = list(csv.reader(io.StringIO(text), delimiter=delimiter))[line][at]
        else:
            from openpyxl import load_workbook
            book = load_workbook(path)
            try:
                value = book.active.cell(line + 1, at + 1).value
            finally:
                book.close()
        return path, "cell_reread", value == result["written"], \
            "célula conferida" if value == result["written"] else "célula divergente"
    if action == "sum_table":
        path = expand(params.get("path", ""))
        again = sum_table(path, str(params.get("column", "")), str(params.get("by") or ""), str(params.get("how") or ""))
        ok = again.get("success") is True and again["result"] == result["result"]
        return path, "table_recalculated", ok, "conta refeita" if ok else "a tabela mudou"
    if action == "zip_files":
        with zipfile.ZipFile(files[0]) as package:
            ok = package.testzip() is None and len(package.namelist()) == result["count"]
        return files[0], "zip_crc_and_count", ok, "zip íntegro" if ok else "zip divergente"
    if action == "unzip_file":
        with zipfile.ZipFile(expand(params.get("source", ""))) as package:
            sizes = sorted(i.file_size for i in package.infolist() if not i.is_dir())
        ok = sorted(os.path.getsize(f) for f in files) == sizes
        return expand(params.get("destination", "")), "extracted_sizes_equal", ok, \
            "arquivos extraídos conferidos" if ok else "extração divergente"
    if action == "find_duplicates":
        ok = all(len({_digest(p) for p in group}) == 1 for group in result["groups"][:5])
        return expand(params.get("path", "")), "duplicate_hashes_rechecked", ok, \
            "comparação conferida" if ok else "arquivos mudaram"
    ok = all(os.path.isfile(target) and not os.path.lexists(source) for source, target in result["moves"])
    return expand(params.get("path", "")), "moves_observed", ok, "arquivos no lugar" if ok else "organização divergente"
