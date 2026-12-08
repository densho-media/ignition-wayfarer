"""engineering/human-g/: Human limits, the first FORTRESS page (lab/studies/human-acceleration, web/engineering/human-g.js).

The natural human's acceleration envelope beside the Burn Stack's. Every number is written into the page from the study's result
(site.py --json), so the page reads without JavaScript; the script redraws the chart and flies the runs from the same parameters.
"""
import json
from html import escape as esc
from pathlib import Path

LAB = Path(__file__).resolve().parents[1] / 'lab' / 'studies'


# What was actually read behind each measured anchor (FX-M1 evidence ledger); keys match ANCHORS checked in the model.
CHECKED = {'original': 'Original report read', 'secondary': 'Read in a review that prints the number',
           'abstract': 'Abstract read', 'search': 'Search excerpt only', 'recalled': 'Not re-read'}

def sensitivity_html():
    """The uncertainty bands of lab/studies/human-sensitivity (read only): each headline with the range it kept when every
    estimated number was moved at once, and the statements of the page with the share of cases in which they held."""
    f = LAB / 'human-sensitivity' / 'results' / 'sensitivity.json'
    if not f.exists():
        return ''
    r = json.loads(f.read_text()); b, base, n = r['bands'], r['base'], r['assume']['samples']
    rows = ''
    for key, label in (('natural_couch', 'Natural, lying'), ('natural_upright', 'Natural, upright'), ('stack_couch', 'Full Burn Stack, lying'), ('stack_upright', 'Full Burn Stack, upright')):
        cells = ''
        for t in ('60s', '1h', '7d'):
            v = b[f'{key}.op_{t}']; lo = 'below 1.25' if v['none'] > 0.05 * n else f"{v['p05']:.1f}"
            cells += f"<td><b>{base[f'{key}.op_{t}']:.1f} G</b><br><span class=\"meta\">{lo} to {v['p95']:.1f}</span></td>"
        rows += f'<tr><td>{label}</td>{cells}</tr>'
    names = (('natural_works_through_10g_60s', 'A natural crew can keep working through a 10 G emergency minute'),
             ('natural_awake_through_10g_60s', 'A natural crew stays conscious through it, lying down'),
             ('stack_works_through_10g_60s', 'A full Burn Stack crew keeps working through it'),
             ('natural_works_1p5g_days_lying', 'A natural crew can lie through a week at 1.5 G'),
             ('stack_works_3g_days_lying', 'A full Burn Stack crew can lie through a week at 3 G'),
             ('breathing_fails_first_at_6g', 'At 6 G lying down, breathing is the first thing to fail'),
             ('breath_mod_moves_the_limit_at_6g', 'The Breath Mod moves that limit to another body system'))
    claims = ''.join(f"<tr><td>{txt}</td><td>{'yes' if r['claims']['claim.' + k]['base'] else 'no'}</td><td>{round(100 * (r['claims']['claim.' + k]['share_true'] if r['claims']['claim.' + k]['base'] else 1 - r['claims']['claim.' + k]['share_true']))} %</td></tr>" for k, txt in names)
    a = r['audit']
    return f'''<details open><summary>How wide the uncertainty is</summary>
<p>Every estimated number in the model was moved at once, {n} times, inside ranges we judged plausible (the six unmeasured body clocks by a factor of three either way). The table gives the reference value and the range that 90 % of those cases stayed in. The ranges are our judgment, not measured error bars.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Can keep working</th><th>for 1 minute</th><th>for 1 hour</th><th>for 7 days</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>The short limits depend mostly on what counts as "able to work"; the week-long limits depend on the unmeasured clocks. Whether an unmodified person can spend a week on their feet above 1.25 G is not settled by this model.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Statement on this site</th><th>Reference model</th><th>Same answer in</th></tr></thead><tbody>{claims}</tbody></table></div>
<p class="meta">Arithmetic check: the page's model and the reference model agree on {a['javascript'].get('values_compared', 0)} compared values (largest difference {a['javascript'].get('worst_relative', 0):.1%}); a four times finer time step changes a limit by at most {a['timestep']['0.1']:.0%}; the sped-up clocks of the runs report the same limits within {max(a['compression']['burn_worst_relative'], a['compression']['ride_worst_relative']):.0%}; a failed Burnmod gives exactly the body without it. This checks the arithmetic, not the physiology. One known gap: sitting up, a sudden onset costs this model {a['onset']['gor_minus_ror_natural_upright_g']:.1f} G of tolerance against about 1 G in centrifuge runs, so fast-onset limits upright are optimistic.</p></details>'''



SYSTEM_WORD = {'breath': 'lungs', 'heart': 'heart', 'vascular': 'vessels', 'web': 'tendons', 'bone': 'bone', 'metabolic': 'energy', 'neural': 'nerves'}


