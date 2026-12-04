"""Project FORTRESS, FX-M2 and FX-M4: how far the human acceleration model can be trusted.

A study: numbers only, no new physiology. It asks two questions of lab/studies/human-acceleration/model.py:
  sensitivity   the estimated and fitted parameters are moved through stated ranges (one at a time, then all together). Which
                headline limits and which statements the website makes survive the whole range?
  audit         is the arithmetic sound: time step, the switch from stepping to the closed form, flown profiles, and the
                JavaScript mirror the pages run against the Python reference.
The ranges are this study's own judgment of how wrong each number could be (ASSUME); they are not measured error bars.
Standard library only; the JavaScript comparison needs node and is skipped (and marked) without it.
"""
import copy, hashlib, importlib.util, json, math, random, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


hum = _load('human_acceleration', 'lab/studies/human-acceleration/model.py')
BASE = {'BODY': copy.deepcopy(hum.BODY), 'CHANNELS': copy.deepcopy(hum.CHANNELS), 'MODS': copy.deepcopy(hum.MODS),
        'OPERATE_CAP': hum.OPERATE_CAP, 'SURVIVAL_F': hum.SURVIVAL_F, 'FAST_DT': hum.FAST_DT, 'FAST_S': hum.FAST_S}

ASSUME = {
    'samples': 240, 'seed': 20261202,
    # endurance clocks T = A / (g_eff - g0)^n: factor on A (log-uniform), absolute shift of g0, absolute shift of n
    'channel': {'ESTIMATE': {'A_factor': 3.0, 'g0': 0.15, 'n': 0.3}, 'FITTED': {'A_factor': 1.4, 'g0': 0.10, 'n': 0.15}},
    # body numbers that are estimates or fits: low, high (uniform)
    'body': {'vc_k': (12.0, 15.0), 'motor_g0': (2.5, 4.0), 'motor_g1': (11.0, 17.0), 'siphon_max': (0.0, 30.0), 'h_heart_eye_ap_m': (0.03, 0.09),
             'baro_max': (20.0, 30.0), 'pool_k': (0.02, 0.04), 'sat_a': (0.88, 1.18), 'p_greyout': (42.0, 54.0)},
    # the Burn Stack is declared fiction: how much it gives is a choice. Factor on each mod's endurance constant A (log-uniform)
    'mod_A_factor': 2.0,
    # the two thresholds the model's verdicts hang on
    'operate_cap': (0.4, 0.6), 'survival_f': (2.0, 3.0),
    'ramp_s': 30.0,              # the ship's thrust ramp (fortress-manoeuvre)
}
STACK = list(hum.MOD_ORDER)
COUCH, UPRIGHT = hum.POSTURES['couch']['theta_deg'], hum.POSTURES['upright']['theta_deg']


def restore():
    hum.BODY.clear(); hum.BODY.update(copy.deepcopy(BASE['BODY']))
    hum.CHANNELS.clear(); hum.CHANNELS.update(copy.deepcopy(BASE['CHANNELS']))
    hum.MODS.clear(); hum.MODS.update(copy.deepcopy(BASE['MODS']))
    hum.OPERATE_CAP, hum.SURVIVAL_F, hum.FAST_DT, hum.FAST_S = BASE['OPERATE_CAP'], BASE['SURVIVAL_F'], BASE['FAST_DT'], BASE['FAST_S']


