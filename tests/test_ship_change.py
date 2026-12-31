"""Invariants of the comparison of two ships: every spot where a surface came, went or moved is found, and a surface that stayed is none."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('ship_change', ROOT / 'tools/ship_change.py')
ship_change = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ship_change)

PLACED = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0]


def wall(y0, y1, at_x=0.0, z1=2.0):
    a, b, c, d = (at_x, y0, 0.0), (at_x, y1, 0.0), (at_x, y1, z1), (at_x, y0, z1)
    return [('OPAQUE False', a, b, c), ('OPAQUE False', a, c, d)]


class Meshes:
    def __init__(self, parts):
        self.parts = parts

    def drawn(self, name):
        return self.parts[name]

    triangles = drawn


def corners(triangles):
    return [[x for _, *points in triangles for p in points for x in p]]


def ship(parts, moved=(), rings_turn=0.0, opened=None, **fields):
    names = sorted(parts)
    fixed = [[i, n, fields.get('role', ''), False, True, [], [*PLACED[:9], *fields.get('at', {}).get(n, (0.0, 0.0, 0.0))], 'R', [*PLACED[:9], *fields.get('at', {}).get(n, (0.0, 0.0, 0.0))]]
             for i, n in enumerate(names)]
    scene = {'fixed': fixed, 'moved': [['R', [rings_turn]], *moved], 'rest_m': {'R': [10.0, 0.0, 0.0]}, 'opened': opened or {}}
    return ship_change.Ship(Meshes(parts), {'nodes': [{'node': n} for n in names]}, scene)


class FromGlbObject(unittest.TestCase):
    def setUp(self):
        self.patched, ship_change.Glb = ship_change.Glb, Meshes
        self.addCleanup(setattr, ship_change, 'Glb', self.patched)

    def spots(self, before, after):
        return ship_change.compare(before, after)['spots'].get('R', [])

    def test_the_same_ship_has_no_spots(self):
        found = ship_change.compare(ship({'A': wall(0, 6)}), ship({'A': wall(0, 6)}))
        self.assertEqual((found['why'], found['spots'], found['changed']), ('', {}, []))

    def test_an_opening_is_found_where_it_is_and_nowhere_else(self):
        spots = self.spots(ship({'A': wall(0, 6)}), ship({'A': wall(0, 2) + wall(3, 6)}))
        self.assertTrue(spots)
        self.assertTrue(all(abs(x - 10) < 1e-9 and 1.99 < y < 3.01 for x, y, z in spots))
        self.assertLess(min(y for _, y, _ in spots), 2.4)
        self.assertGreater(max(y for _, y, _ in spots), 2.6)

    def test_a_surface_cut_into_other_triangles_is_no_change(self):
        self.assertEqual(self.spots(ship({'A': wall(0, 6)}), ship({'A': wall(0, 2.5) + wall(2.5, 6)})), [])

    def test_a_surface_under_another_name_is_no_change_and_names_its_successor(self):
        found = ship_change.compare(ship({'A': wall(0, 6)}), ship({'B': wall(0, 6)}))
        self.assertEqual((found['spots'], found['successors']), ({}, {'A': ['B']}))

    def test_a_new_a_missing_and_a_moved_part_are_found(self):
        one, two = {'A': wall(0, 6)}, {'A': wall(0, 6), 'B': wall(1, 2, 0.5)}
        for before, after in ((ship(one), ship(two)), (ship(two), ship(one)), (ship(two), ship(two, at={'B': (0.0, 0.0, 0.01)}))):
            self.assertTrue(self.spots(before, after))

    def test_a_surface_that_turned_its_face_or_became_see_through_is_a_change(self):
        turned = [(look, a, c, b) for look, a, b, c in wall(0, 6)]
        glass = [('BLEND False', *t[1:]) for t in wall(0, 6)]
        for other in (turned, glass):
            self.assertTrue(self.spots(ship({'A': wall(0, 6)}), ship({'A': other})))

    def test_a_part_that_became_a_door_or_opens_another_way_is_a_change(self):
        plain = ship({'A': wall(0, 6)})
        self.assertTrue(self.spots(plain, ship({'A': wall(0, 6)}, role='door')))
        self.assertTrue(self.spots(ship({'A': wall(0, 6)}, [['A', [0.5]]]), ship({'A': wall(0, 6)}, [['A', [0.7]]])))

    def test_a_long_wall_that_the_walk_cuts_open_wider_is_a_change_only_at_the_opening(self):
        whole = {'A': wall(0, 300)}
        narrow, wide = ({'A': corners(wall(0, 100) + wall(end, 300))} for end in (101, 102))
        spots = self.spots(ship(whole, opened=narrow), ship(whole, opened=wide))
        self.assertTrue(spots)
        self.assertTrue(all(100.99 < y < 102.01 for _, y, _ in spots))

    def test_rings_that_turn_differently_keep_nothing(self):
        self.assertNotEqual(ship_change.compare(ship({'A': wall(0, 6)}), ship({'A': wall(0, 6)}, rings_turn=1.0))['why'], '')


if __name__ == '__main__':
    unittest.main()
