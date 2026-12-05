"""Invariants of the First Ignition mission consequences: the rocket equation closes on every leg of every ending.

    python3 -m unittest discover -s lab/studies/first-ignition-d/tests
"""
import math, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mission as ms


class MissionConsequences(unittest.TestCase):
    def test_delta_v_budget_closes(self):
        D = ms.D; total = D['ve_m_s'] * math.log(D['departure_t'] / D['dry_t'])
        for cut in ms.CUT_DAYS:
            r = ms.runaway(cut)
            used = 2 * r['v_cut_c'] * ms.C           # out to the cut speed, then back to rest
            self.assertAlmostEqual(used + r['home']['dv_left_km_s'] * 1e3, total, delta=total * 1e-6)

    def test_reference_mission_closes_with_reserve(self):
        ref = ms.reference()
        self.assertGreater(ref['propellant_t']['home'], 0)
        self.assertAlmostEqual(sum(l['AU'] for l in ref['legs'][:3]), ms.DEST_AU - ms.R0_AU, delta=1e-6)

    def test_latest_stop_leaves_nothing(self):
        d = ms.latest_stop_day(); r = ms.leg(ms.D['departure_t'] * 1e3, 0, 0, ms.K, +1, until_s=d * ms.DAY)
        self.assertAlmostEqual(ms.dv_left(r['m']) / r['v'], 1.0, delta=1e-3)


if __name__ == '__main__':
    unittest.main()
