"""WF-4 (issue #88, program #84): a headless, engine-independent flight of G.U. WAYFARER 001 from Earth to Mars. Standard library only.

    python3 lab/studies/flight-state/flight_state.py          solves the flight, runs every check, writes results/flight.json (~1 min)
    python3 lab/studies/flight-state/flight_state.py --quick  the same at a coarser physics step (for the tests; nothing written)

One authoritative flight state, no renderer: a test particle with the ship's mass, thrust and exhaust velocity moves through a
heliocentric ephemeris (Sun, Earth-Moon barycentre, Mars, Jupiter) on one mission clock. The flight departs a parking orbit at lunar
distance, burns, coasts, flips with the engines off, brakes engine first and arrives in a 20,000 km Mars orbit. A presentation layer
(any engine: Godot, three.js, a film) only samples this state; time warp changes how often it samples, never the physics.

Kept apart on purpose:
- the physics grid (fixed 60 s steps from the epoch, split only at phase boundaries) and presentation frames (any time, any warp);
- the authoritative frame (heliocentric ecliptic J2000, metres, float64) and the frames shown to people or engines: Earth- and
  Mars-centred (axes parallel), the ship-local floating origin (float32 safe) and the ship body frame (+X bow, +Z dorsal);
- mission time (TDB seconds from the departure epoch) and ship proper time (special and weak-field general relativity);
- SOURCE ship values (the released Fiji ledger the mission replay flies) and CANDIDATE choices of this study (epoch, orbits, timing).

Nothing here is canon: no epoch, route or destination is released (data/space_navigator.toml: "EPOCH / SHIP POSITION UNRESOLVED";
data/simulations/wf_route_v1.json is a 1D diagnostic, not heliocentric). Every number carries a class: SOURCE, REFERENCE (published
astronomy), THEORY, CANDIDATE or MODEL (computed here).
"""
import hashlib
import json
import math
import struct
import subprocess
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FIJI = ROOT / 'data' / 'architecture' / 'fiji_crown.json'
PARAMS = ROOT / 'data' / 'wayfarer_3d.toml'
NAV = ROOT / 'data' / 'space_navigator.toml'
OUT = HERE / 'results' / 'flight.json'

C = 299792458.0                     # SI
G0 = 9.80665                        # SI
DAY = 86400.0
AU = 149597870700.0                 # IAU 2012 B2 (exact)
LY = 9460730472580800.0             # IAU light-year (Julian year x c, exact)
GM_SUN = 1.32712440018e20           # REFERENCE: IAU 2015 nominal / JPL DE heliocentric GM, m3/s2
GM = {'EMB': 4.0350323550225975e14,  # REFERENCE: Earth 3.986004418e14 + Moon 4.9028e12 (JPL), the barycentre carries both
      'MARS': 4.282837e13,          # REFERENCE: JPL Mars system GM
      'JUPITER': 1.26712764e17}     # REFERENCE: JPL Jupiter system GM
E_DHE3 = 18.353e6 * 1.602176634e-19 / ((2.01410178 + 3.01602932) * 1.66053907e-27)   # J per kg of D + 3He burned (THEORY; as mission-replay)

# REFERENCE: JPL "Approximate Positions of the Major Planets" (E. M. Standish), Table 1, valid 1800-2050, J2000 ecliptic and equinox.
# a [AU], e, I [deg], L [deg], long. perihelion [deg], long. node [deg]; each with its rate per Julian century.
STANDISH = {
    'EMB': ((1.00000261, 0.00000562), (0.01671123, -0.00004392), (-0.00001531, -0.01294668),
            (100.46457166, 35999.37244981), (102.93768193, 0.32327364), (0.0, 0.0)),
    'MARS': ((1.52371034, 0.00001847), (0.09339410, 0.00007882), (1.84969142, -0.00813131),
             (-4.55343205, 19140.30268499), (-23.94362959, 0.44441088), (49.55953891, -0.29257343)),
    'JUPITER': ((5.20288700, -0.00011607), (0.04838624, -0.00013253), (1.30439695, -0.00183714),
                (34.39644051, 3034.74612775), (14.72847983, 0.21252668), (100.47390909, 0.20469106)),
}

# ---------- CANDIDATE choices of this study (none is canon; each is written to results['assumptions']) ---------------------------------
CAND = {
    'epoch': ((2035, 9, 1, 0.0), 'departure epoch 2035-09-01 00:00 TDB, a fortnight before the 2035 perihelic Mars opposition; '
                                 'ILLUSTRATIVE: IGNITION has released no epoch (SPACE-010/016)'),
    'park_r_km': (384400.0, 'departure parking orbit: circular, ecliptic plane, lunar distance from the Earth-Moon barycentre (the '
                            'Luna Yard neighbourhood); the Moon itself is not a separate body here'),
    'hold_h': (6.0, 'DEPARTURE: hours in the parking orbit between the epoch and ignition (checks, drive start)'),
    'transfer_d': (9.0, 'ignition to Mars arrival, days: long enough at the verified thrust for a real coast between the burns'),
    'flip_s': (300.0, 'engines-off flip, as the mission replay (SOURCE there: a candidate timing, not verified attitude control)'),
    'flip_lead_s': (3600.0, 'the flip ends this long before the braking ignition'),
    'arrival_r_km': (20000.0, 'arrival orbit: circular, 20,000 km from the Mars centre, ecliptic plane, prograde'),
    'arrival_hold_d': (1.0, 'ARRIVAL: days propagated in the Mars orbit after cut-off to show it holds'),
    'plume': ('NARROW', 'both burns with the narrow propulsion plume (the wide braking mode, DPA-2, is a candidate and costs thrust)'),
    'step_s': (60.0, 'physics step (RK4, fixed grid from the epoch; split only at phase boundaries)'),
}
SOURCE_NOTES = {
    'thrust_cap_MN': (21.77, 'verified structural rating of the primary structure (#22, SR-22-1); the reference scenarios of the mission '
                             'replay fly it at constant flow'),
}


def cv(k):
    return CAND[k][0]


