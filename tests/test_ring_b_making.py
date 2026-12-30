"""The practice pieces of ring B's making rooms: the committed file follows its owners, metal is neither made nor lost, one bore fits."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import ring_b_making


class RingBMaking(unittest.TestCase):
    def setUp(self):
        self.made = ring_b_making.numbers()

    def test_the_committed_file_is_current(self):
        self.assertEqual(json.loads(ring_b_making.OUTPUT.read_text()), json.loads(json.dumps(self.made)), 'run python3 src/wayfarer/ring_b_making.py')

    def test_only_the_metal_of_the_worn_part_makes_a_new_one_possible(self):
        q = self.made['fabrication']
        self.assertLess(q['hopper_g'], q['part_g'][0])
        self.assertGreater(q['hopper_g']+q['worn_part_g'], q['part_g'][0])

    def test_the_chips_of_a_pass_weigh_what_the_bore_grew(self):
        q = self.made['fabrication']
        density_g_mm3 = q['part_g'][0]/(math.pi/4*(q['outer_mm']**2-q['bores_mm'][0]**2)*q['high_mm'])
        for before, after, g_before, g_after in zip(q['bores_mm'], q['bores_mm'][1:], q['part_g'], q['part_g'][1:]):
            self.assertAlmostEqual(g_before-g_after, density_g_mm3*math.pi/4*(after**2-before**2)*q['high_mm'], delta=0.02)

    def test_one_bore_fits_and_the_mill_can_go_past_it(self):
        q = self.made['fabrication']
        low, high = q['snug_gap_mm']
        fits = [low <= bore-q['shaft_mm'] <= high for bore in q['bores_mm']]
        self.assertEqual(sum(fits), 1)
        self.assertFalse(fits[0] or fits[-1])

    def test_the_sample_is_held_between_growing_and_locking_up(self):
        q = self.made['lattice']
        self.assertLess(q['lets_go_at_K'], q['grows_from_K'])
        self.assertLess(q['grows_from_K'], q['hold_from_K'])
        self.assertLess(q['hold_to_K'], q['locks_up_at_K'])
        self.assertGreater(q['heater_K'], q['locks_up_at_K'])


if __name__ == '__main__':
    unittest.main()
