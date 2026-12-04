"""Checks of the human-sensitivity study: the study must leave the human model as it found it, and the audits must hold.

    python3 lab/studies/human-sensitivity/tests/test_model.py
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class Sensitivity(unittest.TestCase):
    def test_moving_a_number_and_restoring_gives_the_reference_back(self):
        base = m.evaluate()
        for name, kind, lo, hi, apply in m.knobs():
            apply(hi)
        self.assertNotEqual(m.evaluate(), base)
        m.restore()
        self.assertEqual(m.evaluate(), base)

    def test_closed_form_agrees_with_stepping(self):
        self.assertLess(m.audit_horizon()['worst_relative'], 0.005)

    def test_page_model_agrees_with_the_reference(self):
        js = m.audit_javascript()
        if js['ran']:
            self.assertLess(js['worst_relative'], 1e-3)
            self.assertEqual(js['cause_mismatches'], 0)

    def test_a_failed_burnmod_is_the_body_without_it(self):
        d = m.audit_degraded()
        self.assertEqual(d['one_failed_vs_removed_worst_relative'], 0.0)
        self.assertEqual(d['whole_stack_at_zero_vs_natural'], 0.0)
        self.assertEqual(d['single_mod_monotonic_violations'], 0)
        self.assertTrue(d['whole_stack_monotonic'])

    def test_repeated_exposure_never_lasts_longer_and_recovers(self):
        r = m.audit_repeated()
        self.assertTrue(r['second_not_longer'] and r['recovers_monotonically'] and r['long_rest_same_as_first'])

    def test_faster_onset_never_raises_upright_tolerance(self):
        self.assertTrue(m.audit_onset()['direction_ok'])

    def test_compressed_page_clocks_report_the_same_limits(self):
        c = m.audit_compression()
        self.assertLess(c['burn_worst_relative'], 0.02)
        self.assertLess(c['ride_worst_relative'], 0.03)


if __name__ == '__main__':
    unittest.main()
