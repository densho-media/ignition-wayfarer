"""engineering/first-ignition/: a drive runaway, played from a Wayfarer couch, on the ship's published numbers.

A CANDIDATE what-if, labelled as one: the hub common-mode runaway of lab/studies/first-ignition-d, recomputed by its ship.py on the ship of
data/wayfarer_3d.toml. Reads those results (never runs them), writes the page and first_ignition.json; web/engineering/first-ignition.js plays
the event from the same numbers. The speakers are stations, not characters: the site shows the ship and tells no story (owner 2026-12-23).
"""
import json
from html import escape as esc
from pathlib import Path
from wos import SIM_NAME

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'lab' / 'studies'

HEAD = '''
<link rel="stylesheet" href="../burn.css">
<link rel="stylesheet" href="../first-ignition.css">
<script type="importmap">
{ "imports": { "three": "../../viewer/vendor/three/three.module.min.js", "three/addons/": "../../viewer/vendor/three/addons/" } }
</script>
<script type="module" src="../first-ignition.js"></script>'''

STATIONS = {key: {'name': name} for key, name in {
    'commander': 'Commander', 'navigator': 'Navigator', 'physician': "Ship's physician", 'drive': 'Drive engineer',
    'lattice': 'Lattice engineer', 'record': 'Records officer', 'fc': 'Flight computer'}.items()}

# Scenario timing: PROTOTYPE choices for play, not study results (the study fixes the physics, not when people act).
PLAY = {'activate_s': 90.0, 'anomaly_s': 1200.0, 'climb_tau_s': 1800.0, 'heat_warn_K': 1850.0, 'cell_loss_per_h': 0.0005, 'cell_loss_above_K': 1900.0,
        'diagnose_h': 6.0, 'hub_trip_h': 1.5, 'max_days': 70.0,
        'basis': 'Chosen for play, not calculated: when the fault starts, how fast it climbs, how long a diagnosis and a trip to the hub deck take, '
                 'and how fast overheated radiator cells are lost.'}

SHIP = LAB / 'first-ignition-d/results/ship.json'
STUDY = LAB / 'first-ignition-d/results/first_ignition_d.json'


def data():
    ship, study = json.loads(SHIP.read_text()), json.loads(STUDY.read_text())
    return {'contract': 'WF_FIRST_IGNITION_PLAY', 'status': ship['status'], 'play': PLAY, 'crew': STATIONS,
            'plant': {**ship['plant'], 'k_sat': ship['k_sat'], 'field_nominal_T': 132.0, 'field_sat_T': study['whole_mission']['saturation']['field_T'],
                      'c_m_s': 299792458.0, 'pairs': [['N1', 'N4'], ['N2', 'N3']]},
            'pair_cut': ship['pair_cut'],
            'study': {**ship['runaway'], 'latest_stop_day': ship['latest_stop']['day'], 'latest_stop_v_c': ship['latest_stop']['v_c'],
                      'latest_stop_g': ship['latest_stop']['g'], 'T_K': ship['heat']['T_K'], 'area_loss_to_ceiling': ship['heat']['area_loss_to_ceiling'],
                      'study_ship': {'thrust_N': study['d']['thrust_N'], 'departure_t': study['d']['departure_t']}, 'inputs_hash': ship['inputs_hash']}}


