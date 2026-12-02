"""Checks of the human-acceleration model against its measured anchors and its own invariants.

    python3 lab/studies/human-acceleration/tests/test_model.py
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class Baseline(unittest.TestCase):
    def test_column_is_rho_g_h(self):
        self.assertAlmostEqual(m.column_mmhg(m.BODY, 1.0, 0.0), 1060 * 9.80665 * 0.30 / 133.322, places=6)

    def test_lying_endpoints_follow_the_centrifuge_curve(self):
        p = m.params()
        for a in m.ANCHORS:
            if a['axis'] == '+Gx' and a['id'] in ('A7', 'A8', 'A9', 'A10'):
                t = m.hold(p, a['g'], 90.0)['conscious']
                self.assertTrue(a['t_s'] / 1.5 < t < a['t_s'] * 1.5, (a, t))
        self.assertGreater(m.hold(p, 2.0, 90.0)['conscious'], 86400)             # 2 G for 24 h reached no limit
        self.assertTrue(1800 < m.hold(p, 4.0, 90.0)['conscious'] < 7200)         # about an hour at 4 G

    def test_saturation_at_6_gx(self):
        rows = m.run_profile((), 'couch', [(0, 1), (5, 6), (125, 6)], sample_s=5.0)
        self.assertTrue(84.0 < rows[-1][3] < 89.0, rows[-1])                      # 86 +/- 1 % after 2 min (Pollock 2021)

    def test_upright_relaxed(self):
        p = m.params()
        fast = m.hold(p, 4.2, 0.0, onset_g_s=1.0)                                 # rapid onset: vision goes near 4.2 Gz, not consciousness
        self.assertIsNotNone(fast['operate'])
        self.assertTrue(fast['conscious'] is None or fast['conscious'] > 240)
        t = m.hold(p, 7.0, 0.0, onset_g_s=6.0)['conscious']
        self.assertTrue(5.0 <= t < 9.0, t)                                        # never earlier than 5 s

    def test_suit_and_straining_reach_9_gz(self):
        r = m.hold(m.params(), 9.0, 0.0, 'gsuit', onset_g_s=3.0)
        self.assertGreaterEqual(r['conscious'], 15.0)
        self.assertLess(r['conscious'], 90.0)


class Stack(unittest.TestCase):
    def test_no_mod_helps_at_one_g_or_hurts_alone_at_rest(self):
        for mod in m.MOD_ORDER:
            p, s = m.params([mod]), m.new_state()
            for _ in range(600):
                r = m.step(p, s, 1.0, 0.0, 1.0)
            self.assertEqual(r['worst'], 0.0, mod)

    def test_full_stack_is_never_worse_than_natural(self):
        for posture in m.POSTURES:
            nat, full = m.envelope((), posture), m.envelope(m.MOD_ORDER, posture)
            for a, b in zip(nat, full):
                for k in ('operate', 'conscious', 'survive'):
                    self.assertGreaterEqual(b[k] if b[k] is not None else 1e12, a[k] if a[k] is not None else 1e12, (posture, a['g'], k))

    def test_failed_mod_returns_to_natural(self):
        self.assertEqual(m.params(['heart'], {'heart': 0.0})['body'], m.params()['body'])

    def test_targets(self):
        full = m.MOD_ORDER
        self.assertIsNone(m.duty(full, 3.0, 10, 7.55, dt=60.0)['ends_day'])       # 3 G lived through for the First Ignition burn
        self.assertIsNotNone(m.duty([], 3.0, 10, 7.55, dt=60.0)['ends_day'])
        self.assertGreater(m.hold(m.params(full), 10.0, 90.0)['operate'], 60.0)


if __name__ == '__main__':
    unittest.main()
