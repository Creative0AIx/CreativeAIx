import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from core.file_objective import parse, resolve_named
from core.journal import Journal
from core.project_tests import _cleanup_container
from core.research_proof import matching_passage
from core.web_research import cited_source_request


class Continuity724(unittest.TestCase):
    def test_receipt_cannot_authorize_stale_or_private_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            j = Journal(Path(tmp))
            j.set_use_in_brain(True)
            j.save(title="Roteiro lunar", body="Safira")
            ok, _, refs = j.local_result("Leia a nota Roteiro lunar")
            self.assertTrue(ok)
            self.assertNotIn("Safira", str(refs))
            self.assertTrue(j.local_result("Leia a mesma nota novamente", refs)[0])
            j.set_private(refs[0]["id"], True)
            self.assertFalse(j.local_result("Leia a mesma nota", refs)[0])
            _, answer, proof = j.local_result("Leia a nota Roteiro lunar")
            self.assertNotIn("Safira", answer)          # privada: diz que não achou, sem texto nem prova
            self.assertEqual(proof, ())

    def test_nested_preservation_and_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Teste Creative"
            (root / "Arquivo").mkdir(parents=True)
            keep = root / "Arquivo" / "keep.md"
            keep.write_text("original")
            source = root / "a.txt"
            source.write_text("abc")
            task = "Na pasta Teste Creative, crie uma pasta chamada Textos e mova para ela apenas os arquivos .txt."
            spec = parse(resolve_named(task, [tmp])[0])
            expected = spec.prepare()
            spec.target.mkdir()
            source.write_text("xyz")
            with self.assertRaises(ValueError):
                spec.check_step(spec.steps()[-1], expected)
            source.write_text("abc")
            source.rename(spec.target / source.name)
            self.assertTrue(spec.matches(expected))
            keep.write_text("changed")
            self.assertFalse(spec.matches(expected))

    def test_source_order_and_followup(self):
        a, b = "https://example.com/a", "https://example.com/b"
        session = SimpleNamespace(web_sources=[{"url": a}, {"url": b}],
                                  turns=[SimpleNamespace(reply=f"**{b}** **{a}**\n[P1] {a} [P2] {b}")])
        plan = cited_source_request("Abra a segunda fonte que você citou e explique o conteúdo", session)
        self.assertEqual(len(plan["subtasks"]), 2)
        for step in plan["subtasks"]:
            self.assertIn(a, str(step))

    def test_unverified_cited_answer_is_partial(self):
        from core.run_context import RunContext
        from core.goal import assess
        run = RunContext("Leia a segunda fonte que você citou e explique o gráfico em duas frases.", lambda: False)
        outcome = assess(run, True)
        self.assertFalse(outcome.success)
        self.assertEqual(outcome.outcome, "partial")

    def test_topic_in_same_passage(self):
        from core.web_research import topic_terms
        terms = topic_terms("Python Windows")
        self.assertFalse(matching_passage("python " + "x " * 2000 + "windows", terms, set()))
        self.assertTrue(matching_passage("Python Windows 2026", terms, {"2026"}))

    @patch("core.project_tests.subprocess.run")
    def test_cleanup_bound_to_target(self, run):
        run.return_value.returncode = 1
        run.return_value.stderr = b"No such container: other"
        self.assertFalse(_cleanup_container(["docker"], "qa", {}))
        run.return_value.stderr = b"No such container: qa"
        self.assertTrue(_cleanup_container(["docker"], "qa", {}))
