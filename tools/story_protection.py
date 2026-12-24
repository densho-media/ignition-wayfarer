"""engineering/protection/: the Dust Protection System experience (DUST-6, issue #67, program #61). From a grain of sand to the 0.016 c hazard,
then the layered response on the actual ship: Bow Shield, Shield Skirt, Stern Shield, Engine Armour and Strike Net, the EYE telescope turrets
and the Lances, through acceleration, coast, survey, flip, braking, engine out and power loss, and what still gets through.

Reads the DUST-5 variant's `site.py --json` (lab/variants/whole-ship-dust-protection: results/dws.json and states.json with the DUST-1,
DUST-4, DPA-3 and DPA-4 evidence they rest on; never runs a model), writes the page and one data file (protection.json).
web/engineering/protection.js draws the candidate to scale on a 2-D canvas from that file and adds no number. The model renders are the
DUST-5 figures the lab entry page already publishes (engineering/variants/whole-ship-dust-protection/fig/), shown here cropped, not copied:
no new render, no model download, no 3D runtime. Nothing here is a production, canon or register change: the page states each standing.
"""
import json
from html import escape as esc

import science_values as values
import shield_terms
import spec
import story_certainty
import story_fold
from wos import SIM_NAME

HEAD = '''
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


def cl(key, text=None):
    return f'<span class="cl cl-{key}">{esc(text or LABEL[key])}</span>'


def n(v, p=0):
    return f'{v:,.{p}f}'


def g(v, p=2):
    """A count as the lab writes it: whole numbers above 10, two significant figures below."""
    return f'{v:,.0f}' if v >= 10 else (f'{v:.{p}g}' if v > 0 else '0')


def build(e, d, out_dir, revision, built, page):
    out_dir.mkdir(parents=True, exist_ok=True)
    keep = ('contract', 'status', 'inputs_hash', 'model_base', 'cells', 'matrix', 'matrix_order', 'layers', 'states', 'ship', 'exposure',
            'residual', 'rule', 'brow_standoff', 'chosen', 'options', 'fiction_deltas')
    (out_dir / 'protection.json').write_text(json.dumps({k: d[k] for k in keep}, separators=(',', ':')))
    H, sp = d['hazard'], d['hazard']['speed']
    lab = f'../{e["kind_dir"]}/{e["folder"].name}/'
    fig = lab + 'fig/figures__'          # entry_page() publishes figures/<name> as fig/figures__<name>
    C = d['options'][d['chosen']]
    ex, res, bs = d['exposure'], d['residual'], d['brow_standoff']
    grains = {r['diameter_um']: r for r in H['grains']['rows']}
    scale = {r['grain']: r for r in H['scale']['rows']}
    tg, mo = H['test_gap'], H['momentum']
    ship_length_m = spec.load()[0]['ship']['length']['value']
    car = lambda k: scale[grains[k]['grain']]['1 t car at (km/h)']
    P = d.get('production')
    ship, today, test = values.ship(), values.leg_grains(), values.shield_test()
    heavy_kg = grains[180.0]['mass_kg']
    momentum_ratio = float(f'{(CAR_KG / heavy_kg) ** 0.5:.1g}')
    earlier_t = values.record('lab/studies/mission-replay/results/dpa4.json')['drive']['departure_t']

    # ---- 1. the hazard, in four steps (DUST-3 frames 1-5) ----
    ladder = ''.join(
        f'<tr><th scope="row">{esc(r["grain"])}</th><td class="num">{r["mass_kg"]:.2g} kg</td><td class="num">{g(r["energy_J"])} J</td>'
        f'<td class="num">{g(scale[r["grain"]]["1 t car at (km/h)"])} km/h</td><td>{esc(shield_terms.viewer(r["what"]))}</td></tr>'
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
    sbtn = ''.join(f'<li><button type="button" role="tab" data-state="{s["id"]}" aria-selected="{str(i == 1).lower()}" '
                   f'aria-controls="stage"{" tabindex=-1" if i != 1 else ""}>{esc(STATE_TITLE[s["id"]])}'
                   f'<small>{esc(s["attitude"].replace("_", " ").lower() if s["id"] != "STOWED" else "docked")}</small></button></li>'
                   for i, s in enumerate(d['states']))
    comps = [('bow', 'Bow Shield'), ('skirt', 'Shield Skirt'), ('stern', 'Stern Shield'), ('armour', 'Engine Armour'), ('net', 'Strike Net'),
             ('eye', 'EYE turrets'), ('lance', 'Lances')]
    toggles = ''.join(f'<label data-comp="{k}"><input type="checkbox" data-layer="{k}" checked> <i class="sw sw-{k}"></i>{esc(t)}</label>' for k, t in comps)
    stage = f'''<section class="ign dp" id="dp" aria-label="Dust Protection System, state by state">
  <h2 class="dp-h">The ship's answer, state by state</h2>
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
    <div class="dp-side"><div class="hud" id="hud" aria-label="State"></div>
      <div class="dp-aft"><canvas id="dp-aft" role="img" aria-label="View from behind the ship: the Stern Shield, the Shield Skirt, the four engines with their Engine Armour and plume state"></canvas>
      <span>From behind, looking forward</span></div></div>
    <div class="evcap dp-cap" id="cap" aria-live="polite"></div>
    <p class="dp-tag">Drawn to scale · grains illustrative · <span id="motion"></span></p>
  </div>
  <fieldset class="dp-layers"><legend>Protection layers: switch one off to see what it shadows</legend>{toggles}</fieldset>
  <p class="meta" id="layer-note" aria-live="polite"></p>
