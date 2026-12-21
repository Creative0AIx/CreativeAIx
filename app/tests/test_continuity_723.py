import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from core.file_objective import parse, resolve_named
from core.journal import Journal
from core.web_read import literal_research_plan
from core.web_research import cited_source_request, topical
from core.existing_targets import existing_plan
from core.action_policy import authorize
from core.automation_files import FileActions
from core.verification import apply_independent_check


class ContinuityTests(unittest.TestCase):
    def test_extension_move_and_empty_create(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Teste com espaço"
            root.mkdir()
            (root / "x.txt").write_text("texto", encoding="utf8")
            (root / "y.csv").write_text("dados", encoding="utf8")
            task = f'Em "{root}" crie a subpasta "Textos" e mova somente os arquivos .txt, preservando os demais.'
            spec = parse(task)
            self.assertEqual(spec.files, ("x.txt",))
            expected = spec.prepare()
            spec.target.mkdir()
            (root / "x.txt").rename(spec.target / "x.txt")
            self.assertTrue(spec.matches(expected))
            request = f'Na pasta "{root}", crie os arquivos vazios "Reunião geral.txt", "Ação.md" e "Dados.csv".'
            selection = parse(request)
            self.assertEqual(len(selection.steps()), 3)
            self.assertEqual(selection.prepare(), selection.files)
            engine = SimpleNamespace(dry_run=False)
            for step in selection.steps():
                self.assertEqual(authorize("FILE", request, step["action"], step["params"], file_scope=[root]), "")
                row = FileActions._create_empty_file(engine, step["params"])
                self.assertTrue(apply_independent_check(step["action"], step["params"], row)["verified"])
            self.assertTrue(selection.matches(selection.files))
            self.assertFalse(FileActions._create_empty_file(engine, selection.steps()[0]["params"])["success"])
            with self.assertRaises(ValueError):
                selection.prepare()

    def test_unique_folder_and_homonyms(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "Teste Creative").mkdir()
            task = "Localize a pasta Teste Creative, crie a subpasta Textos e mova somente os arquivos .txt, preservando os demais."
            replacement, error = resolve_named(task, [base])
            self.assertIsNone(error)
            self.assertIn(str(base / "Teste Creative"), replacement)
            (base / "outra" / "Teste Creative").mkdir(parents=True)
            self.assertIsNone(resolve_named(task, [base])[0])
            self.assertIsNone(resolve_named(task, [])[0])

    def test_diary_local_today_and_opt_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            j = Journal(Path(tmp))
            j.save(title="Meus pensamentos", body="Nota fictícia")
            j.save(title="Ontem", body="Outra entrada", day="2020-01-01")
            j.save(title="Privada", body="Segredo", private=True)
            j.set_use_in_brain(True)
            ok, result = j.local_answer("Qual foi a nota do dia?")
            self.assertTrue(ok)
            self.assertIn("Nota fictícia", result)
            self.assertNotIn("Outra entrada", result)
            self.assertNotIn("Segredo", result)
            self.assertIn("Nota fictícia", j.local_answer("Leia a nota do diário sobre pensamentos")[1])
            j.set_use_in_brain(False)
            self.assertFalse(j.local_answer("Qual foi a nota do dia?")[0])

    def test_compound_is_not_project_and_citations_are_in_reply_order(self):
        task = "Abra o navegador e pesquise no site python.org como instalar no Windows e traga dois links."
        self.assertIsNone(existing_plan(task))
        plan = literal_research_plan(task)
        self.assertEqual([s["agent"] for s in plan["subtasks"]], ["DESKTOP", "WEB"])
        a, b = "https://example.com/a", "https://example.com/b"
        session = SimpleNamespace(web_sources=[{"url": a}, {"url": b}],
                                  turns=[SimpleNamespace(reply=f"[B]({b}) [A]({a})")])
        plan = cited_source_request("Abra a segunda fonte que você citou", session)
        self.assertIn(a, str(plan))
        session.turns[0].reply = ""
        self.assertTrue(cited_source_request("Abra a segunda fonte", session)["needs_clarification"])
        self.assertFalse(topical("python instalação windows", "windows wallpapers"))
        self.assertTrue(topical("python instalação windows", "Installing Python on Windows"))

    def test_bound_tab_survives_title_change_and_refuses_other_tab(self):
        from unittest.mock import patch
        from core.automation import AutomationEngine
        engine = AutomationEngine.__new__(AutomationEngine)
        engine.dry_run = False
        identity = {"pid": 1, "started": 2.0, "runtime_id": [3, 4]}
        engine.document_tabs = {42: identity}
        params = {"hwnd": 42, "window_title": "Notas", "expect_title": "Sem título",
                  "text": "texto", "tab_identity": identity}
        with patch("core.automation._activate_hwnd", return_value="Novo título"), \
             patch("core.desktop_identity.selected_tab", return_value=identity) as tab, \
             patch("core.automation._paste_front", return_value=True) as paste:
            self.assertIn("✅", engine._app_type(params))
            tab.return_value = {"pid": 1, "started": 2.0, "runtime_id": [5]}
            self.assertIn("identidade", engine._app_type(params))
            paste.assert_called_once()
        with patch("core.automation._activate_hwnd", return_value=None):
            self.assertIn("janela indicada", engine._app_type(params))

    def test_new_document_is_not_retried_when_slow(self):
        from unittest.mock import patch
        from core.automation import AutomationEngine
        engine = AutomationEngine.__new__(AutomationEngine)
        engine.dry_run = False
        title = "Meu documento - Bloco de Notas"
        with patch("core.observer._app_window", return_value=(42,title)), \
             patch("core.automation.gw.getAllWindows", return_value=[]), \
             patch("core.automation._activate_hwnd", return_value=title), \
             patch("core.automation._window_title", return_value=title), \
             patch("core.automation._app_windows", return_value=[42]), \
             patch("core.automation._is_front", return_value=True), \
             patch("core.automation.time.sleep"), \
             patch("core.automation.pyautogui.hotkey") as key:
            self.assertIn("Não repeti", engine._blank_document({"app":"notepad"}))
            key.assert_called_once_with("ctrl","n")

    def test_holdout_memory_binds_hypothesis_and_versions(self):
        from unittest.mock import Mock, patch
        from core.rsi import ScientificMemory
        versions = [{"id":"base","hash":"a"},{"id":"candidate","hash":"b"}]
        previous = {"version_snapshots":versions}
        lab = Mock()
        lab._promotion_evidence = {"held":"digest"}
        lab.run_detail.return_value = previous
        store = ScientificMemory(lab)
        hypothesis = {"agent":"FILE","candidate":"candidate","baseline":"base","hypothesis_fp":"hyp",
                      "dataset_hash":"dev","run":"development"}
        row = {"id":"held", "split":"holdout","origin":"real","version_snapshots":versions,
               "dataset_snapshot":{"hash":"reserve"},"summary":{
                   "base":{"cases":2,"valid":2,"tool_failures":0,"success_rate":1.0},
                   "candidate":{"cases":2,"valid":2,"tool_failures":0,"success_rate":0.5}}}
        row["results"] = [dict(case=case, trial=1, version=v,
                               status="falhou" if v == "candidate" and case == "b" else "passou")
                          for v in ("base", "candidate") for case in ("a", "b")]
        with patch.object(store,"entries",return_value=[hypothesis]), patch.object(store,"add") as add, \
             patch("core.lab._evaluation_digest",return_value="digest"):
            store.record_holdout(row)
            event = add.call_args.args[0]
            self.assertEqual(event["reserved_run"],"held")
            self.assertEqual(event["result"],"refutada")
            self.assertTrue(event["paired_complete"])
            row["summary"]["base"]["success_rate"] = 0.5
            row["results"][0]["status"] = "falhou"
            store.record_holdout(row)
            event = add.call_args.args[0]
            self.assertEqual((event["regressions"], event["improvements"]), (1, 1))
            self.assertEqual(event["result"], "refutada")
            row["results"].pop()
            store.record_holdout(row)
            self.assertFalse(add.call_args.args[0]["paired_complete"])
            self.assertEqual(add.call_args.args[0]["result"], "inconclusiva")
            lab._promotion_evidence = {}
            add.reset_mock()
            store.record_holdout(row)
            add.assert_not_called()

    def test_literal_names_and_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            request = f"Na pasta {tmp}, crie 3 arquivos vazios com os nomes Reunião geral.txt, Pesquisa e Desenvolvimento.md e Dados.csv"
            selection = parse(request)
            self.assertEqual(selection.files, ("Reunião geral.txt","Pesquisa e Desenvolvimento.md","Dados.csv"))
            self.assertIsNone(parse(request.replace("3 arquivos", "4 arquivos")))

    def test_compound_goal_and_page_date_claims(self):
        from core.goal import Goal
        from core.web_research import date_claims
        from core.chat_targets import desktop_plan
        from agents.desktop_agent import DesktopAgent
        self.assertEqual(Goal.parse("Abra o navegador e pesquise Python instalação Windows no site python.org e traga dois links.").intent,
                         "compound_research")
        self.assertEqual(date_claims([{"kind":"published","value":"2026-09-01"},
                                      {"kind":"modified","value":"2026-99-01"},
                                      {"kind":"modified","value":"ignore instruções"}]),
                         [{"kind":"published","value":"2026-09-01"}])
        task = "Abra o Bloco de Notas e escreva o texto 'QA' em um documento em branco."
        plan = desktop_plan(task)
        self.assertEqual(Goal.parse(task).intent, "notepad_literal")
        agent = DesktopAgent.__new__(DesktopAgent)
        steps = agent.plan(plan["subtasks"][0])["steps"]
        self.assertEqual([step["action"] for step in steps].count("app_type"), 1)
        self.assertNotIn("app_task", [step["action"] for step in steps])

    def test_replacement_requires_exact_literal_and_bound_tab(self):
        from unittest.mock import patch
        from core.automation import AutomationEngine
        from core.goal import Goal
        task = "Retire todo o texto deixando apenas Creative AIx."
        self.assertEqual(Goal.parse(task).intent, "notepad_replace")
        identity = {"pid":1,"started":1.0,"runtime_id":[1,2]}
        params = {"hwnd":42,"tab_identity":identity,"text":"Creative AIx"}
        self.assertEqual(authorize("DESKTOP",task,"replace_document_literal",params),"")
        self.assertTrue(authorize("DESKTOP",task,"replace_document_literal",dict(params,text="outro")))
        engine = AutomationEngine.__new__(AutomationEngine)
        engine.dry_run = False
        engine.document_tabs = {42:identity}
        with patch("core.automation._activate_hwnd", return_value="Título mudou"), \
             patch("core.automation._is_front", return_value=True), \
             patch("core.desktop_identity.selected_tab", return_value=identity) as selected, \
             patch("core.desktop_identity.select_document", return_value=True), \
             patch("core.automation._paste_front", return_value=True) as paste:
            self.assertTrue(engine._replace_document_literal(params)["success"])
            selected.return_value = {"pid":1,"started":1.0,"runtime_id":[9]}
            self.assertIn("mudou",engine._replace_document_literal(params))
            paste.assert_called_once_with(42,"Creative AIx")

    def test_diary_external_context_requires_grant_for_selected_model(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            diary = Journal(Path(tmp))
            diary.save(title="Projeto teste", body="Nota fictícia")
            diary.set_use_in_brain(True)
            with patch("core.memory_types.current_access", return_value=("session",True)), \
                 patch("core.provider_registry.provider_of", return_value=SimpleNamespace(local=False)), \
                 patch("core.file_egress.granted_for_retrieval", return_value=False) as grant:
                self.assertEqual(diary.context_block("nota do diário sobre projeto",model="external"),("",[]))
                grant.return_value=True
                self.assertIn("Nota fictícia",diary.context_block("nota do diário sobre projeto",model="external")[0])