def knobs():
    """Every number this study moves: (name, kind, low, high, apply(value))."""
    out = []
    for k, c in BASE['CHANNELS'].items():
        r = ASSUME['channel'][c['cls']]
        out.append((f'{k}.A', 'factor', 1 / r['A_factor'], r['A_factor'], lambda v, k=k: hum.CHANNELS[k].__setitem__('A', BASE['CHANNELS'][k]['A'] * v)))
        out.append((f'{k}.g0', 'shift', -r['g0'], r['g0'], lambda v, k=k: hum.CHANNELS[k].__setitem__('g0', max(1.02, BASE['CHANNELS'][k]['g0'] + v))))
        out.append((f'{k}.n', 'shift', -r['n'], r['n'], lambda v, k=k: hum.CHANNELS[k].__setitem__('n', BASE['CHANNELS'][k]['n'] + v)))
    for k, (lo, hi) in ASSUME['body'].items():
        if k == 'sat_a':
            out.append((f'body.{k}', 'factor', lo, hi, lambda v, k=k: hum.BODY.__setitem__(k, BASE['BODY'][k] * v)))
        else:
            out.append((f'body.{k}', 'value', lo, hi, lambda v, k=k: hum.BODY.__setitem__(k, v)))
    for m in STACK:
        if 'A' in BASE['MODS'][m]['ch']:
            f = ASSUME['mod_A_factor']
            out.append((f'mod.{m}.A', 'factor', 1 / f, f, lambda v, m=m: hum.MODS[m]['ch'].__setitem__('A', BASE['MODS'][m]['ch']['A'] * v)))
    out.append(('threshold.operate', 'value', *ASSUME['operate_cap'], lambda v: setattr(hum, 'OPERATE_CAP', v)))
    out.append(('threshold.survival', 'value', *ASSUME['survival_f'], lambda v: setattr(hum, 'SURVIVAL_F', v)))
    return out


HEAD = [('natural_couch', (), 'couch'), ('natural_upright', (), 'upright'), ('stack_couch', STACK, 'couch'), ('stack_upright', STACK, 'upright')]
TIMES = [('60s', 60.0), ('10min', 600.0), ('1h', 3600.0), ('7d', 7 * 86400.0)]


def lasts(p, g, theta, seconds, ramp_s=None):
    """Can essential operations continue through a hold of `seconds` at g (after the ship's ramp)?"""
    ramp = ASSUME['ramp_s'] if ramp_s is None else ramp_s
    h = hum.hold(p, g, theta, 'none', max(0.01, (g - 1) / ramp))
    return h['operate'] is None or h['operate'] >= seconds + ramp


def evaluate():
    """Headline limits (highest load held for a time, essential operations) and the statements the website and doctrine make."""
    out = {}
    for name, mods, posture in HEAD:
        env = hum.envelope(mods, posture)
        for tag, sec in TIMES:
            out[f'{name}.op_{tag}'] = hum.longest_g(env, 'operate', sec)
        out[f'{name}.conscious_60s'] = hum.longest_g(env, 'conscious', 60.0)
    pn, ps = hum.params(()), hum.params(STACK)
    out['claim.natural_works_through_10g_60s'] = lasts(pn, 10.0, COUCH, 60.0)
    out['claim.stack_works_through_10g_60s'] = lasts(ps, 10.0, COUCH, 60.0)
    out['claim.natural_awake_through_10g_60s'] = (lambda h: h['conscious'] is None or h['conscious'] >= 90.0)(hum.hold(pn, 10.0, COUCH, 'none', 0.3))
    out['claim.natural_works_3g_1h'] = lasts(pn, 3.0, COUCH, 3600.0)
    out['claim.stack_works_3g_1h'] = lasts(ps, 3.0, COUCH, 3600.0)
    out['claim.stack_works_5g_10min'] = lasts(ps, 5.0, COUCH, 600.0)
    out['claim.natural_works_1p5g_days_lying'] = lasts(pn, 1.5, COUCH, 7.55 * 86400.0)
    out['claim.stack_works_3g_days_lying'] = lasts(ps, 3.0, COUCH, 7.55 * 86400.0)
    h6n, h6b = hum.hold(pn, 6.0, COUCH), hum.hold(hum.params(['breath']), 6.0, COUCH)
    out['claim.breathing_fails_first_at_6g'] = h6n['cause'] == 'breath'
    out['claim.breath_mod_moves_the_limit_at_6g'] = h6b['cause'] != 'breath' and (h6b['operate'] or 1e12) > 2 * (h6n['operate'] or 0)
    return out