</section>'''

    # ---- 3. the layers ----
    L = {l['id']: l for l in d['layers']}
    tiles = len(d['ship']['net']['tiles'])
    cards = [
        ('bow', 'Bow Shield', 'CANDIDATE', f'The 90 m shield at the bow (the Brow) and its stand-off stack lead whenever the ship flies bow first. A disruptor layer 2 m ahead breaks a grain into a '
         f'spreading cloud that the shield face then absorbs. It stops grains to about 7 µg at cruise; larger ones get through (below).',
         'Stack and mass OPEN (OD-014). Credited by the extrapolated rules only.', 'dws_brow.webp', 'Bow Shield from behind, with the Shield Skirt ring'),
        ('skirt', 'Shield Skirt', 'CANDIDATE', f'A ring of {len(d["ship"]["skirt"]["segments"])} segments (r {d["ship"]["skirt"]["r"][0]:g}-{d["ship"]["skirt"]["r"][1]:g} m) hung '
         f'{d["ship"]["skirt"]["strut_from_x"] - d["ship"]["skirt"]["x"]:.1f} m behind the Bow Shield rim. Engine first it shadows the back of the shield and the stowed turrets, '
         'so the Stern Shield can stop at the radiator radius.', 'Fixed, not deployable (W1).', None, None),
        ('stern', 'Stern Shield', 'CANDIDATE', f'{len(d["ship"]["stern"]["segments"])} bumper segments on a disc {abs(d["ship"]["stern"]["x"] - d["ship"]["hull"]["aft_x"]):.2f} m behind the '
         f'Crown, with a port for each engine and one for the Lance. It leads whenever the ship brakes. Every part behind it is its own rear wall, so it adds no back plate.',
         f'{C["panels_t"]:.1f} t of panels on {C["supports_t"]:.1f} t of supports; joints, heating and plume loads OPEN.', 'dws_stern.webp', 'Stern Shield and Engine Armour'),
        ('armour', 'Engine Armour', 'CANDIDATE', f'The engine fronts cannot have a stand-off: the space ahead of them is the exhaust. So they carry '
         f'{d["ship"]["armour"]["thickness_m"] * 1000:.1f} mm of replaceable plate on a ring that leaves with each engine, with a lip that closes the gap to the port.'
         + (f' The plate starts at r {P["armour_r_in_m"]:g} m, where its hottest band runs at {P["armour_hottest_K"]:,} K, under the 2,400 K ceiling.' if P else ''),
         f'{C["armour_t"]:.0f} t, the heaviest layer. The four exhaust bores stay bare.', 'dws_3q_aft.webp', 'The stern from three-quarter aft'),
        ('net', 'Strike Net', 'CANDIDATE', f'{tiles} impact tiles on every leading face: they count hits and their size and place, on their own power, with a battery logger. '
         'The principle of the New Horizons dust counter.' + (' On the hot Stern Shield and Engine Armour the tiles are a refractory class (acoustic sensors on the '
         'shaded edge frames, impact-plasma grids), because plastic film melts there.' if P else ''), f'Measures; protects nothing. About {d["budgets"]["power"]["strike_net_W"]:.0f} W. Not an emergency view (W5).', None, None),
        ('eye', 'EYE telescope turrets', 'CANDIDATE', ('Four telescopes in armoured turrets at the Bow Shield rim, where the old wells were. F1 swings out and latches '
         'forward before every burn and stays there through the coast; F1 and F2 lean out 35° to look past the plumes while braking. Arms move only with the engines off.')
         if P else ('Four telescopes in armoured turrets at the Bow Shield rim. Stowed and shuttered by default; one swings out past the rim '
         'for a budgeted look ahead, and two lean out 35° to look past the plumes while braking. Arms move only with the engines off.'),
         'Fail-safe: spring-stowed, lid closed on power loss.' + (' The turret table is a candidate until the owner confirms it (U3).' if P else ''), None, None),
        ('fiction', 'Fields, plume, Veil and Crown', 'FICTIONAL', 'The Lance fields can only turn charged or ionised matter; the wide braking plume and the Crown '
         'close-in role are proposed Fiction Deltas; the Veil is a far stand-off cloud. They appear only in the Fiction view, dashed.',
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
    mass = (f'{P["dps_t"]:.2f} t for the whole system with the C/SiC stern frame; ' if P else '') + (f'{C["installed_t"]:.1f} t installed for the engine-first layers (DUST-4 band {d["budgets"]["dust4_band_t"]["LOW"]:.0f}-{d["budgets"]["dust4_band_t"]["HIGH"]:.0f} t), '
            f'{100 * d["radiator"]["hot_view_blocked"][d["chosen"]]:.2f} % of the hot radiators\' view, {d["budgets"]["power"]["passive_W"]:.0f} W for the passive layers.')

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
    gap = ex['reference']['brow']
    left = f'''<div class="scroll" tabindex="0"><table><caption>Expected grains that get through on one leg of an earlier flight plan, with a {earlier_t:,.0f} t ship {cl("ESTIMATE")}</caption>
