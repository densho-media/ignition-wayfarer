"""engineering/fortress/: Three ships, one drive question. WSI-1.1, Fortress-F and Fortress-S drawn in 3D from their parametric data.

Reads (never runs) the released WSI-1.1 architecture (data/architecture/wsi_1_0.json: body, farm vessels, radiator zones, rings, Brow)
and the FORTRESS studies (fortress-wsi, fortress-topology, fortress-s, first-ignition for the Fiji Drive working values, sustained-burn).
Writes the page and fortress.json; web/engineering/fortress.js builds every shape from those numbers and colours them by what an
acceleration does to each ship. Nothing here is a production change: WSI-1.1 stays the released ship.
"""
import json
from html import escape as esc
from pathlib import Path
from wos import SIM_NAME

import science_values as values
import story_fold

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'lab' / 'studies'

HEAD = '''
<link rel="stylesheet" href="../ignition.css">
<link rel="stylesheet" href="../fortress.css">
<script type="importmap">
{ "imports": { "three": "../../viewer/vendor/three/three.module.min.js", "three/addons/": "../../viewer/vendor/three/addons/" } }
</script>
<script type="module" src="../fortress.js"></script>'''


def cls(c):
    return f'<span class="cls {c}">{c}</span>'


def data():
    w = json.loads((ROOT / 'data/architecture/wsi_1_0.json').read_text())
    fw = json.loads((LAB / 'fortress-wsi/results/fortress_wsi.json').read_text())
    top = json.loads((LAB / 'fortress-topology/results/topology.json').read_text())
    fs = json.loads((LAB / 'fortress-s/results/fortress_s.json').read_text())
    fi = json.loads((LAB / 'first-ignition-d/results/first_ignition_d.json').read_text())          # Concept D (FDA Phase V), FX-E12
    q = json.loads((LAB / 'fortress-qualification/results/qualification.json').read_text())          # FX-S8: the qualified addition
    sb = json.loads((LAB / 'sustained-burn/results/sustained.json').read_text())
    beams = json.loads((ROOT / 'data/architecture/outer_frame.json').read_text())['summary']
    full_push_g = beams['full_thrust_MN'] * 1e6 / fw['reference']['departure_kg'] / 9.80665
    D, R = w['dimensions'], w['radiators']['layout']
    geo = {'length_m': D['ship_length_m'], 'x_aft': R['hot_x'][0], 'farm_x': D['farm_x'], 'brow_x': D['brow_x'], 'brow_r': D['brow_radius_m'],
           'body_r': D['body_radius_m'], 'rail_r': D['rail_radius_m'], 'beam_r': 39.0, 'beam_az_deg': [30, 150, 270], 'ring_r': D['ring_radius_m'], 'ring_x': [93.65, 106.95],
           'blades': R['blades'], 'r_root': R['r_root'], 'r_outer': R['r_outer'],
           'zones': [{'id': 'HOT', 'x': R['hot_x'], 'T': 1800}, {'id': 'L2', 'x': R['l2_x'], 'T': 896}, {'id': 'WARM', 'x': R['warm_x'], 'T': 489},
                     {'id': 'LOW', 'x': R['low_x'], 'T': 320}],
           'vessels': [{'id': v['id'], 'species': v['species'], 'x': v['x'], 'R': v['R'], 'az': v['az'], 'a': v['a']} for v in w['tanks']['vessels']]}
    V = top['verify']; F = fi['d']
    ships = {
        'wsi': {'name': 'Today\'s ship', 'role': 'The ship as designed', 'class': 'MODEL', 'departure_t': fw['reference']['departure_kg'] / 1e3,
                'thrust_N': fw['reference']['thrust_N'], 'structure_g': full_push_g, 'sustained_structure_g': full_push_g,
                'design_g': fw['reference']['g_ref'], 'surge': None, 'added_t': 0},
        'fortress_f': {'name': 'Braced ship', 'role': 'A research variant with a braced frame', 'class': 'RESEARCH', 'departure_t': F['departure_t'],
                       'thrust_N': F['thrust_N'], 'jet_W': F['jet_W'], 've': F['ve_m_s'], 'structure_g': 10.0, 'sustained_structure_g': 1.5,
                       'design_g': 0.5, 'surge': {'reserve_t': F['reserve_emergency_t'], 'emergency_t_per_min': 125.55, 'surge_3g_t_per_h': 528.8},
                       'added_t': round(q['added_total_t'], 1), 'added_before_t': top['fortress_f_added_t']['before'], 'deck_t': round(q['added_t']['deck_t'], 1),
                       'core': {'struts': top['assume']['struts'], 'strut_r': V['strut_radius_m'], 'bay_m': V['bay_m'], 'bays': V['bays'], 'nodes': V['nodes'],
                                'compartments': top['assume']['compartments']}},
        'fortress_s': {'name': '3 g ship', 'role': 'A requirement, not a ship: 3 g for days', 'class': 'REQUIREMENT',
                       'departure_t': next(r for r in fs['fda_rows'] if r['g'] == 3.0)['departure_t'], 'structure_g': 10.0, 'sustained_structure_g': 3.0,
                       'design_g': 3.0, 'power_factor': next(r for r in fs['fda_rows'] if r['g'] == 3.0)['fusion_TW'] / fs['fda_rows'][0]['fusion_TW'],
                       'blade_area_factor': next(r for r in fs['fda_rows'] if r['g'] == 3.0)['area_factor_at_ceiling'] / fs['fda_rows'][0]['area_factor_at_ceiling'],
                       'verdict': fs['verdict']},
    }
    return {'contract': 'WF_FORTRESS_SHIPS', 'geometry': geo, 'ships': ships, 'crew_week': sb['limits'],
            'sources': {'wsi': 'data/architecture/wsi_1_0.json', 'fortress_wsi': fw['inputs_hash'], 'topology': top['inputs_hash'], 'fortress_s': fs['inputs_hash'],
                        'fda': F['source'], 'qualification': q['inputs_hash']}}


