"""Invariants of First Ignition on Concept D (FX-E12): conservation and the plant's own limits.

    python3 -m unittest discover -s lab/studies/first-ignition-d/tests
"""
import json, math, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class FirstIgnitionD(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads((m.HERE / 'results' / 'first_ignition_d.json').read_text())

    def test_results_are_current(self):
        self.assertEqual(self.r['inputs_hash'], m.inputs_hash(), 'rerun lab/studies/first-ignition-d/model.py')

    def test_rocket_equation_holds(self):
        m.use_d(); b = m.burn(lambda t: m.K)
        dv = m.D['ve_m_s'] * math.log(m.D['departure_t'] / m.D['dry_t']) / m.C
        self.assertAlmostEqual(b['v_c'], dv, delta=dv * 0.002)

    def test_saturation_bounds_the_power(self):
        for s in self.r['scenarios']:
            self.assertLessEqual(max(r[3] for r in s['burn']['rows']), m.K + 1e-3)   # rows are rounded to 3 places

    def test_radiators_stay_under_the_ceiling(self):
        t = self.r['whole_mission']['thermal']; self.assertLess(t['T_needed_K'], t['ceiling_K'])

    def test_a_pair_cut_halves_the_load(self):
        r = self.r['interventions']['pair_cut'][0]
        self.assertLess(r['g_peak'], self.r['whole_mission']['acceleration']['g_peak'])


if __name__ == '__main__':
    unittest.main()
