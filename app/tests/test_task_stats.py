"""Estado único de um pedido e a contagem local de erros ("quantas tarefas erradas você tem?")."""
import unittest
from datetime import date

from core import task_stats
from core.action_result import plain_reason, status_of
from desktop import history_store


def row(identifier, started="2026-12-20T10:00:00", **fields):
    return {"id": identifier, "started_at": started, "ended_at": started, "success": False, **fields}


HISTORY = [
    row("a", "2026-11-22T09:00:00", success=True),                                  # registro antigo
    row("b", success=True, outcome="objective", goal_verified=True),
    row("c", success=True, outcome="operational", route="conversa"),
    row("d", success=True, outcome="operational", route="atalho"),
    row("e", outcome="failed", error="Passo que falhou — app_type"),
    row("f", outcome="failed", error="clarification_required"),
    row("g", outcome="uncertain"),
    row("h", outcome="partial"),
    row("i", outcome="policy_stop", status="policy_stop"),
    row("j", outcome="cancelled", status="cancelled"),
    row("k", success=True, outcome="simulated", dry_run=True),
    row("l", "2026-12-23T08:00:00", outcome="failed", error="Sem subtasks"),
]


class State(unittest.TestCase):
    def test_only_a_proven_failure_is_called_failure(self):
        states = {entry["id"]: status_of(entry) for entry in HISTORY}
        self.assertEqual(states, {"a": "executado", "b": "objetivo", "c": "respondido", "d": "executado",
                                  "e": "falhou", "f": "esclarecimento", "g": "incerto", "h": "parcial",
                                  "i": "recusado", "j": "cancelado", "k": "simulado", "l": "falhou"})
        self.assertEqual(status_of({"success": None}), "andamento")
        self.assertEqual(status_of({"success": False, "ended_at": None, "outcome": "failed"}), "falhou",
                         "a conversa é gravada antes do fim do registro: falha não vira 'em andamento'")
        self.assertEqual(plain_reason({"result": "⛔ A aba ativa mudou."}), "A aba ativa mudou.")
        self.assertEqual(status_of({"success": True, "verified": True, "outcome": "verified"}), "conferido")

    def test_history_header_does_not_count_waiting_or_cancelling_as_error(self):
        stats = history_store.stats(HISTORY)
        self.assertEqual(stats["total"], len(HISTORY))
        self.assertEqual(stats["judged"], len(HISTORY) - 3)
        self.assertEqual(stats["success_rate"], round(4 / 9 * 100, 1))


class Counting(unittest.TestCase):
    def test_the_answer_has_denominator_period_and_what_was_left_out(self):
        summary = task_stats.summarize(HISTORY, exclude={"l"})
        self.assertEqual((summary["failed"], summary["total"], summary["unconfirmed"]), (1, 10, 2))
        text = task_stats.describe(summary)
        self.assertIn("1 falhou de 10 pedidos (10%)", text)
        self.assertIn("22/11 a 20/12", text)
        self.assertIn("1 esperou uma resposta sua", text)
        self.assertIn("1 ficou sem confirmação", text)
        self.assertIn("registro antigo", text)
        self.assertNotIn("app_type", text, "nenhum texto de registro sai na resposta")

    def test_periods(self):
        today = date(2026, 12, 23)
        self.assertEqual(task_stats.period_of("quantos erros hoje?", today)[:2], ("2026-12-23", ""))
        self.assertEqual(task_stats.period_of("quantas falhas ontem", today)[:2], ("2026-12-22", "2026-12-23"))
        self.assertEqual(task_stats.period_of("nos últimos 3 dias", today)[0], "2026-12-21")
        self.assertEqual(task_stats.period_of("nesta semana", today)[0], "2026-12-21")
        self.assertEqual(task_stats.period_of("quantas tarefas erradas você tem?", today), ("", "", ""))
        summary = task_stats.summarize(HISTORY, since="2026-12-23")
        self.assertEqual((summary["failed"], summary["total"]), (1, 1))

    def test_only_questions_about_the_assistants_own_errors_are_answered_locally(self):
        for said in ("quantas tarefas erradas voce tem", "Quantos pedidos falharam nesta semana?",
                     "quantas vezes você errou hoje?", "quantos erros você cometeu?",
                     "quantas execuções não deram certo ontem"):
            with self.subTest(said=said):
                self.assertTrue(task_stats.is_count_question(said))
        for said in ("quantos erros tem nesse código?", "quantas vezes o teste falhou no log?",
                     "abra o bloco de notas", "corrija os erros do site", "quantas tarefas você fez hoje?",
                     "quantos erros de português há neste texto?"):
            with self.subTest(said=said):
                self.assertFalse(task_stats.is_count_question(said))


if __name__ == "__main__":
    unittest.main()
