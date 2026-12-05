"""Invariants of the duty-cycle model (FX-M5): the order of the verdicts and the direction of each effect, not the schedule's tuning.

    python3 -m unittest discover -s lab/studies/sustained-burn/tests
"""
import json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class Ladder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = json.loads((Path(m.HERE) / 'results' / 'sustained.json').read_text())

    def test_results_are_current(self):
        self.assertEqual(self.res['inputs_hash'], m.inputs_hash(), 'rerun lab/studies/sustained-burn/model.py')

    def test_each_verdict_is_stricter_than_the_one_before(self):
        for body, lim in self.res['limits'].items():
            seq = [lim[k] or 1.0 for k in ('passenger', 'conscious', 'operational', 'sustainable')]
            self.assertEqual(seq, sorted(seq, reverse=True), body)

    def test_one_g_is_sustainable_for_every_body(self):
        for r in self.res['grid']:
            if r['g'] == 1.0:
                self.assertEqual(r['verdict'], 'SUSTAINABLE', r['body'])

    def test_a_weaker_mod_never_raises_a_limit(self):
        L = self.res['limits']
        for weak in ('stack_heart_half', 'stack_no_breath'):
            for k in ('passenger', 'conscious', 'sustainable'):
                self.assertLessEqual(L[weak][k], L['stack'][k] + 0.05, (weak, k))

    def test_conscious_is_not_sustainable(self):
        # the point of the model: for every body there are loads lived through conscious that are not sustainable
        for body, lim in self.res['limits'].items():
            self.assertLess(lim['sustainable'], lim['conscious'], body)

    def test_strain_only_falls_at_rest_below_every_threshold(self):
        r = m.run('stack', 1.0, days=2)
        self.assertTrue(all(d['evening_strain'] == 0 for d in r['rows']))


if __name__ == '__main__':
    unittest.main()