def living_html(d):
    """FX-M3: living under load day by day, each quantity apart (model.day_ledger), and what the model does not cover."""
    L = d['living']; who = {'natural': 'Natural human', 'stack': 'Full Burn Stack'}
    def row(c):
        r1, rn = c['rows'][0], c['rows'][-1]
        pct = lambda v: '' if v is None else f'{100 * v:.0f} %'
        end = 'lived through' if rn['conscious'] else f'<b>ends on day {rn["day"]}</b>'
        return (f'<tr><td>{who[c["who"]]}, {c["g"]:g} G, {c["upright_h"]} h a day on the feet</td><td class="num">{r1["worked_h"]:g} of {c["upright_h"]} h</td>'
                f'<td class="num">{pct(r1["capability"])} to {pct(rn["capability"])}</td><td class="num">{pct(r1["cognitive"])}</td><td class="num">{pct(r1["physical"])}</td>'
                f'<td class="num">{100 * r1["carried_strain"]:.0f} % to {100 * rn["carried_strain"]:.0f} % ({SYSTEM_WORD.get(rn["carried_channel"], rn["carried_channel"])})</td>'
                f'<td class="num">{r1["energy_kcal"]:,}</td><td>{end}</td></tr>')
    rows = ''.join(row(c) for c in L['cases'])
    nm = ''.join(f'<li><b>{esc(k.capitalize())}.</b> {esc(v)}</li>' for k, v in L['not_modelled'].items())
    return f'''<section id="living"><h2>Living under load, counted separately</h2>
<p>Staying conscious is not the same as working, and working today is not the same as working all week. For a steady load held for
  {L["cases"][0]["days"]} days the model keeps each part apart: the working hours in which the body can still do essential tasks (capability at least
  {100 * L["operate_cap"]:.0f} %), how well it thinks and moves while working, the strain still carried when the next working day starts (recovery
  that a night lying down did not finish), and the food energy the day costs.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Body and day</th><th>Hours worked, day 1</th><th>Capability, day 1 to last</th><th>Thinking</th><th>Arms</th>
<th>Strain carried into the next day, first to last</th><th>kcal a day</th><th>Over {L["cases"][0]["days"]} days</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>Strain that grows from day to day is fatigue the body is not clearing; where it grows, a longer stay reaches the limit.
  {cls("ESTIMATE")} energy: {esc(L["energy"]["basis"])}</p>
<details><summary>What this model does not count</summary><ul>{nm}</ul></details></section>'''

def week_data():
    """FX-M5: the working week under thrust (lab/studies/sustained-burn, read only): schedule, rules, bodies, limits and verdicts."""
    f = LAB / 'sustained-burn' / 'results' / 'sustained.json'
    if not f.exists():
        return None
    r = json.loads(f.read_text())
    keep = {k: r[k] for k in ('schedule', 'passenger', 'rules', 'bodies', 'loads', 'days', 'dt_s', 'compression', 'operate_cap', 'limits', 'not_modelled')}
    keep['grid'] = [{k: x[k] for k in ('body', 'g', 'verdict', 'why', 'lost_consciousness', 'strain_growth_per_day', 'harm_h')} for x in r['grid']]
    return keep


VERDICT_WORD = {'SUSTAINABLE': 'Sustainable', 'OPERATIONAL': 'Works, not sustainable', 'CONSCIOUS': 'Conscious, cannot work',
                'SURVIVES': 'Survives, loses consciousness', 'DOES NOT SURVIVE': 'Does not survive'}


