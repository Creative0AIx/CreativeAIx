"""G7: entrega do documento no destino pedido em linguagem natural, com criação exclusiva e prova SHA-256."""
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.artifact_export import ExportRefused, check_destination, export, requested_destination
from core.goal import Goal, quoted_roles
from core.paths import known_folder
from core.task_ledger import TaskLedger


def record_for(path: Path) -> dict:
    data = path.read_bytes()
    return {"artifact_id": "a" * 32, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}


class DestinationTests(unittest.TestCase):
    def test_a_new_file_named_right_after_the_verb_is_the_destination(self):
        """31/12: "cria C:\\x\\agenda.xlsx com as colunas..." deixava a planilha só nos arquivos gerados."""
        import tempfile
        from core.artifact_export import requested_destination, requested_name
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "agenda.xlsx").as_posix()
            self.assertEqual(requested_name(f"cria {path} com as colunas dia e tarefa"), "agenda.xlsx")
            self.assertEqual(Path(requested_destination(f"cria {path} com as colunas dia e tarefa")), Path(folder))
            missing = Path(folder, "falta.docx").as_posix()
            self.assertEqual(requested_name(f"leia {missing} e crie um Word"), "")

    def test_natural_language_destination(self):
        self.assertEqual(requested_destination("Gere um PDF do resumo e salve na área de trabalho"),
                         known_folder("Desktop"))
        self.assertEqual(requested_destination("faça o relatório em Word e grava em documentos"),
                         known_folder("Documents"))
        self.assertEqual(requested_destination("exporta a planilha pra pasta downloads"), known_folder("Downloads"))
        # Pasta citada como assunto, sem pedido de salvar, não é destino
        self.assertEqual(requested_destination("Gere um PDF sobre documentos fiscais na conversa"), "")
        self.assertEqual(requested_destination("salve na área de trabalho", "C:\\pedido\\explicito"),
                         "C:\\pedido\\explicito")

    def test_creation_verb_with_folder_is_a_destination(self):
        """/claude: "crie uma planilha na pasta Documentos" deixava a planilha só nos arquivos gerados."""
        cases = {"crie uma planilha de gastos na pasta Documentos": known_folder("Documents"),
                 "crie uma planilha de gastos na área de trabalho": known_folder("Desktop"),
                 "gere o relatório em PDF na pasta downloads": known_folder("Downloads"),
                 "crie uma planilha em C:\\Relatorios": "C:\\Relatorios",
                 # assunto, não destino
                 "crie um relatório em PDF sobre documentos fiscais": "",
                 "crie uma planilha com meus gastos": ""}
        for task, folder in cases.items():
            with self.subTest(task):
                self.assertEqual(requested_destination(task), folder)

    def test_spreadsheet_with_destination_is_a_delivery(self):
        goal = Goal.parse("crie uma planilha de gastos na pasta Documentos")
        self.assertEqual((goal.intent, goal.expected, goal.destination),
                         ("deliver_artifact", "xlsx", known_folder("Documents")))
        self.assertEqual(Goal.parse("crie uma planilha com meus gastos").intent, "open")

    def test_contract_carries_destination(self):
        goal = Goal.parse("Gere um PDF com o resumo e salve na área de trabalho")
        self.assertEqual((goal.intent, goal.expected, goal.destination), ("deliver_artifact", "pdf",
                                                                           known_folder("Desktop")))

    def test_a_named_file_is_a_folder_and_a_name(self):
        """31/12: "cria um Word em C:\\x\\ata.docx" tratava ata.docx como pasta, e o arquivo não chegava lá."""
        from core.artifact_export import requested_name
        with tempfile.TemporaryDirectory() as folder:
            for said in (f"cria um documento word em {folder}\\ata.docx com o texto oi",
                         f'cria um documento word em "{folder}\\ata.docx" com o texto oi'):
                contract = Goal.parse(said)
                self.assertEqual((contract.destination, contract.sources), (folder, ()), said)
                self.assertEqual(requested_name(said, quoted_roles(said)[1]), "ata.docx")
            self.assertEqual(requested_name(f"salva o pdf em {folder}"), "")
            self.assertEqual(requested_destination(f"faz um pdf chamado compras.pdf em {folder} com a lista"), folder)

    def test_quoted_delivery_folder_is_destination_not_source(self):
        # Antes: "na pasta "C:\..."" virava origem a ler e o artefato era bloqueado ("origem não lida")
        cases = [('Crie uma planilha XLSX na pasta "C:\\saida" chamada a.xlsx', (), "C:\\saida"),
                 ('Crie a pasta "C:\\rel" e, dentro dela, um documento DOCX', (), "C:\\rel"),
                 ('Gere um PDF com o resumo de "C:\\dados\\a.txt" e salve na pasta "C:\\out"', ("C:\\dados\\a.txt",), "C:\\out"),
                 ('Leia os arquivos da pasta "C:\\dados" e gere um relatório em PDF', ("C:\\dados",), "")]
        for task, sources, destination in cases:
            with self.subTest(task=task):
                goal = Goal.parse(task)
                self.assertEqual(goal.intent, "deliver_artifact")
                self.assertEqual((goal.sources, goal.destination), (sources, destination))

    def test_refused_destinations(self):
        with tempfile.TemporaryDirectory() as tmp:
            for folder in ("\\\\servidor\\pasta", "relativo\\pasta", str(Path(tmp) / "nao-existe"), "",
                           "C:\\Windows", str(Path(tmp) / "AppData" / "x")):
                with self.subTest(folder=folder), self.assertRaises(ExportRefused):
                    if "AppData" in folder:
                        Path(folder).mkdir(parents=True)
                    check_destination(folder)


