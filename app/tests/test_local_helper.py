"""Ajudante local: desligado por padrão, fechado no contrato e inofensivo quando falha (servidor falso, sem modelo)."""
import json
import threading
import unittest
from unittest.mock import patch

import httpx

from core import followup, knowledge_context, local_helper
from core.lexicon import get_lexicon
from core.session import Session

NOTES = [("Fluxo de caixa", "saldo, entradas e saídas"), ("Gráficos", "barras por mês"), ("Datas", "dias úteis")]


def server(answer=None, *, installed=True, status=200, seen=None, loaded=True):
    def handle(request):
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": [{"name": local_helper.MODEL}] if loaded else []})
        if request.url.path == "/api/tags":
            models = [{"name": local_helper.MODEL, "digest": "abc123"}] if installed else []
            return httpx.Response(200, json={"models": models})
        if seen is not None:
            seen.append(json.loads(request.content))
        line = {"message": {"content": answer}, "done": True, "prompt_eval_count": 40, "eval_count": 8}
        return httpx.Response(status, content=json.dumps(line).encode() + b"\n")
    return httpx.MockTransport(handle)


def helper(answer='{"ordem":[2,1]}', *, config=None, free=8.0, **kwargs):
    settings = {"local_helper.enabled": True, "local_helper.roles": ["ordenacao", "continuacao"], **(config or {})}
    return local_helper.LocalHelper(transport=server(answer, **kwargs), config=settings, free_gb=lambda: free)


class Contract(unittest.TestCase):
    def test_off_by_default_and_never_touches_the_server(self):
        def refuse(request):
            raise AssertionError("desligado não fala com o Ollama")
        off = local_helper.LocalHelper(transport=httpx.MockTransport(refuse), config={})
        self.assertIsNone(off.rank("saldo", NOTES))

    def test_ranks_with_the_fixed_local_model_without_thinking_and_inside_the_limits(self):
        seen = []
        ready = helper(seen=seen)
        self.assertEqual(ready.rank("como calcular o saldo", NOTES), [1, 0])
        body = seen[0]
        self.assertEqual(body["model"], "qwen3.5:2b-q4_K_M")
        self.assertIs(body["think"], False)
        self.assertEqual(body["options"], {"num_predict": 128, "num_ctx": 4096, "temperature": 0,
                                           "presence_penalty": 0, "top_p": 0.9})
        self.assertFalse(body["format"]["additionalProperties"])
        self.assertEqual(ready.digest(), "abc123")
        ready.rank("como calcular o saldo", NOTES)
        self.assertEqual(len(seen), 1)                      # mesma pergunta não gasta outra inferência

    def test_answers_outside_the_contract_are_abstention(self):
        for bad in ('{"ordem":[2],"motivo":"x"}', '{"ordem":[9]}', '{"ordem":[1,1]}', '{"ordem":[]}',
                    '{"ordem":["1"]}', "claro! a ordem é 2", ""):
            self.assertIsNone(helper(bad).rank("saldo", NOTES), bad)

    def test_missing_model_low_memory_server_error_and_strict_offline_change_nothing(self):
        self.assertIsNone(helper(installed=False).rank("saldo", NOTES))
        self.assertIsNone(helper(free=1.0, loaded=False).rank("saldo", NOTES))
        # É o único modelo do pedido: o passo seguinte o carregaria de qualquer jeito
        only = helper(free=1.0, loaded=False)
        with patch("core.ai_client.local_brain", return_value=f"ollama:{only._tag()}"), \
                patch.object(only, "_load", return_value=True):
            self.assertEqual(only.rank("saldo", NOTES), [1, 0])
        # A memória "ocupada" é o próprio modelo: já carregado, ele responde
        self.assertEqual(helper(free=1.0).rank("saldo", NOTES), [1, 0])
        self.assertIsNone(helper(status=500).rank("saldo", NOTES))
        self.assertIsNone(helper(config={"privacy.offline": True}).rank("saldo", NOTES))
        allowed = helper(config={"privacy.offline": True, "privacy.allow_local_models": True})
        self.assertEqual(allowed.rank("saldo", NOTES), [1, 0])