def tornado(base):
    """One number at a time to each end of its range: how far each headline moves. Keeps the three strongest levers per headline."""
    keys = [k for k in base if not k.startswith('claim.')]
    moves = {k: [] for k in keys}
    flips = {k: [] for k in base if k.startswith('claim.')}
    for name, kind, lo, hi, apply in knobs():
        ends = []
        for v in (lo, hi):
            restore(); apply(v); ends.append(evaluate())
        for k in keys:
            a, b = ends[0][k], ends[1][k]
            if None not in (a, b, base[k]):
                moves[k].append((round(abs(b - a), 2), name, a, b))
        for k in flips:
            if ends[0][k] != base[k] or ends[1][k] != base[k]:
                flips[k].append(name)
    restore()
    return ({k: [{'lever': n, 'low': a, 'high': b, 'span': s} for s, n, a, b in sorted(v, reverse=True)[:3]] for k, v in moves.items()}, flips)


def monte_carlo():
    rnd, K = random.Random(ASSUME['seed']), knobs()
    rows = []
    for _ in range(ASSUME['samples']):
        restore()
        for name, kind, lo, hi, apply in K:
            apply(math.exp(rnd.uniform(math.log(lo), math.log(hi))) if kind == 'factor' else rnd.uniform(lo, hi))
        rows.append(evaluate())
    restore()
    bands, claims = {}, {}
    for k in rows[0]:
        if k.startswith('claim.'):
            claims[k] = round(sum(1 for r in rows if r[k]) / len(rows), 3)
        else:
            v = sorted(r[k] for r in rows if r[k] is not None)
            q = lambda f: v[min(len(v) - 1, int(f * len(v)))] if v else None
            bands[k] = {'p05': q(0.05), 'p50': q(0.5), 'p95': q(0.95), 'none': len(rows) - len(v)}
    return bands, claims


# ---- numerical audit ----
def profile_emergency(g=10.0, hold_s=60.0, lead=8.0, cruise=0.6):
    r = ASSUME['ramp_s']
    return [(0.0, cruise), (lead, cruise), (lead + r, g), (lead + r + hold_s, g), (lead + 2 * r + hold_s, cruise), (lead + 2 * r + hold_s + 20.0, cruise)]


def audit_timestep():
    """Hold times with the time step halved and doubled, against the finest step. The largest relative change."""
    cases = [((), COUCH, g) for g in (4.0, 6.0, 8.0, 10.0, 14.0)] + [((), UPRIGHT, g) for g in (3.0, 4.5, 6.0)] + [(STACK, COUCH, g) for g in (10.0, 16.0, 24.0)]
    table = {}
    for dt in (0.2, 0.1, 0.05, 0.025):
        restore(); hum.FAST_DT = dt
        table[dt] = [hum.hold(hum.params(m), g, th) for m, th, g in cases]
    restore()
    worst = {}
    for dt in (0.2, 0.1, 0.05):
        w = 0.0
        for a, b in zip(table[dt], table[0.025]):
            for k in ('operate', 'conscious', 'survive'):
                if (a[k] is None) != (b[k] is None):
                    w = max(w, 1.0)
                elif a[k] is not None and b[k]:
                    w = max(w, abs(a[k] - b[k]) / max(b[k], 5.0))    # times under 5 s are compared against 5 s (they are a few steps long)
        worst[str(dt)] = round(w, 4)
    return worst


def audit_horizon():
    """The model steps for FAST_S seconds, then extends the endurance clocks in closed form. Stepping ten times longer must agree."""
    cases = [((), COUCH, 3.0), ((), COUCH, 4.0), ((), COUCH, 5.0), ((), COUCH, 6.0), (['breath'], COUCH, 6.0), (STACK, COUCH, 8.0), ((), UPRIGHT, 2.0)]
    restore(); short = [hum.hold(hum.params(m), g, th) for m, th, g in cases]
    hum.FAST_S = BASE['FAST_S'] * 10; long = [hum.hold(hum.params(m), g, th) for m, th, g in cases]; restore()
    w, rows = 0.0, []
    for c, a, b in zip(cases, short, long):
        for k in ('operate', 'conscious'):
            if a[k] is not None and b[k] is not None:
                w = max(w, abs(a[k] - b[k]) / b[k])
        rows.append({'mods': len(c[0]), 'theta': c[1], 'g': c[2], 'operate_closed_form_s': a['operate'], 'operate_stepped_s': b['operate']})
    return {'worst_relative': round(w, 4), 'cases': rows}


