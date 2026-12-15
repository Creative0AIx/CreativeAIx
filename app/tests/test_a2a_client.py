"""Piloto A2A em loopback: consentimento, ledger, reconciliação, cancelamento, verificação e recusa de host externo."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.a2a_client import A2ADelegation, A2ADenied, endpoint_allowed
from core.task_ledger import LedgerUnavailable, TaskLedger
from scripts.pilot_a2a import LoopbackPeer, scenarios


class A2APilotTests(unittest.TestCase):
    def test_all_loopback_scenarios_pass(self):
        with TemporaryDirectory() as temporary:
            rows = scenarios(Path(temporary))
        self.assertEqual(6, len(rows))
        self.assertEqual([], [r for r in rows if not r["passed"]])

    def test_only_loopback_or_host_approved_https(self):
        self.assertTrue(endpoint_allowed("http://127.0.0.1:9/"))
        self.assertTrue(endpoint_allowed("http://[::1]:9/"))
        self.assertFalse(endpoint_allowed("https://agente.example/a2a"))
        self.assertTrue(endpoint_allowed("https://agente.example/a2a", approved=("https://agente.example/a2a",)))
        # Aprovação não rebaixa para texto claro nem vale para URL vizinha
        self.assertFalse(endpoint_allowed("http://agente.example/a2a", approved=("http://agente.example/a2a",)))
        self.assertFalse(endpoint_allowed("https://agente.example/outra", approved=("https://agente.example/a2a",)))

    def test_ledger_failure_blocks_transmission(self):
        with TemporaryDirectory() as temporary, LoopbackPeer() as peer:
            ledger = TaskLedger(Path(temporary) / "ledger")
            ledger.begin("a2a-sem-ledger", "revisar")
            delegation = A2ADelegation(ledger, "a2a-sem-ledger", peer.url)
            with patch.object(ledger, "_write", side_effect=LedgerUnavailable("disco cheio")):
                with self.assertRaises(LedgerUnavailable):
                    delegation.send("texto", consent=lambda q: True)
            self.assertEqual([], peer.received)

    def test_consent_question_names_host_and_size_not_content(self):
        questions = []
        with TemporaryDirectory() as temporary, LoopbackPeer() as peer:
            ledger = TaskLedger(Path(temporary) / "ledger")
            ledger.begin("a2a-pergunta", "revisar")
            with self.assertRaises(A2ADenied):
                A2ADelegation(ledger, "a2a-pergunta", peer.url).send(
                    "conteúdo sigiloso", consent=lambda q: questions.append(q) or False)
        self.assertIn("127.0.0.1", questions[0])
        self.assertNotIn("sigiloso", questions[0])


if __name__ == "__main__":
    unittest.main()
