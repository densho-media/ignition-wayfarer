"""#249: the helm's cooling exercise (data/simulations/wf_cooling_exercise_v1.json) is written from the ship's heat budget, three blades
carry the full engine, two do not, and every pump it names is a part of the ship. The flight itself is the native `cooling_practice` check."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src/wayfarer')]
import cooling_exercise
import spec

SHIP = spec.load()[0]
EXERCISE = json.loads(cooling_exercise.OUTPUT.read_text())
HEAT = EXERCISE['heat']


class CoolingExercise(unittest.TestCase):
    def test_file_matches_its_source(self):
        made = cooling_exercise.exercise(SHIP, json.loads(cooling_exercise.EVA_OPERATIONS.read_text()))
        self.assertEqual(json.loads(json.dumps(made)), EXERCISE)

    def test_three_blades_carry_the_full_engine_and_two_do_not(self):
        self.assertEqual(len(EXERCISE['blades']), 3)
        self.assertLess(HEAT['drive_W'], HEAT['limit_W'])
        self.assertGreater(HEAT['drive_W'], HEAT['limit_W']*2/3)

    def test_the_lithium_stays_liquid_and_under_its_limit(self):
        self.assertLess(HEAT['freezes_K'], HEAT['clock_waits_K'])
        self.assertLess(HEAT['clock_waits_K'], HEAT['sheet_K'])
        self.assertLess(HEAT['sheet_K'], HEAT['highest_K'])

    def test_every_blade_names_its_own_pumps(self):
        names = [pump for blade in EXERCISE['blades'] for pump in blade['pumps']]
        self.assertEqual(len(set(names)), 6)
        for blade in EXERCISE['blades']:
            for pump in blade['pumps']:
                self.assertIn(f"_{blade['azimuth_deg']:.0f}_", pump)


if __name__ == '__main__':
    unittest.main()
