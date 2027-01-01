"""Issue #386: the air of a leaking ring section and the balance of ring A obey their conservation laws."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import bay_fire
import ring_bays
import ring_leak
import ring_match
import ring_services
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
        import ring_circulation
        ship = spec.load(ROOT)[0]
        minutes = lambda full_kg: ring_leak.seconds_to_oxygen(self.p, full_kg, self.p['low_oxygen_kpa'])/60
        for ring, kit in ((1, '180a'), (2, 'B180a')):
            section = next(c for c in ring_circulation.compartments(ship, ring, with_bays=False) if c['id'] == self.p['kits'][kit]['section'])
            bays_shut_kg = section['gross_m3']*ring_circulation.gas_density(ship)
            self.assertAlmostEqual(minutes(bays_shut_kg), 60.1, delta=0.1)
            self.assertGreater(minutes(self.p['kits'][kit]['full_kg']), 2*minutes(bays_shut_kg))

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


class BayFire(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = bay_fire.contract()['params']
        cls.ship = spec.load(ROOT)[0]

    def test_every_open_machine_bay_can_be_flooded_alone(self):
        opened = {p['id'] for ring in (1, 2) for p in ring_bays.opened(self.ship, ring) if p['kind'] == 'machine'}
        self.assertEqual(set(self.p['bays']), opened)
        for bay in self.p['bays'].values():
            self.assertEqual(sum(key in bay for key in ('equipment', 'line', 'pumps')), 1)

    def test_a_practice_does_not_depend_on_the_time_step(self):
        for bay in self.p['bays'].values():
            for until_s in (90.0, 500.0, 1200.0):
                small = bay_fire.close_and_flood()
                for _ in range(100):
                    small = bay_fire.advance(self.p, bay, small, until_s/100)
                once = bay_fire.advance(self.p, bay, bay_fire.close_and_flood(), until_s)
                self.assertEqual(small['phase'], once['phase'])
                for amount in ('co2_kg', 'waited_s', 'new_air_kg'):
                    self.assertAlmostEqual(small[amount], once[amount], places=9)

    def test_no_fire_burns_in_the_flooded_bay_and_the_study_s_amount_is_enough(self):
        study_kg = 40.0
        for bay in self.p['bays'].values():
            flooded = bay_fire.advance(self.p, bay, bay_fire.close_and_flood(), bay['co2_kg']/self.p['co2_kg_s']+1.0)
            self.assertEqual(flooded['phase'], 'WAITING')
            self.assertAlmostEqual(bay_fire.oxygen_share(self.p, bay, flooded), self.p['fire_dies_at_oxygen_share'], places=12)
            self.assertLess(bay['co2_kg'], study_kg)

    def test_the_carbon_dioxide_left_over_does_not_make_the_ring_s_people_unwell(self):
        ring = ring_services.params(self.ship)
        for bay in self.p['bays'].values():
            done = bay_fire.advance(self.p, bay, bay_fire.close_and_flood(), bay_fire.lasts_s(self.p, bay)+1.0)
            self.assertEqual(done['phase'], 'OPEN')
            left_mol = bay_fire.co2_left_kg(self.p, bay, done)/ring_services.M_CO2
            ring_mol = ring['P_Pa']*ring['V_m3']/(ring_services.R*ring['T0'])
            self.assertLess(ring['co2_target']+left_mol/ring_mol, ring['co2_max'])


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



class RingMatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = ring_match.contract()['params']

    def test_water_or_speed_leaves_less_momentum_than_the_ship_allows(self):
        self.assertGreater(ring_match.left_over_n_m_s(self.p, ring_match.UNMATCHED), self.p['allowed_residual_N_m_s'])
        for way in ring_match.WAYS:
            self.assertLess(abs(ring_match.left_over_n_m_s(self.p, ring_match.matched(self.p, way))), 1e-6*self.p['allowed_residual_N_m_s'], way)


if __name__ == '__main__':
    unittest.main()
