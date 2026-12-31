"""Agentes persistentes do Lab (core/agent_profiles.py): continuidade, separação entre agentes e ferramentas."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from core import agent_profiles as profiles
from core import session as session_mod
from core.session import Session
from tests.test_chat_agent import FakeClient, config, reply, text, tool

APP = Path(__file__).resolve().parent.parent


def draft(**values):
    data = {"name": "Revisor de contratos", "goal": "Revisar contratos e apontar riscos",
            "instructions": "Responda em tópicos.", "icon": "art:FILE", "color": "teal", "tools": ["FILE"]}
    return {**data, **values}


class Store(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for target, name, value in ((profiles, "AGENTS_DIR", self.root / "agents"),
                                    (session_mod, "SESSIONS_DIR", self.root / "sessions")):
            patcher = patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def conversation(self, agent_id, said="guarde o prazo de 30 dias"):
        session = Session()
        session.agent_id = agent_id
        session.add_turn(said, said, "question", [], True, "Anotado.")
        session.save()
        return session


class ProfileStore(Store):
    def test_identity_memory_and_conversation_survive_a_new_process(self):
        agent = profiles.save(draft())
        profiles.memory_change(agent["id"], "add", text="O cliente é a Acme.")
        conversation = self.conversation(agent["id"])
        code = ("import json, sys; from pathlib import Path\n"
                "from core import agent_profiles as p, session as s\n"
                "p.AGENTS_DIR, s.SESSIONS_DIR = Path(sys.argv[1]), Path(sys.argv[2])\n"
                "agent = p.get(sys.argv[3]); again = s.Session()\n"
                "again.load(s.Session.read_saved(sys.argv[4]))\n"
                "print(json.dumps([agent['name'], agent['icon'], [m['text'] for m in agent['memory']],\n"
                "                  again.agent_id, again.turns[0].said, again.context_block()]))")
        out = subprocess.run([sys.executable, "-c", code, str(profiles.AGENTS_DIR), str(session_mod.SESSIONS_DIR),
                              agent["id"], conversation.id], cwd=str(APP), capture_output=True, encoding="utf-8",
                             env={**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": str(APP)}, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        name, icon, memory, owner, said, context = json.loads(out.stdout)
        self.assertEqual([name, icon, memory, owner, said],
                         ["Revisor de contratos", "art:FILE", ["O cliente é a Acme."], agent["id"],
                          "guarde o prazo de 30 dias"])
        self.assertIn("O cliente é a Acme.", context)

    def test_one_agent_never_receives_the_memory_of_another(self):
        first = profiles.save(draft())
        second = profiles.save(draft(name="Assistente de viagens", goal="Planejar viagens da pessoa"))
        profiles.memory_change(first["id"], "add", text="O cliente é a Acme.")
        self.assertNotIn("Acme", profiles.prompt_block(second["id"]))
        self.assertNotIn("Acme", self.conversation(second["id"]).context_block())
        self.assertNotIn("Acme", Session().context_block())
        rows = {r["agent_id"] for r in Session.list_saved()}
        self.assertEqual(rows, {second["id"]})

    def test_memory_can_be_corrected_and_deleted_and_refuses_keys(self):
        agent = profiles.save(draft())
        item = profiles.memory_change(agent["id"], "add", text="Prazo: 30 dias")["memory"][0]
        profiles.memory_change(agent["id"], "edit", item["id"], "Prazo: 45 dias")
        self.assertIn("45 dias", profiles.prompt_block(agent["id"]))
        self.assertNotIn("30 dias", profiles.prompt_block(agent["id"]))
        self.assertEqual(profiles.memory_change(agent["id"], "remove", item["id"])["memory"], [])
        with self.assertRaises(ValueError):
            profiles.memory_change(agent["id"], "add", text="chave sk-ant-" + "a1b2c3d4" * 4)

    def test_editing_the_profile_keeps_memory_and_cannot_invent_tools(self):
        agent = profiles.save(draft())
        profiles.memory_change(agent["id"], "add", text="O cliente é a Acme.")
        updated = profiles.save({**draft(name="Revisor"), "id": agent["id"], "memory": [], "created": 0})
        self.assertEqual((updated["name"], len(updated["memory"]), updated["created"]),
                         ("Revisor", 1, agent["created"]))
        for bad in (draft(tools=["EXTCODE"]), draft(icon="art:ROOT"), draft(color="red"), draft(name="x")):
            with self.assertRaises(ValueError):
                profiles.save(bad)

    def test_unreadable_or_newer_files_are_reported_and_left_untouched(self):
        profiles.save(draft())
        newer = profiles.AGENTS_DIR / "0123456789ab.json"
        newer.write_text(json.dumps({"version": 2, "id": "0123456789ab", "extra": True}), encoding="utf-8")
        (profiles.AGENTS_DIR / "abcdefabcdef.json").write_text("{quebrado", encoding="utf-8")
        before = newer.read_bytes()
        agents, unreadable = profiles.list_agents()
        self.assertEqual((len(agents), unreadable), (1, 2))
        with self.assertRaises(ValueError):
            profiles.save({**draft(), "id": "0123456789ab"})
        self.assertEqual(newer.read_bytes(), before)
        self.assertEqual(profiles.allowed_tools("0123456789ab"), frozenset())

    def test_deleting_keeps_a_copy_and_the_old_conversation_gets_no_tools(self):
        agent = profiles.save(draft())
        conversation = self.conversation(agent["id"])
        profiles.delete(agent["id"])
        self.assertTrue((profiles.AGENTS_DIR / "_excluidos" / f"{agent['id']}.json").is_file())
        self.assertEqual(profiles.list_agents(), ([], 0))
        self.assertIsNotNone(Session.read_saved(conversation.id))
        self.assertEqual(profiles.allowed_tools(agent["id"]), frozenset())
        self.assertIn("não existe mais", profiles.refusal(agent["id"], ["FILE"]))
        self.assertIsNone(profiles.allowed_tools(""))

    def test_a_lab_draft_becomes_an_agent_and_the_note_stays(self):
        note = ('---\ntipo: agente-rascunho\nbase: DATA\ncor: violet\nforma: companion\ncriado: 2026-12-01\n---\n'
                '# Analista\n\n## Papel\nAnalisar planilhas de vendas\n\n## Ferramentas (agente base)\nDATA\n\n'
                '## Instruções\nMostre os totais primeiro.\n')
        store = Mock(layer_of=Mock(return_value="pessoal"), read=Mock(return_value=note))
        agent = profiles.from_draft(store, "10 Agentes/Rascunhos/analista.md")
        self.assertEqual((agent["name"], agent["goal"], agent["instructions"], agent["icon"], agent["color"],
                          agent["tools"]),
                         ("Analista", "Analisar planilhas de vendas", "Mostre os totais primeiro.", "art:DATA",
                          "violet", ["DATA"]))
        store.write.assert_not_called()
        with self.assertRaises(ValueError):
            profiles.from_draft(store, "../fora.md")


class ResourcesModelAndSharing(Store):
    def setUp(self):
        super().setUp()
        from core import chat_tools
        # A pasta temporária fica em AppData, protegida de verdade; aqui ela faz o papel de uma pasta comum
        patcher = patch.object(chat_tools, "DENIED_DIRS", chat_tools.DENIED_DIRS - {"appdata"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def folder(self, name, *files):
        path = self.root / name
        path.mkdir()
        for file in files:
            (path / file).write_text("conteudo", encoding="utf-8")
        return str(path.resolve())

    def test_old_profiles_load_without_the_new_fields_and_nothing_is_restricted(self):
        agent = profiles.save(draft())
        path = profiles.AGENTS_DIR / f"{agent['id']}.json"
        stored = json.loads(path.read_text(encoding="utf-8"))
        for key in ("model", "folders", "shares"):
            del stored[key]
        path.write_text(json.dumps(stored), encoding="utf-8")
        loaded = profiles.get(agent["id"])
        self.assertEqual((loaded["model"], loaded["folders"], loaded["shares"]), ("", [], []))
        self.assertIsNone(profiles.folders_of(agent["id"]))
        self.assertEqual(profiles.status(loaded), {"state": "pronto", "problems": []})

    def test_folders_limit_the_file_tool_and_the_conversation(self):
        from core.file_contracts import AGENT_ROOTS, validate
        inside, outside = self.folder("contratos", "a.txt"), self.folder("outra", "b.txt")
        agent = profiles.save(draft(folders=[inside]))

        def check(path):
            return validate([{"action": "read_file", "params": {"path": path}}], [inside, outside])

        token = AGENT_ROOTS.set(profiles.folders_of(agent["id"]))
        try:
            self.assertEqual(check(os.path.join(inside, "a.txt")), "")
            self.assertIn("pastas autorizadas", check(os.path.join(outside, "b.txt")))
        finally:
            AGENT_ROOTS.reset(token)
        self.assertEqual(check(os.path.join(outside, "b.txt")), "")
        session = Session()
        session.agent_id = agent["id"]
        from agents.chat_agent import ChatAgent
        client = FakeClient(reply(tool("ler_arquivo", {"caminho": os.path.join(outside, "b.txt")})),
                            reply(text("Não posso ler essa pasta.")))
        ChatAgent(client=client, config=config()).respond(f'leia "{outside}\\b.txt"', session)
        self.assertIn("fora das pastas liberadas", client.calls[1]["messages"][-1]["content"][0]["content"])

    def test_every_action_of_the_agent_runs_with_its_folders_and_releases_them_after(self):
        from core.file_contracts import AGENT_ROOTS
        from core.task_ledger import TaskLedger
        from tests.test_task_ledger import ControllerIntegration
        inside = self.folder("contratos")
        agent = profiles.save(draft(folders=[inside]))
        new_session, seen = Session, []

        def owned():
            session = new_session()
            session.agent_id = agent["id"]
            return session

        def step(action, params):
            seen.append(AGENT_ROOTS.get())
            return {"success": True}

        with patch("core.session.Session", owned):
            ran = ControllerIntegration("run_task").run_task([{"success": True}], TaskLedger(self.root / "ledger"),
                                                             domain="FILE", execute_step=step)
        self.assertEqual(seen, [(inside,)])
        self.assertIn(agent["name"], ran.engine.agent_note)        # quem ele é também chega ao laço (core/work_loop)
        self.assertIsNone(AGENT_ROOTS.get())

    def test_folder_that_disappears_blocks_instead_of_opening_everything(self):
        inside = self.folder("temporaria")
        agent = profiles.save(draft(folders=[inside]))
        os.rmdir(inside)
        self.assertEqual(profiles.folders_of(agent["id"]), ())
        self.assertEqual(profiles.folders_of("0" * 12), ())
        self.assertEqual(profiles.status(profiles.get(agent["id"]))["state"], "atencao")

    def test_only_real_and_unprotected_folders_can_be_authorized(self):
        for bad in (str(self.root / "nao-existe"), "relativa", "\\\\servidor\\pasta", Path(self.root).anchor):
            with self.subTest(folder=bad), self.assertRaises(ValueError):
                profiles.save(draft(folders=[bad]))
        secret = self.root / ".ssh"
        secret.mkdir()
        with self.assertRaises(ValueError):
            profiles.save(draft(folders=[str(secret)]))

    def test_memory_is_shared_only_when_the_person_chooses_and_only_one_way(self):
        first = profiles.save(draft())
        profiles.memory_change(first["id"], "add", text="O cliente é a Acme.")
        second = profiles.save(draft(name="Assistente de viagens", goal="Planejar viagens da pessoa",
                                     shares=[first["id"]]))
        block = profiles.prompt_block(second["id"])
        self.assertIn("compartilhada pela pessoa", block)
        self.assertIn("O cliente é a Acme.", block)
        profiles.memory_change(second["id"], "add", text="Voa pela manhã.")
        profiles.memory_change(second["id"], "add", text="o cliente é a ACME")
        self.assertEqual(profiles.prompt_block(second["id"]).casefold().count("o cliente é a acme"), 1)
        with self.assertRaises(ValueError):
            profiles.memory_change(second["id"], "add", text="  Voa  pela manhã ")
        self.assertNotIn("Voa pela manhã.", profiles.prompt_block(first["id"]))
        with self.assertRaises(ValueError):
            profiles.save({**second, "shares": [second["id"]]})
        profiles.delete(first["id"])
        self.assertNotIn("Acme", profiles.prompt_block(second["id"]))
        self.assertEqual(profiles.status(profiles.get(second["id"]))["state"], "atencao")

    def test_each_agent_answers_with_its_own_model(self):
        with self.assertRaises(ValueError):
            profiles.save(draft(model="modelo qualquer"))
        agent = profiles.save(draft(model="claude-haiku-5-5"))
        self.assertEqual(profiles.model_of(agent["id"]), "claude-haiku-5-5")
        self.assertEqual(profiles.model_of(""), "")


class SameChoicesAsTheScreen(unittest.TestCase):
    def test_icons_and_colors_match_the_interface(self):
        ui = APP.parent / "ui" / "src" / "lib"
        custom = (ui / "agentCustomization.ts").read_text(encoding="utf-8")
        colors = custom.split("export const AGENT_COLOR_PRESETS")[1].split("] as const")[0]
        # oferecidos na tela + antigos que a tela ainda aceita em perfis salvos
        art = custom.split("export const ART_AGENTS = [")[1].split("]")[0]
        art += custom.split("const OLD_ART = [")[1].split("]")[0]
        self.assertEqual(sorted(profiles.COLORS), sorted(re.findall(r'id: "(\w+)"', colors)))
        expected = [f"art:{a}" for a in re.findall(r'"(\w+)"', art)]
        self.assertEqual(sorted(profiles.ICONS), sorted(expected))
        # o mascote de quem usava a esfera e a contagem de peças aceita são os mesmos dos dois lados
        mascot = (ui / "mascot.ts").read_text(encoding="utf-8")
        self.assertIn(f'"{profiles.PLAIN}"', mascot)
        parts = len(re.findall(r"^  \{ key: ", mascot, re.MULTILINE))
        self.assertEqual(parts, len(profiles.PLAIN.split(".")))
        self.assertTrue(profiles._MODULAR.fullmatch(profiles.PLAIN))


class OldVisuals(Store):
    def test_the_sphere_and_old_shapes_become_the_plain_mascot_without_losing_the_rest_of_the_profile(self):
        for icon in ("form:orb", "form:capsule"):
            with self.subTest(icon=icon):
                self.check_old_icon(icon)

    def check_old_icon(self, icon):
        saved = profiles.save(draft(instructions="Responda em tópicos."))
        path = profiles.AGENTS_DIR / f"{saved['id']}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["icon"] = icon                                             # como ficou salvo antes
        data["memory"] = [{"id": "m1", "text": "O prazo é de 30 dias."}]
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

        again = profiles.get(saved["id"])

        self.assertEqual(again["icon"], profiles.PLAIN)
        for key in ("name", "goal", "instructions", "color", "tools"):
            self.assertEqual(again[key], saved[key])
        self.assertEqual(again["memory"], data["memory"])

    def test_own_color_is_kept_as_lowercase_hex_and_text_is_refused(self):
        self.assertEqual(profiles.save(draft(color="#1F7A4A"))["color"], "#1f7a4a")
        for bad in ("verde", "#12", "#gggggg", None):
            with self.assertRaises(ValueError):
                profiles.save(draft(color=bad))


class ToolLimits(Store):
    def chat(self, client):
        from agents.chat_agent import ChatAgent
        agent = ChatAgent(client=client, config=config())
        agent.system_prompt = lambda: "SYSTEM"
        agent.vault_context = False
        return agent

    def offered(self, session):
        client = FakeClient(reply(text("ok")))
        self.chat(client).respond(f"analise {self.root}", session)
        return {t.get("name") for t in client.calls[0]["tools"]}, client

    def test_the_conversation_only_offers_the_tools_of_its_agent(self):
        files = profiles.save(draft())
        silent = profiles.save(draft(name="Só conversa", tools=[]))
        normal, _ = self.offered(Session())
        session = Session()
        session.agent_id = files["id"]
        with_files, client = self.offered(session)
        session.agent_id = silent["id"]
        with_nothing, _ = self.offered(session)
        self.assertIn("ler_arquivo", with_files)
        self.assertIn("executar_no_computador", with_files)
        self.assertFalse(with_files & {"tarefas_recentes", "consultar_mcp", "pesquisar_na_web", "ler_pagina_web",
                                       "web_search"})
        self.assertFalse(with_nothing & {"ler_arquivo", "listar_pasta", "executar_no_computador",
                                         "abrir_no_computador", "tarefas_recentes", "buscar_no_cerebro"})
        self.assertIn("buscar_no_cerebro", normal)
        self.assertGreater(len(normal), len(with_files))
        self.assertIn("Revisor de contratos", json.dumps(client.calls[0]["messages"], ensure_ascii=False, default=str))

    def test_the_brain_is_only_consulted_when_the_agent_has_it(self):
        for tools_, expected in (([], False), (["BRAIN"], True)):
            owner = profiles.save(draft(name=f"Agente {len(tools_)}", tools=tools_))
            session = Session()
            session.agent_id = owner["id"]
            client = FakeClient(reply(text("ok")))
            chat = self.chat(client)
            chat.vault_context = chat.context_hybrid = True
            with patch("core.brain.get_brain") as brain:
                brain.return_value.find_references.return_value = []
                brain.return_value.knowledge_packet.return_value = None
                chat.respond("o que diz a minha nota?", session)
            self.assertEqual(brain.return_value.find_references.called, expected, tools_)
            offered = {t.get("name") for t in client.calls[0]["tools"]}
            self.assertNotIn("executar_no_computador", offered)        # só Cérebro não executa nada

    def test_a_tool_the_model_asks_for_anyway_is_refused(self):
        silent = profiles.save(draft(name="Só conversa", tools=[]))
        session = Session()
        session.agent_id = silent["id"]
        client = FakeClient(reply(tool("executar_no_computador", {"pedido": "apagar a pasta"})),
                            reply(text("Não tenho essa ferramenta.")))
        with patch("agents.chat_agent.app_context", return_value=""):
            result = self.chat(client).respond("apague a pasta", session)
        self.assertEqual(result.kind, "answer")
        self.assertTrue(client.calls[1]["messages"][-1]["content"][0]["is_error"])

    def test_the_executor_refuses_a_plan_outside_the_agent_tools(self):
        from core.task_ledger import TaskLedger
        from tests.test_task_ledger import ControllerIntegration
        agent = profiles.save(draft())
        harness = ControllerIntegration("run_task")
        new_session = Session

        def owned():
            session = new_session()
            session.agent_id = agent["id"]
            return session

        for domain, runs in (("DESKTOP", False), ("FILE", True)):
            ledger = TaskLedger(self.root / f"ledger-{domain}")
            with patch("core.session.Session", owned):
                controller = harness.run_task([{"success": True}], ledger, domain=domain)
            self.assertEqual(controller.engine.execute.called, runs, domain)
            controller._brain.write_plan.assert_not_called()          # nada da conversa do agente vai para o
            controller._brain.finish.assert_not_called()              # Cérebro geral


class BridgeAndConversations(Store):
    def controller(self):
        from tests.test_conversation_persistence import _controller
        return _controller(Session())

    def bridge(self):
        from desktop.bridge_core import BridgeCore
        bridge = BridgeCore.__new__(BridgeCore)
        bridge._controller = self.controller()
        return bridge

    def test_create_talk_leave_and_come_back(self):
        bridge = self.bridge()

        def call(**payload):
            with patch("desktop.controller.bus.emit"):
                return json.loads(bridge.agentProfiles(json.dumps(payload)))

        agent = call(action="save", agent=draft())["agent"]
        opened = call(action="converse", id=agent["id"])["conversation"]
        self.assertEqual(opened["agent_id"], agent["id"])
        session = bridge._controller.session
        session.add_turn("oi", "oi", "question", [], True, "Olá.")
        session.save()
        with patch("desktop.controller.bus.emit"):
            bridge._controller.new_session()
        self.assertEqual(bridge._controller.session.agent_id, "")
        rows = call(action="conversations", id=agent["id"])["items"]
        self.assertEqual([r["id"] for r in rows], [opened["id"]])
        again = call(action="converse", id=agent["id"], session=opened["id"])["conversation"]
        self.assertEqual(again["turns"][0]["said"], "oi")
        self.assertEqual(call(action="current")["agent"]["name"], "Revisor de contratos")

    def test_an_agent_cannot_open_the_conversation_of_another(self):
        bridge = self.bridge()
        first = profiles.save(draft())
        second = profiles.save(draft(name="Outro agente"))
        theirs = self.conversation(second["id"])
        out = json.loads(bridge.agentProfiles(json.dumps({"action": "converse", "id": first["id"],
                                                          "session": theirs.id})))
        self.assertFalse(out["ok"])
        self.assertEqual(bridge._controller.session.agent_id, "")

    def test_delete_needs_confirmation_and_the_method_is_closed_to_mcp(self):
        from desktop.mcp_gateway import AUTHORITY, READ, SENSITIVE, WRITE
        bridge = self.bridge()
        agent = profiles.save(draft())
        out = json.loads(bridge.agentProfiles(json.dumps({"action": "delete", "id": agent["id"]})))
        self.assertFalse(out["ok"])
        self.assertIsNotNone(profiles.get(agent["id"]))
        self.assertIn("agentProfiles", AUTHORITY)
        self.assertNotIn("agentProfiles", READ | SENSITIVE | WRITE)


if __name__ == "__main__":
    unittest.main()
