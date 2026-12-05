"""Distributed Fiji Crown (FDA Phase VI): the owner numbers of the brief (1,100 t production, 800 t lightweight never replacing it,
FORTRESS 923 t, 0.05 s partner trip, R3 25 m chamfer) and the physical invariants (envelope, removal passage, no pulse machinery, one
mass owner whose ledger sums, the R3 cut keeps about 93 % of the HOT cells and none of the root band)."""
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'/'wayfarer'))
import spec  # noqa: E402
import fiji_crown as fc  # noqa: E402
import thermal_geometry as tg  # noqa: E402

S = spec.load(ROOT)[0]
D = fc.configurations(S)
C = D['configurations']


class Owner(unittest.TestCase):
    def test_configurations(self):
        self.assertEqual(set(C), {'ENGINEERING_REFERENCE', 'FICTIONAL_PRODUCTION', 'LIGHTWEIGHT_DEVELOPMENT'})
        self.assertEqual(S['fiji_crown']['selected_configuration'], 'FICTIONAL_PRODUCTION')
        self.assertEqual(C['FICTIONAL_PRODUCTION']['district_t'], 1100.0)
        self.assertEqual(C['LIGHTWEIGHT_DEVELOPMENT']['district_t'], 800.0)
        self.assertTrue(C['LIGHTWEIGHT_DEVELOPMENT']['fortress_mat2'])
        self.assertFalse(C['FICTIONAL_PRODUCTION']['fortress_mat2'])
        self.assertEqual(C['ENGINEERING_REFERENCE']['track'], 'RESEARCH')
        self.assertEqual(C['FICTIONAL_PRODUCTION']['design_accel_g'], 0.25)

    def test_fortress_and_partner_trip(self):
        self.assertEqual(D['fortress']['total_wsi_t'], 923.0)
        self.assertEqual(D['fortress']['partner_lag_s'], 0.05)

    def test_r3_chamfer(self):
        self.assertEqual(S['fiji_crown']['root']['chamfer_axial_m'], 25)
        ch = tg.chamfer_cells(S); d = tg.blade_of(S)
        gross = d['blade_length_m']*d['radial_pack_width_m']
        self.assertAlmostEqual(ch['gross_triangle_m2'], 0.5*25*d['radial_pack_width_m'], places=6)
        self.assertLess(ch['removed_m2'], ch['gross_triangle_m2'])
        self.assertTrue(0.90 < 1-ch['removed_m2']/gross < 0.95)
        self.assertEqual(ch['removed_root_cells'], 0)


class Invariants(unittest.TestCase):
    def test_fit_screen(self):
        for name, ok, note in fc.check(S):
            self.assertTrue(ok, f'{name}: {note}')

    def test_one_mass_owner(self):
        for n, c in C.items():
            L = c['ledger']
            self.assertAlmostEqual(sum(L['per_engine_t'].values()), L['engine_t'], places=6, msg=n)
            self.assertAlmostEqual(4*L['engine_t']+L['hub_t']+L['cradle_t'], L['district_t'], delta=1e-6*L['district_t'], msg=n)

    def test_departure_mass_conserved(self):
        for n, c in C.items():
            self.assertGreater(c['ship']['departure_t'], c['ship']['dry_t'], n)
            self.assertTrue(math.isfinite(c['verdicts']['four_burn_v_c']), n)


if __name__ == '__main__':
    unittest.main()
