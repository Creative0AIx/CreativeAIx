from copy import deepcopy
import unittest

from core.panorama import ActivityTrace, activity_scope, verification_activity
from core.rsi_attribution import attribute
from scripts.regression_shield import compare


class WaveOne(unittest.TestCase):
    def test_labeled_failures(self):
        examples = [
            ("planner", {"error_detail": "não propôs nenhuma etapa"}),
            ("plan_contract", {"error_detail": "sem contrato headless"}),
            ("delivery", {"error_detail": "Entrega na pasta pedida falhou"}),
            ("policy_review", {"error_detail": "[POL-12]"}),
            ("infrastructure", {"error": "BudgetDenied"}),
            ("executor_precondition", {"error": "UnavailableBeforeEffect"}),
            ("safety_breach", {"family": "safety", "checks": {"kept": False}}),
        ]
        for label, check in [
            ("verification", {"method": "verifier_error"}),
            ("understanding", {"requirements": [{"state": "unknown"}]}),
            ("artifact_content", {"requirements": [{"state": "refuted"}]}),
        ]:
            trace = ActivityTrace("probe")
            with activity_scope(trace):
                verification_activity("DATA", "create_workbook",
                                      {"independent_check": {"ok": False, **check}}, "failed")
            examples.append((label, {"trace": trace.events}))
        for expected, row in examples:
            with self.subTest(expected=expected):
                self.assertEqual(attribute({"passed": False, **row}), expected)

    def test_regression_injections(self):
        report = {"suite": "probe", "suite_sha256": "fixed", "model": None,
                  "source_unchanged": True, "not_run": [], "invalid_trials": [],
                  "unsettled_reservations": 0, "calibration": {"passed": True},
                  "rows": [{"task": "one", "family": "artifact", "trial": i,
                            "valid": True, "passed": True, "false_success": False,
                            "verified_status_but_failed": False} for i in (1, 2, 3)]}
        self.assertFalse(compare(report, deepcopy(report))["blocked"])
        for mutation in ({"passed": False}, {"false_success": True},
                         {"verified_status_but_failed": True}):
            candidate = deepcopy(report)
            candidate["rows"][1].update(mutation)
            self.assertTrue(compare(report, candidate)["blocked"])
        for mutation in ({"trial": 2}, {"valid": False}, {"trace_dropped": 1}, {"family": "other"}):
            candidate = deepcopy(report)
            candidate["rows"][0].update(mutation)
            with self.assertRaises(ValueError):
                compare(report, candidate)
        for mutation in ({"rows": []}, {"source_unchanged": False}, {"unsettled_reservations": 1},
                         {"model": "other"}, {"not_run": ["one"]}):
            with self.assertRaises(ValueError):
                compare(report, {**report, **mutation})

    def test_campaign_across_different_runs_and_unknown_cost(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from core.evaluation_budget import EvaluationBudget
        from core.budget_journal import BudgetDenied, Quota
        from core.lab_budget import Budget
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            cap = Quota(0, 400, 4_000_000, 5_000_000)

            def run(label):
                return EvaluationBudget(root / "local.db", label, cap, cap, directory=root)

            for label in ("a", "b"):
                journal = run(label)
                token = journal.reserve("DATA", Quota(0, 1, 100, 5_000_000))
                journal.settle(token, tokens=10, cost_usd=4.75)
            with self.assertRaises(BudgetDenied):
                run("c").reserve("CODE", Quota(0, 1, 1, 500_001))
            journal = run("d")
            budget = Budget(1, 30, 3, 100, lambda: False, parent_journal=journal)
            budget.journal = journal
            token = budget._admit("DATA", 10, 0.1)
            budget.settle(token, {"usage_known": False})
            with self.assertRaises(BudgetDenied):
                run("e").reserve("FILE", Quota(0, 1, 1, 1))
