"""O navegador da pessoa: o que ela escolheu na conversa ("abra meu Opera") ou o padrão do Windows.

Abrir um site para a pessoa ver é no navegador dela, no perfil dela. O navegador isolado da automação (sem
login) fica para ler e pesquisar. Um navegador pedido nunca é trocado por outro sem dizer, e nada do perfil
(cookies, senhas) é copiado: só se entrega o endereço ao programa.
"""
from __future__ import annotations

import os
import re
import shutil
import time
import unicodedata

BROWSERS = {
    "opera": ("Opera", "opera.exe", r"opera(?: gx)?"),
    "chrome": ("Google Chrome", "chrome.exe", r"(?:google )?chrome"),
    "edge": ("Microsoft Edge", "msedge.exe", r"(?:microsoft )?edge"),
    "brave": ("Brave", "brave.exe", r"brave"),
    "firefox": ("Firefox", "firefox.exe", r"(?:mozilla )?firefox"),
    "vivaldi": ("Vivaldi", "vivaldi.exe", r"vivaldi"),
}
_SAID = "|".join(said for _, _, said in BROWSERS.values())
# "[no Opera, que já está aberto,] abra [o site do] X [no meu navegador Opera]"
_OPEN_SITE = re.compile(
    rf"(?:por favor,? )?(?:(?:no|na) (?:meu )?(?:navegador )?(?P<b1>{_SAID})(?:,[^,]{{0,40}})?, )?"
    r"(?:abr[ae]|abrir|abre|entr[ae]|entrar|acess[ae]r?|vai|va|ir)"
    r"(?: (?:no|na|o|a|ao|em|para o|pra))?(?: (?:o )?site(?: (?:do|da|de))?)?(?: (?:o|a|meu|minha))?"
    r" (?P<site>[\w .()\-/:?=&%]{1,80}?)"
    rf"(?: (?:no|na|pelo|com o) (?:meu )?(?:navegador )?(?P<b2>{_SAID}))?"
    r"(?:,? que (?:ja )?esta aberto)?(?: (?:por favor|pra mim|para mim))?")


def _plain(text: str) -> str:
    """Minúsculas e sem acentos, mas com a pontuação: vírgula, ponto e parênteses dizem onde o pedido se divide."""
    value = unicodedata.normalize("NFKD", str(text or "").casefold())
    return " ".join("".join(c for c in value if not unicodedata.combining(c)).split())


def name_of(key: str) -> str:
    return BROWSERS[key][0] if key in BROWSERS else "navegador padrão"


def key_of(text: str) -> str:
    """'Microsoft Edge', 'opera gx', 'C:\\...\\chrome.exe' -> chave do navegador; '' se não for um."""
    value = str(text or "").strip().casefold()
    base = os.path.basename(value)
    for key, (name, exe, said) in BROWSERS.items():
        if base == exe or value == name.casefold() or re.fullmatch(said, value):
            return key
    return ""


def window_exe(hwnd) -> str:
    try:
        import psutil
        import win32process
        return psutil.Process(win32process.GetWindowThreadProcessId(hwnd)[1]).exe()
    except Exception:
        return ""


