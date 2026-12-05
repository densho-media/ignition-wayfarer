"""Project FORTRESS, FX-M5: the sustained burn as a working day, not a survival time.

Remaining conscious is not a successful multi-day burn. A crew under days of thrust has to sleep, eat, keep watch, move through
the ship and repair it, every day, without the strain growing from one day to the next. This study runs the same body model as
the pages (lab/studies/human-acceleration/model.py, step()) through a daily schedule and keeps four verdicts apart:

  SURVIVES     alive at the end of the period;
  CONSCIOUS    never lost consciousness;
  OPERATIONAL  every day: watch and maintenance done at capability >= OPERATE_CAP, arms usable for maintenance and meals;
  SUSTAINABLE  operational, sleep restorative every night, the strain carried into each morning not growing, no hours in the
               strain range treated here as tissue harm.

Nothing here changes the body model; the schedule, the thresholds and the harm proxy are this study's PROTOTYPE choices (named in
SCHEDULE and RULES). Standard library only.
"""
import hashlib, importlib.util, json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


hum = _load('human_acceleration', 'lab/studies/human-acceleration/model.py')

# The working day under thrust (ESTIMATE, from submarine and ISS practice: one 8 h sleep, one watch, a maintenance slot, the rest
# for meals, hygiene and exercise). theta: 0 upright on the feet, 90 lying on the back; the watch is flown in the couch.
SCHEDULE = [
    {'block': 'sleep', 'h': 8.0, 'theta': 90.0, 'what': 'sleep, couch flat'},
    {'block': 'watch', 'h': 8.0, 'theta': 65.0, 'what': 'watch in the couch, reclined 65 degrees', 'needs_cap': True},
    {'block': 'maintenance', 'h': 2.0, 'theta': 0.0, 'what': 'inspection and repair on the feet', 'needs_cap': True, 'needs_arms': True},
    {'block': 'living', 'h': 6.0, 'theta': 45.0, 'what': 'meals, hygiene, exercise, half reclined', 'needs_arms': True},
]
RULES = {
    'done_share': 0.95,      # a block counts as done when at least this share of its time meets its need (PROTOTYPE)
    'arms': 0.5,             # arm use (the model's motor read-out) needed to work with tools or eat unaided (ESTIMATE)
    'harm_strain': 0.5,      # strain above which hours are counted as a tissue-harm proxy (ESTIMATE: no data above 2 G for days)
    'growth_tol': 0.01,      # morning strain growth per day still treated as steady (PROTOTYPE)
    'sleep_rising': 0.0,     # sleep is restorative when no channel gains strain at any time of the night (each one falls or stays at zero)
}
BODIES = {
    'natural': {'label': 'Natural body', 'mods': [], 'health': {}},
    'stack': {'label': 'Full Burn Stack', 'mods': list(hum.MOD_ORDER), 'health': {}},
    'stack_heart_half': {'label': 'Stack, Burn Heart at half', 'mods': list(hum.MOD_ORDER), 'health': {'heart': 0.5}},
    'stack_no_breath': {'label': 'Stack, Breath failed', 'mods': list(hum.MOD_ORDER), 'health': {'breath': 0.0}},
}
LOADS = [1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 3.5, 4.0]
DAYS = 7
DT = 20.0
COMPRESSION = 7200.0         # the page plays a day in 12 s (time compression, labelled where shown)


PASSENGER = [{'block': 'sleep', 'h': 24.0, 'theta': 90.0, 'what': 'lying flat all day, no work'}]


def run(body, g, days=DAYS, dt=DT, schedule=None):
    # g is a steady load in G, or a function of time in seconds (a burn whose load rises as the tanks empty)
    """One body at a steady load g for `days`, living the schedule (SCHEDULE unless given). A crew member who loses consciousness
    is laid flat for the rest of the period (the crew or the flight computer does it), so survival is still followed.
    Returns the day rows and the four verdicts."""
    b, schedule = BODIES[body], schedule or SCHEDULE
    load = g if callable(g) else (lambda t, g=g: g)
    p, s = hum.params(b['mods'], b['health']), hum.new_state()
    rows, alive, conscious, loc = [], True, True, None
    for d in range(days):
        morning = dict(s['F'])
        day = {'day': d + 1, 'blocks': {}}
        for blk in schedule:
            n = int(round(blk['h'] * 3600 / dt))
            ok_cap = ok_arms = 0
            cap_sum = sat_min = hr_max = 0.0; sat_min = 100.0
            start = sum(s['F'].values()); rising = 0; harm = 0.0
            for _ in range(n):
                before = dict(s['F'])
                r = hum.step(p, s, load(s['t']), blk['theta'] if conscious else 90.0, dt)
                cap_sum += r['capability']; sat_min = min(sat_min, r['sat']); hr_max = max(hr_max, r['hr'])
                ok_cap += r['capability'] >= hum.OPERATE_CAP and s['conscious']
                ok_arms += r['motor'] >= RULES['arms'] and s['conscious']
                rising += any(s['F'][k] > before[k] + 1e-12 for k in before)
                if r['worst'] > RULES['harm_strain']:
                    harm += dt
                if conscious and not s['conscious']:
                    loc = {'day': d + 1, 'block': blk['block'], 'cause': r['cause'], 'hour': round(s['t'] / 3600.0, 1)}
                conscious = conscious and s['conscious']; alive = alive and s['alive']
            done = (not blk.get('needs_cap') or ok_cap >= RULES['done_share'] * n) and (not blk.get('needs_arms') or ok_arms >= RULES['done_share'] * n)
            day['blocks'][blk['block']] = {'done': bool(done and conscious), 'capability': round(cap_sum / n, 3), 'sat_min': round(sat_min, 1),
                                           'hr_max': round(hr_max), 'strain_change': round(sum(s['F'].values()) - start, 4),
                                           'rising_share': round(rising / n, 3), 'harm_h': round(harm / 3600, 2)}
        day['sleep_restorative'] = day['blocks']['sleep']['rising_share'] <= RULES['sleep_rising']
        day['operational'] = all(v['done'] for v in day['blocks'].values())
        day['harm_h'] = round(sum(v['harm_h'] for v in day['blocks'].values()), 2)
        day['morning_strain'] = round(max(morning.values()), 4)
        day['evening_strain'] = round(max(s['F'].values()), 4)
        day['channel'] = max(s['F'], key=s['F'].get) if max(s['F'].values()) > 0 else None
        day['g'] = round(load(s['t']), 3)
        day['energy_kcal'] = round(hum.DAY_ENERGY['rest_kcal'] + hum.DAY_ENERGY['activity_kcal_1g'] * day['g'] * 8.0 / 16.0)
        rows.append(day)
    return {'body': body, 'g': g if not callable(g) else None, 'days': days, 'rows': rows, 'lost_consciousness': loc, **verdicts(rows, alive, conscious, days)}


