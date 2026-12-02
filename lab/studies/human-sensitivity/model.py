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
for (const [mods, posture, g] of job.holds) out.holds.push(M.hold(M.params(mods), g, D.postures[posture].theta_deg));
console.log(JSON.stringify(out));
'''


def audit_javascript():
    """The pages run web/engineering/human-model.js. The same holds in node against Python."""
    node = shutil.which('node')
    if not node:
        return {'ran': False, 'why': 'node not installed'}
    holds = [[list(m), p, g] for m, p in (((), 'couch'), ((), 'upright'), (STACK, 'couch'), (['breath'], 'couch')) for g in (1.5, 2.5, 4.0, 6.0, 9.0, 12.0, 18.0, 30.0)]
    job = {'holds': holds, 'profiles': [], 'profile': profile_emergency()}
    res = subprocess.run([node, '--input-type=module', '-e', JS, (ROOT / 'web/engineering/human-model.js').as_uri(),
                          str(ROOT / 'lab/studies/human-acceleration/results/human_g.json'), json.dumps(job)], capture_output=True, text=True, timeout=300)
    if res.returncode:
        return {'ran': False, 'why': res.stderr.strip()[-300:]}
    js = json.loads(res.stdout)
    restore(); w, causes, n = 0.0, 0, 0
    for (mods, posture, g), b in zip(holds, js['holds']):
        a = hum.hold(hum.params(mods), g, hum.POSTURES[posture]['theta_deg'])
        for k in ('operate', 'conscious', 'survive'):
            x, y = a[k], b.get(k)
            n += 1
            if (x is None) != (y is None):
                w = max(w, 1.0)
            elif x is not None:
                w = max(w, abs(x - y) / max(abs(x), 1.0))
        causes += a['cause'] != b.get('cause')
    return {'ran': True, 'holds_compared': len(holds), 'values_compared': n, 'worst_relative': round(w, 5), 'cause_mismatches': causes}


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
            'audit': {'timestep': audit_timestep(), 'horizon': audit_horizon(), 'profile': audit_profile(), 'javascript': audit_javascript()}}


if __name__ == '__main__':
    r = result(int(sys.argv[1]) if len(sys.argv) > 1 else None)
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'sensitivity.json').write_text(json.dumps(r, indent=1) + '\n')
    print(json.dumps({'claims': r['claims'], 'audit': r['audit']}, indent=1))
