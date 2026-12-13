"""Invariants of the DUST-8 reconciled candidate (#79; outside CI, like every lab test): the record belongs to the pinned predecessor inputs,
the retained program values are untouched, every applied change has a basis and every pending one stays out of the ledger, the ledger adds up,
nothing gets protection credit, and the forced changes really answer the constraint that forces them.

    python3 lab/variants/reconciled-wayfarer/tests/test_reconcile.py          (~1 s)
"""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import reconcile as R  # noqa: E402

D = json.loads((HERE / 'results' / 'reconciled.json').read_text())


class Inputs(unittest.TestCase):
    def test_pinned_predecessors(self):
        self.assertEqual(D['pins'], R.PINS)
        self.assertEqual(D['pins_now'], R.PINS)

    def test_record_is_current(self):
        new = R.build(); new.pop('main', None); old = dict(D); old.pop('main', None)
        self.assertEqual(json.dumps(old, sort_keys=True), json.dumps(json.loads(json.dumps(new)), sort_keys=True))

    def test_review_reproduced_the_66_parts(self):
        self.assertTrue(D['clearances_rwc']['dws_review_reproduced'])


class Fixed(unittest.TestCase):
    def test_program_values(self):
        self.assertEqual(D['fixed'], dict(v_target_c=0.016, rating_MN=21.77, unverified_g=0.25, ceiling_K=2400.0, envelope_m=390.0, lambda_target=2.2))
        self.assertEqual(D['structure']['rating_MN'], 21.77)

    def test_reconciled_structure_holds_the_rating(self):
        s = D['structure']['reconciled']
        self.assertGreaterEqual(s['lam'], D['fixed']['lambda_target'])
        self.assertGreaterEqual(s['robust_limit_MN'], D['fixed']['rating_MN'])
        self.assertLessEqual(s['hull_u'], 1.0)

    def test_reroute_alone_would_not(self):
        rer = next(x for x in D['structure']['runs'] if 'rerouted' in x['run'])
        self.assertLess(rer['robust_limit_MN'], D['fixed']['rating_MN'])           # why A4 is forced


class Changes(unittest.TestCase):
    def test_every_applied_change_has_a_basis(self):
        for a in D['applied']:
            self.assertTrue(a['basis'] and a['source'], a['id'])
            self.assertTrue(any(k in a['basis'] for k in ('accepted', 'forced')), a['id'])

    def test_pending_not_in_the_ledger(self):
        items = ' '.join(r['item'] for r in D['mass']['rows']).lower()
        for word in ('foil', 'injector', 'tab'):
            self.assertNotIn(word, items)
        self.assertAlmostEqual(D['mass']['pending_t'], sum(p['mass_t'] for p in D['pending']), places=2)

    def test_ledger_adds_up(self):
        m = D['mass']
        self.assertAlmostEqual(m['applied_low_t'], sum(r['low'] for r in m['rows']), delta=0.05)
        self.assertAlmostEqual(m['applied_high_t'], sum(r['high'] for r in m['rows']), delta=0.05)
        self.assertLessEqual(m['applied_low_t'], m['applied_nominal_t']); self.assertLessEqual(m['applied_nominal_t'], m['applied_high_t'] + 1e-6)

    def test_forced_thermal_changes_meet_the_ceiling(self):
        t = D['thermal']
        self.assertGreater(t['armour_hottest_K']['dws66'], D['fixed']['ceiling_K'])
        self.assertLessEqual(t['armour_hottest_K']['reconciled'], D['fixed']['ceiling_K'])
        self.assertGreater(t['wide_plume_margin_deg']['reconciled'], t['wide_plume_margin_deg']['dws66'])

    def test_turret_table_follows_b3(self):
        st = {s['id']: s for s in D['states']}
        for sid in ('ACCELERATION', 'COAST'):
            self.assertEqual(st[sid]['turrets'][0]['state'], 'FORWARD')
            self.assertEqual(st[sid]['turrets'][0]['lid'], 'CLOSED')
        self.assertTrue(all(t['state'] == 'STOWED' and t['lid'] == 'CLOSED' for t in st['POWER_LOSS']['turrets']))
        self.assertEqual(len(D['states']), 8)


class Credit(unittest.TestCase):
    def test_zero_fiction_credit(self):
        for s in D['states']:
            for f in s['fiction']:
                self.assertEqual(f['credit'], 0, (s['id'], f['layer']))

    def test_named_gaps_stay(self):
        ids = {r['id'] for r in D['residual']}
        self.assertTrue({'R1', 'R2', 'R4', 'R5'} <= ids)
        self.assertFalse(D['thermal']['ledgers_booked'])


class Mission(unittest.TestCase):
    def test_single_leg_and_four_burn(self):
        m = D['mass']['mission_nominal']
        self.assertTrue(m['single_leg_closes'])
        self.assertLess(m['four_burn_c'], D['mass']['four_burn_baseline_c'])
        self.assertLess(D['mass']['four_burn_baseline_c'], D['fixed']['v_target_c'])     # the four-burn did not close before either


if __name__ == '__main__':
    unittest.main(verbosity=1)
