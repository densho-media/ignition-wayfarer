"""Issue #185: which integrator flies the runtime's flight fastest within a bounded error. Standard library only.

    python3 lab/studies/flight-state/integrator_scan.py       # about 5 s, writes results/integrator_scan.json

Flies the scenario's plan (data/simulations/wf_flight_v1.json) in the runtime's single heliocentric frame with each candidate method and
step, and compares every checkpoint-grid state with two references: the runtime's own RK4 at 60 s and RK4 at 15 s (the converged path).
"""
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCENARIO = json.loads((HERE.parents[2] / 'data' / 'simulations' / 'wf_flight_v1.json').read_text())
PLAN, SHIP = SCENARIO['plan'], SCENARIO['ship']
BODIES = [SCENARIO['bodies'][n] for n in ('EARTH', 'MARS', 'JUPITER')]
GM_SUN = SCENARIO['constants']['gm_sun']
CUTS = sorted({t for p in PLAN['phases'] for t in (p['t0'], p['t1'])})
SAMPLE_S = 3600.0
FINE_STEP_S = 60.0


def body_position(body, t):
    M = (body['M0_rad'] + body['n_rad_s'] * t) % math.tau
    e = body['e']
    E = M
    for _ in range(50):
        dE = (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
        E -= dE
        if abs(dE) < 1e-15:
            break
    x, y = body['a_m'] * (math.cos(E) - e), body['a_m'] * math.sqrt(1 - e * e) * math.sin(E)
    return [body['P'][i] * x + body['Q'][i] * y for i in range(3)]


def dynamical_rate(t, r):
    """sqrt(sum GM/d^3): the fastest local angular rate of the gravity field (rad/s)."""
    total = GM_SUN / math.hypot(*r) ** 3
    for b in BODIES:
        total += b['gm'] / math.dist(r, body_position(b, t)) ** 3
    return math.sqrt(total)


def acceleration(t, r, burn):
    n3 = math.hypot(*r) ** 3
    a = [-GM_SUN / n3 * x for x in r]
    for b in BODIES:
        d = [x - p for x, p in zip(r, body_position(b, t))]
        k = -b['gm'] / math.hypot(*d) ** 3
        a = [x + k * y for x, y in zip(a, d)]
    if burn:
        u, t0, m0 = burn
        at = SHIP['thrust_n'] / (m0 - SHIP['mdot_kg_s'] * (t - t0))
        a = [x + at * y for x, y in zip(a, u)]
    return a


def lin(x, *terms):
    return [xi + sum(c * k[i] for c, k in terms) for i, xi in enumerate(x)]


def rk4(t, r, v, h, burn):
    a1 = acceleration(t, r, burn)
    v2 = lin(v, (h / 2, a1))
    a2 = acceleration(t + h / 2, lin(r, (h / 2, v)), burn)
    v3 = lin(v, (h / 2, a2))
    a3 = acceleration(t + h / 2, lin(r, (h / 2, v2)), burn)
    v4 = lin(v, (h, a3))
    a4 = acceleration(t + h, lin(r, (h, v3)), burn)
    return (lin(r, (h / 6, v), (h / 3, v2), (h / 3, v3), (h / 6, v4)), lin(v, (h / 6, a1), (h / 3, a2), (h / 3, a3), (h / 6, a4)))


def nystrom4(t, r, v, h, burn):
    """Classical Runge-Kutta-Nystroem, order 4, three force evaluations (the force does not depend on velocity)."""
    a1 = acceleration(t, r, burn)
    a2 = acceleration(t + h / 2, lin(r, (h / 2, v), (h * h / 8, a1)), burn)
    a3 = acceleration(t + h, lin(r, (h, v), (h * h / 2, a2)), burn)
    return lin(r, (h, v), (h * h / 6, a1), (h * h / 3, a2)), lin(v, (h / 6, a1), (2 * h / 3, a2), (h / 6, a3))


def leapfrog(t, r, v, h, burn):
    v = lin(v, (h / 2, acceleration(t, r, burn)))
    r = lin(r, (h, v))
    return r, lin(v, (h / 2, acceleration(t + h, r, burn)))


def yoshida4(t, r, v, h, burn):
    w1 = 1 / (2 - 2 ** (1 / 3))
    for w in (w1, 1 - 2 * w1, w1):
        r, v = leapfrog(t, r, v, w * h, burn)
        t += w * h
    return r, v


METHODS = {'rk4': (rk4, 4), 'nystrom4': (nystrom4, 3), 'leapfrog': (leapfrog, 1), 'yoshida4': (yoshida4, 3)}


def fly(case):
    name, method, step, eta = case
    advance = METHODS[method][0]
    t, r, v, m = 0.0, PLAN['departure']['r'], PLAN['departure']['v'], PLAN['departure']['m_kg']
    states, steps, coarse = {0.0: (r, v)}, 0, 0
    while t < PLAN['t_end'] - 1e-6:
        h = step
        if eta is not None and dynamical_rate(t, r) * step > eta:
            h = FINE_STEP_S
        tn = min([(math.floor(t / h + 1e-9) + 1) * h] + [c for c in CUTS if c > t + 1e-9])
        phase = next((p['phase'] for p in PLAN['phases'] if p['t0'] <= 0.5 * (t + tn) < p['t1']), 'END')
        u = {'BURN_1': PLAN['u1'], 'BURN_2': PLAN['u2']}.get(phase)
        r, v = advance(t, r, v, tn - t, (u, t, m) if u else None)
        if u:
            m -= SHIP['mdot_kg_s'] * (tn - t)
        steps += 1
        coarse += h == step
        t = tn
        if t % SAMPLE_S == 0 or t in CUTS:
            states[t] = (r, v)
    return name, dict(method=method, step_s=step, eta=eta, steps=steps, coarse_steps=coarse, force_evals=steps * METHODS[method][1]), states


def error(states, ref, t0, t1):
    keys = [t for t in states if t in ref and t0 <= t <= t1]
    return dict(m=max(math.dist(states[t][0], ref[t][0]) for t in keys), m_s=max(math.dist(states[t][1], ref[t][1]) for t in keys))


def main():
    cases = [('converged', 'rk4', 15.0, None), ('current', 'rk4', 60.0, None)]
    cases += [(f'{m}_{int(h)}', m, h, None) for m in METHODS for h in (60.0, 600.0) if (m, h) != ('rk4', 60.0)]
    cases += [(f'{m}_{int(h)}_eta{eta}', m, h, eta) for m in ('rk4', 'nystrom4') for h in (300.0, 600.0, 1800.0, 3600.0) for eta in (0.002, 0.005)]
    with ProcessPoolExecutor() as pool:
        flown = {name: (rec, states) for name, rec, states in pool.map(fly, cases)}
    phases = {p['phase']: (p['t0'], p['t1']) for p in PLAN['phases']}
    spans = {'to_burn_1_end': (0.0, phases['BURN_1'][1]), 'to_burn_2_start': (0.0, phases['BURN_2'][0]), 'to_arrival': (0.0, PLAN['t_arr']),
             'to_end': (0.0, PLAN['t_end'])}
    out = {}
    for name, (rec, states) in flown.items():
        out[name] = rec | {'vs_current': {k: error(states, flown['current'][1], *s) for k, s in spans.items()},
                           'vs_converged': {k: error(states, flown['converged'][1], *s) for k, s in spans.items()}}
        print(f"{name:26s} steps {rec['steps']:6d} evals {rec['force_evals']:6d} | vs current, m: "
              + ' '.join(f"{k} {out[name]['vs_current'][k]['m']:.2e}" for k in spans) + f" | vs converged to_end {out[name]['vs_converged']['to_end']['m']:.2e}")
    (HERE / 'results' / 'integrator_scan.json').write_text(json.dumps(dict(issue='#185', scenario_state_hash=SCENARIO['source']['state_hash'],
        runs=out), indent=1) + '\n')


if __name__ == '__main__':
    main()
