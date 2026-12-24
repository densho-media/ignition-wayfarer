import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import cases  # noqa: E402
import check  # noqa: E402


class ReferenceCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {row['id']: row for row in cases.evaluate_all()}
        cls.entries = check.register()

    def test_a_case_that_differs_has_an_open_register_entry(self):
        still_open = {entry.get('case') for entry in self.entries if entry['state'] == check.OPEN}
        for row in self.rows.values():
            with self.subTest(row['id']):
                self.assertTrue(row['agrees'] or row['id'] in still_open, row)

    def test_ids_are_unique_and_every_case_names_a_source(self):
        self.assertEqual(len(self.rows), len(cases.CASES))
        self.assertEqual(len({entry['id'] for entry in self.entries}), len(self.entries))
        self.assertLessEqual({row['source'] for row in self.rows.values()}, set(cases.REFERENCES['sources']))
        self.assertLessEqual({entry['case'] for entry in self.entries if 'case' in entry}, set(self.rows))

    def test_spin_gravity_is_proportional_to_radius(self):
        self.assertAlmostEqual(cases.apparent_g(28.0) / cases.apparent_g(14.0), 2.0, places=9)
        self.assertEqual(cases.apparent_g(0.0), 0.0)

    def test_nasa_equation_reproduces_its_own_figures_4_5_and_4_6(self):
        self.assertAlmostEqual(cases.nasa_whipple_limit_cm(7000.0, 0.127, 10.7, 0.32, 2.7), 0.64, delta=0.02)
        self.assertAlmostEqual(cases.nasa_whipple_limit_cm(14900.0, 0.127, 10.7, 0.32, 2.7), 0.38, delta=0.02)
        self.assertAlmostEqual(cases.nasa_whipple_limit_cm(7000.0, 0.2, 10.7, 0.48, 2.7), 0.86, delta=0.02)

    def test_calling_the_fusion_page_leaves_the_shared_rates_alone(self):
        before = cases.vertex_radiation.sigma_v
        cases.neutron_share(0.5, 200.0, cases.reactivity_from_cross_section)
        self.assertIs(cases.vertex_radiation.sigma_v, before)


if __name__ == '__main__':
    unittest.main()
