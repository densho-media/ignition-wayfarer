"""WSI-1.0 architecture (owner brief 2026-12-02): the architecture data agree with the spec, and every production check failure is a
declared deviation while no declared deviation is stale (data/architecture/deviations.toml)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
from spec import load
import architecture

S = load(ROOT)[0]


class ArchitectureTests(unittest.TestCase):
    def test_consistent_with_the_spec(self):
        self.assertEqual(architecture.check(S), [])

    def test_deviations_exact(self):
        matched, undeclared, stale = architecture.deviations(S)
        self.assertEqual(undeclared, [])
        self.assertEqual(stale, [])

    def test_mass_parts_close_to_the_ledger(self):
        # the placed bodies plus the PSA structure groups carry the departure mass of the ledger (snapshot vs ledger 0.29 t, the body export rounding)
        full = sum(p['m'] for p in architecture.mass_parts(S, 1.0))/1e3
        self.assertAlmostEqual(full, architecture.ledger(S)['departure_t'], delta=1.0)


if __name__ == '__main__':
    unittest.main()
