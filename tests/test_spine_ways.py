"""The refuge's second exit and its doors: absent while switched off, doors held shut by the air they have to keep, room for the people who need it."""
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import crew_transfer as ct
import human_entry
import route_fitout
import spec
import spine_way_checks as checks
import spine_ways as ways

ALL_ON = {switch: True for switch in ways.SWITCHES}


def switched_on():
    return mock.patch.dict(ways.table()['switch'], ALL_ON)


class SpineWays(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = spec.load()[0]

    def test_switched_off_no_part_of_the_ship_changes(self):
        self.assertFalse(ways.any_on())
        items = human_entry.trunk_fixtures(self.s)
        self.assertIs(ways.past_ways(self.s, items), items)
        self.assertIs(ways.widened(self.s, items), items)
        self.assertEqual(ways.trunk_cuts(self.s)+ways.spine_cuts(self.s)+ways.refuge_cuts(self.s), [])

    def test_the_lock_doors_seat_against_each_other(self):
        doors = ways.doors(self.s)
        self.assertEqual(ct.dot(doors['Lock_Aft']['push'], doors['Lock_Fwd']['push']), -1.0)
        for name, door in doors.items():
            movers, pieces = ways.moving_and_fixed(self.s, door['switch'])
            leaf = next(p for p in pieces if p['name'] == f'Spine_Way_{name}_Leaf')
            held, pushed = door['seated_by'], door['push']
            toward_leaf = ct.dot(ct.sub(leaf['a'], leaf['b']), pushed)
            if name.startswith('Lock'):
                self.assertNotAlmostEqual(toward_leaf, 0.0)
                outside = {'refuge': -1.0, 'gallery': 1.0}[held]
                e = ways.second_exit(self.s)
                wall = e['aft'] if held == 'refuge' else e['forward']
                self.assertGreater((leaf['a'][0]-wall)*outside, 0.0, f'{name} lies on the side whose air holds it shut')
            self.assertIn(held, door['between'])

    def test_every_door_can_be_worked_from_both_sides(self):
        for name, door in ways.doors(self.s).items():
            movers, _ = ways.moving_and_fixed(self.s, door['switch'])
            for prop in ('latch', 'valve', 'override'):
                self.assertEqual(len([m for m in movers if m['door'] == name and m['prop'] == prop]), 2, f'{name}: {prop}')

    def test_an_opened_door_leaves_its_opening_free(self):
        for name, door in ways.doors(self.s).items():
            movers, pieces = ways.moving_and_fixed(self.s, door['switch'])
            middle = next(m['origin'] for m in movers if m['key'] == f'{name}_Wheel_{name_of_first_side(name)}')
            away = math.dist(middle, ways.moved(movers, f'{name}_Leaf', {'open': 1.0}, middle))
            self.assertGreater(away, door['leaf_m']/2, name)

    def test_openings_pass_the_people_who_need_them(self):
        body, check = ways.table()['body'], ways.table()['check']
        widest = max(body['suited']['round_m'], body['carried']['round_m'])+2*check['pass_m']
        for clear in (ways.table()['gallery']['clear_m'], ways.table()['lock']['door_clear_m'], ways.table()['airlock_opening']['clear_m']):
            self.assertGreaterEqual(clear, widest)
        self.assertGreater(ways.table()['lock']['clear_m'], body['carried']['round_m']+body['rescuer']['round_m'])

    def test_walls_doors_and_collar_pass_the_hand_checks(self):
        found = checks.results(self.s)
        for name, door in found['doors'].items():
            self.assertGreaterEqual(door['drawn_mm'], door['plain_plate_mm'], name)
        self.assertGreaterEqual(found['walls']['skin_booked_mm'], found['walls']['lock_skin_mm'])
        self.assertLess(found['spine_openings']['gallery_mouth']['stress_beside_MPa'], ways.table()['check']['allowed_mpa']/ways.table()['check']['margin'])
        self.assertGreaterEqual(found['collar']['drawn_kg'], found['collar']['needed_kg'])

    def test_switched_on_the_trunk_keeps_its_ends_and_nothing_stands_in_the_ways(self):
        ends = ct.stationary(self.s)[0]['points']
        in_mouth = ways.mouth_room(self.s, 0.0)
        with switched_on():
            self.assertEqual(ct.stationary(self.s)[0]['points'], ends)
            for item in human_entry.trunk_fixtures(self.s)+route_fitout.trunk_elements(self.s):
                points = item['points'] if item['shape'] == 'rod' else ways._solid_points(item)
                self.assertFalse(any(in_mouth(p) for p in points), item['name'])


def name_of_first_side(door):
    return {'Lock_Aft': 'Refuge', 'Lock_Fwd': 'Lock', 'Refuge_Door': 'Trunk', 'Airlock_Door': 'Trunk'}[door]


if __name__ == '__main__':
    unittest.main()
