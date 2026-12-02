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


if __name__ == '__main__':
    unittest.main()
