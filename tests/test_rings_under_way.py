"""#443: the rings on a voyage, without the flight. Time stops before people come to harm, by the joined ship's own limits."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'tools')]
import ring_provisions as rp
import rings_under_way as ruw

PARTS = ruw.parts()
DAY_S = ruw.DAY_S
CASES = {case['name']: case for case in ruw.deeds()}


class RingsUnderWay(unittest.TestCase):
    def test_time_stops_before_harm_and_a_deed_lets_it_go_on(self):
        stale = ruw.fly(PARTS, CASES['stale_air'])
        self.assertEqual([who for _, who in stale['stops']], ['AIR.A'])
        self.assertLess(stale['stops'][0][0], 4*DAY_S)
        warm = ruw.fly(PARTS, CASES['warm_ring'])
        self.assertEqual([who for _, who in warm['stops']], ['COOLING.B'])

    def test_an_empty_pantry_still_holds_a_day_of_food(self):
        flown = ruw.fly(PARTS, CASES['empty_pantry'])
        self.assertEqual([who for _, who in flown['stops']], ['FOOD'])
        eaten_a_day_kg = sum(PARTS['doc']['people'].values())*rp.params(PARTS['services'])['food_kg_d']
        left_kg = flown['looks'][-1]['food_store']
        self.assertGreater(left_kg, PARTS['doc']['people_wait']['food_left_days']*eaten_a_day_kg)

    def test_the_game_gets_the_limits_of_the_joined_ship(self):
        package = ruw.package()
        doc = PARTS['doc']
        self.assertEqual(package['clock'], doc['clock'])
        self.assertEqual(package['people_wait'], doc['people_wait'])


if __name__ == '__main__':
    unittest.main()
