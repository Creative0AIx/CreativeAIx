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

    def test_copying_read_text_reads_first_then_the_document_uses_it(self):
        """H09 do holdout: o Maestro mandava "leia e crie um Markdown com o texto lido" só ao agente de Arquivos."""
        import tempfile
        from pathlib import Path
        from core.headless import compile_goal
        with tempfile.TemporaryDirectory() as root:
            source = Path(root) / "ideias.txt"
            source.write_text("Ideia principal: receitas.", encoding="utf-8")
            goal = f'Leia o arquivo "{source}" e crie um documento Markdown na pasta "{root}" com o título "Ideias" contendo o texto lido.'
            asked = []
            maestro = SimpleNamespace(analyze=lambda goal, conversation="": asked.append(goal) or {})
            step = {"action": "create_document", "params": {"format": "md", "folder": root, "manifest": {
                "name": "ideias", "title": "Ideias", "blocks": [{"type": "heading", "level": 1, "text": "Ideias"}]}}}
            agents = {"CODE": SimpleNamespace(plan=lambda sub, context="": {"steps": [dict(step)]})}
            result = compile_goal(goal, "s", budget=SimpleNamespace(usd=1.0, calls_limit=5), allow_models=True,
                                  maestro=maestro, agents=agents)
        nodes = result["plan"]["subtasks"]
        self.assertEqual(asked, [])
        self.assertEqual([n["agent"] for n in nodes], ["FILE", "CODE"])
        self.assertEqual(nodes[0]["steps"][0]["action"], "read_file")
        self.assertEqual(nodes[1]["depends_on"], 1)
        self.assertIn("{output_text_1}", str(nodes[1]["steps"][0]["params"]["manifest"]))

    def test_summary_of_the_read_text_stays_with_the_maestro(self):
        from core.goal import Goal
        from core.headless import _source_copy_route
        goal = 'Leia o arquivo "C:/t/i.txt" e resuma em um documento Markdown na pasta "C:/t"'
        self.assertIsNone(_source_copy_route(goal, Goal.parse(goal)))


if __name__ == "__main__":
    unittest.main()
