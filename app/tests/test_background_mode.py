"""Fechar a janela só mantém o app aberto quando a pessoa pediu; "Sair" e o encerramento sempre encerram."""
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
ENV = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(APP)}

SCRIPT = textwrap.dedent("""
    import json, sys
    from PySide6.QtCore import QObject, Signal
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication, QWidget
    from desktop.background import Background

    class Tray(QObject):
        activated = Signal(object)
        def __init__(self):
            super().__init__()
            self.visible, self.messages = False, 0
        def setToolTip(self, text): pass
        def setContextMenu(self, menu): pass
        def show(self): self.visible = True
        def hide(self): self.visible = False
        def showMessage(self, *a): self.messages += 1

    app = QApplication(sys.argv[:1])
    window, tray, wanted, seen = QWidget(), Tray(), [False], {}
    background = Background(app, window, QIcon(), window.show, tray=tray, wanted=lambda: wanted[0])
    window.show()
    seen["off_closes"] = window.close()
    window.show()
    wanted[0] = True
    seen["on_stays"] = [window.close(), window.isVisible(), tray.visible]
    seen["dialog_cannot_quit"] = app.quitOnLastWindowClosed()
    background.menu.actions()[0].trigger()
    seen["reopen"] = [window.isVisible(), tray.visible]
    window.close()
    seen["told_once"] = tray.messages
    background.menu.actions()[1].trigger()
    seen["leaving"] = [background.leaving, window.close(), tray.visible]
    print(json.dumps(seen))
""")


class BackgroundMode(unittest.TestCase):
    def test_close_hides_only_when_asked_and_leave_really_closes(self):
        out = subprocess.run([sys.executable, "-c", SCRIPT], capture_output=True, text=True, env=ENV, cwd=APP,
                             timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr[-800:])
        self.assertEqual(out.stdout.strip().splitlines()[-1],
                         '{"off_closes": true, "on_stays": [false, false, true], "dialog_cannot_quit": false, '
                         '"reopen": [true, false], '
                         '"told_once": 1, "leaving": [true, true, false]}')

    def test_it_is_off_by_default(self):
        from core.user_settings import DEFAULTS
        self.assertIs(DEFAULTS["keep_running"], False)


if __name__ == "__main__":
    unittest.main()
