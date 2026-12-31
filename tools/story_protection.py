"""engineering/protection/: the Dust Protection System experience (DUST-6, issue #67, program #61). From a grain of sand to the 0.016 c hazard,
then the layered response on the actual ship: front layers, Bow Shield, Rim Back Cover, Stern Shield, Engine Armour and Strike Net, the EYE
telescope turrets and the Lances, through acceleration, coast, survey, flip, braking, engine out and power loss, and what still gets through.
The page opens with the dust warning simulation (tools/story_front_watch.py).

Reads the DUST-5 variant's `site.py --json` (lab/variants/whole-ship-dust-protection: results/dws.json and states.json with the DUST-1,
DUST-4, DPA-3 and DPA-4 evidence they rest on; never runs a model), writes the page and one data file (protection.json).
`todays_front` lays the ship's own front over that record (forward_shield, front_lances, lab/studies/front-protection), because the record was
made with an earlier front. web/engineering/protection.js draws the result to scale on a 2-D canvas from that file and adds no number. The model renders are the
DUST-5 figures the lab entry page already publishes (engineering/variants/whole-ship-dust-protection/fig/), shown here cropped, not copied:
no new render, no model download, no 3D runtime. Nothing here is a production, canon or register change: the page states each standing.
"""
import json
import math
import sys
from html import escape as esc
from pathlib import Path

import front_model
import part_drawings
import science_values as values
import shield_terms
import spec
import story_certainty
import story_fold
import story_front_watch
from wos import SIM_NAME

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src' / 'wayfarer'))
import engine_collar  # noqa: E402
import forward_shield as fsh  # noqa: E402
import front_lances  # noqa: E402
import reconciled  # noqa: E402
import stern_shield  # noqa: E402

HEAD = '''
<link rel="stylesheet" href="../ignition.css">
<link rel="stylesheet" href="../protection.css">
<link rel="stylesheet" href="../front-watch.css">
<script type="importmap">
{ "imports": { "three": "../../viewer/vendor/three/three.module.min.js", "three/addons/": "../../viewer/vendor/three/addons/" } }
</script>
<script type="module" src="../front-watch.js"></script>'''

LEADING_SIDE_HEAD = '''
<link rel="stylesheet" href="../ignition.css">
<link rel="stylesheet" href="../protection.css">
<script type="module" src="../protection.js"></script>'''

REPO = 'https://github.com/densho-media/ignition-wayfarer/blob/main/'
# Claim labels of the DUST-3 visual language (lab/studies/dust-protection-system/evidence/visual-explanation/README.md section 5)
LABEL = {'MEASURED': 'measured', 'THEORY': 'physics', 'EXTRAPOLATION': 'extrapolated', 'MODEL': 'model', 'CANDIDATE': 'candidate',
         'ESTIMATE': 'estimate', 'FICTIONAL': 'fictional · zero credit', 'OPEN': 'open'}
STANDING = {'SCIENCE_BASELINE': 'CANDIDATE', 'CANDIDATE': 'CANDIDATE', 'FICTION_DELTA_ZERO_CREDIT': 'FICTIONAL'}
NO_LOOK_AHEAD = {'FLIP': 'during the 300 s turn, until two telescopes have locked again', 'POWER_LOSS': 'after a power loss, because the turrets close by themselves',
                 'BRAKING': 'straight ahead while braking, where the exhaust blocks the view'}
STATE_TITLE = {'STOWED': 'At rest', 'ACCELERATION': 'Acceleration', 'COAST': 'Coast', 'SURVEY': 'Survey', 'FLIP': 'Flip',
               'BRAKING': 'Braking', 'ENGINE_OUT': 'Engine out', 'POWER_LOSS': 'Power loss'}


CAR_KG = 1000.0


WHAT_IT_IS = {180.0: 'about 7.6 µg: bursts on the front layer, and the shield takes the spread-out gas (extrapolated model, not demonstrated)'}


def cl(key, text=None):
    return f'<span class="cl cl-{key}">{esc(text or LABEL[key])}</span>'


def n(v, p=0):
    return f'{v:,.{p}f}'


def g(v, p=2):
    """A count as the lab writes it: whole numbers above 10, two significant figures below."""
    return f'{v:,.0f}' if v >= 10 else (f'{v:.{p}g}' if v > 0 else '0')


