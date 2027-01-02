"""Issue #450: the sealed refuge keeps its books, holds twelve people for the 72 hours of program #435, and ends the way physics says."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import life_support
import refuge_life
import spec


class RefugeLife(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = spec.load()[0]
        cls.doc = refuge_life.load()
        cls.p = refuge_life.params(cls.s, cls.doc)
        cls.twelve = refuge_life.outlook(cls.p, refuge_life.start(cls.p), until_h=90.0)

    def test_nothing_appears_or_vanishes(self):
        st = refuge_life.start(self.p, 12, refuge_life.PROOF['filled'])
        due = [list(e) for e in refuge_life.PROOF['events']]
        while st['t_s'] < refuge_life.PROOF['end_h']*3600.0:
            while due and due[0][0]*3600.0 <= st['t_s']:
                refuge_life.apply(st, due.pop(0))
            refuge_life.step(st, self.p)
        for book, error in refuge_life.ledgers(self.p, st).items():
            self.assertLess(abs(error), 1.0 if book == 'heat_J' else 1e-3 if book == 'energy_J' else 1e-9, book)
        self.assertTrue(all(left >= 0.0 for left in [*st['left'].values(), *st['energy']]))

    def test_the_stores_are_the_owners_72_hour_rows(self):
        rows = {row['id']: row['expected'] for row in life_support.load()['check']}
        stores = refuge_life.stores_for(self.p, 12, 72)
        for ours, theirs in (('oxygen_kg', 'O2_72H_12'), ('co2_kg', 'CO2_72H_12'), ('water_kg', 'POTABLE_72H_12'), ('food_kg', 'RATIONS_72H_12')):
            self.assertAlmostEqual(stores[ours], rows[theirs], places=6)

    def test_twelve_people_last_72_hours(self):
        self.assertGreater(self.twelve['lasts_h'], 72.0)
        self.assertLess(self.twelve['at_end']['co2_mean_kPa'], self.p['limits']['co2_mean_kPa'])

    def test_a_poorly_built_wall_still_holds_the_heat_of_72_hours(self):
        poor = {'wall.room_to_wall_radiant_W_m2K': 2.0, 'wall.room_to_wall_blown_W_m2K': 2.0, 'wall.stirred': 1.0}
        p = refuge_life.params(self.s, self.doc, poor)
        self.assertGreater(refuge_life.outlook(p, refuge_life.start(p), until_h=90.0)['lasts_h'], 72.0)

    def test_without_the_fan_carbon_dioxide_rises_in_a_straight_line(self):
        st = refuge_life.start(self.p)
        refuge_life.set_failed(st, 'FAN', True)
        before_kg = st['m_c']
        for _ in range(60):
            refuge_life.step(st, self.p)
        self.assertAlmostEqual(st['m_c']-before_kg, 12*self.p['co2_kg_s']*3600.0, places=9)

    def test_the_result_does_not_depend_on_the_step(self):
        ends = [refuge_life.outlook(self.p, refuge_life.start(self.p), until_h=12.0, dt=dt)['state'] for dt in (30.0, 60.0)]
        for reading in ('T', 'm_w', 'm_o2', 'm_c'):
            self.assertAlmostEqual(ends[0][reading], ends[1][reading], delta=1e-4*ends[0][reading])


if __name__ == '__main__':
    unittest.main()