def audit_profile():
    """The emergency profile flown at two time steps: lowest ability to work and the time it occurs."""
    out = {}
    for name, mods in (('natural', ()), ('stack', STACK)):
        lo = {}
        for dt in (0.1, 0.02):
            run = hum.run_profile(list(mods), 'couch', profile_emergency(), dt=dt, sample_s=1.0)
            lo[dt] = min(r[5] for r in run)
        out[name] = {'min_capability_dt_0.1': lo[0.1], 'min_capability_dt_0.02': lo[0.02], 'difference': round(abs(lo[0.1] - lo[0.02]), 4)}
    return out


JS = r'''
import { readFileSync } from 'node:fs';
const M = await import(process.argv[1]);
const D = M.init(JSON.parse(readFileSync(process.argv[2], 'utf8'))), job = JSON.parse(process.argv[3]), out = { holds: [], profiles: [] };
for (const [mods, posture, g, health] of job.holds) out.holds.push(M.hold(M.params(mods, health || {}), g, D.postures[posture].theta_deg));
console.log(JSON.stringify(out));
'''


def audit_javascript():
    """The pages run web/engineering/human-model.js. The same holds in node against Python."""
    node = shutil.which('node')
    if not node:
        return {'ran': False, 'why': 'node not installed'}
    holds = [[list(m), p, g, {}] for m, p in (((), 'couch'), ((), 'upright'), (STACK, 'couch'), (['breath'], 'couch')) for g in (1.5, 2.5, 4.0, 6.0, 9.0, 12.0, 18.0, 30.0)]
    # degraded stacks: the whole stack at half, and one coupled mod failed (the couplings and metabolic load follow health)
    holds += [[list(STACK), p, g, h] for h in ({m: 0.5 for m in STACK}, {'vascular': 0.0}, {'web': 0.3, 'metabolic': 0.6}) for p in ('couch', 'upright') for g in (4.0, 10.0)]
    job = {'holds': holds, 'profiles': [], 'profile': profile_emergency()}
    res = subprocess.run([node, '--input-type=module', '-e', JS, (ROOT / 'web/engineering/human-model.js').as_uri(),
                          str(ROOT / 'lab/studies/human-acceleration/results/human_g.json'), json.dumps(job)], capture_output=True, text=True, timeout=300)
    if res.returncode:
        return {'ran': False, 'why': res.stderr.strip()[-300:]}
    js = json.loads(res.stdout)
    restore(); w, causes, n = 0.0, 0, 0
    for (mods, posture, g, health), b in zip(holds, js['holds']):
        a = hum.hold(hum.params(mods, health), g, hum.POSTURES[posture]['theta_deg'])
        for k in ('operate', 'conscious', 'survive'):
            x, y = a[k], b.get(k)
            n += 1
            if (x is None) != (y is None):
                w = max(w, 1.0)
            elif x is not None:
                w = max(w, abs(x - y) / max(abs(x), 1.0))
        causes += a['cause'] != b.get('cause')
    return {'ran': True, 'holds_compared': len(holds), 'values_compared': n, 'worst_relative': round(w, 5), 'cause_mismatches': causes}


# ---- numerical audit, FX-M4 remainder ----
# The seven chapters of The Burn as web/engineering/burn.js flies them: (key, base mods, mod, G, posture, onset G/s, what ends the run)
BURN = [('breath', [], 'breath', 6.0, 'couch', 0.5, 'operate'), ('heart', ['breath'], 'heart', 4.5, 'upright', 0.5, 'operate'),
        ('vascular', ['breath', 'heart'], 'vascular', 6.0, 'couch', 0.5, 'operate'),
        ('web', ['breath', 'heart', 'vascular'], 'web', 8.0, 'couch', 0.5, 'operate'),
        ('bone', ['breath', 'heart', 'vascular', 'web'], 'bone', 4.5, 'upright', 0.5, 'operate'),
        ('metabolic', ['breath', 'heart', 'vascular', 'web', 'bone'], 'metabolic', 12.0, 'upright', 2.0, 'conscious'),
        ('neural', ['breath', 'heart', 'vascular', 'web', 'bone', 'metabolic'], 'neural', 10.0, 'upright', 0.5, 'operate')]