class ExportTests(unittest.TestCase):
    def setUp(self):
        # A pasta temporária do teste fica dentro de AppData, recusada em produção
        internal = patch("core.artifact_export._INTERNAL", ())
        internal.start()
        self.addCleanup(internal.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.source = self.root / "gerenciado" / "relatorio.pdf"
        self.source.parent.mkdir()
        self.source.write_bytes(b"%PDF-1.7 conteudo conferido")
        self.dest = self.root / "destino"
        self.dest.mkdir()

    def test_exclusive_create_never_overwrites(self):
        existing = self.dest / "relatorio.pdf"
        existing.write_bytes(b"arquivo da pessoa")
        proof = export(str(self.source), str(self.dest), record_for(self.source))
        self.assertEqual(Path(proof["path"]).name, "relatorio (2).pdf")
        self.assertEqual(existing.read_bytes(), b"arquivo da pessoa")
        self.assertEqual(Path(proof["path"]).read_bytes(), self.source.read_bytes())
        self.assertEqual(proof["method"], "exclusive_create_sha256")

    def test_receipt_mismatch_copies_nothing(self):
        record = record_for(self.source)
        self.source.write_bytes(b"%PDF-1.7 alterado depois do recibo")
        with self.assertRaisesRegex(ExportRefused, "recibo"):
            export(str(self.source), str(self.dest), record)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_failed_postcondition_removes_only_the_new_copy(self):
        from core import artifact_export
        real = artifact_export._digest
        calls = []

        def digest(path):
            calls.append(path)
            size, value = real(path)
            return (size, "0" * 64) if path.parent == self.dest else (size, value)
        with patch.object(artifact_export, "_digest", side_effect=digest):
            with self.assertRaisesRegex(ExportRefused, "não confere"):
                export(str(self.source), str(self.dest), record_for(self.source))
        self.assertEqual(list(self.dest.iterdir()), [])
        self.assertTrue(self.source.is_file())

    def test_cancel_before_write(self):
        with self.assertRaises(ExportRefused):
            export(str(self.source), str(self.dest), record_for(self.source), should_stop=lambda: True)
        self.assertEqual(list(self.dest.iterdir()), [])


class ControllerExportTests(unittest.TestCase):
    """Pedido convencional de DOCX com destino: documento gerenciado, cópia exclusiva, prova e objetivo verificado."""

    def setUp(self):
        internal = patch("core.artifact_export._INTERNAL", ())
        internal.start()
        self.addCleanup(internal.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.ledger = TaskLedger(self.root / "ledger")

    def deliver(self, destination):
        from core.context_manager import ContextManager
        from core.document_artifact import build_document
        from tests.test_task_ledger import ControllerIntegration
        harness = ControllerIntegration("test_conventional_requests_run_three_graphs_through_shared_coordinator")
        output = self.root / "managed"
        manifest = {"name": "resumo", "title": "Resumo", "blocks": [{"type": "paragraph", "text": "Dois módulos."}]}
        goal = f'Gere um documento Word com o resumo e salve em "{destination}"'

        def execute(action, params):
            return build_document(params["manifest"], session="fixture", run=self.ledger.task_ids()[0],
                                  root=output, fmt=params["format"])
        with patch("core.document_artifact.artifact_root", return_value=output):
            controller = harness.run_task([], self.ledger, goal=goal, domain="CODE", session_id="fixture",
                                          steps=[{"action": "create_document",
                                                  "params": {"manifest": manifest, "format": "docx"}}],
                                          execute_step=execute, context_factory=ContextManager)
        self.told = controller._after_turn.call_args.args[2]
        return controller._after_turn.call_args.args[3]

    def test_document_is_delivered_to_requested_folder_with_proof(self):
        destination = self.root / "Relatórios"
        destination.mkdir()
        entry = self.deliver(destination)
        proof, = entry["artifacts"]["exported"]
        delivered = Path(proof["path"])
        for text in (entry["artifact_delivery_summary"], self.told["say"]):      # na tela e por voz
            self.assertEqual(text, f"Criei {delivered.name} em {delivered.parent} e reli o arquivo: "
                                   "o texto planejado está todo nele.")
        self.assertEqual(delivered.parent, destination)
        self.assertEqual(hashlib.sha256(delivered.read_bytes()).hexdigest(), proof["sha256"])
        self.assertEqual(proof["sha256"], entry["artifacts"]["documents"][0]["sha256"])
        self.assertTrue(entry["success"])
        task_id = self.ledger.task_ids()[0]
        events = self.ledger.events(task_id)
        kinds = [e.get("phase") or e.get("kind") for e in events if e.get("type") in ("effect", "note")]
        self.assertLess(kinds.index("intent"), kinds.index("artifact_exported"))   # intenção durável antes
        self.assertTrue(self.ledger.load(task_id)["verified"])

    def test_missing_folder_keeps_file_in_conversation_and_says_why(self):
        entry = self.deliver(self.root / "nao-existe")
        self.assertFalse(entry["success"])
        self.assertEqual(entry["outcome"], "partial")
        self.assertIn("não existe", entry["artifact_delivery_error"])
        self.assertTrue(entry["artifacts"]["documents"])
        self.assertNotIn("exported", entry["artifacts"])


if __name__ == "__main__":
    unittest.main()
