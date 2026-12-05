"""engineering/fortress/: Three ships, one drive question. WSI-1.1, Fortress-F and Fortress-S drawn in 3D from their parametric data.

Reads (never runs) the released WSI-1.1 architecture (data/architecture/wsi_1_0.json: body, farm vessels, radiator zones, rings, Brow)
and the FORTRESS studies (fortress-wsi, fortress-topology, fortress-s, first-ignition for the Fiji Drive working values, sustained-burn).
Writes the page and fortress.json; web/engineering/fortress.js builds every shape from those numbers and colours them by what an
acceleration does to each ship. Nothing here is a production change: WSI-1.1 stays the released ship.
"""
import json
from html import escape as esc
from pathlib import Path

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
    fi = json.loads((LAB / 'first-ignition/results/first_ignition.json').read_text())
    sb = json.loads((LAB / 'sustained-burn/results/sustained.json').read_text())
    D, R = w['dimensions'], w['radiators']['layout']
    geo = {'length_m': D['ship_length_m'], 'x_aft': R['hot_x'][0], 'farm_x': D['farm_x'], 'brow_x': D['brow_x'], 'brow_r': D['brow_radius_m'],
           'body_r': D['body_radius_m'], 'rail_r': D['rail_radius_m'], 'ring_r': D['ring_radius_m'], 'ring_x': [93.65, 106.95],
           'blades': R['blades'], 'r_root': R['r_root'], 'r_outer': R['r_outer'],
           'zones': [{'id': 'HOT', 'x': R['hot_x'], 'T': 1800}, {'id': 'L2', 'x': R['l2_x'], 'T': 896}, {'id': 'WARM', 'x': R['warm_x'], 'T': 489},
                     {'id': 'LOW', 'x': R['low_x'], 'T': 320}],
           'vessels': [{'id': v['id'], 'species': v['species'], 'x': v['x'], 'R': v['R'], 'az': v['az'], 'a': v['a']} for v in w['tanks']['vessels']]}
    V = top['verify']; F = fi['fda']
    ships = {
        'wsi': {'name': 'WSI-1.1', 'role': 'The released ship', 'class': 'MODEL', 'departure_t': fw['reference']['departure_kg'] / 1e3,
                'thrust_N': fw['reference']['thrust_N'], 'structure_g': fw['wsi_limits']['g_full'], 'sustained_structure_g': fw['wsi_limits']['g_full'],
                'design_g': fw['reference']['g_ref'], 'surge': None, 'added_t': 0},
        'fortress_f': {'name': 'Fortress-F', 'role': 'Research variant on the Fiji Drive ship', 'class': 'RESEARCH', 'departure_t': F['departure_t'],
                       'thrust_N': F['thrust_N'], 'jet_W': F['jet_W'], 've': F['ve_m_s'], 'structure_g': 10.0, 'sustained_structure_g': F['structure_case_g'],
                       'design_g': 0.5, 'surge': {'reserve_t': F['reserve_t'], 'emergency_t_per_min': 131.13, 'surge_3g_t_per_h': 708.1},
                       'added_t': top['fortress_f_added_t']['after'], 'added_before_t': top['fortress_f_added_t']['before'],
                       'core': {'struts': top['assume']['struts'], 'strut_r': V['strut_radius_m'], 'bay_m': V['bay_m'], 'bays': V['bays'], 'nodes': V['nodes'],
                                'compartments': top['assume']['compartments']}},
        'fortress_s': {'name': 'Fortress-S', 'role': 'A requirement, not a ship: 3 G for days', 'class': 'REQUIREMENT',
                       'departure_t': next(r for r in fs['fda_rows'] if r['g'] == 3.0)['departure_t'], 'structure_g': 10.0, 'sustained_structure_g': 3.0,
                       'design_g': 3.0, 'power_factor': next(r for r in fs['fda_rows'] if r['g'] == 3.0)['fusion_TW'] / fs['fda_rows'][0]['fusion_TW'],
                       'blade_area_factor': next(r for r in fs['fda_rows'] if r['g'] == 3.0)['area_factor_at_ceiling'] / fs['fda_rows'][0]['area_factor_at_ceiling'],
                       'verdict': fs['verdict']},
    }
    return {'contract': 'WF_FORTRESS_SHIPS', 'geometry': geo, 'ships': ships, 'crew_week': sb['limits'],
            'sources': {'wsi': 'data/architecture/wsi_1_0.json', 'fortress_wsi': fw['inputs_hash'], 'topology': top['inputs_hash'], 'fortress_s': fs['inputs_hash'],
                        'fda': F['source']}}


