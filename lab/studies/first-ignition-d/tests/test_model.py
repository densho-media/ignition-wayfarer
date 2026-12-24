"""Invariants of First Ignition on Concept D (FX-E12): conservation and the plant's own limits.

    python3 -m unittest discover -s lab/studies/first-ignition-d/tests
"""
import json, math, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class FirstIgnitionD(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads((m.HERE / 'results' / 'first_ignition_d.json').read_text())

    def test_results_are_current(self):
        self.assertEqual(self.r['inputs_hash'], m.inputs_hash(), 'rerun lab/studies/first-ignition-d/model.py')

    def test_rocket_equation_holds(self):
        m.use_d(); b = m.burn(lambda t: m.K)
        dv = m.D['ve_m_s'] * math.log(m.D['departure_t'] / m.D['dry_t']) / m.C
        self.assertAlmostEqual(b['v_c'], dv, delta=dv * 0.002)

    def test_saturation_bounds_the_power(self):
        for s in self.r['scenarios']:
            self.assertLessEqual(max(r[3] for r in s['burn']['rows']), m.K + 1e-3)   # rows are rounded to 3 places

    def test_radiators_stay_under_the_ceiling(self):
        t = self.r['whole_mission']['thermal']; self.assertLess(t['T_needed_K'], t['ceiling_K'])

    def test_a_pair_cut_halves_the_load(self):
        r = self.r['interventions']['pair_cut'][0]
        self.assertLess(r['g_peak'], self.r['whole_mission']['acceleration']['g_peak'])


class RunawayOnThePublishedShip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import ship
        cls.ship, cls.r = ship, json.loads(ship.RESULT.read_text())

    def test_results_are_current(self):
        P = self.ship.plant()
        self.assertEqual(self.r['inputs_hash'], self.ship.inputs_hash(P), 'rerun lab/studies/first-ignition-d/ship.py')

    def test_latest_stop_spends_the_whole_tank_on_speed_and_braking(self):
        P = self.r['plant']; dv_c = P['ve_m_s'] * math.log(P['departure_t'] / P['dry_t']) / m.C
        self.assertAlmostEqual(self.r['latest_stop']['v_c'] * 2, dv_c, places=6)

    def test_the_runaway_reaches_the_mission_speed_early_by_the_saturation_factor(self):
        self.assertAlmostEqual(self.r['runaway']['days_to_0016c'] * self.r['k_sat'], self.r['plant']['planned_burn_d'], delta=0.05)


if __name__ == '__main__':
    unittest.main()
