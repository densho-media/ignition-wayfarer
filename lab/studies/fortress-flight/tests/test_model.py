"""Invariants of the coupled flight (FX-E3): physics and margins, not the scenario's tuning.

    python3 -m unittest discover -s lab/studies/fortress-flight/tests
"""
import json, math, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model as m


class Flight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = {(r['config'], len(r['mods']), r['posture'], r['plan']): r for r in (m.fly(*c) for c in m.CASES)}

    def test_released_ship_never_exceeds_its_own_structure(self):
        r = self.runs[('wsi', 0, 'couch', 'emergency')]
        self.assertLess(r['peak_g'], 0.5)
        self.assertLessEqual(r['peak_structure_use'], 1.0)

    def test_structure_and_lateral_loads_stay_within_limits(self):
        for r in self.runs.values():
            self.assertLessEqual(r['peak_structure_use'], 1.0 + 1e-6, r['config'])
            self.assertLessEqual(r['peak_lateral_use'], 1.0 + 1e-6, r['config'])

    def test_turning_is_not_instant(self):
        c = m.configs()['fortress_f']; a = m.ASSUME['lateral_end_g'] * m.G0 / (c['length_m'] / 2)
        self.assertGreater(2 * math.sqrt((math.pi / 2) / a), 20.0)      # a quarter turn under the lateral limit takes more than 20 s

    def test_momentum_and_mass(self):
        c = m.configs()['fortress_f']; sh = m.new_ship(c); sh['th'] = math.pi / 2; sh['g_cmd'] = 3.0
        m0 = sh['m']; impulse = 0.0
        for _ in range(600):
            r = m.ship_step(c, sh, 0.1, math.pi / 2); impulse += r['thrust_N'] * 0.1
        self.assertAlmostEqual(sh['m'], m0 - sh['used'], delta=1.0)
        p = sh['vy'] * (m0 + sh['m']) / 2
        self.assertAlmostEqual(p / impulse, 1.0, delta=0.01)

    def test_the_human_decides_the_outcome(self):
        nat = self.runs[('fortress_f', 0, 'couch', 'emergency')]; mod = self.runs[('fortress_f', 7, 'couch', 'emergency')]
        self.assertFalse(nat['pilot_extended']); self.assertTrue(nat['guardian'])
        self.assertTrue(mod['pilot_extended'])
        self.assertGreater(mod['y_cross_km'], nat['y_cross_km'])

    def test_first_ignition_power_runaway_is_a_heat_event(self):
        fi = m.first_ignition()
        self.assertAlmostEqual(fi['k_heat_steady'], fi['reject_W'] / fi['q_in_canon_W'], places=6)
        for r in fi['rows']:
            if r['k'] > fi['k_heat_steady']:
                self.assertIsNotNone(r['buffer_s'])
            self.assertLess(r['g'], 1.5)                      # even ten times the power is not a high-G event at departure mass
        for r in fi['flow_rows']:                             # at constant jet power, thrust times exhaust velocity is fixed
            self.assertAlmostEqual(r['thrust_MN'] * r['ve_km_s'] * 1e9 / 2, m.configs()['wsi']['jet_W'], delta=1e6)

    def test_results_are_current(self):
        r = json.loads((Path(__file__).resolve().parents[1] / 'results' / 'flight.json').read_text())
        self.assertEqual(r['inputs_hash'], m.inputs_hash())


if __name__ == '__main__':
    unittest.main()