class InTheSearch(unittest.TestCase):
    rows = [{"title": f"n{i}", "excerpt": "x", "coverage": 0.8, "source": f"{i}.md"} for i in range(4)]

    def test_only_reorders_what_the_search_accepted_and_only_on_a_tie(self):
        with patch.object(local_helper, "_shared", helper('{"ordem":[3,1]}')):
            ordered = knowledge_context._local_order("saldo", list(self.rows))
        self.assertEqual([r["source"] for r in ordered], ["2.md", "0.md", "1.md", "3.md"])
        clear = [{**self.rows[0], "coverage": 1.0}, self.rows[1], {**self.rows[2], "coverage": 0.5}]
        with patch.object(local_helper, "_shared", helper(installed=True, status=500)):
            self.assertEqual(knowledge_context._local_order("saldo", list(clear)), clear)
            self.assertEqual(knowledge_context._local_order("saldo", list(self.rows)), self.rows)


def understood(**fields):
    return json.dumps({"kind": "continue", "target": "web", "task": "", "answer": "", "question": "", **fields},
                      ensure_ascii=False)


class FollowUp(unittest.TestCase):
    def test_a_cold_model_is_loaded_apart_so_giving_up_does_not_abort_it(self):
        paths, resident, release = [], [], threading.Event()

        def handle(request):
            paths.append(request.url.path)
            if request.url.path == "/api/tags":
                return httpx.Response(200, json={"models": [{"name": local_helper.MODEL, "digest": "abc"}]})
            if request.url.path == "/api/generate":                  # a carga, que demora mais que a espera
                release.wait(10)
                resident.append({"name": local_helper.MODEL})
                return httpx.Response(200, json={"done": True})
            if request.url.path == "/api/ps":
                return httpx.Response(200, json={"models": resident})
            line = {"message": {"content": understood()}, "done": True, "prompt_eval_count": 40, "eval_count": 8}
            return httpx.Response(200, content=json.dumps(line).encode() + b"\n")

        cold = local_helper.LocalHelper(transport=httpx.MockTransport(handle), free_gb=lambda: 8.0,
                                        config={"local_helper.enabled": True, "local_helper.roles": ["continuacao"],
                                                "local_helper.load_wait_s": 0.05})
        self.assertIsNone(cold.follow_up("contexto", ["web"]))        # não esperou: o modelo principal responde
        self.assertNotIn("/api/chat", paths)
        release.set()
        cold._loading.join(5)
        self.assertIsNotNone(cold.follow_up("contexto", ["web"]))     # a carga terminou sozinha
        self.assertEqual(paths.count("/api/generate"), 1)

    def test_target_is_a_closed_list_of_what_is_open(self):
        seen = []
        ready = helper(understood(task="clicar no segundo"), seen=seen)
        self.assertEqual(ready.follow_up("contexto", ["web"])["target"], "web")
        self.assertEqual(seen[0]["format"]["properties"]["target"]["enum"], ["web", "none"])
        self.assertIsNone(helper(understood(target="app:outro")).follow_up("contexto", ["web"]))

    def test_each_role_has_its_own_switch(self):
        only_ranking = helper(understood(), config={"local_helper.roles": ["ordenacao"]})
        self.assertIsNone(only_ranking.follow_up("contexto", ["web"]))
        only_following = helper(config={"local_helper.roles": ["continuacao"]})
        self.assertIsNone(only_following.rank("saldo", NOTES))

    def test_the_host_only_accepts_what_it_can_check(self):
        def trusted(said, **fields):
            data = {"kind": "continue", "target": "web", "task": "", **fields}
            return followup._trusted_local(data, followup._norm(said))
        self.assertTrue(trusted("agora abra o segundo", task="na aba aberta, clicar no segundo item"))
        self.assertFalse(trusted("agora abra o segundo", task="na aba aberta, clicar em Jazz suave"))   # trocou o item
        self.assertFalse(trusted("troca o 10h por 11h", task="trocar o horário"))                        # perdeu números
        self.assertFalse(trusted("troque a cor para verde", target="code", task="trocar a cor para verde"))
        self.assertFalse(trusted("apaga essa última parte", kind="new", task="apaga essa última parte"))
        self.assertFalse(trusted("pausa isso aí", kind="question"))                                      # dizia "vou pausar"
        self.assertTrue(trusted("qual era o mais barato?", kind="question"))
        self.assertFalse(trusted("troque algumas coisas", kind="clarify"))
        files = "resultado: metas.txt, resumo.txt"                                                        # citou o nome
        data = {"kind": "continue", "target": "folder", "task": "mostrar os arquivos da lista"}
        self.assertFalse(followup._trusted_local(data, "me mostra o metas", files))
        self.assertTrue(followup._trusted_local({**data, "task": "abrir o metas.txt"}, "me mostra o metas", files))

    def test_a_question_is_not_turned_into_an_action(self):
        click = {"kind": "continue", "target": "web", "task": "clicar no item da loja B com preço R$ 1.450"}
        self.assertFalse(followup._trusted_local(click, followup._norm("e na loja B, quanto era?")))

    def test_what_the_person_quoted_from_the_screen_survives(self):
        items = ("Jazz suave para estudar 3 horas", "Café com jazz ao piano")
        said = followup._norm("o do piano, por favor")
        wrong = {"kind": "continue", "target": "web", "task": "clicar em Jazz suave para estudar 3 horas"}
        self.assertFalse(followup._trusted_local(wrong, said, items=items))
        self.assertTrue(followup._trusted_local({**wrong, "task": "clicar em Café com jazz ao piano"}, said, items=items))


