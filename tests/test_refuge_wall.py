"""Issue #456: less water in the refuge's wall is the same storm and the same room as in the models of #450 and #451, never a second one."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import radiation_storm
import refuge_life
import refuge_wall
import spec


class RefugeWall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = spec.load()[0]
        cls.choices = radiation_storm.load()
        cls.life = refuge_life.params(cls.s, refuge_life.load())
        cls.rows = refuge_wall.rows(cls.s, cls.choices, cls.life)

    def test_the_full_wall_is_the_refuge_of_the_storm_model(self):
        bursts = radiation_storm.params(self.s, self.choices)['storms'][refuge_wall.STORM]['msv']['refuge']['marrow']
        for ours, theirs in zip(self.rows[0]['msv'], map(sum, zip(*bursts))):
            self.assertAlmostEqual(ours, theirs, places=9)

    def test_the_full_wall_outlasts_the_stores(self):
        self.assertGreater(self.rows[0]['too_hot_after_h'], self.life['hours'])

    def test_less_water_never_helps(self):
        for more, less in zip(self.rows, self.rows[1:]):
            self.assertLess(less['water_cm'], more['water_cm'])
            self.assertTrue(all(b > a for a, b in zip(more['msv'], less['msv'])))
            self.assertLess(less['too_hot_after_h'] or 0.0, more['too_hot_after_h'])


if __name__ == '__main__':
    unittest.main()
