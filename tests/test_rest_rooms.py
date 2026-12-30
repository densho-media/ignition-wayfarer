"""Quiet cabins, gym and clinic (#400): the furnished rooms fit the opened bays, keep their floors free, and the crew can stand, reach and lie there."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src/wayfarer')]
import rest_places
import room_frame
from spec import load

S = load(ROOT)[0]
ROOMS = rest_places.rooms(S)


class RestRooms(unittest.TestCase):
    def test_each_room_passes_its_own_screen(self):
        for assembly, room in ROOMS.items():
            with self.subTest(assembly):
                self.assertEqual(room_frame.screen(room), [])

    def test_the_crew_stands_reaches_and_lies_where_nothing_is_in_the_way(self):
        self.assertEqual(rest_places.in_the_way(S), [])

    @unittest.skipUnless('ring_bays' in S, 'the ship has no opened bays yet (#379)')
    def test_the_rooms_have_the_sizes_of_the_opened_bays(self):
        import ring_bays
        opened = {(p['ring'], p['at_deg'], p['part']): p for ring in (1, 2) for p in ring_bays.places(S, ring)}
        for assembly, room in ROOMS.items():
            at_deg = rest_places.AT_DEG[assembly]
            bay = opened[(rest_places.RING, at_deg, 'rest' if at_deg == 75 else '')]
            with self.subTest(assembly):
                self.assertGreaterEqual(room.params['room_a_m'][0], (bay['t0']-math.radians(at_deg))*room.floor_r-1e-6)
                self.assertLessEqual(room.params['room_a_m'][1], (bay['t1']-math.radians(at_deg))*room.floor_r+1e-6)
                self.assertLessEqual(room.params['room_u_m'][1], S['ring_bays']['forward_u_m']+1e-6)


if __name__ == '__main__':
    unittest.main()
