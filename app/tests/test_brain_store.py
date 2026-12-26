"""Segundo cerebro proprio: camadas base/pessoal, edicao, links, busca, Harness e Voce.
Tudo em pastas temporarias com notas ficticias (repositorio publico)."""
import tempfile
import unittest
from pathlib import Path

from core.brain import Brain
from core.brain_store import BrainStore, clean_rel, links_in
from unittest.mock import patch
from core.user_settings import save
from core.harness import DEFAULT, Harness, YOU_SECTIONS, validate, you_block, you_rel, you_template


def _vault(root: Path) -> Path:
    base = root / "base"
    (base / "10 Agentes" / "Desktop").mkdir(parents=True)
    (base / "60 Aprendizados").mkdir(parents=True)
    (base / ".obsidian").mkdir()
    (base / "10 Agentes" / "Desktop" / "Desktop Agent.md").write_text(
        "# Desktop\n\n## Regras de execucao\nUse atalhos do teclado. Veja [[Mapa]].\n", encoding="utf-8")
    (base / "Mapa.md").write_text("# Mapa\n\nLiga [[Desktop Agent]] e [[Inexistente]].\n", encoding="utf-8")
    (base / "60 Aprendizados" / "Licoes.md").write_text(
        "> [!lesson] Janela errada no bloco de notas\n> **Regra:** confirmar o titulo da janela\n", encoding="utf-8")
    (base / ".obsidian" / "x.md").write_text("oculto", encoding="utf-8")
    return base


class Layers(unittest.TestCase):
    def test_windows_reserved_names_are_rejected(self):
        for rel in ("CON", "NUL.md", "Pasta/AUX.txt", "COM1", "Pasta./nota.md", "LPT9.md"):
            with self.subTest(rel=rel), self.assertRaises(ValueError):
                clean_rel(rel)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.base = _vault(root)
        self.personal = root / "pessoal"
        self.store = BrainStore(self.base, self.personal)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_without_personal_layer_listing_matches_vault(self):
        plain = BrainStore(self.base)
        self.assertEqual([r for r, _ in plain.files()],
                         [f.relative_to(self.base).as_posix() for f in self.base.rglob("*.md")
                          if ".obsidian" not in f.parts])
        with self.assertRaises(PermissionError):
            plain.write("Nova.md", "x")

    def test_editing_a_factory_note_never_touches_the_repo(self):
        original = (self.base / "Mapa.md").read_text(encoding="utf-8")
        self.store.write("Mapa.md", "# Mapa\n\nmeu texto\n")
        self.assertEqual((self.base / "Mapa.md").read_text(encoding="utf-8"), original)
        self.assertIn("meu texto", self.store.read("Mapa.md"))
        self.assertEqual(self.store.layer_of("Mapa.md"), "editada")
        self.store.restore("Mapa.md")
        self.assertEqual(self.store.read("Mapa.md"), original)

    def test_delete_hides_factory_note_and_restore_brings_it_back(self):
        self.store.delete("Mapa.md")
        self.assertEqual(self.store.read("Mapa.md"), "")
        self.assertNotIn("Mapa.md", [n["rel"] for n in self.store.notes()])
        self.assertTrue((self.base / "Mapa.md").exists())
        self.store.restore("Mapa.md")
        self.assertIn("Mapa.md", [n["rel"] for n in self.store.notes()])

    def test_personal_note_goes_to_trash(self):
        self.store.create("Ideias/Projeto.md", "# Projeto\n")
        self.assertEqual(self.store.layer_of("Ideias/Projeto.md"), "pessoal")
        self.store.delete("Ideias/Projeto.md")
        self.assertFalse((self.personal / "Ideias" / "Projeto.md").exists())
        self.assertTrue(list((self.personal / ".lixeira").rglob("Projeto.md")))

    def test_rename_updates_links_everywhere(self):
        out = self.store.rename("Mapa.md", "Mapa geral.md")
        self.assertEqual(out["links"], 1)
        self.assertIn("[[Mapa geral]]", self.store.read("10 Agentes/Desktop/Desktop Agent.md"))
        self.assertEqual(self.store.read("Mapa.md"), "")
        self.assertIn("[[Mapa]]", (self.base / "10 Agentes/Desktop/Desktop Agent.md").read_text(encoding="utf-8"))

    def test_links_backlinks_and_graph(self):
        links = {l["target"]: l["rel"] for l in self.store.links("Mapa.md")}
        self.assertEqual(links["Desktop Agent"], "10 Agentes/Desktop/Desktop Agent.md")
        self.assertIsNone(links["Inexistente"])
        self.assertEqual([b["rel"] for b in self.store.backlinks("Mapa.md")],
                         ["10 Agentes/Desktop/Desktop Agent.md"])
        g = self.store.graph()
        self.assertEqual(len(g["nodes"]), 3)
        self.assertEqual(len(g["edges"]), 2)

    def test_search_ignores_accents_and_sees_edits(self):
        self.assertEqual(self.store.search("atalhos teclado")[0]["rel"], "10 Agentes/Desktop/Desktop Agent.md")
        self.store.write("Mapa.md", "# Mapa\n\nRotina de revisão semanal\n")
        self.assertEqual(self.store.search("revisao")[0]["rel"], "Mapa.md")
        self.assertEqual(self.store.search("x"), [])

    def test_unsafe_paths_are_rejected(self):
        for bad in ("../fora.md", "..\\fora.md", ".cerebro/x.md", "a/<b>.md", ""):
            with self.assertRaises(ValueError):
                clean_rel(bad)
        self.assertEqual(clean_rel("Pasta\\Nota"), "Pasta/Nota.md")
        self.assertEqual(links_in("[[A|apelido]] [[B#titulo]] [[A]]"), ["A", "B"])


