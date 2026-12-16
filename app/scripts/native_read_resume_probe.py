"""Ensaio de retomada do Histórico no perfil temporário do Qt."""
import json
from pathlib import Path
from time import monotonic
from unittest.mock import patch


def start(view, root, report, finish, *, workbook=False, file_pause=False, inventory=False):
    from PySide6.QtCore import QTimer
    from desktop import history_store
    from core.task_ledger import get_ledger

    key = "workbook_recovery" if workbook else "read_resume"
    marker = "document_resume_token" if workbook else "read_resume_token"
    button = "Conferir ou retomar planilha nesta conversa" if workbook else "Retomar leitura nesta conversa"

    # O runner cria o checkout e perfil temporários. A fixture não aceita pasta pessoal.
    if not root.name.startswith("caix-native-"):
        report[key] = "invalid_fixture"
        finish()
        return
    first = root / "primeiro.txt"
    second = root / "segundo.txt"
    injected = None
    publications = []
    if file_pause:
        from core.automation import AutomationEngine
        from time import sleep
        key, marker, button = "file_pause", "id", "Retomar sem repetir efeitos"
        folder = root / "sequencia"
        folder.mkdir()
        names = [f"fase{i:02}" for i in range(1, 23)]
        task = f'Na pasta "{folder}", crie as pastas ' + ", ".join(names)
        if inventory:
            task += " e salve uma planilha Excel com a lista das pastas"
        original = AutomationEngine.execute

        def observe(engine, action, params, dry_run=False):
            if action == "create_workbook" and not dry_run:
                report["workbook_dispatches"] = report.get("workbook_dispatches", 0) + 1
            if action == "create_folder" and not dry_run:
                publications.append(Path(params["path"]).name)
                if len(publications) == 12:
                    sleep(1.5)  # Leave time for Qt to deliver the button click.
            return original(engine, action, params, dry_run=dry_run)

        injected = patch.object(AutomationEngine, "execute", observe)
        injected.start()
    elif workbook:
        from core import document_workbook
        first.write_text("duas palavras\nmais três palavras", encoding="utf-8")
        task = f'Crie uma planilha de contagens do arquivo "{first}" com retomada'
        original_link = document_workbook.os.link

        def interrupt_after_link(source, destination):
            original_link(source, destination)
            target = Path(destination)
            if target.name == "ResumoDocumento.xlsx" and target.is_relative_to(root):
                publications.append(target)
                raise InterruptedError("Falha simulada depois da publicação")

        injected = patch.object(document_workbook.os, "link", interrupt_after_link)
        injected.start()
    else:
        second.write_text("leitura inicial", encoding="utf-8")
        task = f'Leia "{first}" e "{second}" com retomada'

    def done():
        if injected is not None:
            injected.stop()
        finish()
    page = view.page()
    deadline = monotonic() + 45

    def poll(check, ready, name):
        if monotonic() >= deadline:
            abort("timeout_" + name)
            return
        result = check()
        if result:
            ready(result)
        else:
            QTimer.singleShot(220, lambda: poll(check, ready, name))

    def begin():
        js = """(() => {
          const t = document.querySelector('textarea[aria-label="Pedido"]');
          if (!t) return false;
          Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set.call(t, %s);
          t.dispatchEvent(new Event('input', { bubbles: true }));
          return true;
        })()""" % json.dumps(task)
        page.runJavaScript(js, 0, sent)

    def sent(found):
        if not found:
            page.runJavaScript("document.querySelector('nav button')?.click()", 0,
                               lambda _: QTimer.singleShot(400, begin) if monotonic() < deadline else abort("composer"))
            return
        QTimer.singleShot(250, lambda: page.runJavaScript(
            "document.querySelector('button[aria-label=\"Enviar pedido\"]')?.click()", 0,
            lambda _: poll(lambda: len(publications) >= 12, pause, "dispatch") if file_pause
            else poll(interrupted, open_history, "initial")))

    def pause(_):
        js = """[...document.querySelectorAll('button')].find(b => b.textContent.trim() === 'Pausar')?.click()"""
        page.runJavaScript(js, 0, lambda _: poll(interrupted, open_history, "pause"))

    def abort(reason):
        if file_pause:
            report["file_dispatches"] = len(publications)
            report["states"] = [row.get("status") for row in history_store.list_all()][:3]
            view.grab().save(str(root / "shots" / "failure.png"))
        report[key] = reason
        done()

    def interrupted():
        return next((row for row in history_store.list_all()
                     if row.get("task") == task and row.get("ended_at") and not row.get("success")
                     and row.get(marker)), None)

    def open_history(row):
        if file_pause:
            report["paused_after"] = len(publications)
            if row.get("status") != "paused" or len(publications) != 12:
                return abort("pause_mismatch")
        elif not workbook:
            first.write_text("leitura retomada", encoding="utf-8")
        token = row[marker]
        js = """[...document.querySelectorAll('nav button')].find(
            b => b.textContent.trim().startsWith('Histórico'))?.click()"""
        page.runJavaScript(js, 0, lambda _: QTimer.singleShot(800, lambda: expand(token)))

    def expand(token):
        if file_pause:
            view.grab().save(str(root / "shots" / "paused.png"))
            return click_resume(token)
        js = """(() => {
            const b = [...document.querySelectorAll('button[aria-expanded]')].find(
                b => b.textContent.includes('com retomada'));
            if (!b) return false;
            if (b.getAttribute('aria-expanded') === 'false') b.click();
            return true;
        })()"""
        page.runJavaScript(js, 0, lambda found: (
            QTimer.singleShot(400, lambda: click_resume(token)) if found else
            QTimer.singleShot(400, lambda: expand(token)) if monotonic() < deadline else abort("history_record")))

    def click_resume(token):
        js = """(() => {
            const b = [...document.querySelectorAll('button')].find(
                b => b.textContent.includes(%s));
            if (!b || b.disabled) return false;
            b.click();
            return true;
        })()""" % json.dumps(button)
        def clicked(found):
            if found:
                poll(lambda: completed(token), lambda _: passed(token), "resume")
            elif monotonic() < deadline:
                QTimer.singleShot(300, lambda: click_resume(token))
            else:
                abort("resume_button")
        page.runJavaScript(js, 0, clicked)

    def completed(token):
        if file_pause:
            return any(row.get("id") != token and row.get("success") and row.get("ended_at")
                       for row in history_store.list_all())
        return any(row.get(marker) == token and row.get("goal_verified") is True
                   for row in history_store.list_all())

    def passed(token):
        if file_pause:
            report["file_dispatches"] = len(publications)
            ok = publications == names and all((folder / name).is_dir() for name in names)
            if inventory:
                from openpyxl import load_workbook
                paths = list(folder.glob("*.xlsx"))
                ok = ok and len(paths) == 1 and report.get("workbook_dispatches") == 1
                if ok:
                    book = load_workbook(paths[0], read_only=True)
                    try:
                        ok = list(book.active.values) == [("Pasta",)] + [(name,) for name in names]
                    finally:
                        book.close()
                report["inventory_verified"] = ok
            report[key] = "completed" if ok else "dispatch_mismatch"
            return done()
        events = get_ledger().events(token, strict=True)
        nodes = [event["node"] for event in events if event["type"] == "graph_result"]
        if workbook:
            ok = (len(publications) == 1 and publications[0].is_file()
                  and events[-1].get("type") == "document_completed" and events[-1].get("reconciled") is True)
        else:
            ok = nodes == [2, 1]
        report[key] = "completed" if ok else "dispatch_mismatch"
        done()

    begin()
