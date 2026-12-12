"""Lab tests for the WF-4 headless flight (issue #88). Outside CI (lab rule); run from the repository root:

    python3 -m unittest discover -s lab/studies/flight-state/tests
"""
import json
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import flight_state as F  # noqa: E402


def helio_longitude(name, y, m, d):
    T = (F.jd(y, m, d) - 2451545.0) / 36525.0
    r = F.Body(name, T).state(0.0)[0]
    return math.degrees(math.atan2(r[1], r[0])) % 360.0


class Ephemeris(unittest.TestCase):
    def test_mars_oppositions(self):
        """At a Mars opposition the Earth and Mars share a heliocentric longitude (published opposition dates)."""
        for date in ((2018, 7, 27), (2020, 10, 13), (2022, 12, 8), (2025, 1, 16)):
            d = (helio_longitude('MARS', *date) - helio_longitude('EMB', *date) + 180) % 360 - 180
            self.assertLess(abs(d), 1.0, date)

    def test_periods_and_radius(self):
        self.assertAlmostEqual(2 * math.pi / F.MARS.n / F.DAY, 687.0, delta=0.5)
        self.assertAlmostEqual(2 * math.pi / F.EARTH.n / F.DAY, 365.26, delta=0.05)
        self.assertAlmostEqual(F.norm(F.EARTH.state(0.0)[0]) / F.AU, 1.0, delta=0.02)


class Flight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = F.run(h=600.0, log=lambda *_: None, subprocess_check=False)

    def test_checks_pass_at_coarse_step(self):
        bad = [c['check'] for c in self.res['checks'] if c['result'] != 'PASS']
        self.assertEqual(bad, [])

    def test_mass_and_energy_ledger(self):
        s, sh = self.res['summary'], self.res['ship']
        self.assertAlmostEqual(s['propellant_t'], sh['flow_kg_s'] * sum(s['burn_h']) * 3.6, places=3)
        self.assertAlmostEqual(s['jet_energy_EJ'], 0.5 * sh['ve_m_s'] ** 2 * s['propellant_t'] * 1e3 / 1e18, places=6)

    def test_committed_result_current(self):
        d = json.loads((HERE / 'results' / 'flight.json').read_text())
        self.assertEqual(d['inputs_hash'], F.inputs_hash(), 'run python3 lab/studies/flight-state/flight_state.py')
        self.assertTrue(all(c['result'] == 'PASS' for c in d['checks']))


class Distant(unittest.TestCase):
    def test_sector_keeps_millimetres_where_float64_does_not(self):
        far = {d['name']: d for d in F.distant_checks(F.ship())}
        ly = far['1 light-year']
        self.assertLess(ly['sector_err_m'], 1e-3)
        self.assertGreater(ly['float64_err_m'], 0.1)
        self.assertEqual(ly['floating_origin_f32_err_m'], 0.0)
        self.assertGreater(far['1 AU (inner planets)']['absolute_f32_err_m'], 1.0)


if __name__ == '__main__':
    unittest.main()
