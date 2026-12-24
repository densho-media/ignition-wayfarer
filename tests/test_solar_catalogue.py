"""#192: the Solar System catalogue puts its bodies where the published ephemerides do, refuses dates it does not cover, and never presents a
drawn population as measured."""
import json
import math
from pathlib import Path
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import solar_catalogue as sc

CATALOGUE = sc.load()
FLIGHT = json.loads((ROOT/'data/simulations/wf_flight_v1.json').read_text())
CHART = tomllib.loads((ROOT/'data/space_navigator.toml').read_text())
FLIGHT_EPOCH_JD = 2464571.5
SAMPLE_JD = sc.jd_tdb('2035-09-01')
MEMBERS = range(200)


def angle_deg(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, sum(x*y for x, y in zip(a, b))/(math.hypot(*a)*math.hypot(*b))))))


class SamplePositions(unittest.TestCase):
    def test_every_stored_reference_and_source_link_holds(self):
        self.assertEqual(sc.problems(CATALOGUE), [])

    def test_every_body_has_reference_positions_except_pluto_which_mirrors_charon(self):
        states = json.loads(sc.REFERENCE_STATES.read_text())['states']
        orbiting = {b['id'] for b in CATALOGUE.data['bodies'] if b['centre'] is not None}
        self.assertEqual(orbiting - {s['body'] for s in states}, {'PLUTO'})
        self.assertEqual(CATALOGUE.bodies['PLUTO']['reflex']['of'], 'CHARON')

    def test_planets_agree_with_the_flight_scenario_at_its_epoch(self):
        for name, orbit in FLIGHT['bodies'].items():
            mean_anomaly, e = orbit['M0_rad'], orbit['e']
            anomaly = sc.eccentric_anomaly(mean_anomaly, e)
            along, across = orbit['a_m']*(math.cos(anomaly) - e), orbit['a_m']*math.sqrt(1 - e*e)*math.sin(anomaly)
            flown = [p*along + q*across for p, q in zip(orbit['P'], orbit['Q'])]
            self.assertLess(angle_deg(flown, CATALOGUE.heliocentric(name, FLIGHT_EPOCH_JD)), 0.1, name)

    def test_the_moon_and_its_error_ride_on_the_earth(self):
        earth, moon = (CATALOGUE.heliocentric(name, SAMPLE_JD) for name in ('EARTH', 'MOON'))
        self.assertTrue(3.56e8 < math.dist(earth, moon) < 4.07e8)
        self.assertGreater(CATALOGUE.heliocentric_error_m('MOON'), CATALOGUE.heliocentric_error_m('EARTH'))


class Dates(unittest.TestCase):
    def test_known_julian_dates(self):
        self.assertEqual(sc.jd_tdb('2000-01-01T12:00'), 2451545.0)
        self.assertEqual(sc.jd_tdb('2035-09-01'), FLIGHT_EPOCH_JD)

    def test_unreadable_dates_are_refused(self):
        for bad in ('2035-02-30', '2035-13-01', 'tomorrow', '', '2035-09-01T00:00+01:00', None):
            with self.subTest(bad), self.assertRaises(sc.SolarDateError):
                sc.jd_tdb(bad)

    def test_dates_outside_validity_are_refused_and_the_limits_are_not(self):
        for body in CATALOGUE.data['bodies']:
            first, last = body['valid_jd_tdb']
            for covered in (first, last):
                CATALOGUE.heliocentric(body['id'], covered)
            for outside in (first - 1, last + 1, math.nan, math.inf, None):
                with self.subTest(body=body['id'], jd=outside), self.assertRaises(sc.SolarDateError):
                    CATALOGUE.heliocentric(body['id'], outside)
        for outside in (first - 40000, math.nan, None):
            with self.subTest(jd=outside), self.assertRaises(sc.SolarDateError):
                CATALOGUE.population_sample('KUIPER_BELT', 0, outside)


class Contents(unittest.TestCase):
    def test_every_requested_kind_is_present(self):
        kinds = {b['kind'] for b in CATALOGUE.data['bodies']}
        self.assertLessEqual({'star', 'planet', 'moon', 'asteroid', 'comet', 'Kuiper object'}, kinds)
        self.assertEqual(sum(b['kind'] == 'planet' for b in CATALOGUE.data['bodies']), 8)

    def test_planet_radii_are_the_released_ones(self):
        for body in CHART['body']:
            if body['kind'] in ('star', 'planet'):
                radius_km = body.get('radius_km', body.get('diameter_km', 0)/2)
                self.assertAlmostEqual(CATALOGUE.bodies[body['id']]['radius_m'], radius_km*1000, msg=body['id'])

    def test_populations_are_drawn_never_measured(self):
        for population in CATALOGUE.data['populations']:
            self.assertIn(population['evidence'], ('SAMPLE_STATISTICS', 'INFERRED'))
            for index in MEMBERS:
                member = CATALOGUE.population_sample(population['id'], index, SAMPLE_JD)
                self.assertTrue(member['inferred'])
                self.assertEqual(member, CATALOGUE.population_sample(population['id'], index, SAMPLE_JD))

    def test_the_oort_cloud_is_inferred_and_keeps_its_modelled_extent(self):
        cloud = CATALOGUE.populations['OORT_CLOUD']
        self.assertEqual(cloud['evidence'], 'INFERRED')
        self.assertNotIn('Oort', ' '.join(b['name'] + b['kind'] for b in CATALOGUE.data['bodies']))
        near, far = cloud['distance_au']
        for index in MEMBERS:
            distance_au = math.hypot(*CATALOGUE.population_sample('OORT_CLOUD', index, SAMPLE_JD)['position_m'])/sc.AU_M
            self.assertTrue(near*0.999999 <= distance_au <= far*1.000001)


if __name__ == '__main__':
    unittest.main()
