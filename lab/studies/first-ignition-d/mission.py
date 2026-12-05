"""First Ignition on Concept D: the whole mission after an uncontrolled burn toward day 11, against the 0.016 c reference mission.

Owner brief 2026-12-05 18:44Z ("Protected Integration Refinement", First Ignition): develop the complete mission consequences of the
Concept D candidate with an extended uncontrolled burn toward day 11 and compare them with the 0.016 c reference mission (braking,
reaction mass, journey duration, survival, return). Canon stays as it is until the author selects the reconciled mission.

Inputs: the Concept D plant of model.py (FDA Phase V, IMPORTED), the crew limits of lab/studies/sustained-burn, the dust environment
and Brow stack of lab/studies/dust-impacts. The destination is the Kuiper anchorage at 45 AU heliocentric (ASSUMPTION of
vertex-2-6 t02_environment CANON_DEST_AU; canon position OPEN, 24_ROUTE_EVENTS), ignition at 1 AU (same source). Constant exhaust
velocity, Newtonian rocket equation (at 0.033 c the relativistic correction is 5e-4, below every other uncertainty); the Sun's gravity
is ignored on the powered legs (escape speed at 30 AU is 7.7 km/s against cruise speeds of 4,800 to 9,900 km/s) and kept on the
ballistic return. Standard library only. CANDIDATE, not canon.
"""
import importlib.util, json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
G0, C, AU, DAY, YEAR = 9.80665, 299792458.0, 1.495978707e11, 86400.0, 365.25 * 86400.0
GM_SUN = 1.32712440018e20


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


fid = _load('first_ignition_d', 'lab/studies/first-ignition-d/model.py')
dust = _load('dust_impacts', 'lab/studies/dust-impacts/model.py')
D, K = fid.D, fid.K
DEST_AU, R0_AU = 45.0, 1.0
LIMITS = json.loads((ROOT / 'lab/studies/sustained-burn/results/sustained.json').read_text())['limits']
CUT_DAYS = (7.55, 9.0, 10.0, 11.0, 11.4)


def leg(m, v, x, k, sign, dt=600.0, until_s=None, stop_v=None):
    """A powered leg at k times the design jet power, thrust along sign (+1 outward, -1 inward), from mass m (kg), speed v and
    position x (m, outward positive). Ends at time until_s, when the speed reaches stop_v (in the thrust direction's sense) or the
    tank is empty. Returns the end state and the load history."""
    ve, m_dry = D['ve_m_s'], D['dry_t'] * 1e3
    F = 2 * k * D['jet_W'] / ve; mdot = F / ve; t, g = 0.0, []
    while m > m_dry + 1e-6:
        g.append(F / m / G0)
        if until_s is not None and t >= until_s - 1e-9:
            break
        step = min(dt, (m - m_dry) / mdot, (until_s - t) if until_s is not None else dt)
        dv = ve * math.log(m / (m - mdot * step))
        if stop_v is not None and sign * (stop_v - v) < dv:          # the last step reaches the target speed exactly
            need = sign * (stop_v - v); m1 = m / math.exp(need / ve); step = (m - m1) / mdot; dv = need
        v1 = v + sign * dv; x += (v + v1) / 2 * step; v = v1; m -= mdot * step; t += step
        if stop_v is not None and abs(v - stop_v) < 1e-6:
            break
    g.append(F / max(m, m_dry) / G0)
    return {'m': m, 'v': v, 'x': x, 't': t, 'g_start': g[0], 'g_end': g[-1], 'g_peak': max(g)}


def dv_left(m):
    return D['ve_m_s'] * math.log(m / (D['dry_t'] * 1e3))


def braking_from(m, v, x, k):
    return leg(m, v, x, k, -1 if v > 0 else 1, stop_v=0.0)


def ballistic_home(r_au, v_in):
    """Radial fall home from r_au with an inward speed v_in (m/s) under the Sun's gravity: years to 1 AU and the speed there."""
    r, v, t, dt = r_au * AU, -v_in, 0.0, 3600.0 * 6
    while r > AU and t < 500 * YEAR:
        a = -GM_SUN / r ** 2; v += a * dt; r += v * dt; t += dt
    return {'years': t / YEAR if r <= AU else None, 'arrival_km_s': -v / 1e3 if r <= AU else None}


