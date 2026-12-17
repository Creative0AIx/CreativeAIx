"""Onda 5: Cognitive Replay refaz as decisões do host de uma execução gravada, sem efeito real."""
import unittest
from unittest.mock import patch

from core.cognitive_replay import CHANGES, MODEL, TOLERANCE, decide, fidelity, recorded_route, replay


class NoLearned:
    def plan_for(self, task):
        return None


class OneLearned:
    def plan_for(self, task):
        return {"learned_key": "k", "subtasks": [{"agent": "WEB", "steps": [
            {"action": "open_url", "params": {"url": "https://www.google.com/search?q=x"}}]}]}


class ReplayTests(unittest.TestCase):
    def test_unchanged_replay_reproduces_a_recorded_shortcut(self):
        entry = {"task": "abre o bloco de notas", "route": "atalho"}
        out = replay(entry, learned=NoLearned())
        self.assertEqual(out["route"], "atalho")
        self.assertTrue(out["reproduces"])
        self.assertTrue(all(step["simulated"] for step in out["steps"]))

    def test_changing_one_variable_changes_only_that_decision(self):
        entry = {"task": "abre o bloco de notas", "route": "atalho"}
        out = replay(entry, "sem_atalhos", learned=NoLearned())
        self.assertEqual(out["route"], MODEL)
        self.assertTrue(out["route_changed"])
        self.assertNotIn("reproduces", out)                      # só o replay sem mudança mede fidelidade

    def test_learned_routine_comes_first_and_steps_go_through_the_executor_policy(self):
        out = decide("pesquisa gatos no google", learned=OneLearned())
        self.assertEqual(out["route"], "aprendido")
        self.assertEqual(out["steps"][0]["action"], "open_url")
        self.assertTrue(out["steps"][0]["allowed"])
        self.assertEqual(decide("pesquisa gatos no google", change="sem_rotinas", learned=OneLearned())["route"],
                         "atalho")

    def test_disallowed_step_is_reported_not_run(self):
        class Bad:
            def plan_for(self, task):
                return {"learned_key": "k", "subtasks": [{"agent": "WEB", "steps": [{"action": "hotkey", "params": {}}]}]}
        step, = decide("x", learned=Bad())["steps"]
        self.assertFalse(step["allowed"])
        self.assertIn("nao autorizada", step["refusal"])

    def test_fixed_compute_switches_off_the_adaptive_decision(self):
        task = "crie um sistema completo de estoque com dashboard e relatório"
        self.assertEqual(decide(task, learned=NoLearned())["compute"]["shift"], 1)
        self.assertEqual(decide(task, change="computacao_fixa", learned=NoLearned())["compute"]["shift"], 0)

    def test_external_and_unknown_routes_are_not_counted_as_host_decisions(self):
        self.assertIsNone(recorded_route({"route": "externo"}))
        self.assertIsNone(recorded_route({}))
        self.assertEqual(recorded_route({"route": "conversa→maestro"}), MODEL)

    def test_fidelity_counts_only_runs_with_a_recorded_host_route(self):
        entries = [{"task": "abre o bloco de notas", "route": "atalho"},
                   {"task": "analise as vendas do trimestre", "route": "maestro"},
                   {"task": "x", "route": "externo"}, {"task": "y", "dry_run": True, "route": "atalho"}]
        out = fidelity(entries, learned=NoLearned())
        self.assertEqual((out["runs"], out["reproduced"]), (2, 2))
        self.assertTrue(out["within_tolerance"])
        self.assertEqual(out["tolerance"], TOLERANCE)

    def test_interventions_name_the_variable_that_changes_each_decision(self):
        from core.cognitive_replay import interventions
        rows = {r["change"]: r for r in interventions({"task": "abre o bloco de notas", "route": "atalho"},
                                                       learned=NoLearned())}
        self.assertEqual(rows["sem_atalhos"]["changes"], ["route"])
        self.assertEqual(rows["sem_rotinas"]["changes"], [])
        self.assertEqual(set(rows), {"sem_atalhos", "sem_rotinas", "computacao_fixa"})

    def test_unknown_change_is_refused(self):
        self.assertIn("nenhuma", CHANGES)
        with self.assertRaises(ValueError):
            decide("x", change="trocar_modelo", learned=NoLearned())


if __name__ == "__main__":
    unittest.main()
