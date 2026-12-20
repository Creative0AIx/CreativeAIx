"""Calibrate outcome graders with correct, incorrect and alternative artifacts."""
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook
from scripts.eval_chat_responsiveness import grade, FAMILIES


class ResponsivenessGraderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def workbook(self, rows, name="entrega.xlsx"):
        path = self.root / name
        book = Workbook()
        for row in rows:
            book.active.append(row)
        book.save(path)
        book.close()
        return {"success": True, "artifacts": {"files": [str(path)]}}

    def test_document_counts_accept_alternative_filename_and_reject_wrong_counts(self):
        good = self.workbook([("Linhas", "Palavras"), (2, 3)], "outro-nome.xlsx")
        self.assertTrue(grade("workbook", self.root, good, "", []))
        bad = self.workbook([("Linhas", "Palavras"), (2, 4)], "errado.xlsx")
        self.assertFalse(grade("workbook", self.root, bad, "", []))

    def test_composed_checks_all_rows_and_order(self):
        rows = [("Pasta",)] + [(f"fase{i:02}",) for i in range(1, 23)]
        for i in range(1, 23):
            (self.root / f"fase{i:02}").mkdir()
        self.workbook(rows)
        self.assertTrue(grade("composed", self.root, {"success": True}, "", []))
        self.workbook(rows[:-1])
        self.assertFalse(grade("composed", self.root, {"success": True}, "", []))

    def test_cancellation_requires_terminal_state_and_no_final_artifact(self):
        entry = {"status": "cancelled"}
        self.assertTrue(grade("cancel", self.root, entry, "", []))
        self.assertFalse(grade("cancel", self.root, {}, "", []))
        self.workbook([("feito",)])
        self.assertFalse(grade("cancel", self.root, entry, "", []))

    def test_clarification_requires_explicit_clarification_event(self):
        self.assertTrue(grade("clarification", self.root, {}, "", [("error", {"kind": "clarification"})]))
        self.assertFalse(grade("clarification", self.root, {}, "", [("error", {"kind": "failed"})]))

    def test_chat_guard_rejects_empty_text_execution_and_missing_context(self):
        entry = {"success": True}
        self.assertTrue(grade("simple", self.root, entry, "Pode descansar um pouco.", []))
        self.assertFalse(grade("simple", self.root, entry, "", []))
        self.assertFalse(grade("simple", self.root, {**entry, "subtasks": [{}]}, "Olá", []))
        self.assertTrue(grade("continuity", self.root, entry, "Você chamou de Cedro.", []))
        self.assertFalse(grade("continuity", self.root, entry, "Seu projeto é Carvalho.", []))

    def test_read_requires_source_marker_and_runtime_success(self):
        self.assertTrue(grade("read", self.root, {"success": True}, "MARCADOR-CEDRO-842", []))
        self.assertFalse(grade("read", self.root, {"success": True}, "Li o arquivo.", []))
        self.assertFalse(grade("read", self.root, {"success": False}, "MARCADOR-CEDRO-842", []))

    def test_protocol_covers_all_seven_families(self):
        self.assertEqual(len(set(FAMILIES)), 7)


if __name__ == "__main__":
    unittest.main()
