"""O resultado contra as palavras da pessoa: texto ditado, teste que falha, formato pedido, alvo, exclusão vaga, etapas
separadas e fato que muda com o tempo. O modelo é de roteiro; o que se confere aqui é o que o código garante."""
import sys
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import dictated, followup, local_helper
from core.session import Session
from tests.test_work_loop import Base, say, use


def answers(**by_field):
    """Um modelo que só sabe responder às perguntas curtas citadas, pelo campo da resposta."""
    def decide(_model, _system, user, schema, _tokens):
        field = schema["required"][0]
        value = by_field[field]
        return {field: value(user) if callable(value) else value}
    return decide


class DeliveredName(unittest.TestCase):
    def test_the_reply_names_the_file_the_person_has(self):
        from desktop.controller_reply import delivered_reply
        said = "Criei fechado-para-almoco.docx e reli o arquivo: o texto planejado está todo nele."
        turn = {"say": said, "summary": said, "_parts": {0: ("feito", said, ""), 1: ("feito", "Abri a calculadora.", "")}}
        delivered_reply(turn, [{"artifact_id": "a1", "name": "fechado-para-almoco.docx"}],
                        [{"artifact_id": "a1", "path": "C:\\x\\placa.docx"}])
        right = "Criei placa.docx em C:\\x e reli o arquivo: o texto planejado está todo nele."
        self.assertEqual((turn["say"], turn["summary"], turn["_parts"][0][1]), (right,) * 3)
        self.assertEqual(turn["_parts"][1][1], "Abri a calculadora.")
        turn = {"say": said}
        delivered_reply(turn, [{"artifact_id": "a1", "name": "outro.docx"}], [])
        self.assertEqual(turn["say"], said)


class Dictated(unittest.TestCase):
    def setUp(self):
        dictated._known.clear()

    def parts(self, said, **model):
        with patch.object(local_helper, "_decide", answers(**model)):
            return dictated.parts(said, "ollama:x")

    def test_only_what_is_word_for_word_in_the_request_counts(self):
        said = "cria um word em C:/x/ata.docx com o título Reunião e o texto Decidimos adiar"
        self.assertEqual(self.parts(said, texto="Reunião\nDecidimos adiar", e="texto"), ("Reunião", "Decidimos adiar"))
        dictated._known.clear()
        self.assertEqual(self.parts(said, texto="Reunião\nFoi decidido o adiamento", e="texto"), ())
        dictated._known.clear()
        self.assertEqual(self.parts(said, texto="Reunião", e="assunto"), ())

    def test_a_document_with_dictated_text_is_exactly_that_text(self):
        from agents.artifact_planner import plan_artifact
        said = "cria um documento word em C:/x/ata.docx com o título Reunião e o texto Decidimos adiar"
        written = Mock(side_effect=AssertionError("o modelo não escreve o que já foi ditado"))
        agent = SimpleNamespace(name="CODE", model="ollama:x", effort="low", _extract_task_text=lambda task: task["task"],
                                _client=SimpleNamespace(message=written))
        with patch("core.ai_client.local_brain", return_value="ollama:x"), \
                patch("agents.artifact_planner.brain_guide", return_value=""), \
                patch.object(local_helper, "_decide", answers(texto="Reunião\nDecidimos adiar", e="texto", mais=False)):
            plan = plan_artifact(agent, {"task": said, "original_task": said})
        manifest = plan["steps"][0]["params"]["manifest"]
        self.assertEqual((manifest["title"], manifest["blocks"]),
                         ("Reunião", [{"type": "paragraph", "text": "Decidimos adiar"}]))

    def test_a_document_without_a_title_shows_only_the_text(self):
        import tempfile
        from agents.artifact_planner import dictated_document
        from core.document_model import normalize, render_docx, texts
        doc = normalize(dictated_document("faz um word escrito Volto logo", ("Volto logo",)))
        self.assertEqual(texts(doc), ["Volto logo"])
        with tempfile.TemporaryDirectory() as folder:
            render_docx(doc, Path(folder, "a.docx"))
            with zipfile.ZipFile(Path(folder, "a.docx")) as package:
                body = package.read("word/document.xml").decode("utf-8")
        self.assertEqual(body.count("<w:t"), 1, body)
        with self.assertRaises(ValueError):
            normalize({"name": "a", "blocks": [{"type": "paragraph", "text": "x"}]})      # do modelo, título segue exigido

    def test_the_rest_written_by_the_model_keeps_the_dictated_words(self):
        from agents.artifact_planner import _keep_dictated
        manifest = {"name": "a", "title": "Aviso", "blocks": [{"type": "paragraph", "text": "Três motivos"}]}
        _keep_dictated(manifest, ("Aviso", "Proibido estacionar"))
        self.assertEqual([b["text"] for b in manifest["blocks"]], ["Proibido estacionar", "Três motivos"])