# ---------- 1. ship (SOURCE: the released Fiji ledger, FICTIONAL_PRODUCTION, as the mission replay flies it) -----------------------------
def ship():
    d = json.loads(FIJI.read_text())
    c = d['configurations'][d['selected']]
    p = tomllib.loads(PARAMS.read_text())
    ls = p['power']['loads']
    o2 = ls.get('o2_kg_per_person_day') if isinstance(ls, dict) else None
    F = SOURCE_NOTES['thrust_cap_MN'][0] * 1e6
    ve = c['ve_m_s']
    return dict(config=d['selected'], inputs_hash=d['inputs_hash'], status=d['status'], ve=ve, m0=c['ship']['departure_t'] * 1e3,
                dry=c['ship']['dry_t'] * 1e3, F=F, mdot=F / ve, fusion_per_jet=c['ship']['fusion_TW'] / c['ship']['jet_TW'],
                occupancy=p['crew']['rated_occupancy']['value'], o2_kg_person_day=o2)


# ---------- 2. time and ephemeris (REFERENCE elements, two-body Kepler motion over the flight) ---------------------------------------------
def jd(y, mo, d, h=0.0):
    """Julian date of a Gregorian calendar date (Meeus, chapter 7)."""
    if mo <= 2:
        y, mo = y - 1, mo + 12
    a = y // 100
    b = 2 - a + a // 4
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (mo + 1)) + d + b - 1524.5 + h / 24.0


JD_EPOCH = jd(*cv('epoch'))
T_EPOCH = (JD_EPOCH - 2451545.0) / 36525.0           # Julian centuries since J2000 (TDB)


def _elements(name, T):
    rows = STANDISH[name]
    a, e, I, L, wbar, node = (v0 + v1 * T for v0, v1 in rows)
    rate_M = (rows[3][1] - rows[4][1]) * math.pi / 180.0 / (36525.0 * DAY)       # mean-anomaly rate, rad/s
    return a * AU, e, math.radians(I), math.radians(L), math.radians(wbar), math.radians(node), rate_M


class Body:
    """A planet on a fixed Kepler orbit osculating at the epoch: its acceleration is the exact second derivative of its ephemeris,
    so a frame centred on it is exactly consistent with it. mu_kin = n^2 a^3 is the Kepler parameter of its tabulated motion."""

    def __init__(self, name, T=None):
        self.name = name
        a, e, I, L, wbar, node, n = _elements(name, T_EPOCH if T is None else T)
        self.a, self.e, self.n = a, e, n
        self.M0 = L - wbar
        w = wbar - node
        cw, sw, cO, sO, cI, sI = math.cos(w), math.sin(w), math.cos(node), math.sin(node), math.cos(I), math.sin(I)
        self.P = (cw * cO - sw * sO * cI, cw * sO + sw * cO * cI, sw * sI)
        self.Q = (-sw * cO - cw * sO * cI, -sw * sO + cw * cO * cI, cw * sI)
        self.mu_kin = n * n * a ** 3
        self.gm = GM[name]
        self.soi = a * (self.gm / GM_SUN) ** 0.4          # Laplace sphere of influence
        self._cache = {}

    def state(self, t):
        """(r, v) in the heliocentric ecliptic J2000 frame at mission time t (s from the epoch)."""
        s = self._cache.get(t)
        if s is not None:
            return s
        M = (self.M0 + self.n * t) % (2 * math.pi)
        E = M if self.e < 0.8 else math.pi
        for _ in range(50):
            dE = (E - self.e * math.sin(E) - M) / (1 - self.e * math.cos(E))
            E -= dE
            if abs(dE) < 1e-15:
                break
        cE, sE = math.cos(E), math.sin(E)
        b = self.a * math.sqrt(1 - self.e * self.e)
        x, y = self.a * (cE - self.e), b * sE
        Ed = self.n / (1 - self.e * cE)
        vx, vy = -self.a * sE * Ed, b * cE * Ed
        P, Q = self.P, self.Q
        s = ((P[0] * x + Q[0] * y, P[1] * x + Q[1] * y, P[2] * x + Q[2] * y),
             (P[0] * vx + Q[0] * vy, P[1] * vx + Q[1] * vy, P[2] * vx + Q[2] * vy))
        if len(self._cache) > 200000:
            self._cache.clear()
        self._cache[t] = s
        return s

    def accel(self, t):
        r = self.state(t)[0]
        k = -self.mu_kin / norm(r) ** 3
        return (k * r[0], k * r[1], k * r[2])