FLY_CAP_S = 2 * 3600.0


def fly(p, theta_of_t, g_of_t, dt_of_t, t_end, strain=None, s=None):
    """Step the model along a flown profile with a time step that may change. Returns (state, first time capability fell below the
    operating cap, time of the loss of consciousness, lowest capability)."""
    s = s or hum.new_state(strain)
    t_op = t_loc = None
    lo, t0 = 1.0, s['t']
    while s['t'] - t0 < t_end - 1e-9:
        d = min(dt_of_t(s['t']), t_end - (s['t'] - t0))
        r = hum.step(p, s, g_of_t(s['t']), theta_of_t(s['t']), d)
        lo = min(lo, r['capability'])
        if t_op is None and r['capability'] < hum.OPERATE_CAP:
            t_op = s['t']
        if t_loc is None and not s['conscious']:
            t_loc = s['t']
            t_op = t_op if t_op is not None else t_loc
            break
    return s, t_op, t_loc, lo


def _rel(a, b, floor=5.0):
    if (a is None) != (b is None):
        return 1.0
    return 0.0 if a is None else abs(a - b) / max(b, floor)


def audit_compression():
    """The pages fly a run on a compressed clock: each frame advances real time x speed in sub-steps. At a slow frame rate (0.1 s per
    frame, the pages' cap) the sub-step is coarsest. The limit the page reports must agree with fine stepping of the same profile."""
    restore()
    out, worst = [], 0.0
    for key, base, mod, g, posture, onset, until in BURN:
        th, lead, cruise = hum.POSTURES[posture]['theta_deg'], 4.0, 0.6
        g_at = lambda t, g=g, onset=onset: cruise if t < lead else min(g, cruise + (t - lead) * onset)
        full_at = lead + (g - cruise) / onset
        for second, mods in ((False, base), (True, base + [mod])):
            p = hum.params(mods)
            fast = (16.0 if th == 0 else 96.0) if second else (4.0 if th == 0 else 16.0)
            page = lambda t, fast=fast, full_at=full_at: max(0.1, 0.1 * (1.0 if t - full_at < 6 else fast) / 30.0)
            k = 1 if until == 'operate' else 2
            a = fly(p, lambda t: th, g_at, page, FLY_CAP_S)[k]
            b = fly(p, lambda t: th, g_at, lambda t: 0.02, FLY_CAP_S)[k]
            w = _rel(a, b)
            worst = max(worst, w)
            out.append({'chapter': key, 'fitted': len(mods), 'page_s': a, 'fine_s': None if b is None else round(b, 2), 'relative': round(w, 4)})
    # Human limits: the ride runs the first 14 s in real time, then compresses so that a hold of up to 4 h ends in half a minute
    rides, worst_ride = [], 0.0
    for mods, posture in (((), 'couch'), ((), 'upright'), (STACK, 'couch'), (STACK, 'upright')):
        p, th = hum.params(mods), hum.POSTURES[posture]['theta_deg']
        for g in (3.0, 6.0, 10.0, 16.0):
            h = hum.hold(p, g, th)
            end = min(h['conscious'] if h['conscious'] is not None else 4 * 3600.0, 4 * 3600.0)
            fast = max(1.0, (end - 14.0) / 14.0)
            page = lambda t, fast=fast: max(0.1, 0.1 * (1.0 if t < 14 else fast) / 40.0)
            g_at = lambda t, g=g: min(g, 1.0 + t)
            a = fly(p, lambda t: th, g_at, page, end + 1.0)
            b = fly(p, lambda t: th, g_at, lambda t: 0.05, end + 1.0)
            w = max(_rel(a[1], b[1]), _rel(a[2], b[2]))
            worst_ride = max(worst_ride, w)
            rides.append({'mods': len(mods), 'posture': posture, 'g': g, 'substep_max_s': round(max(0.1, 0.1 * fast / 40.0), 2),
                          'page_operate_s': a[1] and round(a[1], 1), 'fine_operate_s': b[1] and round(b[1], 1), 'relative': round(w, 4)})
    restore()
    return {'burn_worst_relative': round(worst, 4), 'burn': out, 'ride_worst_relative': round(worst_ride, 4), 'ride': rides}


