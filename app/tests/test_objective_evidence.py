import hashlib
import importlib.util
import unittest
from types import SimpleNamespace

from core.effect_observation import EffectObserver
from core.goal import check_json_shape
from core.research_proof import observe, remember, verify


class Evidence(unittest.TestCase):
    def test_shape(self):
        task = "Retorne JSON puro com nome e total."
        self.assertTrue(check_json_shape(task, '{"nome":"a","total":1}'))
        for reply in ['{"nome":"a"}', '{"nome":2,"total":NaN}', '{"nome":2,"total":1,"total":2}', 'texto {}']:
            self.assertFalse(check_json_shape(task, reply))

    def test_origin_and_topic(self):
        task = "Pesquise versões do Python no site python.org e cite dois links oficiais."
        text = "Python releases"
        docs = [dict(url="https://python.org/"+s, text=text, origin="public_browser",
                     sha256=hashlib.sha256(text.encode()).hexdigest()) for s in ("a", "b")]
        row = dict(web_sources=docs, result=" ".join(d["url"] for d in docs))
        with observe() as records:
            self.assertIsNone(verify(task, row, records))
            for doc in docs:
                remember(doc)
            self.assertTrue(verify(task, row, records))
            self.assertIsNone(verify(task, dict(row, web_sources=docs[:1]*2), records))
            docs[0]["text"] += "!"
            self.assertIsNone(verify(task, row, records))

    @unittest.skipUnless(importlib.util.find_spec("playwright"), "Playwright opcional não está instalado.")
    def test_real_browser(self):
        from playwright.sync_api import sync_playwright
        from core.automation_web import BrowserController
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            ctrl = BrowserController()
            page = ctrl.page = browser.new_context().new_page()
            page.set_content("""<input id="x"><button role="tab" aria-selected="false"
                onclick="this.setAttribute('aria-selected','true')">Mais</button>""")
            ctrl._observed = (page, page.url)
            obs = EffectObserver(SimpleNamespace(browser=ctrl))
            for action, params, expected in [
                ("web_click", dict(target="Mais"), True), ("web_click", dict(target="Mais"), False),
                ("web_type", dict(field="#x", text="abc"), True), ("web_type", dict(field="#x", text="abc"), False)]:
                before = obs.capture(action, params)
                ctrl._interact("Mais", "click") if "target" in params else ctrl._interact("#x", "fill", "abc")
                self.assertEqual(obs.check(action, params, before)["ok"], expected)
            params = dict(field="#x", text="xyz")
            before = obs.capture("web_type", params)
            page.eval_on_selector("#x", "e=>e.replaceWith(e.cloneNode())")
            page.fill("#x", "xyz")
            self.assertFalse(obs.check("web_type", params, before)["ok"])
            old = page.context.new_page()
            before = obs.capture("web_new_tab", {})
            ctrl.page = old
            self.assertFalse(obs.check("web_new_tab", {}, before)["ok"])
            ctrl.page = page.context.new_page()
            self.assertTrue(obs.check("web_new_tab", {}, before)["ok"])
            browser.close()
