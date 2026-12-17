"""Onda 6 (Panorama): falhas plantadas e rotuladas são levadas à origem pela tela do Histórico."""
import unittest

from core.failure_origin import origin

PLANTED = [  # (registro como o app grava, componente esperado, região do Panorama)
    ({"success": False, "error": "clarification_required"}, "understanding", "entendimento"),
    ({"success": False, "error": "Sem subtasks"}, "planner", "maestro"),
    ({"success": False, "error": "O agente CODE não montou o projeto"}, "planner", "maestro"),
    ({"success": False, "error": "Passo que falhou — create_workbook: erro"}, "execution", "spine"),
    ({"success": False, "error": "[POL-3] recusado pelas políticas"}, "policy_review", "politicas"),
    ({"success": False, "error": "x", "cognitive": [
        {"seq": 1, "stage": "execution", "status": "completed"},
        {"seq": 2, "stage": "verification", "status": "failed", "reason": "requested_data_mismatch"}]},
     "artifact_content", "verify"),
]


class FailureOriginTests(unittest.TestCase):
    def test_every_planted_failure_reaches_its_labeled_origin(self):
        for entry, component, region in PLANTED:
            with self.subTest(component=component):
                out = origin(entry)
                self.assertEqual((out["component"], out["region"]), (component, region))
                self.assertTrue(out["where"].endswith(".py"))

    def test_first_failed_stage_of_the_trace_is_named(self):
        out = origin({"success": False, "error": "", "cognitive": [
            {"seq": 2, "stage": "execution", "status": "failed", "agent": "DESKTOP", "action": "click"},
            {"seq": 1, "stage": "decision", "status": "blocked", "agent": "MAESTRO"}]})
        self.assertEqual(out["first_failure"]["stage"], "decision")       # ordem gravada, não a da lista
        self.assertEqual(out["confidence"], "só trace")

    def test_success_and_simulation_have_no_origin_and_missing_evidence_is_said(self):
        self.assertIsNone(origin({"success": True, "verified": False}))
        self.assertIsNone(origin({"success": False, "dry_run": True}))
        self.assertEqual(origin({"success": False})["confidence"], "sem evidência")


if __name__ == "__main__":
    unittest.main()
