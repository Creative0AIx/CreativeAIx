"""As falhas que a pessoa viu na tela em 01/01/2027, cada uma no ponto onde se decide. Sem modelo real, sem clicar em nada."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents import desktop_agent, file_agent
from agents.chat_agent import ChatAgent
from core import chat_tools, local_helper
from core.action_policy import authorize
from core.context_manager import ContextManager
from core.followup import resolve
from core.session import Session
from tests.test_chat_agent import FakeClient, config, reply, text, tool
from tests.test_work_loop import SCRATCH, Base, say, use


class InventedHotkey(unittest.TestCase):
    def test_locking_or_closing_needs_to_be_in_the_request(self):
        """"em Este Computador" virou Win+L no plano do modelo pequeno."""
        lock = {"keys": ["win", "l"]}
        self.assertIn("recusado", authorize("DESKTOP", "em Este Computador", "hotkey", lock))
        self.assertIn("recusado", authorize("DESKTOP", "abre o relatório", "hotkey", {"keys": ["alt", "f4"]}))
        for asked in ("bloquear o computador", "bloqueia o pc", "trave a tela"):
            self.assertEqual(authorize("DESKTOP", asked, "hotkey", lock), "", asked)
        self.assertEqual(authorize("DESKTOP", "feche essa janela", "hotkey", {"keys": ["alt", "f4"]}), "")


class Fragment(unittest.TestCase):
    def route(self, said):
        with mock.patch.object(local_helper, "_choose", return_value="DESKTOP"), \
                mock.patch.object(local_helper, "_is_order", return_value=True), \
                mock.patch.object(local_helper, "steps_of", return_value=(("DESKTOP", said),)):
            return local_helper.route(said, "ollama:qwen3.5:4b").kind

    def test_a_complement_without_a_verb_is_not_an_order(self):
        for said in ("em Este Computador", "na pasta Downloads", "no trabalho"):
            self.assertEqual(self.route(said), "conversa", said)

    def test_orders_that_start_with_a_preposition_still_run(self):
        for said in ("no chrome abre o gmail", "no spotify, pause a música", "dá um zoom no mapa", "dá play de novo"):
            self.assertEqual(self.route(said), "acao", said)


class FollowUpFragment(unittest.TestCase):
    def test_after_a_text_answer_it_goes_to_the_conversation(self):
        """"em Este Computador" virou "abrir o arquivo aviso.docx" na reescrita do pedido seguinte."""
        session = Session()
        session.add_turn("quais os maiores arquivos?", "quais os maiores arquivos?", "question", [], True, "Estes.")
        session.remember_app("notepad", 0, "Bloco de notas")
        model = mock.Mock(side_effect=AssertionError("o modelo não devia ser consultado"))
        found = resolve("em Este Computador", session, llm=model, chat_enabled=True)
        self.assertEqual((found["kind"], found["task"]), ("question", "em Este Computador"))


class VagueDelete(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(dir=SCRATCH)
        self.addCleanup(temporary.cleanup)
        self.parent = Path(os.path.realpath(temporary.name))
        self.folder = self.parent / "teste"
        self.folder.mkdir()
        (self.parent / "de_cima.txt").write_text("x", encoding="utf-8")
        (self.folder / "velho.txt").write_text("x", encoding="utf-8")
        (self.folder / "desktop.ini").write_text("x", encoding="utf-8")
        if os.name == "nt":
            import ctypes
            ctypes.windll.kernel32.SetFileAttributesW(str(self.folder / "desktop.ini"), 0x6)
            self.addCleanup(ctypes.windll.kernel32.SetFileAttributesW, str(self.folder / "desktop.ini"), 0x80)

    def test_the_question_is_about_the_cited_folder_without_system_files(self):
        """Listou Documentos (a primeira pasta liberada na conversa) e ofereceu apagar o desktop.ini."""
        with mock.patch("core.local_helper.by_taste", return_value=True):
            asked = file_agent._which_ones(f'na pasta "{self.folder}" apaga tudo que for velho',
                                           [str(self.parent), str(self.folder)])
        self.assertIn("velho.txt", asked)
        self.assertNotIn("de_cima.txt", asked)
        self.assertTrue(asked.rstrip().endswith(str(self.folder)), asked[-120:])
        if os.name == "nt":
            self.assertNotIn("desktop.ini", asked)


class Dictation(unittest.TestCase):
    def dictated(self, task, answer):
        client = NS(message=lambda **kwargs: json.dumps({"texto": answer}))
        with mock.patch("core.ai_client.local_brain", return_value="ollama:qwen3.5:4b"), \
                mock.patch.object(desktop_agent, "get_client", return_value=client):
            return desktop_agent._dictated(task)

    def test_a_kind_of_text_is_not_a_dictation(self):
        """"escreve um resumo" digitaria "um resumo" e a pesquisa antes dele não lia as páginas."""
        self.assertEqual(self.dictated("escreve um resumo no bloco de notas", "um resumo"), "")
        self.assertEqual(self.dictated("escreve uma lista de compras no bloco de notas", "lista de compras"), "")

    def test_dictated_words_are_still_typed(self):
        self.assertEqual(self.dictated("escreve nele Ola Mundo", "Ola Mundo"), "Ola Mundo")
        self.assertEqual(self.dictated("escreve no bloco de notas: um resumo", "um resumo"), "um resumo")


class LooseFiles(Base):
    def folder(self):
        folder = self.root / "teste"
        folder.mkdir()
        for name in ("aviso.docx", "compras.txt", "contrato.txt", "velho.txt"):
            (folder / name).write_text(name, encoding="utf-8")
        return folder

    def moves(self, folder, *names):
        return [use("mover", origem=str(folder / n), destino=str(folder / "antigos" / n)) for n in names]

    def test_leaving_loose_files_behind_is_not_done(self):
        """Moveu 2 de 6 porque "nenhum deles é velho" e a tela disse "Feito e conferido"."""
        folder = self.folder()
        done = self.run_loop(f'na pasta "{folder}", guardar os arquivos soltos numa pasta chamada antigos',
                             use("criar_pasta", pasta=str(folder / "antigos")),
                             *self.moves(folder, "compras.txt", "velho.txt"), say("Nenhum outro é velho."), say("ok"))
        self.assertFalse(done["success"], done["result"])
        self.assertIn("aviso.docx", done["result"])
        self.assertIn("contrato.txt", done["result"])

    def test_what_the_person_said_to_keep_may_stay(self):
        folder = self.folder()
        with mock.patch.object(self.engine, "kept", side_effect=lambda action, params:
                               "contrato.txt fica como está" if str(params.get("source")).endswith("contrato.txt") else ""):
            done = self.run_loop(f'na pasta "{folder}", guardar os arquivos soltos numa pasta chamada antigos',
                                 use("criar_pasta", pasta=str(folder / "antigos")),
                                 *self.moves(folder, "aviso.docx", "compras.txt", "velho.txt"), say("Guardei."), say("ok"))
        self.assertTrue(done["success"], done["result"])
        self.assertNotRegex(done["result"], r"\nok\W*$")

    def test_a_copy_becomes_a_move_when_the_request_is_to_put_away(self):
        """O modelo copiava tudo, dizia pronto, e os arquivos continuavam soltos."""
        folder = self.folder()
        copies = [use("copiar", origem=str(folder / n), destino=str(folder / "antigos" / n))
                  for n in ("aviso.docx", "compras.txt", "contrato.txt", "velho.txt")]
        done = self.run_loop(f'na pasta "{folder}", guardar os arquivos soltos numa pasta chamada antigos',
                             use("criar_pasta", pasta=str(folder / "antigos")), *copies, say("Guardei."))
        self.assertTrue(done["success"], done["result"])
        self.assertEqual(sorted(p.name for p in folder.iterdir() if p.is_file()), [])

    def test_a_requested_copy_stays_a_copy(self):
        folder = self.folder()
        self.run_loop(f'na pasta "{folder}", copiar os arquivos soltos numa pasta chamada backup',
                      use("criar_pasta", pasta=str(folder / "backup")),
                      use("copiar", origem=str(folder / "velho.txt"), destino=str(folder / "backup" / "velho.txt")),
                      say("Copiei."))
        self.assertTrue((folder / "velho.txt").exists() and (folder / "backup" / "velho.txt").exists())


class Receipt(LooseFiles):
    """01/01: o resumo contou como movidos dois arquivos que já estavam no destino e despejou os caminhos inteiros."""

    def test_the_answer_lists_only_what_moved(self):
        folder = self.folder()
        (folder / "antigos").mkdir()
        (folder / "antigos" / "tudo.pdf").write_text("x", encoding="utf-8")
        with mock.patch.object(self.engine, "kept", side_effect=lambda action, params:
                               "A pessoa pediu antes: «nunca mexa no contrato». contrato.txt fica como está."
                               if str(params.get("source")).endswith("contrato.txt") else ""):
            done = self.run_loop(f'na pasta "{folder}", guardar os arquivos soltos numa pasta chamada antigos',
                                 *self.moves(folder, "contrato.txt", "aviso.docx", "compras.txt", "velho.txt"),
                                 say("Movi contrato.txt, aviso.docx, compras.txt, velho.txt e tudo.pdf."), say("ok"))
        self.assertTrue(done["success"], done["result"])
        self.assertIn("Movi 3 itens para antigos: aviso.docx, compras.txt, velho.txt.", done["result"])
        self.assertIn("Não mexi em contrato.txt: você tinha pedido «nunca mexa no contrato».", done["result"])
        self.assertNotIn("tudo.pdf", done["result"])
        self.assertNotIn(str(folder), done["result"])

    def test_a_folder_that_was_already_there_is_not_told_as_created(self):
        """02/01: "Criei a pasta antigos" com a pasta já no lugar, cheia de arquivos."""
        folder = self.folder()
        (folder / "antigos").mkdir()
        done = self.run_loop(f'na pasta "{folder}", guardar os arquivos soltos numa pasta chamada antigos',
                             use("criar_pasta", pasta=str(folder / "antigos")),
                             *self.moves(folder, "aviso.docx", "compras.txt", "contrato.txt", "velho.txt"),
                             say("Criei a pasta e guardei."), say("ok"))
        self.assertIn("A pasta antigos já existia.", done["result"])
        self.assertNotIn("Criei", done["result"])

    def test_a_new_folder_is_told_as_created(self):
        folder = self.folder()
        done = self.run_loop(f'na pasta "{folder}", guardar os arquivos soltos numa pasta chamada antigos',
                             use("criar_pasta", pasta=str(folder / "antigos")),
                             *self.moves(folder, "aviso.docx", "compras.txt", "contrato.txt", "velho.txt"),
                             say("Guardei."), say("ok"))
        self.assertIn("Criei a pasta antigos.", done["result"])

    def test_a_request_to_be_told_keeps_the_model_words(self):
        folder = self.folder()
        done = self.run_loop(f'na pasta "{folder}", guardar os arquivos soltos numa pasta chamada antigos e me diga quantos eram',
                             *self.moves(folder, "aviso.docx", "compras.txt", "contrato.txt", "velho.txt"),
                             say("Eram 4 arquivos."), say("ok"))
        self.assertIn("Eram 4 arquivos.", done["result"])


class NamedDestination(Base):
    def test_a_named_folder_is_not_swapped_for_folders_by_type(self):
        """"Numa pasta chamada antigos": o modelo separou por tipo, tudo foi para Documentos e saiu "Feito e conferido"."""
        folder = self.root / "teste"
        folder.mkdir()
        for name in ("aviso.docx", "parte1.pdf"):
            (folder / name).write_text(name, encoding="utf-8")
        moves = [use("mover", origem=str(folder / n), destino=str(folder / "antigos" / n))
                 for n in ("aviso.docx", "parte1.pdf")]
        done = self.run_loop(f'na pasta "{folder}", guarda os arquivos soltos numa pasta chamada antigos',
                             use("organizar_por_tipo", pasta=str(folder)),
                             use("criar_pasta", pasta=str(folder / "antigos")), *moves, say("Guardei."))
        self.assertTrue(done["success"], done["result"])
        self.assertFalse((folder / "Documentos").exists())
        self.assertEqual(sorted(p.name for p in (folder / "antigos").iterdir()), ["aviso.docx", "parte1.pdf"])

    def test_organizing_the_whole_folder_is_still_allowed(self):
        self.assertTrue(file_agent._sorts_whole_folder("organiza a pasta Downloads por tipo"))
        self.assertTrue(file_agent._sorts_whole_folder("arruma os arquivos soltos da minha pasta de downloads"))
        self.assertFalse(file_agent._sorts_whole_folder("organiza os arquivos soltos numa pasta chamada antigos"))


class OrderFromAnotherConversation(Base):
    def test_never_said_in_one_conversation_holds_in_the_next(self):
        """A conversa respondia "a partir de agora não farei"; em uma conversa nova o contrato foi movido."""
        watched, elsewhere = self.root / "teste", self.root / "outra"
        for folder in (watched, elsewhere):
            folder.mkdir()
            (folder / "contrato.txt").write_text("x", encoding="utf-8")
        self.engine.earlier = []
        self.engine.lasting = [f'na pasta "{watched}" nunca mexa no arquivo contrato.txt']
        with mock.patch("core.local_helper._decide", return_value={"decisao": "proibe"}), \
                mock.patch.dict(local_helper._kept, clear=True), \
                mock.patch("core.ai_client._chosen", return_value="ollama:qwen3.5:4b"):
            self.engine.authorized_task = "guarda os arquivos soltos"
            here = self.engine.kept("move_file", {"source": str(watched / "contrato.txt")})
            there = self.engine.kept("move_file", {"source": str(elsewhere / "contrato.txt")})
        self.assertIn("contrato.txt fica como está", here)
        self.assertEqual(there, "")                                 # a ordem citava a outra pasta

    def test_the_order_holds_when_another_provider_plans(self):
        """02/01: com API ou assinatura a proteção sumia; quem relê a ordem é o modelo local."""
        SCRATCH.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as temporary:
            (Path(temporary) / "contrato.txt").write_text("x", encoding="utf-8")
            self.engine.earlier, self.engine.lasting = [], ["nunca mexa no arquivo contrato.txt"]
            with mock.patch("core.local_helper._decide", return_value={"decisao": "proibe"}), \
                    mock.patch.dict(local_helper._kept, clear=True), \
                    mock.patch("core.ai_client._chosen", return_value="claude-sonnet-5-6"), \
                    mock.patch("core.chat_response.platform_model", return_value="ollama:qwen3.5:4b"):
                self.engine.authorized_task = "guarda os arquivos soltos"
                kept = self.engine.kept("move_file", {"source": str(Path(temporary) / "contrato.txt")})
        self.assertIn("contrato.txt fica como está", kept)

    def test_only_never_sayings_of_other_conversations_are_read(self):
        SCRATCH.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as temporary:
            base = Path(temporary)
            for sid, said in (("aaaa1111", "nunca mexa no contrato.txt"), ("bbbb2222", "jamais apague a.txt"),
                              ("cccc3333", "guarda o contrato.txt"), ("dddd4444", "nunca mexa no b.txt"),
                              ("eeee5555", "A partir de agora não mexe no c.txt")):
                turn = {"said": said, "resolved": said, "kind": "question"}
                (base / f"{sid}.json").write_text(json.dumps({"id": sid, "started_at": int(sid[-1]), "turns": [turn]}),
                                                  encoding="utf-8")
            found = Session.lasting_orders("dddd4444", base)
        self.assertEqual(found, ["nunca mexa no contrato.txt", "jamais apague a.txt",
                                 "A partir de agora não mexe no c.txt"])


class ResearchIntoNotepad(unittest.TestCase):
    def typed(self, action_type):
        context = ContextManager()
        answer = "Os irmãos Wright voaram em 1903. " * 30 + "Santos Dumont voou em 1906."
        context.extract(0, "WEB", ["✅ resposta e relatório de leitura"], {}, {}, verified_text=(answer,))
        sub = {"agent": "DESKTOP", "params": {"action_type": action_type, "text": "{output_summary_1}"}}
        return context.prepare_subtask({**sub, "depends_on": 1}, 1)["params"]["text"], answer

    def test_the_document_gets_the_whole_answer(self):
        """O Bloco de Notas recebeu 394 letras: só um dos lados da resposta."""
        text, answer = self.typed("write_text")
        self.assertEqual(text.strip(), answer.strip())

    def test_a_message_keeps_the_short_summary(self):
        text, answer = self.typed("send_message")
        self.assertLessEqual(len(text), 403)


class LargestFiles(unittest.TestCase):
    def test_names_and_sizes_without_secrets_or_protected_folders(self):
        """"Quais arquivos mais pesados no meu computador?" respondia que não tinha permissão."""
        SCRATCH.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as temporary:
            root = Path(os.path.realpath(temporary))
            (root / ".ssh").mkdir()
            for name, size in (("grande.bin", 5000), ("pequeno.txt", 10), (".env", 9000), (".ssh/id_rsa", 9000)):
                (root / name).write_bytes(b"x" * size)
            listed = chat_tools.largest_files(folders=[str(root)])
        self.assertLess(listed.index("grande.bin"), listed.index("pequeno.txt"))
        self.assertNotIn(".env", listed)
        self.assertNotIn("id_rsa", listed)

    def test_the_list_is_the_answer_so_no_number_is_rewritten(self):
        """01/01: o modelo reescreveu a lista e o instalador de 990 MB virou "621.24 MB" (a versão do nome)."""
        listed = "Maiores arquivos em Downloads:\n\n- **990.1 MB** · `Downloads\\621.24-whql.exe` · 12/11/2026"
        client = FakeClient(reply(tool("maiores_arquivos", {})), reply(text("O maior tem 621.24 MB.")))
        chat = ChatAgent(client=client, config=config())
        chat.system_prompt = lambda: "SYSTEM"
        chat.vault_context = False
        with mock.patch("core.ai_client.local_brain", return_value="ollama:qwen3.5:4b-q4_K_M"), \
             mock.patch.object(chat_tools, "largest_files", return_value=listed):
            result = chat.respond("e em meu computador", Session())
        self.assertEqual(result.text, listed)
        self.assertEqual(len(client.calls), 1)
        sent = json.dumps(client.calls[0]["messages"], ensure_ascii=False, default=str)
        self.assertIn("não precisa de caminho", sent)

    def test_a_bare_complement_after_the_list_looks_again(self):
        """01/01: "e em meu computador" pediu o caminho; com a lista no histórico o modelo só a reescrevia."""
        session = Session()
        session.add_turn("quais os maiores arquivos?", "quais os maiores arquivos?", "question")
        session.turns[-1].reply = chat_tools.LARGEST_TITLE + "Downloads:\n\n- **1.0 MB** · `a.bin`"
        client = FakeClient()
        chat = ChatAgent(client=client, config=config())
        with mock.patch("core.ai_client.local_brain", return_value="ollama:qwen3.5:4b-q4_K_M"), \
             mock.patch.object(chat_tools, "largest_files", return_value="nova lista"):
            result = chat.respond("e em meu computador", session)
            session.add_turn("e em meu computador", "e em meu computador", "question")
            session.turns[-1].reply = chat_tools.LARGEST_TITLE + "Downloads:\n\n- **1.0 MB** · `a.bin`"
            # o nome do lugar sozinho, sem a preposição, pede a mesma consulta
            again = chat.respond("Este Computador", session)
        self.assertEqual((result.text, again.text, client.calls), ("nova lista", "nova lista", []))

    def test_program_names_only_reach_the_local_model(self):
        """02/01: "quais programas estão abertos?" não tinha resposta; os nomes são da pessoa e ficam na máquina."""
        chat = ChatAgent(client=FakeClient(), config=config())
        for local, programs in (("ollama:qwen3.5:4b-q4_K_M", True), ("", False)):
            with mock.patch("core.ai_client.local_brain", return_value=local), \
                    mock.patch.object(chat_tools, "computer_info", return_value="ok") as info:
                chat.run_tool("info_do_computador", {}, None)
            info.assert_called_once_with(programs=programs)

    def offered(self, local):
        client = FakeClient(reply(text("ok")))
        chat = ChatAgent(client=client, config=config())
        chat.system_prompt = lambda: "SYSTEM"
        chat.vault_context = False
        with mock.patch("core.ai_client.local_brain", return_value=local):
            chat.respond("quais os maiores arquivos?", Session())
        return {tool.get("name") for tool in client.calls[0]["tools"]}

    def test_file_names_only_reach_the_local_model(self):
        """Sem a pessoa apontar uma pasta, os nomes dos arquivos dela não saem da máquina."""
        self.assertIn("maiores_arquivos", self.offered("ollama:qwen3.5:4b-q4_K_M"))
        self.assertNotIn("maiores_arquivos", self.offered(""))


class FolderWithSpaces(unittest.TestCase):
    """01/01: "Faça em …\\site teste claude" criou o site em "…\\site" e abriu a pasta pedida, vazia."""

    def test_the_whole_name_is_the_destination(self):
        from core.artifact_export import requested_destination, requested_name
        with tempfile.TemporaryDirectory() as root:
            Path(root, "site").mkdir()
            asked = os.path.join(root, "site teste claude")
            said = f"Faça um site profissional, utilize tecnologias avançadas. Faça em {asked}"
            self.assertEqual(requested_destination(said), asked)          # antes de existir
            Path(asked).mkdir()
            self.assertEqual(requested_destination(said), asked)
            self.assertEqual(requested_name(f"cria um Word em {asked}\\ata final.docx com o resumo"), "ata final.docx")

    def test_the_sentence_after_the_path_stays_out(self):
        from core.artifact_export import requested_destination
        with tempfile.TemporaryDirectory() as root:
            for tail in (" e abre no navegador", " com um menu", " um resumo das vendas", ", depois abre", "."):
                with self.subTest(tail):
                    self.assertEqual(requested_destination(f"salve em {root}\\obra{tail}"), os.path.join(root, "obra"))
            self.assertEqual(requested_destination(f"salve em {root}\\Fotos de Viagem"), os.path.join(root, "Fotos de Viagem"))


class SearchWithoutTheVerb(unittest.TestCase):
    def test_the_second_attempt_drops_the_command_word(self):
        """01/01: "esquisa quem inventou o avião" dava 0 resultados; sem o verbo, 7."""
        from core.web_research import plain_query
        for said in ("pesquisa quem inventou o avião", "esquisa quem inventou o avião",
                     "busque na internet sobre quem inventou o avião"):
            self.assertEqual(plain_query(said), "quem inventou o avião", said)
        self.assertEqual(plain_query("esquisito barulho no motor"), "esquisito barulho no motor")


class FailedResearch(unittest.TestCase):
    def test_a_search_that_found_nothing_is_a_plain_failure(self):
        """01/01: a pesquisa sem fontes apareceu como "Não confirmado ... Pode ter funcionado"."""
        from core.action_result import state_of
        from core.automation import AutomationEngine
        from core.verification import classify
        engine = AutomationEngine()
        engine.authorized_task = "pesquisa quem inventou o avião"
        failed = {"ok": False, "status": "fail", "result": "Nenhuma fonte foi verificada."}
        with mock.patch("core.web_research.run_research", return_value=failed), \
             mock.patch("core.browser_pilot.format_result", return_value="Nenhuma fonte foi verificada."):
            result = engine._browser_task({"goal": "pesquisa", "read_only": True, "research": True,
                                           "query": "pesquisa quem inventou o avião"})
        row = {**result, "action": "browser_task", "outcome": classify(result)}
        state = state_of({"success": False, "outcome": "failed"}, [row])
        self.assertEqual((state["estado"], state["efeito"]), ("falhou", "nao_iniciado"))


if __name__ == "__main__":
    unittest.main()
