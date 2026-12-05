"""Project FORTRESS, FX-E3: the coupled ship-human flight, one continuous simulation.

The ship's configuration sets the thrust it can make and the load its structure carries; the thrust and the mass set the
acceleration; the acceleration sets the body's response (lab/studies/human-acceleration/model.py, the same model the pages run);
the body sets what the pilot can still do; the pilot's commands (or the flight computer, when the pilot cannot) set the thrust and
the attitude. This file is the Python reference of web/engineering/flight-model.js; the pages run the JavaScript mirror and the
study checks one against the other.

The scenario is the emergency of fortress-manoeuvre flown on the approach to a station: hazard detection, decision,
crew preparation, attitude change, emergency burn, response, recovery. Three ships (WSI-1.1, Fortress-F, Fortress-S) and any
body (natural, Burnmods, degraded). Standard library only.
"""
import copy, hashlib, importlib.util, json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
G0 = 9.80665


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


hum = _load('human_acceleration', 'lab/studies/human-acceleration/model.py')
RES = lambda rel: json.loads((ROOT / rel).read_text())

# PROTOTYPE values of this study (each named; the physics comes from the studies they cite)
ASSUME = {
    'reserve_t': 600.0,          # surge reserve left at arrival (FD-S1 reaction mass; fortress-propulsion: one 10 G minute at departure is 369 t)
    'coolant_MJ_kg': 40.0,       # injected hydrogen warmed before it joins the exhaust (fortress-propulsion ASSUME)
    'coolant_routed': 0.25,      # share of the injected flow routed through the hot loop as coolant (ESTIMATE)
    'buffer_J': 565e3 * 4200.0 * 100.0,   # Heat Debt buffer: hot-loop lithium (565 t, WSI ledger H6a) x cp 4.2 kJ/kg K x 100 K allowed rise (ESTIMATE; canon OPEN)
    'decision_s': 3.0,           # a capable pilot needs this long to take a decision (ESTIMATE)
    'guardian_s': 3.0,           # the flight computer takes the committed plan over after the pilot has been incapable this long
    'lateral_end_g': 0.1,        # blades and rings (fortress-architecture REQ-S2)
}


def configs():
    """The three ships, from the studies (numbers are read, not retyped)."""
    env = RES('lab/studies/fortress-envelopes/results/envelopes.json')['ship']
    fw = RES('lab/studies/fortress-wsi/results/fortress_wsi.json')
    sp = RES('lab/studies/fortress-sprint/results/sprint.json')
    end_t = fw['reference']['end_kg'] / 1e3
    em = next(r for r in fw['regimes'] if r['id'] == 'emergency')
    core = em['cores']['C_braced_cfrp_ud']
    P = 0.5 * env['power_cap_N'] * env['ve']
    base = {'ve': env['ve'], 'eta': env['eta'], 'f_abs': env['f_abs'], 'jet_W': P, 'reject_W': env['reject_W'], 'length_m': env['length_m']}
    return {
        'wsi': {**base, 'id': 'wsi', 'name': 'WSI-1.1 (released ship)', 'track': 'F production', 'arrival_t': end_t, 'reserve_t': 0.0,
                'thrust_allow_N': fw['wsi_limits']['thrust_allowed_N'], 'g_limit': None, 'surge': False, 'power_factor': 1.0,
                'onset_g_s': 0.02, 'f1_Hz': fw['reference']['f1_Hz']['0.0'], 'dlf_design': 1.0},
        'fortress_f': {**base, 'id': 'fortress_f', 'name': 'Fortress-F (research variant)', 'track': 'F research', 'arrival_t': end_t + em['budget_C']['added_dry_t'],
                       'reserve_t': ASSUME['reserve_t'], 'thrust_allow_N': None, 'g_limit': 10.0, 'surge': True, 'power_factor': 1.0,
                       'onset_g_s': 0.5, 'f1_Hz': core['f1_Hz'] * math.sqrt(fw['reference']['f1_Hz']['0.0'] / fw['reference']['f1_Hz']['1.0']), 'dlf_design': core['dlf']},
        'fortress_s': {**base, 'id': 'fortress_s', 'name': 'Fortress-S (sprint tier)', 'track': 'F research, FD-S2', 'arrival_t': end_t + em['budget_C']['added_dry_t'] + sp['required']['3']['power_system_t'] - (sp['ship']['drive_t'] + sp['ship']['thermal_t']),
                       'reserve_t': ASSUME['reserve_t'], 'thrust_allow_N': None, 'g_limit': 10.0, 'surge': True, 'power_factor': sp['required']['3']['jet_W'] / P,
                       'f_abs_sprint': sp['deltas'][2]['absorbed_fraction'],
                       # rejection capacity of the sprint power system: thermal mass per jet watt falls by the thermal gain, each kilogram rejects (T/T0)^4 more
                       'reject_factor': (sp['required']['3']['jet_W'] / P) * sp['deltas'][2]['temperature_gain'] / sp['deltas'][2]['thermal_gain'],
                       'onset_g_s': 0.5, 'f1_Hz': core['f1_Hz'] * math.sqrt(fw['reference']['f1_Hz']['0.0'] / fw['reference']['f1_Hz']['1.0']), 'dlf_design': core['dlf']},
    }


