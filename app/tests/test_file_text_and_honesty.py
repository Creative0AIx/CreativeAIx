"""Teste no app de 25/12/2026: criar arquivo virava "criar pasta", e alterar ou apagar terminava em "feito" só
listando. Nada aqui chama modelo."""
import os
import tempfile
import unittest
from unittest.mock import Mock

from agents.file_agent import FileAgent, _NOT_DONE
from core import file_contracts
from core.automation import AutomationEngine



def step(action, **params):
    return {"action": action, "params": params}


class TextFile(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = os.path.realpath(tmp.name)
        self.path = os.path.join(self.ws, "recados.txt")
        self.engine = AutomationEngine.__new__(AutomationEngine)
        self.engine.dry_run = False

    def test_writes_once_and_never_overwrites(self):
        params = {"path": self.path, "content": "reunião sexta às 10h"}
        first = self.engine._create_text_file(params)
        self.assertTrue(first["success"])
        with open(self.path, encoding="utf-8") as stream:
            self.assertEqual(stream.read(), "reunião sexta às 10h")
        second = self.engine._create_text_file({**params, "content": "outra"})
        self.assertFalse(second["success"])
        with open(self.path, encoding="utf-8") as stream:
            self.assertEqual(stream.read(), "reunião sexta às 10h")

    def test_contract_refuses_scripts_and_outside_paths(self):
        ok = [step("create_text_file", path=self.path, content="x")]
        self.assertEqual(file_contracts.validate(ok, [self.ws]), "")
        for bad in (os.path.join(self.ws, "a.bat"), os.path.join(self.ws, "a.ps1"), r"C:\Windows\a.txt"):
            self.assertTrue(file_contracts.validate([step("create_text_file", path=bad, content="x")], [self.ws]))


class Honesty(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = os.path.realpath(tmp.name)
        self.agent = FileAgent()
        self.agent._call_and_validate = Mock(side_effect=AssertionError("não deveria chamar o modelo"))

    def plan(self, text):
        return self.agent.plan(text)

    def test_delete_without_confirmation_says_nothing_was_deleted(self):
        plan = self.plan(f'apaga o arquivo recados.txt da pasta "{self.ws}"')
        self.assertEqual(plan["steps"], [])
        self.assertIn("nada foi apagado", plan["error"])
        self.assertTrue(plan["final"])          # recusa é a resposta: sem sugerir outro modelo
        self.assertIn("confirmo", plan["error"])

    def test_whole_folder_is_refused_without_offering_confirmation(self):
        plan = self.plan(f'confirmo apaga a pasta "{self.ws}"')
        self.assertEqual(plan["steps"], [])
        self.assertNotIn("confirmo", plan["error"])

    def test_everything_else_is_done_looking_at_each_result(self):
        """Ler, calcular e gravar no mesmo pedido virava só a leitura; agora o laço decide vendo cada resultado."""
        listing = [step("list_files", path=self.ws)]
        for said in (f'leia o arquivo recados.txt da pasta "{self.ws}"', f'muda o aluguel para 1300 na pasta "{self.ws}"'):
            self.assertEqual([s["action"] for s in self.plan(said)["steps"]], ["work_task"], said)
        self.agent._call_and_validate = Mock(return_value={"ok": True, "steps": listing, "reason": ""})
        ahead = self.agent.plan_ahead(said)                # sem tela: só listar não cumpre um pedido de mudança
        self.assertEqual((ahead["steps"], ahead["error"]), ([], _NOT_DONE))
