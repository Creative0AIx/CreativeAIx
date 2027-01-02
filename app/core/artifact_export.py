"""Entrega de documento no destino pedido (G7): "salve o PDF na área de trabalho", "grave em "C:\\...\\Relatórios"".

O documento nasce sempre no armazenamento gerenciado (core/document_artifact.py, com recibo SHA-256). A cópia para o
destino pedido é um efeito separado, decidido em código:
  - destino só vem do PEDIDO da pessoa: caminho absoluto entre aspas depois de salvar/gravar/exportar, ou uma pasta
    conhecida dita em linguagem natural (área de trabalho, documentos, downloads...). Nunca de texto lido;
  - pasta precisa existir, ser local (sem caminho de rede), sem link/junção no caminho e fora das pastas do sistema;
  - criação exclusiva: nunca sobrescreve; se o nome existe, usa "nome (2).pdf" até um teto;
  - pós-condição: o arquivo no destino é relido e precisa ter o mesmo tamanho e SHA-256 do recibo. Se não tiver,
    o arquivo que esta função criou é apagado e a entrega fica sem comprovação.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re

from core.paths import _ALIASES, _norm, is_network_path, known_folder, unquoted_path

MAX_SUFFIX = 20
# Até 60 caracteres da mesma frase: o ponto de "compras.pdf" não termina a frase
_SAME = r"(?:[^.;\n\"]|\.(?=\w)){0,60}?"
_VERB = r"(?:salv|grav|export|coloc|guard|deix|entreg|mand)\w*"
# "crie a planilha na pasta Documentos": verbo de criação só vale com "pasta", caminho absoluto ou área de trabalho
# ("crie um relatório em documentos fiscais" não é destino). Antes a planilha ficava só nos arquivos gerados (/claude).
_CREATE = r"(?:cri|ger|fa[cç]|faz|mont|produz|elabor)\w*"
_INTERNAL = ("appdata",)        # pastas internas de apps (inclui Inicializar/Startup)
_SYSTEM = ("windows", "program files", "program files (x86)", "programdata", "$recycle.bin", "system volume information")


class ExportRefused(ValueError):
    """Destino recusado antes de qualquer gravação."""


def requested_destination(task: str, quoted: str = "") -> str:
    """Pasta pedida pela pessoa. `quoted` é o caminho absoluto já extraído pelo contrato (core/goal.py).
    "Cria um Word em C:\\x\\ata.docx": a pasta é C:\\x, e o nome sai de `requested_name`."""
    path = _requested_path(task, quoted)
    return str(Path(path).parent) if _names_document(path) else path


def requested_name(task: str, quoted: str = "") -> str:
    """Nome que a pessoa deu ao documento ("ata.docx"); "" quando ela só disse a pasta."""
    path = _requested_path(task, quoted)
    return Path(path).name if _names_document(path) else ""


def _names_document(path: str) -> bool:
    from core.document_artifact import DOCUMENT_FORMATS
    return bool(path) and Path(path).suffix.lower().lstrip(".") in {*DOCUMENT_FORMATS, "xlsx"} and not os.path.isdir(path)


def _requested_path(task: str, quoted: str) -> str:
    if quoted:
        return str(Path(quoted))
    # Caminho absoluto sem aspas logo depois do verbo ("salve em C:\Relatorios\2026"), com o nome inteiro mesmo com
    # espaços: "…\site teste claude" cortado no primeiro espaço gravava o projeto na pasta vizinha "site" (01/01/2027)
    bare = re.search(rf"\b(?:{_VERB}|{_CREATE})\b{_SAME}\b(?:na|no|em|para|pra|pro)\s+(?:a\s+)?(?:pasta\s+)?"
                     r"([A-Za-z]:[\\/](?:(?![A-Za-z]:[\\/])[^\"'<>|;,?*\n])*)", task or "", re.I)
    if bare:
        return str(Path(unquoted_path(bare[1])))
    text = _norm(task or "")
    for alias in sorted(_ALIASES, key=len, reverse=True):
        # "salve na área de trabalho", "e grava em documentos", "exporta pra pasta downloads"
        if re.search(rf"\b{_VERB}\b[^.;\n]{{0,60}}?\b(?:na|no|em|para|pra|pro|dentro de)\s+(?:a\s+|o\s+|minha\s+|meu\s+|"
                     rf"meus\s+|minhas\s+)?(?:pasta\s+(?:de\s+|da\s+|do\s+)?)?{re.escape(alias)}\b", text):
            return known_folder(_ALIASES[alias])
        if re.search(rf"\b{_CREATE}\b[^.;\n]{{0,60}}?\b(?:na|no|em|dentro\s+da)\s+(?:minha\s+|meu\s+)?"
                     rf"(?:pasta\s+(?:de\s+|da\s+|do\s+)?{re.escape(alias)}|{re.escape(alias)}(?=\s*$|\s*[.,;]))\b"
                     if alias not in ("area de trabalho", "desktop") else
                     rf"\b{_CREATE}\b[^.;\n]{{0,60}}?\b(?:na|no|em)\s+(?:minha\s+)?{re.escape(alias)}\b", text):
            return known_folder(_ALIASES[alias])
    return _new_document(task or "")


def _new_document(task: str) -> str:
    """"Cria C:\\x\\agenda.xlsx com as colunas...": o caminho que não existe e é a única menção ao formato é o que criar.
    Com o formato dito também fora dele ("leia C:\\x\\falta.docx e crie um Word"), pode ser uma origem que falta."""
    from core.document_artifact import requested_formats
    for match in re.finditer(r"(?<![\w\"])[A-Za-z]:[\\/][^\s\"'<>|;,?*]+", task):
        path = Path(match[0].rstrip("."))
        if (_names_document(str(path)) and not path.exists() and path.parent.is_dir()
                and path.suffix.lower().lstrip(".") not in requested_formats(task[:match.start()] + task[match.end():])):
            return str(path)
    return ""


def check_destination(folder: str) -> Path:
    if not folder or is_network_path(folder):
        raise ExportRefused("Destino de rede ou vazio recusado.")
    path = Path(os.path.expandvars(os.path.expanduser(folder)))
    if not path.is_absolute():
        raise ExportRefused("Destino precisa ser um caminho absoluto.")
    from core.resumable_reads import _plain_source
    if not _plain_source(path):
        raise ExportRefused("Destino com link ou redirecionamento no caminho.")
    if not path.is_dir():
        raise ExportRefused("A pasta de destino não existe.")
    parts = [part.lower() for part in path.parts[1:]]
    if parts and parts[0] in _SYSTEM:
        raise ExportRefused("Pasta do sistema não recebe documentos.")
    if any(part in _INTERNAL for part in parts):
        raise ExportRefused("Pasta interna de aplicativos não recebe documentos.")
    return path


def _digest(path: Path) -> tuple[int, str]:
    digest, size = hashlib.sha256(), 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


def export(source: str, folder: str, record: dict, *, name: str = "", should_stop=lambda: False,
           on_allocate=lambda proof: None) -> dict:
    """Copia o artefato gerenciado para a pasta pedida. -> prova da entrega (caminho, tamanho, sha256)."""
    target_dir = check_destination(folder)
    from core.verification import file_identity
    directory_identity = file_identity(str(target_dir))[:4]
    source = Path(source)
    source_identity = file_identity(str(source))
    size, digest = _digest(source)
    if size != record.get("size") or digest != record.get("sha256"):
        raise ExportRefused("O artefato gerenciado não confere com o recibo; nada foi copiado.")
    stem, suffix = Path(name).stem if name else source.stem, source.suffix
    for attempt in range(1, MAX_SUFFIX + 1):
        name = f"{stem}{suffix}" if attempt == 1 else f"{stem} ({attempt}){suffix}"
        target = target_dir / name
        if should_stop():
            raise ExportRefused("Entrega cancelada antes da gravação.")
        try:
            if (check_destination(folder) != target_dir
                    or file_identity(str(target_dir))[:4] != directory_identity):
                raise ExportRefused('A pasta de destino mudou antes da publicação.')
            stream = target.open("xb")                  # criação exclusiva: nunca sobrescreve
        except FileExistsError:
            continue
        allocated = os.fstat(stream.fileno())
        identity = [allocated.st_dev, allocated.st_ino, allocated.st_mode]
        proof = {'path': str(target), 'size': size, 'sha256': digest, 'artifact_id': record.get('artifact_id'),
                 'file_identity': identity, 'directory_identity': list(directory_identity),
                 'method': 'exclusive_create_sha256'}
        try:
            # Prova da criação exclusiva, durável ANTES de escrever conteúdo no alvo.
            on_allocate(proof)
            with stream, source.open("rb") as origin:
                info = os.fstat(origin.fileno())
                if (source_identity is None or (info.st_dev, info.st_ino) != source_identity[1:3]
                        or file_identity(str(source)) != source_identity):
                    raise ExportRefused('A origem mudou antes da cópia.')
                for chunk in iter(lambda: origin.read(1 << 20), b""):
                    stream.write(chunk)
                stream.flush()
                os.fsync(stream.fileno())
            copied = _digest(target)
            after = file_identity(str(target))
            if (after is None or list(after[1:4]) != identity
                    or file_identity(str(source)) != source_identity
                    or file_identity(str(target_dir))[:4] != directory_identity
                    or check_destination(folder) != target_dir):
                raise ExportRefused('Identidade da publicação mudou durante a cópia.')
        except BaseException:
            stream.close()
            current = file_identity(str(target))
            if current and list(current[1:4]) == identity:
                target.unlink(missing_ok=True)
            raise
        if copied != (size, digest):
            target.unlink(missing_ok=True)
            raise ExportRefused("A cópia no destino não confere com o recibo; foi removida.")
        return proof
    raise ExportRefused(f"Já existem {MAX_SUFFIX} arquivos com esse nome no destino.")


def deliver(run, artifacts: dict, *, ledger, task_id: str, should_stop=lambda: False, root=None) -> list[dict]:
    """Entrega no destino do contrato cada documento do formato pedido. Intenção durável antes da cópia."""
    from core.document_artifact import resolve_artifact
    from core.document_artifact import formats_of
    folder = run.contract.destination
    expected = tuple("." + fmt for fmt in formats_of(run.contract.expected))
    check_destination(folder)                           # recusa antes de qualquer intenção gravada
    from core.inventory_plan import parse as inventory_request, review
    inventory = inventory_request(getattr(run.contract, "original", ""))
    documents = (artifacts or {}).get("documents") or []
    if inventory and (len(documents) != 1 or Path(folder) != inventory.root):
        raise ExportRefused("Destino ou quantidade de artefatos divergente.")
    proofs = []
    from core.goal import quoted_roles
    original = getattr(run.contract, "original", "")
    asked = requested_name(original, quoted_roles(original)[1])
    for record in documents:
        if not isinstance(record, dict) or not str(record.get("name", "")).lower().endswith(expected):
            continue
        source = resolve_artifact(str(record.get("artifact_id", "")), str(record.get("session", "")), root=root)
        if inventory:
            if _digest(Path(source)) != (record.get("size"), record.get("sha256")):
                raise ExportRefused("Artefato alterado antes da conferência.")
            file_ok, data_ok = review(inventory, source, should_stop)
            ledger.note(task_id, "inventory_review", files=file_ok, workbook=data_ok, count=len(inventory.names))
            if not file_ok or not data_ok or should_stop():
                raise ExportRefused("Itens ou conteúdo do inventário não comprovados.")
        previous = [event for event in ledger.events(task_id) if event.get('type') == 'note'
                    and event.get('kind') == 'artifact_exported' and event.get('artifact_id') == record.get('artifact_id')]
        if previous:
            saved = previous[-1]
            target = Path(saved.get('path', ''))
            if (target.parent != Path(folder) or not target.is_file()
                    or _digest(target) != (record.get('size'), record.get('sha256'))):
                raise ExportRefused('Entrega anterior mudou; reconciliação necessária antes de nova cópia.')
            proofs.append({key: saved[key] for key in ('path', 'size', 'sha256', 'artifact_id', 'method')})
            continue
        prior = reconcile(ledger, task_id, folder, record)
        if prior is not None:                           # entrega anterior interrompida já está no destino
            ledger.note(task_id, "artifact_exported", required=bool(inventory), **prior)
            proofs.append(prior)
            continue
        ledger.effect(task_id, "export-" + record["artifact_id"], "intent", agent="CODE", action="export_artifact",
                      kind="write", session_id=record["session"], policy="destino pedido; criação exclusiva")
        def allocated(proof):
            ledger._write(task_id, {'type': 'note', 'kind': 'artifact_export_allocated', **proof}, required=True)
        named = Path(asked).suffix.lower() == Path(source).suffix.lower()
        proof = export(str(source), folder, record, name=asked if named else "", should_stop=should_stop,
                       on_allocate=allocated)
        ledger.note(task_id, "artifact_exported", required=bool(inventory), **proof)
        proofs.append(proof)
    if inventory and len(proofs) == 1:
        run.inventory_receipt = (run.task_id, proofs[0]["sha256"])
    return proofs


def reconcile(ledger, task_id: str, folder: str, record: dict):
    """Reconcilia somente o arquivo criado exclusivamente por esta operação, com identidade persistida."""
    action = "export-" + str(record.get("artifact_id", ""))
    events = ledger.events(task_id)
    intended = any(e.get("type") == "effect" and e.get("action_id") == action and e.get("phase") == "intent"
                   for e in events)
    noted = any(e.get("type") == "note" and e.get("kind") == "artifact_exported"
                and e.get("artifact_id") == record.get("artifact_id") for e in events)
    if not intended or noted:
        return None
    from core.verification import file_identity
    allocations = [e for e in events if e.get('type') == 'note' and e.get('kind') == 'artifact_export_allocated'
                   and e.get('artifact_id') == record.get('artifact_id')]
    if len(allocations) != 1:
        raise ExportRefused('Exportação incerta sem recibo único de criação; revisão supervisionada necessária.')
    allocation = allocations[0]
    target_dir = check_destination(folder)
    path = Path(allocation.get('path', ''))
    identity = file_identity(str(path))
    if (path.parent != target_dir or identity is None
            or list(identity[1:4]) != allocation.get('file_identity')
            or list(file_identity(str(target_dir))[:4]) != allocation.get('directory_identity')
            or _digest(path) != (record.get('size'), record.get('sha256'))
            or file_identity(str(path)) != identity):
        raise ExportRefused('Exportação incerta sem identidade e conteúdo íntegros; nenhuma cópia repetida.')
    return {**{k: allocation[k] for k in ('path', 'size', 'sha256', 'artifact_id', 'file_identity', 'directory_identity')},
            'method': 'reconciled_after_crash'}


def made_in_place(run) -> list[dict]:
    """O laço grava direto na pasta pedida: o comprovante é o arquivo que a conferência dele acabou de reler no disco."""
    from core.document_artifact import formats_of
    from core.goal import quoted_roles
    original = getattr(run.contract, "original", "")
    asked, proofs = requested_name(original, quoted_roles(original)[1]).casefold(), []
    for row in run.evidence:
        if row.get("action") != "work_task" or row.get("success") is not True \
                or (row.get("independent_check") or {}).get("ok") is not True:
            continue
        for name in (row.get("artifacts") or {}).get("files") or []:
            path = Path(name)
            if (path.suffix.lower().lstrip(".") in formats_of(run.contract.expected) and path.is_file()
                    and os.path.normcase(path.resolve().parent) == os.path.normcase(Path(run.contract.destination).resolve())
                    and asked in ("", path.name.casefold())):
                size, digest = _digest(path)
                proofs.append({"path": str(path), "size": size, "sha256": digest, "method": "work_task"})
    return proofs


def proven(run) -> bool:
    """O destino pedido recebeu um arquivo de CADA formato pedido, e ele ainda é o mesmo que foi conferido."""
    from core.document_artifact import formats_of
    wanted = formats_of(run.contract.expected)
    delivered = set()
    for proof in getattr(run, "exported", None) or []:
        path = Path(proof.get("path", ""))
        suffix = path.suffix.lower().lstrip(".")
        if suffix in wanted and path.is_file():
            try:
                if _digest(path) == (proof.get("size"), proof.get("sha256")):
                    delivered.add(suffix)
            except OSError:
                continue
    return bool(wanted) and delivered == set(wanted)