def new_ship(c):
    m = (c['arrival_t'] + c['reserve_t']) * 1e3
    return {'t': 0.0, 'm': m, 'reserve': c['reserve_t'] * 1e3, 'x': 0.0, 'y': 0.0, 'vx': 0.0, 'vy': 0.0, 'th': 0.0, 'w': 0.0,
            'g': 0.0, 'g_cmd': 0.0, 'heat': 0.0, 'ramp_target': 0.0, 'overshoot': 0.0, 'used': 0.0}


def g_limit(c, m):
    """The structure's limit acceleration at mass m (WSI-1.1: its member export; Fortress: the braced core's limit)."""
    return c['thrust_allow_N'] / (m * G0) if c['thrust_allow_N'] else c['g_limit']


def drive(c, sh, g):
    """Thrust, exhaust velocity and heat at acceleration g: cruise at the power cap, beyond it the surge trade (FD-S1) if fitted."""
    F = g * G0 * sh['m']; P = c['jet_W'] * c['power_factor']
    F_cap = 2 * P / c['ve']
    if F <= F_cap:
        ve, regime, flow_extra = c['ve'], 'cruise' if c['power_factor'] == 1 else 'sprint', 0.0
        Pj = 0.5 * F * ve
    elif c['surge'] and sh['reserve'] > 0:
        ve = 2 * P / F; regime = 'surge' if g <= 3.05 else 'emergency'; Pj = P
        flow_extra = F / ve - F_cap / c['ve']
    else:
        F = F_cap; ve = c['ve']; regime = 'cruise' if c['power_factor'] == 1 else 'sprint'; Pj = P; flow_extra = 0.0
    f_abs = c.get('f_abs_sprint', c['f_abs']) if c['power_factor'] > 1 else c['f_abs']
    q_in = f_abs * Pj / c['eta']
    q_out = c['reject_W'] * c.get('reject_factor', 1.0) * (1.0 if c['power_factor'] == 1 else 1.0)
    q_cool = flow_extra * ASSUME['coolant_MJ_kg'] * 1e6 * ASSUME['coolant_routed']
    return {'F': F, 've': ve, 'regime': regime, 'flow': F / ve, 'flow_extra': flow_extra, 'jet_W': Pj, 'q_in': q_in, 'q_out': q_out, 'q_cool': q_cool}


