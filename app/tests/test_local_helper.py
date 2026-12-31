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
        self.assertIsNone(helper(free=1.0).rank("saldo", NOTES))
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
            with patch.object(local_helper, "_decide", side_effect=ValueError("sem JSON")):
                self.assertEqual(local_helper.whole(said, "ollama:teste"), said)
        finally:
            local_helper.talking.reset(token)


if __name__ == "__main__":
    unittest.main()
