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
from agents.file_agent import FileAgent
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
        from types import SimpleNamespace as NS
        from agents.file_agent import _CHANGE
        from core.work_loop import WorkLoop
        self.write("a.txt")
        answers = [[NS(type="tool_use", id="1", name="listar", input={"pasta": self.ws})],
                   [NS(type="text", text="Compactei a pasta.")], [NS(type="text", text="Compactei a pasta.")]]
        client = Mock()
        client.converse.side_effect = lambda *a, **k: NS(content=answers.pop(0))
        with patch("core.chat_tools.DENIED_DIRS", set()):
            done = WorkLoop(Mock(should_stop=lambda: False, agent_tools=None), f'compacte a pasta "{self.ws}"', client=client,
                            model="ollama:qwen3.5:4b").run()
        self.assertFalse(done["success"])
        self.assertIn("Nada foi alterado", done["result"])
        self.assertTrue(_CHANGE.search("extraia o fotos.zip"))
        self.assertFalse(_CHANGE.search("extraia o texto do contrato"))


class SecondLook(Folder):
    """Medido com o modelo local: o plano só listava, e a segunda rodada escrevia um .txt que "descrevia" o ZIP."""

    def agent(self, *answers):
        bare = FileAgent.__new__(FileAgent)
        bare.logger = Mock()
        bare._call_and_validate = Mock(side_effect=[{"ok": ok, "steps": steps, "reason": reason}
                                                    for ok, steps, reason in answers])
        return bare

    def step(self, action, **params):
        return {"action": action, "params": params}

    def test_a_text_file_that_describes_the_zip_does_not_count(self):
        self.write("a.txt")
        listing = [self.step("list_files", path=self.ws)]
        fake = [self.step("create_text_file", path=self.path("backup.txt"), content="compactado")]
        real = [self.step("zip_files", source=self.ws, destination=self.ws + ".zip")]
        for asked in ("compacta a pasta", "faz um zip da pasta"):
            self.assertEqual(self.agent((True, fake, ""))._act_after_looking("archive", listing, "p", asked=asked), [])
            self.assertEqual(self.agent((True, real, ""))._act_after_looking("archive", listing, "p", asked=asked), real)

    def test_the_reason_goes_back_once_when_the_second_plan_is_invalid(self):
        self.write("a.txt")
        listing = [self.step("list_files", path=self.ws)]
        fixed = [self.step("organize_folder", path=self.ws)]
        agent = self.agent((False, [], "parâmetro a mais: output"), (True, fixed, ""))
        self.assertEqual(agent._act_after_looking("organize", listing, "p", asked="organiza a pasta"), fixed)
        self.assertEqual(agent._call_and_validate.call_args.kwargs["retry_feedback"], "parâmetro a mais: output")

    def test_a_name_guessed_beside_the_listing_is_planned_again(self):
        """Visto no Lab: list_files e, no mesmo plano, move_file de "{nome_arquivo}"."""
        real = self.write("vendas.csv")
        create = self.step("create_folder", path=self.path("Tabelas"))
        listing = self.step("list_files", path=self.ws)
        guess = self.step("move_file", source=self.path("{nome_arquivo}"), destination=self.path("Tabelas", "x"))
        right = self.step("move_file", source=real, destination=self.path("Tabelas", "vendas.csv"))
        agent = self.agent((True, [right], ""))
        self.assertEqual(agent._act_after_looking("move", [create, listing, guess], "p", asked="mova os .csv"), [right])
        stuck = self.agent((True, [listing], ""))
        self.assertEqual(stuck._act_after_looking("move", [create, listing, guess], "p", asked="mova os .csv"), [])
        known = self.agent()
        self.assertEqual(known._act_after_looking("move", [listing, right], "p", asked="mova vendas.csv"),
                         [listing, right])
        known._call_and_validate.assert_not_called()

    def test_a_question_about_a_folder_stays_a_listing(self):
        listing = [self.step("list_files", path=self.ws)]
        agent = self.agent()
        self.assertEqual(agent._act_after_looking("archive", listing, "p", asked="tem algum zip nessa pasta?"), listing)
        agent._call_and_validate.assert_not_called()


