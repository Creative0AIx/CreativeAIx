"""
AutomationEngine — executa um passo por vez (rotina deterministica, UI Automation, visao como ultimo recurso),
sempre atras da porta de politica e de efeitos (execute -> action_policy.authorize, action_risk).

Os handlers moram por dominio: janelas, apps, visao e pilotos aqui; arquivos, projetos e codigo em
core/automation_files.py; o navegador proprio (legado) em core/automation_web.py. Codigo dinamico nunca roda
neste processo: run_python vai para o worker isolado (core/process_runner.py).
"""

import logging
import os
import random
import re
import shutil
import subprocess
import time
from datetime import datetime

import psutil
import pyautogui
import pygetwindow as gw

# Arquivos, projetos e codigo moram em core/automation_files.py (reexportados aqui para quem ja importa daqui)
from core.automation_files import BASE, BLOCKED_CMDS, USERNAME, FileActions, expand, safe  # noqa: F401
from core.automation_web import BrowserController, WebActions  # noqa: F401
from core import installed_apps
from core.runtime_paths import open_as_person, person_popen

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1

# Prefixos que os handlers usam para sinalizar falha. Antes so "❌" contava:
# "⚠️ Confiança muito baixa", "⛔ Bloqueado" e "Timeout" viravam sucesso e
# a tarefa ia para a memoria como rota que funcionou.
FAILURE_PREFIXES = ("❌", "⛔", "⚠️", "Timeout", "Erro")
# Abaixo disso o palpite de coordenada da visao e chute: melhor falhar e cair no retry.
MIN_VISION_CONFIDENCE = 0.5
NEWLINE_REFUSED = ("⛔ A área de transferência falhou e o texto tem quebra de linha: digitar tecla a tecla "
                   "mandaria Enter (num app de mensagem, isso envia). Nada foi digitado.")


def keyboard_fallback(text: str) -> str:
    """Digita tecla a tecla quando colar falhou. Quebra de linha viraria Enter fora da porta de efeitos
    (hotkey_risk): recusa em vez de digitar. '' = digitado; senao, a recusa."""
    if "\n" in text or "\r" in text:
        return NEWLINE_REFUSED
    pyautogui.write(text)
    return ""


def _brain_hints(agent: str, goal: str) -> str:
    """Atalhos, playbook e skills para os pilotos (so referencia; falha nunca bloqueia)."""
    try:
        # Pilotos recebem apenas o catálogo distribuído. Notas pessoais ficam no planejamento.
        from core.brain import factory_hints
        from core.skills import skills_for
        return "\n".join(part for part in (factory_hints(agent, goal),
                                           skills_for(agent, goal, compact=True)[0]) if part)
    except Exception:
        return ""


def _speaks_of(said: str, path: str) -> bool:
    """Ordem vinda de outra conversa: se citava uma pasta, só vale dentro dela."""
    from core.paths import existing_prefix, extract_path
    cited = extract_path(said)
    folder = existing_prefix(cited, reading=True) if cited else ""
    return not folder or os.path.normcase(os.path.abspath(path)).startswith(os.path.normcase(folder) + os.sep)