def build(out_dir, revision, built, page):
    need = [LAB / p for p in ('fortress-wsi/results/fortress_wsi.json', 'fortress-topology/results/topology.json', 'fortress-s/results/fortress_s.json',
                              'first-ignition-d/results/first_ignition_d.json', 'fortress-qualification/results/qualification.json',
                              'sustained-burn/results/sustained.json')]
    if not all(p.exists() for p in need):
        return False
    out_dir.mkdir(parents=True, exist_ok=True)
    d = data(); S = d['ships']; W, Fo, Fs = S['wsi'], S['fortress_f'], S['fortress_s']; C = Fo['core']; L = d['crew_week']
    (out_dir / 'fortress.json').write_text(json.dumps(d, separators=(',', ':')) + '\n')
    body = f'''<header><p class="eyebrow">Simulation · the ship</p><h1>{SIM_NAME["fortress"]}</h1>
<p class="lead">What does it take for Wayfarer to push hard? Drag the acceleration and watch each ship answer: the structure, the radiators and the reaction mass light up
as they reach their limits.</p></header>
<section class="ign fx" id="fx">
  <div class="fx-controls">
    <div class="fx-ships" role="tablist" aria-label="Ship">
      <button role="tab" data-ship="wsi" aria-selected="true">Today's ship {cls("MODEL")}</button>
      <button role="tab" data-ship="fortress_f" aria-selected="false">Braced ship {cls("RESEARCH")}</button>
      <button role="tab" data-ship="fortress_s" aria-selected="false">3 g ship {cls("REQUIREMENT")}</button></div>
  </div>
  <div class="fx-main">
    <div class="fx-view-col"><div class="fx-stage" id="fx-stage"><canvas id="fx-view" aria-label="The ship in 3D, coloured by how close each system is to its limit"></canvas>
      <p class="fx-tag" id="fx-tag">Drawn from the study's numbers, not the ship's 3D model</p></div>
    <div class="fx-controls">
      <label class="fx-g">Acceleration <input type="range" id="fx-g" min="0" max="100" step="0.5" value="30"><output id="fx-g-out">0.5 g</output></label>
      <label class="fx-big"><input type="checkbox" id="fx-engine"> Give today's ship a bigger engine</label>
    </div></div>
    <div class="fx-side" id="fx-side" aria-live="polite"></div>
  </div>
  <ul class="fx-key" aria-label="Colour key"><li><i class="k-ok"></i>within its design</li><li><i class="k-near"></i>near its limit</li><li><i class="k-over"></i>past its limit</li>
    <li><i class="k-new"></i>added for the load (braced ship)</li><li><i class="k-req"></i>what holding 3 g would need (3 g ship)</li></ul>
</section>
<section><h2>Why a bigger engine alone is not enough</h2>
<p><b>The structure.</b> Three outer beams and the main beam carry the engines' full {W["structure_g"] * W["departure_t"] * 9.80665 / 1e3:.0f} MN; today's full ship flies at {values.ship()["start_g"]:.2f} g. A drive ten times stronger pushes the farm, 80 % of the ship's mass and 245 m
forward, through a frame that was never meant to carry it. Fortress-F answers with a braced core of {C["struts"]} carbon struts, held every {C["bay_m"]:.1f} m by battens and stays ({C["bays"]} bays,
{C["nodes"]} nodes), four compartments in every tank, burn stays on the locked rings and a cone of struts under the farm that takes its 1.1 GN at 10 g: {Fo["added_t"]:,.0f} t added,
qualified item by item against operational, proof and ultimate loads (<a href="#qualified">below</a>). It carries a 10 g minute in strength and 1.5 g for days.</p>
<p><b>The heat.</b> At a fixed exhaust velocity, power grows with thrust and so does the heat the drive deposits in the ship. Fortress-F keeps its 0.5 g design power and gets higher loads by
trading exhaust velocity for thrust: the heat stays the same and the price is reaction mass, {Fo["surge"]["emergency_t_per_min"]:.0f} t for a 10 g minute, which is the whole {Fo["surge"]["reserve_t"]:.0f} t
reserve of that design; an hour at 3 g ({Fo["surge"]["surge_3g_t_per_h"]:.0f} t) has to come out of the mission's own propellant.</p>
<p><b>Sustained thrust is power.</b> Holding 3 g for days would need {values.power_factor(3):.0f} times the power of today's drive. Counted from a research ship that already pushes 0.5 g, it is {Fs["power_factor"]:.1f} times the power
and {Fs["blade_area_factor"]:.1f} times the radiating area at 3,000 K. No exhaust
velocity, structure or mission timing closes it, and it would save under one percent of the trip. Fortress-S stays a requirement, not a ship.</p>
<p><b>The crew.</b> For a week of working under thrust, a natural crew stays sustainable to {L["natural"]["sustainable"]:.2f} g and a full Burn Stack crew to {L["stack"]["sustainable"]:.2f} g
(<a href="../human-g/#week">the working week</a>). The 10 g minute is flown lying down and needs the stack to keep deciding (<a href="../flight/">High-g flight</a>).</p>
<p class="meta">Today's ship uses the dimensions of the 3D model. The braced ship and the 3 g ship come from our <a href="../studies/fortress-wsi/">structure</a> and
<a href="../studies/fortress-s/">sustained-thrust</a> studies.</p></section>'''
    q = json.loads((LAB / 'fortress-qualification/results/qualification.json').read_text())
    rows = ''.join(f'<tr><td>{esc(i["item"])}</td><td>{esc(i["verdict"])}</td><td>{esc(i["basis"])}{(" Requirement: " + esc(i["requirement"]) + ".") if i.get("requirement") else ""}</td></tr>'
                   for i in q['items'])
    ms = ''.join(f'<tr><td>{esc(m["case"])}</td><td>{esc(m["what"])}</td><td class="num">{m["MS_proof"]:+.2f}</td><td class="num">{m["MS_ultimate"]:+.2f}</td></tr>' for m in q['margins'])
    body += f'''<section id="qualified"><h2>Fortress-F, qualified item by item</h2>
<p>{cls("RESEARCH")} A strength sum is not a structure. Fortress-F is checked against named load cases, from 1.5 g for days to the 10 g minute at the drive's fastest
onset and the Concept D pair trip, with proof and ultimate factors of 1.1 and 1.4. Three findings changed the design: the thrust onset excites the stiff axial mode, not the soft
bending mode, so onset costs almost nothing; at 10 g the core has no spare strength, so a tripped engine's partner must follow in 0.05 s over a hardwired link (accepted by the
drive study) or the aft core grows by 124 t; and the propellant's slosh frequency rises with the load and crosses the first bending mode near 1 g, so long burns carry a control
notch and stronger baffles. The result is a conditional qualification on reduced-order models, not a certified analysis: a shell and joint FE run stays open.</p>
<div class="scroll" tabindex="0"><table><thead><tr><th>Case</th><th>What</th><th>Proof margin</th><th>Ultimate margin</th></tr></thead><tbody>{ms}</tbody></table></div>
<details><summary>Every item and its verdict</summary><div class="scroll" tabindex="0"><table><thead><tr><th>Item</th><th>Verdict</th><th>Basis</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="meta">Study: lab/studies/fortress-qualification. The couch bay is qualified as a human system in lab/studies/acceleration-couch (<a href="../burn/#couch">The Burn, the couch</a>).</p></details></section>'''
    body = story_fold.records(body, keep=('Why a bigger engine alone is not enough',), basis=('Fortress-F, qualified item by item',), rename={'Fortress-F, qualified item by item': 'Source and basis: the braced ship, checked item by item'})
    (out_dir / 'index.html').write_text(page(SIM_NAME['fortress'], 'Today\'s ship, a braced ship and a 3 g ship in 3D: what an acceleration does to each ship\'s structure, radiators and reaction mass.',
                                             body, 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/')))
    return True