def ship_step(c, sh, dt, th_cmd):
    """Attitude (bang-bang to the commanded angle under the lateral-load limit), thrust ramp, mass, heat, kinematics, loads."""
    L = c['length_m']; a_max = ASSUME['lateral_end_g'] * G0 / (L / 2)
    err = th_cmd - sh['th']
    stop = sh['w'] ** 2 / (2 * a_max)
    acc = a_max * (1 if err > 0 else -1) if abs(err) > stop + 1e-9 else -a_max * (1 if sh['w'] > 0 else -1) if abs(sh['w']) > 1e-9 else 0.0
    if abs(err) < 1e-4 and abs(sh['w']) < a_max * dt:
        sh['th'], sh['w'], acc = th_cmd, 0.0, 0.0
    sh['w'] += acc * dt; sh['th'] += sh['w'] * dt
    # thrust ramp at the configured onset; the structure's limit and the drive's ability cap the command
    lim = g_limit(c, sh['m']); gc = min(sh['g_cmd'], lim)
    if abs(gc - sh['ramp_target']) > 1e-6:
        # a new ramp: the first axial mode overshoots by dg / (pi f1 T) for a linear ramp of duration T (upper bound of the
        # ramp response); an up-ramp adds compression, a down-ramp swings the other way (recorded, not compared to the limit)
        dg = gc - sh['g']; T = max(abs(dg) / c['onset_g_s'], 1e-3)
        sh['overshoot'] = dg / (math.pi * c['f1_Hz'] * T) if abs(dg) > 1e-6 else 0.0
        sh['ramp_target'] = gc
    step_g = c['onset_g_s'] * dt
    sh['g'] = gc if abs(gc - sh['g']) <= step_g else sh['g'] + step_g * (1 if gc > sh['g'] else -1)
    d = drive(c, sh, sh['g']) if sh['g'] > 0 else {'F': 0.0, 've': c['ve'], 'regime': 'coast', 'flow': 0.0, 'flow_extra': 0.0, 'jet_W': 0.0, 'q_in': 0.0, 'q_out': c['reject_W'], 'q_cool': 0.0}
    if d['F'] < sh['g'] * G0 * sh['m'] - 1.0:
        sh['g'] = d['F'] / (sh['m'] * G0)
    a = d['F'] / sh['m']
    sh['vx'] += a * math.cos(sh['th']) * dt; sh['vy'] += a * math.sin(sh['th']) * dt
    sh['x'] += sh['vx'] * dt; sh['y'] += sh['vy'] * dt
    dm = d['flow'] * dt; sh['m'] -= dm; sh['used'] += dm; sh['reserve'] = max(0.0, sh['reserve'] - d['flow_extra'] * dt)
    sh['heat'] = max(0.0, sh['heat'] + (d['q_in'] - d['q_out'] - d['q_cool']) * dt)
    g_dyn = sh['g'] + max(0.0, sh['overshoot'])            # the peak compression the core sees after this ramp
    dlf = g_dyn / sh['g'] if sh['g'] > 0.05 else 1.0
    lat = abs(acc) * (L / 2) / G0                 # across the axis at the ends (blades, rings); the spin's pull w^2 L/2 runs along the axis
    spin = sh['w'] ** 2 * (L / 2) / G0
    sh['t'] += dt
    return {'regime': d['regime'], 'thrust_N': d['F'], 've': d['ve'], 'g': sh['g'], 'g_limit': lim, 'dlf': dlf,
            'structure_use': g_dyn / (lim * c['dlf_design']) if lim else 0.0, 'lateral_end_g': lat, 'lateral_use': lat / ASSUME['lateral_end_g'], 'spin_end_g': spin,
            'heat_debt': sh['heat'] / ASSUME['buffer_J'], 'q_net_W': d['q_in'] - d['q_out'] - d['q_cool'], 'flow': d['flow']}


