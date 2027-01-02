"""Avaliação paga de 16/12/2026: no caminho headless o Maestro mandava pedidos de docx/pdf/markdown ao agente de
Arquivos, que não propõe passo nenhum (POL-000). A regra do app de desktop agora vale para os dois caminhos."""
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from core.document_artifact import artifact_route, requested_format, source_files, sources_text


class ArtifactRouteTests(unittest.TestCase):
    def test_explicit_format_goes_to_the_agent_that_produces_it(self):
        self.assertEqual(artifact_route('Crie um documento Word na pasta "C:/x" com o título "A"')["subtasks"][0]["agent"], "CODE")
        self.assertEqual(artifact_route('Crie uma planilha Excel na pasta "C:/x" com Ana 8')["subtasks"][0]["agent"], "DATA")
        self.assertIsNone(artifact_route("abre o bloco de notas"))

    def test_request_that_reads_a_source_keeps_the_maestro(self):
        self.assertIsNone(artifact_route('Leia "C:/x/a.txt" e crie um documento Markdown na pasta "C:/x"',
                                         sources=("C:/x/a.txt",)))

    def test_headless_uses_the_route_without_asking_the_maestro(self):
        from core.headless import compile_goal
        asked = []
        maestro = SimpleNamespace(analyze=lambda goal, conversation="": asked.append(goal) or {})
        planned = []
        agents = {"CODE": SimpleNamespace(plan=lambda sub, context="": planned.append(sub["agent"]) or {"steps": []})}
        budget = SimpleNamespace(usd=1.0, calls_limit=5)
        try:
            compile_goal('Crie um PDF na pasta "C:/x" com o título "Proposta"', "s", budget=budget,
                         allow_models=True, maestro=maestro, agents=agents)
        except Exception:
            pass                                    # o plano do agente falso é vazio; só importa quem roteou
        self.assertEqual(asked, [])
        self.assertEqual(planned, ["CODE"])                 # chegou ao agente que produz o PDF

    def test_copying_read_text_reads_first_then_the_document_uses_it(self):
        """H09 do holdout: o Maestro mandava "leia e crie um Markdown com o texto lido" só ao agente de Arquivos."""
        import tempfile
        from pathlib import Path
        from core.headless import compile_goal
        with tempfile.TemporaryDirectory() as root:
            source = Path(root) / "ideias.txt"
            source.write_text("Ideia principal: receitas.", encoding="utf-8")
            goal = f'Leia o arquivo "{source}" e crie um documento Markdown na pasta "{root}" com o título "Ideias" contendo o texto lido.'
            asked = []
            maestro = SimpleNamespace(analyze=lambda goal, conversation="": asked.append(goal) or {})
            step = {"action": "create_document", "params": {"format": "md", "folder": root, "manifest": {
                "name": "ideias", "title": "Ideias", "blocks": [{"type": "heading", "level": 1, "text": "Ideias"}]}}}
            agents = {"CODE": SimpleNamespace(plan=lambda sub, context="": {"steps": [dict(step)]})}
            result = compile_goal(goal, "s", budget=SimpleNamespace(usd=1.0, calls_limit=5), allow_models=True,
                                  maestro=maestro, agents=agents)
        nodes = result["plan"]["subtasks"]
        self.assertEqual(asked, [])
        self.assertEqual([n["agent"] for n in nodes], ["FILE", "CODE"])
        self.assertEqual(nodes[0]["steps"][0]["action"], "read_file")
        self.assertEqual(nodes[1]["depends_on"], 1)
        self.assertIn("{output_text_1}", str(nodes[1]["steps"][0]["params"]["manifest"]))

    def test_summary_of_the_read_text_stays_with_the_maestro(self):
        from core.goal import Goal
        from core.headless import _source_copy_route
        goal = 'Leia o arquivo "C:/t/i.txt" e resuma em um documento Markdown na pasta "C:/t"'
        self.assertIsNone(_source_copy_route(goal, Goal.parse(goal)))


