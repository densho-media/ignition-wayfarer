"""Invariants of the Fortress-S study (FX-S7): conservation and Stefan-Boltzmann, not the verdict's wording.

    python3 -m unittest discover -s lab/studies/fortress-s/tests
"""
import json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class FortressS(unittest.TestCase):
    def test_results_are_current(self):
        r = json.loads((m.HERE / 'results' / 'fortress_s.json').read_text())
        self.assertEqual(r['inputs_hash'], m.inputs_hash(), 'rerun lab/studies/fortress-s/model.py')

    def test_faster_burns_lose_less_time(self):
        t = [m.time_cost(g)['lost_days'] for g in (0.5, 1.0, 3.0)]
        self.assertEqual(t, sorted(t, reverse=True)); self.assertAlmostEqual(t[0] / t[2], 6.0, delta=1e-6)

    def test_radiator_temperature_follows_the_fourth_root(self):
        h = m.heat_at(m.FDA_ROWS[3]); h0 = m.heat_at(m.FDA_ROWS[0])
        self.assertAlmostEqual(h['T_same_area_K'] / h0['T_same_area_K'], (h['fusion_TW'] / h0['fusion_TW']) ** 0.25, delta=1e-9)

    def test_no_lever_closes_except_structure(self):
        r = m.result()
        self.assertEqual({x['id'] for x in r['levers'] if x['closes']}, {'structure'})


if __name__ == '__main__':
    unittest.main()
