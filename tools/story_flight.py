"""engineering/flight/: High-g flight, the coupled ship-human simulation (web/engineering/flight.js, flight-model.js).

Reads the study lab/studies/fortress-flight (results/flight.json: configs, scenario, the scripted reference cases) and the human
model's human_g.json written beside it by tools/story_human.py. Writes the page and a slim flight.json; nothing is computed here.
"""
import json
from html import escape as esc
from pathlib import Path
from wos import SIM_NAME

import science_values as values
import story_fold

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / 'lab/studies/fortress-flight/results/flight.json'
CAMPAIGN = ROOT / 'lab/studies/burn-campaign/results/campaign.json'


def campaign_html():
    """FX-E10 (lab/studies/burn-campaign, read only): linked burns, a surge and a hand repair; where the body decides and where the ship."""
    if not CAMPAIGN.exists():
        return ''
    r = json.loads(CAMPAIGN.read_text()); R = {(x['setting'], x['body']): x for x in r['runs']}
    t = lambda v: 'over 60 days' if v is None else f'{v:,.0f} s' if v < 600 else f'{v / 60:,.0f} min'
    steps = ''.join(f'<li>{esc(c["what"])}' + ''.join(f'; <i>{esc(k["what"].lower())}</i>' for k in c['tasks']) + '</li>' for c in r['campaign'])
    rows = ''
    for st, S in r['settings'].items():
        for b in r['bodies']:
            x = R[(st, b)]; lost = [{'rearm': 're-arm', 'isolate': 'repair', 'extend': 'extend', 'trim': 'trim', 'inspect': 'inspection'}[k['id']] for k in x['tasks'] if k['state'] != 'done']
            rows += (f'<tr><td>{esc(S["label"])}</td><td>{esc(x["label"])}</td><td>{x["tasks_done"]} of {x["tasks_total"]}{" (lost: " + ", ".join(lost) + ")" if lost else ""}</td>'
                     f'<td class="num">{x["lowest_capability"]:.2f}</td><td class="num">{100 * x["strain_end"]:.0f} %</td><td class="num">{x["harm_h"]:g} h</td>'
                     f'<td class="num">{t(x["after"]["work_10g_s"])} of {t(x["after"]["work_10g_fresh_s"])}</td></tr>')
    n, s0, nd = R[('corridor', 'natural')], R[('corridor', 'stack')], R[('ignition_day10', 'natural')]
    return f'''<section id="campaign"><h2>When the first manoeuvre is not enough</h2>
<p>One emergency is a test of a minute. A campaign is a chain of them, and the body carries each one into the next. The same model lives through a sequence on the
  Fiji Drive ship {cls("ESTIMATE")}:</p><ol>{steps}</ol>
<p>The flight computer flies every committed burn to its end, conscious crew or not. What it does not do is new judgment (extend, trim, re-arm) or the repair at the valve block,
  which in this layout has no remote actuator (a named limited-automation choice). Each needs a capable crew member.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Setting</th><th>Crew</th><th>Tasks done</th><th>Lowest capability</th><th>Strain carried at the end</th><th>Hours above half strain</th>
  <th>Work time left for a third 10 g emergency</th></tr></thead><tbody>{rows}</tbody></table></div>
<p><b>A natural crew can do it once, by spending itself.</b> Fresh, it finishes every task but ends with {100 * n["strain_end"]:.0f} % of its endurance used and {t(n["after"]["work_10g_s"])} of working time
  left at 10 g. On day 10 of the First Ignition runaway it loses the second re-arm. <b>The Burn Stack does it with margin</b> ({t(s0["after"]["work_10g_s"])} left).
  <b>Then the ship decides:</b> {s0["reserve_left_t"]:.0f} t of the {r["fda"]["reserve_t"]:.0f} t reserve remain, and a third 10 g minute needs {r["fda"]["emergency_10g_t_per_min"]:.0f} t.
  When the plan fails a third time, the stack crew is limited by reaction mass, the natural crew by its own body.</p>
<p class="meta">Drive numbers: the Fiji Drive study's working values (FD-S1 at constant jet power). The natural body is the unchanged model; standing and working at 3 g for ten minutes is outside the measured data.</p></section>'''


HEAD = '''
<link rel="stylesheet" href="../ignition.css">
<link rel="stylesheet" href="../human-g.css">
<link rel="stylesheet" href="../burn.css">
<link rel="stylesheet" href="../flight.css">
<script type="importmap">
{ "imports": { "three": "../../viewer/vendor/three/three.module.min.js", "three/addons/": "../../viewer/vendor/three/addons/" } }
</script>
<script type="module" src="../flight.js"></script>'''


