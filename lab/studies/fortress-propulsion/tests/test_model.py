"""Checks of the fortress-propulsion study: conservation identities only.

    python3 lab/studies/fortress-propulsion/tests/test_model.py
"""
import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class Propulsion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads((Path(m.HERE) / 'results' / 'propulsion.json').read_text())
        cls.v = m.env.ship(m.env.spec())

    def test_results_file_is_current(self):
        self.assertEqual(self.r['inputs_hash'], m.inputs_hash())

    def test_four_burns_spend_the_rocket_equation(self):
        c = self.r['cruise']
        self.assertAlmostEqual(c[0]['m0_t'] / c[-1]['m1_t'], math.exp(4 * 0.016 * m.C / self.v['ve']), places=6)
        for a, b in zip(c, c[1:]):
            self.assertAlmostEqual(a['m1_t'], b['m0_t'], places=6)
            self.assertGreater(b['g_start'], a['g_start'])           # constant thrust, falling mass

    def test_surge_keeps_jet_power_and_momentum(self):
        for s in self.r['surge']:
            self.assertAlmostEqual(0.5 * s['flow_kg_s'] * s['ve_m_s'] ** 2 / self.r['drive']['jet_power_W'], 1.0, places=9)
            self.assertAlmostEqual(s['flow_kg_s'] * s['ve_m_s'], s['g'] * m.G0 * s['mass_t'] * 1e3, delta=1.0)

    def test_sprint_heat_follows_stefan_boltzmann(self):
        s = self.r['sprint']['departure']
        self.assertAlmostEqual((s['T_at_canon_area_K'] / self.v['T_K']) ** 4, s['power_factor'] * m.env.drive_thrust(self.v) / m.env.thermal_thrust(self.v), places=6)


if __name__ == '__main__':
    unittest.main()
