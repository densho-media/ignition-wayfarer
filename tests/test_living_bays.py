import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/wayfarer'))
import crew_routines
import living_bays as lb
import production_detail as pd
from spec import load


class LivingBaysTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = load(ROOT)[0]
        cls.galley, cls.table, cls.wash = (pd.params(cls.s, lb.pack_of(cls.s, a)) for a in (lb.GALLEY, lb.TABLE, lb.WASH))

    def test_the_fall_agrees_with_a_straight_flight_stepped_through_time(self):
        for start, end in ((self.galley['spout_height_m'], self.galley['bowl_soup_height_m']), (self.wash['shower_head_height_m'], self.wash['tray_height_m'])):
            without_air = lb.drops_fall(self.s, start, end, 1.0)['lands_m']
            self.assertAlmostEqual(lb.falls(self.s, start, end)[1], without_air, delta=0.002)
            self.assertLess(without_air, 0.0)

    def test_soup_and_water_land_inside_their_bowl_and_tray(self):
        soup = abs(lb.falls(self.s, self.galley['spout_height_m'], self.galley['bowl_soup_height_m'])[1])
        water = abs(lb.falls(self.s, self.wash['shower_head_height_m'], self.wash['tray_height_m'])[1])
        self.assertTrue(0.05 < soup < 0.10, soup)
        self.assertTrue(0.45 < water < 0.60, water)
        self.assertLess(self.wash['tray_along_m'][0], self.wash['shower_along_m']-water)

    def test_ring_b_s_shower_lands_as_far_to_the_other_side(self):
        height, tray = self.wash['shower_head_height_m'], self.wash['tray_height_m']
        in_ring_a, in_ring_b = (lb.falls(self.s, height, tray, ring=ring) for ring in (1, 2))
        self.assertEqual(in_ring_a[0], in_ring_b[0])
        self.assertEqual(in_ring_a[1], -in_ring_b[1])

    def test_the_table_seats_twelve_and_is_level_under_both_downs(self):
        stations = lb.cradle_stations(self.table)
        self.assertEqual(12, len(lb.seats(self.s)))
        pu, ph = lb.pivot(self.table)
        for height in (ph-0.3, ph+0.1):
            under_thrust = {round(lb.turned_about_the_pivot(self.table, pu, height, 1.0)[0], 9) for _ in stations}
            self.assertEqual({round(pu+height-ph, 9)}, under_thrust)

    def test_places_for_the_crew_have_the_form_the_routines_read(self):
        known = set(crew_routines.document(self.s)['crew'][0]['duties'][0])
        for duty in lb.CREW_PLACES+lb.seats(self.s):
            self.assertEqual({'then_walks_m'}, known-set(lb.crew_place(self.s, duty)), duty['id'])

    def test_a_ship_without_the_rooms_carries_no_document_of_them(self):
        if not any(pd.enabled(self.s, a) for a in (lb.GALLEY, lb.TABLE, lb.WASH)):
            self.assertEqual({}, lb.document(self.s))


if __name__ == '__main__':
    unittest.main()