def front_study():
    study = values.record('lab/studies/front-protection/results/front_protection.json')
    chosen = next(v for v in study['variants'] if v['id'] == study['recommended'])
    return dict(chosen, braking=values.record('lab/studies/front-protection/results/braking.json'))


def todays_front(d, s):
    """The record with the front the ship has today: shape, layers, lances, back cover, counts and sentences."""
    study, ship, (brow, lances) = front_study(), dict(d['ship']), front_model.side_outline(s)
    cover = reconciled.config(s)['rim_cover']
    ship.pop('skirt')
    ship.update(brow=dict(ship['brow'], **brow), fwd_lance=lances)
    dome = part_drawings.measures(s)['stern_dome']
    ship['stern'] = {**{k: v for k, v in ship['stern'].items() if k != 'segments'}, 'x': min(x for x, _ in dome), 'profile': dome, 'port_r': stern_shield.port_radius_m(s),
                     'plates': [[[round(-y, 2), round(z, 2)] for y, z in p['outline']] for p in stern_shield.plates(s)]}
    ship['armour'] = dict(ship['armour'], x=engine_collar.aft_end_x(s))
    ship['cover'] = dict(x=reconciled.rim_cover_x(s), r=[cover['bands_m'][0], cover['bands_m'][-1]])
    faces, far = ship['net']['faces'], fsh.disruptor_layers(s)[-1]
    front, rim, ring = (next(i for i, name in enumerate(faces) if name.startswith(start)) for start in ('Bow Shield front', 'Bow Shield rim', 'Shield Skirt'))
    travel = front_lances.layer_travel_m(s, far)
    tiles = [[fsh.layer_x(s, far, math.hypot(y, z))[1] + travel if face == front else x, y, z, face] for x, y, z, face in ship['net']['tiles'] if face != ring]
    ship['net'] = dict(ship['net'], faces=[name if i != front else 'Front layer, sensor skin' for i, name in enumerate(faces)], tiles=tiles)

    counts, back = study['grains_per_leg'], study['braking']['counts']
    bow = dict(zone='GAP-BOW', where='Past the front layers and the Bow Shield', events_leg=counts['expected'], cls='ESTIMATE',
               note=f"{values.count(counts['thin'])} in thin dust, {values.count(counts['worst'])} in the worst case")
    rim_back = dict(zone='RIM_COVER', where='Rim Back Cover, behind the Bow Shield rim', events_leg=back['rim_back_cover']['expected'], cls='ESTIMATE',
                    note=f"{values.count(back['nothing']['expected'])} without the cover")
    states = []
    for state in d['states']:
        uncovered = [bow if u['zone'] == 'GAP-BOW' else u for u in state['uncovered']]
        if state['attitude'] == 'ENGINE_FIRST' and state['id'] != 'STOWED':
            uncovered.append(rim_back)
        states.append(dict(state, uncovered=uncovered, caption=CAPTION.get(state['id'], state['caption'])))
    names = {'L01': 'Front layers and Bow Shield', 'L02': 'Stern Shield and Rim Back Cover', 'L08': 'Dust guns', 'L10': 'Lance field'}
    return dict(d, ship=ship, states=states, layers=[dict(q, name=names.get(q['id'], q['name'])) for q in d['layers']],
                owner_questions=[q for q in d['owner_questions'] if 'Shield Skirt' not in q], front=dict(counts=counts, panel_lost=study['panel_lost'], back=back,
                                                                                                        near_layer_only=values.record(story_front_watch.RESPONSE)['counts']['without_far_layer']))


CAPTION = {
    'ACCELERATION': 'Bow first under thrust: the dust meets the front layers, then the Bow Shield. The Stern Shield trails in the dark.',
    'COAST': 'Coast at 0.016 c: engines off, the front layers and the Bow Shield lead. One telescope is latched forward, the others are stowed behind the rim.',
    'SURVEY': 'Coast survey: the forward telescope opens its lid and looks ahead.',
    'BRAKING': 'Braking, engine first: the Stern Shield, the Engine Armour and the Crown face lead. The Rim Back Cover guards the back of the Bow Shield.',
}