def human_move(x, y):
    sw, sh = pyautogui.size()
    x, y = max(10, min(int(x), sw-10)), max(10, min(int(y), sh-10))
    try: pyautogui.moveTo(x, y, duration=random.uniform(0.2,0.4), tween=pyautogui.easeOutQuad)
    except: pyautogui.moveTo(sw//2, sh//2, duration=0.1)

def vscode_exe():
    """Code.exe instalado (por usuario ou para todos). O code.cmd do PATH e trocado pelo .exe ao lado:
    rodar um .cmd com argumentos passaria pelo interpretador de comandos."""
    candidates = []
    found = shutil.which("code")
    if found:
        candidates.append(os.path.join(os.path.dirname(os.path.dirname(found)), "Code.exe"))
    for base in (os.environ.get("LOCALAPPDATA", ""), os.environ.get("ProgramFiles", ""),
                 os.environ.get("ProgramFiles(x86)", "")):
        if base:
            candidates.append(os.path.join(base, "Programs", "Microsoft VS Code", "Code.exe"))
            candidates.append(os.path.join(base, "Microsoft VS Code", "Code.exe"))
    return next((c for c in candidates if os.path.isfile(c)), None)


def is_our_browser(title):
    t = title.lower()
    return "127.0.0.1" in t or "creative aix" in t or "ai farm" in t or "localhost:5000" in t

_UNTITLED = ("sem título", "sem titulo", "untitled", "novo documento", "documento1", "new tab", "nova guia")


# Office: "Pasta1 - Excel", "Book2 - Excel", "Documento1 - Word" (nunca "Pasta1.xlsx - Excel")
_OFFICE_NEW = re.compile(r"^(?:pasta|book|documento|document)\d+(?:\s+-\s+|$)")


def _is_untitled(title: str) -> bool:
    t = (title or "").lstrip("*• ").lower()
    return any(t.startswith(u) for u in _UNTITLED) or bool(_OFFICE_NEW.match(t))


def _window_title(hwnd) -> str:
    try:
        import ctypes
        u = ctypes.windll.user32
        n = u.GetWindowTextLengthW(int(hwnd))
        buf = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(int(hwnd), buf, n + 1)
        return buf.value
    except Exception:
        return ""


def _norm_name(name: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", (name or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c)).strip()


# Nome falado -> programa (abre direto, sem digitar no menu Iniciar)
_KNOWN_EXE = {
    "bloco de notas": "notepad.exe", "notepad": "notepad.exe",
    "calculadora": "calc.exe", "calculator": "calc.exe",
    "paint": "mspaint.exe", "explorador de arquivos": "explorer.exe", "explorer": "explorer.exe",
    "excel": "excel", "microsoft excel": "excel", "word": "winword", "microsoft word": "winword",
    "powerpoint": "powerpnt", "outlook": "outlook",
    "visual studio code": "code", "vs code": "code", "vscode": "code",
    "configuracoes": "ms-settings:", "configuracoes do windows": "ms-settings:", "settings": "ms-settings:",
    "prompt de comando": "cmd.exe", "terminal": "wt.exe", "gerenciador de tarefas": "taskmgr.exe",
}


# Nome de app digitado na busca do Iniciar: caminho, argumento ("cmd /c", "-Command") ou
# simbolo de shell transformaria a busca num comando.
_UNSAFE_APP_NAME = re.compile(r"[\\/:*?\"<>|&^%;`$]|\s[-/]\w|\.(?:exe|bat|cmd|ps1|vbs|js|msi|lnk)\b", re.I)

# Atalhos do próprio Windows: não agem na janela em foco, então não há alvo para confirmar.
_SYSTEM_HOTKEYS = ({"win", "d"}, {"win", "e"}, {"win", "l"}, {"alt", "tab"},
                   {"volumeup"}, {"volumedown"}, {"volumemute"},
                   {"playpause"}, {"nexttrack"}, {"prevtrack"})


_SOUND_KEYS = ("volumeup", "volumedown", "volumemute")
_MEDIA_SAID = {"play": ("Tocando.", "Já estava tocando."), "pause": ("Pausei.", "Já estava pausado."),
               "next": ("Passei para a próxima.", ""), "previous": ("Voltei para a anterior.", "")}


def _is_blank_doc(title: str) -> bool:
    """Documento novo E sem alteracoes: '*Sem titulo' e texto nao salvo do usuario."""
    return _is_untitled(title) and not (title or "").lstrip().startswith("*")


def _same_doc(a: str, b: str) -> bool:
    """Mesmo documento? Ignora o '*' de nao salvo e o sufixo do app."""
    norm = lambda s: (s or "").lstrip("*• ").split(" - ")[0].strip().lower()
    return bool(norm(a)) and norm(a) == norm(b)


def _is_front(hwnd) -> bool:
    """A janela (ou uma janela dela, ex.: dialogo) esta em primeiro plano?"""
    try:
        import ctypes
        u = ctypes.windll.user32
        fg = u.GetForegroundWindow()
        if not fg:
            return False
        root = lambda h: u.GetAncestor(h, 3) or h          # GA_ROOTOWNER
        return int(fg) == int(hwnd) or root(fg) == root(int(hwnd))
    except Exception:
        return False


def _bring_to_front(hwnd) -> bool:
    """Traz a janela para frente e CONFERE. O Windows nega o foco a quem esta em segundo
    plano (ex.: conversa por voz com o usuario em outro app); por isso anexa a fila de
    entrada da janela da frente antes de pedir o foco. Devolve se ficou mesmo na frente."""
    try:
        import ctypes
        u, k = ctypes.windll.user32, ctypes.windll.kernel32
        h = int(hwnd)
        if not u.IsWindow(h):
            return False
        if u.IsIconic(h):
            u.ShowWindow(h, 9)                              # SW_RESTORE
        for _ in range(3):
            if _is_front(h):
                return True
            fg = u.GetForegroundWindow()
            me = k.GetCurrentThreadId()
            other = u.GetWindowThreadProcessId(fg, None) if fg else 0
            attached = bool(other and other != me and u.AttachThreadInput(me, other, True))
            try:
                u.BringWindowToTop(h)
                u.SetForegroundWindow(h)
            finally:
                if attached:
                    u.AttachThreadInput(me, other, False)
            for _ in range(8):
                if _is_front(h):
                    return True
                time.sleep(0.05)
        return _is_front(h)
    except Exception:
        return False


def _activate_hwnd(hwnd):
    """Traz para frente a janela guardada na conversa. Devolve o titulo ou None (fechou)."""
    if not hwnd:
        return None
    try:
        import ctypes
        h = int(hwnd)
        if not ctypes.windll.user32.IsWindow(h):
            return None
        _bring_to_front(h)
        time.sleep(0.15)
        return _window_title(h) or "janela"
    except Exception:
        return None


_SHELL_PROCESSES = {"cmd.exe", "powershell.exe", "pwsh.exe", "wt.exe", "windowsterminal.exe", "conhost.exe",
                    "openconsole.exe", "searchhost.exe", "searchapp.exe", "searchui.exe",
                    "startmenuexperiencehost.exe", "shellexperiencehost.exe", "taskmgr.exe", "mmc.exe"}
_RUN_DIALOG = re.compile(r"^(?:executar|run|criar nova tarefa|create new task)$", re.I)
_SHELL_TITLE = re.compile(r'\b(cmd|powershell|terminal|command prompt)\b', re.I)


def _shell_surface(hwnd) -> bool:
    """Janela onde texto + Enter executa: terminal, Executar (Win+R), busca do Iniciar, Gerenciador de
    Tarefas. Decide pelo processo e pela classe da janela (o titulo sozinho e facil de nao bater)."""
    try:
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(wintypes.HWND(int(hwnd)), ctypes.byref(pid))
        if psutil.Process(pid.value).name().casefold() in _SHELL_PROCESSES:
            return True
        cls = ctypes.create_unicode_buffer(64)
        u.GetClassNameW(wintypes.HWND(int(hwnd)), cls, 64)
        if cls.value == "#32770" and _RUN_DIALOG.match(_window_title(hwnd).strip()):
            return True
    except Exception:
        return True                     # sem como conferir: nao digita
    return bool(_SHELL_TITLE.search(_window_title(hwnd)))


# Resultado de clique por visao parado pela porta de efeito; os pilotos transformam em NeedsConfirmation.
EFFECT_STOP = "⛔ [efeito] "


def names_at_point(x, y, depth: int = 3) -> list:
    """Nomes UIA do elemento na tela em (x, y) e de ate `depth` ancestrais (o texto 'Enviar' costuma
    estar no botao pai do icone clicado). Lista vazia se nada for legivel."""
    try:
        from pywinauto import Desktop
        w = Desktop(backend="uia").from_point(int(x), int(y))
    except Exception:
        return []
    names = []
    for _ in range(depth + 1):
        try:
            name = (w.element_info.name or "").strip()
            if name:
                names.append(name[:80])
            w = w.parent()
        except Exception:
            break
        if w is None:
            break
    return names


def _uia_point_state(x, y):
    try:
        from pywinauto import Desktop
        from core.browser_uia import element_state
        wrapper = Desktop(backend="uia").from_point(int(x), int(y))
        return element_state(wrapper.element_info.element)
    except Exception:
        return None


def _paste_front(hwnd, text: str) -> bool:
    """Cola o texto SO se a janela certa esta na frente (senao o Ctrl+V cairia em outro app)."""
    if not _bring_to_front(hwnd):
        return False
    if _shell_surface(hwnd):
        return False
    time.sleep(0.1)
    if not _is_front(hwnd):
        return False
    try:
        from core.clipboard import paste_text
        paste_text(text)
    except Exception:
        pyautogui.write(text)
    return True


_NO_FOCUS = ("⛔ O Windows não deixou trazer a janela '{t}' para frente. "
             "Nada foi digitado (para não escrever em outro app).")


# ── Prontidao de janela (espera adaptativa) ───────────────────────────
def _process_matches(hwnd, exe):
    try:
        import ctypes
        from ctypes import wintypes
        pid = wintypes.DWORD()
        ctypes.windll.user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
        proc = psutil.Process(pid.value)
        if proc.name().casefold() == exe.casefold():
            return True
        # Alguns executáveis de sistema iniciam um aplicativo empacotado.
        package = {"calc.exe": ("microsoft.windowscalculator_", "calculatorapp.exe"),
                   "notepad.exe": ("microsoft.windowsnotepad_", "notepad.exe"),
                   "mspaint.exe": ("microsoft.paint_", "mspaint.exe")}.get(exe.casefold())
        if package:
            from pathlib import Path
            root = Path(os.environ["ProgramFiles"]) / "WindowsApps"

            def packaged(process):
                path = Path(process.exe())
                return (path.name.casefold() == package[1] and path.is_relative_to(root)
                        and path.relative_to(root).parts[0].casefold().startswith(package[0]))

            if proc.name().casefold() != "applicationframehost.exe":
                return packaged(proc)
            import win32gui, win32process
            children = set()

            def collect(child, _):
                if win32gui.IsWindowVisible(child):
                    children.add(win32process.GetWindowThreadProcessId(child)[1])
                return True

            win32gui.EnumChildWindows(hwnd, collect, None)
            children.discard(pid.value)
            return len(children) == 1 and packaged(psutil.Process(children.pop()))
        return False
    except Exception:
        return False


# App empacotado (Calculadora, Fotos...) abre por um instante como janela interna solta e só depois é encaixado
# na moldura que a pessoa vê. Guardada como alvo, a solta "some" logo depois e a conferência reprova a abertura.
_TRANSIENT_CLASS = "Windows.UI.Core.CoreWindow"


def _window_class(hwnd) -> str:
    try:
        import ctypes
        from ctypes import wintypes
        name = ctypes.create_unicode_buffer(64)
        ctypes.windll.user32.GetClassNameW(wintypes.HWND(hwnd), name, 64)
        return name.value
    except Exception:
        return ""


def _app_windows(name):
    """Janelas visiveis do app: pelo processo quando conhecido, senao pelo titulo."""
    exe = _KNOWN_EXE.get(_norm_name(name))
    hints = _title_hints(name)
    wanted = _norm_name(name).replace(" ", "")
    matches, own = [], []
    for window in gw.getAllWindows():
        if (not window.visible or not window.title or is_our_browser(window.title)
                or _window_class(window._hWnd) == _TRANSIENT_CLASS):
            continue
        identity = _process_matches(window._hWnd, exe) if exe and exe.endswith('.exe') else any(h in window.title.lower() for h in hints)
        if identity:
            matches.append(window._hWnd)
        # O título nem sempre traz o nome do programa: o Cursor aparece como "Grok Build" e o Spotify, tocando, como a
        # música. Quando o processo tem o nome do programa, é ele quem vale.
        if not exe and _process_name(window._hWnd) == wanted:
            own.append(window._hWnd)
    return own or matches


def _process_name(hwnd) -> str:
    """Nome do programa dono da janela, sem espaços nem .exe ("GitHubDesktop.exe" -> "githubdesktop")."""
    try:
        import win32process
        name = psutil.Process(win32process.GetWindowThreadProcessId(hwnd)[1]).name()
        return _norm_name(name).removesuffix(".exe").replace(" ", "")
    except Exception:
        return ""


# Pedir para abrir o que já está aberto traz a janela: abria outro Opera e outro Bloco de Notas a cada pedido.
# Paint, Office e Explorador ficam de fora: neles a janela aberta é o trabalho da pessoa, e o plano escreve em seguida.
_ANOTHER = re.compile(r"\b(?:outr[oa]s?|mais uma?|nova (?:janela|instancia)|segund[oa])\b")
_REUSED_EXE = ("notepad.exe", "calc.exe")


def _resolve_app_window(name, known=()):
    """Find an app even when Windows denied foreground activation; never guess a document.
    `known`: windows that existed before opening; a single new one is what was just opened."""
    matches = _app_windows(name)
    front, _ = _fg_state()
    if front in matches:
        return front
    new = [hwnd for hwnd in matches if hwnd not in known]
    if len(new) == 1:
        return new[0]
    return matches[0] if len(matches) == 1 else None


def _opened_without_focus(name, known, started):
    """O Windows pode abrir o app sem dar o primeiro plano a ele. Sem isto a espera ia ate o fim
    (12 s) com a janela ja aberta atras. Janela nova na frente segue a espera normal de pronta."""
    first_seen = []

    def check():
        found = set(_app_windows(name))
        new = found - set(known)
        now = time.time()
        if new:
            if _fg_state()[0] in new:
                return False
            first_seen.append(now)
            return now - first_seen[0] >= OPENED_SETTLE_S
        return bool(found) and now - started >= REUSED_WINDOW_S    # abriu aba na janela que ja existia
    return check


def _title_hints(name: str) -> tuple:
    """Trechos de titulo que identificam a janela do app ('Bloco de Notas' -> 'bloco de notas',
    'notepad'; 'Microsoft Teams' -> 'microsoft teams', 'teams')."""
    n = (name or "").strip().lower()
    if not n:
        return ()
    hints = {n}
    try:
        from core.observer import APP_TITLES
        known = set(APP_TITLES.get(_norm_name(n), ()))
    except Exception:
        known = set()
    hints |= known
    last = n.split()[-1]
    if not known and len(last) > 3 and last not in ("desktop", "windows", "studio", "player", "center", "manager"):
        hints.add(last)              # "Microsoft Teams" -> "teams" (app fora da tabela)
    return tuple(sorted(hints))


# As rotinas pedem "aguardar N s" depois de abrir algo. N e o TETO: a espera
# acaba assim que a janela nova esta pronta. Sem mudanca de janela, espera N.
READY_MIN_S = 0.3        # nunca menos que isso (o app ainda pinta a janela)
READY_STABLE_S = 0.4     # titulo parado por esse tempo = carregou
READY_SETTLED_S = 1.0    # app que nunca fica "ocioso" (WhatsApp, apps UWP): estavel e respondendo basta
OPENED_SETTLE_S = 0.6    # janela nova atras: tempo para o foco ainda chegar
REUSED_WINDOW_S = 3.0    # nenhuma janela nova: o app reaproveitou a que ja estava aberta
FRAME_SETTLE_S = 3.0     # app empacotado: a moldura ganha o titulo antes de receber o app


def _fg_state():
    """(hwnd, titulo) da janela em primeiro plano."""
    try:
        import ctypes
        u = ctypes.windll.user32
        h = u.GetForegroundWindow()
        n = u.GetWindowTextLengthW(h)
        buf = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(h, buf, n + 1)
        return int(h or 0), buf.value
    except Exception:
        return 0, ""


def _stable_window_label(label):
    # O contador inicial do WhatsApp é apresentação. Nome da conversa e outros
    # prefixos permanecem na identidade.
    if re.fullmatch(r"\(\d+\)\s+WhatsApp", label, re.IGNORECASE):
        return label.split(")", 1)[1].strip()
    return label


def _effect_window():
    hwnd, title = _fg_state()
    return hwnd, _stable_window_label(title)


def _point_window(x, y):
    """HWND raiz sob o ponto, inclusive quando o pixel pertence a um filho."""
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        user32.WindowFromPoint.argtypes = (wintypes.POINT,)
        user32.WindowFromPoint.restype = wintypes.HWND
        user32.GetAncestor.argtypes = (wintypes.HWND, wintypes.UINT)
        user32.GetAncestor.restype = wintypes.HWND
        hwnd = user32.WindowFromPoint(wintypes.POINT(int(x), int(y)))
        return int(user32.GetAncestor(hwnd, 2) or 0)
    except Exception:
        return 0


def _responsive(hwnd: int) -> bool:
    """Janela visivel, de outro processo e respondendo (sem exigir 'ocioso')."""
    try:
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        if not hwnd or not u.IsWindowVisible(hwnd) or u.IsHungAppWindow(hwnd):
            return False
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return pid.value != os.getpid()
    except Exception:
        return False


def _window_ready(hwnd: int) -> bool:
    """Janela visivel, respondendo, de outro processo, e com o app ocioso para entrada."""
    try:
        import ctypes
        from ctypes import wintypes
        u, k = ctypes.windll.user32, ctypes.windll.kernel32
        if not hwnd or not u.IsWindowVisible(hwnd) or u.IsHungAppWindow(hwnd):
            return False
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == os.getpid():
            return False                       # a propria janela do Creative AIx nao conta
        hp = k.OpenProcess(0x00100000 | 0x1000, False, pid.value)   # SYNCHRONIZE | QUERY_LIMITED
        if not hp:
            return True                        # sem acesso (app elevado): nao bloqueia
        try:
            # 0 = ocioso; WAIT_FAILED (app sem fila de mensagens) tambem conta como pronto
            return u.WaitForInputIdle(hp, 0) in (0, 0xFFFFFFFF)
        finally:
            k.CloseHandle(hp)
    except Exception:
        return False


class AutomationEngine(FileActions, WebActions):
    def __init__(self, *, headless=False):
        self.executed_steps = []
        self._freed: set = set()         # (tarefa, arquivo) que a pessoa liberou na hora
        self.dry_run = False
        # Janela em primeiro plano ANTES da ultima acao (base da espera adaptativa)
        self._fg_before = None
        self._expect = None      # titulos aceitos depois de abrir um app ("obsidian", "bloco de notas")
        self.should_stop = None
        self.written = None
        self._target_hwnd = None
        self.vision = None
        self.browser = BrowserController()
        self.workspace = {}  # Contexto compartilhado entre passos
        self.il = None
        if headless:
            return
        try:
            from core.vision import VisionEngine
            self.vision = VisionEngine()
            print("  Visao ativada")
        except Exception as e: print(f"  Visao: {e}")

        # Interaction Layer (UIA + Vision)
        self.il = None
        try:
            from core.interaction_layer import InteractionLayer
            self.il = InteractionLayer(self.vision)
            print("  UIA + InteractionLayer ativados")
        except Exception as e: print(f"  InteractionLayer: {e}")

        # Repeticao: so cliques, uma vez, no controller (should_retry). Trocar a acao sozinho poderia mudar o efeito
        # pedido.

    def execute(self, action, params, dry_run=False):
        self.dry_run = dry_run
        ts = datetime.now().isoformat()
        start_time = time.time()
        from core import tool_registry
        MAP = {
            "run_python":self._run_python, "pip_install":self._pip_install,
            "excel_write":self._excel_write, "app_search":self._app_search, "app_type":self._app_type,
            "replace_document_literal":self._replace_document_literal,
            **{name: getattr(self, "_" + name) for name in tool_registry.fields()}, "write_file": self._write_file,
            "open_app":self._app_search,"close_app":self._close_app,"focus_window":self._focus_window,
            "open_in_editor":self._open_in_editor,"ext_code_task":self._ext_code_task,
            "run_command":self._run_command,"type_text":self._type_text,"hotkey":self._hotkey,"media":self._media,
            "click":self._click,"screenshot":self._screenshot,"wait":self._wait,
            "vision_click":lambda p: self._vision_click(p, structured=True),"vision_type":self._vision_type,
            "vision_analyze":self._vision_analyze,"vision_verify":self._vision_verify,
            "web_goto":self._web_goto,"web_click":self._web_click,"web_type":self._web_type,
            "web_key":self._web_key,"web_screenshot":self._web_screenshot,"web_read":self._web_read,"web_new_tab":self._web_new_tab,
            # Novas acoes v2
            "uia_click":self._uia_click,"uia_type":self._uia_type,
            "wait_for_window":self._wait_for_window,"wait_for_element":self._wait_for_element,
            "browser_click":self._browser_click,"browser_read":self._browser_read,"browser_task":self._browser_task,"work_task":self._work_task,
            "edit_project":self._edit_project,"revert_project":self._revert_project,
            "blank_document":self._blank_document,"app_task":self._app_task,
            "create_project":self._create_project,"create_workbook":self._create_workbook,
            "create_document":self._create_document,
            "create_source_report":self._create_source_report,
            "open_url":self._open_url,
        }
        handler = MAP.get(action)
        if not handler:
            return {"success":False,"status":"rejected","verified":False,"action":action,"result":f"Acao desconhecida: {action}","timestamp":ts}
        if not isinstance(params, dict):
            return {"success":False,"status":"rejected","verified":False,"action":action,"result":"Parametros devem ser um objeto.","timestamp":ts}
        self.last_say = ""               # frase final do piloto (vira a resposta ao usuario)
        self._user_message = ""          # recusa do host com fala pronta
        # Central invariant: simulation cannot invoke ANY handler (including reads/captures).
        if dry_run:
            rec = {"success":True,"status":"simulated","verified":False,"action":action,
                   "params":params,"result":f"[SIM] {action}","timestamp":ts,"dry_run":True}
            self.executed_steps.append(rec)
            return rec
        if callable(getattr(self, "should_stop", None)) and self.should_stop():
            return {"success":False,"status":"cancelled","verified":False,"action":action,
                    "result":"Cancelado antes da acao.","timestamp":ts}
        if action in ('run_python', 'run_command', 'pip_install'):
            return {"success":False,"status":"rejected","verified":False,"action":action,
                    "result":"Execucao arbitraria desativada. Use ferramentas declarativas.","timestamp":ts}
        if action in ("vision_click", "click"):
            # Metadado interno de um clique que já passou pela porta de efeitos.
            # O plano do agente não pode fornecê-lo.
            params = {key: value for key, value in params.items() if key not in ("_effect_checked", "_still_current", "hwnd")}
        from core.action_policy import authorize
        denied = authorize(getattr(self, 'current_agent', ''), getattr(self, 'authorized_task', ''), action, params)
        if denied:
            return {"success":False,"status":"rejected","verified":False,"action":action,"result":denied,"timestamp":ts}
        kept = self.kept(action, params)
        if kept:
            return {"success":False,"status":"rejected","verified":False,"action":action,"result":kept,"timestamp":ts}
        from core.action_risk import step_risk
        front = _effect_window() if action == "hotkey" else (0, "")
        # Cliques por coordenada são autorizados depois de localizar o alvo.
        risk = None if action in ("click", "vision_click", "uia_click") else step_risk(action, params, window_title=front[1])
        foreground = front if action == "hotkey" else None
        label = str(params.get("description") or params.get("element") or "")
        if action == "hotkey" and risk:
            from core.action_risk import norm_keys
            label = "+".join(norm_keys(params.get("keys"))) + (f" em '{front[1][:40]}'" if front[1] else "")
        if action == "delete_file":                      # a pessoa aprova o arquivo, não a frase do modelo
            label = os.path.basename(str(params.get("path") or "").rstrip("\\/"))
        file_before = None
        if action == "delete_file" and callable(getattr(self, "confirm_effect", None)):
            from core.verification import file_identity
            path = expand(params["path"])
            file_before = file_identity(path)
            if file_before is None:
                return {"success": False, "status": "failed", "effect_started": False, "action": action,
                        "verified": False, "result": "Arquivo ausente ou sem identidade verificável.", "timestamp": ts}
        if risk:
            def effect_target():
                if file_before is not None:
                    return file_identity(path)
                return (params, _effect_window() if foreground else None)
            counted = self.effects_done_in(getattr(self, "effect_scope", None) or getattr(self, "authorized_task", ""))
            ask = self._authorize_ui(risk, action, label, target=effect_target)
        else:
            ask = ""
        if not ask and foreground and (not foreground[0] or _effect_window() != foreground):
            ask = "A janela alvo mudou antes da ação."
        if not ask and file_before is not None and file_identity(path) != file_before:
            ask = "O arquivo mudou antes da ação."
        if ask:
            return {"success":False,"status":"needs_confirmation","verified":False,"action":action,"result":"⛔ " + ask,
                    "timestamp":ts}
        if callable(getattr(self, "should_stop", None)) and self.should_stop():
            return {"success": False, "status": "cancelled", "verified": False,
                    "action": action, "result": "Cancelado antes da acao.", "timestamp": ts}
        if action != "wait" and not dry_run:
            self._fg_before = _fg_state()
            self._expect = None          # o app esperado vale so ate a proxima acao
        try:
            result = handler(params)
            if isinstance(result, dict):
                rec = {**result, "success": result.get("success") is True,
                       "verified": result.get("verified") is True and result.get("success") is True}
            elif isinstance(result, str) and result.startswith(EFFECT_STOP):
                rec = {"success": False, "status": "needs_confirmation", "verified": False,
                       "result": "⛔ " + result[len(EFFECT_STOP):]}
            else:
                ok = not (isinstance(result,str) and result.lstrip().startswith(FAILURE_PREFIXES))
                rec = {"success":ok,"result":result,"verified":False}
            rec.update(action=action, params=params, timestamp=ts, dry_run=False)
            if self._user_message and not rec["success"]:
                rec.update(user_message=self._user_message, effect_started=False)
            rec.setdefault("status", "succeeded" if rec["success"] else "failed")
        except pyautogui.FailSafeException:
            rec = {"success":False,"action":action,"params":params,"result":"FailSafe","timestamp":ts}
        except Exception as e:
            rec = {"success":False,"action":action,"params":params,"result":f"Erro: {e}","timestamp":ts}
        rec.setdefault("status", "failed")
        rec.setdefault("verified", False)
        if file_before is not None and not rec["success"] and file_identity(path) == file_before:
            self._effects_done = counted      # autorizado, mas o arquivo está intacto: não conta como "já excluí"

        # Log da acao
        duration = int((time.time() - start_time) * 1000)
        try:
            from core.action_logger import log_action
            log_action("ENGINE", action, params, rec, duration_ms=duration)
        except Exception:                      # a trilha de auditoria falhou: avisa, sem derrubar a ação
            logging.getLogger("automation").warning("Registro da ação %s não gravado", action, exc_info=True)

        self.executed_steps.append(rec)
        self.workspace[f"step_{len(self.executed_steps)}"] = rec
        return rec

    # === UIA (novo v2) ===
    def _uia_click(self, p):
        app_name = p.get("app_name", "")
        element = p.get("element", "")
        if self.dry_run: return f"[SIM] UIA click: {element}"
        if not self.il or not app_name or not element:
            return "❌ UIA indisponível ou alvo incompleto"
        result = self.il.click_element(
            app_name, element, authorize=lambda name, identity: self._authorize_resolved_click(
                "uia_click", element, name, identity))
        if result.get("success"):
            return f"✅ UIA click: {element} [{result.get('method','')}]"
        if result.get("blocked"):
            return EFFECT_STOP + result["error"]
        if result.get("effect_started") is not False:
            return {"success": False, "status": "uncertain", "effect_started": True, "result": result["error"]}
        if result.get("hwnd") and self.vision:
            return self._vision_click({"description": element, "hwnd": result["hwnd"]}, structured=True)
        return {"success": False, "status": "failed", "effect_started": False, "result": result["error"]}

    def _authorize_resolved_click(self, action, description, name, identity):
        from core.action_risk import label_risk
        stop = getattr(self, "should_stop", None)
        if callable(stop) and stop():
            return "Tarefa cancelada antes do clique."
        kind = label_risk(name) or label_risk(description)
        return self._authorize_ui(kind, action, name, target=identity)

    def _uia_type(self, p):
        app_name = p.get("app_name", "")
        field = p.get("field", "")
        text = p.get("text", "")
        if self.dry_run: return f"[SIM] UIA type: {text[:30]}"
        if self.il:
            stopped = getattr(self, "should_stop", None) or (lambda: False)
            result = self.il.type_in_field(app_name, field, text, stopped=stopped)
            if result.get("success"):
                return f"✅ UIA type: '{text[:30]}' [{result.get('method','')}]"
            if result.get("effect_started") is True:
                return {"success": False, "status": "uncertain", "result": result["error"]}
            if result.get("effect_started") is False and result.get("hwnd") and not stopped():
                return self._vision_type({"description": field, "text": text}, hwnd=result["hwnd"])
            return f"❌ {field}: {result.get('error','')}"
        return "❌ InteractionLayer nao disponivel"

    def _wait_for_window(self, p):
        title = p.get("title", "")
        timeout = p.get("timeout", 15)
        if self.dry_run: return f"[SIM] Aguardar: {title}"
        from core.wait_engine import wait_for_window
        result = wait_for_window(title, timeout, should_stop=getattr(self, "should_stop", None))
        if result.get("success"):
            return f"✅ {title} apareceu ({result.get('elapsed',0)}s)"
        return f"❌ {result.get('error','Timeout')}"

    def _wait_for_element(self, p):
        app_name = p.get("app_name", "")
        element = p.get("element", "")
        timeout = p.get("timeout", 10)
        if self.dry_run: return f"[SIM] Aguardar elemento: {element}"
        from core.wait_engine import wait_for_element
        result = wait_for_element(app_name, element, timeout, should_stop=getattr(self, "should_stop", None))
        if result.get("success"):
            return f"✅ {element} visivel ({result.get('elapsed',0)}s)"
        return f"❌ {result.get('error','Timeout')}"


    def _open_url(self, p):
        import webbrowser
        from core.egress import web_url
        url = p.get('url', '')
        if web_url(url) is None:
            return '⛔ Apenas URLs HTTP/HTTPS sem credenciais sao permitidas.'
        if getattr(self, 'dry_run', False):
            return f'[SIM] {url}'
        from core import user_browser
        key = p.get('browser') or ''
        exe = user_browser.find(key) if key else self.default_browser_executable()
        if key and not exe:
            return f'❌ Não encontrei o {user_browser.name_of(key)} neste computador. Nada foi aberto.'
        name = user_browser.name_of(key or user_browser.key_of(exe or ''))
        if exe and (user_browser.key_of(exe) or person_popen()):
            subprocess.Popen([exe, url], **person_popen())   # aba nova no perfil da pessoa; só o endereço vai
        elif not webbrowser.open_new_tab(url):
            return {'success': False, 'verified': False, 'result': f'Não consegui abrir {url}.'}
        shown = bool(exe) and user_browser.wait_for_page(url, exe, getattr(self, 'should_stop', None))
        site = user_browser.site_name(url)
        said = (f'{site} aberto no {name}.' if site else f'{name}: {url} aberto.') if shown else f'Pedi ao {name} para abrir {url}, mas não confirmei a página.'
        return {'success': True, 'verified': False, 'result': said, 'artifacts': {'url': url}}


    @staticmethod
    def default_browser_executable():
        import ctypes
        buffer = ctypes.create_unicode_buffer(32768)
        size = ctypes.c_ulong(len(buffer))
        # ASSOCF_IS_PROTOCOL, ASSOCSTR_EXECUTABLE. Nunca interpretar a linha de comando do registro.
        hr = ctypes.windll.shlwapi.AssocQueryStringW(0x1000, 2, "https", "open", buffer, ctypes.byref(size))
        exe = buffer.value
        if hr or not os.path.isabs(exe) or not exe.lower().endswith(".exe") or not os.path.isfile(exe):
            return None
        return exe

    @staticmethod
    def default_browser_windows(exe):
        import win32process
        found = set()
        for window in gw.getAllWindows():
            if not window.visible or not window.title or is_our_browser(window.title):
                continue
            try:
                pid = win32process.GetWindowThreadProcessId(window._hWnd)[1]
                actual = psutil.Process(pid).exe()
                if os.path.normcase(os.path.realpath(actual)) == os.path.normcase(os.path.realpath(exe)):
                    found.add(window._hWnd)
            except (OSError, psutil.Error):
                continue
        return found

    def _default_browser(self):
        exe = self.default_browser_executable()
        if not exe:
            return "❌ Não consegui identificar o navegador padrão do Windows."
        existing = self.default_browser_windows(exe)
        subprocess.Popen([exe], **person_popen())
        for _ in range(60):
            hwnd, title = _fg_state()
            current = self.default_browser_windows(exe)
            if hwnd in current and title:
                self._target_hwnd = hwnd
                return "✅ navegador padrão"
            new = current - existing
            if len(new) == 1:
                self._target_hwnd = next(iter(new))
                return "✅ Nova janela do navegador padrão identificada."
            if callable(getattr(self, "should_stop", None)) and self.should_stop():
                break
            time.sleep(.15)
        return {"status": "uncertain", "success": False,
                "result": "Solicitei a abertura do navegador padrão, mas não confirmei a janela em primeiro plano."}

    def _app_search(self, p):
        name = p.get("name","") or p.get("app_name","")
        if not name: return "❌ Nome vazio"
        if name == "navegador padrão":
            return "[SIM] navegador" if self.dry_run else self._default_browser()
        # Apps conhecidos abrem pelo programa (rapido e sem depender do menu Iniciar)
        exe = _KNOWN_EXE.get(_norm_name(name)) or _KNOWN_EXE.get(_norm_name(name).removesuffix(".exe"))
        if p.get("app_id") or (not exe and not _UNSAFE_APP_NAME.search(name)):
            done = self._open_installed(name, p.get("app_id"))
            if done is not None:
                return done
        if not exe and _UNSAFE_APP_NAME.search(name):
            # a busca do Iniciar + Enter EXECUTA o que for digitado: so nome de app, nunca comando/caminho
            return f"⛔ '{name[:40]}' não parece nome de aplicativo (tem caminho, argumento ou símbolo de comando)."
        if self.dry_run: return f"[SIM] {name}"
        known = _app_windows(name) if exe else []
        if exe in _REUSED_EXE and self._already_open(known):
            return f"✅ {name} (já estava aberto)"
        before = _fg_state()
        self._expect = _title_hints(name)
        if exe:
            try:
                subprocess.Popen(["cmd", "/c", "start", "", exe], creationflags=0x08000000, **person_popen())
                self._await_ready(before, 12.0, early=_opened_without_focus(name, known, time.time()))
                hwnd = self._confirm_app_window(name, exe, known)
                if not hwnd:
                    return f'❌ Janela do aplicativo {name} nao confirmada ou ambigua.'
                self._target_hwnd = hwnd
                return f"✅ {name}"
            except Exception:
                pass                     # cai na busca do menu Iniciar
        pyautogui.press("win"); time.sleep(0.8)
        try:
            from core.clipboard import paste_text; paste_text(name)
        except: pyautogui.typewrite(name, interval=0.04) if name.isascii() else pyautogui.write(name)
        time.sleep(1.5); before = _fg_state(); pyautogui.press("enter")
        self._await_ready(before, 12.0)
        hwnd, title = _fg_state()
        if not any(hint in title.lower() for hint in self._expect):
            hwnd = _resolve_app_window(name)
            if not hwnd:
                return f'❌ Janela do aplicativo {name} nao confirmada.'
            _activate_hwnd(hwnd)
        self._target_hwnd = hwnd
        return f"✅ {name}"

    def _already_open(self, windows) -> bool:
        """O programa já tem janela: traz a mais recente para a frente, salvo se a pessoa pediu outra."""
        if _ANOTHER.search(_norm_name(getattr(self, "authorized_task", "") or "")):
            return False
        for hwnd in windows[:1]:
            if _bring_to_front(hwnd) and _is_front(hwnd):
                self._target_hwnd = hwnd
                return True
        return False

    def _confirm_app_window(self, name, exe, known):
        """A janela do app que acabou de abrir, ou None. App empacotado monta a moldura aos poucos: a da frente
        já tem o nome certo e ainda não é dele, então ela ganha um prazo antes de procurar outra."""
        deadline = time.time() + FRAME_SETTLE_S
        stop = getattr(self, "should_stop", None)
        while True:
            front, title = _fg_state()
            named = any(hint in title.lower() for hint in self._expect)
            if named and (not exe.endswith(".exe") or _process_matches(front, exe)):
                return front
            late = time.time() >= deadline or bool(callable(stop) and stop())
            if late or not named:
                found = _resolve_app_window(name, known)
                if found:
                    _activate_hwnd(found)
                    return found
                if late:
                    return None
            time.sleep(0.1)

    def _open_installed(self, name, app_id=None):
        """Abre um programa instalado pelo identificador do menu Iniciar. None = a lista não está disponível
        (segue a busca do Iniciar); programa fora da lista não é digitado em lugar nenhum."""
        source = installed_apps.catalog()
        found = [source.by_id(app_id)] if app_id else source.find(name)
        found = [entry for entry in found if entry]
        if not found:
            if source.apps() is None:
                return None
            return self._refuse(f"❌ '{name[:40]}' não está entre os programas instalados neste PC.",
                                f"Não encontrei {name[:40]} entre os programas instalados neste PC.")
        if len(found) > 1:
            names = ", ".join(entry[0] for entry in found[:4])
            return self._refuse(f"❌ Mais de um programa chamado '{name[:40]}': {names}.",
                                f"Há mais de um programa com esse nome: {names}. Qual deles?")
        title, app_id = found[0]
        if self.dry_run:
            return f"[SIM] {title}"
        known = _app_windows(title)
        if self._already_open(known):
            return f"✅ {title} (já estava aberto)"
        before = _fg_state()
        self._expect = _title_hints(title)
        if not installed_apps.launch(app_id, source=source):
            return f"❌ Não consegui abrir {title}."
        self._await_ready(before, 12.0, early=_opened_without_focus(title, known, time.time()))
        hwnd, seen = _fg_state()
        if hwnd not in _app_windows(title) or is_our_browser(seen):
            hwnd = _resolve_app_window(title, known)
            if not hwnd:
                return {"success": False, "status": "uncertain", "effect_started": True,
                        "result": f"Pedi ao Windows para abrir {title}, mas ainda não vi a janela. "
                                  "Ele pode estar carregando."}
            _activate_hwnd(hwnd)
        self._target_hwnd = hwnd
        return f"✅ {title}"

    def _refuse(self, result: str, user_message: str) -> str:
        """Recusa antes de qualquer efeito. `user_message` é a fala pronta para a pessoa: o motivo é do host e o
        modelo não o reescreve (ele já trocou "aba diferente" por "a janela ficou indisponível")."""
        self._user_message = user_message
        return result

    def _note_written(self, hwnd):
        """Onde o texto entrou, lido antes de colar: depois o usuário já pode ter trocado de aba ou janela."""
        from core.desktop_identity import selected_tab
        self.written = {"hwnd": hwnd, "tab": selected_tab(hwnd)}

    def _rebind_tab(self, hwnd, tab) -> None:
        """A aba mudou por uma ação do próprio app (documento novo, clique do piloto): o pedido seguinte mira a
        nova. Sem isto a conversa guardava a aba anterior e recusava escrever no documento que ela mesma abriu.
        Troca feita pela pessoa fora de uma ação do app não passa por aqui e continua sendo recusada."""
        if not hwnd or not tab:
            return
        self.written = {"hwnd": hwnd, "tab": tab}
        bound = getattr(self, "document_tabs", None)
        if isinstance(bound, dict):
            bound[hwnd] = tab

    def _replace_document_literal(self, p):
        from core.desktop_identity import selected_tab, select_document
        hwnd = p.get("hwnd")
        identity = getattr(self, "document_tabs", {}).get(hwnd)
        if not identity or p.get("tab_identity") != identity:
            return "⛔ Documento da conversa não confirmado."
        if self.dry_run:
            return "[SIM] Substituir texto da aba confirmada"
        if not _activate_hwnd(hwnd) or selected_tab(hwnd) != identity or not _is_front(hwnd):
            return "⛔ A aba ativa mudou ou não pôde ser focada."
        if not select_document(hwnd, identity):
            return "⛔ Não consegui selecionar o documento confirmado."
        if selected_tab(hwnd) != identity or not _is_front(hwnd):
            return "⛔ O alvo mudou antes da substituição."
        self._note_written(hwnd)
        if not _paste_front(hwnd, p["text"]):
            return {"success": False, "status": "uncertain", "effect_started": True,
                    "result": "Substituição enviada sem confirmação de foco; não repeti."}
        return {"success": True, "result": "Texto substituído na aba vinculada.", "verified": False}

    def _app_type(self, p):
        title, text = p.get("window_title",""), p.get("text","")
        if self.dry_run: return f"[SIM] Digitar em '{title}'"
        # Janela da conversa (handle): o titulo muda ("*Sem titulo"), o handle nao
        got = _activate_hwnd(p.get("hwnd"))
        if got:
            # Mesma janela, mas a ABA ativa pode ser outro documento do usuario
            expect = p.get("expect_title")
            identity = getattr(self, "document_tabs", {}).get(p.get("hwnd")) if p.get("expect_title") else None
            if p.get("tab_identity") and p["tab_identity"] != identity:
                return self._refuse("⛔ A referência à aba não foi confirmada pelo contexto da conversa.",
                                "Não escrevi nada: não consegui confirmar qual documento esta conversa usa. "
                                "Deixe na frente o documento certo e peça de novo.")
            if identity:
                from core.desktop_identity import selected_tab
                if selected_tab(p["hwnd"]) != identity:
                    return self._refuse("⛔ A identidade da aba ativa mudou ou está indisponível. Confirme o documento.",
                                    "A janela continua aberta, mas a aba ativa não é a que esta conversa usava. "
                                    "Não escrevi nada para não mexer em outro documento. Volte à aba certa e peça "
                                    "de novo, ou peça um documento em branco.")
            elif expect and not _same_doc(got, expect):
                return self._refuse(f"⛔ A aba ativa mudou para '{got[:40]}' (a conversa usava '{expect[:40]}'). "
                                "Não vou escrever no documento errado.",
                                f"A aba ativa agora é “{got[:40]}” e a conversa usava “{expect[:40]}”. "
                                "Não escrevi nada. Volte à aba certa e peça de novo.")
            self._note_written(p["hwnd"])
            if not _paste_front(p.get("hwnd"), text):
                return _NO_FOCUS.format(t=got[:40])
            return f"✅ '{got[:40]}': {text[:40]}"
        if p.get("hwnd"):
            return "⛔ Não consegui confirmar a janela indicada; não procurei outro documento."
        # Documento em branco garantido por blank_document: digita NELE
        doc = getattr(self, "_doc_hwnd", None)
        if p.get("require_untitled") and doc:
            got = _activate_hwnd(doc)
            self._doc_hwnd = None
            if got and _is_blank_doc(got):
                self._note_written(doc)
                if not _paste_front(doc, text):
                    return _NO_FOCUS.format(t=got[:40])
                return f"✅ '{got[:40]}': {text[:40]}"
            return "⛔ O documento em branco deixou de estar confirmado."
        search = title.lower()
        for _ in range(8):
            try:
                for w in gw.getAllWindows():
                    if search in w.title.lower() and w.visible and w.title and not is_our_browser(w.title):
                        if p.get("require_untitled") and not _is_blank_doc(w.title):
                            continue   # nunca digitar num documento que o usuario ja tinha aberto
                        self._note_written(w._hWnd)
                        if not _paste_front(w._hWnd, text):
                            return _NO_FOCUS.format(t=w.title[:40])
                        return f"✅ '{title[:40]}': {text[:40]}"
            except: pass
            time.sleep(0.4)
        return f"❌ Janela: '{title}'"

    def _blank_document(self, p):
        """Garante um documento NOVO e sem alteracoes NA JANELA DO APP antes de digitar.
        O Bloco de Notas do Win11 (com abas) reabre o ultimo documento; e a janela da
        frente logo apos abrir pode nem ser o app. Por isso: acha a janela pelo titulo,
        traz para frente e, se a aba ativa nao for nova, abre uma (Ctrl+N)."""
        if self.dry_run: return "[SIM] Documento em branco"
        from core.observer import _app_window
        key = p.get("app", "notepad")
        found = None
        for _ in range(12):
            if p.get("require_target"):
                candidate = getattr(self, "_target_hwnd", None)
                if candidate in _app_windows(key):
                    found = (candidate, _window_title(candidate))
            else:
                found = _app_window(key)
            if found:
                break
            time.sleep(0.5)
        if not found:
            return f"❌ A janela do {key} não abriu"
        hwnd = found[0]
        if not p.get("require_target") and not _is_blank_doc(found[1]):
            # Ja existe uma janela DESTE app em branco? usa ela (nada de Ctrl+N a mais)
            suffix = found[1].rsplit(" - ", 1)[-1].strip().lower()
            try:
                blank = next((w for w in gw.getAllWindows()
                              if w.title.rsplit(" - ", 1)[-1].strip().lower() == suffix
                              and _is_blank_doc(w.title)), None)
            except Exception:
                blank = None
            if blank is not None:
                hwnd = blank._hWnd
        title = _activate_hwnd(hwnd) or _window_title(hwnd) or found[1]
        if not _is_blank_doc(title) and " - " not in title and key in ("excel", "word", "powerpoint"):
            # Tela inicial do Office ("Excel", sem documento): Esc fecha a tela e abre o
            # documento em branco (o Ctrl+N nessa tela nem sempre funciona)
            _activate_hwnd(hwnd)
            pyautogui.press("escape")
            for _ in range(10):
                time.sleep(0.3)
                again = _app_window(key)
                if again and _is_blank_doc(again[1]):
                    hwnd, title = again
                    break
        if p.get("require_new") or not _is_blank_doc(title):
            if not _activate_hwnd(hwnd) or not _is_front(hwnd):
                return "⛔ A janela do editor não ficou em primeiro plano."
            before = set(_app_windows(key))
            from core.desktop_identity import selected_tab
            prior_tab = selected_tab(hwnd) if p.get("require_new") else None
            pyautogui.hotkey("ctrl", "n")
            # New-document effects are not retried. Wait for a delayed tab or window.
            for _ in range(12):
                time.sleep(0.3)
                title = _window_title(hwnd)
                if _is_blank_doc(title):
                    if not p.get("require_new"):
                        break
                    current_tab = selected_tab(hwnd)
                    if prior_tab and current_tab and current_tab != prior_tab:
                        break
                new_windows = set(_app_windows(key)) - before
                if len(new_windows) == 1:
                    candidate = next(iter(new_windows))
                    candidate_title = _window_title(candidate)
                    if _is_blank_doc(candidate_title):
                        hwnd, title = candidate, candidate_title
                        _activate_hwnd(hwnd)
                        break
            else:
                return "⛔ A criação de uma aba em branco ficou sem confirmação. Não repeti o atalho."
        if not _is_blank_doc(title):
            return (f"⛔ Não consegui um documento em branco (ativo: '{title[:40]}'). "
                    "Não vou digitar em documento existente.")
        self._doc_hwnd = hwnd
        if key == "notepad":
            from core.desktop_identity import selected_tab
            self._rebind_tab(hwnd, selected_tab(hwnd))
        return f"✅ Documento em branco: {title[:40]}"

    # === FOCUS ===
    def _focus_window(self, p):
        title = p.get("title","")
        if self.dry_run: return f"[SIM] {title}"
        got = _activate_hwnd(p.get("hwnd"))
        if got and _is_front(p.get('hwnd')):
            self._target_hwnd = p['hwnd']
            return f"🎯 {got[:40]}"
        if not title:
            return '⛔ Focar exige titulo ou handle confirmado.'
        # Apps pesados (Obsidian, Teams, Spotify) levam alguns segundos para criar a janela
        try:
            limit = min(float(p.get("timeout", 8)), 20.0)
        except (TypeError, ValueError):
            limit = 8.0
        end, seen = time.time() + limit, ""
        while time.time() < end:
            try:
                for w in gw.getAllWindows():
                    if title.lower() in w.title.lower() and w.visible and w.title and not is_our_browser(w.title):
                        seen = w.title
                        if _bring_to_front(w._hWnd):
                            self._target_hwnd = w._hWnd
                            time.sleep(0.2)
                            return f"🎯 {w.title[:40]}"
            except Exception:
                pass
            stop = getattr(self, "should_stop", None)
            if stop and stop():
                break
            time.sleep(0.4)
        if seen:
            return _NO_FOCUS.format(t=seen[:40]).replace("Nada foi digitado (para não escrever em outro app).",
                                                        "A janela existe, mas ficou atrás.")
        return f"❌ A janela '{title}' não apareceu em {limit:.0f}s"

    # === VISION ===
    def _ensure_app_focus(self):
        """Fail closed: never guess an unrelated foreground window."""
        hwnd = getattr(self, '_target_hwnd', None)
        return bool(hwnd and _bring_to_front(hwnd) and _is_front(hwnd))

    def _vision_request_window(self):
        """Usa a janela à frente somente se corresponder ao único app nomeado no pedido."""
        from core.lexicon import get_lexicon
        from core.observer import APP_TITLES, _foreground
        apps = {target for _, target in get_lexicon().apps_in(getattr(self, "authorized_task", ""))}
        if len(apps) != 1:
            return None
        app = apps.pop()
        if not app.startswith("app:"):
            return None
        hints = APP_TITLES.get(app.removeprefix("app:"), ())
        front = _foreground()
        if front and any(hint in front[1].lower() for hint in hints):
            return front[0]
        return None

    def _effect_at_point(self, x, y, action: str = "vision_click", description: str = "") -> str:
        """Porta de efeito para um clique por coordenada: '' segue; texto = pergunta/recusa."""
        from core.action_risk import label_risk
        names = names_at_point(x, y)
        hits = [(label_risk(n), n) for n in names]
        kind, label = next(((k, n) for k, n in hits if k), (None, ""))
        if not kind:
            kind, label = label_risk(description), description
        if not kind:
            return ""
        def target():
            state = _uia_point_state(x, y)
            if state is None:
                return None
            return (x, y, _effect_window(), state,
                    [_stable_window_label(n) for n in names_at_point(x, y)])
        return self._authorize_ui(kind, action, label, target=target)

    def _vision_click(self, p, *, structured=False):
        desc = p.get("description","")
        if self.dry_run: return f"[SIM] {desc}"
        if not self.vision: return "⚠️ Sem visão"

        if p.get('hwnd'):
            self._target_hwnd = p['hwnd']
        elif not getattr(self, "_target_hwnd", None):
            self._target_hwnd = self._vision_request_window()
        if not self._ensure_app_focus():
            return '⛔ Janela alvo nao confirmada para visao.'

        # Tenta até 2 vezes
        for attempt in range(2):
            r = self.vision.find_element(desc)
            if r.get("error") or not r.get("found"):
                if attempt == 0:
                    time.sleep(1)  # espera e tenta de novo
                    continue
                message = f"❌ {desc}: {r.get('reason', r.get('message','não encontrado'))}"
                if structured:
                    return {"success": False, "status": "failed", "effect_started": False, "result": message}
                return message

            x, y, c = r.get("x",0), r.get("y",0), r.get("confidence",0)

            # PROTEÇÃO: se Y está na zona da taskbar (últimos 50px), rejeita
            sw, sh = pyautogui.size()
            if not (0 <= x < sw and 0 <= y <= sh - 60):
                if attempt == 0:
                    time.sleep(1); continue
                return f"⚠️ Coordenada na taskbar ({x},{y}) — elemento errado"

            local_text = r.get("method") == "ocr_local"
            if not local_text and c < MIN_VISION_CONFIDENCE:
                if attempt == 0: time.sleep(1); continue
                return f"⚠️ Confiança muito baixa: {c:.0%}"

            # O efeito vem do elemento REAL sob o ponto (UIA), nao da descricao escrita pelo modelo:
            # "botao azul no canto" podia ser o Enviar e passava sem confirmacao.
            terminal = getattr(self, "should_stop", None)
            before = _effect_window()
            if not before[0] or before[0] != getattr(self, "_target_hwnd", None) or _point_window(x, y) != before[0]:
                return EFFECT_STOP + "Janela alvo não confirmada antes do clique."
            point_before = _uia_point_state(x, y)
            if point_before is None:
                return EFFECT_STOP + "Controle não identificado. Observe a janela novamente."
            ask = self._effect_at_point(x, y, description=desc)
            if ask:
                return EFFECT_STOP + ask
            human_move(x, y)
            time.sleep(0.15)
            still_current = p.get("_still_current")
            if (_effect_window() != before or _point_window(x, y) != before[0] or (callable(terminal) and terminal())
                    or (point_before is not None and _uia_point_state(x, y) != point_before)
                    or (callable(still_current) and not still_current())):
                return EFFECT_STOP + "A janela mudou ou a execução foi cancelada."
            pyautogui.click()
            time.sleep(0.4)
            return f"👁️ ({x},{y}) [OCR local]" if local_text else f"👁️ ({x},{y}) [{c:.0%}]"

        return f"❌ Falhou após 2 tentativas: {desc}"

    # === NAVEGADOR DO USUARIO (UIA) ===
    def _browser_click(self, p):
        """Clica num link da pagina aberta: UIA (texto/URL reais) -> visao conferida."""
        desc = p.get("description", "") or p.get("target", "")
        if self.dry_run: return f"[SIM] Clicar no navegador: {desc}"
        if not desc: return "❌ Descrição do link vazia"
        try:
            from core import browser_uia
        except ImportError:
            return "❌ UIA do navegador indisponível"
        r = browser_uia.click(desc, authorize=lambda name, identity: self._authorize_resolved_click(
            "browser_click", desc, name, identity))
        if r.get("ok") and not r.get("destination_verified"):
            return {"success": False, "status": "uncertain", "effect_started": True,
                    "result": "Clique enviado. Destino não confirmado. Não repeti o clique."}
        if r.get("ok"):
            result = f"✅ Link '{r.get('name','')[:60]}' → {r.get('url','')[:90]} [UIA {r.get('method','')}]"
            return {"success": True, "verified": r.get("destination_verified") is True, "result": result}
        if r.get("blocked"):
            return EFFECT_STOP + r["error"]
        if r.get("effect_started") is not False:
            return {"success": False, "status": "uncertain", "effect_started": True, "result": r["error"]}
        # Visao como ultimo recurso, mas CONFERIDA: sem mudanca de pagina = falha
        win = browser_uia.browser_window() if r.get("hwnd") else None
        if win is None or win.handle != r["hwnd"]:
            return {"success": False, "status": "failed", "effect_started": False, "result": r["error"]}
        before = browser_uia._signature(win) if win else None
        vdesc = desc if "navegador" in desc else desc + " (dentro da pagina do navegador)"
        res = self._vision_click({"description": vdesc, "hwnd": win.handle,
                                  "_still_current": lambda: browser_uia._signature(win) == before},
                                 structured=True)
        if isinstance(res, dict):
            return res
        if res.startswith("👁️") and win is not None:
            if browser_uia.wait_change(win, before):
                return {"success": False, "status": "uncertain", "effect_started": True,
                        "result": "A página mudou após o clique, mas o destino não foi confirmado. Não repeti a ação."}
            return {"success": False, "status": "uncertain", "effect_started": True,
                    "result": f"⚠️ Clique por visão sem mudança observada: {desc[:60]}"}
        return res

    def _browser_task(self, p):
        """Objetivo livre em qualquer site: o piloto le a pagina, age e confere, turno a turno."""
        goal = p.get("goal") or p.get("task", "")
        if self.dry_run: return f"[SIM] Piloto do navegador: {goal}"
        if not goal: return "❌ Objetivo vazio"
        try:
            from core import persistence
            from core.browser_pilot import MAX_SECONDS, MAX_TURNS, BrowserPilot, format_result
        except Exception as e:
            return f"⚠️ Piloto do navegador indisponível: {e}"
        hints = "" if p.get("read_only") else _brain_hints("WEB", goal)
        pilot = BrowserPilot(vision_click=self._vision_click,
                             should_stop=getattr(self, "should_stop", None),
                             on_progress=getattr(self, "on_progress", None),
                             authorize_ui=self._authorize_ui,
                             request=getattr(self, "authorized_task", "") or "",
                             persist=None if p.get("read_only") is True else
                             persistence.configured(MAX_TURNS, MAX_SECONDS))
        if p.get("read_only") is True and p.get("research") is True:
            from core.web_research import run_research
            from core.web_read import literal_research_plan
            original = getattr(self, "authorized_task", "") or ""
            admitted = literal_research_plan(original)
            if admitted is None and self._own_words(p.get("query"), original):
                # Pergunta roteada para a Web: o termo é a fala da pessoa, sem nada que o modelo ou uma página pôs
                admitted = {"subtasks": [{"agent": "WEB", "params": {"action_type": "research", "query": p["query"]}}]}
            if admitted is None:
                return {"success": False, "verified": False, "status": "rejected",
                        "result": "Esta pesquisa precisa estar especificada no pedido original da pessoa."}
            research_nodes = [sub for sub in admitted["subtasks"]
                              if sub.get("agent") == "WEB" and sub.get("params", {}).get("action_type") == "research"]
            if len(research_nodes) != 1:
                return {"success": False, "verified": False, "status": "rejected",
                        "result": "Não consegui vincular a pesquisa à etapa autorizada do pedido."}
            selected = research_nodes[0]["params"]
            r = run_research(original, urls=selected.get("urls") or [], query=selected.get("query") or "",
                             should_stop=pilot.should_stop, on_progress=pilot.on_progress)
        elif p.get("read_only") is True:
            from core.web_read import read_page
            r = read_page(pilot, goal, p.get("start_url", ""), request=getattr(self, "authorized_task", "") or "")
        else:
            r = pilot.run(goal, p.get("start_url", ""), hints, resume=p.get("resume"))
        self.last_say = r.get("say", "")
        if p.get("read_only") is True:
            return {"success": r.get("ok") is True, "verified": False,
                    "status": "succeeded" if r.get("ok") is True else "cancelled" if r.get("status") == "cancelled" else "failed",
                    "result": format_result(r), "reading": r.get("reading", {}), "web_sources": r.get("web_sources", []),
                    "answer": r.get("answer", ""),                      # o texto sem o relatório de leitura
                    # Pesquisa lê em navegador próprio: falhar não é "pode ter funcionado" (01/01/2027)
                    **({"effect_started": False} if p.get("research") is True else {})}
        return self._pilot_step(r)

    @staticmethod
    def _own_words(query, original) -> bool:
        from core.web_read import own_words_query
        asked = " ".join(str(query or "").split())
        return bool(asked) and own_words_query(asked) == asked and asked in " ".join(original.split())

    @staticmethod
    def _pilot_step(r):
        """Desfecho do piloto -> resultado do passo. O estado vai no campo próprio, nunca só no prefixo do texto."""
        from core.browser_pilot import format_result
        status = r["status"]
        if status in ("done", "fail", "ask_user", "cancelled") and not r.get("user_message"):
            return format_result(r)
        told = {"user_message": r["user_message"]} if r.get("user_message") else {}
        if status in ("uncertain", "partial"):
            told["effect_started"] = True
        return {"success": False, "status": "failed" if status == "fail" else status,
                "result": r["result"] if status in ("uncertain", "partial", "fail") else format_result(r), **told}

    def kept(self, action: str, params: dict) -> str:
        """Motivo para não mudar um arquivo que a pessoa mandou preservar antes nesta conversa ('' = pode).

        A fala estava na conversa e o modelo pequeno movia o arquivo assim mesmo: quem faz valer é o executor. Citar o
        arquivo no pedido de agora é a decisão mais nova. Vale no modelo local; o de API recebe as falas na conversa."""
        from core.file_contracts import named
        earlier, task = getattr(self, "earlier", None) or (), getattr(self, "authorized_task", "") or ""
        key = {"move_file": "source", "write_file": "path", "append_text": "path", "replace_text": "path"}.get(action)
        lasting = getattr(self, "lasting", None) or ()
        if not (earlier or lasting) or not (key or action == "organize_folder"):
            return ""
        path = os.path.expandvars(os.path.expanduser(str(params.get(key or "path") or "")))
        try:
            paths = [path] if key else [os.path.join(path, name) for name in os.listdir(path)]
        except OSError:
            return ""
        from core.ai_client import _chosen
        from core.config import get_config
        from core.local_helper import standing_order
        from core.provider_registry import provider_of
        model = _chosen(get_config().get_model("file"))
        if not provider_of(model).local:
            # Com API ou assinatura a ordem vale igual: quem relê a fala é o modelo deste computador
            from core.chat_response import platform_model
            model = platform_model(get_config())
        if not model or not provider_of(model).local:
            return ""
        for path in paths:
            name = os.path.basename(path.rstrip("\\/"))
            if not os.path.lexists(path) or named(name, task) or (getattr(self, "effect_scope", None), path) in self._freed:
                continue
            try:
                order, said = standing_order(name, [*(s for s in lasting if _speaks_of(s, path)), *earlier], model)
            except Exception:
                order, said = "duvida", "(não consegui reler a conversa)"
            ask = getattr(self, "confirm_effect", None)
            if order == "duvida" and callable(ask) and ask(f"Você já tinha falado de {name}: «{said[:160]}». Posso mudar esse arquivo?") is True:
                self._freed.add((getattr(self, "effect_scope", None), path))
            elif order:
                return (f"A pessoa pediu antes: «{said[:200]}». {name} fica como está. Faça o resto sem esse arquivo e conte "
                        "que ele ficou de fora por isso.")
        return ""

    def _work_task(self, p):
        """Arquivos e código: o modelo age um passo de cada vez, vendo o resultado (core/work_loop)."""
        if self.dry_run: return "[SIM] Trabalhar nos arquivos"
        from core.work_loop import WorkLoop
        result = WorkLoop(self, getattr(self, "authorized_task", "") or "",
                          getattr(self, "conversation", ()) or (), goal=str(p.get("goal") or "")).run()
        self.last_say = result["result"] if result["success"] else ""
        return result

    def effects_done_in(self, scope) -> list:
        """Efeitos confirmados e feitos na tarefa `scope` (vazio se a tarefa e outra)."""
        if scope is None or getattr(self, "_effects_scope", object()) != scope:
            return []
        return list(getattr(self, "_effects_done", []))

    def _authorize_ui(self, kind, action, label="", *, target=None):
        """Porta de efeito para passos e pilotos. '' segue; texto = pergunta de confirmacao."""
        if not kind:
            return ""
        from core.action_risk import authorize_once, requested, _record
        # Efeitos ja feitos NESTA tarefa (o controller troca effect_scope a cada tarefa)
        scope = getattr(self, "effect_scope", None) or getattr(self, "authorized_task", "")
        if getattr(self, "_effects_scope", object()) != scope:
            self._effects_scope, self._effects_done = scope, []
        confirm_effect = getattr(self, "confirm_effect", None)
        from core.action_risk import mode
        policy = mode()
        task = getattr(self, "authorized_task", "") or ""
        task_id = getattr(self, "effect_scope", "")
        session_id = getattr(self, "effect_session", "")
        agent = getattr(self, "current_agent", "")
        if not callable(confirm_effect) and policy == "enforce":
            return authorize_once(kind, self._effects_done, task=task,
                                  agent=getattr(self, "current_agent", ""), action=action, label=label,
                                  current=policy, accept_inline=False)
        expires = time.monotonic() + 180
        def binding():
            import json
            resource = target() if target else None
            if target and resource is None:
                raise ValueError("Alvo indisponível")
            return json.dumps([scope, getattr(self, "effect_scope", ""), getattr(self, "effect_session", ""),
                               getattr(self, "current_agent", ""), getattr(self, "authorized_task", ""),
                               action, kind, label, mode(),
                               resource], sort_keys=True)

        try:
            bound = binding()
        except (ValueError, TypeError, OSError):
            return "Não foi possível identificar o alvo do efeito."
        # O caminho interativo usado pelo Controller e pelos pilotos exige uma trilha
        # durável própria para CADA tentativa, inclusive quando a política está em shadow/off.
        from core.task_ledger import get_ledger
        from uuid import uuid4
        effect_id = uuid4().hex

        def persist(phase):
            journal.effect(task_id, effect_id, phase, agent=agent, action=action, kind=kind,
                           session_id=session_id, policy=f"effects-v1:{policy}")

        try:
            journal = get_ledger()
            persist("intent")
        except Exception:
            return "Registro durável indisponível. O efeito sensível foi bloqueado antes de executar."
        stop = getattr(self, "should_stop", None)
        if callable(stop) and stop():
            return "Tarefa cancelada antes do efeito."
        done = list(self._effects_done)
        ask = authorize_once(kind, done, task=task,
                             agent=getattr(self, "current_agent", ""), action=action, label=label,
                             current=policy, accept_inline=False)
        if ask and callable(confirm_effect):
            approved = confirm_effect(ask)
            stop = getattr(self, "should_stop", None)
            approved = approved and time.monotonic() < expires and not (callable(stop) and stop())
            if approved:
                try:
                    approved = binding() == bound
                except (ValueError, TypeError, OSError):
                    approved = False
            try:
                persist("approved" if approved else "declined")
            except Exception:
                return "Registro durável indisponível. O efeito sensível foi bloqueado antes de executar."
            _record({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "agent": getattr(self, "current_agent", ""),
                     "action": action, "kind": kind, "requested": requested(kind, task),
                     "task_id": getattr(self, "effect_scope", None),
                     "decision": "approved_once" if approved else "declined"})
            if approved:
                if callable(stop) and stop():
                    return "Tarefa cancelada antes do efeito."
                if kind not in self._effects_done:
                    self._effects_done.append(kind)
                return ""
            return "Ação não autorizada. A execução foi interrompida antes desse efeito."
        if not ask:
            try:
                stop = getattr(self, "should_stop", None)
                if (callable(stop) and stop()) or binding() != bound or time.monotonic() >= expires:
                    persist("cancelled")
                    return "Tarefa cancelada ou alvo alterado antes do efeito."
                persist("approved")
            except Exception:
                return "Registro durável indisponível. O efeito sensível foi bloqueado antes de executar."
            self._effects_done = done
        return ask

    def _app_task(self, p):
        """Objetivo livre dentro de uma janela de app ja aberta (piloto de apps)."""
        goal = p.get("goal", "")
        if self.dry_run: return f"[SIM] Piloto do app: {goal}"
        if not goal: return "❌ Objetivo vazio"
        from core import persistence
        from core.app_pilot import MAX_SECONDS, MAX_TURNS, AppPilot
        hwnd, title = p.get("hwnd"), p.get("title", "")
        if not hwnd and p.get("app"):
            # App recem-aberto pela rotina: acha a janela pelo titulo esperado
            from core.observer import _app_window
            for _ in range(12):
                found = _app_window(p["app"])
                if found:
                    hwnd, title = found
                    break
                time.sleep(0.5)
            if not hwnd:
                return f"❌ Não achei a janela do {p['app']} para continuar"
        pilot = AppPilot(vision_click=self._vision_click,
                         should_stop=getattr(self, "should_stop", None),
                         on_progress=getattr(self, "on_progress", None),
                         authorize_ui=self._authorize_ui,
                         request=getattr(self, "authorized_task", "") or "",
                         persist=persistence.configured(MAX_TURNS, MAX_SECONDS))
        bound = getattr(self, "document_tabs", {}).get(hwnd) if hwnd else None
        before_tab = None
        if bound:
            from core.desktop_identity import selected_tab
            before_tab = selected_tab(hwnd)
        r = pilot.run(goal, hwnd, title, hints=_brain_hints("DESKTOP", goal))
        self.last_say = r.get("say", "")
        if bound and r.get("status") == "done" and r.get("trail"):
            from core.desktop_identity import selected_tab
            after_tab = selected_tab(hwnd)
            if after_tab and before_tab and after_tab != before_tab:
                self._rebind_tab(hwnd, after_tab)
        return self._pilot_step(r)

    def _browser_read(self, p):
        """Le titulo, URL, texto e links da pagina aberta no navegador do usuario."""
        if self.dry_run: return "[SIM] Ler página do navegador"
        expected_url = p.get("_expected_url", "")
        try:
            from core import browser_uia
            max_chars = max(1, min(12000, int(p.get("max_chars", 1500))))
            options = {"expected_url": expected_url, "view": p.get("_read_view", "document"),
                       "expected_window": p.get("_read_window")} if expected_url else {}
            r = browser_uia.read(max_chars=max_chars, **options)
        except Exception as e:
            return f"⚠️ Leitura do navegador indisponível: {e}"
        if not r.get("ok"):
            if r.get("target_changed"):
                return {"success": False, "status": "rejected", "result": r["error"]}
            return f"⚠️ {r.get('error','')}"
        if r.get("blocked"):
            return {"success": False, "status": "rejected", "result": r["blocked"]}
        if expected_url and r["url"] != expected_url:
            return {"success": False, "status": "rejected", "result": "Leitura fora da URL pedida."}
        if expected_url and not r["text"].strip():
            return {"success": False, "status": "failed", "effect_started": False,
                    "failure_reason": "web_empty", "observed_url": r["url"],
                    "observed_window": r.get("window"), "result": "Página sem texto observado."}
        marker = p.get("_expected_text")
        if expected_url and marker and " ".join(marker.split()) not in " ".join(r["text"].split()):
            return {"success": False, "status": "failed", "effect_started": False,
                    "failure_reason": "web_marker_missing", "observed_url": r["url"],
                    "observed_window": r.get("window"), "result": "Trecho pedido ausente na leitura observada."}
        text = browser_uia.format_read_result(r)
        if not expected_url:
            return text
        return {"success": True, "verified": True, "result": text,
                "evidence": {"verifier": "browser_uia_url_and_text", "url": r["url"], "window": r.get("window")}}

    def _open_path(self, p):
        """Abre pasta/arquivo direto (sem digitar no menu Iniciar). Nunca executa programas."""
        from core.paths import resolve_path, is_network_path, OPEN_REFUSED_EXT, launch_extension, is_alternate_stream
        raw = p.get("path", "")
        if re.match(r"^ms-settings:[\w-]*$", raw.strip()):
            # Paginas das Configuracoes do Windows (esquema fixo e seguro)
            if self.dry_run: return f"[SIM] Abrir {raw}"
            if not open_as_person(raw.strip()):
                os.startfile(raw.strip())
            time.sleep(1.2)
            return f"⚙️ Configurações do Windows abertas ({raw.strip()})"
        from core.obsidian_vaults import URI_PATTERN
        if re.match(URI_PATTERN, raw.strip()):
            if self.dry_run: return f"[SIM] Abrir {raw}"
            if not open_as_person(raw.strip()):
                os.startfile(raw.strip())
            return "📓 Cofre do Obsidian solicitado"
        if re.match(r"^https?://", raw.strip()):
            if self.dry_run: return f"[SIM] Abrir {raw}"
            import webbrowser
            exe = self.default_browser_executable()
            if not (exe and open_as_person(raw.strip(), exe)):
                webbrowser.open(raw.strip())
            return f"🌐 {raw.strip()}"
        path = resolve_path(raw)
        if not path: return "❌ Caminho vazio"
        if is_network_path(raw) or is_network_path(path):
            # antes de os.path.exists: so consultar o caminho ja autentica no servidor remoto
            return "⛔ Não abro caminhos de rede (\\\\servidor\\...) por aqui."
        if not os.path.exists(path): return f"❌ Caminho não existe: {path}"
        if is_alternate_stream(path): return "⛔ Caminho com fluxo alternativo (:) recusado."
        if os.path.isfile(path) and launch_extension(path) in OPEN_REFUSED_EXT:
            return f"⛔ Não abro executáveis/scripts por aqui: {os.path.basename(path)}"
        if self.dry_run: return f"[SIM] Abrir {path}"
        if not open_as_person(path):
            os.startfile(path)
        if path.lower().endswith((".htm", ".html")):
            from core import browser_uia
            from urllib.request import url2pathname
            from urllib.parse import urlsplit
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                win = browser_uia.browser_window()
                url = browser_uia.current_url(win) if win else ""
                parsed = urlsplit(url)
                if (parsed.scheme == "file" and not parsed.netloc and _is_front(win.handle)
                        and os.path.normcase(url2pathname(parsed.path)) == os.path.normcase(path)
                        and browser_uia.current_url(win) == url):
                    return {"success": True, "verified": True, "result": f"Site aberto em {path}",
                            "evidence": {"url": url, "hwnd": win.handle}}
                time.sleep(.15)
            return {"success": False, "status": "uncertain", "effect_started": True,
                    "result": "Abertura solicitada. Não confirmei o arquivo na aba ativa e não repeti a ação."}
        time.sleep(1)
        return f"📂 {path}"

    def _open_in_editor(self, p):
        """Abre uma pasta (ou arquivo) no VS Code passando o caminho ao editor: sem digitar no dialogo
        de abrir pasta, que gastava o limite de acoes. So pastas e arquivos que existem; nunca executaveis."""
        from core.paths import resolve_path, is_network_path, EXECUTABLE_EXT, launch_extension, is_alternate_stream
        raw = str(p.get("path", ""))
        path = resolve_path(raw)
        if not path: return "❌ Caminho vazio"
        if is_network_path(raw) or is_network_path(path):
            return "⛔ Não abro caminhos de rede (\\\\servidor\\...) por aqui."
        if not os.path.exists(path): return f"❌ Caminho não existe: {path}"
        if is_alternate_stream(path): return "⛔ Caminho com fluxo alternativo (:) recusado."
        if os.path.isfile(path) and launch_extension(path) in EXECUTABLE_EXT:
            return f"⛔ Não abro executáveis/scripts por aqui: {os.path.basename(path)}"
        exe = vscode_exe()
        if not exe: return "❌ VS Code não encontrado neste computador"
        if self.dry_run: return f"[SIM] Abrir {path} no VS Code"
        subprocess.Popen([exe, path], close_fds=True, **person_popen())
        time.sleep(1.5)
        return f"🧩 {os.path.basename(path.rstrip(os.sep)) or path} aberto no VS Code"

    def _ext_code_task(self, p):
        """Claude Code ou Codex trabalhando na pasta escolhida pela pessoa (core/coding_agents.py). O progresso
        vai linha a linha para a tela e o registro; Parar e o atalho matam o processo (Job Object)."""
        from core.coding_agents import run
        return run(p.get("tool", ""), p.get("prompt", ""), p.get("folder", ""),
                   on_progress=getattr(self, "on_progress", None), should_stop=getattr(self, "should_stop", None))

    def _vision_type(self, p, *, hwnd=None):
        desc, text = p.get("description",""), p.get("text","")
        if self.dry_run: return f"[SIM]"
        if not self.vision: return "⚠️ Sem visão"
        if not text: return "❌ Texto vazio"

        if hwnd is None:
            hwnd = getattr(self, "_target_hwnd", None) or self._vision_request_window()
        if not hwnd or not _bring_to_front(hwnd) or not _is_front(hwnd) or _shell_surface(hwnd):
            return '⛔ Janela alvo nao confirmada para digitacao.'

        stopped = getattr(self, "should_stop", None) or (lambda: False)
        for attempt in range(2):
            if stopped():
                return {"success": False, "status": "cancelled", "result": "Tarefa cancelada."}
            r = self.vision.find_element(desc)
            if r.get("error") or not r.get("found"):
                if attempt == 0: time.sleep(1); continue
                return f"❌ {desc}"

            x, y, c = r.get("x",0), r.get("y",0), r.get("confidence",0)

            # PROTEÇÃO taskbar
            sw, sh = pyautogui.size()
            if not (0 <= x < sw and 0 <= y <= sh - 60):
                if attempt == 0: time.sleep(1); continue
                return f"⚠️ Campo na taskbar ({x},{y})"

            if r.get("method") != "ocr_local" and c < MIN_VISION_CONFIDENCE:
                if attempt == 0: time.sleep(1); continue
                return f"⚠️ Confiança: {c:.0%}"

            if _point_window(x, y) != hwnd:
                return EFFECT_STOP + "Campo está fora da janela alvo."
            from core.uia_driver import paste_edit
            try:
                from pywinauto import Desktop
                field = Desktop(backend="uia").from_point(int(x), int(y))
                outcome = paste_edit(hwnd, field, text, stopped)
            except Exception:
                return EFFECT_STOP + "Campo de edição não pôde ser identificado."
            if outcome.get("effect_started"):
                return {"success": False, "status": "uncertain", "result": outcome["error"]}
            if not outcome["success"]:
                return EFFECT_STOP + outcome["error"]
            return f"👁️ ({x},{y}): '{text[:40]}' [{c:.0%}]"

        return f"❌ Falhou após 2 tentativas: {desc}"

    def _vision_analyze(self, p):
        if not self.vision: return "⚠️"
        r = self.vision.analyze_screen(); self.vision.restore_browser()
        return f"👁️ {r.get('screen_description','')}" if not r.get("error") else f"❌"

    def _vision_verify(self, p):
        if not self.vision: return "⚠️"
        r = self.vision.verify_state(p.get("expected","")); self.vision.restore_browser()
        return f"{'✅' if r.get('verified') else '❌'} {r.get('actual_state','')}" if not r.get("error") else "❌"


    # === CONTROL ===
    def _close_app(self, p):
        name = str(p.get('app_name') or '').strip().lower()
        if not name:
            return '⛔ Aplicativo alvo ausente.'
        window = gw.getActiveWindow()
        if not window or name not in (window.title or '').lower():
            return '⛔ A janela ativa nao corresponde ao aplicativo solicitado.'
        if not _bring_to_front(window._hWnd) or not _is_front(window._hWnd):
            return '⛔ Nao foi possivel confirmar a janela alvo.'
        pyautogui.hotkey('alt', 'f4')  # preserve native save/confirmation dialogs; never terminate processes
        return {'success': True, 'verified': False, 'result': 'Fechamento solicitado; confirme eventuais dialogos do aplicativo.'}


    def _type_text(self, p):
        text = p.get("text","")
        hwnd = p.get('hwnd') or getattr(self, '_doc_hwnd', None) or getattr(self, '_target_hwnd', None)
        if not hwnd or not _bring_to_front(hwnd) or not _is_front(hwnd):
            return '⛔ Digitar exige uma janela alvo confirmada.'
        if _shell_surface(hwnd):
            return '⛔ Execucao de comandos por digitacao desativada.'
        try:
            from core.clipboard import paste_text
            typed = " ".join(str(text).split())
            return self._seen_step(
                lambda: paste_text(text), f"Digitado: {text[:60]}",
                lambda before, after: bool(typed) and after != before and typed in " ".join(str(after[3]).split()))
        except Exception:
            return {"success": False, "status": "uncertain", "effect_started": True,
                    "result": "Colagem tentada. Texto não confirmado. Não repeti a digitação."}

    @staticmethod
    def _seen_step(send, said, shows):
        """Prova do passo de teclado: o elemento em foco antes e depois. Vista, o plano segue; sem ela, o passo
        fica sem confirmação. Em nenhum caso vira "conferido": isso é de quem relê o resultado pedido."""
        from core.browser_uia import focused_state
        before = focused_state()
        send()
        time.sleep(0.4)
        after = focused_state()
        if before is not None and after is not None and shows(before, after):
            return {"success": True, "effect_started": True, "seen": True, "result": said}
        return said

    def _media(self, p):
        """Tocar, pausar ou trocar de faixa, com o estado conferido no Windows (core/media_session)."""
        from core import media_session
        do = str(p.get("do") or "").lower()
        if do not in _MEDIA_SAID:
            return self._refuse(f"❌ Comando de mídia desconhecido: {do[:20]}", "Não entendi o que fazer com a música.")
        try:
            got = media_session.control(do, str(p.get("app") or ""))
        except media_session.MediaUnavailable as error:
            return {"success": False, "status": "uncertain", "effect_started": True,
                    "result": f"Não consegui falar com o controle de mídia do Windows ({error})."}
        done, already = _MEDIA_SAID[do]
        if got["ok"]:
            return {"success": True, "verified": True, "player": got["app"], "result": done if got["sent"] else already}
        if got["reason"] == "sem_player":
            return self._refuse("❌ Nenhum player de mídia aberto.",
                                "Não encontrei nenhum programa tocando ou com música pausada.")
        return {"success": False, "status": "uncertain" if got["sent"] else "failed", "effect_started": got["sent"],
                "result": "Mandei o comando, mas o player não confirmou a mudança." if got["sent"]
                else "O player recusou o comando."}

    def _sound_key(self, key):
        """Volume e mudo: aperta a tecla e lê o volume do Windows antes e depois."""
        from core.media_session import MediaUnavailable, sound
        try:
            before = sound()
        except MediaUnavailable:
            before = None
        pyautogui.hotkey(key)
        if before is None:
            return f"⌨️ {key}"
        for _ in range(10):
            time.sleep(0.05)
            now = sound()
            if now != before:
                break
        limit = key == "volumeup" and now[0] >= 0.999 or key == "volumedown" and now[0] <= 0.001
        if now == before and not limit:
            return f"⌨️ {key}"
        said = "Sem som" if now[1] else f"Volume em {round(now[0] * 100)}%"
        return {"success": True, "verified": True, "result": said}

    def _hotkey(self, p):
        keys = p.get("keys",[])
        if isinstance(keys,str): keys = [k.strip() for k in keys.split("+")] if "+" in keys else [keys]
        from core.action_risk import norm_keys
        if set(norm_keys(keys)) not in _SYSTEM_HOTKEYS:
            expected = getattr(self, "_target_hwnd", None) or self._vision_request_window()
            if not expected or not _is_front(expected):
                return EFFECT_STOP + "Janela do atalho não confirmada."
        if len(keys) == 1 and str(keys[0]).lower() in _SOUND_KEYS:
            return self._sound_key(str(keys[0]).lower())
        try:
            return self._seen_step(lambda: pyautogui.hotkey(*keys), f"⌨️ {'+'.join(keys)}",
                                   lambda before, after: after != before)
        except Exception as e: return f"❌ {e}"

    def _click(self, p):
        try: x,y = int(p.get("x",0)),int(p.get("y",0))
        except: return "❌"
        sw,sh = pyautogui.size()
        if x<=0 or y<=0 or x>=sw or y>=sh: return f"❌ ({x},{y})"
        # A descricao do passo e escrita pelo modelo: o efeito vem do elemento REAL sob o ponto (UIA),
        # como no vision_click. "Ponto inicial" sobre o botao Enviar pedia nada e enviava.
        before = _effect_window()
        point_before = _uia_point_state(x, y)
        ask = self._effect_at_point(x, y, action="click", description=p.get("description", ""))
        if ask:
            return EFFECT_STOP + ask
        try:
            expected = getattr(self, "_target_hwnd", None) or self._vision_request_window()
            if point_before is None or not expected or before[0] != expected or _point_window(x, y) != expected:
                return EFFECT_STOP + "Alvo do clique não confirmado."
            human_move(x,y)
            stop = getattr(self, "should_stop", None)
            if (_effect_window() != before or _point_window(x, y) != expected or (callable(stop) and stop())
                    or (point_before is not None and _uia_point_state(x, y) != point_before)):
                return EFFECT_STOP + "A janela mudou ou a execução foi cancelada."
            pyautogui.click()
            return {"success": True, "effect_started": True, "result": "Clique enviado."}
        except Exception:
            return {"success": False, "status": "uncertain", "effect_started": True,
                    "result": "Clique interrompido. Efeito não confirmado. Não repeti a ação."}

    def _screenshot(self, p):
        """Captura a tela inteira na Area de Trabalho real do Windows (mesmo redirecionada ao OneDrive).
        O destino e fixo: nenhum caminho vem do plano. reveal=True mostra o arquivo no Explorer."""
        from core.paths import known_folder
        folder = known_folder("Desktop")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"captura_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
        pyautogui.screenshot().save(path)
        ok = os.path.isfile(path)
        if ok and p.get("reveal") is True:
            subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
        return {"success": ok, "verified": ok, "result": f"Captura salva na Área de Trabalho: {os.path.basename(path)}"
                if ok else "❌ A captura não foi gravada.", "artifacts": {"files": [path] if ok else []},
                "evidence": {"verifier": "filesystem", "file": path}}

    def _await_ready(self, baseline, max_s: float, min_s: float = READY_MIN_S, early=None):
        """Espera a janela que a acao anterior trouxe para frente ficar pronta (no maximo
        max_s). Devolve (segundos, pronta?). Sem janela nova, espera o tempo todo.
        Depois de abrir um app, so conta a janela DELE (o menu Iniciar fechando devolve a
        frente para outra janela por um instante; antes isso encerrava a espera cedo)."""
        expect = getattr(self, "_expect", None)
        t0 = time.time()
        last, since = None, t0
        while True:
            el = time.time() - t0
            if el >= max_s:
                return el, False
            cur = _fg_state()
            if cur != last:
                last, since = cur, time.time()
            changed = baseline is not None and cur != baseline and cur[1].strip()
            if changed and expect:
                changed = any(h in cur[1].lower() for h in expect)
            stable = time.time() - since
            if changed and el >= min_s and (
                    (stable >= READY_STABLE_S and _window_ready(cur[0]))
                    or (stable >= READY_SETTLED_S and _responsive(cur[0]))):
                return el, True
            stop = getattr(self, "should_stop", None)
            if stop and stop():
                return el, False
            if early is not None and early():
                return el, True
            time.sleep(0.1)

    def _wait(self, p):
        try:
            s = min(float(p.get("seconds", 1)), 30.0)
        except (TypeError, ValueError):
            s = 1.0
        if self.dry_run:
            return f"[SIM] ⏳ {s}s"
        if p.get("fixed") or self._fg_before is None:
            time.sleep(s); return f"⏳ {s}s"
        took, ready = self._await_ready(self._fg_before, s)
        return f"⏳ {took:.1f}s (pronto)" if ready else f"⏳ {s}s"
