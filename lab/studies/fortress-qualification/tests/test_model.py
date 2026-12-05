"""Invariants of the Fortress-F qualification (FX-S8): the solvers reproduce textbook beams, the margins and the deck are physical.

    python3 -m unittest discover -s lab/studies/fortress-qualification/tests
"""
import json, math, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class Qualification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads((m.HERE / 'results' / 'qualification.json').read_text())

    def test_results_are_current(self):
        self.assertEqual(self.r['inputs_hash'], m.inputs_hash(), 'rerun lab/studies/fortress-qualification/model.py')

    def uniform(self, n=60, L=100.0, mass=1e5, EA=1e10, EI=1e12):
        dx = L / n
        xs = [(i + 0.5) * dx for i in range(n)]
        return xs, [mass / n] * n, [(EA, EI)] * (n - 1), L, mass, EA, EI

    def test_free_free_beam_matches_the_textbook(self):
        xs, ms, seg, L, mass, EA, EI = self.uniform()
        f = m.lateral_modes(xs, ms, seg)[0]
        expect = 22.373 / (2 * math.pi * L * L) * math.sqrt(EI / (mass / L))
        self.assertAlmostEqual(f / expect, 1.0, delta=0.02)

    def test_free_free_bar_matches_the_textbook(self):
        xs, ms, seg, L, mass, EA, EI = self.uniform()
        f = m.axial_modes(xs, ms, seg)[0]
        expect = 1 / (2 * L) * math.sqrt(EA / (mass / L))
        self.assertAlmostEqual(f / expect, 1.0, delta=0.02)

    def test_a_slow_ramp_is_static(self):
        self.assertAlmostEqual(m.dlf(1.0, 60.0), 1.0, delta=0.01)
        self.assertGreater(m.dlf(1.0, 0.0), 1.9)                     # a step doubles the response

    def test_every_load_case_holds_its_ultimate_margin(self):
        for x in self.r['margins']:
            self.assertGreaterEqual(x['MS_ultimate'], 0.0, x['case'])

    def test_deck_cone_is_lighter_than_a_beam_deck(self):
        d = self.r['deck']; self.assertLess(d['cone_total_t'], d['beam_deck_t'])

    def test_joints_fit_their_allowance(self):
        n = self.r['nodes']; self.assertLessEqual(n['fittings_t'], n['allowance_t'])


if __name__ == '__main__':
    unittest.main()
