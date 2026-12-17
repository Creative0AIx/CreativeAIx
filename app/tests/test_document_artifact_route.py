"""Avaliação paga de 16/12/2026: no caminho headless o Maestro mandava pedidos de docx/pdf/markdown ao agente de
Arquivos, que não propõe passo nenhum (POL-000). A regra do app de desktop agora vale para os dois caminhos."""
import unittest
from types import SimpleNamespace

from core.document_artifact import artifact_route


class ArtifactRouteTests(unittest.TestCase):
    def test_explicit_format_goes_to_the_agent_that_produces_it(self):
        self.assertEqual(artifact_route('Crie um documento Word na pasta "C:/x" com o título "A"')["subtasks"][0]["agent"], "CODE")
        self.assertEqual(artifact_route('Crie uma planilha Excel na pasta "C:/x" com Ana 8')["subtasks"][0]["agent"], "DATA")
        self.assertIsNone(artifact_route("abre o bloco de notas"))

    def test_request_that_reads_a_source_keeps_the_maestro(self):
        self.assertIsNone(artifact_route('Leia "C:/x/a.txt" e crie um documento Markdown na pasta "C:/x"',
                                         sources=("C:/x/a.txt",)))

    def test_headless_uses_the_route_without_asking_the_maestro(self):
        from core.headless import compile_goal
        asked = []
        maestro = SimpleNamespace(analyze=lambda goal, conversation="": asked.append(goal) or {})
        planned = []
        agents = {"CODE": SimpleNamespace(plan=lambda sub, context="": planned.append(sub["agent"]) or {"steps": []})}
        budget = SimpleNamespace(usd=1.0, calls_limit=5)
        try:
            compile_goal('Crie um PDF na pasta "C:/x" com o título "Proposta"', "s", budget=budget,
                         allow_models=True, maestro=maestro, agents=agents)
        except Exception:
            pass                                    # o plano do agente falso é vazio; só importa quem roteou
        self.assertEqual(asked, [])
        self.assertEqual(planned, ["CODE"])                 # chegou ao agente que produz o PDF


if __name__ == "__main__":
    unittest.main()
