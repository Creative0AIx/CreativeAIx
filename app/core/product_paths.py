"""Pastas do Creative AIx na máquina da pessoa e migração do nome antigo (AI Farm Agent).

Documentos\\Creative AIx       Cérebro pessoal e projetos criados pelo app
%LOCALAPPDATA%\\Creative AIx   modelos locais (ex.: upscale)

A migração é explícita (`migrate_legacy_folders`, chamada pela instância principal do app ao iniciar), nunca
preguiçosa: testes, gate e scripts só LEEM. Ela renomeia a pasta antiga inteira no mesmo volume, o que não copia nem
apaga nada e pode ser desfeito renomeando de volta. Pasta em uso (Obsidian, OneDrive, antivírus) não é forçada:
o app segue lendo a antiga e tenta de novo no próximo início. Link ou junção nunca é renomeado.
"""
from __future__ import annotations

import os
from pathlib import Path

PRODUCT = "Creative AIx"
LEGACY = "AI Farm Agent"


def _documents() -> Path:
    try:
        from core.paths import known_folder
        return Path(known_folder("Documents"))
    except Exception:
        return Path.home() / "Documents"


def _local() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or str(Path.home()))


def _home(base: Path) -> Path:
    """Pasta nova se existe; senão a antiga, enquanto ela não for migrada; senão a nova (instalação nova)."""
    new, old = base / PRODUCT, base / LEGACY
    if os.path.lexists(new) or not os.path.lexists(old):
        return new
    return old


def documents_home() -> Path:
    return _home(_documents())


def local_home() -> Path:
    return _home(_local())


def _migrate(base: Path) -> dict:
    new, old = base / PRODUCT, base / LEGACY
    if not os.path.lexists(old):
        return {"base": str(base), "state": "nothing"}
    if os.path.lexists(new):
        # As duas existem: nada é mesclado nem sobrescrito; o app usa a nova e a antiga fica para a pessoa
        return {"base": str(base), "state": "both_exist", "legacy": str(old)}
    from core.resumable_reads import _plain_source
    if not old.is_dir() or not _plain_source(old):
        return {"base": str(base), "state": "refused_link_or_file", "legacy": str(old)}
    try:
        os.rename(old, new)
    except OSError as error:
        return {"base": str(base), "state": "in_use", "legacy": str(old), "error": type(error).__name__}
    return {"base": str(base), "state": "migrated", "from": str(old), "to": str(new)}


def migrate_legacy_folders() -> list[dict]:
    """Renomeia Documentos\\AI Farm Agent e %LOCALAPPDATA%\\AI Farm Agent para Creative AIx. Idempotente.

    Testes, gate e capturas que iniciam o app real definem CREATIVE_AIX_NO_LEGACY_MIGRATION=1: iniciar o app
    num teste não pode renomear pastas da pessoa.
    """
    if os.environ.get("CREATIVE_AIX_NO_LEGACY_MIGRATION") == "1":
        return [{"base": str(base), "state": "disabled"} for base in (_documents(), _local())]
    return [_migrate(base) for base in (_documents(), _local())]
