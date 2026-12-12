"""DPA-6 integration checks (not part of the pipeline): python3 lab/studies/dpa-integration/tests/test_integrate.py

Invariants of the packet: it reads the five program results and the closure without changing their numbers, keeps the verified
21.77 MN rating as the reference, never credits the plume or the Lance field, and records that wide braking costs more four-burn speed
than the MAT2-F margin can carry."""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import integrate as I  # noqa: E402


class Integrate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = I.build(); cls.src = I.load()

    def test_reads_sources_unchanged(self):
        for k in ('dpa1', 'dpa2', 'dpa3', 'dpa4', 'closure'):
            self.assertEqual(self.out['sources'][k]['inputs_hash'], self.src[k]['inputs_hash'])
        self.assertEqual(self.out['budgets']['mission']['reference_leg']['value'], self.src['dpa4']['headline'])

    def test_verified_rating_is_reference(self):
        t = self.out['budgets']['thrust_structure']
        self.assertEqual(t['verified_rating_MN']['value'], 21.77)
        self.assertTrue(all(x > 21.77 for x in t['candidate_thrusts_MN']['value']))
        self.assertLessEqual(self.out['budgets']['mission']['reference_leg']['value']['max_thrust_MN'], 21.77 + 1e-9)

    def test_no_protection_credit(self):
        txt = json.dumps(self.out)
        self.assertIn('zero', self.out['budgets']['exposure']['note'])
        self.assertGreater(self.out['budgets']['exposure']['reference_leg_breaches']['stern_disc'], 0.1)
        self.assertNotIn('credited 1', txt)

    def test_wide_braking_exceeds_mat2_margin(self):
        m = self.out['budgets']['mission']
        self.assertGreater(m['wide_braking_equivalent_t']['value'], m['mat2_four_burn_v_c']['margin_t'])

    def test_options_and_rows(self):
        self.assertEqual([o['id'] for o in self.out['options']][0], 'I1')
        ids = [r['id'] for r in self.out['proposed_register_rows']]
        self.assertEqual(len(ids), len(set(ids)))
        reg = (I.ROOT / 'references/fiction_deltas.toml').read_text()
        self.assertTrue(all(f'id = "{i}"' not in reg for i in ids))       # drafted, not written, and not a duplicate


if __name__ == '__main__':
    unittest.main()
