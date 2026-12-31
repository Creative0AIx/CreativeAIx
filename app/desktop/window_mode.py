"""O mascote companheiro acompanha a execução sem minimizar ou ativar a janela principal.

Recolhido é só o mascote, num quadrado pequeno no canto; um clique abre o painel com o andamento e a conversa.
"""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtCore import QAbstractNativeEventFilter, QCoreApplication, QObject, QTimer
from PySide6.QtGui import QWindow

from desktop.foreground import SHELL_CLASSES as _SHELL_CLASSES, foreign_foreground  # noqa: F401
WDA_NONE, WDA_EXCLUDEFROMCAPTURE = 0x0, 0x11
DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_ROUND = 33, 2
DWMWA_BORDER_COLOR = 34
DWMWCP_DONOTROUND = 1
DWMWA_COLOR_NONE = 0xFFFFFFFE      # sem borda do Windows: a janela e transparente (so a orbe e o painel)
MARGIN = 16
POLL_MS = 350
BUBBLE_SIZE = (112, 112)           # so o mascote e o aviso de digitando
PANEL_SIZE = (380, 560)
ASIDE_MS = 1500                    # quanto o mascote sai da frente do ponteiro do agente
REPLAY_MS = 30

# Mensagens de entrada do Windows: teclado, mouse (cliente e moldura), toque e ponteiro
_MOVES = frozenset((0x0200, 0x00A0, 0x0245))
_PRESSES = frozenset((0x0201, 0x0203, 0x0246))          # botao esquerdo descendo
_INPUT = frozenset((*range(0x0100, 0x010A), *range(0x00A0, 0x00AA), *range(0x0200, 0x020F), 0x0240,
                    *range(0x0245, 0x0250)))
GA_ROOT, IMO_INJECTED = 2, 2


class _Source(ctypes.Structure):
    _fields_ = [("device", ctypes.c_int), ("origin", ctypes.c_int)]


def injected_input() -> bool:
    """A mensagem de entrada em tratamento foi gerada por um programa (SendInput), nao pela mao de alguem."""
    source = _Source()
    return bool(ctypes.windll.user32.GetCurrentInputMessageSource(ctypes.byref(source))) and source.origin == IMO_INJECTED


def replay_click(x: int, y: int) -> None:
    """Refaz, ja com a janela atravessavel, o clique do agente que chegou antes de ela sair da frente."""
    from ctypes import wintypes
    u = ctypes.windll.user32
    now = wintypes.POINT()
    u.GetCursorPos(ctypes.byref(now))
    if (now.x, now.y) != (x, y):
        return                                          # o agente ja foi para outro lugar
    swapped = u.GetSystemMetrics(23)                    # botoes trocados (canhotos)
    held = u.GetAsyncKeyState(0x02 if swapped else 0x01) & 0x8000
    down, up = (0x0008, 0x0010) if swapped else (0x0002, 0x0004)
    u.mouse_event(down, 0, 0, 0, 0)
    if not held:                                        # segurando (arrasto), o soltar dele ainda vem
        u.mouse_event(up, 0, 0, 0, 0)


class HumanOnly(QAbstractNativeEventFilter):
    """O agente usa o mouse e o teclado de verdade, e o mascote fica por cima de tudo: sem isto ele poderia clicar na
    propria janela, ate em "Confirmar". Entrada gerada por programa e descartada e, quando o ponteiro do agente passa
    por cima, a janela deixa o clique atravessar por um instante, para chegar ao app de baixo."""

    def __init__(self, hwnd: int, step_aside) -> None:
        super().__init__()
        from ctypes import wintypes
        self.hwnd, self.step_aside, self._message = hwnd, step_aside, wintypes.MSG
        self._root = ctypes.windll.user32.GetAncestor
        self._root.argtypes, self._root.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND

    def nativeEventFilter(self, _kind, message):  # noqa: N802
        msg = self._message.from_address(int(message))
        if msg.message not in _INPUT or self._root(msg.hWnd, GA_ROOT) != self.hwnd or not injected_input():
            return False, 0
        if msg.message in _PRESSES:
            self.step_aside((msg.pt.x, msg.pt.y))
        elif msg.message in _MOVES:
            self.step_aside(None)
        return True, 0


def _dwm_set(hwnd: int, attribute: int, value: int) -> None:
    data = ctypes.c_uint(value)
    ctypes.windll.dwmapi.DwmSetWindowAttribute(
        ctypes.c_void_p(hwnd), ctypes.c_uint(attribute),
        ctypes.byref(data), ctypes.sizeof(data))