def verdicts(rows, alive, conscious, days):
    lived = conscious
    operational = lived and all(r['operational'] for r in rows)
    mornings = [r['morning_strain'] for r in rows] + [rows[-1]['evening_strain']]
    growth = (mornings[-1] - mornings[1]) / max(1, len(mornings) - 2) if len(mornings) > 2 else 0.0
    steady = growth <= RULES['growth_tol']
    restful = all(r['sleep_restorative'] for r in rows)
    harmless = all(r['harm_h'] == 0 for r in rows)
    sustainable = operational and steady and restful and harmless
    # where the strain is still growing, the day on which it would reach the voluntary endpoint at the same rate (a projection)
    ends = None
    if growth > 1e-6 and lived:
        ends = round(len(rows) + (1.0 - mornings[-1]) / growth, 1)
    level = 'SUSTAINABLE' if sustainable else 'OPERATIONAL' if operational else 'CONSCIOUS' if lived else 'SURVIVES' if alive else 'DOES NOT SURVIVE'
    why = [] if sustainable else [w for w, bad in (
        ('loses consciousness', not lived), ('cannot do the work', lived and not operational), ('sleep does not restore', not restful),
        ('strain grows day by day', not steady), ('hours in the harm range', not harmless)) if bad]
    return {'verdict': level, 'survives': alive, 'conscious': lived, 'operational': operational, 'sleep_restorative': restful,
            'strain_growth_per_day': round(growth, 4), 'harm_h': round(sum(r['harm_h'] for r in rows), 2), 'projected_end_day': ends, 'why': why}


def limits(body, days=DAYS):
    """The highest steady load (to 0.05 G) at which each verdict still holds for `days`."""
    out = {}
    for key in ('passenger', 'conscious', 'operational', 'sustainable'):
        lo, hi = 1.0, 8.0
        if not _holds(body, lo, key, days):
            out[key] = None; continue
        while hi - lo > 0.05:
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if _holds(body, mid, key, days) else (lo, mid)
        out[key] = round(lo, 2)
    return out


def _holds(body, g, key, days):
    r = run(body, g, days, dt=60.0, schedule=PASSENGER if key == 'passenger' else None)
    return r['conscious'] if key == 'passenger' else r['verdict'] == 'SUSTAINABLE' if key == 'sustainable' else r[key]


def result():
    grid = [run(b, g) for b in BODIES for g in LOADS]
    slim = [{k: v for k, v in r.items() if k != 'rows'} | {'rows': [{k: d[k] for k in ('day', 'operational', 'sleep_restorative', 'harm_h',
            'morning_strain', 'evening_strain', 'channel')} | {'blocks': d['blocks']} for d in r['rows']]} for r in grid]
    return {'study': 'sustained-burn', 'task': 'FX-M5', 'schedule': SCHEDULE, 'passenger': PASSENGER, 'rules': RULES, 'bodies': BODIES, 'loads': LOADS, 'days': DAYS,
            'dt_s': DT, 'compression': COMPRESSION, 'operate_cap': hum.OPERATE_CAP, 'grid': slim,
            'limits': {b: limits(b) for b in BODIES}, 'not_modelled': {k: v for k, v in hum.NOT_MODELLED.items() if k not in ('sleep', 'injury')} | {
                'sleep': 'Sleep is modelled only as eight hours lying flat during which the strain must not rise; sleep quality, arousal and '
                         'breathing during sleep are not modelled.',
                'injury': 'Harm is a proxy: hours spent above a strain of 0.5. No data exist for tissue injury after days above 2 G.'},
            'inputs_hash': inputs_hash()}


def inputs_hash():
    h = hashlib.sha256()
    for f in (Path(__file__), ROOT / 'lab/studies/human-acceleration/model.py'):
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    res = result()
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'sustained.json').write_text(json.dumps(res, indent=1) + '\n')
    for r in res['grid']:
        print(f"{r['body']:18s} {r['g']:4.2f} G  {r['verdict']:12s} growth {r['strain_growth_per_day']:+.3f}/d harm {r['harm_h']:6.1f} h  end~{r['projected_end_day']}  {', '.join(r['why'])}")
    print(json.dumps(res['limits'], indent=1))
