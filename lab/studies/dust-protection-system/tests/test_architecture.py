"""Lab test for the DUST-4 synthesis (outside CI): python3 lab/studies/dust-protection-system/tests/test_architecture.py"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import architecture as A  # noqa: E402


class Architecture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out, cls.res, cls.geo, cls.d5 = A.build()          # build() stops if the DPA-4 counts are not reproduced

    def test_d5_meets_the_rule_on_its_design_leg(self):
        ref = self.out['exposure']['with_d5']['ref']
        self.assertLessEqual(ref['engine_fronts'], A.RULE * 1.01)
        self.assertLessEqual(ref['stern_disc'], A.RULE * 1.01)

    def test_d5_does_not_close_inbound_braking(self):
        self.assertGreater(self.out['exposure']['with_d5']['inbound']['stern_disc'], 10 * A.RULE)
        self.assertFalse(self.out['passive_stern']['inbound_nominal']['fits_before_exit_plane'])

    def test_nominal_annulus_fits_inside_the_envelope(self):
        n = self.d5['NOMINAL']
        self.assertTrue(n['fits_before_exit_plane'])
        self.assertLess(n['standoff_m'], n['room_m'])

    def test_stand_off_beats_monolithic_armour_on_the_disc(self):
        n = self.d5['NOMINAL']
        self.assertLess(n['annulus_panel_t'], n['disc_monolithic_t'])

    def test_deflection_share_is_geometry(self):
        for row in self.out['deflection']['rows']:
            self.assertAlmostEqual(row['share_of_momentum'], 45.0 / (row['range_km'] * 1e3), delta=1e-3 * row['share_of_momentum'])

    def test_fiction_never_acts_and_matrix_is_complete(self):
        ids = {L['id']: L for L in A.LAYERS}
        for lid, cells in A.MATRIX.items():
            cells = cells.split()
            self.assertEqual(len(cells), len(A.STATE_ORDER))
            if ids[lid]['standing'].startswith('FICTION'):
                self.assertNotIn('A', cells, lid)
        for t in A.THREATS:
            for lid in t['response']:
                self.assertIn(lid, ids)


if __name__ == '__main__':
    unittest.main()
