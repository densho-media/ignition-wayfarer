"""The ways into the refuge and the storeroom: the committed package follows the ship's parameters, and a body has room all along them."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import refuge_store
import spec

ARM_AND_REACH_M = 1.3


class RefugeAndStore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made, cls.free = refuge_store.package(spec.load()[0])

    def test_the_committed_package_is_current(self):
        self.assertEqual(refuge_store.OUT.read_text(), refuge_store.text(self.made), 'run python3 src/wayfarer/refuge_store.py')

    def test_a_body_has_room_all_along_every_way(self):
        for name, (least_m, against, _) in self.free.items():
            self.assertGreaterEqual(least_m, refuge_store.LEAST_CLEAR_M, f'{name} at {against}')

    def test_every_way_ends_where_it_began(self):
        for rooms in self.made['ways'].values():
            for way in rooms.values():
                self.assertLess(math.dist(way[0]['p'], way[-1]['p']), 1e-3)
                self.assertEqual({'trunk', 'ladder'} & {way[0]['phase']}, {'trunk', 'ladder'} & {way[-1]['phase']})

    def test_the_way_round_the_refuge_passes_the_place_of_the_second_exit(self):
        exit_ = self.made['rooms']['refuge']['second_way_out']
        angle = math.radians(exit_['angle_deg'])
        at = (exit_['x_m'], exit_['r_m']*math.cos(angle), exit_['r_m']*math.sin(angle))
        for rooms in self.made['ways'].values():
            self.assertLess(min(math.dist(at, pose['p']) for pose in rooms['refuge'] if pose['phase'] == 'room'), ARM_AND_REACH_M)


if __name__ == '__main__':
    unittest.main()