class NewRequest(unittest.TestCase):
    def test_a_new_request_goes_on_with_the_person_s_words(self):
        session = Session()
        session.add_turn("abra o mapa", "abra o mapa", "new", ["WEB"], True)
        session.remember_folder("C:\\Exemplo")
        invented = helper(understood(kind="new", target="none", task="abrir um aplicativo de navegação"))
        with patch.object(local_helper, "get_helper", lambda: invented):
            got = followup.resolve("liga o trânsito", session)
        self.assertEqual((got["kind"], got["task"]), ("new", "liga o trânsito"))


class Dismissal(unittest.TestCase):
    """"deixa pra lá" é conversa: nem o ajudante nem o modelo principal são chamados, e a pergunta pendente cai."""
    def test_giving_up_runs_nothing(self):
        def refuse(system, user):
            raise AssertionError("dispensa não vai a modelo")
        for said in ("deixa pra lá", "deixa, depois eu vejo", "deixa quieto"):
            session = Session()
            session.set_pending("Qual cor?", "troque a cor")
            got = followup.resolve(said, session, llm=refuse)
            self.assertEqual((got["kind"], got["via"], session.pending), ("question", "papo", None), said)
        self.assertFalse(followup._CHAT.match(followup._norm("deixa os botões mais redondos")))


class CommonNouns(unittest.TestCase):
    """"loja B", "banco de dados" e "dá um zoom" não citam app; o nome inteiro continua citando."""
    def test_everyday_words_are_not_app_names(self):
        apps = get_lexicon().apps_in
        for said in ("e na loja B, quanto era?", "adiciona um banco de dados nele", "dá um zoom no mapa"):
            self.assertEqual(apps(said), [], said)
        for said, name in (("abre a loja do windows", "Microsoft Store"), ("abre o zoom", "Zoom")):
            self.assertEqual([meaning for meaning, _ in apps(said)], [name], said)