def norm(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def mul(k, a):
    return (k * a[0], k * a[1], k * a[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(a):
    return mul(1.0 / norm(a), a)


BODIES = {n: Body(n) for n in STANDISH}
EARTH, MARS = BODIES['EMB'], BODIES['MARS']


def _radii():
    nav = tomllib.loads(NAV.read_text())
    return {b['id']: b.get('radius_km', b.get('diameter_km', 0) / 2) * 1e3 for b in nav['body']}


RADII = _radii()


# ---------- 3. frames ---------------------------------------------------------------------------------------------------------------------
FRAMES = ('HCI', 'EARTH', 'MARS')        # heliocentric ecliptic J2000; Earth-Moon-barycentre- and Mars-centred, axes parallel to HCI
CENTRE = {'HCI': None, 'EARTH': EARTH, 'MARS': MARS}


def to_hci(frame, t, r, v):
    b = CENTRE[frame]
    if b is None:
        return r, v
    rb, vb = b.state(t)
    return add(r, rb), add(v, vb)


def from_hci(frame, t, r, v):
    b = CENTRE[frame]
    if b is None:
        return r, v
    rb, vb = b.state(t)
    return sub(r, rb), sub(v, vb)


def frame_accel(frame, t):
    b = CENTRE[frame]
    return (0.0, 0.0, 0.0) if b is None else b.accel(t)


def dominant(t, r_hci):
    """The frame a patched integrator uses: inside a planet's sphere of influence its centre, otherwise the Sun."""
    for f in ('EARTH', 'MARS'):
        if norm(sub(r_hci, CENTRE[f].state(t)[0])) < CENTRE[f].soi:
            return f
    return 'HCI'


# ---------- 4. dynamics: state (r[3], v[3], m, thrust dv, proper time) in a given frame ----------------------------------------------------
def gravity_hci(t, r):
    k = -GM_SUN / norm(r) ** 3
    a = [k * r[0], k * r[1], k * r[2]]
    phi = -GM_SUN / norm(r)
    for b in BODIES.values():
        d = sub(r, b.state(t)[0])
        dn = norm(d)
        k = -b.gm / dn ** 3
        a[0] += k * d[0]; a[1] += k * d[1]; a[2] += k * d[2]
        phi -= b.gm / dn
    return tuple(a), phi


def deriv(t, s, frame, thrust, sh):
    r, v, m = s[0:3], s[3:6], s[6]
    rh, vh = to_hci(frame, t, r, v)
    g, phi = gravity_hci(t, rh)
    af = frame_accel(frame, t)
    a = sub(g, af)
    dm = dv = 0.0
    if thrust is not None:
        at = sh['F'] / m
        a = add(a, mul(at, thrust))
        dm, dv = -sh['mdot'], at
    v2 = dot(vh, vh)
    dtau = 1.0 - 0.5 * v2 / (C * C) + phi / (C * C)     # weak field, first order (THEORY)
    return (v[0], v[1], v[2], a[0], a[1], a[2], dm, dv, dtau)


def rk4(t, s, h, frame, thrust, sh):
    k1 = deriv(t, s, frame, thrust, sh)
    k2 = deriv(t + h / 2, tuple(x + h / 2 * k for x, k in zip(s, k1)), frame, thrust, sh)
    k3 = deriv(t + h / 2, tuple(x + h / 2 * k for x, k in zip(s, k2)), frame, thrust, sh)
    k4 = deriv(t + h, tuple(x + h * k for x, k in zip(s, k3)), frame, thrust, sh)
    return tuple(x + h / 6 * (a + 2 * b + 2 * c + d) for x, a, b, c, d in zip(s, k1, k2, k3, k4))


def convert(s, t, f0, f1):
    rh, vh = to_hci(f0, t, s[0:3], s[3:6])
    r, v = from_hci(f1, t, rh, vh)
    return (*r, *v, *s[6:])


class Plan:
    """The phase schedule on the mission clock: (phase, t0, t1, thrust unit vector or None, attitude)."""

    def __init__(self, sh, u1, tau1, u2, tau2):
        t_ign = cv('hold_h') * 3600.0
        t_arr = t_ign + cv('transfer_d') * DAY
        t_b2 = t_arr - tau2
        t_flip1 = t_b2 - cv('flip_lead_s')
        t_flip0 = t_flip1 - cv('flip_s')
        t_end = t_arr + cv('arrival_hold_d') * DAY
        self.u1, self.u2, self.tau1, self.tau2 = u1, u2, tau1, tau2
        self.t_ign, self.t_arr, self.t_end = t_ign, t_arr, t_end
        self.phases = [('DEPARTURE', 0.0, t_ign, None), ('BURN_1', t_ign, t_ign + tau1, u1), ('COAST', t_ign + tau1, t_flip0, None),
                       ('FLIP', t_flip0, t_flip1, None), ('COAST', t_flip1, t_b2, None), ('BURN_2', t_b2, t_arr, u2),
                       ('ARRIVAL', t_arr, t_end, None)]
        self.valid = all(p[2] >= p[1] for p in self.phases)

    def boundaries(self):
        return sorted({p[1] for p in self.phases} | {p[2] for p in self.phases})

    def at(self, t):
        for p in self.phases:
            if p[1] <= t < p[2]:
                return p
        return self.phases[-1]

    def attitude(self, t):
        """Body +X (the bow): along the thrust while burning, held through the coast, turned at the flip (slerp, engines off)."""
        ph, t0, t1, u = self.at(t)
        if ph in ('DEPARTURE',):
            return self.u1
        if ph == 'BURN_1' or (ph == 'COAST' and t < self.phases[3][1]):
            return self.u1
        if ph == 'FLIP':
            return slerp(self.u1, self.u2, (t - t0) / (t1 - t0))
        return self.u2


def slerp(a, b, f):
    om = math.acos(max(-1.0, min(1.0, dot(a, b))))
    if om < 1e-12:
        return a
    return add(mul(math.sin((1 - f) * om) / math.sin(om), a), mul(math.sin(f * om) / math.sin(om), b))


def propagate(sh, plan, s0, t0, t1, frame='HCI', patched=False, h=None, record=None, on_switch=None):
    """Integrate from t0 to t1 on the fixed grid (multiples of h from the epoch), split at plan boundaries and at t1. In patched mode the
    state lives in the dominant body's frame and is handed over at a grid point after a sphere-of-influence crossing."""
    h = h or cv('step_s')
    cuts = [b for b in plan.boundaries() if t0 < b < t1] + [t1]
    t, s = t0, s0
    ci = 0
    while t < t1:
        g_next = (math.floor(t / h + 1e-9) + 1) * h
        while cuts[ci] <= t:
            ci += 1
        tn = min(g_next, cuts[ci])
        ph = plan.at(0.5 * (t + tn))
        s = rk4(t, s, tn - t, frame, ph[3], sh)
        t = tn
        if record is not None:
            record.append((t, frame, s))
        if patched:
            rh = to_hci(frame, t, s[0:3], s[3:6])[0]
            f = dominant(t, rh)
            if f != frame:
                s2 = convert(s, t, frame, f)
                if on_switch is not None:
                    on_switch(t, frame, f, s, s2)
                s, frame = s2, f
                if record is not None:
                    record.append((t, frame, s))
    return s, frame


# ---------- 5. departure, target and the two-burn solution ---------------------------------------------------------------------------------
def departure_state(sh):
    """Ship in the circular parking orbit at the epoch, Earth-centred, on the prograde side of the Sun-Earth line."""
    rE, vE = EARTH.state(0.0)
    zhat = unit(cross(rE, vE))
    rhat = unit(cross(zhat, unit(rE)))        # 90 deg ahead of the Earth along its own motion
    r = cv('park_r_km') * 1e3
    vc = math.sqrt(EARTH.gm / r)
    v = mul(vc, cross(zhat, rhat))
    return (*mul(r, rhat), *v, sh['m0'], 0.0, 0.0)


def target_state(plan):
    """Arrival point: circular Mars orbit, on the side facing the Earth's departure position, prograde in the ecliptic."""
    rM, vM = MARS.state(plan.t_arr)
    rE = EARTH.state(0.0)[0]
    zhat = (0.0, 0.0, 1.0)
    d = sub(rE, rM)
    p = unit((d[0], d[1], 0.0))
    r = cv('arrival_r_km') * 1e3
    v = mul(math.sqrt(MARS.gm / r), cross(zhat, p))
    return add(rM, mul(r, p)), add(vM, v)


def dirvec(az, el):
    return (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))


def angles(u):
    return math.atan2(u[1], u[0]), math.asin(max(-1.0, min(1.0, u[2])))


def fly_to_arrival(sh, x, s_dep, h):
    plan = Plan(sh, dirvec(x[0], x[1]), x[2], dirvec(x[3], x[4]), x[5])
    s, f = propagate(sh, plan, s_dep, 0.0, plan.t_arr, 'EARTH', patched=True, h=h)
    rh, vh = to_hci(f, plan.t_arr, s[0:3], s[3:6])
    return plan, rh, vh, s


def residual(sh, x, s_dep, h):
    plan, rh, vh, _ = fly_to_arrival(sh, x, s_dep, h)
    rt, vt = target_state(plan)
    dr, dv = sub(rh, rt), sub(vh, vt)
    return [dr[0] / 1e3, dr[1] / 1e3, dr[2] / 1e3, dv[0], dv[1], dv[2]], norm(dr), norm(dv)


def initial_guess(sh, s_dep, h):
    plan0 = Plan(sh, (1, 0, 0), 0.0, (1, 0, 0), 0.0)
    s, f = propagate(sh, plan0, s_dep, 0.0, plan0.t_arr, 'EARTH', patched=True, h=h * 10)
    rb, vb = to_hci(f, plan0.t_arr, s[0:3], s[3:6])
    rt, vt = target_state(plan0)
    D, dV = sub(rt, rb), sub(vt, vb)
    T = plan0.t_arr - plan0.t_ign
    a = sh['F'] / sh['m0']
    tau = (T - math.sqrt(T * T - 4 * norm(D) / a)) / 2
    u1 = unit(add(unit(D), mul(1 / (2 * a * tau), dV)))
    u2 = unit(add(mul(-1, unit(D)), mul(1 / (2 * a * tau), dV)))
    return [*angles(u1), tau, *angles(u2), tau]


def solve(sh, s_dep, h, log=None):
    """Newton on the six arrival errors (km and m/s) in six unknowns: both burn directions (azimuth, elevation) and durations."""
    x = initial_guess(sh, s_dep, h)
    steps = [1e-7, 1e-7, 1e-2, 1e-7, 1e-7, 1e-2]
    hist = []
    for it in range(25):
        f, er, ev = residual(sh, x, s_dep, h)
        hist.append(dict(iteration=it, pos_err_m=er, vel_err_m_s=ev))
        if log:
            log(f'  newton {it}: {er:.4g} m, {ev:.4g} m/s')
        if er < 0.01 and ev < 1e-5:
            break
        J = []
        for j in range(6):
            xp = list(x); xp[j] += steps[j]
            fp = residual(sh, xp, s_dep, h)[0]
            J.append([(a - b) / steps[j] for a, b in zip(fp, f)])
        dx = gauss([[J[j][i] for j in range(6)] for i in range(6)], [-v for v in f])
        lam = 1.0
        for _ in range(12):
            xn = [a + lam * b for a, b in zip(x, dx)]
            if xn[2] > 0 and xn[5] > 0 and Plan(sh, (1, 0, 0), xn[2], (1, 0, 0), xn[5]).valid:
                fn = residual(sh, xn, s_dep, h)[0]
                if sum(v * v for v in fn) < sum(v * v for v in f):
                    break
            lam /= 2
        x = xn
    return x, hist


def gauss(A, b):
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c:
                k = M[r][c] / M[c][c]
                M[r] = [a - k * b for a, b in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] for i in range(n)]


# ---------- 6. the headless simulation: fixed physics grid, presentation sampling, time warp ---------------------------------------------
class Sim:
    """What a runtime would hold: advance(t) integrates whole physics steps up to t; sample(t) interpolates between stored knots
    (cubic Hermite in position and velocity, linear in mass and clock). Time warp only changes how far each frame advances."""

    def __init__(self, sh, plan, s0, h):
        self.sh, self.plan, self.h = sh, plan, h
        self.t, self.frame, self.s = 0.0, 'EARTH', s0
        self.knots = [(0.0, *self._hci(0.0, 'EARTH', s0))]
        self.switches = []

    def _hci(self, t, f, s):
        r, v = to_hci(f, t, s[0:3], s[3:6])
        return r, v, s[6], s[7], s[8], f

    def advance(self, t_req):
        t_req = min(t_req, self.plan.t_end)
        grid = [b for b in self.plan.boundaries() if self.t < b <= t_req]
        t_target = max([math.floor(t_req / self.h + 1e-9) * self.h] + grid)
        if t_target <= self.t:
            return
        rec = []
        self.s, self.frame = propagate(self.sh, self.plan, self.s, self.t, t_target, self.frame, patched=True, h=self.h, record=rec,
                                       on_switch=lambda t, f0, f1, a, b: self.switches.append((t, f0, f1, a, b)))
        for t, f, s in rec:
            if t > self.knots[-1][0]:
                self.knots.append((t, *self._hci(t, f, s)))
        self.t = t_target

    def sample(self, t):
        import bisect
        ts = [k[0] for k in self.knots] if not hasattr(self, '_ts') or len(self._ts) != len(self.knots) else self._ts
        self._ts = ts
        i = max(0, min(bisect.bisect_right(ts, t) - 1, len(ts) - 2))
        k0, k1 = self.knots[i], self.knots[i + 1]
        dt = k1[0] - k0[0]
        u = (t - k0[0]) / dt
        h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
        d00, d10, d01, d11 = 6 * u ** 2 - 6 * u, 3 * u ** 2 - 4 * u + 1, -6 * u ** 2 + 6 * u, 3 * u ** 2 - 2 * u
        r = tuple(h00 * a + h10 * dt * va + h01 * b + h11 * dt * vb for a, va, b, vb in zip(k0[1], k0[2], k1[1], k1[2]))
        v = tuple((d00 * a + d10 * dt * va + d01 * b + d11 * dt * vb) / dt for a, va, b, vb in zip(k0[1], k0[2], k1[1], k1[2]))
        lin = lambda a, b: a + u * (b - a)
        return dict(t=t, r=r, v=v, m=lin(k0[3], k1[3]), dv=lin(k0[4], k1[4]), tau=lin(k0[5], k1[5]))


def state_hash(knots):
    h = hashlib.sha256()
    for k in knots:
        h.update(struct.pack('<8d', k[0], *k[1], *k[2], k[3]))
        h.update(struct.pack('<2d', k[4], k[5]))
    return h.hexdigest()[:16]


def run_sim(sh, plan, s_dep, h, warp=None):
    """Run the whole flight. warp=None: one call. warp=[(wall_s, factor), ...]: 30 fps presentation frames at those warps, each frame
    advancing the physics and sampling the state for display. Returns the sim and the presentation samples."""
    sim = Sim(sh, plan, s_dep, h)
    frames = []
    if warp is None:
        sim.advance(plan.t_end)
        return sim, frames
    t = 0.0
    for wall, factor in warp:
        for _ in range(int(round(wall * 30))):
            t = min(plan.t_end, t + factor / 30.0)
            sim.advance(t)
            frames.append(t)
            if t >= plan.t_end:
                break
    sim.advance(plan.t_end)
    return sim, frames


# ---------- 7. distant coordinates: sector + offset, and the float32 floating origin ------------------------------------------------------
SECTOR = 2.0 ** 32       # metres per sector cell (about 4.3e9 m); the offset stays below 2^31 m, where a float64 step is 2.4e-7 m


class SectorPos:
    """A position as an integer cell index per axis plus a float64 offset inside the cell; exact integer arithmetic for the cell."""

    def __init__(self, cell, off):
        self.cell, self.off = list(cell), list(off)
        self.recentre()

    @staticmethod
    def from_m(x):
        c = [round(v / SECTOR) for v in x]
        return SectorPos(c, [v - ci * SECTOR for v, ci in zip(x, c)])

    def recentre(self):
        for i in range(3):
            k = round(self.off[i] / SECTOR)
            if k:
                self.cell[i] += k
                self.off[i] -= k * SECTOR

    def moved(self, d):
        return SectorPos(self.cell, [a + b for a, b in zip(self.off, d)])

    def minus(self, o):
        """Exact difference to another position as float64 metres (cells subtracted as integers first)."""
        return [(a - b) * SECTOR + (x - y) for a, b, x, y in zip(self.cell, o.cell, self.off, o.off)]


def f32(x):
    return struct.unpack('<f', struct.pack('<f', x))[0]


def burn_gap(T, m1, md):
    """T - (m1/md) ln(m0/m1) for a constant-flow burn of T seconds ending at mass m1, without cancellation: with x = md T / m1 it is
    T (x/2 - x^2/3 + x^3/4 - ...). The textbook form loses about 0.05 m per one-second step at the Fiji exhaust speed."""
    x = md * T / m1
    s, p = 0.0, 1.0
    for k in range(1, 30):
        p *= x
        term = p / (k + 1)
        s += term if k % 2 else -term
        if term < 1e-18 * s:
            break
    return T * s


def distant_checks(sh):
    """Fly one hour of the burn law at each distance, three ways: plain float64 heliocentric metres, sector + offset, and the exact
    closed form (rocket equation, gravity-free: beyond the planets the Sun's pull is < 1e-5 m/s2 and is left out here on purpose)."""
    out = []
    ve, F, m0, md = sh['ve'], sh['F'], sh['m0'], sh['mdot']
    T, h = 3600.0, 1.0
    for name, dist in (('1 AU (inner planets)', AU), ('324.33 AU (mission replay reference end)', 324.33 * AU),
                       ('1 light-year', LY), ('4.24 light-years (Proxima Centauri)', 4.2465 * LY)):
        x0 = (dist, 0.0, 0.0)
        v0 = 0.016 * C        # cruise speed along +x, then thrust for an hour
        plain = list(x0)
        sec = SectorPos.from_m(x0)
        start = SectorPos.from_m(x0)
        v = v0
        t = 0.0
        for _ in range(int(T / h)):
            # exact per-step displacement of the constant-flow burn (so only the storage of the position is being tested)
            m_b = m0 - md * (t + h)
            dx = v * h + ve * burn_gap(h, m_b, md)
            v += ve * math.log1p(md * h / m_b)
            plain[0] += dx
            sec = sec.moved((dx, 0.0, 0.0))
            t += h
        m1 = m0 - md * T
        exact = v0 * T + ve * burn_gap(T, m1, md)
        e_plain = abs((plain[0] - x0[0]) - exact)
        e_sec = abs(sec.minus(start)[0] - exact)
        # float32 presentation: a hull point 120 m ahead of the ship, shown by an engine that stores float32
        part = sec.moved((120.0, 0.0, 0.0))
        local = part.minus(sec)
        e_local32 = abs(f32(local[0]) - 120.0)
        absx = part.cell[0] * SECTOR + part.off[0]
        e_abs32 = abs((f32(absx) - f32(sec.cell[0] * SECTOR + sec.off[0])) - 120.0)
        out.append(dict(name=name, distance_m=dist, distance_AU=dist / AU, burn_s=T, exact_dx_m=exact, float64_err_m=e_plain,
                        sector_err_m=e_sec, float64_ulp_m=math.ulp(dist), floating_origin_f32_err_m=e_local32, absolute_f32_err_m=e_abs32))
    return out


# ---------- 8. the run and its checks ----------------------------------------------------------------------------------------------------
WARP = [(10, 1.0), (10, 60.0), (5, 3600.0), (40, 86400.0), (10, 3600.0), (30, 86400.0)]


def inputs_hash():
    h = hashlib.sha256()
    for p in (HERE / 'flight_state.py', FIJI, PARAMS, NAV):
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def run(h=None, log=print, subprocess_check=True):
    h = h or cv('step_s')
    sh = ship()
    s_dep = departure_state(sh)
    log(f'ship {sh["config"]} ({sh["inputs_hash"]}): {sh["m0"] / 1e6:.3f} kt, {sh["F"] / 1e6:.2f} MN, ve {sh["ve"] / 1e6:.3f} Mm/s')
    x, hist = solve(sh, s_dep, h, log=log)
    plan = Plan(sh, dirvec(x[0], x[1]), x[2], dirvec(x[3], x[4]), x[5])
    rt, vt = target_state(plan)

    sim, _ = run_sim(sh, plan, s_dep, h)
    simw, frames = run_sim(sh, plan, s_dep, h, warp=WARP)
    k_arr = next(k for k in sim.knots if k[0] == plan.t_arr)
    k_end = sim.knots[-1]
    checks = []

    def check(name, ok, value, limit, note):
        checks.append(dict(check=name, result='PASS' if ok else 'FAIL', value=value, limit=limit, note=note))

    # arrival
    e_r, e_v = norm(sub(k_arr[1], rt)), norm(sub(k_arr[2], vt))
    check('arrival position', e_r < 1.0, e_r, '< 1 m', 'ship at cut-off against the target point of the 20,000 km Mars orbit')
    check('arrival velocity', e_v < 1e-3, e_v, '< 1 mm/s', 'ship velocity at cut-off against the target orbit velocity')
    # bound orbits at departure and arrival, periapsis above the atmosphere
    rr, vv = from_hci('MARS', k_end[0], k_end[1], k_end[2])
    worst = None
    for k in sim.knots:
        if k[0] >= plan.t_arr:
            r_, v_ = from_hci('MARS', k[0], k[1], k[2])
            el = orbit(r_, v_, MARS.gm)
            worst = el if worst is None or el['rp'] < worst['rp'] else worst
    check('Mars orbit holds', worst['energy'] < 0 and worst['rp'] > RADII['MARS'] + 200e3, worst['rp'] / 1e3,
          f'bound, periapsis > {(RADII["MARS"] + 200e3) / 1e3:.0f} km', 'lowest osculating periapsis over the arrival day')
    el_dep = orbit(*from_hci('EARTH', 0.0, sim.knots[0][1], sim.knots[0][2]), EARTH.gm)
    check('departure orbit bound', el_dep['energy'] < 0, el_dep['e'], 'bound (e < 1)', 'parking orbit at the epoch, Earth-centred')
    # resource accounting: rocket equation against the integrated thrust impulse, mass against flow x burn time
    m_arr, dvt = k_arr[3], k_arr[4]
    burn_s = plan.tau1 + plan.tau2
    m_flow = sh['m0'] - sh['mdot'] * burn_s
    tsi = sh['ve'] * math.log(sh['m0'] / m_arr)
    check('mass = flow x burn time', abs(m_arr - m_flow) < 1e-3, abs(m_arr - m_flow), '< 1 g', 'integrated mass against the ledger')
    check('thrust impulse = rocket equation', abs(dvt - tsi) / tsi < 1e-9, abs(dvt - tsi) / tsi, '< 1e-9 relative',
          'integrated F/m against ve ln(m0/m1)')
    check('propellant within the tanks', m_arr > sh['dry'], (sh['m0'] - m_arr) / 1e3, f'< {(sh["m0"] - sh["dry"]) / 1e3:.0f} t',
          'exhaust mass of this flight against departure less dry mass')
    vmax = max(norm(sub(k[2], EARTH.state(k[0])[1])) for k in sim.knots)
    # clock: ship proper time against mission time, compared with the closed-form special relativity bound
    tau_lag = k_end[0] - k_end[5]
    check('clock monotonic and consistent', all(b[0] > a[0] and b[5] > a[5] for a, b in zip(sim.knots, sim.knots[1:])) and
          0 < tau_lag < k_end[0] * (0.5 * (vmax + 5e4) ** 2 / C ** 2 + 2e-8), tau_lag,
          'mission time and proper time both increase; lag below the speed + solar potential bound', 'TDB mission seconds; ship proper time')
    # frames: patched-frame integration against one HCI integration, handovers, round trips
    ref_s, _ = propagate(sh, plan, s_dep_hci(s_dep), 0.0, plan.t_end, 'HCI', patched=False, h=h)
    d_frames = norm(sub(ref_s[0:3], k_end[1]))
    dv_frames = norm(sub(ref_s[3:6], k_end[2]))
    check('patched frames = single heliocentric frame', d_frames < 50.0 and dv_frames < 1e-3, d_frames,
          '< 50 m and 1 mm/s at the end', 'the same flight integrated in the Sun frame only, compared at the end of the arrival day')
    jumps = []
    for t, f0, f1, a, b in sim.switches:
        ra = to_hci(f0, t, a[0:3], a[3:6]); rb = to_hci(f1, t, b[0:3], b[3:6])
        jumps.append(dict(t_s=t, frm=f0, to=f1, dr_m=norm(sub(ra[0], rb[0])), dv_m_s=norm(sub(ra[1], rb[1]))))
    check('frame handovers continuous', len(jumps) == 2 and all(j['dr_m'] < 1e-3 and j['dv_m_s'] < 1e-9 for j in jumps),
          max(j['dr_m'] for j in jumps) if jumps else None, 'Earth -> Sun -> Mars, jump < 1 mm', 'heliocentric state either side of each switch')
    rt_err = 0.0
    for k in sim.knots[::50]:
        for f in FRAMES:
            r2, v2 = to_hci(f, k[0], *from_hci(f, k[0], k[1], k[2]))
            rt_err = max(rt_err, norm(sub(r2, k[1])))
    check('frame round trips', rt_err < 1e-3, rt_err, '< 1 mm', 'HCI -> Earth/Mars -> HCI at every 50th knot')
    # body frame: +X along the thrust, orthonormal, continuous through the flip
    att = [plan.attitude(t) for t in frange(0.0, plan.t_end, 60.0)]
    turn = max(math.degrees(math.acos(max(-1, min(1, dot(a, b))))) for a, b in zip(att, att[1:]))
    flip_rate = math.degrees(math.acos(dot(plan.u1, plan.u2))) / cv('flip_s')
    check('attitude continuous', turn <= flip_rate * 60.0 + 1e-6, turn, f'<= the flip rate x 60 s ({flip_rate * 60:.1f} deg)',
          'largest bow-axis turn between minute samples')
    # time warp and repeatability
    hw = state_hash(simw.knots)
    h1 = state_hash(sim.knots)
    check('time warp leaves physics unchanged', hw == h1, hw, f'= {h1}', f'{len(frames)} presentation frames at warps 1x to 86,400x')
    interp = interp_error(sim, sh, plan, h)
    q = h / 60.0      # cubic Hermite: position error ~ h^4, velocity ~ h^3
    check('presentation sampling', interp['r_m'] < 0.01 * q ** 4 and interp['v_m_s'] < 1e-4 * q ** 3, [interp['r_m'], interp['v_m_s']],
          f'< {0.01 * q ** 4:.3g} m and {1e-4 * q ** 3:.3g} m/s', 'Hermite sample at off-grid times against an exact stop at that time')
    sub_hash = None
    if subprocess_check:
        out = subprocess.run([sys.executable, '-I', str(Path(__file__)), '--hash', repr(x)], capture_output=True, text=True, check=True)
        sub_hash = out.stdout.strip()
        check('repeatable in a fresh process', sub_hash == h1, sub_hash, f'= {h1}', 'the solved plan flown again by a new interpreter')
    # distant coordinates
    far = distant_checks(sh)
    check('distant coordinate (sector + offset)', all(d['sector_err_m'] < 1e-3 and d['floating_origin_f32_err_m'] < 1e-3 for d in far),
          max(d['sector_err_m'] for d in far), '< 1 mm at 4.24 ly', 'one-hour burn far beyond the planets; float64 alone and float32 '
          'absolute coordinates fail there (see distant)')

    jet_J = 0.5 * sh['ve'] ** 2 * (sh['m0'] - m_arr)
    fus_J = jet_J * sh['fusion_per_jet']
    days = k_end[0] / DAY
    o2 = sh['occupancy'] * sh['o2_kg_person_day'] * days if sh['o2_kg_person_day'] else None
    phases = []
    for ph, t0, t1, u in plan.phases:
        k0 = nearest(sim, t0); k1 = nearest(sim, t1)
        phases.append(dict(phase=ph, t0_s=t0, t1_s=t1, hours=(t1 - t0) / 3600, burning=u is not None,
                           mass_t=[k0[3] / 1e3, k1[3] / 1e3], r_sun_AU=[norm(k0[1]) / AU, norm(k1[1]) / AU],
                           frame=[k0[6], k1[6]], speed_vs_sun_km_s=[norm(k0[2]) / 1e3, norm(k1[2]) / 1e3]))
    rows = []
    for k in sim.knots:
        if k[0] % 3600.0 == 0.0 or k[0] in plan.boundaries():
            rE = EARTH.state(k[0])[0]
            rows.append([k[0], k[6], *k[1], *k[2], k[3], k[5], norm(sub(k[1], rE)) / C])
    res = dict(
        study='flight-state', issue=88, program=84, version=1, inputs_hash=inputs_hash(),
        status='CANDIDATE (lab study; nothing promoted, no canon, no production edit)',
        ship=dict(config=sh['config'], fiji_inputs_hash=sh['inputs_hash'], fiji_status=sh['status'], departure_t=sh['m0'] / 1e3,
                  dry_t=sh['dry'] / 1e3, thrust_MN=sh['F'] / 1e6, ve_m_s=sh['ve'], flow_kg_s=sh['mdot'],
                  a0_g=sh['F'] / sh['m0'] / G0, occupancy=sh['occupancy']),
        units=dict(length='m', time='s (TDB from the epoch)', mass='kg', velocity='m/s', angle='rad', frame='heliocentric ecliptic J2000'),
        epoch=dict(calendar='2035-09-01T00:00:00 TDB', jd_tdb=JD_EPOCH, T_centuries_J2000=T_EPOCH),
        frames=dict(HCI='Sun-centred, ecliptic and equinox J2000, inertial (authoritative)',
                    EARTH='Earth-Moon barycentre-centred, axes parallel to HCI (departure)',
                    MARS='Mars-centred, axes parallel to HCI (arrival)',
                    SHIP_LOCAL='floating origin at the ship, axes parallel to HCI, float32 safe for presentation',
                    BODY='+X bow (thrust direction), +Z dorsal, as data/wayfarer_3d.toml [coordinates]',
                    soi_km=dict(EARTH=EARTH.soi / 1e3, MARS=MARS.soi / 1e3)),
        assumptions={k: dict(value=v[0], note=v[1]) for k, v in CAND.items()},
        sources=dict(ship='data/architecture/fiji_crown.json selected configuration (as lab/studies/mission-replay flies it)',
                     thrust=SOURCE_NOTES['thrust_cap_MN'][1], ephemeris='JPL Approximate Positions of the Major Planets, Table 1 '
                     '(Standish), osculating at the epoch', gm='JPL / IAU nominal values', radii='data/space_navigator.toml (NASA fact sheets)',
                     o2='data/wayfarer_3d.toml power.loads.o2_kg_per_person_day x rated occupancy'),
        solution=dict(burn1=dict(dir=plan.u1, s=plan.tau1), burn2=dict(dir=plan.u2, s=plan.tau2), newton=hist,
                      turn_deg=math.degrees(math.acos(dot(plan.u1, plan.u2)))),
        summary=dict(transfer_days=cv('transfer_d'), burn_h=[plan.tau1 / 3600, plan.tau2 / 3600],
                     coast_h=(plan.t_arr - plan.tau2 - plan.t_ign - plan.tau1) / 3600, peak_speed_vs_earth_km_s=vmax / 1e3,
                     peak_beta=vmax / C, earth_mars_at_arrival_AU=norm(sub(MARS.state(plan.t_arr)[0], EARTH.state(plan.t_arr)[0])) / AU,
                     path_AU=path_length(sim) / AU, light_time_at_arrival_min=norm(sub(k_arr[1], EARTH.state(k_arr[0])[0])) / C / 60,
                     ship_clock_behind_s=tau_lag, propellant_t=(sh['m0'] - m_arr) / 1e3, propellant_share=(sh['m0'] - m_arr) / (sh['m0'] - sh['dry']),
                     dv_thrust_km_s=dvt / 1e3, jet_energy_EJ=jet_J / 1e18, fusion_energy_EJ=fus_J / 1e18, dhe3_burned_kg=fus_J / E_DHE3,
                     jet_power_TW=0.5 * sh['F'] * sh['ve'] / 1e12, crew_o2_kg=o2, mission_days=days,
                     presentation_frames=len(frames), knots=len(sim.knots), state_hash=h1),
        phases=phases, handovers=jumps, distant=far, interp=interp, checks=checks,
        approximations=APPROX,
        columns=['t_s', 'frame', 'x', 'y', 'z', 'vx', 'vy', 'vz', 'm_kg', 'tau_s', 'light_time_earth_s'], rows=rows,
    )
    return res


def s_dep_hci(s):
    r, v = to_hci('EARTH', 0.0, s[0:3], s[3:6])
    return (*r, *v, *s[6:])


def orbit(r, v, mu):
    rn, v2 = norm(r), dot(v, v)
    en = 0.5 * v2 - mu / rn
    hv = cross(r, v)
    e = math.sqrt(max(0.0, 1 + 2 * en * dot(hv, hv) / mu ** 2))
    a = -mu / (2 * en) if en < 0 else math.inf
    return dict(energy=en, e=e, a=a, rp=a * (1 - e) if en < 0 else dot(hv, hv) / mu / (1 + e))


def frange(a, b, s):
    n = int((b - a) // s)
    return [a + i * s for i in range(n + 1)]


def nearest(sim, t):
    return min(sim.knots, key=lambda k: abs(k[0] - t))


def path_length(sim):
    return sum(norm(sub(b[1], a[1])) for a, b in zip(sim.knots, sim.knots[1:]))


def interp_error(sim, sh, plan, h):
    worst_r = worst_v = 0.0
    for frac in (0.013, 0.21, 0.37, 0.5, 0.63, 0.81, 0.97):
        t = plan.t_end * frac + 17.3
        k = max((k for k in sim.knots if k[0] <= t), key=lambda k: k[0])
        f = k[6]
        r, v = from_hci(f, k[0], k[1], k[2])
        s0 = (*r, *v, k[3], k[4], k[5])
        s, f2 = propagate(sh, plan, s0, k[0], t, f, patched=False, h=h)
        rh, vh = to_hci(f2, t, s[0:3], s[3:6])
        smp = sim.sample(t)
        worst_r = max(worst_r, norm(sub(rh, smp['r'])))
        worst_v = max(worst_v, norm(sub(vh, smp['v'])))
    return dict(r_m=worst_r, v_m_s=worst_v, times=7)


APPROX = [
    'Planets move on fixed Kepler orbits osculating at the epoch (JPL approximate elements; Mars a few thousand km from DE ephemerides, '
    'error grows over decades, not over this flight); the Earth is the Earth-Moon barycentre and the Moon is not a separate body.',
    'The Sun is fixed at the origin (its barycentric wobble, about 1 solar radius, is left out); gravity is Sun, Earth-Moon, Mars and '
    'Jupiter only; no radiation pressure, no planetary oblateness.',
    'The ship is a point mass: no attitude dynamics, the flip is a prescribed 300 s turn with the engines off; each burn holds one '
    'inertial direction (not an optimal steering law) at the verified 21.77 MN, constant flow, narrow plume.',
    'Proper time to first order (velocity and solar potential); light time is the straight-line distance over c, no Shapiro delay.',
    'Newtonian mechanics in the heliocentric frame: at the peak speed (beta about 4e-4) relativistic corrections to the path are '
    'below a metre over the flight.',
    'Crew resources are the O2 demand only (rated occupancy 12); water, food and power are OPEN for this flight.',
    'The epoch, the parking orbit, the arrival orbit and the timing are CANDIDATE choices; there is no released route or destination.',
]


def main():
    if '--hash' in sys.argv:
        x = eval(sys.argv[sys.argv.index('--hash') + 1], {}, {})
        sh = ship()
        s_dep = departure_state(sh)
        plan = Plan(sh, dirvec(x[0], x[1]), x[2], dirvec(x[3], x[4]), x[5])
        sim, _ = run_sim(sh, plan, s_dep, cv('step_s'))
        print(state_hash(sim.knots))
        return
    quick = '--quick' in sys.argv
    res = run(h=600.0 if quick else None, subprocess_check=not quick)
    s = res['summary']
    print(f"burns {s['burn_h'][0]:.2f} h + {s['burn_h'][1]:.2f} h, coast {s['coast_h']:.1f} h, peak {s['peak_speed_vs_earth_km_s']:.1f} km/s "
          f"(beta {s['peak_beta']:.2e}), propellant {s['propellant_t']:.1f} t ({100 * s['propellant_share']:.2f} % of the tanks), "
          f"D-3He {s['dhe3_burned_kg']:.0f} kg, ship clock {s['ship_clock_behind_s']:.2f} s behind")
    for c in res['checks']:
        print(f"  {c['result']}  {c['check']}: {c['value']!r} ({c['limit']})")
    fails = [c for c in res['checks'] if c['result'] != 'PASS']
    if not quick:
        OUT.parent.mkdir(exist_ok=True)
        OUT.write_text(json.dumps(res, indent=1, default=float) + '\n')
        print(f'wrote {OUT.relative_to(ROOT)}')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