class HarnessAndYou(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.base = _vault(root)
        self.personal = root / "pessoal"

    def tearDown(self):
        self.tmp.cleanup()

    def test_invalid_harness_falls_back_to_defaults(self):
        data = validate({"agents": {"CODE": {"instructions": 5}, "HACKER": {"instructions": "x"}},
                         "appearance": {"accent": "red", "ambient": "muito", "motion": "sim"},
                         "response": {"tone": "grito"}, "extra": True})
        self.assertEqual(data, DEFAULT)
        self.assertEqual(validate({"appearance": {"ambient": 7}})["appearance"]["ambient"], 1.0)

    def test_versions_undo_changes(self):
        h = Harness(self.personal)
        h.save({"appearance": {"accent": "#FF6A3D"}}, label="laranja")
        h.save({"appearance": {"accent": "#7C5CFF"}}, label="lilas")
        self.assertEqual(h.load()["appearance"]["accent"], "#7C5CFF")
        first = h.versions()[0]["id"]
        h.restore(first)
        self.assertEqual(h.load()["appearance"]["accent"], "#FF6A3D")
        with self.assertRaises(ValueError):
            h.restore("../../x")

    def test_user_layer_enters_context_only_when_written(self):
        brain = Brain(str(self.base), personal_path=str(self.personal))
        plain = Brain(str(self.base))
        task = "usar atalhos no bloco de notas"
        self.assertEqual(brain.context_for("DESKTOP", task), plain.context_for("DESKTOP", task))
        # Modelo vazio da secao Voce nao entra no prompt
        for section, hint in YOU_SECTIONS:
            brain.store.write(you_rel(section), you_template(section, hint))
        self.assertEqual(you_block(brain.store), ("", []))
        brain.store.write(you_rel("Jeito de falar"), you_template("Jeito de falar", "dica") + "Digo 'bloquinho' para o Bloco de Notas.")
        brain.harness.save({"agents": {"DESKTOP": {"instructions": "Prefira atalhos de teclado."}}})
        ctx = brain.context_for("DESKTOP", task)
        self.assertIn("bloquinho", ctx)
        self.assertIn("Prefira atalhos de teclado.", ctx)
        self.assertNotIn("dica", ctx)
        self.assertIn("Harness", brain.last_sources["DESKTOP"])

    def test_personal_lesson_and_edit_reach_the_agents(self):
        brain = Brain(str(self.base), personal_path=str(self.personal))
        brain.store.write("10 Agentes/Desktop/Desktop Agent.md",
                          "# Desktop\n\n## Regras de execucao\nRegra pessoal nova.\n")
        self.assertIn("Regra pessoal nova.", brain.agent_guide("DESKTOP"))
        brain.store.write("60 Aprendizados/Minhas.md",
                          "> [!lesson] Planilha aberta duas vezes\n> **Regra:** reutilizar a janela da planilha\n")
        rules = [l["rule"] for l in brain.find_lessons("abrir a planilha de novo na janela")]
        self.assertIn("reutilizar a janela da planilha", rules)


if __name__ == "__main__":
    unittest.main()


class PersonShares(unittest.TestCase):
    """"Usar na Conversa" do Cérebro: a única liberação é a da pessoa, e não alcança o que é de outra sessão."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.settings = root / "settings.json"
        personal = root / "pessoal"
        self.store = BrainStore(_vault(root), personal)
        for rel, text in (("Notas/Viagem.md", "# Viagem\n\nHospedagem no Hotel Ipê."),
                          ("Notas/Antiga.md", "---\nsession_id: outra\n---\nHospedagem antiga.")):
            (personal / rel).parent.mkdir(parents=True, exist_ok=True)
            (personal / rel).write_text(text, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def hits(self):
        with patch("core.user_settings.PATH", self.settings):
            return [hit["rel"] for hit in self.store.search_memory("hospedagem")]

    def test_the_toggle_controls_what_agents_read(self):
        self.assertEqual(self.hits(), [])
        save({"notes_in_chat": True}, self.settings)
        self.assertEqual(self.hits(), ["Notas/Viagem.md"])
        save({"notes_in_chat": False}, self.settings)
        self.assertEqual(self.hits(), [])


class FreshInstallPersonalLayer(unittest.TestCase):
    """Instalação nova: a pasta pessoal (Documentos/Creative AIx/Cérebro) ainda não existe.
    Antes, um ancestral ausente fazia _roots_plain() recusar o vault inteiro e os agentes ficavam sem
    regras e lições de fábrica (falhas do smoke na CI, que não tem essa pasta)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.base = _vault(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_personal_ancestors_keep_factory_knowledge_readable(self):
        personal = self.root / "Documentos" / "Creative AIx" / "Cérebro"
        brain = Brain(str(self.base), personal_path=str(personal))
        self.assertTrue(brain.store._roots_plain())
        ctx = brain.context_for("DESKTOP", "abrir o bloco de notas")
        self.assertIn("Use atalhos do teclado", ctx)
        self.assertIn("Desktop Agent", brain.last_sources.get("DESKTOP", []))
        self.assertTrue(brain.find_lessons("janela errada no bloco de notas", k=3))
        self.assertFalse(personal.exists())          # ler não cria a camada pessoal

    def test_missing_layer_replaced_by_junction_after_start_is_refused(self):
        """A ausência só é aceita enquanto durar: se a pasta surgir como junção, a raiz deixa de ser limpa."""
        import _winapi
        docs = self.root / "Documentos"
        brain = Brain(str(self.base), personal_path=str(docs / "Creative AIx" / "Cérebro"))
        self.assertTrue(brain.store._roots_plain())
        target = self.root / "alvo"
        (target / "Cérebro").mkdir(parents=True)
        docs.mkdir()
        try:
            _winapi.CreateJunction(str(target), str(docs / "Creative AIx"))
        except OSError as exc:
            self.skipTest(f"junção indisponível: {exc}")
        self.assertFalse(brain.store._roots_plain())
        self.assertEqual(brain.store.read_memory("10 Agentes/Desktop/Desktop Agent.md"), "")
        with brain.store.reading_batch() as ready:
            self.assertFalse(ready)


class PersonalLayerOverride(unittest.TestCase):
    def test_environment_points_the_personal_layer_elsewhere(self):
        import os
        from unittest.mock import patch
        from core.config import Config
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {"CREATIVE_AIX_BRAIN_PERSONAL": d}):
            self.assertEqual(Config().get("brain.personal_path"), d)
        with patch.dict(os.environ, {"CREATIVE_AIX_BRAIN_PERSONAL": ""}):
            self.assertEqual(Config().get("brain.personal_path"), "")
