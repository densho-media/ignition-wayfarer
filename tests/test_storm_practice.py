"""The radiation storm practice: the committed package follows the ship's parameters, and nothing that keeps people or the ship alive may sleep."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import spec
import storm_practice


class StormPractice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made = storm_practice.package(spec.load()[0])

    def test_the_committed_package_is_current(self):
        self.assertEqual(storm_practice.OUT.read_text(), storm_practice.text(self.made), 'run python3 src/wayfarer/storm_practice.py')

    def test_air_cooling_tanks_and_rings_have_to_run(self):
        self.assertEqual({name for name, must in self.made['has_to_run'].items() if must}, {'air', 'tanks', 'spin'})


if __name__ == '__main__':
    unittest.main()
