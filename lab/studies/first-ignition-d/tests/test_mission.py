"""Invariants of the XA-1 mission comparison (mission.py): canon reproduced, delta-v bookkeeping closed, results current.

    python3 -m unittest discover -s lab/studies/first-ignition-d/tests
"""
import json, math, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mission as ms


class Mission(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads((ms.HERE / 'results' / 'mission.json').read_text())

    def test_results_are_current(self):
        self.assertEqual(self.r['inputs_hash'], ms.inputs_hash(), 'rerun lab/studies/first-ignition-d/mission.py')

    def test_canon_first_ignition_reproduced(self):
        k = self.r['canon_kinematics']
        self.assertAlmostEqual(k['v_c'], ms.CANON['v_c'], places=6)
        self.assertAlmostEqual(k['x_AU'], ms.CANON['fi_AU'], places=4)

    def test_rocket_equation_closes(self):
        p = ms.PLANTS['V']; b = ms.fly(p, lambda t: ms.K, t_end=7.5 * ms.DAY)
        self.assertAlmostEqual(b['v_c'], p['ve'] * math.log(p['departure_t'] / b['m_t']) / ms.C, delta=1e-5)

    def test_stop_and_return_spend_no_more_than_the_tank(self):
        for e in self.r['cases'].values():
            for s in e['stop_and_return'].values():
                if s['can_stop']:
                    self.assertLessEqual(e['v_peak_c'] + 2 * s['return_v_c'], s['dv_left_c'] + 1e-9)


if __name__ == '__main__':
    unittest.main()
