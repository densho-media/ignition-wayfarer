import json
import shutil
import subprocess
import unittest
from pathlib import Path

CHECK = Path(__file__).parent / 'yard_frame_layout_check.mjs'
VISITOR_GAP_M = 10


@unittest.skipUnless(shutil.which('node'), 'needs Node.js')
class YardFrameLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(subprocess.run(['node', str(CHECK)], check=True, capture_output=True, text=True, timeout=60).stdout)
        cls.ships = {name: cls.report[name] for name in ('wayfarer', 'tender')}

    def test_nothing_enters_the_ship_envelope(self):
        for ship, measured in self.ships.items():
            for part, gap_m in measured['gaps_m'].items():
                with self.subTest(ship=ship, part=part):
                    self.assertGreaterEqual(gap_m, 0.5 - 1e-9)

    def test_visitors_stand_clear_of_the_ship(self):
        for ship, measured in self.ships.items():
            with self.subTest(ship=ship):
                self.assertGreaterEqual(measured['visitor_gap_m'], VISITOR_GAP_M)

    def test_yard_hides_no_part_of_the_bow_shield(self):
        for ship, measured in self.ships.items():
            for view, hidden in measured['brow_points_hidden'].items():
                with self.subTest(ship=ship, view=view):
                    self.assertEqual(hidden, 0)

    def test_followed_part_is_in_sight_from_the_worksite(self):
        for ship, measured in self.ships.items():
            with self.subTest(ship=ship):
                self.assertEqual(measured['followed_part_corners_hidden_from_worksite'], 0)

    def test_layout_is_deterministic_and_refuses_unusable_bounds(self):
        self.assertTrue(all(measured['deterministic'] for measured in self.ships.values()))
        self.assertTrue(self.report['rejects_unusable_bounds'])


if __name__ == '__main__':
    unittest.main()
