"""Invariants of the campaign (FX-E10): the automation flies what is committed, strain carries over, the stack never does worse.

    python3 -m unittest discover -s lab/studies/burn-campaign/tests
"""
import json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class Campaign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = json.loads((m.HERE / 'results' / 'campaign.json').read_text())
        cls.runs = {(r['setting'], r['body']): r for r in cls.res['runs']}

    def test_results_are_current(self):
        self.assertEqual(self.res['inputs_hash'], m.inputs_hash(), 'rerun lab/studies/burn-campaign/model.py')

    def test_committed_burns_are_always_flown(self):
        for r in self.runs.values():
            burns = {a['seg']: a['burn_s'] for a in r['automation']}
            self.assertGreaterEqual(burns['emergency1'], 45); self.assertGreaterEqual(burns['emergency2'], 60)

    def test_the_stack_never_does_worse_than_the_natural_body(self):
        for st in self.res['settings']:
            n, s = self.runs[(st, 'natural')], self.runs[(st, 'stack')]
            self.assertGreaterEqual(s['tasks_done'], n['tasks_done']); self.assertLessEqual(s['strain_end'], n['strain_end'])
            self.assertGreaterEqual(s['after']['work_10g_s'], n['after']['work_10g_s'])

    def test_carried_strain_shortens_the_next_emergency(self):
        n = self.runs[('corridor', 'natural')]['after']
        self.assertLess(n['work_10g_s'], n['work_10g_fresh_s'])

    def test_reaction_mass_is_counted_once_per_burn(self):
        r = self.runs[('corridor', 'stack')]; F = m.FDA
        want = sum(F['emergency_10g_t_per_min'] * a['burn_s'] / 60 for a in r['automation'] if a['seg'].startswith('emergency')) \
            + sum(F['surge_3g_t_per_h'] * a['burn_s'] / 3600 for a in r['automation'] if a['seg'] == 'surge')
        self.assertAlmostEqual(r['reserve_used_t'], want, delta=0.2)


if __name__ == '__main__':
    unittest.main()
