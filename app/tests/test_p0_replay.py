import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from core.followup import resolve
from core.goal import requested_folder, assess
from core.run_context import RunContext
from core.screen_question import is_screen_question
from core.session import Session


class Replay(unittest.TestCase):
    def test_only_selected_lesson_is_tracked(self):
        from core.brain import Brain
        with TemporaryDirectory() as folder:
            brain = Brain(folder)
            brain.store = Mock()
            brain._batched = lambda fn: fn()
            brain.store.files.return_value = [(n, Path(n)) for n in ("a.md", "b.md", "c.md")]
            brain.store.layer_of.side_effect = lambda rel: "personal" if rel == "a.md" else "base"
            tracked = []

            def read(rel, track=True):
                if track:
                    tracked.append(rel)
                return "> [!lesson] organizar pastas\n> **Regra:** confirmar destino\n"

            brain.store.read_memory.side_effect = read
            brain.find_lessons("organizar pastas", k=1, index_rank={}, base_only=True)
            self.assertEqual(tracked, ["b.md"])

    def test_manifest_is_not_a_test_run(self):
        from core.goal import Outcome, project_delivery
        run = RunContext("Crie um projeto e rode os testes", lambda: False)
        run.evidence.append(dict(action="create_project", artifacts={"folder": "qa"},
                                 independent_check={"method": "project_manifest_sha256", "ok": True}))
        message = project_delivery(run, Outcome(True, True, False, 3, "verified"))
        self.assertIn("qa", message)
        self.assertIn("ainda não foi comprovada", message)

    def test_visual_reference(self):
        for phrase in ("Qual o preço da liberdade?", "Qual o valor de x se x+1=4?",
                       "Quanto é 12,5% de 248? Responda só o número.",
                       "Não olhe a tela, qual o número?"):
            self.assertFalse(is_screen_question(phrase, visual_context=True))
        self.assertTrue(is_screen_question("Qual número aparece nesta janela?"))
        self.assertTrue(is_screen_question("Qual é o endereço?", visual_context=True))

    def test_open_app_is_not_an_instruction(self):
        session = Session()
        session.turns.append({"task":"Abra a calculadora"})
        session.apps["calculadora"] = {"title": "Calculadora"}
        model = Mock(side_effect=AssertionError)
        for phrase in ("Quanto é 12,5% de 248? Responda só o número.", "Qual o valor de x se x+1=4?"):
            result = resolve(phrase, session, llm=model, chat_enabled=True)
            self.assertEqual(result["kind"], "question")
            self.assertIsNone(result["target"])
        model.assert_not_called()

    def test_destination(self):
        for path in ("C:/qa/nova", "C:\\qa\\nova", "C:/qa\\nova"):
            self.assertEqual(Path(requested_folder("Crie um projeto na pasta " + path)), Path("C:/qa/nova"))
        self.assertFalse(requested_folder("Crie um projeto em https://site.com/C:/teste"))

    def test_misplaced_project_is_partial(self):
        with TemporaryDirectory() as target, TemporaryDirectory() as actual:
            task = 'Crie um projeto na pasta "' + target + '"'
            run = RunContext(task, lambda: False)
            run.evidence.append(dict(action="create_project", success=True, artifacts={"folder": actual}))
            outcome = assess(run, True)
            self.assertFalse(outcome.success)
            self.assertEqual(outcome.outcome, "partial")
            self.assertFalse(outcome.goal_verified)
