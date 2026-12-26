"""A busca da conversa também alcança o que já foi feito e avisa do Diário, sem entregar o texto dele."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.journal import Journal
from core.personal_search import elsewhere
from desktop import history_store


class Elsewhere(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.history = patch.object(history_store, "HISTORY_FILE", root / "history.jsonl")
        self.history.start()
        self.journal = Journal(root / "pessoal")
        self.journal.save(title="Reunião com o fornecedor", body="Entrega confirmada para sexta.")
        self.journal.save(title="Segredo do fornecedor", body="Desconto escondido.", private=True)
        history_store.append({"id": "1", "task": "crie um site para a padaria", "success": True,
                              "artifacts": {"folder": "C:/Projetos/site-padaria"}})
        history_store.append({"id": "2", "task": "onde ficou o site da padaria?", "route": "conversa", "success": True})

    def tearDown(self):
        self.history.stop()
        self.tmp.cleanup()

    def test_finds_past_work_without_echoing_old_questions(self):
        found = elsewhere("site padaria", self.journal)
        self.assertIn("C:/Projetos/site-padaria", found)
        self.assertNotIn("onde ficou", found)

    def test_diary_is_only_announced_and_respects_its_toggle(self):
        self.journal.set_use_in_brain(True)
        found = elsewhere("fornecedor", self.journal)
        self.assertIn("ler_do_diario", found)
        for private in ("Reunião", "sexta", "Segredo", "Desconto"):
            self.assertNotIn(private, found)
        self.assertEqual(elsewhere("desconto escondido", self.journal), "")      # entrada privada não conta
        self.journal.set_use_in_brain(False)
        self.assertIn("desligado", elsewhere("fornecedor", self.journal))


if __name__ == "__main__":
    unittest.main()