def week_html(W):
    """FX-M5: four verdicts kept apart, the limits table, and the week player (web/engineering/week.js)."""
    if not W:
        return ''
    g = lambda v: 'below 1.0' if v is None else f'{v:.2f} G'
    lim = ''.join(f'<tr><td>{esc(W["bodies"][b]["label"])}</td>' + ''.join(f'<td class="num">{g(L[k])}</td>' for k in ('passenger', 'conscious', 'operational', 'sustainable')) + '</tr>'
                  for b, L in W['limits'].items())
    at = lambda b, x: next(r for r in W['grid'] if r['body'] == b and r['g'] == x)
    cells = lambda x: ''.join(f'<td>{VERDICT_WORD[at(b, x)["verdict"]]}</td>' for b in W['bodies'])
    grid = ''.join(f'<tr><td>{x:g} G</td>{cells(x)}</tr>' for x in (1.25, 1.5, 2.0, 3.0, 3.5))
    sched = ''.join(f'<li><b>{b["h"]:g} h {esc(b["block"])}</b>: {esc(b["what"])}</li>' for b in W['schedule'])
    bodies = ''.join(f'<option value="{b}"{" selected" if b == "natural" else ""}>{esc(B["label"])}</option>' for b, B in W['bodies'].items())
    nm = ''.join(f'<li><b>{esc(k.capitalize())}.</b> {esc(v)}</li>' for k, v in W['not_modelled'].items())
    nat, st = W['limits']['natural'], W['limits']['stack']
    return f'''<section id="week"><h2>A working week under thrust</h2>
<p><b>Conscious is not the same as able to keep going.</b> A crew under days of thrust must sleep, eat, keep watch and repair the ship every day, and wake up no more
  tired than the day before. The same body model lives through a {W["days"]}-day schedule and four verdicts are kept apart: it <b>survives</b>, it stays <b>conscious</b>,
  it does the day's <b>work</b>, and the week is <b>sustainable</b> (sleep restores every body system, the strain carried into each morning does not grow, no hours in the strain range counted as harm).</p>
<p>A natural crew lies through a week at {g(nat["passenger"])} as passengers, keeps working to {g(nat["operational"])}, and can keep it up at {g(nat["sustainable"])}. With the full Burn Stack those become
  {g(st["passenger"])}, {g(st["operational"])} and {g(st["sustainable"])}: a 1.5 G cruise needs the stack, and so does a crew that has to work through 3 G for days.</p>
<div class="hg-week" id="wk">
<div class="wk-controls"><label>Body <select id="wk-body">{bodies}</select></label>
<label>Load <input type="range" id="wk-g" min="1" max="4" step="0.25" value="1.5"><output id="wk-g-out">1.5 G</output></label>
<button class="button" id="wk-play" type="button">Live the week</button> <button class="button secondary" id="wk-skip" type="button">Skip to the verdict</button></div>
<p class="meta" id="wk-clock">Time compressed: one day plays in {86400 / W["compression"]:g} s ({W["compression"]:,.0f} times faster).</p>
<canvas id="wk-canvas" width="720" height="220" role="img" aria-label="Strain carried by the body over the week, with the daily schedule"></canvas>
<div id="wk-now" aria-live="polite"></div><ol id="wk-ladder" class="wk-ladder"></ol></div>
<div class="scroll" tabindex="0"><table><thead><tr><th>Highest steady load for {W["days"]} days</th><th>Lying as a passenger</th><th>Conscious, working the schedule</th><th>Doing the work</th><th>Sustainable</th></tr></thead><tbody>{lim}</tbody></table></div>
<div class="scroll" tabindex="0"><table><thead><tr><th>Load, {W["days"]} days</th>{"".join(f"<th>{esc(B['label'])}</th>" for B in W["bodies"].values())}</tr></thead><tbody>{grid}</tbody></table></div>
<p class="meta">In this model the work stops when consciousness does: capability falls with strain but stays above the working threshold until a body system reaches its endpoint.
  The gaps that matter are between lying still and working (posture), and between working and keeping it up (sleep and recovery). {cls("ESTIMATE")} the schedule and every threshold are this study's choices;
  the body clocks behind them are estimated beyond the data (see the uncertainty section).</p>
<details><summary>The day, and what is not counted</summary><ul>{sched}</ul><ul>{nm}</ul></details></section>'''


def ship_data():
    """The flight chapter's numbers, from the FORTRESS ship studies' committed results (read only, like every lab result)."""
    env = json.loads((LAB / 'fortress-envelopes' / 'results' / 'envelopes.json').read_text())
    man = json.loads((LAB / 'fortress-manoeuvre' / 'results' / 'manoeuvre.json').read_text())
    pro = json.loads((LAB / 'fortress-propulsion' / 'results' / 'propulsion.json').read_text())
    r, b, lead = man['ramp_s'], man['assume']['cruise_g'], 8.0

    def prof(g, hold):
        return [[0, b], [lead, b], [lead + r, g], [lead + r + hold, g], [lead + 2 * r + hold, b], [lead + 2 * r + hold + 20, b]]

    def phases(hold):
        return [[lead, 'Cruise burn'], [lead + r, 'Thrust ramps up'], [lead + r + hold, 'Holding the load'], [lead + 2 * r + hold, 'Thrust ramps down'], [1e9, 'Cruise burn']]
    d = man['dodge']
    mans = [
        {'id': 'emergency', 'name': 'Emergency: 10 G for one minute', 'g': 10.0, 'hold_s': 60.0,
         'note': f'With the quarter turn before it, the side-step takes {d["total_s"]:.0f} s. At cruise speed the ship covers {d["warning_km"]:,.0f} km in that time, so this is a manoeuvre for the ends of the journey.'},
        {'id': 'surge5', 'name': 'Surge: 5 G for ten minutes', 'g': 5.0, 'hold_s': 600.0, 'note': 'A hard course change near a station or a planet.'},
        {'id': 'surge3', 'name': 'Surge: 3 G for one hour', 'g': 3.0, 'hold_s': 3600.0, 'note': 'The longest surge of the doctrine: it turns the course at cruise speed by 1.3 degrees.'},
    ]
    for m in mans:
        m['profile'] = prof(m['g'], m['hold_s']); m['phases'] = phases(m['hold_s'])
    return {'mass_kg': env['masses_kg']['main_departure'], 'end_kg': env['masses_kg']['main_burnout'], 'config': env['ship']['config'],
            'research_kg': env['masses_kg']['wsi_departure'], 'thrust_N': env['drive']['thrust_N'],
            've': env['ship']['ve'], 'jet_power_W': env['drive']['jet_power_W'],
            'design_thrust_N': env['ship']['design_thrust_N'], 'proof_g': 10.0, 'base_g': b, 'manoeuvres': mans,
            'check': {'profile': man['crew'], 'lead_s': 10.0, 'ramp_s': r, 'hold_s': man['emergency']['hold_s'], 'g': man['emergency']['g']},
            'cruise': [{k: c[k] for k in ('burn', 'days', 'g_start', 'g_end', 'limit_natural_8h', 'limit_stack_8h')} for c in pro['cruise']],
            'gap': env['gaps']['main_departure'], 'envelopes': env['envelopes']['main_departure'], 'turn_s': d['turn_s']}

