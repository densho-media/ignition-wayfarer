"""DPA-2 pose checks (not part of the pipeline): python3 lab/variants/fiji-exhaust-modes/tests/test_poses.py

Physical invariants of the candidate only: the moving set is the L4 group, the WIDE pose keeps the clearance, the ship never grows,
thrust never rises and the pose change fits the engines-off flip window."""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import poses as P  # noqa: E402


class DPA2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = P.build()

    def test_moving_set_is_the_l4_group(self):
        m = self.out['moving_set']
        self.assertEqual(m['count'], 39)                       # DPA-1: the 39 L4 parts
        self.assertTrue(all(n.startswith(('VTX_L4_', 'VTX_Loop_Seat_L4')) for r in m['parts'].values() for n in r))

    def test_wide_pose_keeps_clearance(self):
        st = self.out['stroke']
        self.assertLessEqual(st['wide_m'], st['limit_m'] - P.cv('wide_margin_m') + 1e-9)
        self.assertLessEqual(st['limit_m'], st['dpa1_coil_vs_l3_m'])   # the full part check can only be tighter than coil-vs-L3
        for c in self.out['sweep']:
            self.assertGreaterEqual(c['min_gap_m'], P.cv('clearance_m') - 1e-9)

    def test_ship_never_grows(self):
        e = self.out['envelope']
        self.assertGreaterEqual(e['engine_aft_wide'], e['engine_aft_narrow'])
        self.assertLessEqual(e['ship_length_narrow_m'], e['ship_envelope_m'])

    def test_thrust_never_rises(self):
        self.assertLess(self.out['thrust']['thrust_ratio_wide'], 1.0)

    def test_pose_change_fits_flip(self):
        self.assertLess(self.out['sequence']['total_s'], self.out['sequence']['window_s'])

    def test_struts_reach(self):
        st = self.out['struts']
        self.assertGreaterEqual(st['reach_m'], st['length_narrow_m'])

    def test_directions_kept_apart(self):
        b = next(r for r in self.out['directions'] if r['state'] == 'BRAKING')
        self.assertEqual(b['thrust_on_ship'], [1, 0, 0]); self.assertEqual(b['velocity'], [-1, 0, 0])
        a = next(r for r in self.out['directions'] if r['state'] == 'ACCELERATION')
        self.assertEqual(a['velocity'], [1, 0, 0])

    def test_results_current(self):
        saved = json.loads((HERE / 'results' / 'dpa2.json').read_text())
        self.assertEqual(saved['inputs_hash'], self.out['inputs_hash'])


if __name__ == '__main__':
    unittest.main()
