"""The suit room's physical invariants: the committed package follows its data file and the airlock, and a suited body has room on its way."""
import json
import math
import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import suit_room


class SuitRoom(unittest.TestCase):
    def setUp(self):
        self.room = tomllib.loads(suit_room.SOURCE.read_text())
        self.made = suit_room.package()

    def test_the_committed_package_is_current(self):
        self.assertEqual(json.loads(suit_room.OUT.read_text()), json.loads(json.dumps(self.made)), 'run python3 src/wayfarer/suit_room.py')

    def test_six_suits_hang_clear_of_the_wall_and_of_each_other(self):
        hull = suit_room.widest_suit()
        axis = self.room['drum']['axis_yz_m']
        least = self.room['stands']['clearance_m']
        middles = [stand['at_yz_m'] for stand in self.made['stands']]
        self.assertEqual(len(middles), 6)
        for stand in self.made['stands']:
            front, side = stand['faces_yz'], (stand['faces_yz'][1], -stand['faces_yz'][0])
            reach = max(math.dist(axis, [m - y*f + x*s for m, f, s in zip(stand['at_yz_m'], front, side)]) for x, y, _ in hull)
            self.assertLess(reach, self.room['drum']['clear_radius_m'])
        self.assertGreater(min(math.dist(a, b) for a, b in zip(middles, middles[1:])), 2*max(abs(v[0]) for v in hull) + least)

    def test_the_suited_way_stays_inside_drum_passage_and_airlock(self):
        lock = suit_room.airlock()
        free = suit_room.spaces(self.room, lock)
        for stand in self.made['stands']:
            self.assertGreater(suit_room.room_along(stand['suited'], free), 0.2)
            self.assertAlmostEqual(math.hypot(*stand['suited'][-1]['at_m'][1:]), lock['passage']['suit_up_r_m'], places=3)

    def test_the_door_shuts_between_the_airlock_and_the_way_to_the_trunk(self):
        self.assertGreater(suit_room.lock_door_clearance_m(self.room, suit_room.airlock()), 0.0)


if __name__ == '__main__':
    unittest.main()
