"""Invariants of the First Ignition candidate study (FX-E4): conservation and ordering, not the story's choices.

    python3 -m unittest discover -s lab/studies/first-ignition/tests
"""
import json, math, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class FirstIgnition(unittest.TestCase):
    def test_results_are_current(self):
        r = json.loads((m.HERE / 'results' / 'first_ignition.json').read_text())
        self.assertEqual(r['inputs_hash'], m.inputs_hash(), 'rerun lab/studies/first-ignition/model.py')

    def test_rocket_equation_holds(self):
        b = m.burn(1.7); m0, m1 = m.FDA['departure_t'], m.FDA['departure_t'] - b['propellant_used_t']
        self.assertAlmostEqual(b['v_c'], m.FDA['ve_m_s'] * math.log(m0 / m1) / m.C, delta=1e-6)

    def test_constant_power_trades_flow_for_thrust(self):
        a, b = m.burn(1.0), m.burn(1.0, ve_factor=0.1)          # same power, a tenth of the exhaust velocity
        self.assertAlmostEqual(b['thrust_MN'] / a['thrust_MN'], 10.0, delta=1e-6)
        self.assertAlmostEqual(b['flow_kg_s'] / a['flow_kg_s'], 100.0, delta=1e-6)
        self.assertLess(b['duration_h'], a['duration_h'] / 50)

    def test_a_flow_runaway_ends_in_hours_and_a_power_runaway_lasts_days(self):
        c = {x['id']: x for x in m.candidates()}
        self.assertLess(c['B6']['burn']['duration_h'], 24.0)
        self.assertGreater(c['Csat']['burn']['duration_h'], 3 * 24.0)

    def test_radiators_follow_stefan_boltzmann(self):
        self.assertAlmostEqual(m.heat(2.0)['T_needed_K'] / m.heat(1.0)['T_needed_K'],
                               ((2 * m.FDA['absorbed_W'] + m.FDA['other_hot_W']) / (m.FDA['absorbed_W'] + m.FDA['other_hot_W'])) ** 0.25, delta=1e-9)

    def test_deadlines_are_ordered(self):
        d = m.deadline()
        self.assertLess(d['latest_cut_to_stop_and_return_at_same_speed']['cut_v_c'], d['latest_cut_to_stop']['cut_v_c'])


if __name__ == '__main__':
    unittest.main()
