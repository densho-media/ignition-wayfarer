"""XA-1 (GitHub #14): First Ignition on Concept D, mission consequences of three endings, for the author's decision. Not canon.

Compares, on one plant and one bookkeeping:
  REF   the 0.016 c reference mission: the planned Concept D departure burn and four 0.016 c burns (out, brake, back, brake);
  CUT   the runaway (S2, all four lattices held at saturation) stopped by the crew at the canon 7.548 days;
  RUN11 the runaway left uncontrolled toward day 11, then stopped.
For each: peak speed, acceleration history, structure (Fortress-F sustained case), crew (sustained-burn body model), heat, reaction mass
left, braking, return and total journey time, with the margins under three propellant floors and a sweep of the uncertain inputs.
The canon kinematics (S&E 20_FIRST_IGNITION, linear 0 to 1.5 g, 7.548 d, 0.016 c, 6.97 AU) are checked against the plant too.

Classes: CANON (S&E BASELINE / LOCKED values in data/wayfarer_3d.toml), IMPORTED (FDA Phase V adopted fictional design, Phase VI
candidate), THEORY (rocket equation at fixed exhaust velocity, Newtonian kinematics; gamma at 0.033 c is 1.0005), ESTIMATE (choices
named in ASSUME). Reuses lab/studies/first-ignition-d/model.py (plant, saturation, heat) and lab/studies/sustained-burn (crew).

    python3 lab/studies/first-ignition-d/mission.py
"""
import hashlib, importlib.util, json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
G0, C, AU, DAY, YEAR = 9.80665, 299792458.0, 1.495978707e11, 86400.0, 365.25 * 86400.0


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


m = _load('first_ignition_d', 'lab/studies/first-ignition-d/model.py')
fi, week = m.fi, m.fi.week
m.use_d()
K = m.K                                     # (150/132)^4: each lattice held at saturation (FDA)

# CANON, data/wayfarer_3d.toml (S&E Model): mission.target_speed 0.016 c LOCKED, mission.duration 6.0 yr LOCKED (narrative, owner
# 2026-11-27), mission.first_ignition linear 0 to 1.5 g BASELINE, mission.first_ignition_result 7.5482279 d and 6.970320784 AU DERIVED.
CANON = {'v_c': 0.016, 'duration_yr': 6.0, 'fi_g_peak': 1.5, 'fi_days': 7.5482279, 'fi_AU': 6.970320784,
         'source': 'S&E Model 20_FIRST_IGNITION C13/C16 and 02_SHIP_INPUTS via data/wayfarer_3d.toml [mission.*]'}

# IMPORTED plants. Phase V is the one first_ignition_d.py uses (adopted fictional design); end_t is FDA's burnout mass for the same
# configuration (fictional_stretch_mat2|recovered|0.5g: dry plus 207 t unusable residual), with which FDA's reference four-burn closes
# at 0.016011 c with no reserve. Phase VI is the production-integration candidate (not accepted, awaiting the owner).
PLANTS = {
    'V': {'label': 'FDA Phase V adopted (Concept D, 0.5 g design)', 'departure_t': m.D['departure_t'], 'model_dry_t': m.D['dry_t'],
          'burnout_t': 8240.244289928112, 'reserve_t': 125.55255659494946, 'jet_W': m.D['jet_W'], 've': m.D['ve_m_s'],
          'source': 'claude/cloud/fiji-drive-architecture a262613, phase5/results/fda5.json ships["fictional_stretch_mat2|recovered|0.5g"], missions_fictional'},
    'VI': {'label': 'FDA Phase VI candidate FICTIONAL_PRODUCTION (0.25 g design; not accepted)', 'departure_t': 18810.819149581504,
           'model_dry_t': 8269.483768383507, 'burnout_t': 8476.464183719563, 'reserve_t': 251.64921026130475, 'jet_W': 544.7184217576755e12,
           've': m.D['ve_m_s'], 'source': 'claude/cloud/fda-production-integration 5ec0568, data/architecture/fiji_crown.json WF-DFC 1.0.0'},
}
ASSUME = {
    'floor': 'the operational propellant floor is FDA burnout (dry plus 207 t residual) plus the emergency-minute reserve, held on every crewed '
             'leg (FDA rule); the bare dry mass first_ignition_d.py used is shown as the optimistic bound',
    'after_cut': 'after the cut the protection reference is repaired; braking and the return fly at design power, all four engines',
    'stay': 'no stay at the destination (OPEN); destination distance not canon: 45 AU is the Kuiper anchorage the Vertex 2.6 dust model and the '
            'unmerged day-11 study (claude/project-thread-492erk bba94e7) used (ASSUMPTION, 24_ROUTE_EVENTS position OPEN); the reference '
            'destination is the one at which the reference mission takes the LOCKED 6.0 years; other distances are swept. A ship that cannot '
            'stop by the destination brakes at once and stops beyond it',
    'return_cap': 'the return cruise is capped at the LOCKED 0.016 c',
    'crew_after_cut': 'after the cut the load is zero (coast, ring locked); the body model has no microgravity deconditioning',
    'class': 'ESTIMATE',
}


