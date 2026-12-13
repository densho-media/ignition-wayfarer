"""Consistency checks of the committed #74 results (no FE run; standard library only).

    python3 lab/studies/crown-structural-reverification/tests/test_results.py
"""
import json
import unittest
from pathlib import Path

R = Path(__file__).resolve().parents[1] / 'results'
RATING = 21.77


def load(name):
    return json.loads((R / name).read_text())


class Results(unittest.TestCase):
    def test_57_frames_reproduced(self):
        fr = load('crown_frames.json')
        want = {('B', 'verified'): 98.6, ('C', 'verified'): 104.6, ('B', 'narrow'): 192.6, ('C', 'narrow'): 195.2}
        for (d, r), t in want.items():
            self.assertAlmostEqual(fr['frames'][f'{d}_{r}']['crown_mass_t'], t, delta=0.06, msg=(d, r))

    def test_runs_at_verified_rating_and_pinned_inputs(self):
        fr = load('crown_frames.json')
        for name in ('wsc_PSA_control.json', 'wsc_B_verified_released.json', 'wsc_C_verified_released.json',
                     'wsc_C_verified_rerouted.json'):
            d = load(name)
            self.assertAlmostEqual(d['check']['thrust_MN'], RATING, delta=0.01, msg=name)
            self.assertEqual(d['inputs']['crown_frames'], fr['inputs_hash'], name)
            self.assertEqual(d['inputs']['closure'], 'P4_WSI11i2h_byp.json', name)

    def test_operations_envelope_and_stability(self):
        for name in ('wsc_B_verified_released.json', 'wsc_C_verified_released.json'):
            c = load(name)['check']
            self.assertLessEqual(c['fda_operations']['util_hull_max'], 1.0, name)
            self.assertLessEqual(c['fda_operations']['util_crown_max'], 1.0 + 2e-3, name)
            self.assertGreaterEqual(c['lam_min'], 2.2, name)
            self.assertGreater(c['psa_envelope']['util_hull_max'], 1.0, name)  # sustained 3-of-4 is not qualified

    def test_reroute_lowers_lambda_and_collar_fix_restores_it(self):
        self.assertLess(load('wsc_C_verified_rerouted.json')['check']['lam_min'], 2.2)
        fix = {round(r['radius_factor'], 2): r for r in load('collar_fix.json')}
        self.assertGreaterEqual(fix[1.05]['lam_static'], 2.2)

    def test_ledger_scope(self):
        led = load('ledger.json')['fda']
        self.assertAlmostEqual(led['thrust_structure_and_cradle_t'],
                               led['engine_thrust_structure_4_t'] + led['cradle_t'], delta=1e-6)


if __name__ == '__main__':
    unittest.main()
