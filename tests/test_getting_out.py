"""The practices of getting out: air is never made, every practice can be won and lost, and no hand opens a door against the air."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import getting_out
import ring_leak


class GettingOut(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made = getting_out.contract()
        cls.p = cls.made['params']

    def test_air_leaves_only_through_the_hole(self):
        for practice, routes in self.made['checkpoints'].items():
            begun_kg = sum(getting_out.begin(self.p, practice)['gas_kg'].values())
            for name, points in routes.items():
                held_kg = sum(points[-1]['gas_kg'].values())
                if practice == 'air':
                    self.assertLess(held_kg, begun_kg, name)
                else:
                    self.assertAlmostEqual(held_kg, begun_kg, places=6, msg=f'{practice}, {name}')

    def test_the_fire_makes_all_the_smoke(self):
        for name, points in self.made['checkpoints']['smoke'].items():
            burned_s = self.p['fire']['burned_before_s']+points[-1]['clock_s']
            self.assertAlmostEqual(sum(points[-1]['burnt_kg'].values()), burned_s*self.p['fire']['burns_kg_s'], places=6, msg=name)

    def test_every_practice_has_a_good_and_a_bad_answer(self):
        for practice, routes in self.made['checkpoints'].items():
            endings = {points[-1]['ending'] for points in routes.values()}
            self.assertIn('OUT', endings, practice)
            self.assertTrue(endings-{'OUT', ''}, practice)

    def test_no_hand_opens_a_door_against_the_air(self):
        st = getting_out.do(self.p, getting_out.begin(self.p, 'smoke'), 'open L1')
        self.assertGreater(getting_out.presses_kn(self.p, st, 'L1')*1000, self.p['hand_n'])
        self.assertNotIn('L1', st['open'])

    def test_a_shut_in_hole_empties_its_room_as_the_ring_leak_does(self):
        st = getting_out.do(self.p, getting_out.begin(self.p, 'air'), 'shut R')
        before, full_kg = st['gas_kg']['MIDDLE'], self.p['air_kg_m3']*self.p['rooms_m3']['MIDDLE']
        getting_out.do(self.p, st, 'wait')
        ring = {'full_outflow_kg_s': self.p['full_outflow_kg_s']}
        leaked = ring_leak.advance(ring, full_kg, {'phase': 'LEAKING', 'gas_kg': before}, self.p['hands']['wait_s'])
        self.assertAlmostEqual(st['gas_kg']['MIDDLE'], leaked['gas_kg'], places=9)


if __name__ == '__main__':
    unittest.main()