def fly(p, power, m0=None, v0=0.0, t_end=None, v_stop=None, floor_t=None, brake=False, dt=600.0):
    """Integrate a burn at power(t) times the design jet power and fixed exhaust velocity (F = 2P/ve, mdot = F/ve). Accelerates (or
    decelerates when brake) until t_end, the speed v_stop (or 0 when braking) or the floor. Returns rows and the end state."""
    ve = p['ve']; mm = (m0 or p['departure_t']) * 1e3; floor = (floor_t or p['model_dry_t']) * 1e3
    t = x = 0.0; v = v0; rows = []; target = 0.0 if brake else v_stop
    while True:
        P = power(t) * p['jet_W']; F = 2 * P / ve; mdot = F / ve
        rows.append((t, F / mm / G0, v / C, x / AU, mm / 1e3))
        if mm <= floor + 1e-6 or (t_end is not None and t >= t_end - 1e-9) or F <= 0:
            break
        step = min(dt, (mm - floor) / mdot)
        if t_end is not None:
            step = min(step, t_end - t)
        dv = ve * math.log(mm / (mm - mdot * step))
        if target is not None and (v - dv <= target if brake else v + dv >= target):      # land exactly on the target speed
            need = abs(v - target); step = mm * (1 - math.exp(-need / ve)) / mdot; dv = need
        v1 = v - dv if brake else v + dv
        x += 0.5 * (v + v1) * step; v = v1; mm -= mdot * step; t += step
        if target is not None and abs(v - target) < 1e-6:
            rows.append((t, F / mm / G0, v / C, x / AU, mm / 1e3)); break
    return {'t_d': t / DAY, 'v_c': v / C, 'x_AU': x / AU, 'm_t': mm / 1e3, 'g_start': rows[0][1], 'g_peak': max(r[1] for r in rows),
            'rows': rows}


def dv_c(p, m_from, floor_t):
    return max(0.0, p['ve'] * math.log(m_from / floor_t) / C)


def floors(p):
    return {'dry (optimistic)': p['model_dry_t'], 'burnout': p['burnout_t'], 'burnout + reserve (operational)': p['burnout_t'] + p['reserve_t']}


def journey(p, first, floor_t, L_AU, v_out_cap=None):
    """Outbound burn `first` (its end state), coast, brake to rest at L, return out and back at the speed the rest allows. Days."""
    v1, m1 = first['v_c'], first['m_t']
    left = dv_c(p, m1, floor_t)
    if left + 1e-12 < v1:
        return {'can_stop': False, 'dv_left_c': left, 'shortfall_c': v1 - left, 'note': 'cannot stop: %.1f km/s short of rest' % ((v1 - left) * C / 1e3)}
    br = fly(p, lambda t: 1.0, m0=m1, v0=v1 * C, brake=True, floor_t=floor_t)
    v_r = min(CANON['v_c'], (left - v1) / 2)
    out = {'can_stop': True, 'dv_left_c': left, 'dv_after_stop_c': left - v1, 'return_v_c': v_r,
           'brake_days': br['t_d'], 'propellant_after_stop_t': br['m_t'] - floor_t}
    coast1 = (L_AU - first['x_AU'] - br['x_AU']) * AU / (v1 * C) / DAY
    out['stops_at_AU'] = max(L_AU, first['x_AU'] + br['x_AU'])      # braking at once when the destination is inside the stopping distance
    out['overshoot_AU'] = out['stops_at_AU'] - L_AU
    out['outbound_days'] = first['t_d'] + max(0.0, coast1) + br['t_d']
    if v_r < 1e-5:
        out.update(return_days=None, total_years=None, note='no return: the tank is spent stopping'); return out
    acc = fly(p, lambda t: 1.0, m0=br['m_t'], v_stop=v_r * C, floor_t=floor_t)
    dec = fly(p, lambda t: 1.0, m0=acc['m_t'], v0=v_r * C, brake=True, floor_t=floor_t)
    coast2 = (out['stops_at_AU'] - acc['x_AU'] - dec['x_AU']) * AU / (v_r * C) / DAY
    out['return_days'] = acc['t_d'] + max(0.0, coast2) + dec['t_d']
    out['total_years'] = (out['outbound_days'] + out['return_days']) / 365.25; out['total_days'] = out['outbound_days'] + out['return_days']
    out['propellant_at_home_t'] = dec['m_t'] - floor_t
    return out


