"""Evolução dos agentes (26/12/2026): ferramentas novas de arquivo, memória só do que foi conferido, lição com
rascunho, atalhos do Desktop, placar por agente e estado do computador na conversa. Nada chama modelo."""
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents import desktop_agent
from core import file_contracts, file_tools, suggestions, task_stats, undo_files, verification


class Folder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = os.path.realpath(tmp.name)

    def path(self, *parts):
        return os.path.join(self.ws, *parts)

    def write(self, name, data=b"x"):
        target = Path(self.path(name))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return str(target)

    def checked(self, action, params, result):
        self.assertTrue(result["success"], result["result"])
        record = verification.independent_check(action, params, result)
        self.assertTrue(record["ok"], record)


class Append(Folder):
    def test_text_goes_to_the_end_and_undo_restores_the_original_bytes(self):
        original = "leite\r\npão".encode("utf-8")
        path = self.write("compras.txt", original)
        result = file_tools.append_text(path, "café")
        self.checked("append_text", {"path": path, "content": "café"}, result)
        self.assertEqual(Path(path).read_bytes(), "leite\r\npão\r\ncafé\r\n".encode("utf-8"))
        undo_files.apply(result["undo"])
        self.assertEqual(Path(path).read_bytes(), original)

    def test_refuses_a_missing_file_and_another_encoding(self):
        self.assertFalse(file_tools.append_text(self.path("nada.txt"), "x")["success"])
        latin = self.write("antigo.txt", "ação".encode("cp1252"))
        self.assertFalse(file_tools.append_text(latin, "x")["success"])
        self.assertEqual(Path(latin).read_bytes(), "ação".encode("cp1252"))

    def test_csv_rows_go_to_a_new_copy_without_becoming_formulas(self):
        path = self.write("gastos.csv", "item;valor\nluz;120\n".encode("utf-8"))
        content = "água;89,90\n=HYPERLINK(1);1"
        result = file_tools.append_rows(path, content)
        self.checked("append_rows", {"path": path, "content": content}, result)
        copy = Path(result["artifacts"]["files"][0])
        self.assertEqual(copy.name, "gastos (2).csv")
        self.assertIn("água;89,90", copy.read_text("utf-8"))
        self.assertIn("'=HYPERLINK(1)", copy.read_text("utf-8"))
        self.assertEqual(Path(path).read_text("utf-8"), "item;valor\nluz;120\n")

    def test_xlsx_rows_enter_before_the_total_and_the_sum_includes_them(self):
        from openpyxl import Workbook, load_workbook
        path = self.path("contas.xlsx")
        book = Workbook()
        for row in (["Item", "Valor"], ["Luz", 120], ["Água", 80], ["Total", "=SUM(B2:B3)"]):
            book.active.append(row)
        book.save(path)
        content = "Internet;R$ 1.099,90\nCódigo;007"
        result = file_tools.append_rows(path, content)
        self.checked("append_rows", {"path": path, "content": content}, result)
        sheet = load_workbook(result["artifacts"]["files"][0]).active
        self.assertEqual([sheet["A4"].value, sheet["B4"].value], ["Internet", 1099.9])
        self.assertEqual(sheet["B5"].value, "007")
        self.assertEqual([sheet["A6"].value, sheet["B6"].value], ["Total", "=SUM(B2:B5)"])
        self.assertEqual(load_workbook(path).active.max_row, 4)


class Zip(Folder):
    def test_round_trip_is_checked_and_nothing_is_overwritten(self):
        self.write(os.path.join("fotos", "a.jpg"), b"a" * 100)
        self.write(os.path.join("fotos", "sub", "b.txt"), b"b")
        source, archive, out = self.path("fotos"), self.path("fotos.zip"), self.path("extraido")
        packed = file_tools.zip_files(source, archive)
        self.checked("zip_files", {"source": source, "destination": archive}, packed)
        self.assertFalse(file_tools.zip_files(source, archive)["success"])
        unpacked = file_tools.unzip_file(archive, out)
        self.checked("unzip_file", {"source": archive, "destination": out}, unpacked)
        self.assertEqual(Path(out, "fotos", "sub", "b.txt").read_bytes(), b"b")
        self.assertFalse(file_tools.unzip_file(archive, out)["success"])
        self.assertEqual([op["op"] for op in packed["undo"]], ["trash"])

    def test_an_entry_that_would_leave_the_folder_extracts_nothing(self):
        archive = self.path("ruim.zip")
        with zipfile.ZipFile(archive, "w") as package:
            package.writestr("ok.txt", "x")
            package.writestr("../fora.txt", "x")
        result = file_tools.unzip_file(archive, self.path("destino"))
        self.assertFalse(result["success"])
        self.assertFalse(os.path.exists(self.path("destino")))
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(self.ws), "fora.txt")))


