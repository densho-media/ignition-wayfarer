"""Invariants of the #57 lab variant (outside CI, like every lab test): nothing the issue fixes moves, nothing required is deleted, the
candidate stays out of the radiator zone and the comms sweeps, and the FE is in equilibrium.

    python3 lab/variants/habitat-crown-bracing/tests/test_variant.py          (~20 s)
"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import variant as V  # noqa: E402

S = V.load_spec()


class Habitat(unittest.TestCase):
    def setUp(self):
        self.h = V.habitat(S)

    def test_rings_and_tab_area_unchanged(self):
        r = self.h['rings']
        self.assertEqual((r['A'], r['B'], r['r_outer']), ((62.06, 66.06), (68.06, 72.06), 30.0))
        b, a = self.h['tabs_before'], self.h['tabs_after']
        self.assertAlmostEqual(b['x'][1] - b['x'][0], a['x'][1] - a['x'][0], places=9)
        self.assertEqual((b['r'], b['blades'], b['per_blade']), (a['r'], a['blades'], a['per_blade']))

    def test_tabs_leave_the_rotor_bay(self):
        self.assertGreater(self.h['tabs_after']['x'][0], self.h['rings']['B'][1] + 2.0)

    def test_collar_legs_rerouted_not_deleted(self):
        legs = self.h['legs']
        self.assertEqual(len(legs), 12)
        for l in legs:
            self.assertAlmostEqual(math.hypot(*l['head'][1:]), 33.95, places=2)     # chord nodes kept
            self.assertLess(l['new_foot'][0], l['old_foot'][0])
        self.assertGreater(self.h['gaps_after']['ringA_aft_to_collar_leg'], self.h['gaps_before']['ringA_aft_to_collar_leg'])


class Crown(unittest.TestCase):
    def test_candidate_stays_aft_of_the_radiators_and_out_of_comms_sweeps(self):
        import layout
        x_rad = layout.origins(S)['RADIATOR_AFT']
        for dx in V.PARAMS['shifts_m']:
            s = V.shifted(S, dx)
            for m in V.crown_members(s, 'C'):
                if m['role'] == 'production':
                    continue
                self.assertLess(max(m['p0'][0], m['p1'][0]) + m['r'], x_rad, m['name'])
                self.assertTrue(V._clear(s, m['p0'], m['p1'], m['r']), m['name'])

    def test_production_paths_kept(self):
        b = {m['name'] for m in V.crown_members(S, 'B')}; c = {m['name'] for m in V.crown_members(S, 'C')}
        kept = {n for n in b if 'Thrust_Strut_' not in n or n.startswith('CL_Hub')} - {n for n in b if 'Flank_Tie' in n}
        self.assertTrue(kept <= c)
        self.assertEqual(sum(1 for n in c if 'AFrame' in n), 16)

    def test_equilibrium(self):
        M = V.Model(S, 'C', {})
        M.apply(V.CASES[0], 21.77); R = M.solve()
        Fx = sum(v[0] for v in R['reactions'].values())
        applied = sum(L[0] for L in M.F.loads.values())
        self.assertAlmostEqual(-Fx / applied, 1.0, places=6)

    def test_envelope(self):
        self.assertGreaterEqual(V.envelope(S, V.PARAMS['review_shift_m'])['margin_production_m'], 0.0)
        self.assertLess(V.envelope(S, V.PARAMS['review_shift_m'])['margin_with_stern_lance_m'], 0.0)


if __name__ == '__main__':
    unittest.main()