def reference():
    """The 0.016 c reference mission: four rated-power burns (out, brake at the anchorage, home, brake at home), coasts between."""
    m0 = D['departure_t'] * 1e3; x0 = R0_AU * AU; vc = 0.016 * C
    out = leg(m0, 0.0, x0, 1.0, +1, stop_v=vc)
    brk = braking_from(out['m'], vc, 0.0, 1.0)                          # its length, to place the turn
    coast_out = (DEST_AU * AU - (-brk['x'] if brk['x'] < 0 else brk['x'])) - out['x']
    brk_len = abs(brk['x'])
    coast_out = DEST_AU * AU - brk_len - out['x']
    home = leg(brk['m'], 0.0, DEST_AU * AU, 1.0, -1, stop_v=-vc)
    brk_home = braking_from(home['m'], -vc, 0.0, 1.0)
    coast_home = (home['x'] - abs(brk_home['x'])) - R0_AU * AU
    legs = [
        ('accelerate out', out['t'], out['g_start'], out['g_end'], (out['x'] - x0) / AU),
        ('coast out', coast_out / vc, 0, 0, coast_out / AU),
        ('brake at the anchorage', brk['t'], brk['g_start'], brk['g_end'], brk_len / AU),
        ('accelerate home', home['t'], home['g_start'], home['g_end'], (DEST_AU * AU - home['x']) / AU),
        ('coast home', coast_home / vc, 0, 0, coast_home / AU),
        ('brake at home', brk_home['t'], brk_home['g_start'], brk_home['g_end'], abs(brk_home['x']) / AU)]
    return {'legs': [{'leg': n, 'days': t / DAY, 'g': [a, b], 'AU': d} for n, t, a, b, d in legs],
            'travel_days_each_way': (out['t'] + coast_out / vc + brk['t']) / DAY,
            'propellant_t': {'departure': (m0 - D['dry_t'] * 1e3) / 1e3, 'at_anchorage': brk['m'] / 1e3 - D['dry_t'],
                             'home': brk_home['m'] / 1e3 - D['dry_t']},
            'reserve_dv_c': dv_left(brk_home['m']) / C, 'g_max': max(l[3] for l in legs), 'speed_c': 0.016}


def runaway(cut_day, after='rated'):
    """The Concept D runaway (all four lattices held at saturation, K x design power) outbound until cut_day. Then either the engines
    are cut and the ship brakes at rated power once the crew has the drive back ('rated'), or the crew turns the ship with the drive
    still saturated and the runaway itself brakes it ('turn', the told turn). The ship coasts on and brakes into the anchorage when its
    stopping distance allows, and otherwise brakes at once and stops beyond it. The way home spends what is left: half to start, half
    to stop at 1 AU (burns of about a day, and the Sun's pull, are left out of the trip time)."""
    m0 = D['departure_t'] * 1e3; x0 = R0_AU * AU
    run = leg(m0, 0.0, x0, K, +1, until_s=cut_day * DAY)
    kb = 1.0 if after == 'rated' else K
    can_stop = dv_left(run['m']) >= run['v']
    trial = braking_from(run['m'], run['v'], 0.0, kb); brake_len = abs(trial['x'])
    coast = max(0.0, DEST_AU * AU - run['x'] - brake_len) if after == 'rated' else 0.0
    brk = braking_from(run['m'], run['v'], run['x'] + coast, kb)
    stop_au = brk['x'] / AU
    left = brk['m'] / 1e3 - D['dry_t']; dvl = dv_left(brk['m'])
    home = {'dv_left_km_s': dvl / 1e3}
    if can_stop:
        vh = dvl / 2
        home['cruise_km_s'] = vh / 1e3
        home['days'] = (stop_au - R0_AU) * AU / vh / DAY if vh > 0 else None
        home['back_to_anchorage_days'] = (stop_au - DEST_AU) * AU / vh / DAY if stop_au > DEST_AU + 0.01 and vh > 0 else 0.0
        home['ballistic_from_rest'] = ballistic_home(stop_au, 0.0)
        need = D['dry_t'] * (math.exp(2 * 0.016 * C / D['ve_m_s']) - 1)          # accelerate to 0.016 c and brake at home
        home['resupply_for_0016c_return_t'] = max(0.0, need - left)
    arrive = cut_day * DAY + coast / run['v'] + brk['t']
    return {'cut_day': cut_day, 'after': after, 'v_cut_c': run['v'] / C, 'x_cut_AU': run['x'] / AU, 'g_run': [run['g_start'], run['g_end']],
            'propellant_at_cut_t': run['m'] / 1e3 - D['dry_t'], 'can_stop': can_stop, 'coast_days': coast / run['v'] / DAY,
            'brake_days': brk['t'] / DAY, 'brake_g': [brk['g_start'], brk['g_peak']], 'brake_AU': brake_len / AU,
            'stop_AU': stop_au if can_stop else None, 'overshoot_AU': max(0.0, stop_au - DEST_AU) if can_stop else None,
            'propellant_left_t': left if can_stop else 0.0, 'stopped_day': arrive / DAY, 'home': home}


def latest_stop_day():
    lo, hi = 7.0, 15.0
    for _ in range(40):
        mid = (lo + hi) / 2; r = leg(D['departure_t'] * 1e3, 0, 0, K, +1, until_s=mid * DAY)
        lo, hi = (mid, hi) if dv_left(r['m']) >= r['v'] else (lo, mid)
    return lo