class Organize(Folder):
    def test_duplicates_are_reported_and_nothing_is_removed(self):
        self.write("a.txt", b"igual")
        self.write(os.path.join("copia", "a (1).txt"), b"igual")
        self.write("b.txt", b"outro")
        result = file_tools.find_duplicates(self.ws)
        self.checked("find_duplicates", {"path": self.ws}, result)
        self.assertEqual([len(group) for group in result["groups"]], [2])
        self.assertTrue(os.path.isfile(self.path("b.txt")) and os.path.isfile(self.path("a.txt")))

    def organize(self, **system):
        # Sempre só a pasta temporária deste teste, nunca uma pasta real da pessoa. Ela fica dentro do AppData, que o
        # app trata como sistema: por isso as variáveis são trocadas aqui
        with patch.dict(os.environ, {"LOCALAPPDATA": "", "APPDATA": "", **system}):
            return file_tools.organize_folder(self.ws)

    def test_a_system_folder_and_the_user_folder_are_refused(self):
        self.write("foto.jpg")
        self.assertFalse(self.organize(APPDATA=self.ws)["success"])
        with patch("os.path.expanduser", return_value=self.ws):      # faz de conta que é a pasta do usuário
            self.assertFalse(self.organize()["success"])
        self.assertEqual(os.listdir(self.ws), ["foto.jpg"])

    def test_loose_files_go_to_type_folders_and_undo_brings_them_back(self):
        for name in ("foto.jpg", "nota.pdf", "estranho.xyz", ".oculto.txt"):
            self.write(name)
        result = self.organize()
        self.checked("organize_folder", {"path": self.ws}, result)
        self.assertTrue(os.path.isfile(self.path("Imagens", "foto.jpg")))
        self.assertTrue(os.path.isfile(self.path("Documentos", "nota.pdf")))
        self.assertTrue(os.path.isfile(self.path("estranho.xyz")) and os.path.isfile(self.path(".oculto.txt")))
        undo_files.apply(result["undo"])
        self.assertEqual(sorted(os.listdir(self.ws)), [".oculto.txt", "estranho.xyz", "foto.jpg", "nota.pdf"])

    def test_a_project_folder_is_left_alone(self):
        self.write("package.json", b"{}")
        self.write("index.js")
        result = self.organize()
        self.assertFalse(result["success"])
        self.assertIn("projeto", result["result"])
        self.assertTrue(os.path.isfile(self.path("index.js")))

    def test_the_contract_keeps_the_new_tools_inside_the_requested_folder(self):
        step = lambda action, **params: [{"action": action, "params": params}]
        self.assertEqual(file_contracts.validate(step("organize_folder", path=self.ws), [self.ws]), "")
        self.assertEqual(file_contracts.validate(
            step("zip_files", source=self.path("a"), destination=self.path("a.zip")), [self.ws]), "")
        for bad in (step("zip_files", source=self.ws, destination=self.path("a.exe")),
                    step("unzip_file", source=self.path("a.zip"), destination=r"C:\Windows\x"),
                    step("append_text", path=self.path("a.bat"), content="x"),
                    step("find_duplicates", path=r"C:\Windows")):
            self.assertTrue(file_contracts.validate(bad, [self.ws]), bad)


class Scope(Folder):
    """O pedido dá escopo ao que cita; o .zip e a pasta extraída nascem ao lado, e era aí que o plano caía."""

    def refusal(self, task, action, source, destination):
        steps = [{"action": action, "params": {"source": source, "destination": destination}}]
        return file_contracts.validate(steps, file_contracts.request_roots(task))

    def test_compress_and_extract_create_next_to_the_source_or_where_the_person_said(self):
        self.write(os.path.join("fotos", "a.txt"))
        archive = self.write("velho.zip")
        source, other = self.path("fotos"), self.path("outra", "fotos.zip")
        os.mkdir(self.path("outra"))
        zipped = self.path("fotos.zip")
        self.assertEqual(self.refusal(f'compacte a pasta "{source}"', "zip_files", source, zipped), "")
        self.assertEqual(self.refusal(f'compacte a pasta {source} em um zip', "zip_files", source, zipped), "")
        self.assertEqual(self.refusal(f'compacte a pasta "{source}" em "{other}"', "zip_files", source, other), "")
        self.assertEqual(self.refusal(f'extraia o arquivo "{archive}"', "unzip_file", archive, self.path("velho")), "")
        for bad in (other, archive):          # lugar que ninguém citou; algo que já existe
            self.assertTrue(self.refusal(f'compacte a pasta "{source}"', "zip_files", source, bad), bad)


