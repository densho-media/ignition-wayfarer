"""Issue #18 burn care: physical invariants of the litter screen and the owner's extraction requirement (HUM-002: medically appropriate
extraction from every occupied sector, 15!A113), independent of Blender."""
from pathlib import Path
import math
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src/wayfarer'))
from spec import load
import burn_care as bc


class BurnCareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = load()[0]

    def test_right_angle_bend_of_a_thin_plank_is_the_classic_ladder_bound(self):
        # (a^(2/3) + b^(2/3))^(3/2): the longest thin rod round a right-angle corner between corridors a and b wide
        for a, b in ((1.0, 1.0), (1.5, 0.95), (0.7, 1.3)):
            self.assertAlmostEqual(bc.bend_limit(a, b, 0.0, 90.0, n=4000), (a**(2/3)+b**(2/3))**1.5, delta=1e-3)
        self.assertLess(bc.bend_limit(1.0, 1.0, 0.2, 90.0), bc.bend_limit(1.0, 1.0, 0.0, 90.0))   # thickness only shortens it

    def test_hauling_forces_follow_the_load(self):
        c = self.s['burn_care']; m = c['casualty_mass_kg']+c['litter']['mass_kg']
        self.assertAlmostEqual(bc.segment_load(self.s, 'lift', rise=1.0, g=1.5)['force_n'], round(m*9.80665*1.5, 1), places=1)
        self.assertAlmostEqual(bc.segment_load(self.s, 'drag', length=1.0, g=1.5)['force_n'], round(c['skin_friction']*m*9.80665*1.5, 1), places=1)
        self.assertEqual(bc.segment_load(self.s, 'drag', length=1.0, g=0.0)['force_n'], 0.0)

    def test_every_occupied_sector_has_a_litter_route_to_the_refuge_at_the_design_acceleration(self):
        out = bc.check(self.s)
        self.assertEqual(len(out['routes']), 6)
        for key, r in out['routes'].items():
            self.assertEqual(r['verdicts']['rigid'], 'PASS', key)
            self.assertTrue(r['all_moves_possible'], key)
            self.assertLessEqual(r['max_force_n'], self.s['burn_care']['capstan']['line_pull_n'], key)
        for f, h in out['hygiene'].items():
            self.assertTrue(h['passed'], f)


if __name__ == '__main__':
    unittest.main()
