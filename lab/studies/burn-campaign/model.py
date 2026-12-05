"""Project FORTRESS, FX-E10: when the first manoeuvre is not enough. One campaign of linked burns on the Fiji Drive ship.

One body lives through a sequence: hours of ordinary 1.5 G thrust, a committed 10 G emergency whose track update asks for more, a
3 G surge to make up the trajectory during which a hot-loop cell fails and has to be isolated by hand, and a second emergency
straight after. The strain carries from one event to the next (the body model of lab/studies/human-acceleration, unchanged).

The automation works: every burn the crew has committed is flown to the end whether the crew is conscious or not. What automation
cannot do here is new judgment (extend a burn when the track update shows the plan falls short, re-arm a second emergency, cut the
surge to keep the reaction-mass reserve) and hands-on work (isolate a failed coolant cell at its valve block: the PROTOTYPE layout
has no remote actuator there, a limited-automation choice that is named, not hidden). Each such task needs a crew member with
capability >= OPERATE_CAP, and the repair also needs the arms and an upright posture.

Drive numbers are the FDA Phase III CP1 working values (FD-S1 at constant jet power), IMPORTED as constants. Standard library only.
"""
import hashlib, importlib.util, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


fi = _load('first_ignition', 'lab/studies/first-ignition/model.py')
week, hum = fi.week, fi.hum

# FD-S1 reaction mass at constant jet power, departure mass (FDA Phase III CP1 f02bb7a, working values; IMPORTED)
FDA = {'reserve_t': 839.23, 'surge_3g_t_per_h': 708.10, 'emergency_10g_t_per_min': 131.13, 'ordinary_1p5g_t_per_6h': 1062.0,
       'source': 'FDA Phase III CP1 (claude/cloud/fiji-drive-architecture f02bb7a), FD-S1 modes at departure mass'}
COUCH, UPRIGHT, FLAT = 65.0, 0.0, 90.0
ONSET = 1.0                      # G/s, the ramp of every change of load (fortress-flight onset)

# The campaign (PROTOTYPE): each segment has a load, a posture, and the tasks that fall inside it. Times in seconds from its start.
CAMPAIGN = [
    {'seg': 'ordinary', 'what': 'Hours of thrust toward the corridor', 'g': 'ordinary', 'theta': COUCH, 's': 6 * 3600,
     'tasks': [{'id': 'inspect', 'at': 3 * 3600, 'dur': 3600, 'theta': UPRIGHT, 'arms': True, 'what': 'One hour of inspection on the feet'}]},
    {'seg': 'emergency1', 'what': 'Debris warning: committed 10 G emergency, 45 s', 'g': 10.0, 'theta': FLAT, 's': 45 + 30, 'hold': 45,
     'tasks': [{'id': 'extend', 'at': 40, 'dur': 3, 'within': 5, 'what': 'Track update near the end of the committed burn: 45 s falls short, extend to 60 s', 'extra_s': 15}]},
    {'seg': 'recover', 'what': 'Recovery at the base load, lying', 'g': 'base', 'theta': FLAT, 's': 20 * 60, 'tasks': []},
    {'seg': 'surge', 'what': '3 G surge to regain the trajectory', 'g': 3.0, 'theta': COUCH, 's': 3600,
     'tasks': [{'id': 'isolate', 'at': 20 * 60, 'dur': 10 * 60, 'within': 15 * 60, 'theta': UPRIGHT, 'arms': True,
                'what': 'A hot-loop cell fails: isolate it by hand at its valve block, on the feet'},
               {'id': 'trim', 'at': 45 * 60, 'dur': 5, 'what': 'Cut the surge at 45 min to keep the reserve for one more emergency'}]},
    {'seg': 'emergency2', 'what': 'Second warning: re-arm and fly a second 10 G emergency, 60 s', 'g': 10.0, 'theta': FLAT, 's': 60 + 30, 'hold': 60,
     'tasks': [{'id': 'rearm', 'at': 0, 'dur': 5, 'within': 30, 'what': 'Re-arm the emergency mode and confirm the new plan'}]},
]
# Two settings for the same campaign: a fresh crew on the designed ship (ordinary 1.5 G for 6 h, 0.5 G design load between events), and
# the same events on day 10 of the First Ignition candidate (lab/studies/first-ignition Csat), after nine days of working under the rising load.
SETTINGS = {
    'corridor': {'label': 'Fresh crew, designed ship', 'pre_days': 0, 'ordinary': 1.5, 'base': 0.5},
    'ignition_day10': {'label': 'Day 10 of the First Ignition runaway', 'pre_days': 9},
}
BODIES = {'natural': {'label': 'Natural crew', 'mods': [], 'health': {}},
          'stack': {'label': 'Full Burn Stack', 'mods': list(hum.MOD_ORDER), 'health': {}},
          'stack_heart_half': {'label': 'Stack, Burn Heart at half', 'mods': list(hum.MOD_ORDER), 'health': {'heart': 0.5}}}