class MeasuredSlips(Folder):
    """Erros que o modelo local cometeu nas medições, corrigidos onde nascem."""

    def test_a_gerund_after_an_unquoted_path_is_the_sentence_going_on(self):
        os.mkdir(self.path("fotos"))
        said = f"arruma a pasta {self.path('fotos')} separando por tipo"
        self.assertEqual(file_contracts.request_roots(said), [self.path("fotos")])
        os.mkdir(self.path("fotos separando o joio"))                    # o nome vizinho maior continua barrando
        self.assertNotIn(self.path("fotos"), file_contracts.request_roots(said))

    def test_a_row_without_columns_goes_back_to_the_model(self):
        sheet = self.write("contas.csv", "item;valor\nluz;120\n".encode())
        step = [{"action": "append_rows", "params": {"path": sheet, "content": "linha agua 80"}}]
        reason = file_contracts.validate(step, [self.ws])
        self.assertIn("2 colunas", reason)
        self.assertNotIn("luz", reason)
        step[0]["params"]["content"] = "agua;80"
        self.assertEqual(file_contracts.validate(step, [self.ws]), "")
        self.assertIn("(agua | 80)", file_tools.append_rows(sheet, "agua;80")["result"])

    def test_a_folder_is_not_moved_into_itself(self):
        for source, target in (("entrega", "entrega"), ("2025", os.path.join("2025", "2025"))):
            step = [{"action": "move_file", "params": {"source": self.path(source), "destination": self.path(target)}}]
            self.assertIn("própria origem", file_contracts.validate(step, [self.ws]), source)
        beside = [{"action": "move_file", "params": {"source": self.path("a.txt"), "destination": self.path("a.txt.velho")}}]
        self.assertEqual(file_contracts.validate(beside, [self.ws]), "")

    def test_a_wildcard_is_not_a_path(self):
        step = [{"action": "move_file", "params": {"source": self.path("*.json"), "destination": self.path("config")}}]
        self.assertIn("nome real", file_contracts.validate(step, [self.ws]))

    def test_compress_without_destination_stays_beside_the_source(self):
        self.assertEqual(file_tools.beside("zip_files", self.path("fotos") + os.sep), self.path("fotos") + ".zip")
        self.assertEqual(file_tools.beside("unzip_file", self.path("pacote.zip")), self.path("pacote"))


class WholeFolderOnly(unittest.TestCase):
    """Achado pelos casos reservados do Lab: "mova somente os .csv" virava organize_folder, que move tudo."""

    def test_organize_folder_needs_a_request_about_the_whole_folder(self):
        from agents.file_agent import _sorts_whole_folder
        for asked in (r'organiza por tipo a pasta "C:\x\y"', "organize a pasta Downloads por tipo",
                      r"arruma a bagunça da pasta C:\x\y separando por tipo de arquivo"):
            self.assertTrue(_sorts_whole_folder(asked), asked)
        for asked in ("Na pasta {ws}, mova somente os arquivos .csv soltos na raiz para {ws}\\Tabelas.",
                      "Em {ws}, mova as imagens para {ws}\\Imagens e os PDFs para {ws}\\Docs.",
                      r"organize os .csv de C:\x em C:\x\Tabelas", "mova os PDFs de Downloads para Documentos"):
            self.assertFalse(_sorts_whole_folder(asked), asked)


class DesktopPrompt(unittest.TestCase):
    def test_the_model_is_told_which_shortcuts_are_refused(self):
        """Visto na medição: o plano com ctrl+shift+esc caía inteiro, porque o modelo não sabia do bloqueio."""
        from agents.desktop_agent import PROMPT_FALLBACK
        from core.action_policy import BLOCKED_HOTKEYS
        listed = PROMPT_FALLBACK.split("O app recusa estes atalhos (")[1].split(")")[0]
        self.assertEqual({frozenset(item.strip().split("+")) for item in listed.split(",")},
                         {frozenset(keys) for keys in BLOCKED_HOTKEYS})


    def test_a_refused_shortcut_goes_back_to_the_model_once(self):
        from agents.desktop_agent import DesktopAgent
        blocked = '{"steps":[{"action":"hotkey","params":{"keys":["ctrl","shift","esc"]}}]}'
        fine = '{"steps":[{"action":"app_search","params":{"name":"Gerenciador de Tarefas"}}]}'
        for answers, action in (([blocked, fine], "app_search"), ([blocked, blocked], "hotkey")):
            agent = DesktopAgent()
            agent._client = Mock(message=Mock(side_effect=answers))
            steps = agent.plan({"task": "quero ver os processos do computador", "params": {}})["steps"]
            self.assertEqual(steps[0]["action"], action)        # na segunda recusa, o validador barra como antes
            self.assertEqual(agent._client.message.call_count, 2)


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
        for said, do in (("Próxima música", "next"), ("pausa a música", "pause"), ("despausa a música", "play")):
            step = desktop_agent._utility_steps(said)[0]
            self.assertEqual((step["action"], step["params"]["do"]), ("media", do))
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