def build(out_dir, revision, built, page):
    need = [LAB / p for p in ('fortress-wsi/results/fortress_wsi.json', 'fortress-topology/results/topology.json', 'fortress-s/results/fortress_s.json',
                              'first-ignition/results/first_ignition.json', 'sustained-burn/results/sustained.json')]
    if not all(p.exists() for p in need):
        return False
    out_dir.mkdir(parents=True, exist_ok=True)
    d = data(); S = d['ships']; W, Fo, Fs = S['wsi'], S['fortress_f'], S['fortress_s']; C = Fo['core']; L = d['crew_week']
    (out_dir / 'fortress.json').write_text(json.dumps(d, separators=(',', ':')) + '\n')
    body = f'''<header><p class="eyebrow">Project FORTRESS · the spacecraft</p><h1>Three ships, one question</h1>
<p class="lead">What does it take for Wayfarer to push hard? Drag the acceleration and watch each ship answer: the structure, the radiators and the reaction mass light up
as they reach their limits.</p></header>
<section class="ign fx" id="fx">
  <div class="fx-controls">
    <div class="fx-ships" role="tablist" aria-label="Ship">
      <button role="tab" data-ship="wsi" aria-selected="true">WSI-1.1 {cls("MODEL")}</button>
      <button role="tab" data-ship="fortress_f" aria-selected="false">Fortress-F {cls("RESEARCH")}</button>
      <button role="tab" data-ship="fortress_s" aria-selected="false">Fortress-S {cls("REQUIREMENT")}</button></div>
    <label class="fx-g">Acceleration <input type="range" id="fx-g" min="0" max="100" step="0.5" value="30"><output id="fx-g-out">0.5 G</output></label>
    <label class="fx-big"><input type="checkbox" id="fx-engine"> Give WSI-1.1 a bigger engine</label>
  </div>
  <div class="fx-main">
    <div class="fx-stage" id="fx-stage"><canvas id="fx-view" aria-label="The ship in 3D, coloured by how close each system is to its limit"></canvas>
      <p class="fx-tag" id="fx-tag">Parametric drawing from the study data · not production geometry</p></div>
    <div class="fx-side" id="fx-side" aria-live="polite"></div>
  </div>
  <ul class="fx-key" aria-label="Colour key"><li><i class="k-ok"></i>within its design</li><li><i class="k-near"></i>near its limit</li><li><i class="k-over"></i>past its limit</li>
    <li><i class="k-new"></i>added for the load (Fortress-F)</li><li><i class="k-req"></i>what the requirement would need (Fortress-S)</li></ul>
</section>
<section><h2>Why a bigger engine alone is not enough</h2>
<p><b>The structure.</b> WSI-1.1's structure is sized for its own drive: {W["structure_g"]:.2f} G full. A drive ten times stronger pushes the farm, 80 % of the ship's mass and 245 m
forward, through a frame that was never meant to carry it. Fortress-F answers with a braced core of {C["struts"]} carbon struts, held every {C["bay_m"]:.1f} m by battens and stays ({C["bays"]} bays,
{C["nodes"]} nodes), four compartments in every tank and burn stays on the locked rings: {Fo["added_t"]:,.0f} t added (topology brought it down from {Fo["added_before_t"]:,.0f} t).
It carries a 10 G minute in strength and 1.5 G for days.</p>
<p><b>The heat.</b> At a fixed exhaust velocity, power grows with thrust and so does the heat the drive deposits in the ship. Fortress-F keeps its 0.5 G design power and gets higher loads by
trading exhaust velocity for thrust (FD-S1): the heat stays the same and the price is reaction mass, {Fo["surge"]["emergency_t_per_min"]:.0f} t for a 10 G minute out of an {Fo["surge"]["reserve_t"]:.0f} t reserve.</p>
<p><b>Sustained thrust is power.</b> Holding 3 G for days would need {Fs["power_factor"]:.1f} times the drive power and {Fs["blade_area_factor"]:.1f} times the radiating area at 3,000 K. No exhaust
velocity, structure or mission timing closes it, and it would save under one percent of the trip. Fortress-S stays a requirement, not a ship.</p>
<p><b>The crew.</b> For a week of working under thrust, a natural crew stays sustainable to {L["natural"]["sustainable"]:.2f} G and a full Burn Stack crew to {L["stack"]["sustainable"]:.2f} G
(<a href="../human-g/#week">the working week</a>). The 10 G minute is flown lying down and needs the stack to keep deciding (<a href="../flight/">High-G flight</a>).</p>
<p class="meta">{cls("MODEL")} WSI-1.1 dimensions from the released architecture. {cls("RESEARCH")} Fortress-F from lab/studies/fortress-wsi and fortress-topology on the Fiji Drive
study's working values (not owner-selected). {cls("REQUIREMENT")} Fortress-S from lab/studies/fortress-s. Shapes are drawn from these numbers in the browser; the radiator blades,
tanks and rings are the released layout, the core, battens, stays and compartments are the study's sizes at their stations.</p></section>'''
    (out_dir / 'index.html').write_text(page('Three ships · Wayfarer', 'WSI-1.1, Fortress-F and Fortress-S in 3D: what an acceleration does to each ship\'s structure, radiators and reaction mass.',
                                             body, 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/')))
    return True