def runaway_g(t):
    rows = fi.burn(fi.FDA['k_self_max'])['rows']
    for i in range(1, len(rows)):
        if rows[i][0] >= t:
            t0, g0_, _ = rows[i - 1]; t1, g1, _ = rows[i]
            return g0_ + (g1 - g0_) * (t - t0) / max(t1 - t0, 1e-9)
    return rows[-1][1]


def prelive(p, s, days, load, dt=60.0):
    """Live the working schedule of sustained-burn for `days` under load(t): the strain the crew brings to the campaign."""
    for _ in range(days):
        for blk in week.SCHEDULE:
            for _ in range(int(blk['h'] * 3600 / dt)):
                hum.step(p, s, load(s['t']), blk['theta'] if s['conscious'] else FLAT, dt)


def fly(body, setting='corridor', dt=0.5):
    """The campaign for one body. Returns the task ledger, the automation ledger, reaction mass and the body's state between events."""
    B, S = BODIES[body], SETTINGS[setting]; p, s = hum.params(B['mods'], B['health']), hum.new_state()
    if S['pre_days']:
        prelive(p, s, S['pre_days'], runaway_g)
        g_base = runaway_g(S['pre_days'] * 86400.0); levels = {'ordinary': g_base, 'base': g_base}
    else:
        levels = {'ordinary': S['ordinary'], 'base': S['base']}
    start = {'strain': round(max(s['F'].values()), 3), 'channel': max(s['F'], key=s['F'].get) if max(s['F'].values()) > 0 else None,
             'conscious': s['conscious'], 'g': round(levels['base'], 3)}
    g_now, t_abs, tasks, auto, segs, prop = levels['base'], 0.0, [], [], [], {'used_t': 0.0}
    lowest, harm = 1.0, 0.0
    for seg in CAMPAIGN:
        hold = seg.get('hold'); extra = 0.0; cut_at = None
        g_seg = levels.get(seg['g'], seg['g']) if isinstance(seg['g'], str) else seg['g']
        active = None; t = 0.0; seg_low = 1.0; n = int(seg['s'] / dt)
        pending = [dict(x) for x in seg['tasks']]
        for i in range(n):
            t = i * dt
            # the load: committed burns hold, then ramp down; surges cut by the trim task end early
            g_t = g_seg
            if hold is not None and t >= hold + extra:
                g_t = levels['base']
            if cut_at is not None and t >= cut_at:
                g_t = levels['base']
            step_g = ONSET * dt
            g_now = g_t if abs(g_t - g_now) <= step_g else g_now + step_g * (1 if g_t > g_now else -1)
            theta = seg['theta']
            for x in pending:                                    # a task in progress sets the posture
                if x.get('state') == 'doing' and 'theta' in x:
                    theta = x['theta']
            r = hum.step(p, s, max(g_now, 1e-9), theta if s['conscious'] else FLAT, dt)
            seg_low = min(seg_low, r['capability']); lowest = min(lowest, r['capability'])
            harm += dt if r['worst'] > week.RULES['harm_strain'] else 0.0
            able = s['conscious'] and r['capability'] >= hum.OPERATE_CAP
            for x in pending:
                st = x.get('state')
                if st is None and t >= x['at']:
                    x['state'] = 'waiting'; x['t0'] = t
                if x.get('state') == 'waiting':
                    late = t - x['t0'] > x.get('within', x['dur'] + 30)
                    if able and (not x.get('arms') or r['motor'] >= 0.5):
                        x['state'] = 'doing'; x['start'] = t; x['done_dur'] = 0.0
                    elif late:
                        x['state'] = 'failed'; x['why'] = 'no capable crew member in time'
                if x.get('state') == 'doing':
                    ok = able and (not x.get('arms') or r['motor'] >= 0.5)
                    if ok:
                        x['done_dur'] += dt
                        if x['done_dur'] >= x['dur']:
                            x['state'] = 'done'; x['end'] = t
                            if x['id'] == 'extend':
                                extra = x['extra_s']
                            if x['id'] == 'trim':
                                cut_at = t
                    else:
                        x['state'] = 'failed'; x['why'] = 'capability lost while doing it'; x['lost_at'] = t
        # what the automation did and what the missing judgment cost
        for x in pending:
            st = x.get('state', 'not reached')
            tasks.append({'seg': seg['seg'], 'id': x['id'], 'what': x['what'], 'state': 'done' if st == 'done' else 'failed',
                          'why': x.get('why'), 'at_s': round(t_abs + x['at'])})
        if hold is not None:
            burned = hold + extra
            auto.append({'seg': seg['seg'], 'what': f'flight computer flew the committed {hold} s at {seg["g"]:g} G' + (f' and the crew-commanded extension to {burned:g} s' if extra else ''),
                         'burn_s': burned})
            prop['used_t'] += FDA['emergency_10g_t_per_min'] * burned / 60.0
        elif seg['seg'] == 'surge':
            dur = (cut_at if cut_at is not None else seg['s'])
            prop['used_t'] += FDA['surge_3g_t_per_h'] * dur / 3600.0
            auto.append({'seg': 'surge', 'what': f'surge flown for {dur / 60:.0f} min' + (' (cut by the crew to keep the reserve)' if cut_at is not None else ' (nobody cut it: the reserve goes into the surge)'),
                         'burn_s': dur})
        segs.append({'seg': seg['seg'], 'lowest_capability': round(seg_low, 3), 'conscious_at_end': s['conscious'],
                     'strain_at_end': round(max(s['F'].values()), 3), 'channel': max(s['F'], key=s['F'].get)})
        t_abs += seg['s']
    # the consequences of each missing judgment (counted, not simulated further)
    done = {x['id']: x['state'] == 'done' for x in tasks}
    consequences = []
    if not done.get('extend'):
        consequences.append('first emergency ends at the committed 45 s: the track update said that falls short (the debris edge is reached)')
    if not done.get('isolate'):
        consequences.append('the failed hot-loop cell is not isolated: its neighbours overheat in turn and the surge must be cut by the flight computer on heat')
    if not done.get('trim'):
        consequences.append('the surge runs its full hour and leaves too little reserve for a second 10 G minute')
    if not done.get('rearm'):
        consequences.append('the second emergency is not re-armed: the flight computer keeps the ship on its last committed plan')
    reserve_left = FDA['reserve_t'] - prop['used_t']
    # when the plan is not enough again: what a third 10 G emergency would leave of this body, from the strain it now carries
    third = hum.hold(p, 10.0, FLAT, strain=dict(s['F']))
    fresh = hum.hold(p, 10.0, FLAT)
    after = {'work_10g_s': third['operate'], 'work_10g_fresh_s': fresh['operate'], 'conscious_10g_s': third['conscious'],
             'third_minute_t': FDA['emergency_10g_t_per_min'], 'reserve_allows_third': reserve_left >= FDA['emergency_10g_t_per_min']}
    return {'body': body, 'label': BODIES[body]['label'], 'setting': setting, 'start': start, 'tasks': tasks, 'automation': auto, 'segments': segs, 'lowest_capability': round(lowest, 3),
            'conscious': s['conscious'], 'alive': s['alive'], 'reserve_used_t': round(prop['used_t'], 1), 'reserve_left_t': round(reserve_left, 1),
            'tasks_done': sum(done.values()), 'tasks_total': len(done), 'consequences': consequences, 'harm_h': round(harm / 3600, 2),
            'strain_end': round(max(s['F'].values()), 3), 'channel_end': max(s['F'], key=s['F'].get), 'after': after}