def relaxed_tolerance(mods, theta, onset, hold_s=15.0):
    """The highest load at which essential operations last a hold of hold_s after the onset (to 0.05 G)."""
    p, lo, hi = hum.params(mods), 1.05, 40.0
    while hi - lo > 0.05:
        g = (lo + hi) / 2
        op = hum.hold(p, g, theta, 'none', onset)['operate']
        lo, hi = (g, hi) if op is None or op >= (g - 1) / onset + hold_s else (lo, g)
    return round(lo, 2)


def audit_onset():
    """Onset rate and jerk. Known pattern (RECALLED, centrifuge literature, not re-read): relaxed upright tolerance is about 1 G lower
    at rapid onset (ROR, about 1 G/s and faster) than at gradual onset (GOR, about 0.1 G/s), because the baroreflex needs several
    seconds to answer. The model must show the direction; jerk (how sharp the corners of the ramp are) has no term in the model."""
    rates = (0.1, 0.3, 1.0, 3.0, 6.0)
    tol = {name: {str(r): relaxed_tolerance(mods, th, r) for r in rates}
           for name, mods, th in (('natural_upright', (), UPRIGHT), ('natural_couch', (), COUCH), ('stack_upright', STACK, UPRIGHT))}
    # jerk: the same mean onset (1 G/s to 6 G, couch) as a linear ramp and as a smoothstep ramp (finite jerk); the limit must not move
    p, ramp = hum.params(()), 5.0
    lin = lambda t: min(6.0, 1.0 + t / ramp * 5.0)
    smooth = lambda t: 6.0 if t >= ramp else 1.0 + 5.0 * (3 * (t / ramp) ** 2 - 2 * (t / ramp) ** 3)
    a = fly(p, lambda t: COUCH, lin, lambda t: 0.02, 1200.0)
    b = fly(p, lambda t: COUCH, smooth, lambda t: 0.02, 1200.0)
    nu = tol['natural_upright']
    return {'tolerance_g': tol, 'gor_minus_ror_natural_upright_g': round(nu['0.1'] - nu['1.0'], 2),
            # sitting up, vision limits and a faster onset must not raise the tolerance. Lying, a slow onset means minutes on the ramp, and
            # the slow channels tire on the way up: a lower tolerance at 0.1 G/s there is time under load, not an onset effect
            'direction_ok': all(tol[k][str(rates[i])] >= tol[k][str(rates[i + 1])] - 0.05 for k in ('natural_upright', 'stack_upright') for i in range(len(rates) - 1)),
            'jerk': {'linear_operate_s': a[1] and round(a[1], 2), 'smooth_operate_s': b[1] and round(b[1], 2), 'relative': round(_rel(b[1], a[1]), 4)}}


def audit_orientation():
    """A change of posture in a run (the seat folding back from upright to lying under load, and up again at 300 s). The state must carry
    over without a jump and the answer must not depend much on the time step. Sitting up again under load is an instant onset: the
    reflex has relaxed while lying, so the lowest capability comes then, below that of a ramped upright run."""
    out = {}
    for name, mods, g in (('natural_4g', (), 4.0), ('stack_10g', STACK, 10.0)):
        p = hum.params(mods)
        g_at = lambda t, g=g: min(g, 1.0 + t)
        fold = lambda t: UPRIGHT if t < 20.0 else COUCH if t < 300.0 else UPRIGHT     # upright, folded back at 20 s, up again at 300 s
        cases = {}
        for label, th in (('folding', fold), ('upright', lambda t: UPRIGHT), ('couch', lambda t: COUCH)):
            fine = fly(p, th, g_at, lambda t: 0.02, 600.0)
            coarse = fly(p, th, g_at, lambda t: 0.25, 600.0)
            cases[label] = {'lowest_capability': round(fine[3], 3), 'lowest_capability_dt_0.25': round(coarse[3], 3), 'loc_s': fine[2] and round(fine[2], 1)}
        # carried state: the fatigue of each channel just before and just after the fold
        s = hum.new_state()
        for _ in range(int(20.0 / 0.02)):
            hum.step(p, s, g_at(s['t']), UPRIGHT, 0.02)
        before = dict(s['F'])
        hum.step(p, s, g, COUCH, 0.02)
        jump = max(abs(s['F'][k] - before[k]) for k in before)
        cases['largest_fatigue_jump_at_fold'] = round(jump, 6)
        out[name] = cases
    return out