class ChoosingWithTheConversation(unittest.TestCase):
    def test_the_last_requests_reach_the_choice_and_split_the_cache(self):
        seen = []

        def decide(model, system, said, schema, max_tokens):
            seen.append((system, said))
            return {"quem": "FILE"} if schema is local_helper._ROUTE_SCHEMA else {"fazer": True}

        said = "mudei de ideia, volta o nome dela para Fotos"
        session = Session()
        request = "Renomeia a pasta C:/x/Fotos para Imagens"
        session.add_turn(request, request, "new", agents=["FILE"])
        with patch.object(local_helper, "_decide", decide), patch("core.recall.neighbors", return_value=[]):
            local_helper.local_agent(said, "ollama:teste")
            token = local_helper.talking.set(session.route_turns())
            try:
                self.assertEqual(local_helper.local_agent(said, "ollama:teste"), "FILE")
            finally:
                local_helper.talking.reset(token)
        routes = [text for system, text in seen if system.startswith(local_helper._ROUTE[:40])]
        self.assertEqual(len(routes), 2, "a mesma frase noutra conversa é outra escolha")
        self.assertEqual(routes[0], said, "sem conversa antes, só a fala")
        self.assertIn('"Renomeia a pasta C:/x/Fotos para Imagens" (feito por FILE)', routes[1])
        self.assertTrue(routes[1].endswith(f'Agora: "{said}"'), "a fala nova fica ao lado da conversa")

    def test_a_correction_is_judged_as_an_order_with_what_came_before(self):
        seen = []

        def decide(model, system, said, schema, max_tokens):
            seen.append((system, said))
            return {"fazer": "Antes:" in said}
        with patch.object(local_helper, "_decide", decide), patch.dict(local_helper._ordered, clear=True):
            self.assertFalse(local_helper.orders("não, era pra ser tchau", "ollama:teste"))
            token = local_helper.talking.set((("cria o a.txt escrito oi", "FILE"), ("que horas são?", "conversa")))
            try:
                self.assertTrue(local_helper.orders("não, era pra ser tchau", "ollama:teste"))
            finally:
                local_helper.talking.reset(token)
        self.assertNotIn(local_helper._ORDERS_AFTER, seen[0][0])
        self.assertIn(local_helper._ORDERS_AFTER, seen[1][0])
        self.assertIn('"que horas são?" (respondido em texto)', seen[1][1])

    def test_similar_requests_come_before_the_conversation(self):
        seen = []

        def decide(model, system, said, schema, max_tokens):
            seen.append(system)
            return {"quem": "conversa"}
        near = [{"said": "tchau", "agent": "", "score": 0.53}]
        token = local_helper.talking.set((("cria o a.txt escrito oi", "FILE"),))
        try:
            with patch.object(local_helper, "_decide", decide), patch("core.recall.neighbors", return_value=near):
                local_helper.local_agent("não, era pra ser tchauzinho", "ollama:teste")
        finally:
            local_helper.talking.reset(token)
        self.assertLess(seen[0].index('"tchau" -> conversa'), seen[0].index(local_helper._ROUTE_AFTER))

    def test_a_request_that_failed_does_not_teach_the_route(self):
        """31/12: a pergunta sobre disco falhou uma vez na Janela e passou a ir para lá sem perguntar ao modelo."""
        asked = "quanto espaço livre tem no meu disco?"
        failed = [{"said": asked, "agent": "DESKTOP", "score": 1.0, "worked": False}]
        with patch.object(local_helper, "_decide", return_value={"quem": "conversa"}) as decide, \
                patch("core.recall.neighbors", return_value=failed), \
                patch.dict(local_helper._chosen_agents, clear=True):
            self.assertEqual(local_helper.local_agent(asked, "ollama:teste"), "")
        self.assertNotIn(f'"{asked}" -> DESKTOP', decide.call_args.args[1])

    def test_the_agent_that_plans_blind_gets_a_whole_request(self):
        from agents.maestro import Maestro
        asked = []

        def decide(model, system, said, schema, max_tokens):
            asked.append(said)
            if schema is local_helper._WHOLE_SCHEMA:
                return {"pedido": "abra a calculadora"}
            return {"fazer": True} if schema is local_helper._ORDERS_SCHEMA else {"quem": agent}
        bare, said = Maestro.__new__(Maestro), "acabei fechando, abra novamente"
        for agent, past, expected in (("DESKTOP", (("abra a calculadora", "DESKTOP"),), "abra a calculadora"),
                                      ("DESKTOP", (), said), ("FILE", (("cria o a.txt", "FILE"),), said)):
            token = local_helper.talking.set(past)
            try:
                with patch.object(local_helper, "_decide", decide), patch("core.recall.neighbors", return_value=[]), \
                        patch("core.ai_client.local_brain", return_value="ollama:teste"), \
                        patch.dict(local_helper._chosen_agents, clear=True), patch.dict(local_helper._ordered, clear=True):
                    self.assertEqual(bare._ask(said)["subtasks"][0]["task"], expected, (agent, past))
            finally:
                local_helper.talking.reset(token)
        token = local_helper.talking.set((("abra a calculadora", "DESKTOP"),))
        try:
            with patch.dict(local_helper._completed, clear=True), \
                    patch.object(local_helper, "_decide", side_effect=ValueError("sem JSON")):
                self.assertEqual(local_helper.whole(said, "ollama:teste"), said)
        finally:
            local_helper.talking.reset(token)


