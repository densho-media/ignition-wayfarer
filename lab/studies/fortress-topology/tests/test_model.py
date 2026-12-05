"""Invariants of the topology study (FX-S6): the reference reproduces fortress-wsi, no lever adds mass, the checks are physical.

    python3 -m unittest discover -s lab/studies/fortress-topology/tests
"""
import json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class Topology(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads((m.HERE / 'results' / 'topology.json').read_text())

    def test_results_are_current(self):
        self.assertEqual(self.r['inputs_hash'], m.inputs_hash(), 'rerun lab/studies/fortress-topology/model.py')

    def test_reference_is_the_831_t_budget(self):
        self.assertAlmostEqual(self.r['fortress_f_added_t']['before'], 831, delta=2)

    def test_no_lever_adds_mass(self):
        for x in self.r['levers']['rows']:
            self.assertGreaterEqual(x['saving_t'], -0.5, x['id'])

    def test_smooth_onset_excites_less_than_a_linear_ramp(self):
        self.assertLess(m.dlf_ramp(0.13, 20, 'smooth'), m.dlf_ramp(0.13, 20, 'linear'))
        self.assertAlmostEqual(m.dlf_ramp(0.13, 400, 'linear'), 1.0, delta=0.01)        # a slow ramp is static

    def test_strut_bay_meets_the_buckling_factor(self):
        v = self.r['verify']; self.assertTrue(v['local_ok']); self.assertGreater(v['bay_m'], 4.0)


if __name__ == '__main__':
    unittest.main()
