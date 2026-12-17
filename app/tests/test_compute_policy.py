"""Computação adaptativa (core/compute_policy.py) e perfis de modelo medidos (core/model_profiles.py)."""
import unittest

from core import compute_policy as cp
from core.model_profiles import NO_MODEL, profiles


class AssessTests(unittest.TestCase):
    def test_short_operational_request_is_simple(self):
        self.assertEqual(cp.assess("abre o bloco de notas").difficulty, "simples")

    def test_project_request_is_hard(self):
        d = cp.assess("crie um sistema completo de estoque com dashboard, relatórios e testes")
        self.assertEqual((d.difficulty, d.shift), ("dificil", 1))

    def test_effect_never_goes_down(self):
        self.assertNotEqual(cp.assess("apaga o arquivo velho").difficulty, "simples")


class AdjustTests(unittest.TestCase):
    def test_steps_and_ceiling(self):
        simple, hard = cp.Decision("simples", -1, ""), cp.Decision("dificil", 1, "")
        self.assertEqual(cp.adjust("medium", simple), "low")
        self.assertEqual(cp.adjust("low", simple), "low")
        self.assertEqual(cp.adjust("medium", hard), "high")
        self.assertEqual(cp.adjust("high", hard), "high")                # teto da política
        self.assertEqual(cp.adjust("max", cp.Decision("dificil", 1, "", escalations=2)), "max")   # a pessoa manda
        self.assertIsNone(cp.adjust(None, simple))                       # padrão da API fica
        self.assertEqual(cp.adjust(None, hard), "medium")

    def test_no_scope_keeps_configured_effort(self):
        self.assertEqual(cp.effective("medium"), "medium")

    def test_escalation_inside_scope_is_bounded(self):
        with cp.scope("abre o bloco de notas"):
            self.assertEqual(cp.effective("medium"), "low")
            cp.escalate("plano ilegível")
            self.assertEqual(cp.effective("medium"), "medium")
            for _ in range(5):
                cp.escalate("de novo")
            self.assertEqual(cp.current().escalations, 2)
            self.assertEqual(cp.effective("medium"), "high")
            self.assertIn("escalado", cp.current().reason)
        self.assertIsNone(cp.current())

    def test_client_sends_the_adjusted_effort(self):
        from core.ai_client import effort_for
        with cp.scope("crie um sistema completo com dashboard e relatórios"):
            self.assertEqual(effort_for("claude-sonnet-5", cp.effective("medium")), "high")


class ModelProfileTests(unittest.TestCase):
    def run_(self, model, cost, verified, ms):
        by_model = {model: {"calls": 2, "cost_usd": cost}} if model else {}
        return {"success": verified, "verified": verified, "duration_ms": ms,
                "metrics": {"api_calls": 2 if model else 0, "cost_usd": cost, "by_model": by_model, "cost_known": True}}

    def test_cost_per_verified_and_no_model_baseline(self):
        items = [self.run_("sonnet", 0.02, True, 1000), self.run_("sonnet", 0.04, False, 3000),
                 self.run_("", 0.0, True, 200), {"dry_run": True, "metrics": {}}]
        rows = {r["model"]: r for r in profiles(items)}
        self.assertEqual(rows["sonnet"]["cost_per_verified"], 0.06)      # o custo da falha conta
        self.assertEqual((rows["sonnet"]["verified"], rows["sonnet"]["failed"]), (1, 1))
        self.assertEqual(rows["sonnet"]["median_ms"], 1000)
        self.assertEqual(rows[NO_MODEL]["cost_per_verified"], 0.0)
        self.assertTrue(rows[NO_MODEL]["small_sample"])

    def test_calls_without_model_detail_are_not_attributed(self):
        self.assertEqual(profiles([{"success": True, "metrics": {"api_calls": 3, "by_model": {}}}]), [])


if __name__ == "__main__":
    unittest.main()
