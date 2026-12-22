"""Piloto persistente: passado o limite curto, segue só enquanto avança, sem disputar o mouse (core/persistence.py)."""
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import app_pilot as pilot_module
from core import persistence
from core.app_pilot import MAX_SECONDS, MAX_TURNS, AppPilot
from core.persistence import STALL, Persistence


def long_task(steps, *, persist=None, screens=None, mouse=None):
    """O piloto de janela numa tarefa de `steps` cliques; cada turno vê a tela `screens(n)`."""
    turn = [0]

    def snapshot(*_a, **_k):
        turn[0] += 1
        screen = (screens or (lambda n: f"passo {n}"))(turn[0])
        return SimpleNamespace(title="Planilha", elements=[1], render=lambda: screen)

    def model(*_a):
        if turn[0] > steps:
            return json.dumps({"action": "done", "result": "feito"})
        return json.dumps({"action": "click", "id": turn[0]})

    pilot = AppPilot(llm=Mock(side_effect=model), persist=persist)
    with patch.object(pilot_module, "window_from_handle", return_value=SimpleNamespace(handle=7)), \
            patch("core.automation._bring_to_front", return_value=True), \
            patch("core.automation._is_front", return_value=True), \
            patch("core.automation._shell_surface", return_value=False), \
            patch.object(pilot_module.B, "snapshot", side_effect=snapshot), \
            patch.object(pilot_module, "_view", side_effect=lambda _w: (turn[0],)), \
            patch.object(AppPilot, "_act", return_value=("janela mudou", "clique")):
        return pilot.run("preencher a planilha", 7, "Planilha")


def persistent(mouse=lambda: (10, 10), max_turns=30):
    return Persistence(MAX_TURNS, MAX_SECONDS, max_turns, 240, cursor=mouse)


class AppPilotPersistence(unittest.TestCase):
    def test_short_limit_alone_still_stops_a_long_task(self):
        result = long_task(20)
        self.assertEqual((result["ok"], len(result["trail"])), (False, MAX_TURNS))
        self.assertIn(f"Limite de {MAX_TURNS}", result["result"])

    def test_a_task_that_keeps_advancing_finishes(self):
        result = long_task(20, persist=persistent())
        self.assertEqual((result["ok"], result["status"], len(result["trail"])), (True, "done", 20))

    def test_stops_when_the_screen_stops_showing_anything_new(self):
        # Alterna entre duas telas já vistas: parece movimento e não é avanço
        result = long_task(100, persist=persistent(),
                           screens=lambda n: f"passo {n}" if n <= MAX_TURNS else f"volta {n % 2}")
        self.assertFalse(result["ok"])
        self.assertIn("nada novo", result["result"])
        self.assertLessEqual(len(result["trail"]), MAX_TURNS + STALL + 2)

    def test_hard_cap_ends_a_task_that_never_finishes(self):
        result = long_task(100, persist=persistent(max_turns=18))
        self.assertEqual((result["ok"], len(result["trail"])), (False, 18))

    def test_person_grabbing_the_mouse_pauses_the_extended_run(self):
        positions = iter([(10, 10)] * MAX_TURNS + [(900, 700)] * 50)
        result = long_task(40, persist=persistent(mouse=lambda: next(positions)))
        self.assertEqual((result["ok"], result["status"]), (False, "ask_user"))
        self.assertIn("pegou o mouse", result["say"])
        self.assertLess(len(result["trail"]), 20)

    def test_mouse_movement_inside_the_short_limit_changes_nothing(self):
        moves = iter(range(0, 100000, 500))
        result = long_task(8, persist=persistent(mouse=lambda: (next(moves), 0)))
        self.assertTrue(result["ok"])


class Configuration(unittest.TestCase):
    def test_config_sets_the_ceiling_and_zero_turns_it_off(self):
        for data, expected in (({"pilot.max_turns": 40, "pilot.max_seconds": 300}, (40, 300.0)),
                               ({"pilot.max_turns": 0}, (12, 60)),
                               ({}, (30, 240.0))):
            with self.subTest(data=data), patch("core.config.get_config",
                                                return_value=SimpleNamespace(get=lambda k, d=None: data.get(k, d))):
                keep = persistence.configured(12, 60)
                self.assertEqual((keep.max_turns, keep.max_seconds), expected)


if __name__ == "__main__":
    unittest.main()