class RoutingTheWholeRequest(unittest.TestCase):
    """Conversa, ação e modelo indisponível são saídas diferentes, e nenhuma parte do pedido some no caminho."""

    def setUp(self):
        for cache in (local_helper._chosen_agents, local_helper._ordered, local_helper._split):
            started = patch.dict(cache, clear=True)
            started.start()
            self.addCleanup(started.stop)
        for started in (patch("core.recall.neighbors", return_value=[]),
                        patch("core.ai_client.local_brain", return_value="ollama:teste")):
            started.start()
            self.addCleanup(started.stop)

    def decided(self, agents, steps=(), order=True):
        """agents: {trecho da fala: agente}; vale o primeiro trecho que aparece no pedido."""
        def decide(model, system, said, schema, max_tokens):
            if schema is local_helper._STEPS_SCHEMA:
                return {"tarefas": [{"pedido": text, "quem": agent} for agent, text in steps]}
            if schema is local_helper._ORDERS_SCHEMA:
                return {"fazer": order}
            return {"quem": next((agent for piece, agent in agents.items() if piece in said), "conversa")}
        return patch.object(local_helper, "_decide", decide)

    def test_silence_from_the_model_is_not_conversation(self):
        with patch.object(local_helper, "_decide", side_effect=ConnectionError()):
            self.assertEqual(local_helper.route("abre o paint").kind, "indisponivel")
        with self.decided({}):
            self.assertEqual(local_helper.route("abre o paint").kind, "conversa", "a falha não fica guardada")

    def test_the_planner_says_the_model_did_not_answer(self):
        from agents.maestro import Maestro
        with patch.object(local_helper, "_decide", side_effect=ConnectionError()), \
                patch("core.ollama_server.problem", return_value=""):
            plan = Maestro.__new__(Maestro)._ask("abre o paint")
        self.assertEqual((plan["route"], plan["subtasks"]), ("indisponivel", []))
        self.assertIn("não respondeu", plan["message"])

    def test_two_agents_become_two_steps_with_the_words_of_the_person(self):
        said = "abre a calculadora e cria a pasta viagem"
        with self.decided({"calculadora": "DESKTOP", "pasta": "FILE"},
                          [("DESKTOP", "abre a calculadora"), ("CODE", "cria a pasta viagem")]):
            self.assertEqual(local_helper.route(said).steps,
                             (("DESKTOP", "abre a calculadora"), ("FILE", "cria a pasta viagem")))

    def test_a_split_that_changes_the_request_is_refused(self):
        said = "abre a calculadora e cria a pasta viagem"
        for why, steps in (("perdeu", [("DESKTOP", "abre a calculadora"), ("FILE", "cria a pasta")]),
                           ("inventou", [("DESKTOP", "abre a calculadora"), ("FILE", "cria a pasta viagem nova")]),
                           ("trocou a ordem", [("FILE", "cria a pasta viagem"), ("DESKTOP", "abre a calculadora")])):
            local_helper._split.clear()
            with self.decided({"cria": "FILE", "abre": "DESKTOP"}, steps):
                self.assertEqual(len(local_helper.route(said).steps), 1, why)

    def test_dictated_text_never_becomes_an_order(self):
        for said, inside in (("cria tarefas.txt com: ligar para a Ana, abrir o banco", "abrir o banco"),
                             ('escreve "oi, abrir o banco" no recado.txt', 'abrir o banco" no recado.txt')):
            first = said.split(", abrir")[0]
            with self.decided({"abrir o banco": "WEB", first[:6]: "FILE"}, [("FILE", first), ("WEB", inside)]):
                self.assertEqual(len(local_helper.route(said).steps), 1, said)

    def test_searching_to_save_stays_with_who_saves(self):
        said = "pesquisa os feriados e salva em feriados.txt"
        with self.decided({"pesquisa": "WEB", "salva": "FILE"},
                          [("WEB", "pesquisa os feriados"), ("FILE", "salva em feriados.txt")]):
            self.assertEqual([agent for agent, _ in local_helper.route(said).steps], ["FILE"])

    def test_a_question_for_the_web_is_only_read(self):
        from agents.maestro import Maestro
        with self.decided({"dólar": "WEB"}, order=False):
            sub = Maestro.__new__(Maestro)._ask("quanto tá o dólar hoje?")["subtasks"][0]
        self.assertEqual(sub["params"], {"action_type": "research", "query": "quanto tá o dólar hoje"})

    def test_a_question_about_what_was_just_shown_stays_here(self):
        """02/01: "qual é o maior deles?", depois da lista de arquivos, era reescrita e ia para a busca na internet."""
        for past, said, kind in (
                ((("quais arquivos mais pesados", "conversa"),), "qual é o maior deles?", "conversa"),
                ((("quais arquivos mais pesados", "conversa"),), "quanto tá o dólar agora?", "acao"),
                ((("quem é o presidente da França?", "WEB"),), "quantos anos ele tem?", "acao"),
                ((), "quanto eles cobram de frete nos Correios?", "acao")):
            token = local_helper.talking.set(past)
            try:
                with self.decided({}, order=False), patch.object(local_helper, "_public_and_changing", return_value=True):
                    self.assertEqual(local_helper.route(said).kind, kind, said)
            finally:
                local_helper.talking.reset(token)

    def test_what_was_found_is_what_gets_written(self):
        from agents.maestro import Maestro
        with self.decided({"cotação": "WEB", "bloco": "DESKTOP"},
                          [("WEB", "pesquisa a cotação do euro"), ("DESKTOP", "escreve no bloco de notas")]), \
                patch("agents.desktop_agent._dictated", return_value=""):
            web, desk = Maestro.__new__(Maestro)._ask("pesquisa a cotação do euro e escreve no bloco de notas")["subtasks"]
        self.assertEqual(web["params"]["action_type"], "research")
        self.assertEqual((desk["depends_on"], desk["params"]["text"]), (1, "{output_summary_1}"))

    def test_the_order_itself_is_not_dictated_text(self):
        """31/12: o modelo devolvia o comando inteiro, e "escreve no bloco de notas" ia parar dentro da janela."""
        import json as js
        from agents import desktop_agent
        for said, copied, expected in (("escreve no bloco de notas", "escreve no bloco de notas", ""),
                                       ("escreve oi mundo no bloco de notas", "oi mundo", "oi mundo")):
            with patch.object(desktop_agent, "get_client") as client:
                client.return_value.message.return_value = js.dumps({"texto": copied})
                self.assertEqual(desktop_agent._dictated(said), expected, said)

    def test_an_open_app_only_gets_what_is_its_own(self):
        from types import SimpleNamespace
        from agents.maestro import continue_plan
        session = SimpleNamespace(target=lambda key: {"key": key})
        with self.decided({"música": "DESKTOP", "gmail": "WEB"},
                          [("DESKTOP", "pausa a música"), ("WEB", "abre o gmail")]):
            self.assertIsNone(continue_plan("pausa a música e abre o gmail", "continue", "app:spotify", session))
            self.assertIsNotNone(continue_plan("pausa a música", "continue", "app:spotify", session))

    def test_a_learned_search_does_not_swallow_the_second_order(self):
        from core.learned_plans import extract
        self.assertNotEqual(extract("pesquisa bolo no google")[0], extract("pesquisa bolo e salva em bolo.txt no google")[0])
        self.assertEqual(extract("pesquisa bolo no google")[0], extract("pesquisa pão de queijo no google")[0])

    def test_the_reader_only_searches_what_the_person_said(self):
        from core.automation import AutomationEngine
        said = "quanto tá o dólar hoje?"
        self.assertTrue(AutomationEngine._own_words("quanto tá o dólar hoje", said))
        for other in ("", "senha do banco", "quanto tá o dólar hoje e o saldo", None):
            self.assertFalse(AutomationEngine._own_words(other, said), other)
        self.assertFalse(AutomationEngine._own_words("tem recado no meu gmail", "tem recado no meu gmail?"))


