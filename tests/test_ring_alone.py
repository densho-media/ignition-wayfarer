"""Issues #399 and #403: either ring keeps its six people alive with the other empty and dark, and a machine that stops shows in what its people breathe, feel and drink."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import ring_alone
import ring_provisions as rp


class RingAlone(unittest.TestCase):
    def test_six_people_live_in_either_ring_without_the_other(self):
        for ring in 'AB':
            with self.subTest(ring=ring):
                p, q, pv, seen = ring_alone.swap_and_live(6, 10, ring=ring)
                limits = ring_alone.limits(p)
                self.assertLess(max(r['celsius'] for r in seen), limits['warmest_c'])
                self.assertLess(max(r['co2_share'] for r in seen), limits['co2_share'])
                self.assertGreater(min(r['clean_water_kg'] for r in seen), 0.5*seen[0]['clean_water_kg'])
                self.assertLess(max(abs(v) for v in rp.ledgers(q, pv).values()), 1e-6)

    def test_lit_farms_give_oxygen_without_making_the_ring_too_warm_for_six(self):
        p, q, pv, seen = ring_alone.swap_and_live(6, 5, with_farms=True)
        self.assertLess(max(r['celsius'] for r in seen), ring_alone.limits(p)['warmest_c'])
        self.assertGreater(ring_alone.from_the_farms(q, pv, 6, 5)['oxygen_share'], 0.0)
        self.assertLess(max(abs(v) for v in rp.ledgers(q, pv).values()), 1e-6)

    def test_what_one_stopped_machine_changes(self):
        reading_that_rises = {'air unit': 'co2_share', 'cooling (both loops)': 'celsius', 'power line A': 'celsius', 'waste dryer': 'wet_waste_kg'}
        for machine, reading in reading_that_rises.items():
            _, before, seen = ring_alone.after_a_stop(6, ring_alone.STOPS[machine], 1, 1)
            self.assertGreater(seen[-1][reading], 1.2*before[reading], machine)
        _, before, seen = ring_alone.after_a_stop(6, ring_alone.STOPS['water membranes'], 1, 1)
        self.assertLess(seen[-1]['clean_water_kg'], before['clean_water_kg'])


if __name__ == '__main__':
    unittest.main()
