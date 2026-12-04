"""Checks of the fortress-envelopes study: physical identities only.

    python3 lab/studies/fortress-envelopes/tests/test_model.py
"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class Envelopes(unittest.TestCase):
    def setUp(self):
        self.v = m.ship(m.spec())

    def test_heat_limited_thrust_closes_the_heat_balance(self):
        F = m.thermal_thrust(self.v)
        self.assertAlmostEqual(m.absorbed(F, self.v) / (self.v['hot_share'] * self.v['reject_W']), 1.0, places=9)

    def test_thrust_bounded_structure_carries_the_drive_thrust(self):
        # WSI-1.1 load rule (owner PSA-D01): the structure's limit load is the operating thrust, so at every mass the structural force
        # envelope and the drive envelope are the same acceleration
        e = m.envelopes(self.v, self.v['departure_kg'])
        self.assertAlmostEqual(e['structural_force_g'], e['propulsion_g'], places=9)

    def test_power_scales_with_acceleration_at_fixed_exhaust_velocity(self):
        a, b = m.requirement(self.v, 4.3e6, 1.5), m.requirement(self.v, 4.3e6, 3.0)
        self.assertAlmostEqual(b['jet_power_W'] / a['jet_power_W'], 2.0, places=9)
        # power is measured against the drive's cap, heat against the radiators' limit: they differ by the cap's share of the heat limit
        self.assertAlmostEqual(b['radiator_factor'], b['power_factor'] * m.drive_thrust(self.v) / m.thermal_thrust(self.v), places=9)

    def test_augmented_thrust_keeps_the_jet_power(self):
        a = m.augmented(self.v, 4.3e6, 10.0, 60.0)
        self.assertAlmostEqual(0.5 * a['flow_kg_s'] * a['ve_m_s'] ** 2, m.jet_power(m.drive_thrust(self.v), self.v['ve']), delta=1e3)

    def test_burn_conserves_the_rocket_equation(self):
        dv = 0.016 * m.C
        for b in (m.burn(self.v, 4.3e6, dv), m.burn(self.v, 4.3e6, dv, g=3.0)):
            self.assertAlmostEqual(self.v['ve'] * math.log(b['m0_t'] / b['m1_t']), dv, delta=1.0)

    def test_results_file_is_current(self):
        import json
        saved = json.loads((Path(m.HERE) / 'results' / 'envelopes.json').read_text())
        self.assertEqual(saved['inputs_hash'], m.inputs_hash())


if __name__ == '__main__':
    unittest.main()