class FilesAreNotWindows(unittest.TestCase):
    def test_a_cited_file_without_a_program_does_not_go_to_the_window_agent(self):
        """31/12: "transforma o letra.txt em mp3" ia para a Janela, que planejava dez cliques às cegas."""
        import tempfile
        from pathlib import Path
        from core import installed_apps
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "letra.txt")
            path.write_text("la", encoding="utf-8")
            for said, apps, agent in ((f"transforma o {path} em mp3", [("Audacity", "a")], "FILE"),
                                      (f"abre o {path} no audacity", [("Audacity", "a")], "DESKTOP"),
                                      (f"transforma o {path} em mp3", None, "DESKTOP"),
                                      (f"transforma o {path.with_name('nada.txt')} em mp3", [("Audacity", "a")], "DESKTOP")):
                source = installed_apps.Catalog(loader=lambda found=apps: found or [])
                with self.subTest(said=said, apps=apps), patch.dict(local_helper._chosen_agents, clear=True), \
                     patch("core.recall.neighbors", return_value=[]), \
                     patch.object(installed_apps, "_catalog", source), \
                     patch.object(local_helper, "_decide", return_value={"quem": "DESKTOP"}):
                    self.assertEqual(local_helper._choose(("ollama:x", said, ())), agent)


class AnsweringTheWholeRequest(unittest.TestCase):
    """Pedido separado por agente: a resposta fala de cada parte, com o estado dela."""
    ASKED = ["abre a calculadora", "cria a pasta viagem", "abre o gmail"]

    def test_each_part_is_told_with_its_own_state(self):
        from core.composed_runtime import StageOutcome
        from desktop.controller_reply import part_finished, whole_reply
        turn = {"say": "Pronto, Calculadora está aberto."}
        part_finished(turn, 0, None)
        part_finished(turn, 1, StageOutcome.FAILED, "❌ Já existe uma pasta com esse nome.")
        text = whole_reply(turn, self.ASKED)
        self.assertEqual(text.splitlines(), [
            "- Pronto, Calculadora está aberto.",
            "- Cria a pasta viagem: não consegui concluir. Já existe uma pasta com esse nome.",
            "- Não cheguei a fazer: abre o gmail."])

    def test_unproven_is_not_told_as_failure(self):
        from core.composed_runtime import StageOutcome
        from desktop.controller_reply import part_finished, whole_reply
        turn = {"say": "Cliquei, mas não consegui conferir."}
        part_finished(turn, 0, StageOutcome.HALTED)
        self.assertIn("cliquei, mas não consegui conferir", whole_reply(turn, self.ASKED))
        self.assertNotIn("não consegui concluir", whole_reply(turn, self.ASKED).lower())

    def test_the_writer_knows_what_nobody_checked(self):
        from core.reply import compose
        asked = []

        def llm(system, user):
            asked.append(user)
            return "ok"
        for state, expected in (("executado", "CONFERIDO: não"), ("conferido", "CONFERIDO: sim")):
            compose("abre o x", "abre o x", "feito", True, llm=llm, state=state)
            self.assertIn(expected, asked[-1])


if __name__ == "__main__":
    unittest.main()
