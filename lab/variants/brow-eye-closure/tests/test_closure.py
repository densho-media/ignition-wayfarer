"""DPA-6 Brow closure checks (not part of the pipeline): python3 lab/variants/brow-eye-closure/tests/test_closure.py

Physical invariants of the candidate only: the closed Brow carries no EYE well, port, eyelid, lid or EYE lance; every Eye and lance-panel
cell is a standard bumper plate again; the open share of the ram face falls to the Crown ports and the Lance hole; the optics are counted
once; the restored parts and the DPA-3 turret sweep keep positive clearance on the built ship; and nothing in the production model changes
(the pure-module patch is undone)."""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import closure as C  # noqa: E402


class Closure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = C.main()

    def test_wells_and_well_hardware_gone(self):
        b, a = self.out['before'], self.out['after']
        self.assertEqual(b['wells'], 4); self.assertEqual(a['wells'], 0)
        self.assertEqual(a['eye_ports'], 0); self.assertEqual(a['eye_lances'], 0); self.assertEqual(a['service_parts'], 0)
        self.assertEqual(a['truss_alternate'], 0); self.assertEqual(a['truss_removed'], 0)

    def test_cells_back_to_plates(self):
        b, a = self.out['before'], self.out['after']
        self.assertEqual(a['bumper_cells'], b['bumper_cells'] + b['wells'])     # each Eye cell becomes one standard plate
        self.assertEqual(a['lance_panel_cells'], 0)                             # the 24 lance panels are ordinary plates (already counted)

    def test_ram_face_more_closed(self):
        b, a = self.out['before'], self.out['after']
        self.assertLess(a['open_fraction'], b['open_fraction'])
        self.assertGreater(a['open_fraction'], 0.0)                             # Crown ports and the Lance hole stay open

    def test_generator_diff_matches(self):
        geo = json.loads((HERE / 'results' / 'closure_geometry.json').read_text())
        rem = geo['removed']
        for k in ('eye_well', 'eye_shutter', 'eye_lid', 'eye_window', 'eye_lance', 'eye_service'):
            self.assertIn(k, rem)
        self.assertNotIn('eye_well', geo['added']); self.assertNotIn('crown_port_cover', rem)   # Crown hardware is kept
        self.assertIn('Shield_Skin', geo['modified_names']); self.assertIn('Disruptor_Layer_01', geo['modified_names'])

    def test_optics_counted_once(self):
        led = self.out['ledger']
        self.assertTrue(led['optics']['moved_not_added'])
        lo, hi = led['net_vs_dpa3_review_state_t']['value']
        self.assertLess(hi, 0.0)                                                 # dropping the duplicate optics always saves mass

    def test_clearances_positive(self):
        c = self.out['checks']
        self.assertIsNotNone(c, 'run analyze_closure.py first')
        self.assertEqual(c['provenance']['missing_in_vehicle'], [])
        self.assertGreater(c['turret_sweep_min_gap_m'], 0.5)
        self.assertGreater(c['pylon_min_gap_m'], 0.0)
        self.assertGreaterEqual(c['worst_candidate_part']['min_gap_m'], c['worst_candidate_part'].get('production_min_gap_m', 0.0))

    def test_production_untouched(self):
        import spec as spec_mod
        import forward_shield as fsh
        s = spec_mod.load(ROOT)[0]
        self.assertEqual(len(fsh.wells(s)), 4)                                   # the patch is undone after main()
        self.assertIsNotNone(fsh.alternate(s))


if __name__ == '__main__':
    unittest.main()
