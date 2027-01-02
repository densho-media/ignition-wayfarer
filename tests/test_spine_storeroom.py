"""Spares in the storeroom (#453): every fault and training finds its part, the parts fit their places and the hatch, and what leaves a shelf is an object of its own."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src/wayfarer')]
import production_detail as pd
import spare_places
from spec import load

S = load(ROOT)[0]
ASSEMBLY = 'SPN.STORE'
STOCK = spare_places.contents(S)


class StoreroomSpares(unittest.TestCase):
    def test_parts_fit_their_places_and_the_hatch_are_held_and_mend_every_fault(self):
        self.assertEqual(pd.check(S, ASSEMBLY), [])

    def test_every_part_is_an_object_of_its_own(self):
        objects = {pd.object_name(*key) for key in pd.families(pd.elements(S, ASSEMBLY))}
        nodes = [part['node'] for part in STOCK]
        self.assertEqual(len(nodes), len(set(nodes)))
        self.assertLessEqual(set(nodes), objects)

    def test_every_part_has_a_weight(self):
        self.assertTrue(all(part['kg'] > 0 for part in STOCK))


if __name__ == '__main__':
    unittest.main()