class AgainstTheRequest(Base):
    """O laço só diz que fez o que o resultado mostra."""
    def setUp(self):
        super().setUp()
        dictated._known.clear()

    def loop(self, task, *turns, **model):
        given = {"texto": "", "e": "assunto", "falhou": False, "quer": "novo", "decisao": "nada", **model}
        with patch.object(local_helper, "_decide", answers(**given)):
            return self.run_loop(task, *turns)

    def test_dictated_text_is_asked_again_and_never_told_as_done(self):
        path = self.root / "ok.txt"
        wrong = use("escrever", arquivo=str(path), conteudo="Arquivo criado com sucesso.")
        right = use("escrever", arquivo=str(path), conteudo="pronto")
        done = self.loop(f"cria {path} escrito pronto", wrong, say("Criei."), right, say("Gravei."), texto="pronto", e="texto")
        self.assertTrue(done["success"], done)
        self.assertEqual(path.read_text(encoding="utf-8"), "pronto")
        path.unlink()
        done = self.loop(f"cria {path} escrito pronto", wrong, say("Criei."), say("Está lá."), texto="pronto", e="texto")
        self.assertFalse(done["success"])
        self.assertIn("«pronto»", done["result"])
        self.assertNotIn("Está lá", done["result"])

    def test_words_nobody_dictated_leave_the_file(self):
        path = self.root / "ok.txt"
        write = lambda text: use("escrever", arquivo=str(path), conteudo=text)
        done = self.loop(f"cria {path} escrito pronto", write("escrito pronto"), say("Criei."), write("pronto"), say("Ok."),
                         texto="pronto", e="texto", mais=False)
        self.assertTrue(done["success"], done)
        self.assertEqual(path.read_text(encoding="utf-8"), "pronto")
        path.unlink()
        self.loop(f"cria {path} com a frase pronto e uma dica sua", write("pronto\nDurma cedo."), say("Criei."),
                  texto="pronto", e="texto", mais=True)
        self.assertEqual(path.read_text(encoding="utf-8"), "pronto\nDurma cedo.")

    def test_a_dictated_list_in_lines_is_the_same_list(self):
        from core.dictated import carries
        self.assertTrue(carries("arroz\nfeijão\ncafé\n", "arroz, feijão e café"))
        self.assertFalse(carries("arroz\ncafé\n", "arroz, feijão e café"))
        path = self.root / "compras.txt"
        done = self.loop(f"cria {path} com arroz e feijão", use("escrever", arquivo=str(path), conteudo="arroz\nfeijão"),
                         say("Criei."), texto="arroz e feijão", e="texto")
        self.assertTrue(done["success"], done)
        self.assertEqual(path.read_text(encoding="utf-8"), "arroz\nfeijão")

    def test_the_code_agent_works_on_a_cited_folder_of_data(self):
        from agents.code_agent import CodeAgent, NOT_A_CODE_CHANGE
        (self.root / "a.csv").write_text("Ana;1\n", encoding="utf-8")
        ask = lambda said: CodeAgent().plan({"task": said, "original_task": said})
        plan = ask(f"coloca a linha nome;valor no começo de todos os csv de {self.root}")
        self.assertEqual([step["action"] for step in plan["steps"]], ["work_task"], plan)
        self.assertEqual(ask(f"coloca a linha nome;valor no começo de todos os csv de {self.root / 'nada' / 'x'}")["error"],
                         NOT_A_CODE_CHANGE)
        (self.root / "index.html").write_text("<p>oi</p>", encoding="utf-8")
        self.assertEqual(ask(f"coloca um título no começo da página de {self.root}").get("error"), NOT_A_CODE_CHANGE)

    def test_the_function_asked_by_name_has_that_name(self):
        path = self.root / "senha.py"
        write = lambda name: use("escrever", arquivo=str(path), conteudo=f"def {name}(s):\n    return len(s) > 7\n")
        run = use("python", pasta=str(self.root), codigo="import senha\nprint('ok')")
        ask = f"cria {path} com a função forte(s), que usa len(s)"
        done = self.loop(ask, write("valida"), say("Criei."), write("forte"), run, say("Criei."), say("Criei forte."))
        self.assertTrue(done["success"], done)
        self.assertIn("O pedido cita forte pelo nome", str(self.model.seen))
        path.unlink()
        done = self.loop(ask, write("valida"), run, say("Criei."), say("A função é valida."), say("A função é valida."))
        self.assertFalse(done["success"])
        self.assertIn("sem forte, que você pediu pelo nome", done["result"])
        path.unlink()                                             # 01/01: "forte" num arquivo extra passava por pedido cumprido
        extra = use("escrever", arquivo=str(self.root / "forte.py"), conteudo="def forte(s):\n    return len(s) > 7\n")
        done = self.loop(ask, write("valida"), extra, run, say("Criei."), say("Criei."), say("Criei."))
        self.assertIn("sem forte, que você pediu pelo nome", done["result"])
        path.unlink()
        both = self.loop(f"cria {path} usando a função forte(s) do forte.py", write("valida"), run, say("Criei."), say("Criei."))
        self.assertNotIn("pelo nome", both["result"], "dois arquivos citados: o nome pode estar em qualquer um")
        page = self.root / "conta.js"
        script = use("escrever", arquivo=str(page), conteudo="const somar = (a, b) => Math.hypot(a, b);\n")
        done = self.loop(f"cria {page} com somar(a, b) usando hypot(a, b)", script, say("Criei."), say("Criei."), say("Criei."))
        self.assertNotIn("pelo nome", done["result"], "outra linguagem e função de biblioteca também contam")
        self.assertTrue(self.loop(f"cria {path} que diz se a senha é forte (oito letras)", write("valida"), run, say("Criei."),
                                  say("Criei."))["success"])

    def test_a_count_cannot_be_larger_than_the_data(self):
        data, out = self.root / "vendas.csv", self.root / "mes.csv"
        data.write_text("data;valor\n2026-01-05;10\n2026-01-20;15\n2026-02-03;9\n", encoding="utf-8")
        table = lambda body: use("python", pasta=str(self.root), codigo=f"open('mes.csv','w').write({body!r})")
        ask = f"quantas vendas teve por mês no {data}? salva em {out}"
        summed, counted = table("mes,vendas\n01,25\n02,9\n"), table("mes,vendas\n01,2\n02,1\n")
        done = self.loop(ask, summed, say("Pronto: 25 vendas."), counted, say("Duas e uma."), conta="contar")
        self.assertTrue(done["success"], done)
        self.assertNotIn("Repare", done["result"])
        self.assertIn("vendas chega a 25, e os dados têm 4 linhas", str(self.model.seen))
        done = self.loop(ask, summed, say("Pronto: 25 vendas."), say("Está certo."), conta="contar")
        self.assertIn("Isso é soma de valores, não contagem de linhas.", done["result"])
        done = self.loop(f"quanto vendi por mês no {data}? salva em {out}", summed, say("25 e 9."), say("25 e 9."), conta="somar")
        self.assertNotIn("Repare", done["result"])
        words = self.root / "texto.txt"
        words.write_text("de de de de de\n", encoding="utf-8")
        done = self.loop(f"conta quantas vezes cada palavra aparece no {words}", table("palavra,vezes\nde,5\n"), say("Ok."),
                         say("Ok."), conta="contar")
        self.assertNotIn("Repare", done["result"], "texto corrido não tem uma ocorrência por linha")
        alone = table("mes,vendas\n01-05,1\n01-20,1\n02-03,1\n")
        self.assertIn("nenhuma ocorrência foi juntada", self.loop(ask, alone, say("Ok."), say("Ok."), conta="contar")["result"])

    def test_a_test_that_swallows_its_own_error_is_not_a_pass(self):
        code = "try:\n    assert 1 == 2, 'ids repetidos'\nexcept AssertionError as e:\n    print('FALHOU:', e)\n"
        path = self.root / "test_a.py"
        done = self.loop(f"cria {path} e roda", use("escrever", arquivo=str(path), conteudo=code),
                         use("python", pasta=str(self.root), arquivo="test_a.py"), say("Todos os testes passaram."),
                         say("Todos os testes passaram."), say("Todos os testes passaram."),
                         falhou=lambda output: "FALHOU" in output)
        self.assertFalse(done["success"])
        self.assertIn("test_a.py ainda mostra falha", done["result"])
        self.assertIn("ids repetidos", done["result"])
        self.assertNotIn("passaram", done["result"])

    def test_code_changed_after_the_test_runs_the_test_again(self):
        (self.root / "a.py").write_text("def um():\n    return 1\n", encoding="utf-8")
        (self.root / "test_a.py").write_text("from a import um\nassert um() == 1, 'quebrou'\nprint('ok')\n", encoding="utf-8")
        done = self.loop(f"na pasta {self.root}, muda a.py e confere com test_a.py",
                         use("python", pasta=str(self.root), arquivo="test_a.py"),
                         use("escrever", arquivo=str(self.root / "a.py"), conteudo="def um():\n    return 2\n"),
                         *[say("Os testes passaram.")] * 5)
        self.assertFalse(done["success"])
        self.assertIn("quebrou", done["result"])

    def test_a_format_it_cannot_make_is_told_even_if_something_else_was_written(self):
        source = self.root / "letra.txt"
        source.write_text("la la", encoding="utf-8")
        done = self.loop(f"transforma o {source} em mp3",
                         use("escrever", arquivo=str(self.root / "converter.py"), conteudo="print('oi')\n"),
                         *[say("Pronto, convertido.")] * 5)
        self.assertFalse(done["success"])
        self.assertTrue(done["result"].startswith("Não consigo gerar arquivo .mp3 aqui."), done["result"])
        self.assertNotIn("convertido", done["result"])
        self.assertIn("converter.py", done["result"], "o que ficou na pasta é dito")
        self.assertIn("não há como gerar .mp3", self.model.seen[0][-1]["content"], "o modelo sabe antes de começar")
        self.loop(f"grava um áudio em {self.root / 'oi.mp3'} dizendo oi", say("Não dá."), say("Não dá."))
        self.assertIn("não há como gerar .mp3", self.model.seen[0][-1]["content"], "o nome do arquivo também diz o formato")
        song = self.root / "musica.mp3"
        song.write_bytes(b"ID3x")
        self.loop(f"copia {song} para {self.root / 'outra.mp3'}", say("ok"))
        self.assertNotIn("não há como", self.model.seen[0][-1]["content"])

    def test_the_cited_file_is_the_one_that_changes(self):
        names = self.root / "nomes.txt"
        names.write_text("ana\nbeto\nana\n", encoding="utf-8")
        done = self.loop(f"tira as linhas repetidas do {names}",
                         use("escrever", arquivo=str(self.root / "nomes_limpo.txt"), conteudo="ana\nbeto\n"), say("Limpei."),
                         use("escrever", arquivo=str(names), conteudo="ana\nbeto\n"), say("Limpei."), quer="mudar")
        self.assertTrue(done["success"], done)
        self.assertEqual(names.read_text(encoding="utf-8"), "ana\nbeto\n")
        asked = [m["content"] for m in self.model.seen[-1] if m["role"] == "user" and isinstance(m["content"], str)]
        self.assertTrue(any("continua como estava" in text for text in asked), asked)