def audit_repeated():
    """Repeated exposure: two 60 s holds at 8 G lying, natural body, with a rest at 1 G lying between them. The second may not last longer
    than the first; it must get closer to the first with a longer rest; after a long rest it must be the same."""
    p, g = hum.params(()), 8.0
    hold_s, rows = 60.0, []
    first = fly(p, lambda t: COUCH, lambda t: min(g, 1.0 + t), lambda t: 0.05, 600.0)
    for rest in (0.0, 30.0, 120.0, 600.0, 1800.0, 7200.0):
        s = fly(p, lambda t: COUCH, lambda t: min(g, 1.0 + t), lambda t: 0.05, hold_s + g - 1.0)[0]
        if not s['conscious']:
            rows.append({'rest_s': rest, 'second_operate_s': None}); continue
        s = fly(p, lambda t: COUCH, lambda t: 1.0, lambda t: 0.5, rest, s=s)[0] if rest else s
        t0, carried = s['t'], max(s['F'].values())
        again = fly(p, lambda t: COUCH, lambda t, t0=t0: min(g, 1.0 + (t - t0)), lambda t: 0.05, 600.0, s=s)
        rows.append({'rest_s': rest, 'second_operate_s': None if again[1] is None else round(again[1] - t0, 2),
                     'carried_fatigue': round(carried, 4)})
    sec = [r['second_operate_s'] for r in rows]
    ok_le = all(x is None or first[1] is None or x <= first[1] + 0.1 for x in sec)
    ok_mono = all(a is None or b is None or b >= a - 0.1 for a, b in zip(sec, sec[1:]))
    ok_back = sec[-1] is not None and first[1] is not None and abs(sec[-1] - first[1]) / first[1] < 0.01
    return {'first_operate_s': first[1] and round(first[1], 2), 'rows': rows, 'second_not_longer': ok_le, 'recovers_monotonically': ok_mono, 'long_rest_same_as_first': ok_back}


def audit_degraded():
    """Degraded Burnmods (params(health)) and simultaneous failures. One mod at health 0 must equal the body without it, and the stack
    must get no better as health falls. Two failing together are compared with each alone."""
    cases = [(10.0, COUCH), (4.5, UPRIGHT), (3.0, COUCH)]
    T = lambda mods, health=None: [hum.hold(hum.params(mods, health), g, th)['operate'] or 1e12 for g, th in cases]
    restore()
    full = T(STACK)
    zero_vs_removed, mono_viol, worst_zero = {}, 0, 0.0
    for m in STACK:
        without = T([x for x in STACK if x != m])
        dead = T(STACK, {m: 0.0})
        r = max(abs(a - b) / max(b, 1.0) for a, b in zip(dead, without))
        zero_vs_removed[m] = round(r, 4)
        worst_zero = max(worst_zero, r)
        prev = None
        for h in (0.0, 0.25, 0.5, 0.75, 1.0):
            cur = T(STACK, {m: h})
            if prev is not None and any(c < pv * (1 - 1e-6) for c, pv in zip(cur, prev)):
                mono_viol += 1
            prev = cur
    whole = [T(STACK, {m: h for m in STACK}) for h in (0.0, 0.25, 0.5, 0.75, 1.0)]
    whole_mono = all(all(b >= a * (1 - 1e-6) for a, b in zip(x, y)) for x, y in zip(whole, whole[1:]))
    whole_zero = max(abs(a - b) / max(b, 1.0) for a, b in zip(whole[0], T(())))
    # couplings are declared physiology: a working Burn Heart over-pressures vessels without the Vascular mod, so when one of a coupled
    # pair fails, losing the other too can be better than keeping it. Listed as a finding (an operating rule: switch the partner off).
    pair_viol = []
    for i, a in enumerate(STACK):
        for b in STACK[i + 1:]:
            ta, tb, tab = T(STACK, {a: 0.0}), T(STACK, {b: 0.0}), T(STACK, {a: 0.0, b: 0.0})
            if any(x > min(y, z) * (1 + 1e-6) for x, y, z in zip(tab, ta, tb)):
                pair_viol.append(f'{a}+{b}')
    return {'one_failed_vs_removed_worst_relative': round(worst_zero, 4), 'one_failed_vs_removed': zero_vs_removed,
            'single_mod_monotonic_violations': mono_viol, 'whole_stack_monotonic': whole_mono, 'whole_stack_at_zero_vs_natural': round(whole_zero, 4),
            'pairs_where_losing_both_beats_losing_one': pair_viol, 'stack_reference_s': [round(x, 1) for x in full]}


