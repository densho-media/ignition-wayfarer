"""Issue #386: the air of a leaking ring section and the balance of ring A obey their conservation laws."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import ring_leak
import ring_trim
import spec


class RingLeak(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = ring_leak.contract()['params']

    def test_a_leak_does_not_depend_on_the_time_step(self):
        full = self.p['kits']['180a']['full_kg']
        state = dict(ring_leak.whole(full), phase='LEAKING')
        for _ in range(100):
            state = ring_leak.advance(self.p, full, state, 36.0)
        once = ring_leak.advance(self.p, full, dict(ring_leak.whole(full), phase='LEAKING'), 3600.0)
        self.assertAlmostEqual(state['gas_kg'], once['gas_kg'], places=9)

    def test_time_to_low_oxygen_matches_the_bay_study(self):
        full = self.p['kits']['180a']['full_kg']
        self.assertAlmostEqual(ring_leak.seconds_to_oxygen(self.p, full, self.p['low_oxygen_kpa'])/60, 60.1, delta=0.1)

    def test_lost_air_comes_back_only_from_the_store(self):
        for kit in self.p['kits'].values():
            leaked, foamed, begun, done = ring_leak.rehearse(self.p, kit['full_kg'])
            self.assertLess(foamed['gas_kg'], leaked['gas_kg'])
            self.assertEqual((foamed['phase'], done['phase']), ('SEALED', 'PATCHED'))
            self.assertAlmostEqual(done['spent_kg'], kit['full_kg']-foamed['gas_kg'], places=9)

    def test_each_kit_stands_outside_the_section_it_mends(self):
        import ring_circulation
        node = next(d for d in ring_circulation.doors(spec.load(ROOT)[0], 1) if d['id'] == 'CIRC.AC2')
        self.assertEqual([self.p['kits'][k]['section'] for k in ('180a', '180b')], node['between'][::-1])


class RingTrim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = ring_trim.contract()['params']

    def test_equal_stores_a_third_of_a_turn_apart_cancel(self):
        self.assertLess(math.hypot(*ring_trim.imbalance_kg_m(self.p, ring_trim.even(self.p))), 1e-6)

    def test_water_is_moved_never_made(self):
        for step in ring_trim.rehearse(self.p):
            self.assertAlmostEqual(sum(step['kg']), 3*self.p['tank_kg'], places=6)
            self.assertGreaterEqual(min(step['kg']), 0.0)

    def test_the_rings_turn_against_each_other(self):
        rings = ring_trim.contract()['rings']
        self.assertEqual((rings['RING_A']['turns'], rings['RING_B']['turns']), (1, -1))

    def test_the_crew_at_one_table_needs_the_water_the_study_found(self):
        crowd = dict(ring_trim.even(self.p), place=0)
        self.assertAlmostEqual(math.hypot(*ring_trim.imbalance_kg_m(self.p, crowd)), 26880.0, places=6)
        trimmed = ring_trim.trim(self.p, crowd, 1e6)
        self.assertLess(math.hypot(*ring_trim.imbalance_kg_m(self.p, trimmed)), 1e-6)
        self.assertAlmostEqual(sum(max(0.0, kg-self.p['tank_kg']) for kg in trimmed['kg']), 568.5, delta=0.1)


if __name__ == '__main__':
    unittest.main()