def result():
    return {'study': 'burn-campaign', 'task': 'FX-E10', 'fda': FDA, 'campaign': CAMPAIGN, 'bodies': BODIES, 'operate_cap': hum.OPERATE_CAP,
            'settings': SETTINGS, 'runs': [fly(b, st) for st in SETTINGS for b in BODIES], 'inputs_hash': inputs_hash()}


def inputs_hash():
    h = hashlib.sha256(Path(__file__).read_bytes()); h.update(fi.inputs_hash().encode()); return h.hexdigest()[:16]


if __name__ == '__main__':
    r = result(); (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'campaign.json').write_text(json.dumps(r, indent=1) + '\n')
    for x in r['runs']:
        print(x['setting'], x['start'])
        print(f"{x['label']:28s} tasks {x['tasks_done']}/{x['tasks_total']} lowest cap {x['lowest_capability']:.2f} conscious {x['conscious']} reserve used {x['reserve_used_t']} t left {x['reserve_left_t']} t")
        for t in x['tasks']:
            print(f"     {t['id']:8s} {t['state']:7s} {t['why'] or ''}")
        for sg in x['segments']:
            print(f"     seg {sg['seg']:11s} low cap {sg['lowest_capability']:.2f} strain {sg['strain_at_end']:.3f} {sg['channel']} conscious {sg['conscious_at_end']}")
        print('     after', x['after'], 'harm h', x['harm_h'], 'strain', x['strain_end'], x['channel_end'])
        for c in x['consequences']:
            print('     !', c)