def reference_destination(p, floor_t):
    """The distance at which the reference mission (planned burn, four legs) takes the LOCKED 6.0 years."""
    first = fly(p, lambda t: 1.0, v_stop=CANON['v_c'] * C)
    lo, hi = 100.0, 50000.0
    for _ in range(60):
        mid = (lo + hi) / 2; j = journey(p, first, floor_t, mid)
        lo, hi = (mid, hi) if (j.get('total_years') or 0) < CANON['duration_yr'] else (lo, mid)
    return lo


def latest_cut(p, k, floor_t, need_extra_c=0.0):
    """The latest day the runaway can be stopped so that the ship can still stop (and, with need_extra_c, still have that much delta-v)."""
    run = fly(p, lambda t: k, dt=300.0)
    best = None
    for t, g, v, x, mt in run['rows']:
        if dv_c(p, mt, floor_t) >= v + need_extra_c:
            best = (t / DAY, v, g)
    return None if best is None else {'day': best[0], 'v_c': best[1], 'g': best[2]}


def structure(g_peak, rows, t_cut_d):
    q = json.loads(m.QUAL.read_text()); lc1 = next(x for x in q['margins'] if x['case'] == 'LC1')
    hours = lambda lim: sum(600.0 for r in rows if r[1] > lim and r[0] <= t_cut_d * DAY) / 3600
    return {'g_peak': g_peak, 'lc1_use': g_peak / 1.5, 'ms_on_sustained_allowable': (1 + lc1['MS_proof']) * 1.5 / g_peak - 1,
            'hours_above_1g': hours(1.0), 'hours_above_1_5g': hours(1.5), 'wsi_1_1_multiple': g_peak / 0.19,
            'basis': 'Fortress-F LC1 (1.5 G for days, creep/fatigue allowable 0.55 of strength, MS proof %.2f; ESTIMATE factors, full FE open XR-1)' % lc1['MS_proof']}


def thermal(k, hours):
    h = fi.heat(k)
    return {'k': k, 'T_needed_K': h['T_needed_K'], 'ceiling_K': fi.FDA['hot_T_ceiling_K'], 'over_capacity': h['over_capacity'],
            'area_loss_to_ceiling': h['area_loss_to_ceiling'], 'hours': hours, 'heat_PJ': h['q_GW'] * 1e9 * hours * 3600 / 1e15,
            'within_ceiling': h['T_needed_K'] <= fi.FDA['hot_T_ceiling_K']}


def crew(rows, t_cut_d):
    def g_of(t):
        if t > t_cut_d * DAY:
            return 0.0
        for i in range(1, len(rows)):
            if rows[i][0] >= t:
                t0, a0 = rows[i - 1][0], rows[i - 1][1]; t1, a1 = rows[i][0], rows[i][1]
                return a0 + (a1 - a0) * (t - t0) / max(t1 - t0, 1e-9)
        return rows[-1][1]
    out = {}
    for body in ('natural', 'stack'):
        r = week.run(body, g_of, days=math.ceil(t_cut_d - 1e-9), dt=60.0)
        out[body] = {k: r[k] for k in ('verdict', 'why', 'lost_consciousness', 'strain_growth_per_day', 'harm_h', 'projected_end_day')}
        out[body]['days_operational'] = sum(1 for d in r['rows'] if d['operational'])
        out[body]['days'] = len(r['rows'])
    return out