# ---- the scenario: a debris cloud across the approach to STN-002 ----
SCENARIO = {
    'id': 'stn002-debris',
    'what': 'Wayfarer approaches STN-002 at 2 km/s relative. A fragment cloud from a breakup is detected crossing the corridor ahead.',
    'class': 'TRAINING SIMULATION (research scenario, not canon)',
    'v_approach_m_s': 2000.0,
    'detect_s': 0.0, 'cross_s': 150.0,            # the cloud reaches the ship's track 150 s after detection (300 km ahead)
    'cloud_half_width_m': 300_000.0,              # first estimate: the cloud's edge 300 km either side of the track
    'update_s': 105.0, 'cloud_half_width_update_m': 405_000.0,  # refined track at 105 s: the edge is 405 km out
    'prep_s': {'couch': 8.0, 'upright': 25.0},    # crew to couch lock (already lying: 8 s; caught standing: 25 s)
    'plans': {'surge': 3.0, 'emergency': 10.0},
    'committed_s': {'surge': 3600.0, 'emergency': 45.0},   # the plan committed before the burn: held this long at full load
    'max_full_s': {'surge': 3600.0, 'emergency': 60.0},   # doctrine: 10 G at most 60 s, 3 G at most an hour
}


def fly(cfg_id, mods=(), posture='couch', plan='emergency', health=None, dt=0.1, until=200.0, scen=None):
    """Fly the scenario with a scripted pilot who acts as soon as he is able: decide, prepare, turn, burn; at the track update,
    extend the burn if able. Returns the samples and the outcome."""
    S = scen or SCENARIO; c = configs()[cfg_id]; sh = new_ship(c)
    p, body = hum.params(list(mods), health), hum.new_state(); th_b = hum.POSTURES[posture]['theta_deg']
    g_plan = S['plans'][plan]
    t_dec = S['detect_s'] + ASSUME['decision_s']; t_prep = t_dec + S['prep_s'][posture]
    phase, th_cmd, extended, incap, guardian, out, log = 'detect', 0.0, False, 0.0, False, [], []
    half = S['cloud_half_width_m']; burn_end = None; full_at = None; y_cross = None
    sh['vx'] = 0.0; sh['vy'] = 0.0      # local frame moving with the approach: x along the corridor, y across; the cloud crosses y = 0 band
    while sh['t'] < until - 1e-9:
        t = sh['t']
        if t >= S['update_s'] and half != S['cloud_half_width_update_m']:
            half = S['cloud_half_width_update_m']; log.append((round(t, 1), 'track update: the cloud is wider'))
        capable = body['conscious'] and (out[-1]['capability'] if out else 1.0) >= hum.OPERATE_CAP
        incap = 0.0 if capable else incap + dt
        if not guardian and incap >= ASSUME['guardian_s']:
            guardian = True; log.append((round(t, 1), 'flight computer holds the committed plan'))
        if phase == 'detect' and t >= t_prep:
            phase, th_cmd = 'turn', math.pi / 2; log.append((round(t, 1), 'couch lock; quarter turn'))
        if phase == 'turn' and abs(sh['th'] - th_cmd) < 1e-3 and abs(sh['w']) < 1e-4:
            phase = 'burn'; sh['g_cmd'] = g_plan; log.append((round(t, 1), f'burn at {g_plan:g} G'))
        if phase == 'burn':
            if full_at is None and sh['g'] >= min(g_plan, g_limit(c, sh['m'])) - 1e-6:
                full_at = t
            if t >= S['update_s'] and not extended and capable:
                extended = True; log.append((round(t, 1), 'pilot extends the burn'))
            hold = S['max_full_s'][plan] if extended else S['committed_s'][plan]
            out_of_mass = c['surge'] and g_plan > 1 and sh['reserve'] <= 0
            if (full_at is not None and t >= full_at + hold) or t >= S['cross_s'] or out_of_mass:
                phase = 'recover'; sh['g_cmd'] = 0.0; burn_end = t; log.append((round(t, 1), 'burn ends'))
        r = ship_step(c, sh, dt, th_cmd)
        if y_cross is None and sh['t'] >= S['cross_s'] - 1e-9:
            y_cross = sh['y']
        load = r['g'] if r['g'] > 0 else 0.0
        b = hum.step(p, body, max(1.0, load) if load >= 1 else max(load, 0.0) + 1e-9, th_b, dt)
        out.append({'t': round(sh['t'], 2), 'phase': phase, 'y': sh['y'], 'vy': sh['vy'], 'th_deg': math.degrees(sh['th']), **{k: r[k] for k in ('regime', 'g', 'g_limit', 'structure_use', 'lateral_use', 'heat_debt', 'dlf')},
                    'mass_t': sh['m'] / 1e3, 'reserve_t': sh['reserve'] / 1e3, 'capability': b['capability'], 'conscious': body['conscious'], 'sat': b['sat'], 'p_eye': b['p_eye'],
                    'guardian': guardian})
    miss = abs(y_cross if y_cross is not None else sh['y']) - S['cloud_half_width_update_m']
    worst = max(out, key=lambda o: o['structure_use'])
    return {'config': cfg_id, 'mods': list(mods), 'posture': posture, 'plan': plan, 'samples': out, 'log': log,
            'clear_m': round(miss, 1), 'clears': miss > 0, 'propellant_t': round(sh['used'] / 1e3, 2),
            'lowest_capability': round(min(o['capability'] for o in out), 3), 'lost_consciousness': not all(o['conscious'] for o in out),
            'pilot_extended': extended, 'guardian': guardian, 'peak_structure_use': round(worst['structure_use'], 3), 'peak_lateral_use': round(max(o['lateral_use'] for o in out), 3), 'y_cross_km': round((y_cross or 0) / 1e3, 2),
            'peak_heat_debt': round(max(o['heat_debt'] for o in out), 4), 'peak_g': round(max(o['g'] for o in out), 2)}