HEAD = '''
<link rel="stylesheet" href="../ignition.css">
<link rel="stylesheet" href="../human-g.css">
<script type="module" src="../human-g.js"></script>
<script type="module" src="../week.js"></script>'''
KEEP = ('study', 'version', 'body', 'channels', 'order', 'mods', 'mod_order', 'couplings', 'metabolic_load', 'equipment', 'postures', 'g_grid', 'const',
        'targets', 'anchors', 'checks', 'headline')


def production_couch():
    """XP-2: the production FX-C1 couch (src/wayfarer/acceleration_couch.py, [acceleration_couch]) in its BURN pose, as the first-person
    stations draw it: every part as kind, centre, size and its three unit axes (couch frame: x across, y out of the backrest, z head to
    feet), the occupant's eye and joints, the display arch and the trunnion axis. None when the module or the spec cannot be read."""
    import math
    try:
        import acceleration_couch as A
        import habitat_interior as hi
        import spec
        s = spec.load()[0]
    except Exception:
        return None
    b = next((q for f in s['sector_whitebox']['functions'] for q in hi.zones(s, f) if q['zone'] == 'burn_couch'), None)
    if b is None:
        return None
    kinds = {p[0]: p[1] for p in A.PARTS}
    sub = lambda p, q: [p[k] - q[k] for k in range(3)]
    parts = []
    for name, m, c in A.couch(s, 'burn', b['max'][0] - b['min'][0], b['max'][2] - b['min'][2]):
        e = [sub(c[i], c[0]) for i in (4, 2, 1)]; L = [math.sqrt(sum(v * v for v in x)) for x in e]
        kind = kinds.get(name, 'box'); size = L if kind == 'box' else [L[0] / 2, L[1], L[2] / 2] if kind == 'cyl' else [x / 2 for x in L]
        parts.append({'name': name, 'kind': kind, 'mat': m, 'pos': [round(sum(p[k] for p in c) / 8, 4) for k in range(3)],
                      'size': [round(x, 4) for x in size], 'axes': [[round(v / l, 5) for v in x] for x, l in zip(e, L)]})
    j = A.body(s); arch = next(p for p in parts if p['name'] == 'Arch_Panel'); tr = next(p for p in parts if p['name'] == 'Trunnion_1')
    grip = next(p for p in parts if p['name'] == 'Stick_Grip_1')
    return {'source': 'src/wayfarer/acceleration_couch.py BURN pose', 'parts': parts, 'eye': list(A.eye(s)),
            'joints': {k: [round(v, 4) for v in j[k]] for k in ('hip', 'knee', 'ankle', 'toe', 'head')}, 'grip': [abs(grip['pos'][0])] + grip['pos'][1:],
            'arch': {'pos': arch['pos'], 'axes': arch['axes'], 'size': arch['size'][:2]}, 'trunnion_yz': tr['pos'][1:],
            'burn_slide_m': round(A.burn_slide(s), 3)}


def cls(c):
    return f'<span class="cls {c}">{c}</span>'


