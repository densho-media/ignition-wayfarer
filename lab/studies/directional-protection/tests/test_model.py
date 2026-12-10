"""DPA-1 screening checks (not part of the pipeline): python3 lab/studies/directional-protection/tests/test_model.py"""
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import model as M  # noqa: E402


class DPA1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = M.build()

    def test_aftmost_part_is_l4(self):
        self.assertTrue(self.out['engine']['aftmost_part']['name'].startswith('VTX_L4_'))
        self.assertLess(self.out['engine']['l4']['x_aft'], self.out['engine']['l3']['x_aft'])

    def test_stroke_room(self):
        st = self.out['stroke']
        self.assertGreater(st['forward_stroke_coil_m'], 1.0)          # room to retract toward L3
        self.assertLess(st['aft_stroke_within_envelope_m'], 0.5)      # almost none to extend inside 390 m

    def test_wide_costs_thrust_and_speed(self):
        p = self.out['plume']
        self.assertLess(p['thrust_ratio_wide'], 1.0)
        self.assertLess(p['four_burn']['wide_braking_v_c'], p['four_burn']['released_v_c'])
        self.assertAlmostEqual(M.divergence(0.0), 1.0)

    def test_widening_lowers_fluence_and_residue_stays_harmful(self):
        n, w = (self.out['plume_screen']['modes'][m]['rows'] for m in ('NARROW', 'WIDE'))
        for a, b in zip(n, w):
            self.assertLess(b['fluence_J_m2'], a['fluence_J_m2'])
            for r in a['residue'] + b['residue']:
                self.assertLess(r['momentum_removed'], 1e-3)

    def test_no_plume_credit_in_baseline(self):
        legs = self.out['dust']['NOMINAL']['legs']
        self.assertGreater(legs['inbound']['engine_fronts']['events'], legs['nominal']['engine_fronts']['events'])
        self.assertGreater(legs['engine_out_pair']['meta']['brake_days'], 1.9 * legs['nominal']['meta']['brake_days'])

    def test_target_speed_unchanged(self):
        self.assertTrue(math.isclose(M.V_CRUISE, 0.016 * M.C))


if __name__ == '__main__':
    unittest.main()
