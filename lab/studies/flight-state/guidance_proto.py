"""Prototype of the runtime model (HCI single-frame RK4, 60 s grid) and the helm's guidance law, before porting to GDScript.
Reads data/simulations/wf_flight_v1.json only. python3 lab/studies/flight-state/guidance_proto.py (#93)"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SC = json.loads((ROOT / 'data/simulations/wf_flight_v1.json').read_text())
GMS = SC['constants']['gm_sun']
C = SC['constants']['c']
B = SC['bodies']
P = SC['plan']
SH = SC['ship']
H = P['step_s']


def body_state(b, t):
    M = (b['M0_rad'] + b['n_rad_s'] * t) % (2 * math.pi)
    e = b['e']
    E = M if e < 0.8 else math.pi
    for _ in range(50):
        dE = (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
        E -= dE
        if abs(dE) < 1e-15:
            break
    cE, sE = math.cos(E), math.sin(E)
    a = b['a_m']
    bb = a * math.sqrt(1 - e * e)
    x, y = a * (cE - e), bb * sE
    Ed = b['n_rad_s'] / (1 - e * cE)
    vx, vy = -a * sE * Ed, bb * cE * Ed
    Pp, Q = b['P'], b['Q']
    return [Pp[i] * x + Q[i] * y for i in range(3)], [Pp[i] * vx + Q[i] * vy for i in range(3)]


def grav(t, r):
    n = math.sqrt(sum(x * x for x in r))
    k = -GMS / n ** 3
    a = [k * x for x in r]
    phi = -GMS / n
    for b in B.values():
        rb = body_state(b, t)[0]
        d = [r[i] - rb[i] for i in range(3)]
        dn = math.sqrt(sum(x * x for x in d))
        k = -b['gm'] / dn ** 3
        for i in range(3):
            a[i] += k * d[i]
        phi -= b['gm'] / dn
    return a, phi


def deriv(t, s, u, thr):
    r, v, m = s[0:3], s[3:6], s[6]
    g, phi = grav(t, r)
    dm = dv = 0.0
    if thr > 0:
        at = SH['thrust_n'] * thr / m
        g = [g[i] + at * u[i] for i in range(3)]
        dm, dv = -SH['mdot_kg_s'] * thr, at
    v2 = sum(x * x for x in v)
    return [v[0], v[1], v[2], g[0], g[1], g[2], dm, dv, 1.0 - 0.5 * v2 / C / C + phi / C / C]


def rk4(t, s, h, u, thr):
    k1 = deriv(t, s, u, thr)
    k2 = deriv(t + h / 2, [x + h / 2 * k for x, k in zip(s, k1)], u, thr)
    k3 = deriv(t + h / 2, [x + h / 2 * k for x, k in zip(s, k2)], u, thr)
    k4 = deriv(t + h, [x + h * k for x, k in zip(s, k3)], u, thr)
    return [x + h / 6 * (a + 2 * b + 2 * c + d) for x, a, b, c, d in zip(s, k1, k2, k3, k4)]


def cuts():
    return sorted({p['t0'] for p in P['phases']} | {p['t1'] for p in P['phases']})


def plan_cmd(t):
    for p in P['phases']:
        if p['t0'] <= t < p['t1']:
            if p['phase'] == 'BURN_1':
                return P['u1'], 1.0
            if p['phase'] == 'BURN_2':
                return P['u2'], 1.0
    return None, 0.0


def guide_cmd(t, s):
    """E-guidance (zero-effort miss / velocity, fixed arrival time): a = 6 ZEM / tgo^2 - 2 ZEV / tgo, gravity held at its value here."""
    tgo = P['t_arr'] - t
    if tgo < 0.5 * H:
        return None, 0.0
    r, v = s[0:3], s[3:6]
    g, _ = grav(t, r)
    rT, vT = P['target']['r'], P['target']['v']
    zem = [rT[i] - (r[i] + v[i] * tgo + 0.5 * g[i] * tgo * tgo) for i in range(3)]
    zev = [vT[i] - (v[i] + g[i] * tgo) for i in range(3)]
    a = [6 * zem[i] / tgo ** 2 - 2 * zev[i] / tgo for i in range(3)]
    an = math.sqrt(sum(x * x for x in a))
    amax = SH['thrust_n'] / s[6]
    if an < 1e-9:
        return None, 0.0
    return [x / an for x in a], min(1.0, an / amax)


def fly(deviate_at=None, dev=None, guide_from=None, t_end=None):
    s = P['departure']['r'] + P['departure']['v'] + [P['departure']['m_kg'], 0.0, 0.0]
    t = 0.0
    t_end = t_end or P['t_arr']
    cs = [c for c in cuts() if c > 0] + [t_end]
    rec = {}
    while t < t_end - 1e-9:
        g_next = (math.floor(t / H + 1e-9) + 1) * H
        tn = min(g_next, min(c for c in cs if c > t + 1e-9))
        if guide_from is not None and t >= guide_from:
            u, thr = guide_cmd(t, s)
        else:
            u, thr = plan_cmd(0.5 * (t + tn))
            if deviate_at is not None and t >= deviate_at and u is not None:
                thr *= dev[0]
                yaw = math.radians(dev[1])
                u = [u[0] * math.cos(yaw) - u[1] * math.sin(yaw), u[0] * math.sin(yaw) + u[1] * math.cos(yaw), u[2]]
        s = rk4(t, s, tn - t, u, thr)
        t = tn
        rec[round(t, 6)] = s
    return s, rec


def err(s):
    rT, vT = P['target']['r'], P['target']['v']
    return math.dist(s[0:3], rT), math.dist(s[3:6], vT)


if __name__ == '__main__':
    import time
    t0 = time.time()
    s, rec = fly()
    print('plan replay: arrival error %.3f m, %.3g m/s; %.1f s' % (*err(s), time.time() - t0))
    for cp in SC['checkpoints']:
        if cp['t_s'] in rec:
            print('  cp %7.0f: %.3f m' % (cp['t_s'], math.dist(rec[cp['t_s']][0:3], cp['r'])))
    # deviation: throttle 70 % and 3 deg yaw from 2 h into burn 1, then guidance from the end of the planned burn 1
    s, _ = fly(deviate_at=P['t_ign'] + 7200, dev=(0.7, 3.0), guide_from=P['t_ign'] + P['tau1'])
    print('deviated, no guidance -> see miss');
    s2, _ = fly(deviate_at=P['t_ign'] + 7200, dev=(0.7, 3.0))
    print('  miss without guidance: %.0f km, %.1f m/s' % (err(s2)[0] / 1e3, err(s2)[1]))
    print('  with guidance from burn-1 end: %.3f km, %.3f m/s; propellant %.2f t (plan 129.04)' % (err(s)[0] / 1e3, err(s)[1], (P['departure']['m_kg'] - s[6]) / 1e3))
