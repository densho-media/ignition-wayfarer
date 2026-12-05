"""Project FORTRESS, FX-E4: First Ignition, Science Baseline and Fiction Delta, and a preferred integrated candidate.

The contradiction (fortress-flight first_ignition): canon has the drive run away and the ship accelerate outward for days, but the
only runaway that gives high G, a collapsing exhaust velocity at constant power (a flow runaway), spends the whole tank in hours,
and a power runaway at fixed exhaust velocity is a heat event long before it is a high-G event. This study tests each candidate
mechanism against the whole chain (lattice, power, exhaust velocity, propellant, thrust, heat, structure, duration, reaction mass,
crew, shutdown, braking and return) on the Fiji Drive ship of FDA Phase III and names the preferred one.

Drive inputs are the FDA Phase III CP1 working values (branch claude/cloud/fiji-drive-architecture f02bb7a, phase3/results/fda3.json),
IMPORTED here as constants because lab studies read no work/ folder; they are working values, not owner-selected. The crew side runs
lab/studies/sustained-burn (the working week) and lab/studies/human-acceleration (hold). Standard library only.
"""
import hashlib, importlib.util, json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
G0, C = 9.80665, 299792458.0


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


week = _load('sustained_burn', 'lab/studies/sustained-burn/model.py')
hum = week.hum

# FDA Phase III CP1 (f02bb7a) working values: the 0.5 g Fiji Drive ship on the WSI-1.1 farm. IMPORTED, not owner-selected.
FDA = {
    'source': 'FDA Phase III CP1, claude/cloud/fiji-drive-architecture f02bb7a, phase3/results/fda3.json (working values, 2026-12-05)',
    'departure_t': 19684.12, 'dry_t': 9142.78, 'propellant_t': 10541.34, 'reserve_t': 839.23,
    'jet_W': 926.626e12, 've_m_s': 19201.172e3, 'thrust_N': 96.518e6,
    'absorbed_W': 46.331e9, 'other_hot_W': 3.074e9, 'hot_capacity_W': 54.346e9, 'hot_T_K': 2546.3, 'hot_T_ceiling_K': 3000.0,
    'field_rise': 'lattice field rises with temperature to saturation: 132 T at 1,000 K, 150 T at 1,100 K',
    'k_self_max': (150.0 / 132.0) ** 4,   # fusion ~ B^4 from 132 T (1,000 K) to the 150 T saturation: a stable held state at 1.67 times (FDA 10:52Z)
    'shutdown': {'burn_down_s': 0.10, 'ramp_s': 1.4, 'field_TJ': 1.6},
    'absorbed_share': 4e-5,           # absorbed heat is 4e-5 of fusion power, so it scales with jet power at fixed eta (FDA 10:52Z)
    'structure_case_g': 1.5,          # FDA: the sustained (cruise) structure case is 1.5 g (FD-S1 ordinary)
    'structure_emergency_g': 10.0,    # the braced Fortress-F core (831 t, fortress-wsi) is sized for the 10 g, 60 s emergency
    'mission_v_c': 0.016,
}
WSI = {'departure_t': 16355.9, 'thrust_N': 21.771e6, 'structure_g': 0.19}     # the released ship (fortress-wsi): structure sized for its own thrust
CANON = {'event': 'Y155 First Ignition (Tale of Wayfarer 13_FIRST_IGNITION, read 2026-12-04): self-reinforcing drive, acceleration outward, '
                  'thermal crisis (radiator cells isolated, area shrinks), control fight channel by channel, shutdown fails, the turn, '
                  'braking spends the return mass', 'numbers': 'none: canon sets no acceleration or duration for the event'}


