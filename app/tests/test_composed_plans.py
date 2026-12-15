"""C01 além do nó único: planos compostos com vários nós no headless, com executor real e DOCX reaberto.

Cobre destino explícito, conteúdo verificável, ordem dos nós, repetição sem sobrescrita e retomada após
interrupção. O planejamento é simulado (Mock); a validação com modelos reais fica em eval_real_tasks.py.
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

DOC = {"action": "create_document", "params": {"format": "docx", "manifest": {
    "name": "resumo", "title": "Resumo", "paragraphs": ["Conteúdo da entrega."]}}}


class ComposedPlans(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).resolve().parents[1] / "memory" / "test_tmp"
        base.mkdir(parents=True, exist_ok=True)
        self._tmp = tempfile.TemporaryDirectory(dir=base)
        self.root = Path(self._tmp.name).resolve()
        self.folder = self.root / "relatorios"
        self.goal = f'Crie a pasta "{self.folder}" e, dentro dela, um documento DOCX com o título "Resumo".'
        from core.task_ledger import TaskLedger
        self.ledger = TaskLedger(self.root / "ledger")
        env = {"CREATIVE_AIX_ACTION_LOG": str(self.root / "a.jsonl"), "LOCALAPPDATA": str(self.root / "local")}
        self._patches = [patch.dict(os.environ, env),
                         patch("core.task_ledger.get_ledger", return_value=self.ledger)]
        for item in self._patches:
            item.start()

    def tearDown(self):
        for item in reversed(self._patches):
            item.stop()
        self.ledger = None
        self._tmp.cleanup()

    def compile(self, subtasks):
        from core.headless import compile_goal
        from core.lab_budget import Budget
        maestro = Mock()
        maestro.analyze.return_value = {"subtasks": subtasks}
        folder_agent, code = Mock(), Mock()
        folder_agent.plan.return_value = {"steps": [{"action": "create_folder", "params": {"path": str(self.folder)}}]}
        code.plan.return_value = {"steps": [DOC]}
        return compile_goal(self.goal, "s", budget=Budget(1, 60, 4, 10000, lambda: False), allow_models=True,
                            maestro=maestro, agents={"FILE": folder_agent, "CODE": code})

    def execute(self, request, task="c01", **kwargs):
        from core.headless import execute
        from core.lab_budget import Budget
        return execute(request, self.ledger, task, budget=Budget(0, 60, 0, 0, lambda: False), **kwargs)

    def assert_delivered(self, result, names=("resumo.docx",)):
        from scripts.eval_real_tasks import g_composed
        self.assertTrue(g_composed(self.root, result)["passed"], result)
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), sorted(names))

    def test_model_plan_with_folder_and_dependent_document_is_not_duplicated(self):
        request = self.compile([{"agent": "FILE", "task": f'Crie a pasta "{self.folder}"'},
                                {"agent": "CODE", "task": "DOCX", "depends_on": 1}])
        self.assertEqual([(n["agent"], n.get("depends_on")) for n in request["plan"]["subtasks"]],
                         [("FILE", None), ("CODE", 1)])
        self.assert_delivered(self.execute(request))

    def test_document_node_before_folder_node_still_lands_in_the_requested_folder(self):
        # A entrega na pasta pedida acontece depois de todos os nós: a ordem proposta não perde o artefato.
        request = self.compile([{"agent": "CODE", "task": "DOCX"},
                                {"agent": "FILE", "task": f'Crie a pasta "{self.folder}"'}])
        self.assert_delivered(self.execute(request))

    def test_repeating_the_request_never_overwrites_the_first_delivery(self):
        self.assert_delivered(self.execute(self.compile([{"agent": "CODE", "task": "DOCX"}]), task="a"))
        first = (self.folder / "resumo.docx").read_bytes()
        again = self.compile([{"agent": "CODE", "task": "DOCX"}])
        self.assertEqual(len(again["plan"]["subtasks"]), 1)         # pasta já existe: nada a compor
        self.assert_delivered(self.execute(again, task="b"), names=("resumo.docx", "resumo (2).docx"))
        self.assertEqual((self.folder / "resumo.docx").read_bytes(), first)

    def test_interrupted_after_folder_resumes_and_delivers_once(self):
        from core.composed_runtime import GraphStopped, LedgerUnavailable
        request = self.compile([{"agent": "CODE", "task": "DOCX"}])
        with self.assertRaises(GraphStopped):
            self.execute(request, cancelled=lambda: self.folder.exists())
        self.assertTrue(self.folder.is_dir())
        self.assertEqual(list(self.folder.iterdir()), [])
        self.assert_delivered(self.execute(request, resume=True))
        # Retomar de novo um pedido concluído é recusado sem repetir efeitos.
        with self.assertRaisesRegex(LedgerUnavailable, "já concluída"):
            self.execute(request, resume=True)
        self.assertEqual([p.name for p in self.folder.iterdir()], ["resumo.docx"])


if __name__ == "__main__":
    unittest.main()


class ExcelAndSummaryAreDeliveries(unittest.TestCase):
    """Eval v2 (V08, V09): "planilha Excel" e "resuma em um documento Markdown" ficavam como pedido aberto; o
    artefato ficava só no armazenamento gerenciado e o runtime dizia "verified"."""

    def test_excel_and_markdown_summary_become_deliveries_with_destination(self):
        from core.goal import Goal
        cases = {'Crie uma planilha Excel na pasta "C:\\x" com as notas Ana 8.': ("xlsx", "C:\\x", ()),
                 'Leia o arquivo "C:\\x\\i.txt" e resuma em um documento Markdown na pasta "C:\\x".':
                     ("md", "C:\\x", ("C:\\x\\i.txt",))}
        for goal, (fmt, destination, sources) in cases.items():
            contract = Goal.parse(goal)
            self.assertEqual((contract.intent, contract.expected, contract.destination, contract.sources),
                             ("deliver_artifact", fmt, destination, sources))

    def test_opening_the_excel_application_is_not_an_artifact_request(self):
        from core.document_artifact import requested_format
        for goal in ("Abra o Excel", "Abra o arquivo no Excel e some a coluna", "resuma este texto",
                     "Crie um gráfico no Excel aberto"):
            self.assertEqual(requested_format(goal), "", goal)


class FolderAndWorkbook(ComposedPlans):
    def test_folder_and_workbook_lands_inside_the_new_folder(self):
        from core.headless import compile_goal
        from core.lab_budget import Budget
        from scripts.eval_real_tasks import found
        folder = self.root / "financeiro"
        goal = f'Crie a pasta "{folder}" e, dentro dela, uma planilha Excel com as colunas Data e Valor.'
        maestro, data = Mock(), Mock()
        maestro.analyze.return_value = {"subtasks": [{"agent": "DATA", "task": "planilha"}]}
        data.plan.return_value = {"steps": [{"action": "create_workbook", "params": {"manifest": {
            "name": "financeiro", "sheets": [{"title": "Dados", "rows": [["Data", "Valor"]]}]}}}]}
        request = compile_goal(goal, "s", budget=Budget(1, 60, 4, 10000, lambda: False), allow_models=True,
                               maestro=maestro, agents={"DATA": data})
        self.assertEqual([n["agent"] for n in request["plan"]["subtasks"]], ["FILE", "DATA"])
        result = self.execute(request)
        self.assertEqual(result["status"], "verified")
        self.assertEqual(len(found(folder, ".xlsx")), 1)

    test_model_plan_with_folder_and_dependent_document_is_not_duplicated = None
    test_document_node_before_folder_node_still_lands_in_the_requested_folder = None
    test_repeating_the_request_never_overwrites_the_first_delivery = None
    test_interrupted_after_folder_resumes_and_delivers_once = None