def build(e, d, out, revision, built, page):
    """The three pages of the dust protection study: how the ship sees dust, how it stops dust, and which side of the ship meets it."""
    out_dir, side_dir = out / 'protection', out / 'leading-side'
    for folder in (out_dir, side_dir):
        folder.mkdir(parents=True, exist_ok=True)
    model = spec.load()[0]
    d = dict(todays_front(d, model), arms=story_front_watch.arms())
    keep = ('contract', 'status', 'inputs_hash', 'model_base', 'cells', 'matrix', 'matrix_order', 'layers', 'states', 'ship', 'exposure',
            'residual', 'rule', 'front', 'arms', 'fiction_deltas')
    (side_dir / 'protection.json').write_text(json.dumps({k: d[k] for k in keep}, separators=(',', ':')))
    H, sp = d['hazard'], d['hazard']['speed']
    lab = f'../{e["kind_dir"]}/{e["folder"].name}/'
    fig = lab + 'fig/figures__'          # entry_page() publishes figures/<name> as fig/figures__<name>
    C = d['options'][d['chosen']]
    ex, res = d['exposure'], d['residual']
    grains = {r['diameter_um']: r for r in H['grains']['rows']}
    scale = {r['grain']: r for r in H['scale']['rows']}
    tg, mo = H['test_gap'], H['momentum']
    ship_length_m = model['ship']['length']['value']
    car = lambda k: scale[grains[k]['grain']]['1 t car at (km/h)']
    P = d.get('production')
    ship, today = values.ship(), values.leg_grains()
    heavy_kg = grains[180.0]['mass_kg']
    momentum_ratio = float(f'{(CAR_KG / heavy_kg) ** 0.5:.1g}')
    earlier_t = values.record('lab/studies/mission-replay/results/dpa4.json')['drive']['departure_t']

    # ---- 1. the hazard, in four steps (DUST-3 frames 1-5) ----
    ladder = ''.join(
        f'<tr><th scope="row">{esc(r["grain"])}</th><td class="num">{r["mass_kg"]:.2g} kg</td><td class="num">{g(r["energy_J"])} J</td>'
        f'<td class="num">{g(scale[r["grain"]]["1 t car at (km/h)"])} km/h</td><td>{esc(WHAT_IT_IS.get(r["diameter_um"]) or shield_terms.viewer(r["what"]))}</td></tr>'
        for r in H['grains']['rows'] if r['grain'] in scale)
    steps = f'''<ol class="dp-steps" aria-label="Why dust is the hazard">
<li><b>A grain of dust.</b> The average grain from between the stars caught inside the Solar System is about {H["grains"]["rows"][0]["diameter_um"]:.1f} µm across, too small to see. {cl("MEASURED")} The ones that
  breach a bare 5 mm wall at cruise start at {grains[56.0]["diameter_um"]:g} µm, finer than a grain of sand. {cl("EXTRAPOLATION")}</li>
<li><b>At {n(sp["speed_km_s"])} km/s.</b> Wayfarer's target speed is {ship["target_c"]:g} c. There it crosses its own {ship_length_m:.0f} m length in {ship_length_m / sp["speed_km_s"] * 1e3:.0f} µs,
  and a grain seen 1,000 km ahead arrives {sp["warning_time"]["1,000 km ahead (s)"]:.2f} s later. {cl("THEORY")}</li>
<li><b>Speed squared.</b> Every kilogram carries {sp["energy_per_kg_J"] / 1e12:.1f} TJ, as much as {values.tnt(sp["energy_per_kg_J"])} of TNT. A 0.18 mm grain carries the energy of a
  1 t car at {g(car(180.0))} km/h, on a spot microns wide in under a microsecond. {cl("THEORY")} Its push is {momentum_ratio:,.0f} times smaller than the car's: it does
  not shove the ship, it drills. How deep is a calculation, not a test. {cl("EXTRAPOLATION")}</li>
<li><b>Beyond any test.</b> Shield tests reach about 10 km/s; cruise is {tg["speed_ratio_cruise_over_light_gas_gun_10_km_s"]:.0f} times faster. The smallest grain that
  breaches a bare 5 mm wall is 6,000 times lighter than a test sphere and carries {tg["energy_ratio"]:.0f} times its energy. {cl("EXTRAPOLATION")}</li>
<li><b>Breaking it is not stopping it.</b> Vaporising a grain uses {mo["vaporise_share_of_KE"] * 1e6:.1f} parts per million of its energy and none of its momentum:
  the vapour keeps coming. Only a wall that is itself hit, or a field acting on charged matter, changes its path. {cl("THEORY")}</li></ol>'''

    # ---- 2. the stage ----
    sbtn = ''.join(f'<li role="presentation"><button type="button" role="tab" data-state="{s["id"]}" aria-selected="{str(i == 1).lower()}" '
                   f'aria-controls="stage"{" tabindex=-1" if i != 1 else ""}>{esc(STATE_TITLE[s["id"]])}'
                   f'<small>{esc(s["attitude"].replace("_", " ").lower() if s["id"] != "STOWED" else "docked")}</small></button></li>'
                   for i, s in enumerate(d['states']))
    comps = [('front', 'Front layers'), ('bow', 'Bow Shield'), ('cover', 'Rim Back Cover'), ('stern', 'Stern Shield'), ('armour', 'Engine Armour'), ('net', 'Strike Net'),
             ('eye', 'EYE turrets'), ('lance', 'Lances')]
    toggles = ''.join(f'<label data-comp="{k}"><input type="checkbox" data-layer="{k}" checked> <i class="sw sw-{k}"></i>{esc(t)}</label>' for k, t in comps)
    stage = f'''<section class="ign dp" id="dp" aria-label="Dust Protection System, state by state">
  <ol class="dp-states" id="states" role="tablist" aria-label="Flight state">{sbtn}</ol>
  <div class="dp-bar">
    <span class="nav" role="toolbar" aria-label="Sequence"><button type="button" id="play" aria-label="Play the sequence">▶ Play</button>
      <button type="button" id="prev" aria-label="Previous state">◀</button><button type="button" id="next" aria-label="Next state">▶</button></span>
    <span class="seg" role="radiogroup" aria-label="Physics view"><button type="button" role="radio" data-view="baseline" aria-checked="true">Physics only</button>
      <button type="button" role="radio" data-view="fiction" aria-checked="false">With fiction</button></span>
    <span class="seg" role="radiogroup" aria-label="Framing"><button type="button" role="radio" data-frame="ship" aria-checked="true">Whole ship</button>
      <button type="button" role="radio" data-frame="bow" aria-checked="false">Bow close</button>
      <button type="button" role="radio" data-frame="stern" aria-checked="false">Stern close</button></span>
  </div>
  <div class="stage dp-stage" id="stage" tabindex="0" aria-describedby="cap">
    <canvas id="dp-side" role="img" aria-label="Side view of Wayfarer"></canvas>

    <ul class="dp-key" aria-label="Key"><li><i class="k-vel"></i>velocity</li><li><i class="k-thrust"></i>thrust</li><li><i class="k-dust"></i>incoming grains</li>
      <li><i class="k-lead"></i>leading face</li><li class="fo"><i class="k-fd"></i>fiction, zero credit</li></ul>
    <p class="dp-banner" id="banner"></p>
    <div class="dp-side"><div class="hud" id="hud" role="region" tabindex="0" aria-label="State"></div>
      <div class="dp-aft"><canvas id="dp-aft" role="img" aria-label="View from behind the ship: the Stern Shield, the Rim Back Cover, the four engines with their Engine Armour and plume state"></canvas>
      <span>From behind, looking forward</span></div></div>
    <div class="evcap dp-cap" id="cap" aria-live="polite"></div>
    <p class="dp-tag">Drawn to scale · grains illustrative · <span id="motion"></span></p>
  </div>
  <fieldset class="dp-layers"><legend>Protection layers: switch one off to see what it shadows</legend>{toggles}</fieldset>
  <p class="meta" id="layer-note" aria-live="polite"></p>
</section>'''

    # ---- 3. the layers ----
    study, (near, far) = front_study(), d['ship']['brow']['layers']
    back = d['front']['back']
    stopped_kg = values.front()["largest_stopped_kg"][max(values.front()["largest_stopped_kg"], key=float)]
    tiles = len(d['ship']['net']['tiles'])
    cards = [
        ('front', 'Front layers', 'CANDIDATE', f'Two thin sheets on seven lances, {near["standoff_m"]:.0f} m and {far["standoff_m"]:.0f} m ahead of the shield. A grain bursts on the first one it meets, and the '
         f'burst spreads out on the way to the shield. The far sheet carries the plates and the sensor skin. The near sheet is the spare.',
         f'{study["mass_t"]["layers"] + study["mass_t"]["frames"]:.0f} t with frames, and {study["mass_t"]["lances"]:.0f} t for the lances. Stowed whenever the drive pushes harder than today\'s engines do.', None, None),
        ('bow', 'Bow Shield', 'CANDIDATE', f'One even dome, {2 * d["ship"]["brow"]["radius"]:.0f} m across, leads whenever the ship flies bow first. It takes the burst that the front layers have spread out. Together they '
         f'stop grains up to about {stopped_kg * 1e6:.1g} mg at cruise.', 'Credited by the extrapolated rules only.', None, None),
        ('cover', 'Rim Back Cover', 'CANDIDATE', f'Plates close the back of the Bow Shield rim. When the ship brakes engine first, dust that flies past the Stern Shield meets them. '
         f'They let {values.count(back["rim_back_cover"]["expected"])} grains through per leg; an open back would let through {values.count(back["nothing"]["expected"])}. '
         f'Turret Guards do the same for the arms and hinges of the telescopes.', f'{study["braking"]["cover_mass_t"]:.1f} t. It replaces the separate ring that hung behind the shield.', None, None),
        ('stern', 'Stern Shield', 'CANDIDATE', f'{len(d["ship"]["stern"]["plates"])} plates on a shallow dome {abs(d["ship"]["stern"]["x"] - d["ship"]["hull"]["aft_x"]):.2f} m behind the '
         f'Crown, cut from the same mould as the front plates, with a framed opening for each engine and one for the Lance. It leads whenever the ship brakes. Every part behind it is its own rear wall, so it adds no back plate.',
         'Joints, heating and plume loads OPEN.', 'dws_stern.webp', 'Stern Shield and Engine Armour'),
        ('armour', 'Engine Armour', 'CANDIDATE', f'The engine fronts cannot have a stand-off: the space ahead of them is the exhaust. So they carry '
         f'{d["ship"]["armour"]["thickness_m"] * 1000:.1f} mm of replaceable plate on a ring that leaves with each engine, with a lip that closes the gap to the port.'
         + (f' The plate starts at r {P["armour_r_in_m"]:g} m, where its hottest band runs at {P["armour_hottest_K"]:,} K, under the 2,400 K ceiling.' if P else ''),
         f'{C["armour_t"]:.0f} t, the heaviest layer. The four exhaust bores stay bare.', None, None),
        ('net', 'Strike Net', 'CANDIDATE', f'{tiles} impact tiles on every leading face: they count hits and their size and place, on their own power, with a battery logger. '
         'The principle of the New Horizons dust counter.' + (' On the hot Stern Shield and Engine Armour the tiles are a refractory class (acoustic sensors on the '
         'shaded edge frames, impact-plasma grids), because plastic film melts there.' if P else ''), f'Measures; protects nothing. About {d["budgets"]["power"]["strike_net_W"]:.0f} W. Not an emergency view (W5).', None, None),
        ('eye', 'EYE telescope turrets', 'CANDIDATE', ('Four telescopes in armoured turrets at the Bow Shield rim. F1 swings out and latches '
         'forward before every burn and stays there through the coast; F1 and F2 lean out 35° to look past the plumes while braking. Arms move only with the engines off.')
         if P else ('Four telescopes in armoured turrets at the Bow Shield rim. Stowed and shuttered by default; one swings out past the rim '
         'for a budgeted look ahead, and two lean out 35° to look past the plumes while braking. Arms move only with the engines off.'),
         'Fail-safe: spring-stowed, lid closed on power loss.' + (' The turret table is a candidate until the owner confirms it (U3).' if P else ''), None, None),
        ('fiction', 'Lance field, dust guns, plume and Veil', 'FICTIONAL', 'The lance field can only turn charged gas. The dust guns have three tools: a curtain for the turn, light for a small piece and a hammer for a rock, both seen early. The wide braking plume and '
         'the Veil, a cloud far ahead, are proposals. They appear only in the Fiction view, dashed.',
         'Zero protection credit in every count on this page.', None, None),
    ]
    lc = ''
    for key, title, std, what, limit, img, alt in cards:
        if img and not (e['folder'] / 'figures' / img).exists():
            raise RuntimeError(f'protection page: {img} is not among the committed DUST-5 figures')
        pic = (f'<figure class="dp-crop"><img src="{fig}{img}" alt="{esc(alt)}: model render of the DUST-5 candidate" loading="lazy" width="1600" height="486">'
               f'</figure>') if img else ''
        lc += (f'<article class="card dp-card" data-comp="{key}"><h3><i class="sw sw-{key}"></i>{esc(title)} {cl(std)}</h3>{pic}<p>{esc(what)}</p>'
               f'<p class="meta">{esc(limit)}</p></article>')
    mass = (f'Today\'s front is {study["added_dry_t"]:.0f} t heavier than the earlier one and needs {study["added_propellant_t"]:.0f} t more propellant. The engine-first layers were worked out at '
            f'{C["installed_t"]:.0f} t together with a ring that is gone now. They block {100 * d["radiator"]["hot_view_blocked"][d["chosen"]]:.2f} % of the hot radiators\' view and need no power.')

    # ---- 4. what still gets through ----
    extra = ''
    if P:
        cm = P['curtain_loss_ms']
        gaps = '; '.join(NO_LOOK_AHEAD[x['state']] for x in P['observation']['gaps'])
        extra = (f'<ul class="dp-gaps"><li>{cl("THEORY")} <b>If the exhaust curtain fails under thrust</b>, the inner Stern Shield and inner Engine Armour reach their '
                 f'ceiling in {cm[0]:g} to {cm[1]:g} ms: they burn up in such a failure and have to be replaced. {cl("OPEN")}</li>'
                 f'<li>{cl("THEORY")} <b>Heat not yet booked.</b> In the fiction view the stern absorbs about {P["stern_absorbed_GW"]:g} GW from the plumes and relays about '
                 f'{P["relayed_onto_hot_MW"]:.0f} MW onto the hot radiators; the heat budget does not count it yet.</li>'
                 f'<li>{cl("CANDIDATE")} <b>Times with no look ahead:</b> {gaps}. An independent emergency view that works with every turret stowed and no ship power '
                 f'is still a requirement, not a design. {cl("OPEN")}</li></ul>')
    rn, rl, rh = res['ref_NOMINAL'], res['ref_LOW'], res['ref_HIGH']
    rrow = lambda k, t: (f'<tr><th scope="row">{t}</th><td class="num">{g(rl[k])}</td><td class="num"><b>{g(rn[k])}</b></td><td class="num">{g(rh[k])}</td>'
                         f'<td class="num">{g(res["inbound_NOMINAL"][k])}</td></tr>')
    left = f'''<div class="scroll" tabindex="0"><table><caption>Expected grains that get through on one leg of an earlier flight plan, with a {earlier_t:,.0f} t ship {cl("ESTIMATE")}</caption>
<thead><tr><th scope="col">Engine first</th><th scope="col">Thin dust</th><th scope="col">Expected dust</th><th scope="col">Worst case</th><th scope="col">Braking inbound</th></tr></thead>
<tbody>{rrow("disc", "Behind the Stern Shield")}{rrow("armoured", "Engine Armour")}{rrow("bores", "The four exhaust bores (cannot be covered)")}</tbody></table></div>
<ul class="dp-gaps">
<li>{cl("ESTIMATE")} <b>Bow first, about {values.count(today["expected"])} grains get past the Bow Shield on one leg of today's ship</b> (from {values.count(today["low"])} in thin dust to
  {values.count(today["high"])} in the worst case). The front layer flies {far["standoff_m"]:.0f} m ahead, so a burst has room to spread. If one of its panels is lost, the count rises to
  {values.count(d["front"]["panel_lost"])} until drones replace it. In the worst dust the front is not enough.</li>
<li>{cl("ESTIMATE")} <b>Two counts for one front.</b> {values.two_flight_plans()}</li>
<li>{cl("ESTIMATE")} <b>Engine first, the back of the Bow Shield</b> lets {values.count(back["rim_back_cover"]["expected"])} grains through on one leg, and the open telescope windows {values.count(back["turret_windows_open"]["expected"])} if they watch all the way.</li>
<li>{cl("EXTRAPOLATION")} <b>The counts are not proven.</b> {values.shield_doubt()}</li>
<li>{cl("ESTIMATE")} <b>The flip.</b> For 300 s the long side of the ship leads with no layer in front of it: {g(ex["reference"]["flip_side"])} grains per leg in that earlier plan, {g(ex["flip_per_hour"]["reference"])} per hour if the turn hangs.</li>
<li>{cl("ESTIMATE")} <b>Where the ship brakes matters.</b> Braking inbound through the Kuiper belt multiplies every engine-first count; so the ship brakes beyond the thickest dust.</li>
<li>{cl("OPEN")} <b>The rule.</b> The design aim is {d["rule"]:g} grains per mission for the whole ship. The front is close to it on one leg, but several legs add up, and the four open
  exhaust bores exceed it alone.</li>
<li>{cl("THEORY")} <b>Fields and the plume count zero.</b> A grain carries so little charge for its weight that no field on the ship can turn it. Every number above holds with all fiction switched off.</li></ul>
{extra}
<p class="meta">Every count is an estimate on the dust-impacts rules, extrapolated 40 to 480 times above any test speed: a ranking, not a capability. No count here shows
that the ship survives a mission.</p>'''

    standing = ('The model builds this system: the front layers on their lances, the domed Bow Shield with the Rim Back Cover, the telescope turrets, the Stern Shield, '
                'the Engine Armour, the Strike Net and the stern Lance, as in Explore Ship. The front is counted anew for today\'s shape; the stern keeps the counts of an earlier '
                'study of the same layout. No part of this has been tested at this speed.')
    oq = ''.join(f'<li>{esc(q)}</li>' for q in d['owner_questions'])
    op = ''.join(f'<li>{esc(o)}</li>' for o in d['open'])
    fd = ''.join(f'<li><code>{esc(f["id"])}</code> {esc(f["title"])}</li>' for f in d['fiction_deltas'])
    names = ''.join(f'<tr><th scope="row">{esc(a)}</th><td>{esc(b)}</td></tr>' for a, b in [('Rim Back Cover', 'takes the place of the Shield Skirt or Brow skirt (DUST-5), a separate ring that the ship no longer has'),
                                                                                                              *((a, b) for a, b in d['legacy_names'] if a != 'Shield Skirt')])
    mb = d['model_base']
    certainty = story_certainty.section(
        'The energy of a grain is simple and certain. What it does to a shield at this speed is worked out from much slower tests, so the counts could be wrong by hundreds of times.',
        'Step from Coast to Braking in the picture above and read "Gets through". Which face leads is geometry and will not change. The number beside it is the part that could move. '
        'Then <a href="../dust/">hit one grain yourself</a> and compare the test speed with cruise.',
        story_certainty.dust_rows())
    pins = ', '.join(f'{k} <code>{esc(str(v))}</code>' for k, v in mb.items())
    body = f'''<header><p class="eyebrow">Simulation · dust protection</p><h1>{SIM_NAME["protection"]}</h1>
<p class="lead">At 0.016 c, the speed Wayfarer is designed for, a grain a fifth of a millimetre across carries the energy of a car at {g(car(180.0))} km/h. Wayfarer sees, acts early, breaks, guides and stops: telescopes, dust guns, front layers, lances and shield. Send something at the ship and watch what it does.</p>
</header>
{story_front_watch.section(out_dir)}
<p id="leg">This happens inside <a href="../mission/">the whole 0.016 c leg</a>. Hit <a href="../dust/">one grain against the shield</a> yourself, or see <a href="../leading-side/">which side of the ship meets the dust</a>.</p>
<section id="hazard"><h2>Why dust is the hazard</h2>{steps}
<details><summary>Grain by grain at cruise</summary><div class="scroll" tabindex="0"><table><thead><tr><th scope="col">Grain</th><th scope="col">Mass</th>
<th scope="col">Energy at 0.016 c</th><th scope="col">Same energy as a 1 t car at</th><th scope="col">What it is</th></tr></thead><tbody>{ladder}</tbody></table></div>
<p class="meta">{esc(H["speed"]["note"])} {esc(tg["note"])}</p></details></section>
<section id="left"><h2>What still gets through</h2>{left}</section>
{certainty}
<section id="standing"><h2>What this is, and what it is not</h2>
<p><a href="{lab}">The study behind this page</a> · <a href="../mission/">the whole 0.016 c leg</a></p>
<ul><li><b>A candidate on the real ship.</b> {standing}</li>
<li><b>Environmental protection only.</b> The dust guns turn to every side, but only against dust; directions toward the ship are blocked. They are fiction and count zero.</li>
<li><b>Decisions still open.</b><ul>{oq}</ul></li>
<li><b>Engineering still open.</b><ul>{op}</ul></li></ul>
<details><summary>Proposed Fiction Deltas behind the dashed layers</summary><ul>{fd}</ul></details>
<details><summary>Names on this page and in the lab records</summary><div class="scroll" tabindex="0"><table><tbody>{names}</tbody></table></div></details>
<details><summary>Sources and pins</summary><p>Data: <a href="{REPO}lab/variants/whole-ship-dust-protection/results/dws.json" rel="noopener">dws.json</a> and
<a href="{REPO}lab/variants/whole-ship-dust-protection/results/states.json" rel="noopener">states.json</a> (DUST-5, inputs {esc(d["inputs_hash"])}), the hazard examples of
DUST-1 and the architecture of DUST-4 (<a href="{REPO}lab/studies/dust-protection-system/REPORT.md" rel="noopener">report</a>). Pins: {pins}.</p></details></section>'''
    body = story_fold.records(body, keep=('What still gets through', story_certainty.TITLE), basis=('What this is, and what it is not',), rename={'What this is, and what it is not': 'Source and basis: what this is, and what it is not'})
    (out_dir / 'index.html').write_text(page(SIM_NAME['protection'], 'How Wayfarer protects itself from dust at 0.016 c: the hazard, the layered '
                                             'passive protection on the ship through every flight state, and what still gets through.',
                                             body, 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/'),))
    watch_dir = out / 'dust-watch'
    watch_dir.mkdir(exist_ok=True)
    watch = f'''<header><p class="eyebrow">Simulation · dust protection</p><h1>{SIM_NAME["dust-watch"]}</h1>
<p class="lead">Telescopes on arms look past the shield. How far ahead they find a piece decides what the ship can still do about it.</p></header>
{story_front_watch.section(out_dir, '../protection/')}
<section id="more"><h2>What seeing cannot do</h2><p>Most dust is too small to be seen at all. <a href="../protection/">{SIM_NAME["protection"]}</a></p></section>'''
    (watch_dir / 'index.html').write_text(page(SIM_NAME['dust-watch'], 'How Wayfarer looks for dust and rocks ahead, and why seeing them early matters most.',
                                               story_fold.records(watch, keep=('What seeing cannot do',), basis=(), rename={}), 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/')))
    side = f'''<header><p class="eyebrow">Simulation · dust protection</p><h1>{SIM_NAME["leading-side"]}</h1>
<p class="lead">The side of the ship that flies first meets the dust. The ship speeds up bow first and brakes engines first, so both ends need their own protection.</p>
</header>
{stage}
<section id="layers"><h2>What each layer does</h2><div class="dp-cards">{lc}</div>
<p class="meta">{cl("CANDIDATE")} {esc(mass)} The ship's mass budget does not read these numbers.</p></section>
<section id="counted"><h2>How the counts were made</h2><ul class="dp-gaps">
<li>{cl("ESTIMATE")} <b>Two flight plans, one front.</b> {values.two_flight_plans()}</li>
<li><b>States, not a simulation.</b> Each state is a row of the DPA-4 mission replay with the DUST-4 state matrix; nothing here is simulated again. The flip is drawn mid-turn; time is not to scale.</li>
<li><b>Everything else about these numbers</b> is on <a href="../protection/#left">What still gets through</a>.</li></ul></section>'''
    side = story_fold.records(side, keep=(), basis=(), rename={})
    (side_dir / 'index.html').write_text(page(SIM_NAME['leading-side'], 'Turn Wayfarer through a whole flight and see which side meets the dust, and which part guards it.',
                                              side, 2, revision, built, LEADING_SIDE_HEAD, kind='sim', crumb=('Simulations', 'simulations/')))
    return ['engineering/protection/index.html', 'engineering/dust-watch/index.html', 'engineering/leading-side/index.html']