def burn(k, ve_factor=1.0, stop_v_c=None, dt=600.0):
    """A runaway at k times the design jet power and ve_factor times the canon exhaust velocity, held until the tank (less nothing) is
    empty or the speed reaches stop_v_c. Constant power: F = 2 P / ve, mdot = F / ve. Returns the time line and the end state."""
    P, ve = k * FDA['jet_W'], ve_factor * FDA['ve_m_s']
    F = 2 * P / ve; mdot = F / ve
    m, v, t, rows = FDA['departure_t'] * 1e3, 0.0, 0.0, []
    m_end = FDA['dry_t'] * 1e3
    while m > m_end + 1e-6:
        a = F / m; rows.append((t, a / G0, v / C))
        if stop_v_c and v / C >= stop_v_c:
            break
        step = min(dt, (m - m_end) / mdot)
        v += ve * math.log(m / (m - mdot * step)); m -= mdot * step; t += step
    rows.append((t, F / m / G0, v / C))
    return {'k': k, 've_factor': ve_factor, 'thrust_MN': F / 1e6, 'flow_kg_s': mdot, 'g_start': rows[0][1], 'g_end': rows[-1][1],
            'duration_h': t / 3600, 'v_c': v / C, 'propellant_used_t': FDA['departure_t'] - m / 1e3, 'rows': rows}


def heat(k):
    """Heat the hot loop must reject at k times the jet power, and the radiator temperature that rejects it (sigma T^4 on the same area)."""
    q = k * FDA['absorbed_W'] + FDA['other_hot_W']
    T = FDA['hot_T_K'] * (q / FDA['hot_capacity_W']) ** 0.25
    # the second countdown: radiator cells that fail are isolated; the share of the area that may be lost before the rest reaches the ceiling
    area_min = q / (FDA['hot_capacity_W'] * (FDA['hot_T_ceiling_K'] / FDA['hot_T_K']) ** 4)
    return {'q_GW': q / 1e9, 'T_needed_K': T, 'over_capacity': q / FDA['hot_capacity_W'], 'area_loss_to_ceiling': max(0.0, 1.0 - area_min)}


def candidates():
    """Each mechanism through the whole chain. A candidate is consistent when the event lasts days, the structure and heat stay inside
    a named delta, and physics is not suspended."""
    out = []
    # A. the drive at its design (no runaway): the planned departure burn
    a = burn(1.0, stop_v_c=FDA['mission_v_c'])
    out.append({'id': 'A', 'name': 'Planned burn, no runaway', 'burn': a, 'heat': heat(1.0), 'verdict': 'REFERENCE', 'why': 'the departure burn as designed: no event'})
    # B. flow runaway: ve collapses at constant power (FD-S1 mixing uncontrolled) to give 3 to 10 G
    for g in (3.0, 6.0, 10.0):
        vf = 2 * FDA['jet_W'] / (g * G0 * FDA['departure_t'] * 1e3) / FDA['ve_m_s']
        b = burn(1.0, ve_factor=vf)
        out.append({'id': f'B{g:g}', 'name': f'Flow runaway to {g:g} G (exhaust velocity collapses)', 'burn': b, 'heat': heat(1.0),
                    'verdict': 'REJECTED', 'why': f'the whole tank is spent in {b["duration_h"]:.1f} h and the speed reached is {b["v_c"]:.4f} c: '
                    'an hour-scale event, not days of acceleration; it also exceeds the 1.5 g structure case'})
    # C. power runaway at fixed ve: the lattice field rises with temperature and fusion follows B^4, saturating at (150/132)^4 = 1.67 times
    for k in (1.38, FDA['k_self_max'], 2.0):     # saturation is a stable point: hotter, the field and the power fall; cooler, they rise
        c = burn(k); h = heat(k); stop = burn(k, stop_v_c=FDA['mission_v_c'])
        ok = k <= FDA['k_self_max'] + 1e-9 and h['T_needed_K'] <= FDA['hot_T_ceiling_K']
        out.append({'id': 'Csat' if abs(k - FDA['k_self_max']) < 1e-9 else f'C{k:g}', 'name': f'Power runaway, {k:.2f} times the jet power at canon exhaust velocity' + (' (lattice saturation)' if abs(k - FDA['k_self_max']) < 1e-9 else ''), 'burn': c, 'to_mission_v': stop, 'heat': h,
                    'verdict': 'PREFERRED' if abs(k - FDA['k_self_max']) < 1e-9 else ('CONSISTENT' if ok else 'REJECTED'),
                    'why': (f'days of acceleration ({stop["duration_h"] / 24:.1f} days to {FDA["mission_v_c"]} c, {c["duration_h"] / 24:.1f} days to an empty tank), '
                            f'{c["g_start"]:.2f} to {c["g_end"]:.2f} G; radiators must run at {h["T_needed_K"]:,.0f} K against {FDA["hot_T_K"]:,.0f} K design'
                            + ('' if ok else (f': beyond the {FDA["k_self_max"]:.2f}x saturation of the lattice, where the field falls and the power with it' if k > FDA['k_self_max'] else '')))})
    return out