def canon_kinematics(p):
    """The S&E ramp (0 to 1.5 g linear to 0.016 c) flown on the plant: what jet power it needs at its end, and the heat."""
    T = CANON['fi_days'] * DAY; a1 = CANON['fi_g_peak'] * G0
    v = 0.5 * a1 * T; x = a1 * T * T / 6
    m_end = p['departure_t'] * math.exp(-v / p['ve'])
    P_end = m_end * 1e3 * a1 * p['ve'] / 2
    k_need = P_end / p['jet_W']
    return {'v_c': v / C, 'x_AU': x / AU, 'days': T / DAY, 'g_end': CANON['fi_g_peak'], 'm_end_t': m_end, 'jet_TW_needed_at_end': P_end / 1e12,
            'k_needed_at_end': k_need, 'k_saturation': K, 'reachable_under_saturation': k_need <= K, 'heat_at_end': fi.heat(k_need),
            'note': 'a power-held runaway at fixed exhaust velocity rises in acceleration only as the tank empties (a few per cent per day); a linear '
                    'ramp from 0 needs the power itself to ramp from 0 to %.2fx design' % k_need}


def slim_rows(rows, every=24):
    return [[round(t / DAY, 3), round(g, 4), round(v, 6), round(x, 3), round(mt, 1)] for t, g, v, x, mt in rows[::every]] + \
           [[round(rows[-1][0] / DAY, 3), round(rows[-1][1], 4), round(rows[-1][2], 6), round(rows[-1][3], 3), round(rows[-1][4], 1)]]


def cases(p, k=K, cut_days=CANON['fi_days'], run_days=11.0, with_crew=True):
    ref = fly(p, lambda t: 1.0, v_stop=CANON['v_c'] * C)
    cut = fly(p, lambda t: k, t_end=cut_days * DAY)
    r11 = fly(p, lambda t: k, t_end=run_days * DAY)
    out = {}
    for cid, name, b, kk in (('REF', 'Reference: planned departure burn to 0.016 c', ref, 1.0),
                             ('CUT', 'Runaway stopped at the canon %.2f days' % cut_days, cut, k),
                             ('RUN11', 'Runaway uncontrolled to day %.0f' % run_days, r11, k)):
        e = {'id': cid, 'name': name, 'k': kk, 'burn_days': b['t_d'], 'v_peak_c': b['v_c'], 'burn_AU': b['x_AU'],
             'g_start': b['g_start'], 'g_end': b['g_peak'], 'm_after_t': b['m_t'],
             'g_by_day': [round(next(r[1] for r in b['rows'] if r[0] >= min(d * DAY, b['rows'][-1][0]) - 1e-6), 3) for d in range(0, math.ceil(b['t_d']) + 1)],
             'propellant_left_t': {f: b['m_t'] - fl for f, fl in floors(p).items()},
             'stop_and_return': {f: {kk2: vv for kk2, vv in journey(p, b, fl, 1000.0).items() if kk2 in ('can_stop', 'dv_left_c', 'dv_after_stop_c', 'return_v_c', 'shortfall_c', 'brake_days', 'propellant_after_stop_t')}
                                 for f, fl in floors(p).items()}}
        if with_crew:
            e['structure'] = structure(b['g_peak'], b['rows'], b['t_d'])
            e['thermal'] = thermal(kk, b['t_d'] * 24)
            e['crew'] = crew(b['rows'], b['t_d'])
            e['rows'] = slim_rows(b['rows'])
        e['_burn'] = b
        out[cid] = e
    return out


def journeys(p, cs):
    op = floors(p)['burnout + reserve (operational)']
    L_ref = reference_destination(p, floors(p)['burnout'])
    out = {'reference_destination_AU': L_ref, 'reference_destination_ly': L_ref * AU / 9.4607304725808e15, 'by_destination': []}
    for L in (45.0, 100.0, 1000.0, L_ref):
        row = {'L_AU': L}
        for cid, e in cs.items():
            row[cid] = {f: journey(p, e['_burn'], fl, L) for f, fl in (('burnout', floors(p)['burnout']), ('operational', op))}
        out['by_destination'].append(row)
    return out


def sweep():
    """The uncertain inputs one at a time and together: saturation (1.38x the FX-E4 consistent case to 1.67x), the floor, the plant."""
    rows = []
    for pid, p in PLANTS.items():
        for k in (1.38, K):
            for f, fl in floors(p).items():
                cut = fly(p, lambda t, k=k: k, t_end=CANON['fi_days'] * DAY); r11 = fly(p, lambda t, k=k: k, t_end=11.0 * DAY)
                jc, jr = journey(p, cut, fl, 1000.0), journey(p, r11, fl, 1000.0)
                ls = latest_cut(p, k, fl); lr = latest_cut(p, k, fl, need_extra_c=2 * CANON['v_c'])
                rows.append({'plant': pid, 'k': round(k, 3), 'floor': f,
                             'cut_v_c': cut['v_c'], 'cut_g_end': cut['g_peak'], 'cut_can_stop': jc['can_stop'], 'cut_return_v_c': jc.get('return_v_c'),
                             'run11_v_c': r11['v_c'], 'run11_g_end': r11['g_peak'], 'run11_can_stop': jr['can_stop'], 'run11_return_v_c': jr.get('return_v_c'),
                             'run11_shortfall_c': jr.get('shortfall_c'),
                             'latest_stop_day': ls and ls['day'], 'latest_stop_v_c': ls and ls['v_c'],
                             'latest_full_return_day': lr and lr['day'], 'days_to_0016c': next((r[0] / DAY for r in fly(p, lambda t, k=k: k, v_stop=0.016 * C)['rows'][-1:]), None)})
    return rows


