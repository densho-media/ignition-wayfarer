"""Ring bays (#379): every place of both rings is named, an opened bay leaves the frames and spoke blocks alone, its hole is really cut out of the
fill, its front holds under thrust, and the trainings' air stays what it was."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src/wayfarer')]
import habitat_ring
import ring_bays
import ring_circulation
import spec

S = spec.load()[0]


class RingBays(unittest.TestCase):
    def test_the_check_of_the_table_finds_nothing(self):
        self.assertEqual(ring_bays.check(S)[1], [])

    def test_the_table_names_all_48_places(self):
        places = [p for ring in (1, 2) for p in ring_bays.places(S, ring)]
        self.assertEqual(len({(p['ring'], p['at_deg']) for p in places}), 48)
        self.assertTrue(all(p['name'] for p in places))

    def test_the_first_step_opens_ring_exit_air_bay_and_navigation_room(self):
        opened = {(p['ring'], p['at_deg'], p['map']) for ring in (1, 2) for p in ring_bays.opened(S, ring)}
        self.assertLessEqual({(1, 60, 'Ring exit'), (1, 150, 'Air bay'), (2, 90, 'Navigation'), (2, 105, 'Navigation')}, opened)

    def test_no_fill_is_left_standing_in_an_opened_bay(self):
        wall, forward = ring_bays.corridor_wall_u(S), S['ring_bays']['forward_u_m']
        for part in habitat_ring.frame_parts(S):
            if part.get('kind') != 'ring_fill':
                continue
            vertices, faces, _ = habitat_ring.frame_mesh(S, part)
            across_ship = [(u, math.hypot(y, z), math.atan2(z, y)) for u, y, z in vertices]
            for bay in ring_bays.opened(S, part['ring']):
                middle, inner = (bay['t0']+bay['t1'])/2, (bay['t1']-bay['t0'])/2-0.01
                for u, r, t in across_ship:
                    inside = wall < u < forward and ring_bays.ceiling_r(S) < r < ring_circulation.floor_r(S) and abs(math.remainder(t-middle, math.tau)) < inner
                    self.assertFalse(inside, f"{part['name']} stands in {bay['id']}")
                tunnel_wall = ring_circulation.section(S)['tunnel'][1]
                covers = [f for f in faces if all(math.isclose(vertices[i][0], tunnel_wall, abs_tol=1e-6) for i in f)
                          and min(abs(math.remainder(across_ship[i][2]-middle, math.tau)) for i in f) < inner]
                self.assertEqual(covers, [], f"{part['name']} closes {bay['id']}")

    def test_the_trainings_breathe_the_air_they_had(self):
        for ring in (1, 2):
            for bay in ring_bays.opened(S, ring):
                self.assertEqual(ring_circulation.open_air_m3(S, ring, bay['t0'], bay['t1']), 0, bay['id'])


if __name__ == '__main__':
    unittest.main()
