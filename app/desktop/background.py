"""Opção "continuar em segundo plano": fechar a janela leva o app para a bandeja, e o conector e os atalhos seguem.

Desligada por padrão. Encerrar continua a um clique ("Sair" no ícone), abrir o app de novo traz a janela de volta, e
um pedido de aprovação mostra a janela como sempre.
"""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QMenu, QSystemTrayIcon


def _wanted() -> bool:
    from core.user_settings import load
    return load().get("keep_running") is True and QSystemTrayIcon.isSystemTrayAvailable()


class Background(QObject):
    def __init__(self, app, window, icon, show: Callable[[], None], *, tray=None, wanted=None) -> None:
        super().__init__(app)
        self._app, self._window, self._wanted = app, window, wanted or _wanted
        self.leaving = False           # saída de verdade em curso: o fechamento da janela não é mais barrado
        self._told = False
        self.tray = tray if tray is not None else QSystemTrayIcon(icon, app)
        self.tray.setToolTip("Creative AIx · em segundo plano")
        self.menu = QMenu()
        self.menu.addAction("Abrir Creative AIx", show)
        self.menu.addAction("Sair", self.leave)
        self.tray.setContextMenu(self.menu)
        clicks = (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick)
        self.tray.activated.connect(lambda reason: show() if reason in clicks else None)
        app.commitDataRequest.connect(lambda *_: setattr(self, "leaving", True))   # Windows encerrando a sessão
        window.installEventFilter(self)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802
        kind = event.type()
        if kind == QEvent.Type.Close and not self.leaving and self._wanted():
            event.ignore()
            self._app.setQuitOnLastWindowClosed(False)     # um diálogo fechando não pode encerrar o app escondido
            self._window.hide()
            self.tray.show()
            if not self._told:
                self._told = True
                self.tray.showMessage("Creative AIx continua aberto",
                                      "O conector e os atalhos seguem ativos. Para encerrar, use Sair neste ícone.")
            return True
        if kind == QEvent.Type.Show:
            self._app.setQuitOnLastWindowClosed(True)
            self.tray.hide()
        return False

    def leave(self) -> None:
        self.leaving = True
        self.tray.hide()
        self._app.quit()