class FilePlan(Folder):
    def test_a_compress_request_answered_only_with_a_listing_is_not_done(self):
        from agents.file_agent import FileAgent, _CHANGE
        agent = FileAgent()
        agent._call_and_validate = Mock(return_value={"ok": True, "reason": "", "steps": [
            {"action": "list_files", "params": {"path": self.ws}}]})
        self.write("a.txt")
        plan = agent.plan(f'compacte a pasta "{self.ws}"')
        self.assertEqual(plan["steps"], [])
        self.assertIn("não foi feito", plan["error"])
        self.assertTrue(_CHANGE.search("extraia o fotos.zip"))
        self.assertFalse(_CHANGE.search("extraia o texto do contrato"))


class Memory(unittest.TestCase):
    STEPS = {1: [{"action": "open_app", "params": {"name": "notepad"}}]}

    def learn(self, **changes):
        from desktop.controller import Controller
        fake = SimpleNamespace(_alive=lambda: True, _log=Mock(), memory=Mock())
        extra = {"all_success": True, "skipped": False, "learn_source": None, "records": [], "task_id": "t",
                 "goal_verified": False, "verified": False, "workflow_steps": self.STEPS, **changes}
        with patch("core.recall.recording", return_value=True), patch("core.recall.record") as record, \
                patch("core.learned_plans.get_learned") as learned:
            learned.return_value.observe_workflow.return_value = None
            Controller._learn_from_run(fake, "abra o bloco de notas", [{"agent": "DESKTOP"}], None, {}, **extra)
        return record

    def test_success_without_proof_is_not_remembered(self):
        self.learn().assert_not_called()

    def test_checked_success_and_real_failure_are_remembered(self):
        self.assertIs(self.learn(verified=True).call_args.args[2], True)
        self.assertIs(self.learn(all_success=False).call_args.args[2], False)


class Lessons(unittest.TestCase):
    ENTRY = {"task": "compacte a pasta de fotos", "success": False, "outcome": "failed", "status": "failed",
             "error": "a pasta nao existe", "subtasks": [{"agent": "FILE"}]}

    def test_a_failure_brings_a_draft_the_person_completes(self):
        records = [{"action": "zip_files", "success": False, "result": "Não encontrei fotos."}]
        lesson = suggestions.from_execution(self.ENTRY, records, False)
        self.assertIn("zip_files falhou", lesson["body"])
        self.assertIn("compacte a pasta de fotos", lesson["body"])
        self.assertEqual(lesson["body"], lesson["placeholder"])     # sem a regra da pessoa não se aprova


class Desktop(unittest.TestCase):
    def keys(self, said):
        steps = desktop_agent._utility_steps(said)
        return steps and steps[0]["params"].get("keys")

    def test_media_keys_and_accents(self):
        self.assertEqual(self.keys("Próxima música"), ["nexttrack"])
        self.assertEqual(self.keys("pausa a música"), ["playpause"])
        self.assertEqual(self.keys("aumente o volume"), ["volumeup"])
        self.assertIsNone(self.keys("a reunião mudou para sexta"))

    def test_close_everything_is_refused_but_closing_tabs_is_not(self):
        for said in ("feche tudo", "Fecha todos os programas", "fechar todas as janelas", "feche todos"):
            plan = desktop_agent.DesktopAgent().plan(said)
            self.assertEqual(plan["steps"], [], said)
            self.assertIn("Não fecho tudo", plan["error"])
        self.assertIsNone(desktop_agent._CLOSE_ALL.search("feche todas as abas do navegador"))

    def test_a_word_inside_another_does_not_open_a_program(self):
        for said in ("que excelente", "troque a password", "o paintball é sábado"):
            self.assertFalse([n for n in desktop_agent._NAMED_APPS if desktop_agent._said(said, (n,))], said)


class Scoreboard(unittest.TestCase):
    def test_failures_are_counted_per_agent_without_request_text(self):
        entry = lambda ok, *agents: {"id": os.urandom(4).hex(), "task": "segredo", "success": ok,
                                     "status": "verified" if ok else "failed", "outcome": "verified" if ok else "failed",
                                     "started_at": "2026-12-26T10:00:00", "subtasks": [{"agent": a} for a in agents]}
        summary = task_stats.summarize([entry(False, "FILE"), entry(True, "FILE"), entry(True, "DESKTOP")])
        self.assertEqual(summary["agents"], {"FILE": (1, 2), "DESKTOP": (0, 1)})
        text = task_stats.describe(summary)
        self.assertIn("FILE 1 de 2", text)
        self.assertNotIn("segredo", text)


class Computer(unittest.TestCase):
    def test_the_conversation_reads_disk_and_memory_without_personal_data(self):
        from agents import chat_agent
        from core import chat_tools
        self.assertIn("info_do_computador", [t["name"] for t in chat_agent.TOOLS])
        self.assertTrue(chat_agent.outside_agent("info_do_computador", {"FILE"}))
        text = chat_tools.computer_info()
        self.assertIn("Disco C:", text)
        self.assertIn("Memória:", text)
        self.assertNotIn(os.environ.get("USERNAME") or "\0", text)


if __name__ == "__main__":
    unittest.main()