class WhatItPointsTo(Base):
    def test_the_gender_the_person_used_says_which_thing_it_is(self):
        folder = self.root / "obra"
        folder.mkdir()
        session = Session()
        session.add_turn(f"cria a pasta {folder}", "", "new", ["FILE"], True, "")
        session.add_turn("agora coloca dentro dela um arquivo lista.txt com leite", "", "new", ["FILE"], True, "")
        no_model = Mock(side_effect=AssertionError("não precisa de modelo"))
        found = followup.resolve("muda o nome dela para compras", session, llm=no_model)
        self.assertEqual(found["task"], f"muda o nome da pasta {folder} para compras")
        self.assertEqual(followup._antecedent("apaga ele", session), "")              # o mais recente já é o certo
        session.add_turn("abre a calculadora", "", "new", ["DESKTOP"], True, "")
        self.assertEqual(followup._antecedent("fecha ela", session), "")              # o assunto já é outro


class WhichOnes(Base):
    def test_a_matter_of_taste_is_asked_even_when_confirmed(self):
        from agents.file_agent import _which_ones
        for name in ("relatorio.txt", "foto.png"):
            (self.root / name).write_text("x", encoding="utf-8")
        with patch("core.ai_client.local_brain", return_value="ollama:x"), \
                patch.object(local_helper, "_decide", answers(como=lambda said: "opiniao" if "velho" in said else "regra")):
            for said in ("apaga tudo que for velho em", "confirmo apaga tudo que for velho em"):
                asked = _which_ones(f"{said} {self.root}", [str(self.root)])
                self.assertIn("relatorio.txt", asked)
                self.assertIn("foto.png", asked)
                self.assertIn("?", asked)
            self.assertEqual(_which_ones(f"apaga os .png de {self.root}", [str(self.root)]), "")
            self.assertEqual(_which_ones(f"apaga o velho relatorio.txt de {self.root}", [str(self.root)]), "")


