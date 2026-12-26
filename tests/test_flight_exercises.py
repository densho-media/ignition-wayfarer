"""#253: the helm's exercises on distance and speed (data/simulations/wf_flight_exercises_v1.json) are written from the ship's own numbers,
the return flight spends no propellant twice, and nothing is claimed about the shield beyond its tests. Playing them is the native
`flight_exercises` check."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src/wayfarer')]
import flight_exercises
import spec
import voyage_scenario

SHIP = spec.load()[0]
EXERCISES = json.loads(flight_exercises.OUTPUT.read_text())
VOYAGE = json.loads(voyage_scenario.OUTPUT.read_text())
TRIPS = EXERCISES['return']['trips']


class FlightExercises(unittest.TestCase):
    def test_file_matches_its_source(self):
        self.assertEqual(json.loads(json.dumps(flight_exercises.exercises(SHIP))), EXERCISES)

    def test_every_place_is_a_destination_of_the_helm(self):
        known = {d['id'] for d in VOYAGE['destinations']}
        self.assertLessEqual({*EXERCISES['delay']['places'], *EXERCISES['sunlight']['places'], EXERCISES['return']['destination']}, known)

    def test_the_way_home_uses_only_what_the_way_out_left(self):
        dry_kg = VOYAGE['ship']['dry_kg']
        for trip in TRIPS:
            self.assertGreaterEqual(trip['out']['stopped_kg'], dry_kg*(1-1e-9))
            if trip['home']:
                self.assertEqual(trip['home']['start_kg'], trip['out']['stopped_kg'])
                self.assertGreaterEqual(trip['home']['stopped_kg'], dry_kg*(1-1e-9))

    def test_the_mission_speed_comes_home_with_nothing_left_and_twice_that_speed_does_not_come_home(self):
        by_speed = {round(trip['out']['speed_share_of_c'], 3): trip for trip in TRIPS}
        self.assertAlmostEqual(by_speed[0.016]['home']['speed_share_of_c'], 0.016, places=6)
        self.assertEqual(by_speed[0.016]['left_share'], 0.0)
        self.assertGreater(by_speed[0.008]['left_share'], 0.0)
        self.assertIsNone(by_speed[0.032]['home'])

    def test_a_burn_agrees_with_steps_of_constant_thrust(self):
        ship = VOYAGE['ship']
        way = TRIPS[1]['out']
        mass_kg, speed_m_s, metres, step_s = ship['m0_kg'], 0.0, 0.0, 600.0
        for _ in range(round(way['faster_s']/step_s)):
            gained_m_s = ship['ve_m_s']*math.log(mass_kg/(mass_kg-ship['mdot_kg_s']*step_s))
            metres += (speed_m_s+gained_m_s/2)*step_s
            speed_m_s += gained_m_s
            mass_kg -= ship['mdot_kg_s']*step_s
        self.assertAlmostEqual(mass_kg/way['cruising_kg'], 1.0, places=3)
        self.assertAlmostEqual(metres/(EXERCISES['return']['distance_au']*voyage_scenario.AU_M*way['faster_share']), 1.0, places=3)

    def test_the_shield_rule_is_silent_beyond_the_tests(self):
        for impact in EXERCISES['dust']['impacts']:
            self.assertEqual(impact['within_tests'], impact['speed_m_s'] <= 10e3)
            self.assertEqual(impact['rule_stops_kg'] is not None, impact['within_tests'])


if __name__ == '__main__':
    unittest.main()