def cls(c):
    return f'<span class="cls {c}">{c}</span>'


def data(hum):
    r = json.loads(STUDY.read_text())
    keep = ('config', 'mods', 'posture', 'plan', 'clears', 'clear_m', 'y_cross_km', 'propellant_t', 'lowest_capability', 'lost_consciousness',
            'pilot_extended', 'guardian', 'peak_structure_use', 'peak_lateral_use', 'peak_heat_debt', 'peak_g', 'log')
    return {'contract': 'WF_COUPLED_FLIGHT', 'study': r['study'], 'inputs_hash': r['inputs_hash'], 'configs': r['configs'], 'assume': r['assume'],
            'scenario': r['scenario'], 'operate_cap': hum['const']['OPERATE_CAP'], 'postures': hum['postures'],
            'runs': [{k: x[k] for k in keep} for x in r['runs']]}


def build(hum, out_dir, revision, built, page):
    if not STUDY.exists():
        return False
    out_dir.mkdir(parents=True, exist_ok=True)
    d = data(hum)
    (out_dir / 'flight.json').write_text(json.dumps(d, separators=(',', ':')) + '\n')
    S, C, A = d['scenario'], d['configs'], d['assume']
    run = {(x['config'], len(x['mods']), x['posture'], x['plan']): x for x in d['runs']}
    nat, stk = run[('fortress_f', 0, 'couch', 'emergency')], run[('fortress_f', 7, 'couch', 'emergency')]
    who = lambda x: ('full Burn Stack' if len(x['mods']) == 7 else 'natural') + (', on the couch' if x['posture'] == 'couch' else ', caught upright')
    plan = lambda x: f"{S['plans'][x['plan']]:g} g {x['plan']}"
    rows = ''.join(f'<tr><td>{esc(C[x["config"]]["name"])}</td><td>{who(x)}</td><td>{plan(x)}</td><td class="num">{x["peak_g"]:.2f}</td>'
                   f'<td class="num">{x["y_cross_km"]:.0f} km</td><td>{"clears by" if x["clears"] else "hit, short by"} {abs(x["clear_m"]) / 1e3:.0f} km</td>'
                   f'<td class="num">{x["lowest_capability"]:.2f}</td><td>{"pilot" if x["pilot_extended"] else "flight computer" if x["guardian"] else "nobody"}</td>'
                   f'<td class="num">{x["propellant_t"]:.0f} t</td><td class="num">{100 * x["peak_structure_use"]:.0f} %</td></tr>' for x in d['runs'])
    today, full_MN = values.ship(), values.engines_full_push_MN()
    ships = ''.join(f'<option value="{k}"{" selected" if k == "fortress_f" else ""}>{esc(v["name"])}</option>' for k, v in C.items())
    body = f'''<header><p class="eyebrow">Simulation · ship and pilot</p><h1>{SIM_NAME["flight"]}</h1>
<p class="lead">Fly Wayfarer out of the path of a debris cloud from the pilot's couch. The ship sets the acceleration, the acceleration sets what your body can do, and what you can still do sets what the ship does next. It is a what-if, not part of the official design.</p></header>
<section class="burn flight" id="flight" data-stage="setup" data-view="station">
  <div class="b-main">
    <div class="b-stage" id="b-stage"><canvas id="b-gl" aria-label="First-person view from the pilot's couch in the hub, with the tactical display above"></canvas><div id="b-veil" aria-hidden="true"></div>
      <p class="b-tag">Training simulation · a what-if</p>
      <p class="f-views" id="f-views" role="group" aria-label="Where you watch from"><button type="button" value="follow" aria-pressed="true">Follow the flight</button><button type="button" value="couch" aria-pressed="false">Couch</button><button type="button" value="outside" aria-pressed="false">Outside</button></p>
      <p class="f-scale">Ship and cloud edge to scale, debris dots enlarged</p></div>
    <div class="b-side">
      <div class="b-guide"><div class="b-who" aria-hidden="true">FC</div><div><p class="eyebrow" id="f-who">Wayfarer flight computer</p><p id="b-line" aria-live="polite">Loading the flight deck.</p><p id="b-actions"></p></div></div>
      <form class="f-setup" id="f-setup" aria-label="Set up the run">
        <label>Ship <select id="f-ship">{ships}</select></label>
        <label>Your body <select id="f-body"><option value="natural">Natural human</option><option value="journey">The Burn Stack from The Burn</option><option value="stack">The full Burn Stack</option></select></label>
        <label>Where you are <select id="f-posture"><option value="couch">Strapped to the couch</option><option value="upright">Caught upright, in a console seat</option></select></label>
        <button type="button" id="f-go">Start the approach</button> <button type="button" class="secondary" id="f-skip">Run it to the end</button>
      </form>
      <canvas id="f-tac" aria-label="Tactical display: the ship, where its nose points, its velocity, its path, and the debris cloud ahead"></canvas>
      <ul id="b-fx" aria-label="What you are feeling, and why"></ul>
    </div>
  </div>
  <dl class="f-inst" id="f-inst" aria-label="Ship and body instruments"></dl>
  <div id="f-out" aria-live="polite"></div>
  <p class="b-set"><span id="b-clock">Simulated time 00:00</span>
    <button id="t-speed" class="secondary" aria-pressed="false">Clock ×4</button>
    <button id="t-sound" class="secondary" aria-pressed="false">Sound</button> <button id="t-voice" class="secondary" aria-pressed="false">Voice</button>
    <button id="t-vision" class="secondary" aria-pressed="true">Vision effects</button> <button id="t-motion" class="secondary" aria-pressed="true">Motion</button></p>
</section>
<section><h2>What the run shows</h2>
<p><b>Turning is not changing course.</b> The ship first rotates a quarter turn: its nose points across the corridor, but it still moves the way it did. Only thrust along the new
direction changes the velocity, and only velocity held over time moves the path. A 356 m ship turns slowly, because its ends may feel at most {A["lateral_end_g"]:g} g sideways
(radiator blades and rings): a quarter turn takes about half a minute {cls("THEORY")}.</p>
<p><b>The structure decides what thrust is allowed.</b> Today's ship flies at {today["start_g"]:.2f} to {today["home_g"]:.2f} g; its outer beams would also carry the engines' full
{full_MN:.0f} MN, about {full_MN * 1e3 / today["departure_t"] / values.G0:.1f} g with full tanks. Only a research version with a
braced core and a surge reserve flies 3 g for an hour or 10 g for a minute {cls("FICTION")}; the emergency costs {nat["propellant_t"]:.0f} to {stk["propellant_t"]:.0f} t of
reaction mass and loads the core to about {100 * nat["peak_structure_use"]:.0f} % of its limit, the ramp's dynamic load included.</p>
<p><b>The body decides who flies.</b> At 10 g a natural pilot on the couch keeps a capability of about {nat["lowest_capability"]:.2f}: conscious, but below the {d["operate_cap"]:g} the model
needs for a new decision. When the track update widens the cloud, the flight computer keeps flying the committed burn, which is all it may do without a crew command, and the ship is
{abs(nat["clear_m"]) / 1e3:.0f} km short. With the Burn Stack the pilot stays at {stk["lowest_capability"]:.2f}, extends the burn and clears by {stk["clear_m"] / 1e3:.0f} km.
Caught upright, neither body gets to the couch in time.</p>
{campaign_html()}
<details><summary>All reference runs (the study's scripted pilot)</summary>
<div class="scroll" tabindex="0"><table><thead><tr><th>Ship</th><th>Crew</th><th>Plan</th><th>Peak g</th><th>Off track</th><th>Result</th><th>Lowest capability</th><th>Extended by</th><th>Reaction mass</th><th>Core load</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="meta">The cloud edge is first estimated {S["cloud_half_width_m"] / 1e3:.0f} km from the track and updated to {S["cloud_half_width_update_m"] / 1e3:.0f} km at {S["update_s"]:.0f} s; it
crosses the corridor {S["cross_s"]:.0f} s after detection. These are training values chosen so that the human decides the outcome; they are not a forecast of any real event.</p></details>
<details><summary>How far to trust it</summary>
<p>One loop in <code>lab/studies/fortress-flight</code>, mirrored in the browser and checked against it: thrust and heat from the drive ledger, the surge trade at constant jet power
(FD-S1), mass from the flow, the structure's limit from the FX-S4b study with the ramp's dynamic load factor, the body from the human acceleration model (breathing fitted to centrifuge
data, other clocks estimates, Burnmods fiction). Not modelled: slosh, the crew's own decisions beyond extend or cut, sensor error, the cloud's own structure. Heat Debt uses the hot loop's
lithium as a buffer with a 100 K rise {cls("ESTIMATE")}; the decision and handover times are estimates.</p></details></section>'''
    body = story_fold.records(body, keep=('What the run shows',))
    (out_dir / 'index.html').write_text(page(SIM_NAME['flight'], 'Fly Wayfarer out of the path of a debris cloud from the pilot\'s couch: the ship sets the load, the load sets what the pilot can do.',
                                             body, 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/')))
    return True
