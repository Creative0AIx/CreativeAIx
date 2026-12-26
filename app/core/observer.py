"""
Observer — depois de cada etapa, anota na sessao o que ficou aberto.

E isso que permite o proximo pedido dizer "esse segundo video" ou
"aquela musica de baixo": a sessao guarda a aba/janela/projeto e os
itens que estavam visiveis. Falhar aqui nunca derruba a execucao.
"""

from __future__ import annotations

import os
from typing import Optional
from urllib.parse import parse_qsl, urlsplit

from core.session import Session

OUR_TITLES = ("creative aix",)


def _visible_items(snap, limit: int = 25) -> list[str]:
    """Itens da area principal, numerados na ordem de leitura (sem anuncios)."""
    items, n = [], 0
    for e in snap.elements:
        if e.region != "principal" or e.ad or not e.name:
            continue
        if e.role not in ("link", "botao", "item", "linha", "aba"):
            continue
        n += 1
        items.append(f"{n}. {e.role} \"{e.name[:80]}\"")
        if n >= limit:
            break
    return items


def _opened_page(asked: str, shown: str) -> bool:
    """A aba mostrada é a que o pedido abriu? Tolera o que os sites fazem ao abrir: www, http para https,
    parâmetros acrescentados e, quando se pediu só a página inicial, o caminho de entrada (/browse, /mail)."""
    try:
        a, b = urlsplit(asked), urlsplit(shown)
    except ValueError:
        return False
    if a.scheme != b.scheme and (a.scheme, b.scheme) != ("http", "https"):
        return False
    if a.netloc.lower().removeprefix("www.") != b.netloc.lower().removeprefix("www."):
        return False
    home = not a.path.rstrip("/") and not a.query
    if not home and a.path.rstrip("/") != b.path.rstrip("/"):
        return False
    return set(parse_qsl(a.query, keep_blank_values=True)) <= set(parse_qsl(b.query, keep_blank_values=True))


def observe_web(session: Session, expect_url: str = "") -> bool:
    """Anota a aba em foco. Com expect_url, so anota se for a pagina que o
    pedido abriu: nunca adotar uma aba do usuario (outro navegador em primeiro plano)."""
    from core import browser_uia as B
    win = B.browser_window()
    if win is None:
        return False
    snap = B.snapshot(win)
    if snap is None or not snap.url or snap.url.startswith(("about:", "edge://", "chrome://")):
        return False
    if expect_url and not _opened_page(expect_url, snap.url):
        return False
    session.remember_web(win.handle, snap.url, snap.title, _visible_items(snap))
    return True


# Titulo esperado da janela por app (para nao adotar a janela errada)
APP_TITLES = {
    "notepad": ("bloco de notas", "notepad"), "bloco de notas": ("bloco de notas", "notepad"),
    "calculadora": ("calculadora", "calculator"), "word": ("word",), "excel": ("excel",),
    "vscode": ("visual studio code",), "paint": ("paint",), "explorer": ("explorador", "explorer"),
    "configuracoes": ("configura", "settings"), "powerpoint": ("powerpoint",),
    "obsidian": ("obsidian",), "terminal": ("prompt", "terminal", "powershell"),
    "spotify": ("spotify",), "teams": ("teams",), "whatsapp": ("whatsapp",), "outlook": ("outlook",),
}


def _foreground() -> Optional[tuple[int, str]]:
    try:
        import pygetwindow as gw
        w = gw.getActiveWindow()
        if w and w.title and not any(t in w.title.lower() for t in OUR_TITLES):
            return w._hWnd, w.title
    except Exception:
        pass
    return None


def _app_window(key: str) -> Optional[tuple[int, str]]:
    """Janela do app pedido: a da frente se o titulo bate; senao a mais acima que bate."""
    hints = APP_TITLES.get(key)
    fg = _foreground()
    if not hints:
        return fg
    if fg and any(h in fg[1].lower() for h in hints):
        return fg
    try:
        import pygetwindow as gw
        for w in gw.getAllWindows():          # ordem Z: de cima para baixo
            if w.visible and w.title and any(h in w.title.lower() for h in hints):
                return w._hWnd, w.title
    except Exception:
        pass
    return None