class WindowMode(QObject):
    """Alterna entre a janela principal e o mascote companheiro."""

    def __init__(self, main: QWindow, mini: QWindow, *, enabled: bool = True,
                 hide_from_capture: bool = False) -> None:
        super().__init__(main)
        self.main, self.mini = main, mini
        self.enabled = enabled and sys.platform == "win32"
        self.hide_from_capture = hide_from_capture
        self.active = False          # mini chat em cena
        self.expanded = False        # painel aberto (senao, so o mascote)
        self.running = False
        self._guard = None
        self._aside = QTimer(self)
        self._aside.setSingleShot(True)
        self._aside.setInterval(ASIDE_MS)
        self._aside.timeout.connect(self._come_back)
        self._replayed = False
        self._was_maximized = True
        self._timer = QTimer(self)
        self._timer.setInterval(POLL_MS)
        self._timer.timeout.connect(self._check)
        # Mostrar o mini chat nunca tira o foco do app que o agente esta usando
        mini.setProperty("_q_showWithoutActivating", True)

    # ── Execucao ────────────────────────────────────────────────────
    def set_running(self, running: bool) -> None:
        self.running = running
        self._apply_input()
        if not self.enabled and not self.active:
            return
        if running and not self.active:
            self._timer.start()
        else:
            self._timer.stop()

    def _check(self) -> None:
        if self.active or not foreign_foreground():
            return
        self._timer.stop()
        self.enter()

    # ── Transicoes ──────────────────────────────────────────────────
    def enter(self) -> None:
        """Mini chat no canto; a janela principal mantém seu estado."""
        if self.active:
            return
        self.active = True
        self._size(False)
        self.mini.show()
        self._style_mini()
        self._apply_input()
        self._was_maximized = self.main.visibility() == QWindow.Visibility.Maximized

    def restore(self) -> None:
        """Volta para a janela completa (pedido do usuario)."""
        self._leave()
        if self._was_maximized:
            self.main.showMaximized()
        else:
            self.main.showNormal()
        self.main.raise_()
        self.main.requestActivate()
        self._watch()

    def quick_entry(self) -> None:
        """Atalho de acesso rapido: o painel aparece no canto JA com foco na caixa de texto
        (de novo no atalho: some). Funciona com a janela principal aberta ou nao."""
        if self.mini.isVisible() and self.active and self.expanded:
            self.close_mini()
            return
        self.active = True
        self._size(True)
        self.mini.setProperty("_q_showWithoutActivating", False)
        self.mini.show()
        self._style_mini()
        try:
            from core.automation import _bring_to_front
            _bring_to_front(int(self.mini.winId()))
        except Exception:
            pass
        self.mini.requestActivate()
        self.mini.setProperty("_q_showWithoutActivating", True)
        self._apply_input()

    def close_mini(self) -> None:
        """Fecha so o mini chat; a janela principal segue na barra de tarefas."""
        self._leave()

    def main_activated(self) -> None:
        """O usuario voltou para a janela principal (ex.: barra de tarefas)."""
        if self.active:
            self._leave()
            self._watch()

    def set_expanded(self, expanded: bool) -> None:
        """Abre o painel a partir do mascote, ou recolhe de volta."""
        if not self.active:
            return
        self._size(expanded)
        self._apply_input()

    def _leave(self) -> None:
        self.active = False
        self.mini.hide()
        self._apply_input()

    def _watch(self) -> None:
        """De volta a janela completa com a tarefa rodando: se o agente for para outro app, o mascote reaparece."""
        if self.running and self.enabled:
            self._timer.start()

    # ── Detalhes de janela ──────────────────────────────────────────
    def _size(self, expanded: bool) -> None:
        self.expanded = expanded
        self.mini.resize(*(PANEL_SIZE if expanded else BUBBLE_SIZE))
        self._place_mini()

    def _apply_input(self) -> None:
        """Com tarefa rodando: clicar no mascote recolhido nao tira o foco do app que o agente usa, e a janela so
        obedece a quem usa o mouse de verdade."""
        busy = self.running and self.active
        self.mini.setNoFocus(busy and not self.expanded)
        app = QCoreApplication.instance()
        if busy and self._guard is None and app is not None and sys.platform == "win32":
            self._guard = HumanOnly(int(self.mini.winId()), self._step_aside)
            app.installNativeEventFilter(self._guard)
        elif not busy and self._guard is not None:
            app.removeNativeEventFilter(self._guard)
            self._guard = None
            self._aside.stop()
            self._come_back()

    def _step_aside(self, press: tuple[int, int] | None) -> None:
        self.mini.setClickThrough(True)
        self._aside.start()
        if press and not self._replayed:                # uma vez por saida: nunca em laco
            self._replayed = True
            QTimer.singleShot(REPLAY_MS, self, lambda: replay_click(*press))

    def _come_back(self) -> None:
        self._replayed = False
        self.mini.setClickThrough(False)

    def _place_mini(self) -> None:
        screen = self.main.screen() or self.mini.screen()
        if screen is None:
            return
        g = screen.availableGeometry()
        self.mini.setPosition(g.x() + g.width() - self.mini.width() - MARGIN,
                              g.y() + g.height() - self.mini.height() - MARGIN)

    def _style_mini(self) -> None:
        if sys.platform != "win32":
            return
        try:
            hwnd = int(self.mini.winId())
            _dwm_set(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_DONOTROUND)
            _dwm_set(hwnd, DWMWA_BORDER_COLOR, DWMWA_COLOR_NONE)
            ctypes.windll.user32.SetWindowDisplayAffinity(
                ctypes.c_void_p(hwnd),
                WDA_EXCLUDEFROMCAPTURE if self.hide_from_capture else WDA_NONE)
        except (AttributeError, OSError) as exc:
            print(f"[desktop] mini chat sem cantos arredondados: {exc}")
