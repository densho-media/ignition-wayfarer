"""Issue #451: the radiation storm keeps to measured ranges of protons, to published doses and to its own sums."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import radiation_storm
import spec


class RadiationStorm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.choices = radiation_storm.load()
        cls.contract = radiation_storm.contract()
        cls.p = cls.contract['params']

    def test_protons_stop_where_nist_measures_it(self):
        water = radiation_storm.water_from(self.choices)
        for energy_mev, range_g_cm2, stopping_mev_cm2_g in ((50, 2.227, 12.45), (100, 7.718, 7.289), (200, 25.96, 4.492)):
            self.assertAlmostEqual(water.range_g_cm2(energy_mev)/range_g_cm2, 1.0, delta=0.005)
            self.assertAlmostEqual(radiation_storm.stopping_mev_cm2_g(self.choices['water'], energy_mev)/stopping_mev_cm2_g, 1.0, delta=0.005)

    def test_spectra_join_without_a_step(self):
        for storm in self.choices['storms'].values():
            for burst in storm['spectra']['koldobskiy']['bursts']:
                mev = math.hypot(burst['rb_gv']*1e3, radiation_storm.PROTON_MEV)-radiation_storm.PROTON_MEV
                below, above = (radiation_storm.fluence_above_cm2('rigidity', burst, mev*side) for side in (0.99999, 1.00001))
                self.assertAlmostEqual(below/above, 1.0, delta=0.01)

    def test_published_doses_lie_in_the_range_or_close_to_it(self):
        for what, (least, most), published, _ in radiation_storm.against_published(self.choices):
            with self.subTest(what):
                self.assertGreater(published, least)
                self.assertLess(published, 1.15*most)

    def test_1972_is_worse_behind_little_and_1989_behind_much(self):
        whole = lambda storm, place: radiation_storm.whole_storm(self.p, storm, 'earth', place)[0]
        self.assertGreater(whole('1972-08', 'outside'), whole('1989-10', 'outside'))
        self.assertLess(whole('1972-08', 'refuge'), whole('1989-10', 'refuge'))

    def test_the_fitted_course_meets_both_measured_points(self):
        storm = self.choices['storms']['1972-08']; king = storm['spectra']['king']
        whole_gray = radiation_storm.gray_behind(radiation_storm.water_from(self.choices), king['form'], king['bursts'][0], 1.0)
        burst = self.p['storms']['1972-08']['bursts'][0]
        for hours, gray in ((39/60, 0.027), (7+39/60, 10.0)):
            self.assertAlmostEqual(whole_gray*radiation_storm.dose_share(self.p, burst, 'earth', hours), gray, places=6)

    def test_stays_add_up_to_the_whole_storm(self):
        cuts = [0.0, 0.3, 2.0, 7.5, 40.0, 90.0, math.inf]
        for storm in self.p['storms']:
            for where in self.p['distance']['places']:
                pieces = [radiation_storm.stay(self.p, storm, where, 'spine', 'marrow', a, b) for a, b in zip(cuts, cuts[1:])]
                for end, whole in enumerate(radiation_storm.whole_storm(self.p, storm, where, 'spine')):
                    self.assertAlmostEqual(sum(piece[end] for piece in pieces), whole, places=9)

    def test_nothing_comes_before_the_light_or_the_first_protons(self):
        for where, at in self.p['distance']['places'].items():
            self.assertGreater(at['first_protons_after_light_h'], 0)
            self.assertEqual(radiation_storm.stay(self.p, '1972-08', where, 'outside', 'skin', 0.0, at['first_protons_after_light_h']), [0.0, 0.0])

    def test_the_shielding_is_the_ships_own(self):
        ship = spec.load(ROOT)[0]
        skies = {code: place['shield_g_cm2_water'] for code, place in self.p['places'].items()}
        self.assertEqual(skies['refuge'][1], [[1.0, ship['shielding']['refuge']['areal_density_g_cm2']]])
        for thin, thick in skies.values():
            self.assertAlmostEqual(sum(share for share, _ in thin), 1.0)
            self.assertAlmostEqual(sum(share for share, _ in thick), 1.0)

    def test_what_the_project_does_not_know_stays_open(self):
        for reason in self.p['not_counted'].values():
            self.assertTrue(reason.startswith('OPEN'))


if __name__ == '__main__':
    unittest.main()
