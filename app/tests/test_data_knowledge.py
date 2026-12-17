"""The DATA prompt consults the same scoped store as the human editor."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from agents.artifact_planner import plan_artifact
from core.brain import Brain
from core.agent_knowledge import consult


class DataKnowledgeTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.base, self.personal = root / "base", root / "personal"
        self.base.mkdir()
        self.brain = Brain(str(self.base), str(self.personal))
        self.addCleanup(self.brain.store.close)
        self.enterContext(patch("core.brain.get_brain", return_value=self.brain))

    def test_corrected_note_recovered_after_reopen(self):
        for i, topic in enumerate(("azimute", "boreal", "cobalto", "duna", "esmeralda", "farol",
                                    "granito", "helios", "iris", "jade", "kappa", "lago",
                                    "magma", "nacre", "orvalho", "prisma", "quartzo",
                                    "raiz", "safira", "turmalina")):
            rel = f"10 Agentes/Data/Indicador {topic}.md"
            self.brain.store.write(rel, f"Indicador {topic} tem valor anterior C{i:03}.")
            request = f'Crie uma planilha Excel. Consulte o Cérebro sobre "indicador {topic}".'
            old = consult(request)[1]
            self.assertIn(f"C{i:03}", old or "")
            self.brain.store.write(rel, f"Indicador {topic} foi corrigido para N{i:03}.")
            fresh = Brain(str(self.base), str(self.personal))
            try:
                with patch("core.brain.get_brain", return_value=fresh):
                    packet = consult(request)[1]
                self.assertIn(f"N{i:03}", packet or "")
                self.assertNotIn(f"C{i:03}", packet)
                self.assertIn(rel, packet)
            finally:
                fresh.store.close()

    def test_conflict_and_private_notes_stop_before_model(self):
        request = 'Crie uma planilha Excel. Consulte o Cérebro sobre "orçamento nexo".'
        client = Mock(metrics={})
        agent = SimpleNamespace(name="DATA", effort="low", model="fixture",
                                _extract_task_text=lambda task: task, _client=client)
        path = "10 Agentes/Data/Nexo.md"
        self.brain.store.write(path, "---\nmemory_kind: episodica\nsession_id: A\n---\norçamento nexo reservado AX42")
        from core.memory_types import access_scope
        with access_scope("B"):
            self.assertEqual(plan_artifact(agent, request)["steps"], [])
        for name, value in (("alpha", "105"), ("beta", "208")):
            self.brain.store.write(f"10 Agentes/Data/Nexo {name}.md",
                                   f"---\nfact_key: nexo.budget\nfact_value: {value}\n---\nOrçamento Nexo {value}.")
        self.assertEqual(plan_artifact(agent, request)["steps"], [])
        client.message.assert_not_called()

    def test_explicit_query_reaches_the_normal_data_planner(self):
        self.brain.store.write("10 Agentes/Data/Indicador Nexo.md", "Indicador Nexo tem valor corrigido 208.")
        manifest = {"name": "Nexo", "sheets": [{"title": "Dados", "rows": [["Valor"], [208]]}]}
        client = Mock(metrics={})
        client.message.return_value = json.dumps(manifest)
        agent = SimpleNamespace(name="DATA", effort="low", model="fixture",
                                _extract_task_text=lambda task: task, _client=client)
        result = plan_artifact(agent, 'Crie uma planilha Excel. Consulte o Cérebro sobre "indicador Nexo".')
        self.assertEqual(result["steps"][0]["params"]["manifest"], manifest)
        prompt = client.message.call_args.kwargs["user_content"]
        self.assertIn("Indicador Nexo tem valor corrigido 208", prompt)
        self.assertIn('"trust": "data"', prompt)

    def test_factory_procedures_and_relevance(self):
        factory = str(Path(__file__).resolve().parents[2] / "vault")
        brain = Brain(factory, str(self.personal))
        try:
            for compact in (False, True):
                brain.context_for("CODE", "criar um site estatico de portfolio com tres paginas", compact)
                self.assertIn("Playbook - Site estatico", brain.last_sources["CODE"])
                brain.context_for("WEB", "pesquisar a previsao do tempo no navegador", compact)
                self.assertNotIn("00 Maestro/Modo voz.md", brain.last_sources["WEB"])
                brain.context_for("DATA", "auditoria indicador denominador planilha", compact)
                self.assertIn("Playbook - Auditoria de indicadores", brain.last_sources["DATA"])
        finally:
            brain.store.close()

    def test_consultation_is_available_to_code_without_borrowing_data_notes(self):
        from agents.base_agent import brain_guide
        self.brain.store.write("10 Agentes/Data/Dado Cedro.md", "---\nagente: DATA\n---\nCedro número privado 842.")
        self.brain.store.write("10 Agentes/Code/Cedro.md", "---\nagente: CODE\n---\nCedro layout se chama Lima.")
        source = 'Crie um projeto. Consulte o Cérebro sobre "Cedro".'
        result = brain_guide("CODE", source)
        self.assertIn("Cedro layout se chama Lima", result)
        self.assertNotIn("número privado 842", result)