def crew(profile_k=FDA['k_self_max'], days=15):
    """The crew under the preferred event: the working week with the load rising as the tank empties (sustained-burn run with g(t))."""
    b = burn(profile_k); rows = b['rows']
    def g_of(t):
        for i in range(1, len(rows)):
            if rows[i][0] >= t:
                t0, g0_, _ = rows[i - 1]; t1, g1, _ = rows[i]
                return g0_ + (g1 - g0_) * (t - t0) / max(t1 - t0, 1e-9)
        return rows[-1][1]
    out = {}
    for body in ('natural', 'stack', 'stack_heart_half'):
        r = week.run(body, g_of, days=days, dt=60.0)
        out[body] = {k: r[k] for k in ('verdict', 'why', 'lost_consciousness', 'strain_growth_per_day', 'harm_h')}
        out[body]['days_operational'] = sum(1 for d in r['rows'] if d['operational'])
        out[body]['g_by_day'] = [round(g_of(86400.0 * (d + 0.5)), 3) for d in range(days)]
    # the day the load crosses each body's limits (steady-load limits of the working week; a rising load is harsher, so these are upper bounds)
    L = json.loads((ROOT / 'lab/studies/sustained-burn/results/sustained.json').read_text())['limits']
    cross = {}
    for body in ('natural', 'stack'):
        for key in ('sustainable', 'operational', 'passenger'):
            lim = L[body][key]; tx = next((t for t, g, _ in rows if g >= lim), None)
            cross[f'{body}.{key}'] = {'limit_g': lim, 'day': None if tx is None else round(tx / 86400, 2)}
    return {'profile_k': profile_k, 'bodies': out, 'limit_crossing': cross}


def shutdown():
    """Why stopping is the fight: the stored field and the hot loop, against the time a crew can work at the event's load."""
    S = FDA['shutdown']; h = heat(FDA['k_self_max'])
    dump_W = S['field_TJ'] * 1e12 / S['ramp_s']
    return {'field_TJ': S['field_TJ'], 'dump_GW_if_in_ramp': dump_W / 1e9, 'burn_down_s': S['burn_down_s'], 'ramp_s': S['ramp_s'],
            'heat_excess_GW': (h['q_GW'] * 1e9 - FDA['hot_capacity_W']) / 1e9,
            'failure': 'common cause',
            'note': 'Cutting the fuel ends the burn in about 0.1 s whatever the field is doing, so a lost field dump alone does not hold the runaway. '
                    'It holds only if the fuel gating also fails open: the optical fuel gating and the field dump both sit in the overheated lattice district, '
                    'so the heating that drives the lattice to saturation disables both (a common-cause failure). The 1.6 TJ field is then a second hazard: '
                    'about 1,100 GW over 1.4 s if a dump is attempted on a hot path.'}


def structure(k=FDA['k_self_max']):
    b = burn(k)
    over = next((t for t, g, _ in b['rows'] if g > FDA['structure_case_g']), None)
    return {'g_peak': b['g_end'], 'sustained_case_g': FDA['structure_case_g'], 'sustained_use': b['g_end'] / FDA['structure_case_g'],
            'emergency_case_g': FDA['structure_emergency_g'], 'emergency_use': b['g_end'] / FDA['structure_emergency_g'],
            'day_above_sustained_case': None if over is None else round(over / 86400, 2), 'wsi_use_same_g': b['g_end'] / WSI['structure_g'],
            'note': 'Strength holds: the braced core is sized for 10 g for a minute. The sustained case (fatigue, creep and joint preload for days) is 1.5 g, '
                    'so from the day the load passes 1.5 g the event spends structural life that the design did not budget. The released WSI-1.1 '
                    'structure would be loaded about ten times over.'}


