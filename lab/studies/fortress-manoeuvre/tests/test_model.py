"""Checks of the fortress-manoeuvre study: kinematic identities only.

    python3 lab/studies/fortress-manoeuvre/tests/test_model.py
"""
import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class Manoeuvre(unittest.TestCase):
    def test_push_matches_a_numerical_integration(self):
        p = m.push(10.0, 60.0); r = p['ramp_s']; a = 10.0 * m.G0; dt = 0.001; v = x = t = 0.0
        while t < p['total_s']:
            f = min(1.0, t / r, (p['total_s'] - t) / r); v += a * f * dt; x += v * dt; t += dt
        self.assertAlmostEqual(v / 1e3, p['dv_km_s'], delta=0.02)
        self.assertAlmostEqual(x / 1e3, p['displacement_km'], delta=1.0)

    def test_turn_respects_the_lateral_limit(self):
        t = m.turn(4.3e6, 90.0, 22.5e6)
        alpha = 4 * math.radians(90) / t['seconds'] ** 2
        self.assertAlmostEqual(alpha * m.ASSUME['length_m'] / 2 / m.G0, m.ASSUME['lateral_end_g'], places=9)

    def test_emergency_needs_the_couch_or_the_stack(self):
        r = json.loads((Path(m.HERE) / 'results' / 'manoeuvre.json').read_text())
        self.assertEqual(r['inputs_hash'], m.inputs_hash())
        self.assertFalse(r['crew']['natural_upright']['stays_conscious'])
        self.assertTrue(r['crew']['stack_couch']['stays_conscious'])
        self.assertGreater(r['crew']['stack_couch']['min_capability'], r['crew']['natural_couch']['min_capability'])


if __name__ == '__main__':
    unittest.main()
