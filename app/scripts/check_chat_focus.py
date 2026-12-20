"""Prova local com três janelas descartáveis e uma página Chromium isolada."""
import ctypes
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    from PySide6.QtGui import QGuiApplication, QWindow
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from desktop.window_mode import WindowMode
    app = QGuiApplication([])
    main, mini, other = QWindow(), QWindow(), QWindow()
    mini.setFlag(Qt.WindowType.WindowDoesNotAcceptFocus)
    mode = WindowMode(main, mini)
    user = ctypes.windll.user32
    for window in (main, other):
        window.resize(230, 90)
        window.show()
        window.requestActivate()
        QTest.qWait(200)
    try:
        from core.automation import _bring_to_front
        _bring_to_front(int(other.winId()))
        QTest.qWait(150)
        print("Alvo", int(other.winId()), "foco", user.GetForegroundWindow(), app.platformName())
        assert user.GetForegroundWindow() == int(other.winId())
        mode.set_running(True)
        mode.enter()
        QTest.qWait(400)
        assert user.GetForegroundWindow() == int(other.winId())
        assert main.isVisible() and not user.IsIconic(int(main.winId()))
        print("Windows: foco no alvo e janela principal visível")
    finally:
        mode.set_running(False)
        for window in (mini, other, main):
            window.close()

    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        from core.project_versions import apply_edit
        from core.session import Session
        from core.chat_targets import resolve_native
        root = Path(tmp).resolve()
        page = root / "index.html"
        from core.artifact_builder import build_project
        root = root / "Excel99"
        page = root / "index.html"
        build_project({"name": "Excel99", "files": [{"path": "index.html", "content": "<header>Excel</header>"}]}, folder=root)
        session = Session()
        session.remember_code(str(root), [str(page)])
        browser = pw.chromium.launch(headless=True)
        tab = browser.new_page()
        tab.goto(page.as_uri())
        assert tab.locator("header").inner_text() == "Excel"
        target = resolve_native("agora melhore o cabeçalho do site", session, [str(root)])
        folder = session.target(target["target"])["folder"]
        assert apply_edit(folder, [{"path": "index.html", "content": "<header>Excel 99</header>"}])["ok"]
        tab.reload()
        assert tab.url == page.as_uri() and tab.locator("header").inner_text() == "Excel 99"
        from core.automation_web import BrowserController
        driver = BrowserController()
        driver.page = tab
        # A política CSP do projeto anterior bloqueia eventos inline. Use outro
        # documento para a fixture de interação, sem enfraquecer a política real.
        tab.goto('about:blank')
        tab.set_content('<input placeholder="Nome"><button onclick="window.count++">Enviar</button>')
        tab.evaluate("window.count=0")
        driver._started = True
        driver.text()
        assert driver.type_in("Nome", "Teste")["verified"]
        assert tab.locator("input").input_value() == "Teste"
        assert driver.click_el("Enviar")["effect_started"]
        assert tab.evaluate("window.count") == 1
        tab.evaluate("document.body.append(document.querySelector('button').cloneNode(true))")
        assert not driver.click_el("Enviar")["effect_started"]
        assert tab.evaluate("window.count") == 1
        tab.evaluate("document.querySelector('button').remove()")
        tab.evaluate("location.hash='outra'")
        assert not driver.click_el("Enviar")["effect_started"]
        assert tab.evaluate("window.count") == 1
        browser.close()
        print("Chromium: cabeçalho alterado no mesmo arquivo")


if __name__ == "__main__":
    main()