def observe(agent: str, params: dict, extracted: dict, session: Session, written=None) -> str:
    """Atualiza a sessao conforme o agente que acabou de rodar. Devolve um resumo para log.

    written: janela e aba em que o motor de fato escreveu; vale mais que o que está na frente agora."""
    try:
        cont = params.get("continue") or {}
        if agent == "WEB":
            if params.get("action_type") in ("research", "read_page"):
                return "web: fontes coletadas em leitor isolado; janela interativa preservada"
            if params.get("browser"):
                session.browser = params["browser"]
            expect = "" if cont.get("type") == "web" else (extracted.get("url") or params.get("url") or "")
            if observe_web(session, expect):
                return "web: aba anotada"
            if session.focus == "web":
                session.focus = None
            return "web: aba não confirmada (não anotada)"

        if agent == "DESKTOP":
            from core.lexicon import get_lexicon
            key = cont.get("key") or get_lexicon().app_key(params.get("app") or "")
            fg = _foreground()
            written = written if isinstance(written, dict) and written.get("hwnd") else {}
            known = written.get("hwnd") or (cont.get("hwnd") if cont.get("type") == "app" else None)
            if known:
                title = fg[1] if fg and fg[0] == known else cont.get("title", "")
                if not title:
                    from core.automation import _window_title
                    title = _window_title(known) or ""
                hwnd = known
            else:
                win = _app_window(key)
                if not win:
                    return f"app '{key}': janela não confirmada (não anotada)"
                hwnd, title = win
            from core.browser_uia import is_browser_title
            from core import user_browser
            asked = params.get("app") or ""
            picked = user_browser.key_of(asked) or (
                user_browser.key_of(user_browser.window_exe(hwnd)) if asked == "navegador padrão" else "")
            if picked:
                session.browser = picked        # "abra meu Opera": os próximos sites abrem nele
            if is_browser_title(title):
                observe_web(session)
                return "desktop abriu o navegador: aba anotada"
            text = (params.get("text") or params.get("message") or "").strip()
            prev = session.apps.get(key or "app", {}).get("last_text", "") if cont else ""
            if not key:
                from core.lexicon import get_lexicon
                key = get_lexicon().app_key(title.split(" - ")[-1]) or title.split(" - ")[-1]
            session.remember_app(key, hwnd, title,
                                 (prev + "\n" + text).strip() if text else prev)
            if key == "notepad":
                from core.desktop_identity import selected_tab
                # A aba escrita (ou a já confirmada da conversa) não é trocada pela que o usuário abriu depois.
                identity = (written.get("tab") if written.get("hwnd") == hwnd else None) \
                    or (cont.get("tab_identity") if cont.get("hwnd") == hwnd else None) or selected_tab(hwnd)
                if identity:
                    session.apps[key]["tab_identity"] = identity
            return f"app: {title[:40]}"

        created = list(extracted.get("files") or [])
        if extracted.get("primary_path") and extracted["primary_path"] not in created:
            created.append(extracted["primary_path"])
        if agent in ("CODE", "DATA", "FILE") and created:
            session.remember_files([f for f in created if os.path.isfile(f)])

        if agent == "EXTCODE":
            # Claude Code / Codex trabalharam numa pasta: ela vira o projeto da conversa ("abre o site",
            # "abre no VS Code" depois sabem qual e). Antes so o agente de codigo interno anotava.
            folder = params.get("folder") or extracted.get("folder")
            if folder and os.path.isdir(folder):
                files = [os.path.join(folder, f) for f in os.listdir(folder) if not f.startswith(".")]
                session.remember_code(folder, [f for f in files if os.path.isfile(f)])
                return f"code ({params.get('tool') or 'ext'}): {folder}"
            return ""

        if agent == "CODE":
            folder = cont.get("folder") if cont.get("type") == "code" else None
            folder = folder or extracted.get("folder")
            if not folder and extracted.get("primary_path"):
                folder = os.path.dirname(extracted["primary_path"])
            if folder and os.path.isdir(folder):
                files = extracted.get("files") or [os.path.join(folder, f) for f in os.listdir(folder)
                                                   if not f.startswith(".")]
                session.remember_code(folder, files)
                return f"code: {folder}"
            return ""

        if agent in ("FILE", "DATA"):
            path = extracted.get("listed") or extracted.get("folder") or extracted.get("primary_path")
            if path and os.path.isfile(path):
                # Um arquivo não troca a pasta da conversa: depois de gerar ou mover um arquivo, "coloque nela"
                # apontava para o próprio arquivo. Sem pasta anterior, vale a pasta dele.
                session.remember_files([path])
                current = session.folder
                path = current if current and os.path.isdir(current) else os.path.dirname(path)
            if path:
                session.remember_folder(path)
                return f"pasta: {path}"
    except Exception as e:
        return f"observer falhou: {e}"
    return ""
