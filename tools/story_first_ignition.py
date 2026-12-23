"""engineering/first-ignition/: First Ignition, played from a Wayfarer couch. The culmination of the journey (owner mandate 2026-12-05 item 5).

A CANDIDATE scenario, labelled as one: the Concept D runaway of lab/studies/first-ignition-d (FX-E12, reviewed with the Fiji Drive study), the
couch of lab/studies/acceleration-couch, the working week of lab/studies/sustained-burn and the canon crew (Tale of Wayfarer roster,
data/source_map.toml). Reads those results (never runs them), writes the page and first_ignition.json; web/engineering/first-ignition.js plays
the event from the same numbers. The story owns what happened; the page lets a visitor try what the crew could have done.
"""
import json
from html import escape as esc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'lab' / 'studies'

HEAD = '''
<link rel="stylesheet" href="../burn.css">
<link rel="stylesheet" href="../first-ignition.css">
<script type="importmap">
{ "imports": { "three": "../../viewer/vendor/three/three.module.min.js", "three/addons/": "../../viewer/vendor/three/addons/" } }
</script>
<script type="module" src="../first-ignition.js"></script>'''

# The canon crew (Tale of Wayfarer 12_WAYFARER_CREW via data/source_map.toml; Lucian and Keiko are WORKING in canon). Roles only: faces,
# bodies and Burnmods of the crew are open in canon (Q49), so every crew member here flies the body the visitor built on the journey.
CREW = {
    'rian': {'name': 'Rian Osei', 'role': 'systems engineer, de facto captain'},
    'seraph': {'name': 'Seraph', 'role': 'Robocrat navigator'},
    'laisa': {'name': 'Dr. Laisa Tawake', 'role': "ship's physician"},
    'lucian': {'name': 'Dr. Lucian Baird', 'role': 'propulsion physicist'},
    'keiko': {'name': 'Keiko Nara', 'role': 'Fiji-lattice specialist'},
    'inez': {'name': 'Inez Calder', 'role': 'Great Union official, record keeper'},
    'fc': {'name': 'Flight computer', 'role': 'Wayfarer supervisor'},
}

# Scenario timing: PROTOTYPE choices for play, not study results (the study fixes the physics, not when people act).
PLAY = {'activate_s': 90.0, 'anomaly_s': 1200.0, 'climb_tau_s': 1800.0, 'cell_loss_per_h': 0.0005, 'cell_loss_above_K': 2800.0,
        'diagnose_h': 6.0, 'diagnose_slow_above': 'sustainable', 'hub_trip_h': 1.5, 'hub_reach_needs': 'operational', 'max_days': 20.0,
        'basis': 'PROTOTYPE timing for play: when the anomaly starts, how fast it climbs, how long a diagnosis and a trip to the hub deck take, '
                 'and the rate at which overheated radiator cells are isolated. The physics (saturation, power, heat, propellant, loads) is the study\'s.'}


def data():
    r = json.loads((LAB / 'first-ignition-d/results/first_ignition_d.json').read_text())
    sb = json.loads((LAB / 'sustained-burn/results/sustained.json').read_text())
    sc = {s['id']: s for s in r['scenarios']}; S2 = sc['S2']; wm = r['whole_mission']; dl = r['deadline']
    d = r['d']
    plant = {k: d[k] for k in ('engines', 'departure_t', 'dry_t', 'jet_W', 've_m_s', 'thrust_N', 'hot_T_K', 'absorbed_W', 'other_hot_W', 'hot_capacity_W',
                                'partner_lag_s')}
    plant.update({'k_sat': wm['saturation']['k'], 'field_nominal_T': 132.0, 'field_sat_T': 150.0, 'ceiling_K': wm['thermal']['ceiling_K'],
                  'mission_v_c': 0.016, 'c_m_s': 299792458.0, 'pairs': [['N1', 'N4'], ['N2', 'N3']]})
    return {'contract': 'WF_FIRST_IGNITION_PLAY', 'status': r['status'], 'plant': plant, 'play': PLAY, 'crew': CREW,
            'limits': sb['limits'], 'common_mode': r['common_mode'], 'interventions': r['interventions']['how'], 'pair_cut': r['interventions']['pair_cut'],
            'study': {'g': [S2['burn']['g_start'], S2['burn']['g_peak']], 'days_to_0016c': S2['to_mission_v']['duration_d'], 'days_to_empty': S2['burn']['duration_d'],
                      'T_K': wm['thermal']['T_needed_K'], 'latest_stop_day': dl['latest_cut_to_stop']['days_to_cut'], 'latest_stop_v_c': dl['latest_cut_to_stop']['cut_v_c'],
                      'canon_days': dl['canon_days'], 'canon_cut_v_c': dl['cut_at_canon_days']['cut_v_c'], 'canon_return_c': dl['cut_at_canon_days']['return_after_stop_c'],
                      'structure': wm['structure']['verdict'], 'fda_review': r['fda_review'], 'inputs_hash': r['inputs_hash']}}


def cls(c):
    return f'<span class="cls {c}">{c}</span>'