<thead><tr><th scope="col">Engine first</th><th scope="col">Thin dust</th><th scope="col">Expected dust</th><th scope="col">Worst case</th><th scope="col">Braking inbound</th></tr></thead>
<tbody>{rrow("disc", "Behind the Stern Shield")}{rrow("armoured", "Engine Armour")}{rrow("bores", "The four exhaust bores (cannot be covered)")}</tbody></table></div>
<ul class="dp-gaps">
<li>{cl("ESTIMATE")} <b>Bow first, about {n(today["expected"])} grains get past the Bow Shield on one leg of today's ship</b> (from {g(today["low"])} in thin dust to
  {n(today["high"])} in the worst case). The earlier flight plan drawn above gives {n(gap)}: a heavier ship on a slightly different path, the same dust. To stop them with distance alone, the front layer would have to fly {bs["reference"]["NOMINAL"]["standoff_m"]:.0f} m ahead; it flies 2 m ahead. This is the largest open gap,
  and no layer on this page closes it.</li>
<li>{cl("EXTRAPOLATION")} <b>The counts are probably too high.</b> At 7 km/s our shield rule stops {test["stricter"]:.0f} times less mass than a double wall NASA has tested. We keep
  the strict rule because nothing tests either one at cruise speed.</li>
<li>{cl("ESTIMATE")} <b>The flip.</b> For 300 s the long side of the ship leads with no layer in front of it: {g(ex["reference"]["flip_side"])} grains per leg in that earlier plan, {g(ex["flip_per_hour"]["reference"])} per hour if the turn hangs.</li>
<li>{cl("ESTIMATE")} <b>Where the ship brakes matters.</b> Braking inbound through the Kuiper belt multiplies every engine-first count; so the ship brakes beyond the thickest dust.</li>
<li>{cl("OPEN")} <b>The rule.</b> The design aim is {d["rule"]:g} grains per mission for the whole ship. No layout of layers meets it yet: the bow in cruise and the four open
  exhaust bores each exceed it alone.</li>
