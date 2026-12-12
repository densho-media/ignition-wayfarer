"""DUST-1 (#62) examples: the unit type refuses mismatches, and the headline numbers match hand calculations and the source studies.

    python3 lab/studies/dust-protection-system/evidence/physics/tests/test_examples.py
Lab test, outside CI (owner D-T00-1).
"""
import json
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import examples as X  # noqa: E402


class Units(unittest.TestCase):
    def test_mismatch_raises(self):
        with self.assertRaises(TypeError):
            X.Q(1, kg=1) + X.Q(1, m=1)
        with self.assertRaises(TypeError):
            (X.Q(1, kg=1)).to('J')

    def test_derived_units(self):
        self.assertEqual(X.J_.d, (2, 1, -2, 0))
        self.assertEqual((X.T_ * X.m_).d, (X.N_ * X.s_ / X.C_).d)      # rigidity p/q is T m
        self.assertAlmostEqual((1000 * X.m_).to('km'), 1.0)


class Numbers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = X.build()

    def test_speed_energy(self):
        s = self.r['speed_and_scale']
        v = 0.016 * 299792458.0
        self.assertAlmostEqual(s['speed_km_s'], 4797, delta=1)
        self.assertAlmostEqual(s['energy_per_kg_J'] / (0.5 * v * v), 1.0, delta=1e-3)    # relativistic 0.02 % plus 4-figure rounding
        self.assertAlmostEqual(s['tnt_equivalent_per_kg_of_grain'], 2.75e6, delta=0.01e6)  # dust-impacts NOTES: 2.75 million
        self.assertAlmostEqual(s['energy_per_nucleon_keV'], 119, delta=1)                  # dust-impacts NOTES: 119 keV

    def test_breaching_grain_matches_dust_impacts(self):
        row = next(g for g in self.r['grain_table']['rows'] if g['diameter_um'] == 56)
        self.assertAlmostEqual(row['energy_J'] / 2.6e3, 1.0, delta=0.05)                   # dust-impacts: 2.6 kJ breaches 5 mm

    def test_vaporisation_is_negligible_energy_and_no_momentum(self):
        m = self.r['momentum_accounting']
        self.assertLess(m['vaporise_share_of_KE'], 1e-5)
        self.assertLess(m['ionise_share_of_KE'], 1e-5)
        self.assertAlmostEqual(m['momentum_N_s'], 2.299e-10 * 0.016 * 299792458.0, delta=1e-6)

    def test_rigidities(self):
        c = self.r['charge_and_rigidity']
        self.assertAlmostEqual(c['singly_ionised_20_u_ion_rigidity_T_m'], 1.0, delta=0.02)    # DPA-1: about 1 T m
        self.assertTrue(all(g['rigidity_T_m'] > 1e6 for g in c['naturally_charged_grains']))

    def test_isd_core_matches_ulysses(self):
        sys.path.insert(0, str(X.DUST_IMPORT))
        import t02_environment as E
        cs = dict(E.CASE['NOMINAL'], isd_tail='NONE')
        rho = E.mass_density('ISD', 50.0, cs)
        self.assertAlmostEqual(rho / 2.1e-24, 1.0, delta=0.05)                                # Krüger & Strub 2015: 2.1e-24 kg/m3

    def test_exposure_read_not_recomputed(self):
        ref = next(x for x in self.r['exposure_gaps']['rows'] if x['scenario'] == 'ref')
        self.assertAlmostEqual(ref['engine_fronts'], 21.3, delta=0.1)
        self.assertAlmostEqual(ref['stern_disc'], 61.2, delta=0.1)

    def test_committed_json_is_current(self):
        committed = json.loads((HERE.parent / 'examples.json').read_text())
        fresh = json.loads(json.dumps(self.r, ensure_ascii=False))
        self.assertEqual(committed, fresh, 'examples.json is stale: rerun examples.py')


if __name__ == '__main__':
    unittest.main()