class Sources(unittest.TestCase):
    """01/01: "resume o relatorio.docx" criava outro relatorio.docx, com texto inventado, sem ler nada."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1] / "memory")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "ata.txt").write_text("A compra do caminhão ficou para março.", encoding="utf-8")

    def test_the_file_that_is_read_is_not_what_was_asked_for(self):
        for said, expected in ((f"resume o {self.root}/relatorio.docx", ""), ("resume o relatorio.pdf em 3 linhas", ""),
                               (f"faz um resumo do {self.root}/relatorio.docx em {self.root}/resumo.txt", ""),
                               (f"gera um pdf do {self.root}/relatorio.docx", "pdf"),
                               ("resume o relatorio.docx em pdf", "pdf"), ("faz uma apresentação em pptx do relatorio.docx", "pptx"),
                               (f"cria {self.root}/gatos.docx com duas frases", "docx"),
                               ("ajuste o título do relatorio.docx", "docx")):
            self.assertEqual(requested_format(said), expected, said)

    def test_sources_without_quotes_are_seen(self):
        ata = os.path.normpath(self.root / "ata.txt")
        self.assertEqual(source_files(f"gera um pdf do {self.root}/ata.txt"), ([ata], []))
        self.assertEqual(source_files(f"gera um pdf do {self.root}/nada.txt")[1], [f"{self.root}/nada.txt"])
        self.assertEqual(source_files(f"cria {self.root}/novo.docx sobre gatos"), ([], []))
        with mock.patch("core.ai_client.local_brain", return_value="ollama:x"):
            self.assertIsNone(artifact_route(f"gera um pdf do {self.root}/ata.txt"))
            self.assertIsNotNone(artifact_route(f"gera um pdf em {self.root}/novo.pdf sobre gatos"))
        with mock.patch("core.ai_client.local_brain", return_value=""):
            self.assertIsNotNone(artifact_route(f"gera um pdf do {self.root}/ata.txt"), "no modo API não há laço")

    def test_a_file_named_with_article_and_owner_is_the_source(self):
        """02/01: "resume o meu relatório final.docx", sem esse arquivo, gerava um resumo inventado e dizia "conferidos"."""
        for said, expected in (("resume o meu relatório final.docx", ""), ("analisa a minha nossa ata.pdf", ""),
                               ("resume o meu relatório final.docx em pdf", "pdf")):
            self.assertEqual(requested_format(said), expected, said)
        self.assertEqual(source_files("resume o meu relatório final.docx"), ([], ["final.docx"]))
        (self.root / "relatório final.txt").write_text("x", encoding="utf-8")
        found = source_files(f'resume o meu relatório final.txt que está na pasta "{self.root}"')[0]
        self.assertEqual(found, [os.path.normpath(self.root / "relatório final.txt")])

    def test_without_the_file_the_person_is_asked_where_it_is(self):
        from agents.maestro import Maestro
        from core.local_helper import Route
        said = "resume o meu relatório final.docx"
        with mock.patch("core.local_helper.route", return_value=Route("acao", (("FILE", said),))):
            plan = Maestro._local_plan(said)
        self.assertEqual(plan["subtasks"], [])
        self.assertIn("Diga em que pasta", plan["message"])
        # "a lista do mercado.txt" é o nome do que vai ser criado, não uma fonte a ler
        with mock.patch("core.local_helper.route", return_value=Route("acao", (("FILE", "cria a lista do mercado.txt"),))):
            self.assertTrue(Maestro._local_plan("cria a lista do mercado.txt")["subtasks"])

    def test_a_missing_source_is_told_by_name(self):
        from agents.maestro import Maestro
        from core.local_helper import Route
        said = f"resume o {self.root}/relatorio.docx"
        with mock.patch("core.local_helper.route", return_value=Route("conversa")):
            plan = Maestro._local_plan(said)
            self.assertIn("Não encontrei relatorio.docx em", plan["message"])
            self.assertTrue(Maestro._local_plan(f"resume o {self.root}/ata.txt").get("needs_clarification"))

    def test_a_question_or_a_refusal_is_not_covered_by_the_delivery_warning(self):
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        import eval_local_brain as harness
        from core.local_helper import Route
        from core.task_ledger import TaskLedger
        from desktop.controller import Controller
        missing = "Não encontrei nada.txt em C:/x."
        for plan, error in (({"limitation": True, "subtasks": [], "message": missing}, "limitation: " + missing),
                            ({"needs_clarification": True, "subtasks": [], "question": "Qual arquivo?"}, "clarification_required")):
            with tempfile.TemporaryDirectory(dir=self.root) as folder:
                c, entries = harness.build(Path(folder)), []
                c.maestro.analyze = mock.Mock(return_value=plan)
                with mock.patch.object(Controller, "_emit") as shown, mock.patch.object(Controller, "_after_turn"), \
                        mock.patch("core.task_ledger.get_ledger", return_value=TaskLedger(Path(folder))), \
                        mock.patch("desktop.controller.history_store.append", side_effect=entries.append), \
                        mock.patch("core.session.Session.save"), mock.patch("core.session.Session.remember_active"), \
                        mock.patch("core.user_settings.load", return_value={"plan_review": False}), \
                        mock.patch("core.local_helper.route", return_value=Route("acao", (("FILE", "gera um pdf"),))), \
                        mock.patch("core.ai_client.local_brain", return_value="ollama:x"), \
                        mock.patch("core.action_logger.log_action"):
                    c._run(f"gera um pdf do {self.root}/nada.txt", False, False, 1)
            self.assertEqual(entries[-1]["error"], error)
            self.assertNotIn("artifact_delivery_error", entries[-1], "a palavra interna aparecia na resposta")
            self.assertIn(plan.get("message") or plan["question"],
                          [call.args[1].get("msg") for call in shown.call_args_list if call.args[0] == "error"])

    def test_a_file_the_loop_wrote_in_the_right_place_is_delivered(self):
        from core.artifact_export import made_in_place, proven
        from core.goal import Goal
        made = self.root / "resumo.docx"
        made.write_bytes(b"PK")
        from core.file_tools import _digest
        from core.verification import independent_check
        receipt = lambda digest: independent_check("work_task", {}, {"expected": {str(made): digest}})
        row = {"action": "work_task", "success": True, "independent_check": receipt(_digest(made)),
               "artifacts": {"files": [str(made)]}}
        ask = lambda said, **change: SimpleNamespace(contract=Goal.parse(said), evidence=[{**row, **change}], exported=[])
        said = f"quero um resumo do {self.root}/ata.txt em word, salva em {made}"
        run = ask(said)
        run.exported = made_in_place(run)
        self.assertTrue(proven(run), (run.contract, run.exported))
        self.assertEqual(made_in_place(ask(said, independent_check=receipt("outro"))), [], "sem conferência não há prova")
        self.assertEqual(made_in_place(ask(said.replace("resumo.docx", "outro.docx"))), [], "outro nome não é a entrega")

    def test_the_planner_that_writes_at_once_receives_the_text(self):
        self.assertIn("caminhão ficou para março", sources_text(f"faz um pptx do {self.root}/ata.txt"))
        self.assertEqual(sources_text("faz um pptx sobre gatos"), "")
        from agents.code_agent import CodeAgent
        said = f"faz um pptx do {self.root}/nada.txt"
        plan = CodeAgent().plan({"task": said, "original_task": said})
        self.assertEqual(plan["steps"], [])
        self.assertIn("Não encontrei", plan["error"])


if __name__ == "__main__":
    unittest.main()