def crew(g_series):
    """Which bodies hold a load (the steady-load limits of the working week; a rising load is harsher, so these are upper bounds)."""
    gm = max(g_series)
    return {body: {'sustainable': gm <= L['sustainable'], 'operational': gm <= L['operational'], 'passenger': gm <= L['passenger']}
            for body, L in LIMITS.items() if body in ('natural', 'stack')}


def dust_exposure(v_c):
    """Brow stack: the largest grain it stops at speed v, and the Kuiper-belt grains above that mass met per square metre per AU at
    40 AU (NOMINAL), against the reference cruise."""
    mstop = dust.largest_stopped(v_c * C)
    cs = dust.P.E.CASE['NOMINAL']
    n = dust.P.E.kb_N(mstop, 40.0, cs) + dust.P.E.isd_N(mstop, 40.0, cs)
    return {'v_c': v_c, 'largest_stopped_kg': mstop, 'grain_energy_vs_reference': (v_c / 0.016) ** 2, 'breaching_per_m2_per_AU_40AU': n * AU}


def result():
    ref = reference()
    rows = [runaway(d, 'rated') for d in CUT_DAYS] + [runaway(11.0, 'turn')]
    lsd = latest_stop_day()
    d11 = next(r for r in rows if r['cut_day'] == 11.0 and r['after'] == 'rated')
    t11 = next(r for r in rows if r['cut_day'] == 11.0 and r['after'] == 'turn')
    for r in rows:
        r['crew'] = crew(r['g_run'] + r['brake_g'])
    return {'study': 'first-ignition-d', 'part': 'mission consequences (owner 2026-12-05 18:44Z)', 'status': 'CANDIDATE, not canon',
            'assumptions': {'destination_AU': DEST_AU, 'destination_source': 'ASSUMPTION (vertex-2-6 CANON_DEST_AU: Kuiper anchorage 30-50 AU; canon position OPEN, 24_ROUTE_EVENTS)',
                            'ignition_AU': R0_AU, 'stay_at_anchorage': 'not modelled (the 6-year mission is narrative, owner 2026-11-27)',
                            'physics': 'constant ve, Newtonian rocket equation; Sun gravity only on the ballistic return'},
            'reference': ref, 'runaway': rows, 'latest_cut_that_stops_day': lsd,
            'dust': [dust_exposure(0.016), dust_exposure(d11['v_cut_c'])],
            'headline': {'reference_each_way_days': ref['travel_days_each_way'], 'day11_stop_AU': d11['stop_AU'], 'day11_overshoot_AU': d11['overshoot_AU'],
                         'day11_left_t': d11['propellant_left_t'], 'day11_turn_brake_g_peak': t11['brake_g'][1]}}


def report(r):
    ref = r['reference']; out = ['Reference 0.016 c mission (rated power, anchorage at 45 AU):']
    for l in ref['legs']:
        out.append(f"  {l['leg']:24s} {l['days']:7.2f} d  {l['AU']:6.2f} AU  {l['g'][0]:.2f}-{l['g'][1]:.2f} G")
    out.append(f"  each way {ref['travel_days_each_way']:.1f} d; propellant {ref['propellant_t']}; reserve dv {ref['reserve_dv_c']:.4f} c")
    out.append('Runaway:')
    for x in r['runaway']:
        h = x['home']
        out.append(f"  cut d{x['cut_day']:5.2f} {x['after']:5s} v {x['v_cut_c']:.4f} c at {x['x_cut_AU']:5.1f} AU run {x['g_run'][0]:.2f}-{x['g_run'][1]:.2f} G | "
                   f"coast {x['coast_days']:.1f} d brake {x['brake_days']:5.2f} d {x['brake_g'][0]:.2f}-{x['brake_g'][1]:.2f} G -> stop {x['stop_AU']:.1f} AU day {x['stopped_day']:.1f}, "
                   f"left {x['propellant_left_t']:.0f} t, home at {h['cruise_km_s']:.0f} km/s in {h['days']:.0f} d (back to anchorage {h['back_to_anchorage_days']:.0f} d), "
                   f"resupply {h['resupply_for_0016c_return_t']:.0f} t | crew {x['crew']}")
    out.append(f"latest cut that stops: day {r['latest_cut_that_stops_day']:.2f}; from rest at 45 AU the Sun's pull alone brings the ship home in "
               f"{ballistic_home(DEST_AU, 0.0)['years']:.0f} years")
    out.append(f"dust {r['dust']}")
    return '\n'.join(out)


if __name__ == '__main__':
    r = result(); (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'mission_consequences.json').write_text(json.dumps(r, indent=1) + '\n')
    print(report(r))