def build(e, d, out_dir, revision, built, page):
    out_dir.mkdir(parents=True, exist_ok=True)
    keep = {k: d[k] for k in KEEP}
    keep['envelopes'] = {k: v for k, v in d['envelopes'].items() if k.endswith(':0')}      # the natural reference; the rest is computed live
    S = keep['ship'] = ship_data()
    W = week_data()
    if W:
        keep['week'] = W
    sens = LAB / 'human-sensitivity' / 'results' / 'sensitivity.json'
    if sens.exists():
        keep['bands'] = {k: {'p05': v['p05'], 'p95': v['p95']} for k, v in json.loads(sens.read_text())['bands'].items() if '.op_' in k}
    cf = LAB / 'acceleration-couch' / 'results' / 'couch.json'
    if cf.exists():                     # FX-C1: the acceleration couch, the same part list the Blender variant draws (read only)
        C = json.loads(cf.read_text())
        keep['couch'] = {'parts': C['parts'], 'eye': C['eye'], 'trim_deg': C['orientation']['emergency_trim_deg'] - 90,
                         'bands': C['head_limbs']['bands'], 'items': [{'item': i['item'], 'verdict': i['verdict']} for i in C['items']],
                         'warning_s': round(C['entry_recovery']['warning_needed_s']), 'turn_g': round(C['head_limbs']['turn_30deg_max_g'], 1)}
        P = production_couch()          # XP-2: the stations draw the production couch the ship carries, not the study's
        if P:
            keep['couch'].update(P)
    # the doctrine as a staircase: emergency, the two surges (the manoeuvres flown on this page), then the cruise burns of the propulsion study
    keep['regimes'] = [{'g': m['g'], 't_s': m['hold_s']} for m in S['manoeuvres']] + [{'g': max(c['g_end'] for c in S['cruise']), 't_s': 86400.0 * sum(c['days'] for c in S['cruise'])}]
    (out_dir / 'human_g.json').write_text(json.dumps(keep, separators=(',', ':')))
    H, T, B = d['headline'], d['targets'], d['body']
    g = lambda v: 'below 1.25' if v is None else f'{v:.1f}'
    nc, sc, nu, su = H['couch:natural'], H['couch:stack'], H['upright:natural'], H['upright:stack']
    col = 1060 * 9.80665 * B['h_heart_eye_m'] / 133.322
    mods = ''.join(f'<li><label><input type="checkbox" value="{m}"><span>{esc(M["name"])}<small>{esc(M["source"].split(" (")[0])} · Y{M["year"]}</small></span></label></li>'
                   for m, M in ((m, d['mods'][m]) for m in d['mod_order']))
    ladder = ''.join(f'<tr><td>{"Natural human" if not r["mods"] else "+ " + esc(d["mods"][r["mods"][-1]]["name"])}</td><td class="num">{g(r["couch_60s"])}</td>'
                     f'<td class="num">{g(r["couch_7d"])}</td><td class="num">{g(r["upright_1h"])}</td><td class="num">{g(r["upright_7d"])}</td>'
                     f'<td>{esc(d["channels"][r["first_limit_3g"]]["limit"]) if r["first_limit_3g"] else "none within 60 days"}</td></tr>' for r in d['ladder'])
    duty = ''.join(f'<tr><td>{r["upright_h"]} h</td>' + ''.join(f'<td class="num">{x["limit_g"]:.1f} G</td>' for x in d['duty']['rows'] if x['upright_h'] == r['upright_h']) + '</tr>'
                   for r in d['duty']['rows'] if r['who'] == 'natural')
    modrows = ''.join(f'<tr><td><b>{esc(M["name"])}</b><br><span class="meta">{esc(M["canon"])} · {esc(M["source"])} · about Y{M["year"]}</span></td><td>{esc(M["solves"])}</td>'
                      f'<td>{esc(M["how"])}</td><td>{esc(M["analogue"])}</td><td>{esc(M["cost"])}</td></tr>' for M in (d['mods'][m] for m in d['mod_order']))
    sens = sensitivity_html()
    chan = ''.join(f'<tr><td>{esc(c["limit"])}</td><td>{cls(c["cls"])}</td><td>{esc(c["basis"])}</td></tr>' for c in d['channels'].values())
    anchors = ''.join(f'<tr><td>{esc(a["axis"])}</td><td class="num">{a["g"]:g} G</td><td class="num">{"" if a["t_s"] is None else (f"{a['t_s']:g} s" if a["t_s"] < 600 else f"{round(a['t_s'] / 60):g} min" if a["t_s"] < 7200 else f"{a['t_s'] / 3600:g} h")}</td>'
                      f'<td>{esc(a["what"])}</td><td>{esc(a["source"])}</td><td>{esc(CHECKED[a["checked"]])}{": " + esc(a["read"]) if a.get("read") else ""}</td></tr>' for a in d['anchors'])
    deltas = ''.join(f'<tr><td><code>{x["id"]}</code> {esc(d["mods"][x["mod"]]["name"])}</td><td>{esc(x["quantity"])}</td><td>{esc(x["baseline"])}</td><td>{esc(x["required"])}</td>'
                     f'<td>{esc(x["adopted"])}</td></tr><tr><td></td><td colspan="4" class="meta">{esc(x["note"])}</td></tr>' for x in d['deltas'])
    mans = ''.join(f'<option value="{i}">{esc(m["name"])}</option>' for i, m in enumerate(S['manoeuvres']))
    cruise = ''.join(f'<tr><td>{c["burn"]}</td><td class="num">{c["days"]:.1f}</td><td class="num">{c["g_start"]:.2f} to {c["g_end"]:.2f} G</td><td class="num">{c["limit_natural_8h"]:.2f} G</td><td class="num">{c["limit_stack_8h"]:.2f} G</td></tr>' for c in S['cruise'])
    E3 = S['gap']['sustained_3g']; E10 = S['gap']['emergency_10g_60s']
    living = living_html(d) + week_html(W)
    coup = ''.join(f'<li><b>{esc(d["mods"][c["has"]]["name"])}</b> without <b>{esc(d["mods"][c["lacks"]]["name"])}</b>: {esc(c["why"].lower())}.</li>' for c in d['couplings'])
    body = f'''<header><p class="eyebrow">Project FORTRESS · the human · science baseline and fiction delta</p><h1>Human limits: who can fly this ship</h1>
<p class="lead">Lying on a couch, an unmodified person can work at about {g(nc["op_60s"])} G for a minute. Centrifuges showed that sixty years ago. What nobody can
do is live under load: the model gives {g(nc["op_7d"])} G for a week lying still and {g(nu["op_7d"])} G on your feet. Wayfarer's canon First Ignition ramp is designed for up to
1.5 G over {T["sustained_days"]} days (the approved ship's drive flies it gentler, under {max(c["g_end"] for c in S["cruise"]):.1f} G), and Project FORTRESS studies what 3 G surges and {T["emergency_g"]:.0f} G emergencies would demand of a ship (Wayfarer cannot fly them: <a href="#ship">the ship against the same limits</a>). In IGNITION the answer is
the Burn Stack, seven modifications of the body. With all seven the same model gives {g(sc["op_60s"])} G for a minute and {g(sc["op_7d"])} G for a week lying down,
and {g(su["op_7d"])} G for a week upright.</p>
<p><a class="button secondary" href="../burn/">Feel it first: The Burn</a> <span class="meta">Lie on a burn couch, reach the limit, look inside your own chest. Same model, as an experience.</span></p>
<p>{cls("MEASURED")} human experiments · {cls("ESTIMATE")} reasoned beyond the data · {cls("FICTION")} the Burn Stack, which does not exist</p></header>
<section class="ign hg" data-mode="envelope">
  <div class="ign-modes" role="tablist" aria-label="View">
    <button role="tab" data-mode="envelope" aria-selected="true"><b>The envelope</b><span>How much load, for how long</span></button>
    <button role="tab" data-mode="ride" aria-selected="false"><b>Fly a burn</b><span>Hold a load and see what fails first</span></button>
    <button role="tab" data-mode="live" aria-selected="false"><b>Living under load</b><span>{T["sustained_days"]} days, working and sleeping</span></button>
    <button role="tab" data-mode="ship" aria-selected="false"><b>Fly the ship</b><span>A high-G manoeuvre, ship and body together</span></button></div>
  <div class="stage" id="stage"><canvas id="hg-view" aria-label="Chart of tolerable acceleration against duration, or the view from the burn station"></canvas></div>
  <div class="ign-side" role="region" aria-label="Controls and results">
    <p class="who"><b id="stack-n">Natural human</b>
      <span role="group" aria-label="Posture"><button data-posture="couch" aria-pressed="true">Lying on a couch</button> <button data-posture="upright" aria-pressed="false">Upright</button></span>
      <label id="equip-row" hidden><input type="checkbox" id="equip"> Anti-G suit and straining (today's equipment)</label></p>
    <div class="lever" id="health-row" hidden><label for="health">How well the fitted Burnmods work <output id="health-o">100 %</output></label><input type="range" id="health" min="0" max="100" step="5" value="100"><span class="meta">A degraded stack: missed upkeep, illness or damage fades each Burnmod toward the natural body (ESTIMATE: a straight blend).</span></div>
    <ul id="mods" aria-label="Burnmods fitted">{mods}</ul>
    <p class="presets"><button id="stack-next">Fit the next Burnmod</button> <button id="stack-all">Full Burn Stack</button> <button id="stack-none">Natural human</button></p>
    <ul id="e-warn" hidden></ul>
    <div data-for="envelope">
      <p class="key"><span><i></i>can still work</span><span class="k-c"><i></i>stays conscious</span><span class="k-s"><i></i>survives (estimate)</span>
        <span class="k-n"><i></i>natural human, for comparison</span><span class="k-m"><i></i>measured in people</span><span class="k-t"><i></i>the First Ignition burn, and what the ship is flown to (dashed)</span></p>
      <p class="meta" id="e-cross">Point at the chart to ask what this body does at any load and duration. The short bars on the green line show how far the answer moves when every uncertain input of the model is varied (natural human and full stack only).</p>
      <div class="readouts" id="e-read" aria-live="polite"></div>
      <details id="e-single"><summary>What each Burnmod does alone</summary><div id="e-single-t"></div></details></div>
    <div data-for="ride">
      <div class="lever"><label for="r-g">Load to hold <output id="r-g-o"></output></label><input type="range" id="r-g" min="2" max="24" step="0.5" value="6"></div>
      <p class="meta" id="r-what" aria-live="polite"></p>
      <p class="presets"><button class="button" id="r-go">Start the burn</button> <label><input type="checkbox" id="calm"> Calm display (no tunnel vision or dimming)</label></p>
      <div id="r-tm" aria-live="off"></div>
      <div id="r-card" hidden aria-live="polite"></div></div>
    <div data-for="ship">
      <div class="lever"><label for="s-man">Manoeuvre</label><select id="s-man">{mans}</select></div>
      <p class="presets"><button class="button" id="s-go">Start the manoeuvre</button></p>
      <div id="s-tm" aria-live="off"></div>
      <div id="s-card" hidden aria-live="polite"></div>
      <p class="meta">{cls("ESTIMATE")} ship numbers from the FORTRESS studies; the surge regime (same jet power into more reaction mass) is {cls("FICTION")}. Thrust ramps over {S["check"]["ramp_s"]:.0f} s so the long hull is not shocked.</p></div>
    <div data-for="live">
      <div class="lever"><label for="l-g">Steady load <output id="l-g-o"></output></label><input type="range" id="l-g" min="1" max="6" step="0.1" value="{T["sustained_g"]}"></div>
      <div class="lever"><label for="l-up">Hours a day on your feet <output id="l-up-o"></output></label><input type="range" id="l-up" min="0" max="18" step="1" value="10"></div>
      <div class="readouts" id="l-read" aria-live="polite"></div>
      <p class="meta">Each line is one body system filling toward its limit while upright and draining while lying down.</p></div>
  </div>
</section>
<section><h2>What the model says</h2>
<p><b>Brief survival is the easy part.</b> The owner's first targets were {T["sustained_g"]:.0f} G for days and {T["emergency_g"]:.0f} G for a minute. The second is almost
within reach of a natural human on a couch ({g(nc["conscious_60s"])} G conscious for a minute in the model, in line with the 1960s centrifuge runs). The first is far outside
anything measured: the longest human exposure is one day at 2 G.</p>
<p><b>Posture decides everything.</b> Each G costs {col:.0f} mmHg of blood pressure between heart and eye when you are upright and about a fifth of that lying down. That
is why a relaxed, seated person loses vision near 4 G but a person on their back keeps it past 10 G, and why every high burn is flown lying down.</p>
<p><b>The stack only works as a stack.</b> Fit the Burnmods one at a time and the one-minute limit climbs, but the week-long limit hardly moves until the seventh is in:
whichever system is still natural ends the burn.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Fitted, in canon order</th><th>1 min lying, G</th><th>{T["sustained_days"]} d lying, G</th><th>1 h upright, G</th><th>{T["sustained_days"]} d upright, G</th>
<th>First limit at 3 G lying</th></tr></thead><tbody>{ladder}</tbody></table></div>
<p><b>Living at 3 G means lying down half the day.</b> Highest steady load lived through for {T["sustained_days"]} days, by hours spent upright each day:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Upright each day</th><th>Natural human</th><th>Full Burn Stack</th></tr></thead><tbody>{duty}</tbody></table></div>
<p class="meta">What these tables evaluate: whether any of the model's body systems reaches its endpoint. They do not evaluate sleep, the quality of work, nutrition or slow injury,
so "lived through" is a necessary condition for living and working under load, not a demonstration of it. Envelope proposed for the ship's design, not yet canon: cruise up to 1.5 G for days,
surges of 3 G for up to an hour, {T["emergency_g"]:.0f} G emergencies for one minute, all high loads on couches. In the model a Burn Stack crew on couches can still work at {g(sc["op_60s"])} G for a minute
and {g(sc["op_1h"])} G for an hour; both numbers rest on the estimated endurance clocks described below.</p></section>
{living}
<section id="ship"><h2>The ship against the same limits</h2>
<p><b>Today the ship limits long before the crew does.</b> The approved Wayfarer ({esc(S["config"])}) leaves at {S["mass_kg"] / 1e6:,.1f} kt. Its drive pushes
{S["thrust_N"] / 1e6:.1f} MN, so at departure it accelerates at {S["envelopes"]["propulsion_g"]:.2f} G, and its structure is sized for that same thrust. Holding 3 G there would take
{E3["power_factor"]:.0f} times the drive power. A 10 G push would load the structure {E10["structure_force_factor"]:.0f} times beyond what it is sized for.</p>
<p><b>The canon mission is gentle on this ship.</b> The drive pushes with constant force, so the load rises as the tanks empty, from {S["cruise"][0]["g_start"]:.2f} G to
{S["cruise"][-1]["g_end"]:.2f} G over {sum(c["days"] for c in S["cruise"]):.0f} days of burning, well inside a natural crew's limits:</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Burn</th><th>Days</th><th>Load</th><th>Natural crew limit, 8 h a day upright</th><th>Burn Stack limit</th></tr></thead><tbody>{cruise}</tbody></table></div>
<p><b>What FORTRESS changes.</b> A ship laid out for 10 G along its axis (propellant on the thrust frame, a wide core, rings and blades held in tension) costs about a tenth of
its dry mass (sized on the {S["research_kg"] / 1e6:,.1f} kt research ship before {esc(S["config"])}; not yet rerun on it). A surge regime puts the same jet power into more reaction mass: one minute at
10 G costs about {E10["augmented"]["propellant_t"]:,.0f} t. Three G for a day would need more reaction mass than the ship carries, so it stays out of reach of this drive. Every manoeuvre is flown by pointing the ship first and then pushing along the axis, so the crew always takes the load through the chest.
<a href="../studies/fortress-envelopes/">Envelopes</a> · <a href="../studies/fortress-architecture/">structure</a> · <a href="../studies/fortress-propulsion/">drive regimes</a> ·
<a href="../studies/fortress-manoeuvre/">manoeuvring</a></p></section>
<section><h2>The seven Burnmods</h2>
<p>{cls("FICTION")} Names, order, source Wild Zones and dates are IGNITION canon. The mechanisms, analogues and prices below are this study's proposal.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Burnmod</th><th>Natural limit it answers</th><th>What it changes</th><th>Real biology it leans on</th><th>Price</th></tr></thead><tbody>{modrows}</tbody></table></div>
<h3>What a missing partner costs</h3><ul>{coup}<li>Every Burnmod raises the body's resting energy use; Deep Blood takes most of that back.</li></ul>
<h3>The smallest change each target asks for</h3>
<div class="scroll" tabindex="0"><table><thead><tr><th>Delta</th><th>Quantity</th><th>Natural human</th><th>Needed</th><th>Adopted</th></tr></thead><tbody>{deltas}</tbody></table></div></section>
<section><h2>How far to trust this</h2>
<p>The model is a reduced one: a blood column, a pressure reflex, a brain oxygen reserve, a lung that loses gas exchange under load, and seven endurance clocks, one per
body system. Only the first of those clocks is fitted to people in centrifuges. The other six are estimates, because no one has kept a person above 2 G for more than a
day, and they decide the week-long numbers. The Burn Stack values are fiction chosen to stay inside what some animal already does. A page simulation that runs is not
evidence that such a body can be built.</p>
{sens}
<details><summary>Body systems and what each natural limit rests on</summary>
<div class="scroll" tabindex="0"><table><thead><tr><th>Limit</th><th>Class</th><th>Basis</th></tr></thead><tbody>{chan}</tbody></table></div></details>
<details id="measured"><summary>Measured human points</summary>
<div class="scroll" tabindex="0"><table><thead><tr><th>Axis</th><th>Load</th><th>Time</th><th>Result</th><th>Source</th><th>How it was checked</th></tr></thead><tbody>{anchors}</tbody></table></div>
<p class="meta">+Gz: load down the spine, upright. +Gx: load through the chest, lying on the back.</p></details>
<p class="meta"><a href="../{e["kind_dir"]}/{e["folder"].name}/">The study behind this page</a> · the page script mirrors its <code>model.py</code>, and the site check compares the two.</p></section>'''
    (out_dir / 'index.html').write_text(page('Human limits · Wayfarer engineering',
                                             'The acceleration a natural human can take, and what the seven Burnmods of IGNITION change.',
                                             body, 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/'),
                                             guide=('human-g', 'How much acceleration a person can take, and for how long.', 'Open Fly a burn, hold 6 G, then fit the Burnmod it offers.', ('The Burnmods', '#mods'))))
    return True