class SeparateSteps(unittest.TestCase):
    """Uma etapa que não deu para confirmar não segura as que não dependem dela, nem vira sucesso."""
    def run_steps(self, uses, status):
        from agents.chat_agent import ChatResult
        from core.context_manager import ContextManager
        from core.run_context import RunContext
        from desktop.controller import Controller
        from tests.test_chat_agent import ControllerChatTests
        harness = ControllerChatTests("controller")
        self.addCleanup(harness.doCleanups)
        asked, ran = ["liga o bluetooth", "cria a pasta obra"], []
        plan = {
            "analysis": "separado", "split": True, "fast_path": "separado", "subtasks": [
                {"agent": agent, "task": said, "original_task": said, "params": {}}
                for agent, said in zip(("DESKTOP", "FILE"), asked)]}
        said = " e ".join(asked)
        controller = harness.controller(chat_result=ChatResult("act", "", task=said, plan=plan))
        controller.agents = {"DESKTOP": SimpleNamespace(), "FILE": SimpleNamespace()}
        controller.capture, controller.engine.last_say, controller._ContextManager = Mock(), "", ContextManager
        steps = {"DESKTOP": {"action": "app_task", "params": {"goal": asked[0]}, "description": "x"},
                 "FILE": {"action": "work_task", "params": {"task": asked[1]}, "description": "x"}}

        def execute(_run, agent, action, params, *args, **kwargs):
            ran.append(agent)
            sure = agent == "FILE"
            return {"success": sure, "status": "completed" if sure else status, "outcome": "verified" if sure else status,
                    "result": "Criei a pasta obra." if sure else "Cliquei, mas não consegui conferir.",
                    "say": "Criei a pasta obra." if sure else "", "verified": sure, "action": action, "params": params}

        with patch.object(RunContext, "execute_step", execute), \
                patch.object(Controller, "_agent_plan", lambda c, agent, name, *a, **k: {"agent": name, "steps": [steps[name]]}), \
                patch("core.plan_validator.validate_steps", return_value=SimpleNamespace(approved=True)), \
                patch("core.local_helper.uses_previous", return_value=uses):
            entry = harness.run_task(controller, said)
        return ran, entry, controller.session.turns[-1].summary

    def test_an_independent_step_runs_and_the_request_is_not_done(self):
        ran, entry, told = self.run_steps(uses=False, status="uncertain")
        self.assertEqual(ran, ["DESKTOP", "FILE"], entry)
        self.assertIsNot(entry.get("success"), True)
        self.assertIn("não consegui conferir", told)
        self.assertIn("Feito: cria a pasta obra", told)

    def test_a_dependent_step_waits_and_is_told_as_not_done(self):
        for status in ("uncertain", "failed"):
            ran, entry, told = self.run_steps(uses=True, status=status)
            self.assertEqual(ran, ["DESKTOP"], entry)
            self.assertIn("Não cheguei a fazer: cria a pasta obra", told)

    def test_a_cancelled_step_stops_everything(self):
        ran, entry, _told = self.run_steps(uses=False, status="cancelled")
        self.assertEqual(ran, ["DESKTOP"], entry)


class ChangingFacts(unittest.TestCase):
    def routed(self, said, kind, model=""):
        local_helper._facts.clear(), local_helper._chosen_agents.clear(), local_helper._ordered.clear()
        with patch("core.ai_client.local_brain", return_value="ollama:x"), patch("core.recall.neighbors", return_value=[]), \
                patch.object(local_helper, "_decide", answers(quem="conversa", vem=kind, fazer=False)):
            return local_helper.route(said, model)

    def test_a_public_fact_that_changes_is_read_and_the_rest_stays_in_the_conversation(self):
        found = self.routed("quem é o prefeito de Recife?", "mundo")
        self.assertEqual((found.kind, found.steps, found.asks), ("acao", (("WEB", "quem é o prefeito de Recife?"),), True))
        for said, kind, model in (("quem escreveu Dom Casmurro?", "fixo", ""), ("quanto eu devo pro João?", "pessoal", ""),
                                  ("quem é o prefeito de Recife?", "mundo", "ollama:y")):
            with self.subTest(said=said, kind=kind):
                self.assertEqual(self.routed(said, kind, model).kind, "conversa")


if __name__ == "__main__":
    unittest.main()
