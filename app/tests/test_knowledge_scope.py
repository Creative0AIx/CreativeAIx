"""Notas de orquestração (Maestro, dicionário) não são conhecimento para especialista (vault sintético)."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.brain_store import BrainStore
from core.knowledge_context import retrieve_knowledge
from core.memory_types import access_scope

QUERY = "organize os relatórios trimestrais da cooperativa"


class OrchestrationScope(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        body = "Organize os relatórios trimestrais da cooperativa por ano."
        for rel, front in (("00 Maestro/Persona.md", "tipo: persona"),
                           ("70 Dicionario/Formas de pedir.md", "tipo: dicionario"),
                           ("00 Maestro/Entrega.md", "tipo: processo\nagente: FILE"),
                           ("Cooperativa/Arquivo.md", "tipo: referencia")):
            path = self.tmp / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"---\n{front}\n---\n# {path.stem}\n\n{body} Referência {path.stem}.\n", encoding="utf-8")
        self.store = BrainStore(self.tmp)

    def sources(self, agent):
        return {row["source"] for row in retrieve_knowledge(self.store, QUERY, agent=agent, limit=8).evidence}

    def test_specialist_gets_shared_reference_and_what_is_declared_for_it(self):
        self.assertEqual(self.sources("FILE"), {"Cooperativa/Arquivo.md", "00 Maestro/Entrega.md"})
        self.assertEqual(self.sources("WEB"), {"Cooperativa/Arquivo.md"})

    def test_orchestrators_keep_the_whole_set(self):
        everything = {"00 Maestro/Persona.md", "70 Dicionario/Formas de pedir.md", "00 Maestro/Entrega.md",
                      "Cooperativa/Arquivo.md"}
        self.assertEqual(self.sources("MAESTRO"), everything)
        self.assertEqual(self.sources("CHAT"), everything - {"00 Maestro/Entrega.md"})

    def test_chat_reads_factory_specialist_notes_but_not_the_persons_private_ones(self):
        """A conversa responde por todos: sem as notas dos especialistas ela não usava nenhuma."""
        personal = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, personal, True)
        for root, rel, front in ((self.tmp, "10 Agentes/File/Fabrica.md", "tipo: playbook\nagente: FILE"),
                                 (self.tmp, "10 Agentes/File/Cenarios.md", "tipo: cenarios-de-teste\nagente: FILE"),
                                 (personal, "10 Agentes/File/Particular.md", "tipo: playbook\nagente: FILE")):
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            text = f"---\n{front}\n---\n# {path.stem}\n\nOrganize os relatórios trimestrais: {path.stem}.\n"
            path.write_text(text, encoding="utf-8")
        store = BrainStore(self.tmp, personal)
        self.addCleanup(store.close)

        def found(agent):
            with access_scope("sessao", allow_personal=True):     # o host autorizou ler as notas da pessoa
                return {row["source"] for row in retrieve_knowledge(store, QUERY, agent=agent, limit=12).evidence}

        self.assertIn("10 Agentes/File/Fabrica.md", found("CHAT"))
        self.assertNotIn("10 Agentes/File/Particular.md", found("CHAT"))
        self.assertIn("10 Agentes/File/Particular.md", found("FILE"))
        self.assertNotIn("10 Agentes/File/Fabrica.md", found("WEB"))
        self.assertNotIn("10 Agentes/File/Cenarios.md", found("CHAT") | found("FILE"))

    def test_a_note_with_every_word_does_not_hide_the_specific_one(self):
        """A busca parava na primeira nota com todas as palavras (inclusive "de"), e a específica sumia."""
        for name, body in (("Generica", "Como montar uma planilha de fluxo de caixa: regras gerais de saldo."),
                           ("Caixa", "Fluxo de caixa: planilha com entrada, saída e saldo.")):
            path = self.tmp / "Cooperativa" / f"{name}.md"
            path.write_text(f"# {name}\n\n{body}\n", encoding="utf-8")
        found = {row["source"] for row in retrieve_knowledge(
            BrainStore(self.tmp), "como montar uma planilha de fluxo de caixa com saldo", agent="DATA").evidence}
        self.assertIn("Cooperativa/Caixa.md", found)


if __name__ == "__main__":
    unittest.main()
