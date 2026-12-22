"""Planos gravados no RSI de 21/12/2026: o pedido de mover/copiar saía do planejador sem a operação."""
import logging
import os
import tempfile
import unittest
from unittest.mock import Mock

from agents.file_agent import FileAgent, _detect_operation


def step(action, **params):
    return {"action": action, "params": params}


def agent(second):
    bare = FileAgent.__new__(FileAgent)
    bare.logger = logging.getLogger("test")
    bare._call_and_validate = Mock(return_value={"ok": bool(second), "steps": second, "reason": ""})
    return bare


class ActAfterLooking(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = tmp.name
        with open(os.path.join(self.ws, "2025-jan.txt"), "w") as handle:
            handle.write("a")

    def path(self, *parts):
        return os.path.join(self.ws, *parts)

    def test_folder_creation_without_the_move_gets_a_second_round(self):
        first = [step("list_files", path=self.ws), step("create_folder", path=self.path("2025"))]
        moved = first[1:] + [step("move_file", source=self.path("2025-jan.txt"),
                                  destination=self.path("2025", "2025-jan.txt"))]
        bare = agent(moved)
        self.assertEqual(bare._act_after_looking("move", first, "mova"), moved)
        bare._call_and_validate.assert_called_once()

    def test_plan_that_still_does_not_act(self):
        only_reads = [step("list_files", path=self.ws)]
        self.assertEqual(agent(only_reads)._act_after_looking("move", only_reads, "mova"), [])
        mixed = only_reads + [step("create_folder", path=self.path("backup"))]
        self.assertEqual(agent(only_reads)._act_after_looking("copy", mixed, "backup"), mixed)

    def test_listing_a_destination_before_it_exists_is_dropped(self):
        plan = [step("list_files", path=self.ws), step("list_files", path=self.path("backup")),
                step("copy_file", source=self.path("2025-jan.txt"), destination=self.path("backup", "2025-jan.txt"))]
        kept = agent([])._act_after_looking("copy", plan, "copie")
        self.assertEqual([s["action"] for s in kept], ["list_files", "copy_file"])
        self.assertEqual(kept[0]["params"]["path"], self.ws)
        self.assertEqual([s["step"] for s in kept], [1, 2])

    def test_listing_after_the_operation_is_kept(self):
        plan = [step("copy_file", source=self.path("2025-jan.txt"), destination=self.path("b", "x.txt")),
                step("list_files", path=self.path("b"))]
        self.assertEqual(agent([])._act_after_looking("copy", plan, "copie e liste"), plan)

    def test_join_is_a_move_request(self):
        self.assertEqual(_detect_operation("Junte em Financeiro os arquivos que começam com fatura"), "move")


if __name__ == "__main__":
    unittest.main()
