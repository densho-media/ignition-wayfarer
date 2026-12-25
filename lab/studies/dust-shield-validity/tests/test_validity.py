import json
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import validity  # noqa: E402


class ShieldValidity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = validity.rounded(validity.build())

    def test_committed_result_is_current(self):
        self.assertEqual(json.loads((validity.HERE / 'results/validity.json').read_text()), self.result)

    def test_nasa_equation_matches_the_earlier_reference_case(self):
        ours = validity.nasa_limit_cm(7.0, 0.127, 2.7, 10.7, 0.32, 2.7, 57.0, 2.7)
        self.assertAlmostEqual(ours, validity.coherence.nasa_whipple_limit_cm(7000.0, 0.127, 10.7, 0.32, 2.7), places=9)

    def test_published_leg_count_is_reproduced(self):
        self.assertAlmostEqual(self.result['leg']['recomputed_count'] / self.result['leg']['published_count'], 1.0, places=4)

    def test_every_scored_shot_is_counted_once(self):
        shots = sum(group['NASA equations'][k] for group in self.result['scores'].values() for k in ('walls_that_held', 'walls_that_failed'))
        self.assertEqual(shots, len(validity.scored_tests()))

    def test_test_names_are_unique(self):
        names = [t.name for t in validity.tests()]
        self.assertEqual(len(names), len(set(names)))

    def test_no_scored_shot_is_faster_than_the_validation_end(self):
        self.assertLess(max(t.speed_km_s for t in validity.tests()), validity.VALIDATION_ENDS_KM_S)

    def test_energy_and_momentum_limits_agree_at_the_anchor(self):
        energy, momentum = validity.nasa_limit(2), validity.nasa_limit(1)
        self.assertAlmostEqual(energy(7e3), momentum(7e3), places=12)
        self.assertAlmostEqual(momentum(validity.dust.V_CRUISE) / energy(validity.dust.V_CRUISE), validity.CRUISE_KM_S / 7.0, places=6)

    def test_bumper_shares_momentum(self):
        shared = self.result['bumper']
        self.assertTrue(math.isclose(shared['shared_speed_km_s'] * (1 + shared['bumper_mass_over_grain_mass']), validity.CRUISE_KM_S, rel_tol=1e-4))


if __name__ == '__main__':
    unittest.main()