def build(out_dir, revision, built, page):
    need = [LAB / 'first-ignition-d/results/first_ignition_d.json', LAB / 'sustained-burn/results/sustained.json']
    if not all(p.exists() for p in need):
        return False
    out_dir.mkdir(parents=True, exist_ok=True)
    d = data(); st, P, cm = d['study'], d['plant'], d['common_mode']
    (out_dir / 'first_ignition.json').write_text(json.dumps(d, separators=(',', ':')) + '\n')
    chain = ''.join(f'<li>{esc(c)}</li>' for c in cm['chain'])
    crew = ''.join(f'<li><b>{esc(c["name"])}</b>, {esc(c["role"])}</li>' for k, c in d['crew'].items() if k != 'fc')
    body = f'''<header><p class="eyebrow">Project FORTRESS · the end of the journey · CANDIDATE scenario</p><h1>First Ignition</h1>
<p class="lead">Year 155. Wayfarer lights its Fiji Drive for the first time, pointed at an empty corridor, with six people aboard. You are on couch 4. Light the drive, watch the four lattices,
and when it starts to run away, try to stop it.</p></header>
<section class="burn ig" id="ig" data-phase="ready">
  <div class="b-main">
    <div class="b-stage" id="ig-stage"><canvas id="ig-gl" aria-label="First-person view from the burn couch, with the drive display over your chest"></canvas><div id="b-veil" aria-hidden="true"></div>
      <p class="b-tag">TRAINING SIMULATION · CANDIDATE scenario , not part of the official design · the room is a MODEL render of the berth sector</p></div>
    <div class="b-side">
      <div class="ig-status" id="ig-status" aria-live="polite"></div>
      <ol class="ig-log" id="ig-log" aria-label="Crew channel" aria-live="polite"></ol>
      <p class="ig-actions" id="ig-actions"></p>
      <p class="ig-warp" id="ig-warp" aria-label="Simulated time"><span id="ig-clock">T+ 00:00:00</span>
        <button class="secondary" value="1" aria-pressed="true">Real time</button> <button class="secondary" value="60">1 min/s</button>
        <button class="secondary" value="3600">1 h/s</button> <button class="secondary" value="21600">6 h/s</button>
        <button class="secondary" id="ig-pause" aria-pressed="false">Pause</button></p>
    </div>
  </div>
  <div id="ig-outcome"></div>
</section>
<section><h2>What you are flying</h2>
<p>{cls("RESEARCH")} The drive is the owner-selected Distributed Fiji Crown: four Fiji engines round a service hub, each with its own lattice, fuel gating and field dump, and a
hardwired link that trips an engine's diagonal partner within {P["partner_lag_s"]:.2f} s. Each lattice follows its temperature up to saturation, {P["field_sat_T"]:.0f} T, where fusion has
grown {P["k_sat"]:.2f} times and holds: saturation is a stable point. One engine running away trips itself and its partner, and the ship flies on the other pair. All four running
away together needs a cause through the hub.</p>
<p><b>The cause in this candidate.</b> Every engine's own protection is referenced to a clock and set point that the hub distributes.</p><ol>{chain}</ol>
<p>On the study's numbers the ship then accelerates at {st["g"][0]:.2f} G rising to {st["g"][1]:.2f} G for {st["days_to_empty"]:.0f} days, reaches 0.016 c in {st["days_to_0016c"]:.1f} days, and its radiators run at
{st["T_K"]:,.0f} K against a 3,000 K ceiling. The structure is the qualified Fortress-F: {esc(st["structure"])}. Cut by day {st["latest_stop_day"]:.1f} and the ship can still stop; at the canon
{st["canon_days"]:g} days it can stop and come home at {st["canon_return_c"]:.3f} c.</p>
<details><summary>The crew, the rules of play, and how far to trust it</summary>
<ul>{crew}</ul>
<p>Names and roles are canon (Tale of Wayfarer; Lucian Baird and Keiko Nara are working canon). Faces, bodies and Burnmods are open in canon, so every crew member here flies the body
you built on the journey: the Burnmods you fitted in The Burn. {esc(PLAY["basis"])}</p>
<p>The crew can act: ask the flight computer to shut down, have Keiko Nara and Lucian Baird find why it did not, and send someone to the hub deck to pull a hardwired manual trip
line, which no software can hold. Each line trips one engine and its partner follows. The trip down the ship and back takes a person who can still work at the load.</p>
<p class="meta">{cls("RESEARCH")} physics from lab/studies/first-ignition-d (reviewed with the Fiji Drive study: {esc(st["fda_review"])}). {cls("STORY")} the event is Y155 First Ignition;
the story owns what happened, and in the story nobody stopped the drive in time. This is a candidate engineering account, not part of the official design, and not a forecast. Couch: lab/studies/acceleration-couch;
the working week: lab/studies/sustained-burn. Inputs {esc(st["inputs_hash"])}.</p></details></section>'''
    (out_dir / 'index.html').write_text(page('First Ignition · Wayfarer', 'Fly Wayfarer\'s First Ignition from a burn couch: four lattices run away, the shutdown fails, and the crew has to act. A candidate scenario.',
                                             body, 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/')))
    return True
