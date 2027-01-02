"""Lembrança (core/recall.py), conta por código, planilha ditada e plano de fora sem caminho pessoal."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import brain_planner, calc, recall  # noqa: E402

STEPS = [("DESKTOP", [{"action": "app_search", "params": {"name": "Paint"}}])]


class RecallTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for target, value in (("STORE", Path(folder.name) / "recall.json"),
                              ("examples_index", lambda: recall.Index([
                                  {"said": "abre a calculadora", "path": "open_app app_name=Calculadora",
                                   "agent": "DESKTOP", "kind": "exemplo"},
                                  {"said": "como eu abro a calculadora?", "path": "responder", "agent": "",
                                   "kind": "exemplo"}]))):
            patch = mock.patch.object(recall, target, value)
            patch.start()
            self.addCleanup(patch.stop)

    def test_synonyms_find_the_same_request(self):
        rows = recall.neighbors("inicia a calculadora")
        self.assertEqual((rows[0]["agent"], rows[0]["path"]), ("DESKTOP", "open_app app_name=Calculadora"))

    def test_success_is_remembered_and_identical_request_replays_without_model(self):
        self.assertIsNone(recall.replay("abre o paint"))
        self.assertTrue(recall.record("inicia o Paint pra mim", STEPS, True))
        plan = recall.replay("abre o paint")
        self.assertEqual(plan["fast_path"], "experiencia")
        self.assertEqual(plan["subtasks"][0]["steps"], [{"action": "open_app", "params": {"app_name": "Paint"}}])
        self.assertEqual(recall.neighbors("roda o paint")[0]["kind"], "experiencia")

    def test_opening_a_program_replays_with_its_wait_and_focus(self):
        steps = [("DESKTOP", [{"action": "app_search", "params": {"name": "Paint"}},
                              {"action": "wait", "params": {"seconds": 3}},
                              {"action": "focus_window", "params": {"title": "Paint"}}])]
        recall.record("abre o paint", steps, True)
        self.assertEqual([s["action"] for s in recall.replay("abre o paint")["subtasks"][0]["steps"]],
                         ["open_app", "wait", "focus_window"])

    def test_folders_named_by_one_letter_are_different_requests(self):
        """"cria a pasta A" e "cria a pasta E" tinham a mesma chave: as letras saíam como palavra vazia."""
        recall.record("abre a pasta A", STEPS, True)
        self.assertIsNone(recall.replay("abre a pasta E"))
        self.assertIsNotNone(recall.replay("por favor, abre a pasta A"))
        for first, second in (("cria a pasta A", "cria a pasta E"), ("cria a pasta O em x", "cria a pasta E em x"),
                              ("copia a para b", "copia e para b")):
            self.assertNotEqual(recall._key(first), recall._key(second), first)

    def test_failed_attempts_are_not_shown_to_the_small_model(self):
        recall.record("abre o relatorio secreto", STEPS, False)
        with mock.patch("core.ai_client.local_brain", return_value="ollama:x"):
            self.assertNotIn("relatorio secreto", recall.hint("abre o relatorio secreto", "DESKTOP"))

    def test_failure_blocks_replay_until_a_new_success(self):
        recall.record("abre o paint", STEPS, True)
        recall.record("abre o paint", STEPS, False)
        self.assertIsNone(recall.replay("abre o paint"))
        recall.record("abre o paint", STEPS, True)
        self.assertIsNotNone(recall.replay("abre o paint"))

    def test_a_path_that_just_failed_stops_being_offered_as_working(self):
        """Deu certo uma vez e falhou depois: ia ao modelo como "já deu certo aqui"."""
        recall.record("abre o relatorio secreto", STEPS, True)
        recall.record("abre o relatorio secreto", STEPS, False)
        with mock.patch("core.ai_client.local_brain", return_value="ollama:x"):
            self.assertNotIn("relatorio secreto", recall.hint("abre o relatorio secreto", "DESKTOP"))
            recall.record("abre o relatorio secreto", STEPS, True)
            self.assertIn("relatorio secreto", recall.hint("abre o relatorio secreto", "DESKTOP"))

    def test_destructive_and_local_content_never_replay(self):
        recall.record("apaga o rascunho", [("FILE", [{"action": "delete_file", "params": {"path": "C:\\x.txt"}}])], True)
        self.assertIsNone(recall.replay("apaga o rascunho"))
        sheet = [("DATA", [{"action": "create_workbook", "params": {"manifest": {"name": "n", "sheets": [
            {"title": "D", "rows": [["a"], [1]], "charts": []}]}}}])]
        recall.record("planilha de teste", sheet, True, source="platform")
        with mock.patch.object(recall, "REDO_WINDOW_S", 0):
            self.assertIsNone(recall.replay("planilha de teste"), "conteúdo do modelo local é gerado de novo")

    def test_history_only_goes_to_a_local_model(self):
        with mock.patch("core.ai_client.local_brain", return_value=""):
            self.assertEqual(recall.hint("abre a calculadora", "DESKTOP"), "")
        with mock.patch("core.ai_client.local_brain", return_value="ollama:x"):
            self.assertIn("open_app app_name=Calculadora", recall.hint("abre a calculadora", "DESKTOP"))

    def test_examples_note_format(self):
        note = "---\ntipo: exemplos-de-pedidos\nresponde: CONVERSA\n---\n# t\n\n| Pedido | Caminho |\n|---|---|\n| oi | responder |\n"
        self.assertEqual(recall.parse_examples(note), [{"said": "oi", "path": "responder", "agent": "", "kind": "exemplo"}])

    def test_shipped_example_notes_match_the_generator(self):
        import scripts.build_examples as build
        self.assertEqual(build.main(["--check"]), 0)


class CalcTests(unittest.TestCase):
    def test_arithmetic_is_code(self):
        self.assertEqual(calc.answer("quanto dá 18 vezes 7?"), "18 vezes 7 = 126")
        self.assertEqual(calc.answer("quanto é 15% de 230, só o número"), "34,5")
        self.assertEqual(calc.answer("calcula a média de 7, 8 e 9"), "A média de 7, 8 e 9 = 8")
        for other in ("quanto é o dólar hoje", "calcula as horas do projeto", "quanto é 9**999999"):
            self.assertEqual(calc.answer(other), "")


class DictatedSheetTests(unittest.TestCase):
    def test_dictated_list_needs_no_model(self):
        from agents.artifact_planner import dictated_items, dictated_workbook, validate_workbook
        sheet = dictated_workbook("monta uma planilha: mão de obra R$ 1.250,50, material 300, com a soma")
        validate_workbook(sheet)
        self.assertEqual(sheet["sheets"][0]["rows"][1:],
                         [["Mão de obra", 1250.5], ["Material", 300], ["Total", "=SUM(B2:B3)"]])
        self.assertIsNone(dictated_workbook("planilha com as colunas: nome, idade e cidade"))
        self.assertEqual(dictated_items("uma planilha de metas para 2026"), [])


class RemotePlannerTests(unittest.TestCase):
    def test_personal_paths_stay_here_and_come_back_in_the_plan(self):
        sent = []

        def planner(prompt):
            sent.append(prompt)
            return json.dumps({"reply": "ok", "done": "feito", "summary": "pasta", "subtasks": [
                {"agent": "FILE", "task": "criar", "steps": [
                    {"action": "create_folder", "params": {"path": "%AREA_DE_TRABALHO%\\Contratos"}}]}]})

        out = brain_planner.ask_remote(planner, "cria a pasta Contratos na área de trabalho", failure="erro anterior")
        self.assertNotIn(str(Path.home()), sent[0])
        self.assertIn("erro anterior", sent[0])
        path = out["subtasks"][0]["steps"][0]["params"]["path"]
        self.assertNotIn("%", path)
        self.assertTrue(path.endswith("\\Contratos") and os.path.isabs(path))

    def test_plain_text_is_a_reply(self):
        self.assertEqual(brain_planner.ask_remote(lambda _p: "Posso ajudar com isso.", "oi")["subtasks"], [])


if __name__ == "__main__":
    unittest.main()