def audit_grid():
    """The pages read 'highest load held for a time' off a 48-point grid (1.25 to 40 G, log-interpolated). Against bisection on hold()
    directly; and where a reading sits on a grid edge, the page must not show the edge as a limit."""
    rows, worst, edge = [], 0.0, []
    for name, mods, posture in HEAD:
        env, p, th = hum.envelope(mods, posture), hum.params(mods), hum.POSTURES[posture]['theta_deg']
        for sec in (1.0, 10.0, 60.0, 600.0, 3600.0, 86400.0, 7 * 86400.0, 30 * 86400.0):
            g_grid = hum.longest_g(env, 'operate', sec)
            lo, hi = 1.0, 40.0
            if (hum.hold(p, hi, th)['operate'] or 1e12) >= sec:
                g_true = 40.0
            else:
                while hi - lo > 0.005:
                    mid = (lo + hi) / 2
                    lo, hi = (mid, hi) if (hum.hold(p, mid, th)['operate'] or 1e12) >= sec else (lo, mid)
                g_true = round(lo, 2)
            at_edge = g_grid is None or g_grid >= hum.G_GRID[-1] or g_grid <= hum.G_GRID[0]   # off the grid: below 1.25 G or 40 G and more
            if at_edge:
                edge.append(f'{name}@{int(sec)}s')
            else:
                worst = max(worst, abs(g_grid - g_true) / g_true)
            rows.append({'case': name, 'seconds': sec, 'grid_g': g_grid, 'direct_g': g_true, 'at_edge': at_edge})
    shown = [r for r in rows if r['seconds'] in (60.0, 3600.0, 86400.0) and not r['at_edge']]
    return {'worst_relative_inside': round(worst, 4), 'worst_relative_shown': round(max(abs(r['grid_g'] - r['direct_g']) / r['direct_g'] for r in shown), 4),
            'edge_cases': edge, 'rows': rows}


def inputs_hash():
    blob = json.dumps({'assume': ASSUME, 'human': hum.inputs_hash()}, sort_keys=True) + Path(__file__).read_text()
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def result(samples=None):
    if samples:
        ASSUME['samples'] = samples
    restore(); base = evaluate()
    levers, flips = tornado(base)
    bands, claims = monte_carlo()
    return {'contract': 'WF_HUMAN_SENSITIVITY', 'inputs_hash': inputs_hash(), 'assume': ASSUME, 'base': base,
            'bands': bands, 'claims': {k: {'base': base[k], 'share_true': claims[k], 'flipped_by_one_lever': flips[k]} for k in claims},
            'levers': levers,
            'audit': {'timestep': audit_timestep(), 'horizon': audit_horizon(), 'profile': audit_profile(), 'javascript': audit_javascript(),
                      'compression': audit_compression(), 'onset': audit_onset(), 'orientation': audit_orientation(),
                      'repeated': audit_repeated(), 'degraded': audit_degraded(), 'grid': audit_grid()}}


if __name__ == '__main__':
    r = result(int(sys.argv[1]) if len(sys.argv) > 1 else None)
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'sensitivity.json').write_text(json.dumps(r, indent=1) + '\n')
    print(json.dumps({'claims': r['claims'], 'audit': r['audit']}, indent=1))
