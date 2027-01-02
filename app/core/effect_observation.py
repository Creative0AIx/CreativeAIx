"""Pós-condições locais somente leitura; não comprovam efeitos remotos."""
from datetime import datetime
import hashlib


def _element_state(handle):
    return handle.evaluate("""e => {
      if (!e.isConnected || e.matches('input[type=password]')) return null;
      if (e.matches('input[type=checkbox],input[type=radio]')) return ['checked',e.checked];
      const key = e.getAttribute('role') === 'tab' ? 'aria-selected' :
        ['aria-pressed','aria-expanded','aria-checked'].find(k => e.hasAttribute(k));
      if (!key || !['true','false'].includes(e.getAttribute(key))) return null;
      return [key,e.getAttribute(key) === 'true'];
    }""")


def _lines(text):
    """Quebras de linha iguais (o Bloco de Notas devolve "\\r") e sem a quebra final que o editor acrescenta."""
    return str(text or "").replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")


class EffectObserver:
    from core.effect_contracts import ACTION_CONTRACTS
    ACTIONS = frozenset({'replace_document_literal', 'blank_document', 'app_type', 'web_goto', 'web_new_tab', 'web_type', 'open_app', 'close_app', 'uia_type'} | set(ACTION_CONTRACTS))
    def __init__(self, engine):
        self.engine = engine

    def persistent_target(self, action, params, before):
        """Identidade nativa serializável; conteúdo esperado é armazenado somente como hash."""
        if before is None or action not in ('uia_type', 'close_app'):
            return None
        if action == 'uia_type' and ('value' not in before or before['value'] == params.get('text')):
            return None
        try:
            import psutil
            value = {'version': 1, 'action': action, 'window': before['window'], 'pid': before['pid'],
                     'process_started': psutil.Process(before['pid']).create_time()}
            if action == 'uia_type':
                value.update(runtime_id=list(before['runtime_id']),
                             value_sha256=hashlib.sha256(params['text'].encode()).hexdigest())
            return value
        except Exception:
            return None

    @staticmethod
    def reconcile_target(target):
        """Somente observa. Não foca, clica, digita, envia ou repete o efeito."""
        from math import isfinite
        if (not isinstance(target, dict) or target.get('version') != 1
                or type(target.get('window')) is not int or target['window'] <= 0
                or type(target.get('pid')) is not int or target['pid'] <= 0
                or type(target.get('process_started')) not in (int, float)
                or not isfinite(target['process_started']) or target['process_started'] <= 0):
            return False
        try:
            import ctypes
            from ctypes import wintypes
            import psutil
            user = ctypes.windll.user32
            user.IsWindow.argtypes = [wintypes.HWND]
            exists = bool(user.IsWindow(target['window']))
            if target.get('action') == 'close_app':
                return not exists
            if target.get('action') != 'uia_type' or not exists:
                return False
            if psutil.Process(target['pid']).create_time() != target['process_started']:
                return False
            from pywinauto import Application
            app = Application(backend='uia').connect(handle=target['window'], timeout=2)
            window = app.window(handle=target['window'])
            if window.process_id() != target['pid']:
                return False
            edits = [edit for edit in window.descendants(control_type='Edit')[:64]
                     if list(edit.element_info.element.GetRuntimeId()) == target['runtime_id']]
            if len(edits) != 1 or edits[0].element_info.element.CurrentIsPassword:
                return False
            value = edits[0].iface_value.CurrentValue
            return hashlib.sha256(value.encode()).hexdigest() == target.get('value_sha256')
        except Exception:
            return False

    def capture(self, action, params):
        """O host captura a prova; planos e handlers não a fornecem."""
        try:
            if params.get('postcondition') is not None:
                from core.effect_contracts import PostconditionObserver
                return {'postcondition': PostconditionObserver(self.engine).capture(action, params)}
            if action == "blank_document" and params.get("require_target"):
                from core.desktop_identity import selected_tab, tab_ids
                hwnd = getattr(self.engine, "_target_hwnd", None)
                return {"window": hwnd, "tab": selected_tab(hwnd), "tabs": tab_ids(hwnd)}
            if action == "replace_document_literal" or (action == "app_type" and params.get("verify_literal")):
                from core.desktop_identity import document_state
                hwnd = params.get("hwnd") or getattr(self.engine, "_doc_hwnd", None)
                return {"window": hwnd, "document": document_state(hwnd)}
            if action == 'uia_type':
                driver = self.engine.il.uia
                connected = driver.connect_app(params.get('app_name', ''))
                if not connected.get('success'):
                    return None
                window = connected['app'].top_window()
                field = str(params.get('field') or '').casefold()
                if not field:
                    return None
                candidates = [edit for edit in window.descendants(control_type='Edit')[:64]
                              if edit.is_visible() and edit.window_text().casefold() == field]
                if len(candidates) != 1:
                    return None
                edit = candidates[0]
                raw = edit.element_info.element
                if raw.CurrentIsPassword:
                    return None
                return {'window': int(window.handle), 'pid': int(window.process_id()),
                        'edit': edit, 'runtime_id': tuple(raw.GetRuntimeId()),
                        'value': edit.iface_value.CurrentValue}
            if action in ("app_search", "open_app"):
                from core.automation import _app_windows, _KNOWN_EXE, _norm_name
                name = params.get("name") or params.get("app_name", "")
                if name == "navegador padrão":
                    import os
                    exe = self.engine.default_browser_executable()
                    if exe:
                        return {"default_browser": exe, "exe": os.path.basename(exe),
                                "existing": self.engine.default_browser_windows(exe)}
                    return None
                exe = _KNOWN_EXE.get(_norm_name(name), "")
                if exe.endswith(".exe"):
                    return dict(name=name, exe=exe, existing=set(_app_windows(name)))
                if params.get("app_id"):
                    from core import installed_apps
                    entry = installed_apps.catalog().by_id(params["app_id"])
                    if entry:          # sem nome de processo conhecido: vale a janela nova com o título do programa
                        return dict(name=entry[0], exe="", existing=set(_app_windows(entry[0])))
                elif name:
                    # Só o nome (Spotify, Opera): a janela do programa pode comprovar a abertura, mas não a ter
                    # visto não desfaz o que o executor já confirmou
                    return dict(name=name, exe="", existing=set(_app_windows(name)), proof_only=True)
            if action == "open_url":
                from core import user_browser
                key = params.get("browser") or ""
                exe = user_browser.find(key) if key else self.engine.default_browser_executable()
                return {"exe": exe} if exe else None
            if action in ('web_goto', 'web_new_tab', 'web_type', 'web_click'):
                page = self.engine.browser.page
                if page is None or page.is_closed():
                    return {'page': None, 'url': ''}
                value = {'page': page, 'url': page.url}
                if action == "web_new_tab":
                    pages = getattr(page.context, "pages", ())
                    if isinstance(pages, list):
                        value.update(context=page.context, existing=tuple(pages))
                if action in ("web_type", "web_click"):
                    field = params.get("field" if action == "web_type" else "target") or params.get("description")
                    if not isinstance(field, str) or not field:
                        return None
                    from core.automation_web import interaction_target
                    locator = interaction_target(page, field, "fill" if action == "web_type" else "click")
                    handle = locator.element_handle(timeout=1000)
                    if handle is None or handle.evaluate("e => e.matches('input[type=password]')") is not False:
                        return None
                    value.update(field=locator, element=handle)
                    if action == "web_type":
                        value["value"] = locator.input_value(timeout=1000)
                    else:
                        value["state"] = _element_state(handle)
                return value
            if action == 'close_app':
                import ctypes
                from ctypes import wintypes
                user = ctypes.windll.user32
                user.GetForegroundWindow.restype = wintypes.HWND
                user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
                user.GetWindowTextLengthW.argtypes = [wintypes.HWND]
                user.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
                hwnd = user.GetForegroundWindow()
                pid = wintypes.DWORD()
                user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                title = ctypes.create_unicode_buffer(user.GetWindowTextLengthW(hwnd) + 1)
                user.GetWindowTextW(hwnd, title, len(title))
                app = str(params.get('app_name') or '').strip().lower()
                if hwnd and pid.value and app and app in title.value.lower():
                    return {'window': int(hwnd), 'pid': pid.value}
        except Exception:
            return None
        return None

    def check(self, action, params, before):
        if params.get('postcondition') is not None:
            from core.effect_contracts import PostconditionObserver
            return PostconditionObserver(self.engine).check(action, params, (before or {}).get('postcondition'))
        if before is None:
            return None
        ok, method = False, ''
        try:
            if action == "blank_document" and params.get("require_target"):
                from core.desktop_identity import document_state, tab_ids
                hwnd = getattr(self.engine, "_doc_hwnd", None)
                current = document_state(hwnd)
                previous = before.get("tab")
                ok = bool(current and current["text"] in ("", "\n", "\r\n"))
                if params.get("require_new"):
                    retained = tab_ids(before["window"])
                    ok = bool(ok and previous and current["tab"] and current["tab"] != previous
                               and before.get("tabs") is not None and retained is not None
                               and before["tabs"] <= retained)
                method = "blank_document_observed"
                before = {**before, "window": hwnd}
            elif action == "replace_document_literal" or (action == "app_type" and params.get("verify_literal")):
                from core.desktop_identity import document_state
                initial = before.get("document")
                current = document_state(before.get("window"))
                if initial and current:
                    keys = ("pid", "started", "runtime_id", "tab")
                    same = all(initial[k] == current[k] for k in keys)
                    wanted = _lines(params["text"])
                    if action == "app_type":
                        # Exatamente uma vez, depois do que já estava: nada duplicado nem sobrescrito
                        ok = same and _lines(current["text"]) == _lines(initial["text"]) + wanted
                        if params.get("tab_identity"):
                            ok = ok and initial["tab"] == params["tab_identity"]
                    else:
                        ok = (same and initial["tab"] == params.get("tab_identity")
                              and _lines(current["text"]) == wanted)
                method = "bound_document_literal"
            elif action == 'uia_type':
                raw = before['edit'].element_info.element
                ok = (tuple(raw.GetRuntimeId()) == before['runtime_id']
                      and int(raw.CurrentProcessId) == before['pid'] and not raw.CurrentIsPassword
                      and before["value"] != params.get("text")
                      and before['edit'].iface_value.CurrentValue == params.get('text'))
                method = 'uia_exact_edit_value_and_identity'
            elif action in ("app_search", "open_app"):
                from core.automation import _app_windows, _process_matches, _fg_state
                target = getattr(self.engine, "_target_hwnd", None)
                if before.get("default_browser"):
                    current = self.engine.default_browser_windows(before["default_browser"])
                    ok = bool(target in current and
                              (_fg_state()[0] == target or current - before["existing"] == {target})
                              and self.engine.default_browser_executable() == before["default_browser"])
                    method = "default_browser_window"
                else:
                    current = set(_app_windows(before["name"]))
                    ok = (target in current and (not before["exe"] or _process_matches(target, before["exe"])) and
                          (current - before["existing"] == {target} or _fg_state()[0] == target))
                    method = "window_process_and_target" if before["exe"] else "window_title_and_target"
                    if before.get("proof_only") and not ok:
                        return None
            elif action == "open_url":
                from core import user_browser
                ok = user_browser.shows(params.get("url", ""), before["exe"])
                method = "user_browser_page"
            elif action in ('web_goto', 'web_new_tab'):
                page = self.engine.browser.page
                expected = params.get('url', 'about:blank' if action == 'web_new_tab' else '')
                if action == 'web_goto' and expected and not expected.startswith('http'):
                    expected = 'https://' + expected
                ok = bool(page and not page.is_closed() and page.url == expected)
                if action == 'web_new_tab':
                    ok = ok and page is not before['page']
                    if "context" in before:
                        ok = (ok and page.context is before["context"] and page not in before["existing"]
                              and page in page.context.pages)
                elif before['page'] is not None:
                    ok = ok and page is before['page']
                method = 'browser_exact_page_url'
            elif action in ("web_type", "web_click"):
                page = self.engine.browser.page
                field, element = before["field"], before["element"]
                bound = (page is before["page"] and not page.is_closed() and page.url == before["url"]
                         and field.count() == 1 and field.evaluate(
                             "(e, old) => e === old && e.isConnected && !e.matches('input[type=password]')",
                             element, timeout=1000))
                if action == "web_type":
                    ok = bound and before["value"] != params.get("text") and field.input_value(timeout=1000) == params.get("text")
                    method = "browser_exact_field_value"
                else:
                    initial = before["state"]
                    now = _element_state(element) if bound else None
                    ok = bool(initial and now and initial[0] == now[0] and initial[1] != now[1])
                    method = "browser_control_transition"
            elif action == 'close_app':
                import ctypes
                from ctypes import wintypes
                ctypes.windll.user32.IsWindow.argtypes = [wintypes.HWND]
                ok = not bool(ctypes.windll.user32.IsWindow(before['window']))
                method = 'bound_window_absent'
            else:
                return None
        except Exception:
            method = method or 'observer_unavailable'
        resource = str(before.get('exe') or before.get('window') or params.get('url') or before.get('url') or '')
        # Sem a quebra que separa do texto anterior: o que se compara é o trecho pedido
        extra = ({"literal_sha256": hashlib.sha256(params["text"].lstrip("\n").encode()).hexdigest()}
                 if (action == "replace_document_literal" or (action == "app_type" and params.get("verify_literal"))) and ok else {})
        return {**extra, 'action': action, 'resource': hashlib.sha256(resource.encode()).hexdigest(),
                'method': method, 'ok': bool(ok), 'version': 'effect-observer-v1',
                'at': datetime.now().isoformat(timespec='seconds'),
                'observed': 'Pós-condição local conferida' if ok else 'Pós-condição local não comprovada',
                'scope': 'estado local; não comprova efeito remoto nem objetivo integral'}