<li>{cl("THEORY")} <b>Fields and the plume count zero.</b> A grain carries so little charge for its weight that no field on the ship can turn it. Every number above holds with all fiction switched off.</li></ul>
{extra}
<p class="meta">Every count is an estimate on the dust-impacts rules, extrapolated 40 to 480 times above any test speed: a ranking, not a capability. No count here shows
that the ship survives a mission.</p>'''

    standing = (f'The production model now builds this system as a candidate: the closed Bow Shield with the EYE turrets, the Crown girder, the Stern Shield, '
                f'Shield Skirt, Engine Armour, Strike Net and stern Lance, as in Explore Ship. The counts on this page are the DUST-5 counts on the same layout. '
                f'Nothing is canon, no layer earns protection credit, and the {P["applied_t"][0]:.0f} to {P["applied_t"][1]:.0f} t the whole change adds is not in the ship\'s '
                f'mass budget yet.' if P else 'The geometry is the DUST-5 variant, laid on the released ship with the accepted Bow Shield closure (#51), the EYE turrets '
                f'and the #57 Crown girder. The production model has none of it yet.')
    oq = ''.join(f'<li>{esc(q)}</li>' for q in d['owner_questions'])
    op = ''.join(f'<li>{esc(o)}</li>' for o in d['open'])
    fd = ''.join(f'<li><code>{esc(f["id"])}</code> {esc(f["title"])}</li>' for f in d['fiction_deltas'])
    names = ''.join(f'<tr><th scope="row">{esc(a)}</th><td>{esc(b)}</td></tr>' for a, b in d['legacy_names'])
    mb = d['model_base']
    stopped = values.record('lab/studies/dust-impacts/results/dust.json')
    certainty = story_certainty.section(
        'The energy of a grain is simple and certain. What it does to a shield at this speed is worked out from much slower tests, so the counts could be wrong by hundreds of times.',
        'Step from Coast to Braking in the picture above and read "Not covered". Which face leads is geometry and will not change. The number beside it is the part that could move. '
        'Then <a href="../dust/">hit one grain yourself</a> and compare the test speed with cruise.',
        story_certainty.dust_rows(stopped['largest_stopped_cruise_range_kg'], min(stopped['largest_stopped_kg'].values())))
    pins = ', '.join(f'{k} <code>{esc(str(v))}</code>' for k, v in mb.items())
    body = f'''<header><p class="eyebrow">Simulation · dust protection</p><h1>{SIM_NAME["protection"]}</h1>
<p class="lead">At 0.016 c, the speed Wayfarer is designed for, a grain a fifth of a millimetre across carries the energy of a car at {g(car(180.0))} km/h. Wayfarer answers with passive walls, a net that feels every hit and strict rules
for when anything may move. Step through a leg and see which face leads, what protects it, and what still gets through.</p>
</header>
{stage}
<section id="hazard"><h2>Why dust is the hazard</h2>{steps}
<details><summary>Grain by grain at cruise</summary><div class="scroll" tabindex="0"><table><thead><tr><th scope="col">Grain</th><th scope="col">Mass</th>
<th scope="col">Energy at 0.016 c</th><th scope="col">Same energy as a 1 t car at</th><th scope="col">What it is</th></tr></thead><tbody>{ladder}</tbody></table></div>
<p class="meta">{esc(H["speed"]["note"])} {esc(tg["note"])}</p></details></section>
<section id="layers"><h2>What each layer does</h2><div class="dp-cards">{lc}</div>
<p class="meta">{cl("CANDIDATE")} {esc(mass)} The ship's mass budget does not read these numbers.</p></section>
<section id="left"><h2>What still gets through</h2>{left}</section>
{certainty}
<section id="standing"><h2>What this is, and what it is not</h2>
<p><a href="{lab}">The study behind this page</a> · <a href="../mission/">the whole 0.016 c leg</a></p>
<ul><li><b>A candidate on the real ship.</b> {standing}</li>
<li><b>States, not a simulation.</b> Each state is a row of the DPA-4 mission replay with the DUST-4 state matrix; nothing here is simulated again. The flip is drawn
  mid-turn; time is not to scale.</li>
<li><b>Environmental protection only.</b> Nothing on this page aims, fires or destroys. The Crown role appears only as a named, uncredited proposal.</li>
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
                                             body, 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/'),
                                             guide=('protection', 'Which face of the ship meets the dust in each flight state, what protects it, and what gets through.',
                                                    'Press Play, then switch a layer off during Braking.', ('What still gets through', '#left'))))
    return True
