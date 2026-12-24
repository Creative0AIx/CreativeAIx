"""Programas instalados neste PC, como o menu Iniciar os conhece (Get-StartApps): programas e apps da Loja.

Serve para entender "abra o X" quando X é um programa (antes "GitHub Desktop" virava a pasta Área de Trabalho) e
para abrir pelo identificador do próprio Windows, sem digitar na busca do Iniciar. Só abre o que está nesta lista:
o texto da pessoa nunca vira comando."""
from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import time
import unicodedata
from typing import Callable, Optional

TTL_S = 600
MISS_RELOAD_S = 30          # não achou: relê uma vez se a lista já tem esta idade (programa recém-instalado)
_GENERIC = {"navegador", "microsoft", "google", "app", "aplicativo", "desktop", "for", "windows", "the"}
_SKIP_ID = re.compile(r"\.(?:url|chm|txt|pdf|html?|md|rtf)$", re.I)
_SKIP_NAME = re.compile(r"\b(?:desinstal\w*|uninstall\w*|documentation|documentacao|readme|leia me|release notes)\b")
_LEADING = re.compile(r"^(?:(?:o|a|os|as|um|uma|meu|meus|minha|minhas|esse|este|essa|esta|app|apps|aplicativo"
                      r"|programa|do|de|da|chamado|chamada)\s+)+")
_TRAILING = re.compile(r"\s+(?:pra mim|para mim|por favor|agora|ai|aqui|no computador|no pc)$")


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFKD", (text or "").casefold())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9+#]+", " ", t).split())


def spoken_name(text: str) -> str:
    """O nome do programa dentro do jeito de pedir: "meu app do GitHub Desktop, por favor" -> "github desktop"."""
    t = _LEADING.sub("", normalize(text))
    previous = None
    while previous != t:
        previous, t = t, _TRAILING.sub("", t)
    return t


def _distinctive(name: str) -> str:
    words = normalize(name).split()
    return " ".join(w for w in words if w not in _GENERIC) or " ".join(words)


def _load_from_windows() -> list:
    if os.name != "nt":
        return []
    from core.runtime_paths import person_popen
    command = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
               "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-StartApps | ConvertTo-Json -Compress"]
    done = subprocess.run(command, capture_output=True, timeout=25, creationflags=0x08000000, **person_popen())
    data = json.loads(done.stdout.decode("utf-8-sig", errors="replace").strip() or "[]")
    if isinstance(data, dict):
        data = [data]
    return [(str(item.get("Name") or ""), str(item.get("AppID") or "")) for item in data if isinstance(item, dict)]


class Catalog:
    def __init__(self, loader: Optional[Callable[[], list]] = None):
        self._loader = loader or _load_from_windows
        self._lock = threading.Lock()
        self._apps: Optional[list] = None       # None: nunca conseguiu ler a lista
        self._at = 0.0

    def apps(self, max_age: float = TTL_S) -> Optional[list]:
        """[(nome, id)] ou None quando o Windows não entregou a lista."""
        with self._lock:
            if self._apps is None or time.monotonic() - self._at > max_age:
                try:
                    found = [(name.strip(), app_id.strip()) for name, app_id in self._loader()
                             if name.strip() and app_id.strip() and not _SKIP_ID.search(app_id.strip())
                             and not _SKIP_NAME.search(normalize(name))]
                except Exception:
                    found = []
                if found:
                    self._apps, self._at = found, time.monotonic()
            return self._apps

    def find(self, query: str) -> list:
        """Programas que o pedido nomeia: nome igual; senão sem espaços ou sem a palavra genérica
        ("opera" -> "Navegador Opera", "github" -> "GitHub Desktop"). Mais de um: quem chama pergunta."""
        wanted = spoken_name(query)
        if len(wanted) < 2:
            return []
        found = self._match(self.apps(), wanted)
        if not found:
            found = self._match(self.apps(MISS_RELOAD_S), wanted)
        return found

    @staticmethod
    def _match(apps: Optional[list], wanted: str) -> list:
        if not apps:
            return []
        hits = [a for a in apps if normalize(a[0]) == wanted]
        if not hits:
            compact = wanted.replace(" ", "")
            hits = [a for a in apps if normalize(a[0]).replace(" ", "") == compact or _distinctive(a[0]) == wanted]
        unique = {}
        for name, app_id in hits:
            unique.setdefault(normalize(name), (name, app_id))
        return list(unique.values())

    def by_id(self, app_id: str) -> Optional[tuple]:
        return next((a for a in (self.apps() or []) if a[1] == app_id), None)


_catalog = Catalog()


def catalog() -> Catalog:
    return _catalog


def warm() -> None:
    """Lê a lista em segundo plano, para o primeiro "abra o X" não esperar o PowerShell."""
    threading.Thread(target=_catalog.apps, daemon=True, name="installed-apps").start()


def launch(app_id: str, *, source: Optional[Catalog] = None) -> bool:
    """Abre pelo identificador do menu Iniciar. Recusa o que não está na lista."""
    entry = (source or _catalog).by_id(app_id)
    if not entry:
        return False
    from core.runtime_paths import person_popen
    subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + entry[1]], **person_popen())
    return True