def _registered(exe_name: str) -> str:
    try:
        import winreg
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(hive, rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{exe_name}") as entry:
                    return str(winreg.QueryValue(entry, None)).strip('"')
            except OSError:
                continue
    except ImportError:
        pass
    return ""


def find(key: str) -> str:
    """Executável do navegador pedido: o que está rodando agora; senão o instalado. '' se não houver."""
    if key not in BROWSERS:
        return ""
    exe_name = BROWSERS[key][1]
    try:
        import psutil
        for process in psutil.process_iter(["name", "exe"]):
            if (process.info.get("name") or "").casefold() == exe_name and process.info.get("exe"):
                return process.info["exe"]
    except Exception:
        pass
    for candidate in (_registered(exe_name), shutil.which(exe_name) or ""):
        if candidate and os.path.isfile(candidate) and os.path.basename(candidate).casefold() == exe_name:
            return candidate
    return ""


def _windows(exe: str) -> list:
    """Janelas visíveis do executável, a da frente primeiro."""
    import pygetwindow as gw
    wanted = os.path.normcase(exe)
    front = getattr(gw.getActiveWindow(), "_hWnd", None)
    found = [w._hWnd for w in gw.getAllWindows()
             if w.visible and w.title and os.path.normcase(window_exe(w._hWnd)) == wanted]
    return sorted(found, key=lambda hwnd: hwnd != front)


def window_of(key: str):
    """Janela aberta do navegador escolhido (a da frente primeiro), ou None."""
    try:
        exe = find(key)
        return (_windows(exe) or [None])[0] if exe else None
    except Exception:
        return None


def shows(url: str, exe: str) -> bool:
    """A aba ativa de uma janela desse navegador mostra o endereço pedido?"""
    try:
        from core import browser_uia as B
        from core.observer import _opened_page
        for hwnd in _windows(exe)[:3]:
            window = B.window_from_handle(hwnd)
            current = B.current_url(window) if window is not None else ""
            if current and _opened_page(url, current):
                return True
    except Exception:
        return False
    return False


def wait_for_page(url: str, exe: str, should_stop=None, seconds: float = 8.0) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if shows(url, exe):
            return True
        if callable(should_stop) and should_stop():
            break
        time.sleep(0.4)
    return False


def site_url(spoken: str) -> str:
    """'youtube', 'x (twitter)', 'github.com/x' -> endereço. '' quando não dá para saber com certeza."""
    from agents.web_agent import SITES
    from core.lexicon import get_lexicon
    typed = str(spoken or "").strip(" .!?")
    if re.fullmatch(r"(?:https?://)?(?:www\.)?[\w\-]+(?:\.[\w\-]+)+(?:/\S*)?", typed, re.I):
        return typed if typed.casefold().startswith("http") else "https://" + typed
    text = _plain(spoken).strip(" .!?")
    known = {**SITES, "youtube": "https://www.youtube.com", "google": "https://www.google.com", "x": "https://x.com"}
    urls = set()
    for name in filter(None, (part.strip() for part in re.split(r"[()]", text))):
        url = known.get(name, "")
        if not url:
            try:
                lexicon = get_lexicon()
                entry = lexicon.app_entry(name) if lexicon.is_app_name(name) else None
                if entry and len(entry.extra) > 2 and entry.extra[1].strip() == "web":
                    url = entry.extra[2].strip()
            except Exception:
                url = ""
        if re.fullmatch(r"https?://\S+", url):
            urls.add(url)
    return urls.pop() if len(urls) == 1 else ""


def site_name(url: str) -> str:
    """Nome de um site conhecido pela página inicial ("https://mail.google.com" -> "Gmail"); '' para o resto. O
    endereço lido em voz alta não é jeito de falar, e o microfone o devolvia como se fosse um pedido."""
    from agents.web_agent import SITES
    plain = str(url or "").rstrip("/")
    name = next((name for name, known in SITES.items() if known.rstrip("/") == plain), "")
    return {"github": "GitHub", "youtube": "YouTube", "linkedin": "LinkedIn"}.get(name, name.title())


def open_site_request(said: str) -> dict | None:
    """Pedido que é só abrir um site: {"url", "browser"}; browser '' quando nenhum foi citado."""
    match = _OPEN_SITE.fullmatch(_plain(said).strip(" .!?"))
    if not match:
        return None
    written = re.search(re.escape(match["site"]), str(said), re.I)
    url = site_url(written[0] if written else match["site"])          # o caminho de um link diferencia maiúsculas
    if not url:
        return None
    return {"url": url, "browser": key_of(match["b1"] or match["b2"] or "")}


_NAMED = re.compile(rf"\b(?:no|na|pelo|com o|meu|o|navegador) (?P<b>{_SAID})\b")


def named_in(said: str) -> str:
    """Navegador citado no pedido ('pesquise X no meu Chrome'); '' se nenhum ou mais de um."""
    keys = {key_of(match["b"]) for match in _NAMED.finditer(_plain(said))}
    return keys.pop() if len(keys) == 1 else ""