def result():
    p = PLANTS['V']
    cs = cases(p)
    js = journeys(p, cs)
    ref_floor = {f: journey(p, cs['REF']['_burn'], fl, js['reference_destination_AU']) for f, fl in floors(p).items()}
    for e in cs.values():
        e.pop('_burn')
    fl = floors(p)
    deadlines = {f: {'stop': latest_cut(p, K, x), 'stop_and_return_at_0016c': latest_cut(p, K, x, need_extra_c=2 * CANON['v_c']),
                     'stop_and_any_return_0008c': latest_cut(p, K, x, need_extra_c=2 * 0.008)} for f, x in fl.items()}
    # the ladder: the trip to the reference destination when the runaway is cut on each deadline day (operational floor)
    op = fl['burnout + reserve (operational)']; ladder = []
    for d in (6.0, CANON['fi_days'], 8.0, 9.0, 10.0, 10.9):
        b = fly(p, lambda t: K, t_end=d * DAY); j = journey(p, b, op, js['reference_destination_AU'])
        ladder.append({'cut_day': d, 'v_c': b['v_c'], 'g_end': b['g_peak'], 'return_v_c': j.get('return_v_c'), 'total_years': j.get('total_years'),
                       'can_stop': j['can_stop']})
    return {'study': 'first-ignition-d', 'task': 'XA-1 (GitHub #14)', 'status': 'DECISION PACKET for the author; CANDIDATE, not canon',
            'canon': CANON, 'plants': PLANTS, 'assume': ASSUME, 'k_saturation': K, 'floors_t': fl,
            'canon_kinematics': canon_kinematics(p), 'cases': cs, 'reference_four_burn': ref_floor, 'journeys': js,
            'deadlines': deadlines, 'ladder': ladder, 'sweep': sweep(), 'inputs_hash': inputs_hash()}


def inputs_hash():
    h = hashlib.sha256(); h.update(Path(__file__).read_bytes()); h.update(m.inputs_hash().encode())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    r = result(); (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'mission.json').write_text(json.dumps(r, indent=1, default=float) + '\n')
    ck = r['canon_kinematics']
    print('canon ramp: %.4f c, %.2f AU, needs %.2fx design at the end (saturation %.2fx), T %.0f K' % (ck['v_c'], ck['x_AU'], ck['k_needed_at_end'], K, ck['heat_at_end']['T_needed_K']))
    for cid, e in r['cases'].items():
        print(f"{cid:6s} {e['burn_days']:6.2f} d {e['g_start']:.2f}->{e['g_end']:.2f} G v {e['v_peak_c']:.4f} c {e['burn_AU']:6.1f} AU | "
              f"struct MS {e['structure']['ms_on_sustained_allowable']:.2f} | T {e['thermal']['T_needed_K']:.0f} K | natural {e['crew']['natural']['verdict']} stack {e['crew']['stack']['verdict']}")
        for f, s in e['stop_and_return'].items():
            print('   ', f, {k: (round(v, 5) if isinstance(v, float) else v) for k, v in s.items()})
    print('reference destination %.0f AU (%.4f ly)' % (r['journeys']['reference_destination_AU'], r['journeys']['reference_destination_ly']))
    for row in r['journeys']['by_destination']:
        print(' L %.0f AU' % row['L_AU'], {cid: {f: ((round(j['total_days'], 1), round(j['overshoot_AU'], 1), round(j['return_v_c'], 4)) if j.get('total_years') else j.get('note')) for f, j in v.items()} for cid, v in row.items() if cid != 'L_AU'})
    print(json.dumps(r['deadlines'], indent=1, default=float))
    for x in r['ladder']:
        print(x)
    for s in r['sweep']:
        print(s)
