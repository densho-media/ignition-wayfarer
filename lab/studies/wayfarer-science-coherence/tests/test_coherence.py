import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import cases  # noqa: E402
import check  # noqa: E402
import views  # noqa: E402


class ReferenceCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {row['id']: row for row in cases.evaluate_all()}
        cls.entries = check.register()

    def test_a_case_that_differs_has_an_open_register_entry(self):
        still_open = {case for entry in self.entries if entry['state'] == check.OPEN for case in entry['cases']}
        for row in self.rows.values():
            with self.subTest(row['id']):
                self.assertTrue(row['agrees'] or row['id'] in still_open, row)

    def test_ids_are_unique_and_every_case_names_a_source(self):
        self.assertEqual(len(self.rows), len(cases.CASES))
        self.assertEqual(len({entry['id'] for entry in self.entries}), len(self.entries))
        self.assertLessEqual({row['source'] for row in self.rows.values()}, set(cases.REFERENCES['sources']))
        self.assertLessEqual({case for entry in self.entries for case in entry['cases']}, set(self.rows))

    def test_spin_gravity_is_proportional_to_radius(self):
        self.assertAlmostEqual(cases.apparent_g(28.0) / cases.apparent_g(14.0), 2.0, places=9)
        self.assertEqual(cases.apparent_g(0.0), 0.0)

    def test_nasa_equation_reproduces_its_own_figures_4_5_and_4_6(self):
        self.assertAlmostEqual(cases.nasa_whipple_limit_cm(7000.0, 0.127, 10.7, 0.32, 2.7), 0.64, delta=0.02)
        self.assertAlmostEqual(cases.nasa_whipple_limit_cm(14900.0, 0.127, 10.7, 0.32, 2.7), 0.38, delta=0.02)
        self.assertAlmostEqual(cases.nasa_whipple_limit_cm(7000.0, 0.2, 10.7, 0.48, 2.7), 0.86, delta=0.02)


class ShownValues(unittest.TestCase):
    def compare(self, sentence, owner):
        quantity = views.Quantity('Mass', 't', lambda: owner, (('dust', f'weighs {views.NUMBER} t', 1),))
        with mock.patch.object(views, 'QUANTITIES', (quantity,)), mock.patch.object(views, 'page', lambda site, name: sentence):
            return views.compare(None)[0]

    def test_a_value_agrees_to_the_digits_shown(self):
        self.assertTrue(self.compare('<p>It weighs <b>2.75</b> t</p>', 2.7499)['agrees'])
        self.assertFalse(self.compare('<p>It weighs 2.75 t</p>', 2.80)['agrees'])

    def test_a_missing_sentence_disagrees(self):
        self.assertFalse(self.compare('<p>It is heavy</p>', 2.75)['agrees'])

    def test_a_shared_row_must_have_the_same_status_everywhere(self):
        def page(site, name):
            status = 'phys' if name == 'dust' else 'model'
            return f'<section id="certainty"><tr><th scope="row">Speed <span class="ev ev-{status}">x</span></th><td class="num">1</td><td>2</td><td>3</td></tr></section>'
        with mock.patch.object(views, 'page', page):
            self.assertFalse(views.certainty(None)[0]['agrees'])


if __name__ == '__main__':
    unittest.main()
