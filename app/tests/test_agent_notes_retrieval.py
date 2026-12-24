"""Cada agente recebe, antes de responder, a nota de fábrica do assunto pedido (vault do app, sem camada pessoal)."""
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]

# (agente, pedido, nota que precisa chegar ao contexto daquele agente)
CASES = (
    ("MAESTRO", "o que eu anotei no diário sobre a reunião", "Buscar informação no Creative AIx"),
    ("CODE", "como proteger o login contra injeção de sql", "Noções de SQL e bancos de dados"),
    ("CODE", "arquitetura em camadas para um sistema de pedidos", "Noções de arquitetura de software"),
    ("DESKTOP", "estou sem internet, o wifi não conecta", "Noções de rede e internet no Windows"),
    ("DESKTOP", "atualizar os programas com winget", "Comandos PowerShell - Windows"),
    ("FILE", "apaguei um arquivo sem querer, como recuperar", "Recuperar arquivo apagado"),
    ("DATA", "qual a diferença entre margem e markup", "Noções de finanças"),
    ("WEB", "recebi um link pedindo minha senha, é golpe?", "Noções de privacidade e golpes na web"),
)


class EveryAgentReadsItsNotes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import core.brain as brain_module
        import core.lexicon as lexicon
        from core.brain import Brain
        cls.brain = Brain(vault_path=str(REPO / "vault"))
        assert cls.brain.store.personal is None
        cls.patch = patch.object(brain_module, "get_brain", return_value=cls.brain)
        cls.patch.start()
        cls.lexicon = lexicon
        lexicon._instance = None

    @classmethod
    def tearDownClass(cls):
        cls.patch.stop()
        cls.lexicon._instance = None
        cls.brain.store.close()

    def test_the_subject_note_reaches_the_prompt(self):
        for agent, task, note in CASES:
            with self.subTest(agent=agent, task=task):
                sources = self.brain.context_packet(agent, task).sources
                self.assertTrue(any(note in source for source in sources), sources)

    def test_planning_guide_is_never_empty_for_an_agent(self):
        from agents.base_agent import brain_guide
        for agent in ("MAESTRO", "WEB", "DESKTOP", "CODE", "DATA", "FILE"):
            with self.subTest(agent=agent):
                guide = brain_guide(agent, "organizar o trabalho de hoje")
                self.assertIn("DIRECAO DO SEGUNDO CEREBRO", guide)


if __name__ == "__main__":
    unittest.main()
