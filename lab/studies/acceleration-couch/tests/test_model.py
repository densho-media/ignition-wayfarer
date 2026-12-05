"""Invariants of the acceleration couch (FX-C1): physical bounds on trim, pressure and reach; the part list fits a berth couch.

    python3 -m unittest discover -s lab/studies/acceleration-couch/tests
"""
import json, math, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class Couch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads((m.HERE / 'results' / 'couch.json').read_text())

    def test_results_are_current(self):
        self.assertEqual(self.r['inputs_hash'], m.inputs_hash(), 'rerun lab/studies/acceleration-couch/model.py')

    def test_trim_stays_inside_minus_one_gz(self):
        t = self.r['orientation']['emergency_trim_deg']
        self.assertLessEqual(-10 * math.cos(math.radians(t)), m.ASSUME['trim_head_down_max_gz'] + 1e-6)

    def test_load_through_the_chest_beats_a_raised_back(self):
        row = {(x['body'], x['theta_deg']): x for x in self.r['sweep']}
        self.assertGreater(row[('natural', 90)]['emergency'], row[('natural', 75)]['emergency'])

    def test_pressure_grows_with_load(self):
        p = [x['peak_mmHg'] for x in self.r['pressure']['chosen_rows']]
        self.assertEqual(p, sorted(p))
        self.assertGreater(p[0], m.ASSUME['capillary_closure_mmHg'])        # cruise for days needs relief

    def test_reach_shrinks_with_load(self):
        b = [x['up_to_g'] for x in self.r['head_limbs']['bands'] if x['up_to_g'] != 'any']
        self.assertEqual(b, sorted(b))

    def test_parts_fit_the_berth_couch(self):
        for p in self.r['parts']:
            self.assertLess(abs(p['pos'][0]) + p['size'][0] / 2, 0.6, p['name'])
            self.assertTrue(-0.9 < p['pos'][2] < 1.4, p['name'])


if __name__ == '__main__':
    unittest.main()
