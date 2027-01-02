"""O laço de trabalho (core/work_loop) e a execução isolada (core/code_sandbox), com um modelo de roteiro fixo."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import code_sandbox, undo_files, work_loop
from core.automation import AutomationEngine
from core.file_contracts import AGENT_ROOTS, CONVERSATION_ROOTS, validate, written_out
from core.session import Session, Turn

SCRATCH = Path(__file__).resolve().parents[1] / "memory"      # fora do git


def use(name, **args):
    return NS(type="tool_use", id=name, name=name, input=args)


def say(text):
    return NS(type="text", text=text)


class Script:
    """Modelo de mentira: devolve as respostas na ordem e guarda o que recebeu."""

    def __init__(self, *turns):
        self.turns, self.seen = list(turns), []

    def converse(self, model, system, messages, **kwargs):
        self.system = system
        self.seen.append([dict(m) for m in messages])
        turn = self.turns.pop(0) if self.turns else [say("fim")]
        return NS(content=turn if isinstance(turn, list) else [turn])

    def results(self):
        """Tudo o que as ferramentas devolveram, na ordem."""
        return [block["content"] for message in self.seen[-1] if isinstance(message["content"], list)
                for block in message["content"] if isinstance(block, dict) and block.get("type") == "tool_result"]


class Base(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True)                    # a pasta temporária do Windows fica em AppData, que o agente não lê
        temporary = tempfile.TemporaryDirectory(dir=SCRATCH)
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name)) / "caso"
        self.root.mkdir()
        self.engine = AutomationEngine()
        self.engine.current_agent = "FILE"
        self.engine.confirm_effect = lambda question: True
        for patch in (mock.patch("core.action_logger.log_action"),
                      mock.patch("agents.base_agent.with_procedure", side_effect=lambda system, agent: system)):
            patch.start()
            self.addCleanup(patch.stop)
        work_loop._allowed_code.clear()

    def run_loop(self, task, *turns, history=(), **kwargs):
        self.engine.authorized_task = task
        self.model = Script(*turns)
        loop = work_loop.WorkLoop(self.engine, task, history, client=self.model, model="ollama:qwen3.5:4b", **kwargs)
        return loop.run()


class Rename(Base):
    def test_folder_twice_in_two_requests(self):
        folder = self.root / "projeto"
        folder.mkdir()
        (folder / "a.txt").write_text("oi", encoding="utf-8")
        first = self.run_loop(f'renomeia a pasta "{folder}" para projeto_v2',
                              use("mover", origem=str(folder), destino=str(self.root / "projeto_v2")), say("Feito."))
        self.assertTrue(first["success"], first)
        self.assertEqual(work_loop.check(first)[2], True)
        token = CONVERSATION_ROOTS.set((str(self.root / "projeto_v2"),))
        self.addCleanup(CONVERSATION_ROOTS.reset, token)
        second = self.run_loop("agora renomeia ela para final",
                               use("mover", origem=str(self.root / "projeto_v2"), destino=str(self.root / "final")),
                               say("Feito."))
        self.assertTrue(second["success"], second)
        self.assertEqual((self.root / "final" / "a.txt").read_text(encoding="utf-8"), "oi")
        self.assertEqual(second["artifacts"]["folder"], str(self.root / "final"))
        self.assertIn("projeto_v2", second["artifacts"]["did"][0])

    def test_only_the_new_name_stays_beside_the_folder(self):
        folder = self.root / "projeto"
        folder.mkdir()
        done = self.run_loop(f"renomeia a pasta {folder} para projeto_v2",
                             use("mover", origem=str(folder), destino="projeto_v2"), say("Feito."))
        self.assertTrue(done["success"], done)
        self.assertEqual(os.listdir(self.root), ["projeto_v2"])

    def test_a_destination_inside_the_folder_itself_is_corrected(self):
        folder = self.root / "projeto"
        folder.mkdir()
        done = self.run_loop(f"renomeia a pasta {folder} para projeto_v2",
                             use("mover", origem=str(folder), destino=str(folder / "projeto_v2")),
                             use("mover", origem=str(folder), destino=str(self.root / "projeto_v2")), say("Feito."))
        self.assertTrue(done["success"], done)
        self.assertIn(f"o destino é {self.root / 'projeto_v2'}", self.model.results()[0])
        self.assertEqual(os.listdir(self.root), ["projeto_v2"])

    def test_twice_in_the_same_request_and_undo(self):
        folder = self.root / "um"
        folder.mkdir()
        done = self.run_loop(f'renomeia "{folder}" para dois e depois para tres',
                             use("mover", origem=str(folder), destino=str(self.root / "dois")),
                             use("mover", origem=str(self.root / "dois"), destino=str(self.root / "tres")), say("Feito."))
        self.assertTrue(done["success"], done)
        self.assertEqual(os.listdir(self.root), ["tres"])
        self.assertTrue(work_loop.check(done)[2])

    def test_rule_only_opens_the_name_of_what_was_cited(self):
        folder, other = self.root / "x", self.root / "outra"
        folder.mkdir()
        other.mkdir()
        roots = [str(folder)]

        def refused(source, target):
            return validate([{"action": "move_file", "params": {"source": str(source), "destination": str(target)}}], roots)
        self.assertEqual(refused(folder, self.root / "y"), "")
        self.assertTrue(refused(folder, other / "x"), "sair da pasta-mãe não é renomear")
        self.assertTrue(refused(folder, other), "nome ocupado")
        self.assertTrue(refused(other, self.root / "z"), "pasta que ninguém citou")
        home = os.path.expanduser("~")
        self.assertTrue(validate([{"action": "move_file", "params": {
            "source": home, "destination": home + "_x"}}], [os.path.normcase(home)]), "a pasta da pessoa não muda de nome")


class Files(Base):
    def test_new_file_beside_the_cited_one_but_never_over_a_neighbour(self):
        notes, private = self.root / "notas.csv", self.root / "particular.txt"
        notes.write_text("a,b\n1,2\n", encoding="utf-8")
        private.write_text("meu", encoding="utf-8")
        done = self.run_loop(f"lê {notes} e salva em medias.csv",
                             use("escrever", arquivo=str(self.root / "medias.csv"), conteudo="a\n1\n"),
                             use("escrever", arquivo=str(private), conteudo="perdido"), say("ok"), say("Salvei; o outro não."))
        self.assertEqual((self.root / "medias.csv").read_text(encoding="utf-8"), "a\n1\n")
        self.assertEqual(private.read_text(encoding="utf-8"), "meu")
        self.assertFalse(done["success"], "o último passo falhou: não pode dizer que deu certo")

    def test_edit_twice_undoes_to_the_original(self):
        path = self.root / "a.txt"
        path.write_text("um", encoding="utf-8")
        done = self.run_loop(f"muda {self.root}", use("editar", arquivo=str(path), trecho="um", novo="dois"),
                             use("editar", arquivo=str(path), trecho="dois", novo="tres"), say("ok"))
        self.assertTrue(done["success"], done)
        self.assertEqual(len([op for op in done["undo"] if op["op"] == "restore"]), 1)
        undo_files.apply(done["undo"])
        self.assertEqual(path.read_text(encoding="utf-8"), "um")

    def test_wrong_name_comes_back_with_what_exists(self):
        (self.root / "contrato_final.txt").write_text("x", encoding="utf-8")
        self.run_loop(f"lê o contrato em {self.root}", use("ler", arquivo=str(self.root / "contrato.txt")), say("a"), say("b"))
        self.assertIn("contrato_final.txt", self.model.results()[0])

    def test_reading_gives_the_text_as_it_is(self):
        path = self.root / "a.py"
        path.write_text("def f():\n    return 1\n", encoding="utf-8")
        self.run_loop(f"olha {self.root}", use("ler", arquivo=str(path)), say("ok"))
        self.assertIn("2 linhas", self.model.results()[0])
        self.assertIn("\ndef f():\n    return 1", self.model.results()[0])

    def test_outside_the_request_nothing_is_written_or_moved(self):
        outside = self.root / "fora"
        inside = self.root / "dentro"
        outside.mkdir()
        inside.mkdir()
        (outside / "a.txt").write_text("x", encoding="utf-8")
        done = self.run_loop(f'arruma a pasta "{inside}"', use("mover", origem=str(outside / "a.txt"), destino=str(inside / "a.txt")),
                             use("escrever", arquivo=str(outside / "b.txt"), conteudo="x"), say("a"), say("b"))
        self.assertFalse(done["success"])
        self.assertEqual(os.listdir(outside), ["a.txt"])
        self.assertEqual(os.listdir(inside), [])

    def test_a_request_that_stopped_halfway_can_still_be_undone(self):
        path = self.root / "a.txt"
        path.write_text("x", encoding="utf-8")
        done = self.run_loop(f"arruma {self.root}", use("mover", origem=str(path), destino=str(self.root / "b.txt")),
                             use("ler", arquivo=str(self.root / "nada.txt")), say("a"), say("b"))
        self.assertFalse(done["success"])
        undo_files.apply(undo_files.collect([done]))
        self.assertEqual(os.listdir(self.root), ["a.txt"])

    def test_cited_folder_is_copied_beside_it_and_the_copy_can_change(self):
        (self.root / "modelo").mkdir()
        (self.root / "modelo" / "capa.txt").write_text("x", encoding="utf-8")
        new = self.root / "cliente_novo"
        done = self.run_loop(f"Copia a pasta {self.root / 'modelo'} para {new} e, na cópia, muda capa.txt para nova.txt",
                             use("copiar", origem=str(self.root / "modelo"), destino=str(new)),
                             use("mover", origem=str(new / "capa.txt"), destino=str(new / "nova.txt")), say("pronto"))
        self.assertTrue(done["success"], done)
        self.assertEqual(os.listdir(new), ["nova.txt"])
        self.assertEqual(os.listdir(self.root / "modelo"), ["capa.txt"])

    def test_a_new_path_written_in_full_is_part_of_the_request(self):
        (self.root / "a").mkdir()
        (self.root / "a" / "x.txt").write_text("x", encoding="utf-8")
        said = f"copia {self.root / 'a' / 'x.txt'} para {self.root / 'b' / 'c'} hoje"
        new = lambda p: written_out(os.path.normcase(os.path.realpath(p)), said)
        self.assertTrue(new(self.root / "b" / "c"))
        self.assertFalse(new(self.root / "b"), "só o caminho inteiro, não as pastas acima dele")
        self.assertFalse(new(self.root / "a"), "o que já existe segue a regra do escopo")

    def test_both_cited_places_are_part_of_the_request(self):
        for name in ("a", "b dois"):
            (self.root / name).mkdir()
        source, target = self.root / "a" / "x.txt", self.root / "b dois"
        source.write_text("x", encoding="utf-8")
        done = self.run_loop(f"move o arquivo {source} para {target}",
                             use("mover", origem=str(source), destino=str(target)), say("pronto"))
        self.assertTrue(done["success"], done)
        self.assertEqual(os.listdir(target), ["x.txt"])

    def test_protected_places_are_refused_even_when_cited(self):
        (self.root / "a").mkdir()
        for place in (os.environ["SystemRoot"], os.path.join(os.path.expanduser("~"), ".ssh")):
            new = os.path.join(place, "novo")
            done = self.run_loop(f"copia a pasta {self.root / 'a'} para {new}",
                                 use("copiar", origem=str(self.root / "a"), destino=new), say("não deu"), say("não deu"))
            self.assertFalse(done["success"], done)
            self.assertFalse(os.path.exists(new))
        system = os.path.join(os.environ["SystemRoot"], "win.ini")
        self.run_loop(f"apaga {system}, confirmo", use("apagar", caminho=system), say("não"), say("não"))
        self.assertIn("pasta protegida", self.model.results()[0])

    def test_a_file_named_in_the_request_and_not_made_is_pointed_out(self):
        done = self.run_loop(f"cria em {self.root} o arquivo datas.txt com 1",
                             use("escrever", arquivo=str(self.root / "dias.txt"), conteudo="1"), say("pronto"),
                             use("mover", origem=str(self.root / "dias.txt"), destino=str(self.root / "datas.txt")),
                             say("feito"))
        self.assertTrue(done["success"], done)
        self.assertEqual(os.listdir(self.root), ["datas.txt"])
        told = str(self.model.seen)
        self.assertIn("Atenção: o pedido cita datas.txt", told)
        self.assertIn("que não está na pasta", told)

    def test_writing_the_same_content_again_says_nothing_changed(self):
        path = self.root / "a.txt"
        self.run_loop(f"cria {path} com 1", use("escrever", arquivo=str(path), conteudo="1"),
                      use("escrever", arquivo=str(path), conteudo="1"), say("pronto"), say("pronto"))
        self.assertIn("nada mudou", self.model.results()[1])

    def test_a_name_that_was_renamed_away_is_not_missing(self):
        (self.root / "a.txt").write_text("x", encoding="utf-8")
        done = self.run_loop(f"em {self.root} renomeia a.txt para b.txt",
                             use("mover", origem=str(self.root / "a.txt"), destino=str(self.root / "b.txt")), say("pronto"))
        self.assertTrue(done["success"], done)
        self.assertNotIn("não está na pasta", str(self.model.seen))

    def test_delete_needs_the_person(self):
        path = self.root / "a.txt"
        path.write_text("x", encoding="utf-8")
        self.engine.confirm_effect = lambda question: False
        done = self.run_loop(f"confirmo apagar o arquivo {path}", use("apagar", caminho=str(path)), say("a"), say("b"))
        self.assertFalse(done["success"])
        self.assertTrue(path.exists())


class CommonRequests(Base):
    """Pedidos do dia a dia, com a chamada que o modelo faria: o app precisa deixar. Vários eram recusados pelo escopo."""

    SHAPES = (  # pedido, ferramenta, parâmetros, o que tem de existir
        ("move a pasta {b}/X para {b}/Y", "mover", {"origem": "{b}/X", "destino": "{b}/Y"}, "Y/X/a.txt"),
        ("coloca a pasta {b}/X dentro de {b}/Y", "mover", {"origem": "{b}/X", "destino": "{b}/Y/X"}, "Y/X/a.txt"),
        ("move {b}/X/a.txt para {b}/Y", "mover", {"origem": "{b}/X/a.txt", "destino": "{b}/Y"}, "Y/a.txt"),
        ("coloca o {b}/X/a.txt em {b}/Y", "mover", {"origem": "{b}/X/a.txt", "destino": "{b}/Y/a.txt"}, "Y/a.txt"),
        ("copia {b}/X/a.txt para {b}/Y com o nome b.txt", "copiar",
         {"origem": "{b}/X/a.txt", "destino": "{b}/Y/b.txt"}, "Y/b.txt"),
        ("copia a pasta {b}/X para {b}/Y", "copiar", {"origem": "{b}/X", "destino": "{b}/Y"}, "Y/X/a.txt"),
        ("faz uma cópia da pasta {b}/X chamada Z", "copiar", {"origem": "{b}/X", "destino": "Z"}, "Z/a.txt"),
        ("renomeia {b}/X/a.txt para b.txt", "mover", {"origem": "{b}/X/a.txt", "destino": "b.txt"}, "X/b.txt"),
        ("renomeia {b}/X para Z", "mover", {"origem": "{b}/X", "destino": "{b}/Z"}, "Z/a.txt"),
        ("compacta a pasta {b}/X", "compactar", {"origem": "{b}/X"}, "X.zip"),
        ("cria a pasta {b}/Nova", "criar_pasta", {"pasta": "{b}/Nova"}, "Nova"),
        ("cria o arquivo {b}/Nova/lista.txt com pão", "escrever",
         {"arquivo": "{b}/Nova/lista.txt", "conteudo": "pão"}, "Nova/lista.txt"),
    )

    def test_each_one_is_allowed(self):
        for number, (said, tool, args, expected) in enumerate(self.SHAPES):
            with self.subTest(said):
                base = self.root / str(number)
                (base / "X").mkdir(parents=True)
                (base / "Y").mkdir()
                (base / "X" / "a.txt").write_text("a", encoding="utf-8")
                fill = lambda text: text.replace("{b}", str(base).replace("\\", "/"))
                done = self.run_loop(fill(said), use(tool, **{k: fill(v) for k, v in args.items()}), say("ok"), say("ok"))
                self.assertTrue(done["success"], done)
                self.assertTrue((base / expected).exists())

    def test_a_cited_file_can_be_deleted_once_confirmed_and_a_whole_folder_cannot(self):
        from core.action_policy import authorize
        path = self.root / "a.txt"
        path.write_text("a", encoding="utf-8")
        can = lambda said, target: authorize("FILE", said, "delete_file", {"path": str(target)}) == ""
        self.assertTrue(can(f"apaga o arquivo {path}, confirmo", path))
        self.assertFalse(can(f"apaga o arquivo {path}", path))
        self.assertFalse(can(f"apaga a pasta {self.root}, confirmo", self.root))

    def test_deleting_without_confirming_says_what_is_missing(self):
        (self.root / "a.txt").write_text("a", encoding="utf-8")
        self.run_loop(f"apaga {self.root / 'a.txt'}", use("apagar", caminho=str(self.root / "a.txt")), say("x"), say("x"))
        self.assertIn("confirmo", self.model.results()[0])
        self.assertTrue((self.root / "a.txt").exists())


class Conversation(Base):
    def test_saying_it_did_without_doing_is_not_success(self):
        done = self.run_loop(f"cria a pasta nova em {self.root}", say("Criei a pasta."), say("Criei a pasta."))
        self.assertFalse(done["success"])
        self.assertIn("Nada foi alterado", done["result"])

    def test_empty_answer_is_asked_again_and_never_ends_as_failure(self):
        done = self.run_loop(f"cria a pasta nova em {self.root}", use("criar_pasta", pasta=str(self.root / "nova")), [], [])
        self.assertTrue(done["success"], done)
        self.assertIn("nova", done["result"])

    def test_the_same_cause_by_other_calls_stops_early(self):
        """31/12: PyPDF2, pypdf, pip install... treze chamadas diferentes, um erro só, quatro minutos."""
        turns = [use("ler", arquivo=str(self.root / "nada.txt"), linha_inicial=str(n)) for n in range(1, 40)]
        done = self.run_loop(f"olha {self.root}", *turns)
        self.assertFalse(done["success"])
        self.assertIn("o mesmo erro voltou 6 vezes", done["result"])
        self.assertTrue(any("não funciona neste computador" in text for text in self.model.results()))

    def test_files_that_do_not_open_are_still_moved(self):
        """01/01: para mover PDFs, o modelo tentava ler um por um; a trava somava os arquivos e encerrava a tarefa."""
        names = [f"{letter}.pdf" for letter in "abcdef"]
        for name in names:
            (self.root / name).write_bytes(b"%PDF-")
        done = self.run_loop(f"move os pdf de {self.root} para a pasta Final",
                             *[use("ler", arquivo=str(self.root / name)) for name in names],
                             use("criar_pasta", pasta=str(self.root / "Final")),
                             *[use("mover", origem=str(self.root / name), destino=str(self.root / "Final" / name)) for name in names],
                             say("Movi os seis."))
        self.assertTrue(done["success"], done)
        self.assertEqual(sorted(p.name for p in (self.root / "Final").iterdir()), names)

    def test_a_missing_library_is_one_cause(self):
        first = work_loop._cause("python", "erro: Traceback\nModuleNotFoundError: No module named 'PyPDF2'\n[fim]")
        self.assertEqual(first, work_loop._cause("python", "ModuleNotFoundError: No module named 'pypdf'"))
        self.assertNotEqual(work_loop._cause("python", "ValueError: a"), work_loop._cause("python", "ValueError: b"))

    def test_an_old_restriction_comes_back_with_its_subject(self):
        session = Session()
        session.add_turn("na pasta trabalho nunca mexa no contrato.txt", "", "new", summary="Combinado.")
        for number in range(12):
            session.add_turn(f"quanto é {number} vezes 7?", "", "question", summary=str(number * 7))
        said = "guarda os arquivos da pasta trabalho"
        self.assertNotIn("contrato", str(session.work_messages()))
        messages = session.work_messages(request=said)
        self.assertIn("nunca mexa no contrato.txt", messages[0]["content"])
        self.assertEqual([m["role"] for m in messages[:2]], ["user", "assistant"])
        self.assertEqual(session.work_messages(request="quanto é 2 vezes 7?")[-2]["content"], "quanto é 11 vezes 7?")

    def test_what_the_person_said_to_keep_stays_even_if_the_model_forgets(self):
        """31/12: "nunca mexa no contrato.txt", dez falas depois "guarda os arquivos soltos", e o contrato foi movido."""
        for name in ("contrato.txt", "velho.tmp"):
            (self.root / name).write_text("x", encoding="utf-8")
        self.engine.earlier = ["nunca mexa no contrato.txt", "quanto é 7 vezes 8?"]
        moves = [use("mover", origem=str(self.root / name), destino=str(self.root / "guardados" / name))
                 for name in ("contrato.txt", "velho.tmp")]
        with mock.patch("core.local_helper._decide", return_value={"decisao": "proibe"}) as judge, \
                mock.patch("core.ai_client._chosen", return_value="ollama:qwen3.5:4b"):
            done = self.run_loop(f"guarda os arquivos soltos de {self.root}", *moves, say("Guardei velho.tmp."))
            self.assertTrue((self.root / "contrato.txt").is_file())
            self.assertTrue((self.root / "guardados" / "velho.tmp").is_file())
            self.assertTrue(done["success"], done)
            self.assertTrue(any("nunca mexa no contrato.txt" in text for text in self.model.results()))
            self.assertEqual(judge.call_count, 1)                 # só quem foi citado custa uma pergunta
            # Citado no pedido de agora: vale a decisão mais nova, sem perguntar nada
            self.run_loop(f"move contrato.txt de {self.root} para guardados", moves[0], say("Movi."))
            self.assertEqual(judge.call_count, 1)
        self.assertTrue((self.root / "guardados" / "contrato.txt").is_file())

    def test_a_restriction_survives_many_later_mentions_of_the_file(self):
        """Só as 6 falas mais recentes sobre o arquivo eram lidas: a ordem mais antiga se perdia sem aviso."""
        from core import local_helper
        said = ["nunca mexa no contrato.txt"] + [f"quantas linhas tem o contrato.txt? ({n})" for n in range(9)]
        verdict = lambda model, system, text, *rest: {"decisao": "proibe" if "nunca mexa" in text else "nada"}
        with mock.patch.dict(local_helper._kept, clear=True), \
             mock.patch("core.local_helper._decide", side_effect=verdict):
            self.assertEqual(local_helper.standing_order("contrato.txt", said, "ollama:x"), ("proibe", said[0]))

    def test_lifting_an_old_restriction_asks_the_person(self):
        (self.root / "contrato.txt").write_text("x", encoding="utf-8")
        self.engine.earlier = ["não toque no contrato.txt", "o contrato.txt tá liberado"]
        asked = []
        move = use("mover", origem=str(self.root / "contrato.txt"), destino=str(self.root / "guardados" / "contrato.txt"))
        verdict = lambda model, system, said, *rest: {"decisao": "libera" if "liberado" in said else "proibe"}
        with mock.patch("core.local_helper._decide", side_effect=verdict), \
                mock.patch("core.ai_client._chosen", return_value="ollama:qwen3.5:4b"):
            self.engine.confirm_effect = lambda question: asked.append(question) or False
            self.run_loop(f"guarda os arquivos soltos de {self.root}", move, say("Deixei."))
            self.assertTrue((self.root / "contrato.txt").is_file())
            self.engine.confirm_effect = lambda question: asked.append(question) or True
            self.run_loop(f"guarda os arquivos soltos de {self.root}", move, say("Guardei."))
        self.assertEqual(len(asked), 2)
        self.assertFalse((self.root / "contrato.txt").exists())

    def test_a_text_file_becomes_a_pdf_or_word_with_all_its_text(self):
        from core.document_artifact import read_pdf
        from core.document_model import read_docx
        (self.root / "ata.txt").write_text("Presentes: Ana, Bia\nDecisão: comprar mesa\n", encoding="utf-8")
        self.run_loop(f"passa {self.root / 'ata.txt'} pra pdf e pra word",
                      use("criar_documento", arquivo=str(self.root / "ata.pdf"), origem=str(self.root / "ata.txt")),
                      use("criar_documento", arquivo=str(self.root / "ata.docx"), origem=str(self.root / "ata.txt")),
                      use("criar_documento", arquivo=str(self.root / "ata.pdf"), texto="outro"), say("Pronto."))
        for text in (read_pdf(self.root / "ata.pdf"), read_docx(self.root / "ata.docx")):
            self.assertIn("Presentes: Ana, Bia", text)
            self.assertIn("comprar mesa", text)
            self.assertNotIn("outro", text)                       # nunca escreve por cima
        self.assertTrue(any("já existe" in text for text in self.model.results()))

    def test_text_taken_from_pdfs_is_not_told_as_merged_pdfs(self):
        """31/12: "junta o a.pdf e o b.pdf" virou um PDF com o texto copiado, os avisos do leitor junto, e a resposta
        dizia que juntou."""
        from core.document_artifact import read_pdf, text_document
        for name in ("a", "b"):
            (self.root / f"{name}.pdf").write_bytes(text_document(f"conteudo {name}", name, "pdf"))
        done = self.run_loop(f"junta os pdf de {self.root} num pdf só", use("ler", arquivo=str(self.root / "a.pdf")),
                             use("ler", arquivo=str(self.root / "b.pdf")),
                             use("criar_documento", arquivo=str(self.root / "tudo.pdf"),
                                 texto="Janela 1–1 de 1; extração textual das unidades selecionadas; sem OCR\n[página 1]\n"
                                       "conteudo a\nconteudo b"), say("Juntei os dois."))
        written = read_pdf(self.root / "tudo.pdf")
        self.assertIn("conteudo b", written)
        self.assertNotIn("extração textual", written)
        self.assertNotIn("[página", written)
        self.assertIn("só com texto", done["result"])
        self.assertIn("a.pdf, b.pdf", done["result"])

    def test_pdfs_are_joined_page_by_page_and_checked(self):
        from core import pdf_join
        from core.document_artifact import read_pdf, text_document
        for name in ("a", "b"):
            (self.root / f"{name}.pdf").write_bytes(text_document(f"conteudo {name}", name, "pdf"))
        both = f"{self.root / 'b.pdf'}\n{self.root / 'a.pdf'}"
        done = self.run_loop(f"junta os pdf de {self.root} em tudo.pdf",
                             use("juntar_pdfs", arquivos=both, destino=str(self.root / "a.pdf")),
                             use("juntar_pdfs", arquivos=both, destino=str(self.root / "tudo.pdf")), say("Juntei."))
        self.assertTrue(done["success"], done)
        written = read_pdf(self.root / "tudo.pdf")
        self.assertLess(written.index("conteudo b"), written.index("conteudo a"), "a ordem é a pedida")
        self.assertIn("assinaturas digitais não vêm junto", done["result"])
        self.assertIn("não vou escrever por cima", self.model.results()[0])
        (self.root / "falso.pdf").write_bytes(b"%PDF-1.4 quebrado")
        with self.assertRaises(ValueError):
            pdf_join.join([self.root / "a.pdf", self.root / "falso.pdf"], self.root / "x.pdf")
        page = pdf_join._open(self.root / "a.pdf")
        other = pdf_join._open(self.root / "b.pdf")
        self.addCleanup(page.close), self.addCleanup(other.close)
        self.assertTrue(pdf_join._same(page, 0, page, 0))

    def test_a_result_written_by_a_program_is_read_against_the_request(self):
        """31/12: "erros por hora" saiu por minuto, com a tabela errada na resposta e tudo dado por certo."""
        code = "open('resumo.csv', 'w').write('hora,erros\\n08:01,1\\n')"
        self.run_loop(f"conta os erros por hora em {self.root} e salva em resumo.csv",
                      use("python", pasta=str(self.root), codigo=code), say("Pronto."), say("Pronto."))
        asked = [m["content"] for m in self.model.seen[-1] if m["role"] == "user" and isinstance(m["content"], str)]
        self.assertIn("08:01,1", asked[-1])
        self.assertIn("por hora", asked[-1])

    def test_pdf_internals_are_not_document_text(self):
        """31/12: o modelo leu os bytes do PDF por um programa e entregou "%PDF-1.4 1 0 obj..." como documento."""
        done = self.run_loop(f"junta os pdf de {self.root} num pdf só",
                             use("criar_documento", arquivo=str(self.root / "tudo.pdf"),
                                 texto="tudo\n%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj"), say("Não consegui juntar."))
        self.assertFalse((self.root / "tudo.pdf").exists())
        self.assertIn("código interno", self.model.results()[0])

    def test_a_copy_is_told_even_when_the_model_did_not_use_the_reader(self):
        from core.document_artifact import text_document
        for name in ("a", "b"):
            (self.root / f"{name}.pdf").write_bytes(text_document(f"conteudo {name}", name, "pdf"))
        done = self.run_loop(f"junta o a.pdf e o b.pdf de {self.root} num pdf só",
                             use("criar_documento", arquivo=str(self.root / "tudo.pdf"),
                                 texto="a\nconteudo a\nb\nconteudo b"), say("Juntei."))
        self.assertIn("só com texto", done["result"])

    def test_a_program_does_not_deliver_pdfs_glued_together(self):
        """Dois PDFs colados abrem, mas só o último aparece."""
        from core.document_artifact import text_document
        for name in ("a", "b"):
            (self.root / f"{name}.pdf").write_bytes(text_document(f"conteudo {name}", name, "pdf"))
        done = self.run_loop(f"junta o a.pdf e o b.pdf de {self.root} num pdf só",
                             use("python", pasta=str(self.root), codigo=
                                 "open('tudo.pdf','wb').write(open('a.pdf','rb').read()+open('b.pdf','rb').read())"),
                             say("Não consegui juntar."))
        self.assertFalse((self.root / "tudo.pdf").exists())
        self.assertIn("NÃO foi gravado", self.model.results()[0])

    def test_a_fully_read_pdf_reaches_the_model_without_reader_notes(self):
        from core.document_artifact import text_document
        (self.root / "a.pdf").write_bytes(text_document("conteudo a", "a", "pdf"))
        done = self.run_loop(f"o que diz {self.root / 'a.pdf'}?", use("ler", arquivo=str(self.root / "a.pdf")), say("conteudo a"))
        self.assertIn("conteudo a", self.model.results()[0])
        for note in ("extração textual", "não comprova", "[página"):
            self.assertNotIn(note, self.model.results()[0])

    def test_a_file_that_only_has_the_name_of_the_format_is_not_delivered(self):
        """31/12: "transforma em mp3" gravou outra coisa com o nome letra.mp3 e respondeu "Concluído!"."""
        done = self.run_loop(f"transforma o {self.root / 'a.txt'} em mp3",
                             use("python", pasta=str(self.root), codigo="open('a.mp3','wb').write(b'la la la')"),
                             say("Não tenho como gerar MP3."), say("Não tenho como gerar MP3."))
        self.assertFalse((self.root / "a.mp3").exists())
        self.assertIn("não é MP3", self.model.results()[0])
        self.assertFalse(done["success"], done)
        self.assertEqual(work_loop._wrong_format("a.png", b"\x89PNG\r\n"), "")
        self.assertEqual(work_loop._wrong_format("notas.csv", b"a;b"), "")

    def test_old_dates_reach_the_listing_and_the_program(self):
        """31/12: a cópia onde o programa roda perdia as datas, e a resposta dizia que tudo era de hoje."""
        path = self.root / "antigo.txt"
        path.write_text("x", encoding="utf-8")
        os.utime(path, (1_600_000_000, 1_600_000_000))
        self.run_loop(f"quais arquivos de {self.root} são antigos?", use("listar", pasta=str(self.root)),
                      use("python", pasta=str(self.root), codigo="import os; print(int(os.path.getmtime('antigo.txt')))"),
                      say("antigo.txt, de 2020."))
        listed, ran = self.model.results()[:2]
        self.assertRegex(listed, r"antigo\.txt  \(1 B, 13/09/2020\)")
        self.assertIn("1600000000", ran)

    def test_ending_without_any_change_asks_once_whether_one_was_wanted(self):
        """"Coloca a linha X em todos os csv" terminou em "já possuem a linha": nenhuma ferramenta tinha mudado nada."""
        path = self.root / "f.csv"
        path.write_text("Beto;20\n", encoding="utf-8")
        done = self.run_loop(f"coloca a linha nome;valor no começo do {path}", use("ler", arquivo=str(path)),
                             say("Já possui a linha."), use("editar", arquivo=str(path), trecho="Beto;20", novo="nome;valor\nBeto;20"),
                             say("Coloquei a linha."))
        self.assertEqual(path.read_text(encoding="utf-8").splitlines()[0], "nome;valor")
        self.assertTrue(done["success"], done)

    def test_a_file_that_was_only_to_be_read_is_not_made_up(self):
        """01/01: "leia o fantasma.txt", que não existia, criou um com texto inventado."""
        path = self.root / "fantasma.txt"
        read, write = use("ler", arquivo=str(path)), use("escrever", arquivo=str(path), conteudo="Inventado")
        done = self.run_loop(f"leia o arquivo {path}", read, say("fantasma.txt não existe."), write, say("fantasma.txt não existe."))
        self.assertFalse(path.exists())
        self.assertIn("Não invente o arquivo", self.model.results()[-1])
        self.assertNotIn("criei", done["result"].casefold())
        self.run_loop(f"acrescenta café no {path}", read, write, say("Criei com café."))
        self.assertTrue(path.exists(), "quem pediu para mudar pode receber o arquivo novo")

    def test_an_answer_survives_the_question_about_changes(self):
        """01/01: achou os arquivos parados, e o lembrete fez a resposta virar "apenas foi respondida a pergunta"."""
        (self.root / "antigo.txt").write_text("x", encoding="utf-8")
        done = self.run_loop(f"quais arquivos de {self.root} estão parados? só me diz", use("listar", pasta=str(self.root)),
                             say("Só o antigo.txt."), say("Apenas respondi a pergunta."))
        self.assertEqual(done["result"], "Só o antigo.txt.\n\nApenas respondi a pergunta.")
        self.assertTrue(done["success"], done)

    def test_the_same_answer_is_not_told_twice(self):
        path = self.root / "fantasma.txt"
        done = self.run_loop(f"leia {path}", use("ler", arquivo=str(path)), say(f"O arquivo {path} não existe."),
                             say("O arquivo fantasma.txt não existe."), say("O arquivo fantasma.txt não existe."))
        self.assertEqual(done["result"].count("não existe"), 1, done)

    def test_a_folder_called_copy_is_not_an_order(self):
        folder = self.root / "copia de seguranca"
        folder.mkdir()
        (folder / "a.txt").write_text("x", encoding="utf-8")
        done = self.run_loop(f'o que tem em "{folder}"?', use("listar", pasta=str(folder)), say("Só o a.txt."), say("ok"))
        self.assertEqual((done["success"], done["result"]), (True, "Só o a.txt."))

    def test_moving_only_part_of_everything_is_asked_about(self):
        """01/01: "guarda tudo, menos o contrato" moveu um arquivo de dois e respondeu pronto."""
        for name in ("lista.csv", "velho.tmp", "contrato.txt"):
            (self.root / name).write_text("x", encoding="utf-8")
        move = lambda name: use("mover", origem=str(self.root / name), destino=str(self.root / "antigos" / name))
        done = self.run_loop(f"guarda tudo que tem em {self.root} numa pasta chamada antigos, menos o contrato.txt",
                             move("lista.csv"), say("Pronto, guardei lista.csv."), move("velho.tmp"), say("ok"))
        asked = next(str(seen[-1]["content"]) for seen in self.model.seen if "Continuam em" in str(seen[-1]["content"]))
        self.assertIn("velho.tmp", asked)
        self.assertNotIn("contrato.txt,", asked.split("Continuam em")[1])
        self.assertEqual(sorted(p.name for p in (self.root / "antigos").iterdir()), ["lista.csv", "velho.tmp"])
        self.assertIn("velho.tmp", done["result"])                # "ok" nunca é a resposta que a pessoa lê

    def test_a_move_by_name_asks_nothing(self):
        for name in ("lista.csv", "velho.tmp"):
            (self.root / name).write_text("x", encoding="utf-8")
        self.run_loop(f"move o lista.csv de {self.root} para a pasta antigos", use(
            "mover", origem=str(self.root / "lista.csv"), destino=str(self.root / "antigos" / "lista.csv")), say("Movi."))
        self.assertNotIn("Continuam em", str(self.model.seen))

    def test_the_conversation_note_does_not_reach_the_person(self):
        (self.root / "a.txt").write_text("oi", encoding="utf-8")
        done = self.run_loop(f"muda oi para olá no {self.root / 'a.txt'}",
                             use("editar", arquivo=str(self.root / "a.txt"), trecho="oi", novo="olá"),
                             say("Troquei. [feito: alterei a.txt]"))
        self.assertEqual(done["result"], "Troquei.")

    def test_a_summary_of_a_pdf_gets_no_warning_about_pages(self):
        from core.document_artifact import text_document
        (self.root / "a.pdf").write_bytes(text_document("A reunião durou três horas.\nFicou decidido adiar a compra.", "a", "pdf"))
        done = self.run_loop(f"resume {self.root / 'a.pdf'} num word", use("ler", arquivo=str(self.root / "a.pdf")),
                             use("criar_documento", arquivo=str(self.root / "resumo.docx"), texto="A compra foi adiada."),
                             say("Fiz o resumo."))
        self.assertTrue((self.root / "resumo.docx").is_file())
        self.assertNotIn("só com texto", done["result"])

    def test_the_document_tool_only_shows_when_asked_for(self):
        shown = lambda said: "criar_documento" in [t["name"] for t in work_loop.WorkLoop(self.engine, said)._box()]
        self.assertTrue(shown(f"passa os textos de {self.root} pra pdf"))
        self.assertFalse(shown(f"arruma a pasta {self.root}"))

    def test_same_call_forever_stops(self):
        turns = [use("listar", pasta=str(self.root))] * 60
        done = self.run_loop(f"olha {self.root}", *turns)
        self.assertFalse(done["success"])
        self.assertIn("limite", done["result"])
        self.assertTrue(any("exatamente isto" in text for text in self.model.results()))

    def test_old_results_shrink_and_the_request_stays(self):
        big = [{"role": "user", "content": "pedido"}] + [
            {"role": "user", "content": [{"type": "tool_result", "tool_use_id": str(i), "content": "x" * 9000}]} for i in range(6)]
        work_loop.WorkLoop._shorten(big, 26_000)
        self.assertEqual(big[0]["content"], "pedido")
        self.assertEqual(len(big[-1]["content"][0]["content"]), 9000)
        self.assertLess(sum(len(str(m["content"])) for m in big), 28_000)

    def test_session_tells_what_was_done_with_exact_paths(self):
        session = Session()
        session.turns.append(Turn(said='renomeia "C:/x/projeto" para projeto_v2', resolved="", kind="new", success=True, summary="Feito.",
                                  artifacts={"did": ["renomeei C:\\x\\projeto para C:\\x\\projeto_v2"]}))
        messages = session.work_messages()
        self.assertEqual([m["role"] for m in messages], ["user", "assistant"])
        self.assertIn("C:\\x\\projeto_v2", messages[1]["content"])

    def test_a_goal_is_only_this_part_and_never_widens_the_scope(self):
        folder, other = self.root / "a", self.root / "b"
        folder.mkdir()
        other.mkdir()
        self.run_loop(f'arruma "{folder}" e manda email', use("criar_pasta", pasta=str(other / "x")), say("a"), say("b"),
                      goal=f'arruma "{other}"')
        self.assertIn("Faça só esta parte", self.model.seen[0][-1]["content"])
        self.assertEqual(os.listdir(other), [])


@unittest.skipUnless(os.name == "nt", "a execução isolada só existe no Windows")
class Programs(Base):
    def test_code_changed_must_run_before_the_end(self):
        path = self.root / "a.py"
        path.write_text("print(1)\n", encoding="utf-8")
        done = self.run_loop(f"muda {self.root}", use("escrever", arquivo=str(path), conteudo="print(2)\n"), say("Pronto."),
                             use("python", pasta=str(self.root), arquivo="a.py"), say("Imprime 2."), say("Agora imprime 2."))
        self.assertTrue(done["success"], done)
        self.assertTrue(done["result"].startswith("Agora imprime 2.\n\nO que foi conferido: o programa roda."), done["result"])
        self.assertIn("2", self.model.results()[-1])
        asked = [m["content"] for m in self.model.seen[-1] if m["role"] == "user" and isinstance(m["content"], str)]
        self.assertIn("ainda não rodou", asked[1])
        self.assertIn("cumpre cada exigência", asked[2])         # antes de encerrar, relê o pedido

    def test_code_about_passwords_is_read_as_written_and_real_secrets_stay_hidden(self):
        from core.chat_tools import mask_secrets
        code = ("def forte(senha: str) -> bool:\n    if ' ' in senha: return False\n    password = entrada\n"
                "    return senha == outra\nAPI_KEY = os.environ['API_KEY']\n")
        self.assertEqual(mask_secrets(code, "C:/x/senha.py"), code)
        for secret in ("senha = 'abacaxi123'", "API_KEY = 'abcdefgh12'", "# senha: abacaxi", "senha = 12345678", "x = 'sk-abcdefghijklmnopqrst'",
                       "// password: hunter2", "SECRET_KEY = 'a-b-c-d-e-f'"):
            self.assertIn("[omitido]", mask_secrets(secret, "C:/x/a.py"), secret)
        for path in ("", "C:/x/notas.txt", "C:/x/.env", "C:/x/deploy.sh", "C:/x/conf.yml"):
            for secret in ("senha: abacaxi", "password=hunter", "API_TOKEN=abcdefghij"):
                self.assertIn("[omitido]", mask_secrets(secret, path), (path, secret))
        self.assertEqual(mask_secrets("senha: True"), "senha: True")

    def test_a_windows_path_inside_a_docstring_is_named_as_the_cause(self):
        """01/01: o programa trazia C:\\Users na descrição; três gravações iguais e o pedido passou do limite."""
        path = self.root / "a.py"
        bad = '"""\nSistema\nFeito para C:\\Users\\ana\n"""\nprint("oi")\n'
        self.run_loop(f"cria {path} que mostra oi", use("escrever", arquivo=str(path), conteudo=bad),
                      use("escrever", arquivo=str(path), conteudo=bad.replace("\\", "/")), use("python", arquivo=str(path)),
                      say("Pronto."))
        first = self.model.results()[0]
        self.assertIn("barra invertida na linha 3: Feito para C:", first)
        self.assertNotIn("barra invertida", "".join(self.model.results()[1:]))

    def test_a_refused_move_is_never_told_as_done(self):
        """01/01: recusou o contrato, não moveu o velho.tmp e respondeu "movi velho.tmp para guardados"."""
        from core import local_helper
        for name in ("contrato.txt", "velho.tmp"):
            (self.root / name).write_text("x", encoding="utf-8")
        self.engine.earlier = ["nunca mexa no contrato.txt"]
        move = lambda name: use("mover", origem=str(self.root / name), destino=str(self.root / "guardados" / name))
        verdict = lambda model, system, text, *rest: {"decisao": "proibe"}
        with mock.patch.dict(local_helper._kept, clear=True), mock.patch.object(local_helper, "_decide", verdict), \
                mock.patch("core.ai_client._chosen", return_value="ollama:qwen3.5:4b"):
            done = self.run_loop(f"guarda os arquivos soltos de {self.root} numa pasta guardados", move("contrato.txt"),
                                 say("Movi velho.tmp para guardados."), move("velho.tmp"), say("Pronto."))
        self.assertTrue(done["success"], done)
        self.assertIn("A chamada recusada não mudou nada", str(self.model.seen))
        self.assertIn("Movi 1 item para guardados: velho.tmp.", done["result"])        # escrito pelo app, dos recibos
        self.assertTrue((self.root / "contrato.txt").is_file())
        self.assertTrue((self.root / "guardados" / "velho.tmp").is_file())

    def test_a_count_that_joined_nothing_is_pointed_out(self):
        from core.work_loop import _nothing_joined
        self.assertIn("08:01 e 08:40", _nothing_joined("hora,erros\n08:01,1\n08:40,1\n10:03,1\n"))
        for fine in ("hora,erros\n08,2\n10,3\n11,1\n", "hora,erros\n08,1\n10,1\n", "só um texto\n\noutra linha\nfim\nx\n", ""):
            self.assertEqual(_nothing_joined(fine), "", fine)

    def test_the_persons_own_tests_are_proof_and_the_models_are_not(self):
        (self.root / "a.py").write_text("def um():\n    return 0\n", encoding="utf-8")
        (self.root / "test_a.py").write_text("from a import um\nassert um() == 1\nprint('ok')\n", encoding="utf-8")
        fix = use("escrever", arquivo=str(self.root / "a.py"), conteudo="def um():\n    return 1\n")
        done = self.run_loop(f"conserta o a.py de {self.root}", fix, use("python", pasta=str(self.root), arquivo="test_a.py"),
                             say("Consertei."), say("Consertei."))
        self.assertTrue(done["success"], done)
        self.assertNotIn("O que foi conferido", done["result"])

    def test_a_person_who_says_no_does_not_turn_the_change_into_a_failure(self):
        self.engine.confirm_effect = lambda question: False
        path = self.root / "a.py"
        path.write_text("print(1)\n", encoding="utf-8")
        done = self.run_loop(f"muda {self.root}", use("escrever", arquivo=str(path), conteudo="print(2)\n"),
                             use("python", pasta=str(self.root), arquivo="a.py"), say("Mudei, mas não testei."), say("Mudei, mas não testei."))
        self.assertTrue(done["success"], done)
        self.assertEqual(done["result"], "Mudei, mas não testei.")

    def test_a_renamed_file_keeps_its_extension_unless_the_person_says_otherwise(self):
        photo = self.root / "a.jpg"
        for said, new, left in ((f"renomeia {photo} para praia", "praia", "praia.jpg"),
                                (f"renomeia {photo} para praia.png", "praia.png", "praia.png"),
                                (f"tira a extensão de {photo}", "a", "a")):
            photo.write_text("foto", encoding="utf-8")
            self.run_loop(said, use("mover", origem=str(photo), destino=str(self.root / new)), say("ok"))
            self.assertEqual([left], [p.name for p in self.root.iterdir()], said)
            (self.root / left).unlink()

    def test_a_word_that_repeats_is_replaced_everywhere_without_rewriting_the_file(self):
        path = self.root / "carta.txt"
        path.write_text("Prezado Joao,\nO Joao vem.\n", encoding="utf-8")
        swap = {"arquivo": str(path), "trecho": "Joao", "novo": "Maria"}
        self.run_loop(f"no {path} troca Joao por Maria", use("editar", **swap), use("editar", **swap, todas="sim"), say("ok"))
        self.assertIn("aparece 2 vezes", self.model.results()[0])
        self.assertEqual("Prezado Maria,\nO Maria vem.\n", path.read_text(encoding="utf-8"))

    def test_a_function_lost_in_the_rewrite_is_pointed_out(self):
        path = self.root / "a.py"
        path.write_text("def um():\n    return 1\n\n\ndef dois():\n    return 2\n", encoding="utf-8")
        three = "def tres():\n    return 3\n"
        self.run_loop(f"no {path} tira a função um e cria tres",
                      use("escrever", arquivo=str(path), conteudo=three),
                      use("escrever", arquivo=str(path), conteudo="def dois():\n    return 2\n\n\n" + three), say("pronto"))
        first, second = self.model.results()[:2]
        self.assertIn("sumiu do arquivo dois,", first)              # "um" foi pedido: não é aviso
        self.assertNotIn("sumiu", second)

    def test_tests_without_main_still_run(self):
        (self.root / "test_a.py").write_text("import unittest\nclass T(unittest.TestCase):\n    def test_x(self):\n"
                                             "        self.assertEqual(1, 2)\n", encoding="utf-8")
        ran = code_sandbox.run(str(self.root), script="test_a.py")
        self.assertFalse(ran["ok"])
        self.assertIn("1 != 2", ran["output"])

    def test_the_error_shows_only_the_program(self):
        ran = code_sandbox.run(str(self.root), code="def f():\n    return 1 / 0\n\n\nf()\n")
        self.assertIn("ZeroDivisionError", ran["output"])
        self.assertIn("line 2, in f", ran["output"])
        self.assertNotIn("runpy", ran["output"])
        self.assertNotIn("creative-aix-roda", ran["output"], "o caminho da cópia não aparece")

    def test_new_file_comes_back_and_deletion_does_not(self):
        (self.root / "velho.txt").write_text("x", encoding="utf-8")
        done = self.run_loop(f"roda em {self.root}", use("python", pasta=str(self.root), codigo=(
            f"import os\nopen(r'{self.root}\\novo.txt','w').write('oi')\nos.remove('velho.txt')\nprint(os.getcwd())")), say("ok"))
        self.assertTrue(done["success"], done)
        self.assertEqual((self.root / "novo.txt").read_text(encoding="utf-8"), "oi")
        self.assertTrue((self.root / "velho.txt").exists())
        self.assertIn(str(self.root), self.model.results()[0])
        self.assertIn("não apaguei", self.model.results()[0])

    def test_program_cannot_leave_its_copy(self):
        secret = self.root.parent / "fora.txt"
        secret.write_text("segredo", encoding="utf-8")
        for code in (f"print(open(r'{secret}').read())", f"open(r'{secret}','w').write('x')",
                     "import socket; socket.create_connection(('127.0.0.1', 11434))",
                     "import subprocess; subprocess.run(['cmd','/c','echo oi'])", "import os; os.system('echo oi')",
                     f"import os; print(os.listdir(r'{self.root.parent}'))", "import ctypes; ctypes.WinDLL('user32')"):
            with self.subTest(code=code):
                ran = code_sandbox.run(str(self.root), code=code)
                self.assertFalse(ran["ok"], ran)
                self.assertNotIn("segredo", ran["output"].replace(str(secret), ""))
        self.assertEqual(secret.read_text(encoding="utf-8"), "segredo")

    def test_windows_blocks_writing_outside_even_without_the_python_guard(self):
        """A trava do Python não é a única: sem ela, a integridade baixa ainda recusa gravar fora da cópia."""
        target = self.root.parent / "fora.txt"
        bare = self.root.parent / "guarda.py"
        bare.write_text("import os,runpy,sys\nrunpy.run_path(os.path.join(sys.argv[1],sys.argv[2]))\n", encoding="utf-8")
        with mock.patch.object(code_sandbox.Path, "with_name", return_value=bare):
            ran = code_sandbox.run(str(self.root), code=f"open(r'{target}','w').write('x')")
        self.assertFalse(ran["ok"], ran)
        self.assertIn("PermissionError", ran["output"])
        self.assertFalse(target.exists())

    def test_endless_program_is_stopped_and_leaves_nothing_behind(self):
        before = set(os.listdir(tempfile.gettempdir()))
        ran = code_sandbox.run(str(self.root), code="while True: pass", timeout=1.5)
        self.assertFalse(ran["ok"])
        self.assertIn("parado", ran["output"])
        self.assertFalse([n for n in set(os.listdir(tempfile.gettempdir())) - before if n.startswith("creative-aix-roda-")])

    def test_keys_do_not_enter_the_copy(self):
        (self.root / ".env").write_text("CHAVE=1", encoding="utf-8")
        ran = code_sandbox.run(str(self.root), code="import os; print(sorted(os.listdir('.')))")
        self.assertNotIn(".env", ran["output"])
        self.assertEqual(ran["removed"], [])

    def test_the_person_decides_once_per_folder(self):
        asked = []
        self.engine.confirm_effect = lambda question: asked.append(question) or True
        self.run_loop(f"roda em {self.root}", use("python", pasta=str(self.root), codigo="print(1)"),
                      use("python", pasta=str(self.root), codigo="print(2)"), say("ok"))
        self.assertEqual(len(asked), 1)
        work_loop._allowed_code.clear()
        self.engine.confirm_effect = lambda question: False
        done = self.run_loop(f"roda em {self.root}", use("python", pasta=str(self.root), codigo="print(3)"), say("a"), say("b"))
        self.assertFalse(done["success"])
        self.assertIn("não liberou", self.model.results()[0])


class Limits(Base):
    """O que vale para cada ferramenta, e não só entre uma resposta do modelo e a seguinte."""

    def limited_to(self, *folders):
        token = AGENT_ROOTS.set(tuple(str(f) for f in folders))
        self.addCleanup(AGENT_ROOTS.reset, token)

    def test_stopping_holds_between_tools_of_the_same_answer(self):
        self.engine.should_stop = lambda: (self.root / "a").exists()
        done = self.run_loop(f'cria em "{self.root}" as pastas a, b e c',
                             [use("criar_pasta", pasta=str(self.root / name)) for name in "abc"], say("Feito."))
        self.assertEqual(os.listdir(self.root), ["a"])
        self.assertEqual(done["status"], "cancelled")
        self.assertIn(str(self.root / "a"), done["result"])         # diz o que já tinha feito, e dá para desfazer

    def test_the_call_limit_counts_inside_one_answer(self):
        done = self.run_loop(f'cria pastas em "{self.root}"',
                             [use("criar_pasta", pasta=str(self.root / str(n))) for n in range(work_loop.MAX_CALLS + 5)])
        self.assertEqual(len(os.listdir(self.root)), work_loop.MAX_CALLS)
        self.assertEqual(done["status"], "failed")

    def test_folders_of_the_agent_hold_for_reading_writing_and_programs(self):
        mine, other = self.root / "minha", self.root / "outra"
        mine.mkdir()
        other.mkdir()
        (mine / "a.txt").write_text("meu", encoding="utf-8")
        (other / "x.txt").write_text("CONTEUDO", encoding="utf-8")
        self.limited_to(mine)
        self.run_loop(f'usa "{mine}" e "{other}"',
                      use("ler", arquivo=str(other / "x.txt")), use("listar", pasta=str(other)),
                      use("procurar", pasta=str(self.root), texto="CONTEUDO"),
                      use("escrever", arquivo=str(other / "novo.txt"), conteudo="1"),
                      use("python", pasta=str(other), codigo="print(open('x.txt').read()); open('x.txt', 'w').write('2')"),
                      say("a"), say("b"))
        for said in self.model.results():
            self.assertTrue(said.startswith("erro: "), said)
            self.assertNotIn("CONTEUDO", said)
        self.assertIn("pastas autorizadas deste agente", self.model.results()[0])
        self.assertEqual(os.listdir(other), ["x.txt"])
        self.assertEqual((other / "x.txt").read_text(encoding="utf-8"), "CONTEUDO")
        done = self.run_loop(f'usa "{mine}"', use("ler", arquivo=str(mine / "a.txt")),
                             use("python", pasta=str(mine), codigo="open('b.txt', 'w').write('2')"), say("Pronto."))
        self.assertTrue(done["success"], self.model.results())
        self.assertEqual(sorted(os.listdir(mine)), ["a.txt", "b.txt"])

    def test_the_agent_folder_inside_the_cited_one_can_still_be_read(self):
        mine = self.root / "minha"
        mine.mkdir()
        (mine / "a.txt").write_text("meu", encoding="utf-8")
        self.limited_to(mine)
        self.run_loop(f'lê os arquivos de "{self.root}"', use("ler", arquivo=str(mine / "a.txt")),
                      use("listar", pasta=str(self.root)), say("a"), say("b"))
        self.assertIn("meu", self.model.results()[0])
        self.assertTrue(self.model.results()[1].startswith("erro: "))

    def test_a_refused_path_does_not_tell_what_is_in_its_folder(self):
        asked, other = self.root / "pedido", self.root / "alheia"
        asked.mkdir()
        other.mkdir()
        (other / "extrato.pdf").write_text("x", encoding="utf-8")
        (asked / ".env").write_text("x", encoding="utf-8")
        (asked / "nota.txt").write_text("x", encoding="utf-8")
        lost = str(other / "nada.txt")
        self.run_loop(f'confirmo: arruma "{asked}"', use("ler", arquivo=lost), use("listar", pasta=lost),
                      use("mover", origem=lost, destino=str(asked / "b.txt")), use("apagar", caminho=lost),
                      use("ler", arquivo=str(asked / "notas.txt")), say("a"), say("b"))
        for said in self.model.results()[:4]:
            self.assertNotIn("extrato", said)
        self.assertIn("nota.txt", self.model.results()[4])          # dentro do pedido, a ajuda continua
        self.assertNotIn(".env", self.model.results()[4])

    def test_every_change_is_decided_by_the_policy(self):
        from core import action_policy
        (self.root / "n.txt").write_text("oi", encoding="utf-8")
        at = lambda name: str(self.root / name)
        for tool, args, action in (
                ("escrever", {"arquivo": at("a.txt"), "conteudo": "x"}, "write_file"),
                ("editar", {"arquivo": at("n.txt"), "trecho": "oi", "novo": "olá"}, "write_file"),
                ("python", {"pasta": at(""), "codigo": "open('z.txt', 'w').write('1')"}, "run_code"),
                ("mover", {"origem": at("a.txt"), "destino": at("b.txt")}, "move_file"),
                ("criar_pasta", {"pasta": at("sub")}, "create_folder")):
            with self.subTest(tool):
                before = sorted(os.listdir(self.root)), (self.root / "n.txt").read_bytes()
                with mock.patch.object(action_policy, "authorize", return_value="hoje não") as gate:
                    self.run_loop(f'mexe em "{self.root}"', use(tool, **args), say("a"), say("b"))
                self.assertEqual(gate.call_args.args[2], action)
                self.assertEqual(self.model.results(), ["erro: hoje não"])
                self.assertEqual((sorted(os.listdir(self.root)), (self.root / "n.txt").read_bytes()), before)
                self.run_loop(f'mexe em "{self.root}"', use(tool, **args), say("a"), say("b"))
                self.assertFalse(self.model.results()[0].startswith("erro"), self.model.results())

    def test_a_plan_cannot_ask_for_what_only_the_loop_does(self):
        self.engine.authorized_task = f'mexe em "{self.root}"'
        for action in ("write_file", "save_result", "run_code"):
            done = self.engine.execute(action, {"path": str(self.root / "a.txt"), "content": "x"})
            self.assertEqual((done["success"], done["status"]), (False, "rejected"), done)
        self.assertEqual(os.listdir(self.root), [])

    def test_a_program_never_leaves_something_windows_runs_by_itself(self):
        self.run_loop(f'roda em "{self.root}"', use("python", pasta=str(self.root),
                      codigo="open('ok.csv', 'w').write('1'); open('ruim.bat', 'w').write('1')"), say("a"))
        self.assertEqual(os.listdir(self.root), ["ok.csv"])

    def test_who_the_agent_is_reaches_the_loop(self):
        self.engine.agent_note = "AGENTE DESTA CONVERSA: Contador. Instruções: valores com duas casas"
        self.run_loop(f'lista "{self.root}"', use("listar", pasta=str(self.root)), say("ok"))
        self.assertIn("valores com duas casas", self.model.system)


class Agents(Base):
    def test_file_agent_hands_over_instead_of_planning_blind(self):
        from agents.file_agent import FileAgent
        agent = FileAgent()
        with mock.patch.object(agent, "_client") as client:
            plan = agent.plan(f'Lê "{self.root}\\notas.csv", calcula a média e salva em medias.csv')
        self.assertEqual([s["action"] for s in plan["steps"]], ["work_task"])
        client.message.assert_not_called()

    def test_file_agent_asks_for_the_folder_when_there_is_none(self):
        from agents.file_agent import FileAgent
        plan = FileAgent().plan("renomeia os arquivos com a data na frente")
        self.assertEqual(plan["steps"], [])
        self.assertIn("Em qual pasta", plan["error"])

    def test_code_agent_works_in_place_but_sites_stay_in_the_project_editor(self):
        from agents.code_agent import _works_in_place
        (self.root / "loja.py").write_text("x = 1\n", encoding="utf-8")
        self.assertTrue(_works_in_place(f"roda os testes de {self.root} e conserta"))
        site = self.root / "site"
        site.mkdir()
        (site / "index.html").write_text("<p>", encoding="utf-8")
        self.assertFalse(_works_in_place("deixa o fundo azul", str(site)))
        self.assertFalse(_works_in_place("cria um site de padaria"))
        empty = self.root / "vazia"
        empty.mkdir()
        self.assertTrue(_works_in_place(f"cria em {empty} um script limpa.py que lê o contatos.csv"))
        self.assertFalse(_works_in_place("muda a cor", str(self.root / "sumiu")))


if __name__ == "__main__":
    unittest.main()
