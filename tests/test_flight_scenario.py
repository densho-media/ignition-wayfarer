"""WF-9 (#93): the flight scenario the helm flies (data/simulations/wf_flight_v1.json, imported from the #88 study) carries the released
ship numbers unchanged and a physically consistent plan. Owner numbers and invariants only; the runtime's own replay of #88 is the
native Godot `flight` check."""
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SC = json.loads((ROOT / 'data/simulations/wf_flight_v1.json').read_text())
FIJI = json.loads((ROOT / 'data/architecture/fiji_crown.json').read_text())


def body_state(b, t):
    M = (b['M0_rad'] + b['n_rad_s'] * t) % (2 * math.pi)
    e = b['e']
    E = M
    for _ in range(50):
        E -= (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
    a = b['a_m']
    bb = a * math.sqrt(1 - e * e)
    x, y = a * (math.cos(E) - e), bb * math.sin(E)
    Ed = b['n_rad_s'] / (1 - e * math.cos(E))
    vx, vy = -a * math.sin(E) * Ed, bb * math.cos(E) * Ed
    return ([b['P'][i] * x + b['Q'][i] * y for i in range(3)], [b['P'][i] * vx + b['Q'][i] * vy for i in range(3)])


class FlightScenario(unittest.TestCase):
    def test_ship_is_the_released_ledger(self):
        c = FIJI['configurations'][FIJI['selected']]
        s = SC['ship']
        self.assertEqual(s['config'], FIJI['selected'])
        self.assertAlmostEqual(s['m0_kg'], c['ship']['departure_t'] * 1e3, delta=1e-3)
        self.assertAlmostEqual(s['dry_kg'], c['ship']['dry_t'] * 1e3, delta=1e-3)
        self.assertAlmostEqual(s['ve_m_s'], c['ve_m_s'], delta=1e-6)
        self.assertEqual(s['thrust_n'], 21.77e6)                          # #22 verified rating
        self.assertAlmostEqual(s['mdot_kg_s'], s['thrust_n'] / s['ve_m_s'], delta=1e-12)
        self.assertEqual(SC['source']['fiji_inputs_hash'], FIJI['inputs_hash'][:16])

    def test_plan_is_consistent(self):
        p = SC['plan']
        for u in (p['u1'], p['u2']):
            self.assertAlmostEqual(math.hypot(*u), 1.0, places=12)
        phases = p['phases']
        self.assertEqual([x['phase'] for x in phases], ['DEPARTURE', 'BURN_1', 'COAST', 'FLIP', 'COAST', 'BURN_2', 'ARRIVAL'])
        for a, b in zip(phases, phases[1:]):
            self.assertEqual(a['t1'], b['t0'])
        self.assertEqual(phases[-2]['t1'], p['t_arr'])
        # propellant of the two full-thrust burns is within the tanks
        used = SC['ship']['mdot_kg_s'] * (p['tau1'] + p['tau2'])
        self.assertLess(used, SC['ship']['m0_kg'] - SC['ship']['dry_kg'])

    def test_target_is_the_circular_mars_orbit(self):
        p = SC['plan']
        rM, vM = body_state(SC['bodies']['MARS'], p['t_arr'])
        r = [a - b for a, b in zip(p['target']['r'], rM)]
        v = [a - b for a, b in zip(p['target']['v'], vM)]
        rn = math.hypot(*r)
        self.assertAlmostEqual(rn, p['target']['orbit_r_m'], delta=1.0)
        self.assertAlmostEqual(math.hypot(*v), math.sqrt(SC['bodies']['MARS']['gm'] / rn), delta=1e-6)
        self.assertAlmostEqual(sum(a * b for a, b in zip(r, v)), 0.0, delta=1e-3 * rn)

    def test_departure_is_the_bound_parking_orbit(self):
        d = SC['plan']['departure']
        rE, vE = body_state(SC['bodies']['EARTH'], 0.0)
        r = [a - b for a, b in zip(d['r'], rE)]
        v = [a - b for a, b in zip(d['v'], vE)]
        mu = SC['bodies']['EARTH']['gm']
        energy = sum(x * x for x in v) / 2 - mu / math.hypot(*r)
        self.assertLess(energy, 0.0)
        self.assertAlmostEqual(math.hypot(*r), 384400e3, delta=1.0)
        self.assertEqual(SC['checkpoints'][0]['t_s'], 0.0)
        for a, b in zip(SC['checkpoints'][0]['r'], d['r']):
            self.assertAlmostEqual(a, b, delta=1e-3)


if __name__ == '__main__':
    unittest.main()