CASES = [('wsi', (), 'couch', 'emergency'), ('fortress_f', (), 'couch', 'surge'), ('fortress_f', (), 'couch', 'emergency'),
         ('fortress_f', tuple(hum.MOD_ORDER), 'couch', 'emergency'), ('fortress_f', (), 'upright', 'emergency'),
         ('fortress_f', tuple(hum.MOD_ORDER), 'upright', 'emergency'), ('fortress_s', tuple(hum.MOD_ORDER), 'couch', 'surge')]


# ---- First Ignition (Tale of Wayfarer, 13_FIRST_IGNITION): the drive runs away at departure. The story sets no numbers, so this is a
# sweep, not a reconstruction: for a jet power k times the canon (the "self-reinforcing state"), what limits the ship first? ----
RUNAWAY_K = (1.0, 1.2, 1.4, 2.0, 3.0, 5.0, 10.0)


def first_ignition():
    fw = RES('lab/studies/fortress-wsi/results/fortress_wsi.json'); cf = configs(); w, f = cf['wsi'], cf['fortress_f']
    m0 = fw['reference']['departure_kg']; F0 = 2 * w['jet_W'] / w['ve']
    q_in1 = w['f_abs'] * w['jet_W'] / w['eta']                     # heat absorbed at the canon jet power
    m_f = m0 + (f['arrival_t'] - w['arrival_t']) * 1e3 + f['reserve_t'] * 1e3
    L = w['length_m']; turn_s = 2 * math.sqrt(math.pi / (ASSUME['lateral_end_g'] * G0 / (L / 2)))   # a half turn under the lateral limit
    rows = []
    for k in RUNAWAY_K:
        F = k * F0; g = F / (m0 * G0); net = k * q_in1 - w['reject_W']
        rows.append({'k': k, 'g': g, 'thrust_MN': F / 1e6,
                     'wsi_structure_use': F / w['thrust_allow_N'], 'fortress_f_structure_use': F / (m_f * G0) / (f['g_limit'] * f['dlf_design']) * 1.0,
                     'heat_net_GW': net / 1e9, 'buffer_s': ASSUME['buffer_J'] / net if net > 0 else None,
                     'reaction_mass_t_per_h': F / w['ve'] * 3600 / 1e3, 'dv_per_turn_km_s': g * G0 * turn_s / 1e3})
    # the other way a drive can run away: the flow, not the power. At the canon jet power the thrust is 2 P / ve, so a collapsing exhaust
    # velocity (more propellant per second) raises the thrust without raising the heat: the surge physics of FD-S1, uncontrolled
    flow = []
    mp = fw['reference']['propellant_t'] * 1e3; P = w['jet_W']
    for g in (0.5, 1.0, 3.0, 6.0, 10.0):
        F = g * G0 * m0; ve = 2 * P / F; mdot = F / ve
        op = {who: hum.hold(hum.params(mods), g, 90.0)['operate'] for who, mods in (('natural', []), ('stack', list(hum.MOD_ORDER)))}
        flow.append({'g': g, 'thrust_MN': F / 1e6, 've_km_s': ve / 1e3, 'flow_t_s': mdot / 1e3, 'propellant_gone_min': mp / mdot / 60,
                     'wsi_structure_use': F / w['thrust_allow_N'], 'fortress_f_structure_use': g / (f['g_limit'] * f['dlf_design']),
                     'operate_couch_s': {k: (None if v is None else round(v, 1)) for k, v in op.items()}})
    return {'what': 'Canon event (Y155), not a training run: the drive runs away at departure. The sweep asks which limit is reached first.',
            'flow_rows': flow,
            'class': 'RESEARCH sweep; the story sets no numbers', 'departure_t': m0 / 1e3, 'q_in_canon_W': q_in1, 'reject_W': w['reject_W'],
            'k_heat_steady': w['reject_W'] / q_in1, 'k_structure_wsi': w['thrust_allow_N'] / F0, 'half_turn_s': turn_s, 'rows': rows}


