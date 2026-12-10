"""DPA-3 pose checks (not part of the pipeline): python3 lab/variants/eye-lance-modes/tests/test_poses.py

Physical invariants of the candidate only: the stowed turret sits inside the Brow shadow and the deployed one sees past the rim, the
Lance stays inside the released 390 m envelope and out of the plumes, it is in tension under thrust, the swing and deploy fit the
engines-off flip, the built-ship clearances stay positive, and the plume exclusion cone is honoured (no view along the braking
velocity while the engines burn)."""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import poses as P  # noqa: E402


class DPA3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = P.build()

    def test_turret_stowed_in_shadow_deployed_clear(self):
        t = self.out['turret']
        self.assertTrue(t['stowed']['inside_brow_shadow'])
        self.assertGreater(t['stowed']['aft_of_rim_m'], 0.0)            # never forward through the Brow
        self.assertGreater(t['deployed']['rim_clear_m'], 0.0)           # the window's inner edge clears the r 45 m rim
        self.assertTrue(all(s['x'] <= t['base']['hinge_x'] + 1e-9 for s in t['sweep']))   # the arm swings aft of the hinge

    def test_lance_inside_envelope_and_out_of_plumes(self):
        l = self.out['lance']
        self.assertGreaterEqual(l['deployed_tip_x'], l['envelope_aft_x'])
        self.assertGreater(l['stage_overlap_m'], 0.25 * P.cv('lance_stage_len_m'))
        self.assertLess(max(P.cv('lance_stage_radii_m')), l['lane']['free_radius_m'])
        for mode in l['plume'].values():
            for row in mode['rows']:
                self.assertGreater(row['clear_of_lance_m'], 0.0)

    def test_lance_in_tension(self):
        self.assertGreater(self.out['mass_loads']['loads']['lance_tension_kN'], 0.0)

    def test_motions_fit_the_flip(self):
        self.assertLess(P.cv('t_swing_s') + 2 * P.cv('t_lid_s'), 300.0)
        self.assertLess(P.cv('t_lance_s'), 300.0)

    def test_states_have_safe_defaults(self):
        e = {s['id']: s for s in self.out['eye_states']}
        self.assertEqual(e['POWER_LOSS']['hinge_deg'], e['STOWED']['hinge_deg'])
        self.assertEqual(e['POWER_LOSS']['lid'], 'CLOSED'); self.assertEqual(e['FAULT_HELD']['lid'], 'CLOSED')
        self.assertTrue(all(s['lid'] == 'CLOSED' or s['arm'] == 'LATCHED' for s in self.out['eye_states']))

    def test_no_shared_single_point(self):
        subs = self.out['coordination']['subsystems']
        self.assertEqual(len({s['power'] for s in subs[:3]}), 3)
        self.assertEqual(len({s['actuator'] for s in subs[:3]}), 3)

    def test_replay_keeps_rules(self):
        for k in self.out['replay']['keyframes']:
            thrusting = k['thrust_on_ship'] is not None
            for e in k['eye'].values():
                if thrusting:                                           # the arm never swings under thrust
                    self.assertIn(e['hinge_deg'], (0.0, 180.0))
                if e['lid'] == 'OPEN':
                    self.assertEqual(e['hinge_deg'], 180.0)
            if thrusting and 0.0 < k['lance']['extension_frac'] < 1.0:
                self.fail('Lance moving under thrust at frame %d' % k['frame'])
            if k['lance']['field'] == 'ON':
                self.assertEqual(k['lance']['extension_frac'], 1.0)

    def test_geometry_checks(self):
        g = self.out.get('geometry')
        if not g:
            self.skipTest('results/dpa3_geometry.json not present (analyze.py needs the built assets)')
        for t in g['turret_sweep']:
            self.assertGreater(t['worst']['min_gap_m'], 0.1)
        for r in g['lance']:
            self.assertGreater(r['min_gap_m'], 0.1)
        off = g['turret_off_axis_from_velocity_deg']
        self.assertGreaterEqual(off['WIDE'], P.D1.cv('theta_wide_deg'))      # the plumes hide the braking velocity direction
        self.assertGreaterEqual(off['NARROW'], P.D1.cv('theta_narrow_deg'))

    def test_results_current(self):
        saved = json.loads((HERE / 'results' / 'dpa3.json').read_text())
        self.assertEqual(saved['inputs_hash'], self.out['inputs_hash'])


if __name__ == '__main__':
    unittest.main()
