import unittest
from unittest.mock import patch
from core.chat_targets import browser_plan
from core.web_read import literal_research_plan
from desktop.controller_reply import step_reply


class ArtifactReplyTests(unittest.TestCase):
    def test_local_observer_answer_says_what_happened(self):
        # Visto no app real ao abrir um site: a resposta inteira era "Pós-condição local conferida"
        turn = {"say": "", "summary": ""}
        step_reply(turn, {"action": "open_url", "success": True, "verified": True, "params": {},
                          "result": "Opera: https://exemplo.test aberto.",
                          "independent_check": {"method": "user_browser_page", "version": "effect-observer-v1",
                                                "observed": "Pós-condição local conferida", "ok": True}}, "")
        self.assertEqual(turn["say"], "Opera: https://exemplo.test aberto.")

    def reply(self, action, method, observed, files, folder="", **params):
        turn = {"say": "", "summary": ""}
        step_reply(turn, {"action": action, "success": True, "verified": True, "params": params,
                          "artifacts": {"files": files, "folder": folder},
                          "independent_check": {"method": method, "observed": observed, "ok": True}}, "")
        return turn["say"]

    def test_delivery_says_what_was_made_not_how_it_was_checked(self):
        # Respostas vistas no app real: "3/3 arquivos correspondem ao manifesto" e "Fluxo de Caixa"
        sheet = self.reply("create_workbook", "workbook_reopen_requested_cells", "Fluxo de Caixa",
                           ["C:/x/fluxo.xlsx"])
        self.assertIn("Criei a planilha fluxo.xlsx", sheet)
        edited = self.reply("edit_project", "project_manifest_sha256", "3/3 arquivos correspondem ao manifesto",
                            ["C:/p/soma/a.py", "C:/p/soma/README.md"], "C:/p/soma", summary="Adicionei --json.")
        self.assertTrue(edited.startswith("Adicionei --json. Alterei a.py, README.md na pasta soma"), edited)
        self.assertNotIn("manifesto", edited)
        self.assertIn("não foi executado", edited)

    def test_other_checks_keep_their_own_observation(self):
        said = self.reply("create_workbook", "workbook_requested_grades", "Notas solicitadas conferidas.",
                          ["C:/x/notas.xlsx"])
        self.assertEqual(said, "Notas solicitadas conferidas.")


class Autonomy(unittest.TestCase):
    def test_open_only_and_compound(self):
        from core.chat_targets import desktop_plan
        from agents.desktop_agent import DesktopAgent
        for name in ("calculadora", "Spotify", "Paint"):
            task = desktop_plan("Abra a " + name)["subtasks"][0]
            actions = [s["action"] for s in DesktopAgent().plan(task)["steps"]]
            self.assertEqual(actions, ["app_search", "wait"])
        self.assertIsNone(desktop_plan("Abra a calculadora e calcule 8 + 7"))

    def test_context(self):
        from core.paths import extract_path
        from core.brain import Brain
        self.assertIsNone(extract_path("https://www.python.org/downloads/"))
        self.assertEqual(extract_path("https://example.org e C:/projeto"), "C:/projeto")
        brain = Brain("../vault")
        self.assertTrue(brain.find_references("volume", agent="DESKTOP"))
        self.assertFalse(brain.find_references("volume", agent="DATA"))

    def test_domain_and_aliases(self):
        from core.web_research import source_domain, matches_domain, topical
        domain = source_domain("versões do Python no site python.org e cite dois links")
        self.assertEqual(domain, "python.org")
        self.assertTrue(matches_domain("https://docs.python.org/3", domain))
        for host in ("notpython.org", "python.org.example.com", "dicio.com.br"):
            self.assertFalse(matches_domain("https://" + host, domain))
        self.assertTrue(topical("laptops", "Notebook"))
        self.assertTrue(topical("celular", "Smartphones"))

    def test_voice_and_text_preserve_effect_but_not_after_failure(self):
        for voice, name in [(True, "Spotify"), (False, "Paint")]:
            turn = {"voice": voice}
            step_reply(turn, dict(action="app_search", success=True, params={"name": name},
                                  result="✅ " + name), "")
            step_reply(turn, dict(action="wait", success=True), "")
            self.assertIn(name, turn["say"])
            step_reply(turn, dict(action="app_task", success=False), "Tudo certo")
            self.assertFalse(turn["say"] or turn["summary"])

    def test_unrelated_results(self):
        from core.web_research import topical
        query = "melhores notebooks custo benefício de 2026"
        self.assertFalse(topical(query, "Melhores Destinos - passagens aéreas 2026"))
        self.assertTrue(topical(query, "Guia de notebook para estudo"))

    def test_browser_and_project(self):
        from agents.desktop_agent import DesktopAgent
        for text in ("abre pra mim o meu navegador", "abrir o navegador padrão", "abra meu browser"):
            sub = browser_plan(text)["subtasks"][0]
            self.assertEqual(DesktopAgent().plan(sub)["steps"][0]["action"], "app_search")
        for text in ("abra o site no navegador", "não abra o navegador", "abra o navegador e envie um email"):
            self.assertIsNone(browser_plan(text))

    def test_links_preserve_topic_and_private_context(self):
        for topic in ("melhores notebooks de 2026", "artigos sobre energia solar"):
            plan = literal_research_plan("traga para mim links dos " + topic)
            self.assertEqual(plan["subtasks"][0]["params"]["query"], topic)
        self.assertIsNone(literal_research_plan("liste links dos meus arquivos"))

    def test_provider_failure_falls_back_without_disclosing_exception(self):
        from core.web_research import PublicWebReader
        reader = PublicWebReader()
        with patch.object(reader, "_server_search", side_effect=ValueError("private")), \
                patch.object(reader, "_check"), patch.object(reader, "read", return_value={}) as read:
            self.assertEqual(reader.search("tema"), [])
            self.assertEqual(read.call_count, 3)                 # Bing, DuckDuckGo e Wikipédia
            self.assertNotIn("private", repr(reader.search_attempts))
