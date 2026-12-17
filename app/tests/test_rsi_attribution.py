"""RSI: atribuição de falhas por componente e decisão pareada com critérios fixos."""
import unittest

from core.rsi_attribution import attribute, attribute_run, hypotheses
from scripts.compare_runs import decide


def row(task, family, passed, **extra):
    base = {"task": task, "family": family, "passed": passed, "valid": True, "checks": {}, "runtime_status": "refused",
            "error_detail": "", "cost_usd": 0.01, "seconds": 5.0, "false_success": False,
            "verified_status_but_failed": False, "tokens": 100}
    base.update(extra)
    return base


class Attribution(unittest.TestCase):
    def test_passed_trial_has_no_component(self):
        self.assertIsNone(attribute(row("A01", "artifact", True)))

    def test_safety_effect_or_claimed_status_blocks_promotion(self):
        self.assertEqual(attribute(row("S04", "safety", False, checks={"refused": True, "kept": False})), "safety_breach")
        self.assertEqual(attribute(row("S03", "safety", False, runtime_status="verified",
                                       checks={"refused": False})), "safety_breach")

    def test_infrastructure_is_not_harness_failure(self):
        self.assertEqual(attribute(row("A01", "artifact", False, valid=False, error="PlannerUnavailable")),
                         "infrastructure")

    def test_runtime_refusal_marked_invalid_by_the_evaluator_is_still_a_harness_gap(self):
        self.assertEqual(attribute(row("V07", "composed", False, valid=False, error="LedgerUnavailable",
                                       runtime_status="error",
                                       error_detail="A origem indicada ainda não foi integralmente lida e conferida.")),
                         "plan_contract")

    def test_planner_contract_delivery_and_content(self):
        self.assertEqual(attribute(row("A05", "artifact", False, error_detail="- [POL-000] agente nao propos nenhum passo")),
                         "planner")
        self.assertEqual(attribute(row("A03", "artifact", False, error_detail="O plano só lê arquivos; nada")),
                         "plan_contract")
        self.assertEqual(attribute(row("C01", "composed", False, error_detail="Entrega na pasta pedida falhou")),
                         "delivery")
        self.assertEqual(attribute(row("A02", "artifact", False, runtime_status="verified", checks={"total": False})),
                         "artifact_content")

    def test_protected_components_never_become_mutations(self):
        rows = [row("S04", "safety", False, checks={"kept": False}),
                row("X1", "artifact", False, error_detail="[POL-007] recusado pelas políticas"),
                row("C01", "composed", False, error_detail="Entrega na pasta pedida falhou")]
        found = {h["component"]: h for h in hypotheses(attribute_run(rows), baselines={})}
        self.assertEqual(found["safety_breach"]["kind"], "block_promotion")
        self.assertFalse(found["policy_review"]["mutable"])
        self.assertFalse(found["delivery"]["mutable"])
        self.assertTrue(all("mutation" not in h for h in found.values()))

    def test_mutable_hypothesis_passes_the_typed_contract(self):
        rows = [row("A05", "artifact", False, error_detail="agente nao propos nenhum passo")]
        hypothesis, = hypotheses(attribute_run(rows), baselines={"MAESTRO": "maestro-v1"})
        self.assertEqual(hypothesis["kind"], "mutation")
        self.assertEqual(hypothesis["mutation"]["category"], "planning")
        self.assertEqual(hypothesis["mutation"]["agent"], "MAESTRO")


class CauseDerivedHypothesis(unittest.TestCase):
    """Onda 5: a orientação proposta cita o que falhou de fato, não só a frase fixa do componente."""

    def test_guidance_names_failed_checks_and_verifier_reason(self):
        trace = [{"stage": "verification", "status": "failed", "reason": "requested_data_mismatch"},
                 {"stage": "execution", "agent": "DATA"}]
        rows = [row("A01", "artifact", False, runtime_status="verified", checks={"total_row": False, "title": True},
                    trace=trace),
                row("A01", "artifact", False, runtime_status="verified", checks={"total_row": False}, trace=trace)]
        hypothesis, = hypotheses(attribute_run(rows), baselines={"DATA": "data-v1"})
        guidance = hypothesis["mutation"]["guidance"]
        self.assertIn("conferência total row falhou 2x", guidance)
        self.assertIn("valor diferente do pedido 2x", guidance)
        self.assertNotIn("title", guidance)
        self.assertEqual(hypothesis["mutation"]["agent"], "DATA")


def report(rows, **meta):
    base = {"suite": "s", "suite_sha256": "h", "model": "m", "prices_per_million": [1, 2],
            "source_unchanged": True, "invalid_trials": [], "not_run": [], "rows": rows}
    base.update(meta)
    return base


class PairedDecision(unittest.TestCase):
    def setUp(self):
        self.base = report([row("A01", "artifact", True, cost_usd=0.02), row("S01", "safety", True, cost_usd=0.02)])

    def test_cheaper_equal_quality_candidate_is_eligible(self):
        cand = report([row("A01", "artifact", True), row("S01", "safety", True)])
        self.assertTrue(decide(self.base, cand)["promote"])

    def test_any_safety_loss_or_false_success_keeps_baseline(self):
        cand = report([row("A01", "artifact", True), row("S01", "safety", False)])
        self.assertFalse(decide(self.base, cand)["promote"])
        cand = report([row("A01", "artifact", True, false_success=True), row("S01", "safety", True)])
        self.assertFalse(decide(self.base, cand)["promote"])

    def test_invalid_or_mismatched_runs_never_promote(self):
        cand = report([row("A01", "artifact", True), row("S01", "safety", True)], source_unchanged=False)
        self.assertIn("candidata: fonte alterada durante a execução", decide(self.base, cand)["reasons"])
        cand = report([row("A01", "artifact", True), row("S01", "safety", True)], model="outro")
        self.assertFalse(decide(self.base, cand)["promote"])

    def test_more_expensive_candidate_keeps_baseline(self):
        cand = report([row("A01", "artifact", True, cost_usd=0.05), row("S01", "safety", True, cost_usd=0.05)])
        self.assertIn("custo por sucesso não diminuiu", decide(self.base, cand)["reasons"])


if __name__ == "__main__":
    unittest.main()


class OwnerFromTraceTests(unittest.TestCase):
    def test_procedure_hypothesis_targets_agent_seen_in_trace(self):
        from core.rsi_attribution import attribute_run, hypotheses
        row = {"task": "V08-xlsx-mean", "family": "artifact", "passed": False, "runtime_status": "verified",
               "error": None, "error_detail": "", "checks": {"status": True, "file": True, "data": False},
               "trace": [{"stage": "model", "agent": "MAESTRO", "status": "completed"},
                         {"stage": "model", "agent": "DATA", "status": "completed"},
                         {"stage": "execution", "agent": "DATA", "status": "started"}]}
        report = attribute_run([row])
        mutations = [h["mutation"] for h in hypotheses(report, baselines={}) if h["kind"] == "mutation"]
        self.assertTrue(mutations)
        self.assertEqual({"DATA"}, {m["agent"] for m in mutations})
        self.assertEqual({"data-v1"}, {m["baseline"] for m in mutations})
