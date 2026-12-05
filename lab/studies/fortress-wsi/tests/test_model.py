"""Invariants of the fortress-wsi study (FX-S4b): physics of the scaling, not the chosen numbers.

    python3 -m unittest discover -s lab/studies/fortress-wsi/tests
"""
import json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class FortressWSI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = m.result()

    def test_export_carries_the_operating_thrust(self):
        aft = [p for p in self.r['profile'] if -125 <= p['x'] <= -100]
        F = self.r['reference']['thrust_N'] / 1e6
        self.assertTrue(all(0.85 * F < -p['N_ref_MN'] < 1.05 * F for p in aft))

    def test_released_structure_carries_its_own_drive(self):
        lim = self.r['wsi_limits']
        self.assertGreaterEqual(lim['g_full'], lim['drive_g_full'])
        self.assertLess(lim['g_full'], 1.5)          # and not the FORTRESS cruise

    def test_core_mass_grows_with_the_load_and_the_farm_aft_is_lighter(self):
        c = [R['cores'] for R in self.r['regimes']]
        g = [R['g'] for R in self.r['regimes']]
        for k in ('B_keel_cfrp_qi', 'C_braced_cfrp_ud'):
            self.assertAlmostEqual(c[2][k]['mass_t'] / c[0][k]['mass_t'], g[2] / g[0], places=6)
        for x in c:
            self.assertLess(x['D_farm_aft_braced']['mass_t'], x['C_braced_cfrp_ud']['mass_t'])
            self.assertLess(x['C_braced_cfrp_ud']['mass_t'], x['B_keel_cfrp_qi']['mass_t'])

    def test_bulkheads_cut_the_tank_wall_with_the_column(self):
        t = self.r['regimes'][2]['tanks']['by_compartments']
        self.assertAlmostEqual(t['1']['wall_over_propellant_bottom'] / t['4']['wall_over_propellant_bottom'], 4.0, places=6)

    def test_slower_onset_lowers_the_dynamic_load(self):
        d = [row['dlf_f1_0.13'] for row in self.r['onset_dlf']]
        self.assertEqual(d, sorted(d, reverse=True))

    def test_results_are_current(self):
        saved = json.loads((Path(m.HERE) / 'results' / 'fortress_wsi.json').read_text())
        self.assertEqual(saved['inputs_hash'], m.inputs_hash())


if __name__ == '__main__':
    unittest.main()
