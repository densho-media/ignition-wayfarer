"""Checks of the fortress-architecture study: scaling identities only.

    python3 lab/studies/fortress-architecture/tests/test_model.py
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class Architecture(unittest.TestCase):
    def setUp(self):
        self.v = m.ship(m.spec())

    def test_strength_sized_paths_scale_with_g(self):
        for mode, mat in (('t', 'cfrp_ud'), ('c_stiffened', 'cfrp_qi')):
            a, b = m.spine(self.v, 1.5, mat, mode), m.spine(self.v, 10.0, mat, mode)
            self.assertAlmostEqual(b['mass_t'] / a['mass_t'], 10 / 1.5, places=6)
        self.assertAlmostEqual(m.ring(self.v, 10)['stays_t'] / m.ring(self.v, 1.5)['stays_t'], 10 / 1.5, places=6)

    def test_buckling_sized_shell_scales_slower_than_g_and_is_heavier(self):
        a, b = m.spine(self.v, 1.5, 'cfrp_qi', 'c_monocoque'), m.spine(self.v, 10.0, 'cfrp_qi', 'c_monocoque')
        self.assertLess(b['mass_t'] / a['mass_t'], 10 / 1.5)
        self.assertGreater(b['mass_t'], m.spine(self.v, 10.0, 'cfrp_qi', 'c_stiffened')['mass_t'])

    def test_tension_is_the_lightest_path(self):
        self.assertLess(m.spine(self.v, 10, 'cfrp_ud', 't')['mass_t'], m.spine(self.v, 10, 'cfrp_qi', 'c_stiffened')['mass_t'])
        r = m.ring(self.v, 10); self.assertLess(r['stays_t'], r['bending_spokes_t'] / 10)

    def test_stay_carries_the_rim_share(self):
        import math
        r = m.ring(self.v, 3.0)
        self.assertAlmostEqual(r['stay_tension_MN'] * 1e6 * math.sin(math.radians(m.ASSUME['stay_angle_deg'])),
                               self.v['ring_kg'] / self.v['spokes'] * 3.0 * m.G0, delta=1.0)

    def test_results_file_is_current(self):
        saved = json.loads((Path(m.HERE) / 'results' / 'architecture.json').read_text())
        self.assertEqual(saved['inputs_hash'], m.inputs_hash())


if __name__ == '__main__':
    unittest.main()
