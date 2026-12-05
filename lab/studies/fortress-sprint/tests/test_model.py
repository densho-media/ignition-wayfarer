"""Invariants of the fortress-sprint study (FD-S2): the rocket-equation closure, not the chosen numbers.

    python3 -m unittest discover -s lab/studies/fortress-sprint/tests
"""
import json, math, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class Sprint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = m.result(); cls.v = cls.r['ship']

    def test_canon_cruise_closes_on_its_own_ledger(self):
        a = self.v['thrust_N'] / (self.v['departure_t'] * 1e3)      # the canon drive at departure
        m0 = m.departure(self.v, a, self.v['alpha_W_kg'])
        self.assertIsNotNone(m0)

    def test_canon_exhaust_velocity_needs_the_least_specific_power(self):
        o = self.r['optimum_ve']
        self.assertAlmostEqual(o['ratio'], 1.0, delta=0.01)
        n, dv = self.v['burns'], self.v['dv_m_s']
        f = lambda ve: ve * math.exp(n * dv / ve)
        self.assertLess(f(n * dv), min(f(0.8 * n * dv), f(1.25 * n * dv)))

    def test_no_closure_at_3g_with_the_canon_power_system(self):
        self.assertIsNone(m.departure(self.v, 3 * m.G0, self.v['alpha_W_kg']))

    def test_required_specific_power_grows_with_acceleration(self):
        q = self.r['required']
        self.assertGreater(q['3']['factor_over_canon'], q['1.5']['factor_over_canon'])

    def test_results_are_current(self):
        saved = json.loads((Path(m.HERE) / 'results' / 'sprint.json').read_text())
        self.assertEqual(saved['inputs_hash'], m.inputs_hash())


if __name__ == '__main__':
    unittest.main()