def braking(k=FDA['k_self_max'], cut_v_c=0.03):
    """Kuiper deadline and the turn: cut at cut_v_c, then what is left of the tank for braking."""
    b = burn(k, stop_v_c=cut_v_c); m = (FDA['departure_t'] - b['propellant_used_t']) * 1e3
    dv_left = FDA['ve_m_s'] * math.log(m / (FDA['dry_t'] * 1e3)) / C
    return {'cut_v_c': round(b['v_c'], 4), 'days_to_cut': b['duration_h'] / 24, 'propellant_left_t': m / 1e3 - FDA['dry_t'], 'dv_left_c': dv_left,
            'can_stop': dv_left >= b['v_c'], 'return_after_stop_c': max(0.0, dv_left - b['v_c'])}


def deadline(k=FDA['k_self_max']):
    """The Kuiper deadline: the latest cut that still lets the ship stop, and the latest that still leaves a return at the cut speed."""
    def cut(target):
        lo, hi = 0.001, 0.05
        for _ in range(40):
            mid = (lo + hi) / 2; b = braking(k, mid)
            lo, hi = (mid, hi) if b['dv_left_c'] >= target * b['cut_v_c'] else (lo, mid)
        return braking(k, lo)
    stop, home = cut(1.0), cut(2.0)
    lo, hi = 0.001, 0.05                      # the canon burn length, 7.55 days (human-acceleration TARGETS sustained_days), as a cut time
    for _ in range(40):
        mid = (lo + hi) / 2; lo, hi = (mid, hi) if braking(k, mid)['days_to_cut'] <= hum.TARGETS['sustained_days'] else (lo, mid)
    return {'latest_cut_to_stop': stop, 'latest_cut_to_stop_and_return_at_same_speed': home, 'cut_at_canon_days': braking(k, lo),
            'canon_days': hum.TARGETS['sustained_days']}


def result():
    cands = candidates()
    slim = lambda b: {k: (round(v, 5) if isinstance(v, float) else v) for k, v in b.items() if k != 'rows'} | {'rows': [[round(t / 3600, 2), round(g, 4), round(v, 6)] for t, g, v in b['rows'][::12]]}
    for c in cands:
        c['burn'] = slim(c['burn'])
        if 'to_mission_v' in c:
            c['to_mission_v'] = slim(c['to_mission_v'])
    return {'study': 'first-ignition', 'task': 'FX-E4', 'fda': FDA, 'wsi': WSI, 'canon': CANON, 'candidates': cands, 'crew': crew(),
            'shutdown': shutdown(), 'structure': structure(), 'braking': [braking(cut_v_c=v) for v in (0.016, 0.02, 0.03)], 'deadline': deadline(),
            'preferred': 'Csat', 'fda_review': 'FDA 10:52Z: held state at (150/132)^4 = 1.67x; absorbed heat proportional to power; failed shutdown is a common-cause failure of fuel gating and field dump in the hot lattice district; 2,821 K physical (FDA band up to 2,890 K); eta_mix 1.0 (no FD-S1 injection).', 'inputs_hash': inputs_hash()}


def inputs_hash():
    h = hashlib.sha256()
    for p in (Path(__file__), ROOT / 'lab/studies/sustained-burn/model.py', ROOT / 'lab/studies/sustained-burn/results/sustained.json'):
        h.update(p.read_bytes())
    h.update(hum.inputs_hash().encode())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    r = result(); (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'first_ignition.json').write_text(json.dumps(r, indent=1) + '\n')
    for c in r['candidates']:
        b = c['burn']; print(f"{c['id']:6s} {c['verdict']:10s} {b['g_start']:.2f}->{b['g_end']:.2f} G {b['duration_h']:8.1f} h v {b['v_c']:.4f} c  T {c['heat']['T_needed_K']:,.0f} K | {c['why']}")
    print(json.dumps(r['crew'], indent=1)); print(json.dumps(r['shutdown'], indent=1)); print(json.dumps(r['structure'], indent=1)); print(json.dumps(r['braking'], indent=1)); print(json.dumps(r['deadline'], indent=1))
