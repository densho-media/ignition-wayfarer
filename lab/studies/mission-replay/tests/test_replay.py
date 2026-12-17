"""DPA-4 mission replay checks (not part of the pipeline): python3 lab/studies/mission-replay/tests/test_replay.py

Physical invariants and continuity only: the integrator reproduces DPA-1's single leg and its dust counts, every scenario reaches 0.016 c
and stops, the rocket equation and mass hold, the verified 21.77 MN rating is respected wherever it is claimed, the three directions stay
apart, no protective credit enters the dust counts, every DPA-2/DPA-3 interlock holds on every row, the replay starts and ends in the
DPA-3 states, and the committed results are current."""
import json
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import replay as R  # noqa: E402


class DPA4(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out, cls.film = R.build()
        cls.sc = {x['id']: x for x in cls.out['scenarios']}
        cls.s = R.ship()
        cls.dpa1 = json.loads(R.DPA1.read_text())

    def test_reproduces_dpa1_single_leg(self):
        items = R.dust_items(self.dpa1)
        legs = self.dpa1['dust']['NOMINAL']['legs']
        for leg, brake, key in (('outbound', 'NARROW', 'nominal'), ('outbound', 'WIDE', 'wide_braking'), ('inbound', 'NARROW', 'inbound')):
            T, rows = R.run(self.s, dict(id='v', profile='DPA1', brake=brake, leg=leg, fault=None), items, self.dpa1, fine=8)
            sm = R.summary(self.s, T, rows)
            self.assertAlmostEqual(sm['accelerate']['days'], self.dpa1['plume']['accelerate']['days'], delta=0.01)
            self.assertAlmostEqual(sm['brake']['days'], self.dpa1['plume']['braking'][brake]['braking_days'], delta=0.01)
            for face in ('engine_fronts', 'stern_disc', 'brow'):
                self.assertAlmostEqual(sm['exposure'][face] / legs[key][face]['events'], 1.0, delta=0.01, msg=f'{key} {face}')

    def test_every_scenario_reaches_target_and_stops(self):
        for k, c in self.out['checks'].items():
            self.assertTrue(c['reaches_target'], k)
            self.assertTrue(c['v_end_zero'], k)
            self.assertTrue(c['monotonic_mass'], k)
            self.assertAlmostEqual(self.sc[k]['summary']['v_max_c'], 0.016, delta=1e-9)

    def test_rocket_equation_and_mass(self):
        ve = self.s['ve']; m0 = self.s['departure_t']
        for k, x in self.sc.items():
            sm = x['summary']
            self.assertAlmostEqual(sm['accelerate']['propellant_t'], m0 * (1 - math.exp(-R.V_TARGET / ve)), delta=0.5)
            ve_b = ve * (self.s['wide_ratio'] if x['brake'] == 'WIDE' else 1.0)
            m1 = m0 - sm['accelerate']['propellant_t']
            self.assertAlmostEqual(sm['brake']['propellant_t'], m1 * (1 - math.exp(-R.V_TARGET / ve_b)), delta=0.5)
            self.assertAlmostEqual(sm['end_t'] + sm['propellant_t'], m0, delta=0.5)
            self.assertGreater(sm['propellant_left_t'], 0.0)

    def test_verified_rating_and_design_g(self):
        for k, x in self.sc.items():
            sm = x['summary']
            self.assertLessEqual(sm['max_accel_g'], 0.25 + 1e-6, k)
            if x['profile'] == 'CAP':
                self.assertTrue(sm['within_verified_rating'], k)
            else:
                self.assertFalse(sm['within_verified_rating'], k)      # the comparison must say that it exceeds the verified rating

    def test_directions_stay_apart(self):
        rows = self.film['rows']
        for r in rows:
            if r['thrust_on_ship'] is not None:
                self.assertEqual(r['thrust_on_ship'], [1.0, 0.0, 0.0])
            if r['phase'] == 'ACCELERATION' and r['speed_c'] > 0:
                self.assertGreater(r['velocity_body'][0], 0.99)
            if r['phase'] == 'BRAKING':
                self.assertLess(r['velocity_body'][0], -0.99)
                self.assertGreater(r['incoming_dust_body'][0], 0.99)

    def test_no_protective_credit(self):
        a, b = self.sc['ref']['summary']['exposure'], self.sc['engine_out']['summary']['exposure']
        for k in ('engine_fronts', 'stern_disc'):
            self.assertAlmostEqual(a[k], b[k], delta=1e-9 * max(1.0, a[k]))     # two plumes or four: the Science Baseline credits none
        self.assertGreaterEqual(a['engine_fronts'], self.sc['narrow']['summary']['exposure']['engine_fronts'])   # wide brakes longer

    def test_interlocks_and_continuity(self):
        for k, c in self.out['checks'].items():
            self.assertEqual(c['interlock_violations'], 0, f'{k}: {c["first"]}')
            self.assertTrue(c['start_matches_dpa3_frame_1'], k)
            self.assertTrue(c['end_matches_dpa3_safe'], k)

    def test_display_clock_and_film(self):
        for x in self.sc.values():
            d = x['rows']['disp']; t = x['rows']['t']
            self.assertTrue(all(b >= a for a, b in zip(d, d[1:])))
            self.assertTrue(all(b > a for a, b in zip(t, t[1:])))
        f = [r['display_s'] for r in self.film['rows']]
        self.assertTrue(all(b > a for a, b in zip(f, f[1:])))
        for x in self.sc.values():                  # exported mission times keep their durations (the flip is 300 s, not rounded away)
            c = x['clock']
            self.assertTrue(all(b[0] > a[0] and b[1] > a[1] for a, b in zip(c, c[1:])))
            flip = [sp for sp in x['spans'] if sp['phase'] == 'FLIP']
            self.assertEqual(len(flip), 1)
            self.assertAlmostEqual(flip[0]['t1'] - flip[0]['t0'], R.SRC['t_flip_s'][0], delta=0.2)

    def test_results_current(self):
        committed = json.loads((HERE / 'results' / 'dpa4.json').read_text())
        self.assertIsNone(replay_mismatch(committed, self.out))

    def test_results_check_rejects_changes(self):
        committed = json.loads((HERE / 'results' / 'dpa4.json').read_text())
        changed_input = dict(committed, inputs_hash='0' * 16)
        changed_identity = dict(committed, model_base=dict(committed['model_base'], baseline='references/baseline_never_recorded'))
        changed_source = dict(committed, model_base=dict(committed['model_base'], dpa3='0' * 16))
        changed_result = dict(committed, headline=dict(committed['headline'], trip_days=committed['headline']['trip_days'] + 1))
        for case in (changed_input, changed_identity, changed_source, changed_result):
            self.assertIsNotNone(replay_mismatch(case, self.out))


def recorded_baselines():
    register = json.loads((HERE.parents[2] / 'references' / 'baselines.json').read_text())
    return {register['current'], *(entry['baseline'] for entry in register['history'])}


def replay_mismatch(committed, rebuilt):
    if committed['inputs_hash'] != R.inputs_hash():
        return 'inputs changed'
    pinned = committed['model_base']['baseline']
    if pinned not in recorded_baselines():
        return f'baseline {pinned} is not recorded in references/baselines.json'
    expected = dict(rebuilt, model_base=dict(rebuilt['model_base'], baseline=pinned))
    if json.dumps(committed, separators=(',', ':')) != json.dumps(expected, separators=(',', ':')):
        return 'results differ'
    return None

if __name__ == '__main__':
    unittest.main()
