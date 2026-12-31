"""Falhas vistas usando a janela do app em 30/12/2026. Nada aqui chama modelo, abre programa nem usa a rede."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import calc, file_contracts, file_tools, tables, undo_files  # noqa: E402
from core.verification import independent_check  # noqa: E402

SALES = ("data,vendedor,valor\n2026-01-05,Ana,100\n2026-01-09,Bruno,50\n2026-02-03,Ana,200\n")


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def put(self, name, text):
        path = self.root / name
        path.write_bytes(text.encode("utf-8"))
        return str(path)

    def sheet(self, rows, name="precos.xlsx"):
        from openpyxl import Workbook
        book = Workbook()
        for row in rows:
            book.active.append(row)
        path = str(self.root / name)
        book.save(path)
        return path

    def checked(self, action, params, result):
        self.assertTrue(result["success"], result)
        self.assertTrue(independent_check(action, params, result)["ok"])


class Tables(Folder):
    def test_groups_by_column_and_by_month(self):
        path = self.put("vendas.csv", SALES)
        found = tables.summarize(path, "Valor", "vendedor")
        self.assertEqual((found["groups"], found["all"]), ([("Ana", 300), ("Bruno", 50)], 350))
        self.assertEqual(tables.summarize(path, "valor", "mês")["groups"], [("2026-01", 150), ("2026-02", 200)])

    def test_brazilian_numbers_total_row_and_lines_without_number(self):
        path = self.put("gastos.csv", "item;preço\nluz;1.200,50\ngás;a combinar\nágua;99,50\nTotal;1.300,00\n")
        found = tables.summarize(path, "preco")
        self.assertEqual((found["all"], found["skipped"]), (1300, 1))
        self.assertIn("1 linha(s) sem número", tables.describe(path, found, "soma"))

    def test_unknown_column_tells_which_exist(self):
        path = self.put("vendas.csv", SALES)
        step = [{"action": "sum_table", "params": {"path": path, "column": "preço"}}]
        self.assertIn("As colunas são: data, vendedor, valor", file_contracts.validate(step, [str(self.root)]))
        step[0]["params"].update(column="valor", by="vendedor", how="sum")
        self.assertEqual(file_contracts.validate(step, [str(self.root)]), "")

    def test_action_is_recalculated_by_the_verifier(self):
        path = self.put("vendas.csv", SALES)
        params = {"path": path, "column": "valor", "by": "vendedor", "how": "sum"}
        result = file_tools.sum_table(**params)
        self.checked("sum_table", params, result)
        self.assertIn("- Ana: 300", result["result"])
        self.put("vendas.csv", SALES.replace("200", "900"))
        self.assertFalse(independent_check("sum_table", params, result)["ok"])

    def test_planner_receives_the_real_rows_of_a_cited_file(self):
        path = self.put("vendas.csv", SALES)
        text = tables.context_for(f"faz um gráfico das vendas por mês do {path} pra mim")
        self.assertIn("Soma de valor por mês: 2026-01 = 150; 2026-02 = 200; total = 350", text)
        self.assertEqual(tables.context_for("faz um gráfico de vendas por mês"), "")

        both = tables.context_for(f"relatório do {path} com o total por vendedor")
        self.assertIn("Soma de valor por vendedor", both)
        self.assertNotIn("por mês", both)                      # só a conta que a pessoa citou
        code = tables.context_for(f"cria um script que soma o {path}", code=True)
        self.assertIn("data,vendedor,valor\n2026-01-05,Ana,100", code)    # o separador de verdade
        self.assertNotIn("Soma de", code)

        from agents.data_agent import DataAgent
        agent = DataAgent()
        manifest = {"name": "vendas", "sheets": [{"title": "Dados", "rows": [["Mês", "Valor"], ["2026-01", 150]],
                                                  "charts": [{"type": "bar", "column": 2}]}]}
        agent._client = Mock(output_truncations=0)
        agent._client.message.return_value = json.dumps(manifest)
        said = f"faz um gráfico das vendas por mês do {path}"
        agent.plan({"task": said, "original_task": said})
        self.assertIn("2026-02 = 200", agent._client.message.call_args.kwargs["user_content"])


class Editing(Folder):
    def test_replace_changes_whole_words_and_can_be_undone(self):
        text = "Prezada Ana,\r\nAna come banana.\r\n"
        path = self.put("carta.txt", text)
        params = {"path": path, "find": "Ana", "replace": "Bia"}
        result = file_tools.replace_text(**params)
        self.checked("replace_text", params, result)
        self.assertEqual(Path(path).read_bytes().decode(), "Prezada Bia,\r\nBia come banana.\r\n")
        done, kept = undo_files.apply(undo_files.collect([result]))
        self.assertEqual((len(done), kept), (1, []))
        self.assertEqual(Path(path).read_bytes().decode(), text)

    def test_replace_without_a_match_changes_nothing(self):
        path = self.put("carta.txt", "oi")
        self.assertIn("nada foi alterado", file_tools.replace_text(path, "Ana", "Bia")["result"])

    def test_undo_keeps_what_the_person_changed_later(self):
        path = self.put("carta.txt", "Ana")
        result = file_tools.replace_text(path, "Ana", "Bia")
        self.put("carta.txt", "Bia e mais texto")
        self.assertEqual(undo_files.apply(result["undo"])[0], [])
        self.assertEqual(Path(path).read_text(), "Bia e mais texto")

    def test_set_cell_in_both_formats(self):
        from openpyxl import load_workbook
        path = self.sheet([["Produto", "Preço"], ["Café", 18], ["Chá", 9]])
        params = {"path": path, "row": "cafe", "column": "preco", "value": "20,50"}
        self.checked("set_cell", params, file_tools.set_cell(**params))
        self.assertEqual([[c.value for c in line] for line in load_workbook(path).active.iter_rows()],
                         [["Produto", "Preço"], ["Café", 20.5], ["Chá", 9]])
        path = self.put("precos.csv", "produto;preco\ncafe;18\ncha;9\n")
        params = {"path": path, "row": "cha", "column": "preco", "value": "=1+1"}
        self.checked("set_cell", params, file_tools.set_cell(**params))
        self.assertEqual(Path(path).read_text(), "produto;preco\ncafe;18\ncha;'=1+1\n")

    def test_set_cell_refuses_formula_and_ambiguous_row(self):
        path = self.sheet([["item", "valor"], ["luz", 10], ["luz", 20], ["Total", "=SUM(B2:B3)"]])
        before = Path(path).read_bytes()
        self.assertIn("2 linhas com luz", file_tools.set_cell(path, "luz", "valor", "5")["result"])
        self.assertIn("fórmula", file_tools.set_cell(path, "total", "valor", "5")["result"])
        self.assertIn("não tem uma linha", file_tools.set_cell(path, "gás", "valor", "5")["result"])
        self.assertEqual(Path(path).read_bytes(), before)


class Scope(Folder):
    def test_sentence_after_an_unquoted_path_is_not_part_of_it(self):
        file, folder = self.put("carta.txt", "x"), str(self.root)
        self.assertEqual(file_contracts.request_roots(f"No arquivo {file} troca Joao por Maria"), [file])
        self.assertEqual(file_contracts.request_roots(f"Cria em {folder} uma pasta Cliente com Contratos e Fotos"),
                         [folder])

    def test_a_longer_neighbour_name_is_never_cut(self):
        (self.root / "obra").mkdir()
        (self.root / "obra nova").mkdir()
        roots = file_contracts.request_roots(f"cria em {self.root / 'obra'} velha uma pasta")
        self.assertNotIn(str(self.root / "obra"), roots)

    def test_known_folder_word_needs_to_be_used_as_a_place(self):
        from agents.subagents import PathResolver
        from core.paths import known_folder
        folders = lambda said: PathResolver().run(said).data["folders"]
        self.assertEqual(folders("cria em C:/x a pasta Cliente com Contratos e Fotos"), [])
        self.assertEqual(folders("copie C:/x/a.txt para Documentos"), [known_folder("Documents")])
        self.assertEqual(folders("organize minhas fotos"), [known_folder("Pictures")])

    def test_question_about_a_file_does_not_just_open_it(self):
        from core.paths import is_open_folder_request
        self.assertFalse(is_open_folder_request("Me mostra o total por vendedor do C:/x/vendas.csv"))
        self.assertTrue(is_open_folder_request("abre a pasta C:/x"))
        self.assertTrue(is_open_folder_request("me mostra o arquivo C:/x/vendas.csv"))

    def test_an_app_name_inside_a_path_is_a_folder_not_the_app(self):
        from core.lexicon import get_lexicon
        named = lambda said: [name for name, _ in get_lexicon().apps_in(said)]
        self.assertEqual(named("move ela para C:/projetos/discord/a"), [])
        self.assertEqual(named("abre C:/projetos/discord/a.txt no youtube"), named("abre no youtube"))
        self.assertTrue(named("abre o discord"))

    def test_open_and_do_something_is_not_just_opening(self):
        from core.paths import is_open_folder_request
        path = self.root / "calc.py"
        path.write_text("x = 1", encoding="utf-8")
        self.assertFalse(is_open_folder_request(f"abre o arquivo {path}, acha o erro e corrige"))
        for said in (f"abre o arquivo {path}, por favor", f"abre a pasta {self.root} pra mim"):
            self.assertTrue(is_open_folder_request(said), said)

    def test_a_request_with_its_own_path_does_not_inherit_the_previous_folder(self):
        from core import followup
        from core.session import Session
        for name in ("antes", "outra"):
            (self.root / name).mkdir()
        (self.root / "outra" / "calc.py").write_text("x = 1", encoding="utf-8")
        session = Session()
        session.folder = str(self.root / "antes")
        session.add_turn("cria a pasta antes", "cria a pasta antes", "new")
        mixed = lambda system, user: '{"kind": "continue", "target": "folder", "task": "misturado"}'
        said = f"a conta do {self.root / 'outra' / 'calc.py'} sai errada, corrige"
        done = followup.resolve(said, session, llm=mixed)
        self.assertEqual(("new", None, said), (done["kind"], done["target"], done["task"]))
        points = followup.resolve(f"move ela para {self.root / 'outra'}", session, llm=mixed)
        self.assertEqual(("continue", "misturado"), (points["kind"], points["task"]))      # "ela" depende da conversa

    def test_rename_stays_in_the_same_folder(self):
        from agents.file_agent import FileAgent
        agent = FileAgent()
        agent._asked, agent._allowed_roots, agent._allow_delete = "renomeia as fotos para viagem_1", [str(self.root)], False
        photo = self.put("a.jpg", "x")

        def ask(*steps):
            agent._client = Mock()
            agent._client.message.return_value = json.dumps({"steps": list(steps)})
            return agent._call_and_validate("x", None)

        wrong = ask({"action": "create_folder", "params": {"path": str(self.root / "viagem_1")}},
                    {"action": "move_file", "params": {"source": photo, "destination": str(self.root / "viagem_1" / "a.jpg")}})
        self.assertIn("mesma pasta", wrong["reason"])
        self.assertTrue(ask({"action": "move_file", "params": {
            "source": photo, "destination": str(self.root / "viagem_1.jpg")}})["ok"])


class Trash(Folder):
    def test_path_goes_to_the_trash_with_windows_separators(self):
        from core.automation_files import FileActions
        path, sent = self.put("a.tmp", "x"), []
        engine = FileActions()
        engine.dry_run = False
        with patch("send2trash.send2trash", lambda p: (sent.append(p), os.remove(p))):
            self.assertTrue(engine._delete_file({"path": path})["success"])
        self.assertEqual(sent, [os.path.normpath(path)])

    def test_failed_deletion_is_not_reported_as_done(self):
        from core.automation import AutomationEngine
        path = self.put("a.tmp", "x")
        engine = AutomationEngine()
        engine.current_agent, engine.effect_scope = "FILE", "tarefa-1"
        engine.authorized_task = f"confirmo apague {path}"
        engine.confirm_effect = lambda question: True

        def approve(kind, action, label="", *, target=None):
            engine._effects_scope, engine._effects_done = "tarefa-1", ["excluir"]
            return ""

        with patch.object(engine, "_authorize_ui", side_effect=approve), \
                patch("core.action_policy.authorize", return_value=""), patch("core.action_logger.log_action"), \
                patch("send2trash.send2trash", side_effect=OSError("Parâmetro incorreto")):
            self.assertFalse(engine.execute("delete_file", {"path": path})["success"])
        self.assertEqual(engine.effects_done_in("tarefa-1"), [])


class Answers(unittest.TestCase):
    def test_expression_is_computed_exactly_and_bounded(self):
        self.assertEqual(calc.compute("1000*(1+0.02)**12"), "1268,241795")
        for bad in ("9**9**9", "2**99999", "1/0", "abc", "__import__('os')", "1+"):
            with self.assertRaises(ValueError):
                calc.compute(bad)

    def test_rest_of_the_request_is_done_after_opening(self):
        from agents.desktop_agent import _then_do_rest
        opened = [{"step": 1, "action": "app_search", "params": {}}]
        steps = lambda said: [s["action"] for s in _then_do_rest(opened, "calculadora", said, {})]
        self.assertEqual(steps("abre a calculadora e faz 45 vezes 12"), ["app_search", "app_task"])
        self.assertEqual(steps("abre a calculadora por favor"), ["app_search"])
        self.assertEqual(steps("abre a calculadora e o word"), ["app_search"])

    def test_memory_does_not_repeat_a_path_that_only_opened_the_app(self):
        from core import recall
        with tempfile.TemporaryDirectory() as folder, patch.object(recall, "STORE", Path(folder) / "recall.json"):
            opened = [("DESKTOP", [{"action": "open_app", "params": {"app_name": "Calculadora"}}])]
            self.assertFalse(recall.record("abre a calculadora e faz 45 vezes 12", opened, True))
            self.assertTrue(recall.record("abre a calculadora", opened, True))
            data = json.loads(recall.STORE.read_text(encoding="utf-8"))            # gravado por uma versão antiga
            entry = next(iter(data["entries"].values()))
            said = "abre a calculadora e faz 45 vezes 12"
            data["entries"][recall._key(said)] = {**entry, "said": said}
            recall.STORE.write_text(json.dumps(data), encoding="utf-8")
            self.assertIsNone(recall.replay(said))
            self.assertIsNotNone(recall.replay("abre a calculadora"))

    def test_answer_tells_every_file_and_the_question_names_it(self):
        from core.action_risk import _ask
        from desktop.controller_reply import step_reply
        turn = {}
        for name in ("a.tmp", "b.tmp"):
            step_reply(turn, {"action": "delete_file", "success": True, "verified": True,
                              "params": {"path": f"C:/x/{name}"}}, "")
        self.assertEqual(turn["say"], "- Mandei a.tmp para a Lixeira.\n- Mandei b.tmp para a Lixeira.")
        self.assertEqual(_ask("excluir", "b.tmp", again=True), "Antes de excluir ('b.tmp') preciso da sua confirmação.")
        self.assertIn("Já houve", _ask("enviar", "oi", again=True))

    def test_wikipedia_is_asked_for_the_subject(self):
        from core import web_research as web
        self.assertEqual(web.subject_of("Me resume em 3 frases o que a Wikipédia diz sobre Santos Dumont"),
                         "Santos Dumont")
        self.assertEqual(web.subject_of("Wikipédia Santos Dumont resumo"), "Santos Dumont")
        self.assertEqual(web.subject_of("wikipédia história do café no Brasil"), "história café Brasil")
        reader = web.PublicWebReader(allow_server_search=False)
        page = {"search_results": [{"title": "Santos Dumont", "url": "https://pt.wikipedia.org/wiki/Santos_Dumont"}]}
        with patch.object(reader, "_check"), patch.object(reader, "read", return_value=page) as read, \
                patch.object(reader, "allowed", return_value=True):
            self.assertTrue(reader.search("o que a Wikipédia diz sobre Santos Dumont"))
        self.assertEqual(read.call_args.args[0], web.WIKIPEDIA + "Santos+Dumont")


class Documents(Folder):
    def test_existing_source_file_is_not_a_delivery_format(self):
        from core.document_artifact import requested_format
        path = self.put("vendas.csv", SALES)
        self.assertEqual(requested_format(f"Lê {path} e cria um relatório no Word"), "docx")
        (self.root / "joao.silva").mkdir()
        dotted = self.put("joao.silva/vendas.csv", SALES)
        self.assertEqual(requested_format(f"Lê {dotted} e cria um relatório no Word"), "docx")
        self.assertEqual(requested_format(f"cria um relatório em {self.root / 'novo.pdf'}"), "pdf")
        self.assertEqual(requested_format("cria um relatório com a tabela em csv"), "csv")

    def test_local_document_has_a_ceiling_per_text(self):
        from agents.artifact_planner import DOCUMENT_SCHEMA, _bounded, _plain_cells
        table = next(b for b in _bounded(DOCUMENT_SCHEMA)["properties"]["blocks"]["items"]["anyOf"]
                     if b["properties"]["type"]["enum"] == ["table"])
        self.assertEqual(table["properties"]["rows"]["items"]["items"]["anyOf"][0]["maxLength"], 160)
        manifest = {"blocks": [{"type": "table", "rows": [["Ana", 370, 1234.5]]}, {"type": "paragraph", "text": "x"}]}
        _plain_cells(manifest)
        self.assertEqual(manifest["blocks"][0]["rows"], [["Ana", "370", "1.234,50"]])
        self.assertNotIn("maxLength", json.dumps(DOCUMENT_SCHEMA))         # o esquema da API continua igual


class ChatTools(Folder):
    def test_chat_computes_with_code_instead_of_by_head(self):
        from agents.chat_agent import ChatAgent
        from core.chat_tools import ReadScope, ToolError
        path = self.put("vendas.csv", SALES)
        denied = patch("core.chat_tools.DENIED_DIRS", set())       # a pasta temporária do Windows fica em AppData
        denied.start()
        self.addCleanup(denied.stop)
        scope = ReadScope([str(self.root)])
        run = lambda name, args: ChatAgent().run_tool(name, args, scope)
        self.assertIn("1268,24", str(run("calcular", {"expressao": "1000*(1+0.02)**12"})))
        self.assertIn("- Ana: 300", run("somar_tabela", {"caminho": path, "coluna": "valor", "agrupar_por": "vendedor"}))
        with self.assertRaises(ToolError):
            run("somar_tabela", {"caminho": path, "coluna": "preço"})


class CodeFix(Folder):
    def test_fixes_only_the_cited_file(self):
        from agents.code_agent import CodeAgent
        path = self.put("conta.py", "def dobro(x):\n    return x * 3\n")
        self.put("outro.py", "marca_xyz = 1\n")
        said = f"A função dobro do {path} está errada, corrige pra mim"
        plan = CodeAgent().plan({"task": said, "original_task": said})
        self.assertEqual([s["action"] for s in plan["steps"]], ["work_task"])
        agent = CodeAgent()                                # sem tela, a alteração vem pronta antes de executar
        agent._client = Mock()
        agent._client.message.return_value = json.dumps(
            {"summary": "ok", "files": [{"path": "conta.py", "content": "def dobro(x):\n    return x * 2\n"}]})
        ahead = agent.plan_ahead({"task": said, "original_task": said})
        self.assertEqual([(s["action"], s["params"]["folder"]) for s in ahead["steps"]], [("edit_project", str(self.root))])
        self.assertNotIn("marca_xyz", agent._client.message.call_args.kwargs["user_content"])
        # o arquivo vizinho, que ninguém citou, não pode ser mudado (core/work_loop)
        from core.work_loop import WorkLoop
        loop = WorkLoop(Mock(), said, model="ollama:qwen3.5:4b")
        with patch("core.chat_tools.DENIED_DIRS", set()):   # a pasta temporária do Windows fica em AppData
            self.assertEqual(loop._denied("write_file", {"path": str(path)}), "")
            self.assertIn("fora do pedido", loop._denied("write_file", {"path": str(self.root / "outro.py")}))


class LocalReadingFits(unittest.TestCase):
    """Na janela, resumir um artigo longo passou de cinco minutos: o limite usava o modelo da configuração,
    e quem responde é o do seletor."""

    def _limits(self, chosen):
        from core import ai_client, web_research as web
        seen = {}

        def reader(limits, **_):
            seen["limits"] = limits
            raise RuntimeError("basta saber o limite")
        with patch.object(ai_client, "_chosen", return_value=chosen), self.assertRaises(RuntimeError):
            web.run_research("resuma", query="Santos Dumont", reader_factory=reader, infer=lambda *a: "")
        return seen["limits"]

    def test_the_model_that_answers_sets_the_reading_size(self):
        from core import web_research as web
        self.assertIs(self._limits("ollama:qwen3.5:4b-q4_K_M"), web.LOCAL_LIMITS)
        self.assertEqual(self._limits("claude-sonnet-5"), web.ReadLimits())

    def test_local_reading_sends_only_the_page_text(self):
        from core import web_research as web
        doc = {"id": "P1", "title": "t", "url": "https://exemplo.test", "text": "texto da página", "headings": ["h"],
               "tables": [["x"]], "links": [{"url": "u"}], "views": [], "coverage": {}}
        for limits, sent in ((web.LOCAL_LIMITS, False), (web.ReadLimits(), True)):
            payloads = []
            web.analyze_documents([dict(doc)], "resuma", lambda s, p, i: payloads.append(p) or "ok", limits=limits)
            source = json.loads(payloads[0])["fontes"][0]
            self.assertEqual(source["text"], "texto da página")
            self.assertEqual("tables" in source, sent)


if __name__ == "__main__":
    unittest.main()
