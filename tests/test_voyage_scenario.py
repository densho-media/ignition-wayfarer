"""#202: the voyage the helm flies (data/simulations/wf_voyage_v1.json) is today's ship, arrives clear of every moon, never lights its
engine near the Yard, and matches the module that writes it. Encounters and continuity are the native Godot `voyage` checks."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src/wayfarer')]
import operating_point
import spec
import voyage_scenario

SHIP = spec.load()[0]
SCENARIO = json.loads(voyage_scenario.OUTPUT.read_text())
CATALOGUE = json.loads(voyage_scenario.CATALOGUE.read_text())
BODIES = {b['id']: b for b in CATALOGUE['bodies']}


def nearest_and_farthest_m(orbit):
    semi_major_m, shape = orbit['a_m'][0], orbit['eccentricity']
    eccentricity = abs(shape['x'][0])+abs(shape['y'][0])+abs(shape['turning'])
    return semi_major_m*(1-eccentricity), semi_major_m*(1+eccentricity)


class VoyageScenario(unittest.TestCase):
    def test_file_matches_its_source(self):
        self.assertEqual(json.loads(json.dumps(voyage_scenario.scenario(SHIP, CATALOGUE))), SCENARIO)

    def test_ship_is_the_released_operating_point(self):
        mission, ship = operating_point.mission(SHIP), SCENARIO['ship']
        self.assertEqual((ship['m0_kg'], ship['dry_kg']), (mission['departure_mass_kg'], mission['end_mass_kg']))
        self.assertAlmostEqual(ship['mdot_kg_s']*ship['ve_m_s'], operating_point.power_cap_N(SHIP), delta=1.0)

    def test_the_jet_is_weaker_than_sunlight_at_the_standoff(self):
        self.assertLess(voyage_scenario.jet_flux_w_m2(SHIP, SCENARIO['yard']['standoff_m']), voyage_scenario.SUNLIGHT_AT_1_AU_W_M2)

    def test_arrival_orbits_are_above_the_ground(self):
        for goal in SCENARIO['destinations']:
            radius_m = BODIES.get(goal['body'], {}).get('radius_m') if goal['body'] else None
            if radius_m:
                self.assertGreater(goal['radius_m'], 2*radius_m, goal['id'])

    def test_arrival_orbits_keep_clear_of_the_moons(self):
        for goal in SCENARIO['destinations']:
            for moon in CATALOGUE['bodies']:
                if goal['kind'] != 'ORBIT' or moon.get('centre') != goal['body'] or moon.get('orbit', {}).get('form') != 'ELLIPSE':
                    continue
                nearest_m, farthest_m = nearest_and_farthest_m(moon['orbit'])
                clear_m = max(nearest_m-goal['radius_m'], goal['radius_m']-farthest_m)
                self.assertGreater(clear_m, 3000e3, f"{goal['id']} and {moon['id']}")


if __name__ == '__main__':
    unittest.main()