def result():
    runs = []
    for cfg, mods, posture, plan in CASES:
        r = fly(cfg, mods, posture, plan)
        r['samples'] = r['samples'][::50]          # 5 s for the record
        runs.append(r)
    return {'study': 'fortress-flight', 'version': 1, 'assume': ASSUME, 'scenario': SCENARIO, 'configs': configs(), 'runs': runs,
            'first_ignition': first_ignition(), 'inputs_hash': inputs_hash()}


def inputs_hash():
    h = hashlib.sha256()
    for p in (Path(__file__), ROOT / 'lab/studies/fortress-wsi/results/fortress_wsi.json', ROOT / 'lab/studies/fortress-sprint/results/sprint.json',
              ROOT / 'lab/studies/fortress-envelopes/results/envelopes.json'):
        h.update(p.read_bytes())
    h.update(hum.inputs_hash().encode())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    r = result(); (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'flight.json').write_text(json.dumps(r, indent=1) + '\n')
    for x in r['runs']:
        print(f"{x['config']:10s} {len(x['mods'])} mods {x['posture']:7s} {x['plan']:9s} clears {x['clears']!s:5s} by {x['clear_m']/1e3:7.1f} km  peak {x['peak_g']:5.2f} G  "
              f"struct {x['peak_structure_use']:.2f} lat {x['peak_lateral_use']:.2f} heat {x['peak_heat_debt']:.3f}  cap {x['lowest_capability']:.2f} LOC {x['lost_consciousness']}  "
              f"extended {x['pilot_extended']} guardian {x['guardian']}  prop {x['propellant_t']} t")
        print('   ', x['log'])
    fi = r['first_ignition']; print('first ignition: heat limit k', round(fi['k_heat_steady'], 3), 'structure limit k', round(fi['k_structure_wsi'], 3), 'half turn', round(fi['half_turn_s'], 1), 's')
    for x in fi['rows']:
        print(f"  k {x['k']:4.1f}  {x['g']:.3f} G  WSI {x['wsi_structure_use']:.2f}  heat {x['heat_net_GW']:7.1f} GW  buffer {x['buffer_s'] and round(x['buffer_s'], 1)} s  {x['reaction_mass_t_per_h']:.1f} t/h")