def build(out_dir, revision, built, page):
    if not (SHIP.exists() and STUDY.exists()):
        return False
    out_dir.mkdir(parents=True, exist_ok=True)
    d = data(); st, P, thrust_MN = d['study'], d['plant'], d['plant']['thrust_N'] / 1e6
    (out_dir / 'first_ignition.json').write_text(json.dumps(d, separators=(',', ':')) + '\n')
    body = f'''<header><p class="eyebrow">Simulations · training scenario</p><h1>{SIM_NAME["first-ignition"]}</h1>
<p class="lead">Light the four engines of the Fiji Drive from a couch on the burn deck. Then the drive runs away, the shutdown does not work, and you have to stop it by hand
before the ship is too fast to stop.</p></header>
<section class="burn ig" id="ig" data-phase="ready">
  <div class="b-main">
    <div class="b-stage" id="ig-stage"><canvas id="ig-gl" aria-label="First-person view from the burn couch, with the drive display over your chest"></canvas><div id="b-veil" aria-hidden="true"></div>
      <p class="b-tag">TRAINING SIMULATION · a what-if, not part of the official design · the room is a picture of the ship model</p></div>
    <div class="b-side">
      <div class="ig-status" id="ig-status" aria-live="polite"></div>
      <ol class="ig-log" id="ig-log" aria-label="Ship channel" aria-live="polite"></ol>
      <p class="ig-actions" id="ig-actions"></p>
      <p class="ig-warp" id="ig-warp" aria-label="Simulated time"><span id="ig-clock">T+ 00:00:00</span>
        <button class="secondary" value="1" aria-pressed="true">Real time</button> <button class="secondary" value="60">1 min/s</button>
        <button class="secondary" value="3600">1 h/s</button> <button class="secondary" value="86400">1 day/s</button>
        <button class="secondary" id="ig-pause" aria-pressed="false">Pause</button></p>
    </div>
  </div>
  <div id="ig-outcome"></div>
</section>
<section><h2>What goes wrong</h2>
<p>The Fiji Drive holds each of its four burns in a magnetic lattice. If a lattice runs hot, its field grows, the burn grows with it, and both settle at
{P["k_sat"]:.2f} times the planned power. One engine doing this is harmless: it trips, its diagonal partner follows within {P["partner_lag_s"]:.2f} s, and the ship flies on the other two.</p>
<p>The dangerous case is all four at once. Here every engine checks itself against one clock and one set point in the hub between them. The hub drifts, all four engines
run hot together, and each still reads "on plan". The shutdown command goes through the same hub, so it reports success and changes nothing. Only the
hardwired trip lines on the hub deck still work. This is why each engine of the ship has its own, independent trip reference.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th></th><th>Planned first burn</th><th>Runaway</th></tr></thead><tbody>
<tr><td>Thrust</td><td class="num">{thrust_MN:.1f} MN</td><td class="num">{st["thrust_N"] / 1e6:.1f} MN</td></tr>
<tr><td>Acceleration</td><td class="num">{P["planned_g"][0]:.2f} to {P["planned_g"][1]:.2f} G</td><td class="num">{st["g_start"]:.2f} to {st["g_end"]:.2f} G</td></tr>
<tr><td>Days to {P["mission_v_c"]} c</td><td class="num">{P["planned_burn_d"]:.1f}, then it stops</td><td class="num">{st["days_to_0016c"]:.1f}, and it goes on</td></tr>
<tr><td>Hot radiators</td><td class="num">{P["hot_T_K"]:,.0f} K</td><td class="num">{st["T_K"]:,.0f} K, rising as cells fail</td></tr></tbody></table></div>
<p><b>The deadline is about day {st["latest_stop_day"]:.0f}.</b> By then the ship passes {st["latest_stop_v_c"]:.3f} c, and the tank holds just enough to stop. Later than that, it cannot stop at all.
The load never passes {st["g_end"]:.2f} G, so people can work the whole time; heat and distance are what run out.</p>
<details><summary>Source and basis</summary>
<p>{esc(PLAY["basis"])}</p>
<p>The ship's mass ({P["departure_t"]:,.0f} t, built for {P["crew"]} people), thrust, exhaust speed and radiators are the published ones. The {P["k_sat"]:.2f} times is a fictional lattice property: a field of {P["field_nominal_T"]:.0f} T
that saturates at {P["field_sat_T"]:.0f} T. The runaway pushes {P["k_sat"]:.2f} times the thrust the approved structure is sized for, and nobody has checked that it holds for weeks.
The radiators may reach {P["ceiling_K"]:,.0f} K, which is itself a proposed technology.</p>
<p>The fault was first studied on a heavier research ship with {st["study_ship"]["thrust_N"] / 1e6:.0f} MN of thrust, where it reaches higher loads:
<a href="../studies/first-ignition-d/">the study</a>. This page repeats it on today's ship (lab/studies/first-ignition-d/ship.py, inputs {esc(st["inputs_hash"])}).</p></details></section>'''
    (out_dir / 'index.html').write_text(page(SIM_NAME['first-ignition'], 'Light Wayfarer\'s Fiji Drive from a burn couch, then stop it by hand when it runs away. A training what-if on the ship\'s own numbers.',
                                             body, 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/')))
    return True
