"""Navegador próprio do app (Playwright) e as ações web_* do AutomationEngine (separados de core/automation.py).

É o caminho legado: o piloto do navegador do usuário (core/browser_pilot.py) cuida da navegação nova. As ações
web_* continuam passando pela porta de política e de efeitos do execute() em core/automation.py.
"""

import os
import time
from datetime import datetime


class BrowserController:
    def __init__(self):
        self.pw=None; self.browser=None; self.page=None; self._started=False

    def start(self):
        if self._started: return True
        try:
            from playwright.sync_api import sync_playwright
            self.pw = sync_playwright().start()
            self.browser = self.pw.chromium.launch(headless=False, args=["--start-maximized"])
            self.page = self.browser.new_context(no_viewport=True).new_page()
            self._started = True; return True
        except Exception as e: print(f"  ⚠️ Playwright: {e}"); return False

    def ensure(self):
        if not self._started: self.start()
        return bool(self.page)

    def goto(self, url):
        from core.egress import web_url
        url = web_url(url, assume_https=True)
        if url is None: return "⛔ Apenas URLs HTTP/HTTPS sem credenciais sao permitidas."
        if not self.ensure(): return "⚠️ Browser indisponível"
        self.page.goto(url, wait_until="domcontentloaded", timeout=15000)
        self._observed = (self.page, self.page.url)
        return f"🌐 {self.page.title()}"

    def _interact(self, target, operation, value=""):
        page = self.page
        sent = False
        try:
            if not page or page.is_closed() or not target:
                raise ValueError
            url = page.url
            if getattr(self, "_observed", None) != (page, url):
                raise ValueError
            if operation == "key":
                handle = getattr(self, "_field", None)
                if not handle or self._field_url != url:
                    raise ValueError
            else:
                choices = ([page.get_by_text(target, exact=True), page.locator(target)]
                           if operation == "click" else [page.get_by_placeholder(target, exact=True),
                                                         page.get_by_label(target, exact=True), page.locator(target)])
                for locator in choices:
                    count = locator.count()
                    if count > 1:
                        raise ValueError
                    if count:
                        handle = locator.element_handle(timeout=800)
                        break
                else:
                    raise ValueError
            if self.page is not page or not handle.evaluate(
                    "(el, url) => el.isConnected && document.visibilityState === 'visible' && location.href === url", url):
                raise ValueError
            if operation == "key" and not handle.evaluate("el => el === document.activeElement"):
                raise ValueError
            if not handle.is_visible() or not handle.is_enabled():
                raise ValueError
            self._field = None
            sent = True
            if operation == "fill":
                handle.fill(value, timeout=2000)
                if self.page is page and page.url == url and handle.input_value(timeout=800) == value:
                    self._field, self._field_url = handle, url
                    return {"success": True, "verified": True, "result": "Texto conferido no campo."}
            else:
                if operation == "click":
                    handle.click(timeout=2500)
                else:
                    handle.press(target, timeout=2000)
                # O observador do host confere a pós-condição declarada.
                return {"success": True, "verified": False, "effect_started": True,
                        "result": "Interação enviada. Aguardando confirmação do efeito."}
        except Exception:
            if not sent:
                return {"success": False, "effect_started": False, "status": "failed",
                        "result": "Aba, endereço ou controle não confirmado. Observe a página novamente."}
        return {"success": False, "effect_started": True, "status": "uncertain",
                "result": "Interação tentada. Efeito não confirmado. Não repeti a ação."}

    def click_el(self, text):
        return self._interact(text, "click")

    def type_in(self, field, text):
        return self._interact(field, "fill", text)

    def press(self, key):
        return self._interact(key, "key")

    def shot(self, path):
        if not self.ensure(): return None
        self.page.screenshot(path=path, full_page=False); return path

    def text(self):
        if not self.ensure():
            return ""
        page = self.page
        url = page.url
        text = page.inner_text("body")[:2000]
        if page is not self.page or page.url != url:
            return ""
        self._observed = (page, url)
        return text
    def title(self): return self.page.title() if self.ensure() else ""

    def new_tab(self, url="about:blank"):
        from core.egress import web_url
        url = web_url(url, assume_https=True)
        if url is None: return "⛔ Apenas URLs HTTP/HTTPS sem credenciais sao permitidas."
        if not self.ensure(): return "⚠️"
        self.page = self.browser.contexts[0].new_page()
        if url != "about:blank": self.page.goto(url, wait_until="domcontentloaded", timeout=15000)
        self._observed = (self.page, self.page.url)
        return "🌐 Nova aba"


class WebActions:
    """Ações web_* sobre o BrowserController do engine (self.browser)."""

    def _web_goto(self, p): return self.browser.goto(p.get("url",""))

    def _web_click(self, p): return self.browser.click_el(p.get("target","") or p.get("description",""))

    def _web_type(self, p): return self.browser.type_in(p.get("field","") or p.get("description",""), p.get("text",""))

    def _web_key(self, p): return self.browser.press(p.get("key","Enter"))

    def _web_screenshot(self, p):
        fp = os.path.join("captures",f"web_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
        return f"📸 {fp}" if self.browser.shot(fp) else "❌"

    def _web_read(self, p): return f"🌐 {self.browser.title()}\n{self.browser.text()[:500]}"

    def _web_new_tab(self, p): return self.browser.new_tab(p.get("url","about:blank"))
