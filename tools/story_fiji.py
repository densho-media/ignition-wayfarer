"""engineering/fiji-drive/: The Fiji Drive, journey step XD-1 (issue #42). How a fusion burn becomes a directed push in IGNITION, and how
the released Distributed Fiji Crown (four engines, one hub) sits at Wayfarer's stern.

Reads (never runs) the one mass and operations owner data/architecture/fiji_crown.json (FDA Phase VI, written by
lab/studies/fiji-drive-architecture/phase6/fda6.py), the [fiji_crown] parameters and the engine drawer text of src/wayfarer/fiji_crown.py
(ANATOMY, the same words the Explore Ship engine drawer shows). Writes one page with its data embedded; web/engineering/fiji.js makes the
schematic cutaway, the crown and the thrust table interactive. No 3D runtime of its own: the model link opens the existing Explore Ship
engine inspection. Nothing here is a production, canon or register change: the page reports their standing.
"""
import json
import math
from html import escape as esc
from pathlib import Path
from wos import SIM_NAME

import science_values as values
import story_fold

ROOT = Path(__file__).resolve().parents[1]

REPO = 'https://github.com/densho-media/ignition-wayfarer/blob/main/'
HEAD = '''
<link rel="stylesheet" href="../ignition.css">
<link rel="stylesheet" href="../fiji.css">
<script type="module" src="../fiji.js"></script>'''

# Three standings kept apart on the page (issue #42): real physics, the proposed Fiji mechanisms (Track F register entries that are still
# PROPOSED), and what stays open (unresolved Fiction Deltas and research gaps). Two more say what is released and what canon still locks.
STAND = {'PHYSICS': ('KNOWN', 'real physics'), 'PROPOSED': ('PROPOSED', 'proposed Fiji mechanism'), 'OPEN': ('OPEN', 'open'),
         'RELEASED': ('RELEASED', 'released engineering'), 'LOCKED': ('LOCKED', 'locked canon')}

# The modes of the operating specification, with their standing in the proposed canon amendment (phase6/CANON_AMENDMENT_P6.md section 4).
MODE_STANDING = {'economy': 'modelled sizing point', 'ordinary': 'provisional target', 'performance': 'intended, conditional',
                 'surge': 'intended, conditional', 'emergency': 'intended, conditional (Fortress-F, crew in the Burn Stack)'}

# The schematic parts of one engine: (id, category for the drawer text, label). Categories are the Explore Ship drawer's (fiji_crown.ANATOMY).
PARTS = (('reaction', 'FUSION_REACTION', 'Fusion region'), ('lattice', 'MAGNETIC_COILS', 'Fiji lattice and seed rings'),
         ('nozzle', 'MAGNETIC_NOZZLE', 'Magnetic nozzle'), ('fuel', 'FUEL', 'Fuel and reaction mass'),
         ('shield', 'SHIELDING', 'Shield and shadow crown'), ('heat', 'HOT_THERMAL', 'Hot circuit and rim radiators'),
         ('protect', 'ELECTRICAL', 'Seed field and protection'), ('structure', 'STRUCTURE', 'Thrust structure'))

# The component ledger of one engine (fiji_crown.json ledger.per_engine_t) in plain words.
LEDGER_WORDS = {'fusion_region_field_system': 'Fusion region and field system', 'shield_core': 'Forward shield core', 'shield_ring': 'Forward shield ring',
                'local_shadow_crown': 'Local shadow crown', 'nozzle_coils': 'Nozzle loops', 'thrust_structure': 'Thrust structure',
                'reaction_mass_injection': 'Reaction-mass injection', 'local_services': 'Local services', 'hub_trunk_lines': 'Hub trunk lines'}


def st(key):
    c, w = STAND[key]
    return f'<span class="st st-{c}">{esc(w)}</span>'


def data(spec):
    import fiji_crown as fc
    D = json.loads((ROOT / spec['fiji_crown']['configurations']).read_text())
    sel = spec['fiji_crown']['selected_configuration']
    C = D['configurations'][sel]
    ops = C['operations']; hub = spec['fiji_crown']['hub']; core = spec['fiji_crown']['core']
    modes = [{'id': m['mode'], 'g': m['accel_g'], 'duration_s': m['duration_s'], 'rules': m['rules'], 'standing': MODE_STANDING.get(m['mode']),
              **({'departure': m['departure'], 'end': m['end']} if 'departure' in m else {})} for m in ops['modes']]
    return {
        'contract': 'WF_FIJI_DRIVE_EXPLAINER', 'configuration': sel, 'label': C['label'], 'track': C['track'], 'status': D['status'],
        'eta': C['ship']['jet_TW'] / C['ship']['fusion_TW'],
        'ship': {k: C['ship'][k] for k in ('departure_t', 'end_t', 'thrust_MN', 'fusion_TW', 'jet_TW', 'hot_T_needed_K', 'four_burn_v_c')},
        've_m_s': C['ve_m_s'], 'design_g': C['design_accel_g'], 'district_t': C['district_t'], 'ledger': C['ledger'],
        'modes': modes, 'reduced_engine': C['missions']['reduced_engine'], 'energy': ops['energy'], 'research_items': ops['research_items'],
        'needed': C['needed'], 'verdicts': C['verdicts'],
        'engines': [{'id': f'N{j}', 'az_deg': az} for j, az in ((1, 45), (2, 135), (3, -45), (4, -135))],   # azimuth from +Y toward +Z
        'pairs': [['N1', 'N4'], ['N2', 'N3']], 'partner_lag_s': D['fortress']['partner_lag_s'],
        'geometry': {**D['geometry'], 'shield_radii_m': [spec['fiji_crown']['engine']['shield_forward_radius_m'], spec['fiji_crown']['engine']['shield_aft_radius_m']],
                     'crown_radius_m': core['crown_radius_m'], 'crown_inner_m': core['crown_inner_radius_m'], 'lattice_r_m': core['radii']['lattice'],
                     'band_r_m': core['radii']['band'], 'curtain_m': core['curtain_thickness_m'], 'dump_ring': core['dump_ring'],
                     'hub_r_m': hub['deck_radius_m']},
        'hub': {'banks_per_engine': hub['charge_banks_per_engine'], 'bank': hub['bank'], 'crawlers': hub['crawlers'], 'spares_racks': hub['spares_racks']},
        'root': D['root'], 'radiation': {k: D['radiation'][k] for k in ('intercepted_TW', 'replenishment_kg_s', 'curtain_share_of_exhaust_flow',
                                                                         'gas_pressure_GPa_at_1eV', 'magnetic_pressure_GPa', 'gap', 'requirements')},
        'requirements': D['technology_requirements'], 'register_revisions': D['register_revisions'],
        'reference': {k: {'label': v['label'], 'track': v['track'], 'district_t': v['district_t'], 'design_g': v['design_accel_g'],
                          'v_c': v['verdicts']['four_burn_v_c'], 'hot_K': v['ship']['hot_T_needed_K']} for k, v in D['configurations'].items()},
        'anatomy': {k: v for k, v in fc.ANATOMY.items()},
        'parts': [{'id': i, 'cat': c, 'label': l} for i, c, l in PARTS],
        'sources': {'fiji_crown': spec['fiji_crown']['configurations'], 'inputs_hash': D['inputs_hash'], 'generator': D['provenance']['generator'],
                    'anatomy': 'src/wayfarer/fiji_crown.py ANATOMY', 'parameters': 'data/wayfarer_3d.toml [fiji_crown]'},
    }


# ---- the schematic cutaway of one engine (engine frame: x forward, r radial; drawn bow to the right, the jet leaving left) ------------
def engine_svg(d):
    g = d['geometry']; f = g['engine_frame']
    X0, X1 = -47.0, 3.0
    def rect(x_a, x_b, r0, r1, cls):      # a ring section, drawn above and below the axis
        x, w = min(x_a, x_b), abs(x_b - x_a)
        return ''.join(f'<rect class="{cls}" x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{r1 - r0:.2f}"/>' for y in (-r1, r0))
    def ring(x, r, a, cls):
        return f'<circle class="{cls}" cx="{x:.2f}" cy="{-r:.2f}" r="{a:.2f}"/><circle class="{cls}" cx="{x:.2f}" cy="{r:.2f}" r="{a:.2f}"/>'
    rs0, rs1 = g['shield_radii_m']; sh_f, sh_a = f['shield'][1], f['shield'][0]
    pa, pf = f['plasma']; ca, cf = f['crown']; lat = g['lattice_r_m']; rp = g['plasma_radius_m']
    shield = (f'<polygon class="p-shield" points="{sh_f:.2f},{-rs0:.2f} {sh_a:.2f},{-rs1:.2f} {sh_a:.2f},{rs1:.2f} {sh_f:.2f},{rs0:.2f}"/>')
    parts = {
        'structure': (rect(f['collar'][0], f['collar'][1], 0, f['collar_r'], 'p-struct')
                      + f'<path class="p-strut" d="M{f["collar"][1]:.2f},{-f["collar_r"]:.2f} L{sh_a:.2f},-9.45 L{f["exit"]:.2f},-10.5 '
                        f'M{f["collar"][1]:.2f},{f["collar_r"]:.2f} L{sh_a:.2f},9.45 L{f["exit"]:.2f},10.5"/>'),
        'fuel': (rect(f['cartridge'][0], f['cartridge'][1], 0, f['cartridge_r'], 'p-fuel')
                 + ring(ca - 0.35, g['crown_inner_m'] + 0.55, 0.24, 'p-fuelring') + ring(pf + 0.28, rp + 0.29, 0.1, 'p-fuelring')
                 + ring(pa - 0.32, rp + 0.29, 0.1, 'p-fuelring')),
        'shield': shield + rect(ca, cf, g['crown_inner_m'], g['crown_radius_m'], 'p-shield'),
        'heat': (rect(ca - 0.1, cf + 0.1, g['crown_radius_m'], g['crown_radius_m'] + 1.4, 'p-heat')
                 + rect(sh_a, sh_a + 1.2, rs1 - 0.05, rs1 + 0.9, 'p-heat')),
        'lattice': (rect(pa - 0.6, pf + 0.6, lat[0], lat[1], 'p-lattice')
                    + ''.join(rect(b - 0.35, b + 0.35, g['band_r_m'][0], g['band_r_m'][1], 'p-band') for b in f['bands'])
                    + ''.join(ring(s['x'], s['r'], s['minor'], 'p-seed') for s in f['seed_rings'])),
        'reaction': (f'<rect class="p-plasma" x="{pa:.2f}" y="{-rp:.2f}" width="{pf - pa:.2f}" height="{2 * rp:.2f}" rx="{rp:.2f}"/>'
                     + rect(pa, pf, rp + 0.04, rp + 0.04 + g['curtain_m'], 'p-curtain')),
        'nozzle': ''.join(ring(l['x'], l['r'], l['minor'], 'p-loop') for l in f['loops']),
        'protect': ring(f['seed_rings'][0]['x'] + g['dump_ring']['dx_from_seed_m'], g['dump_ring']['R_m'], g['dump_ring']['minor_m'], 'p-dump'),
    }
    order = ('structure', 'fuel', 'shield', 'heat', 'lattice', 'protect', 'reaction', 'nozzle')
    label = {p['id']: p['label'] for p in d['parts']}
    groups = ''.join(f'<g class="part" data-part="{k}" tabindex="0" role="button" aria-label="{esc(label[k])}">'
                     f'<title>{esc(label[k])}</title>{parts[k]}</g>' for k in order)
    jet = (f'<path class="jet" d="M{ca:.2f},{-g["crown_inner_m"]:.2f} L{f["exit"]:.2f},-3.2 L{X0 + 1:.2f},-5.6 L{X0 + 1:.2f},5.6 '
           f'L{f["exit"]:.2f},3.2 L{ca:.2f},{g["crown_inner_m"]:.2f} Z"/>')
    # The three flows (toggled by fiji.js): where the energy, the reaction mass and the heat go.
    xm = 0.5 * (pa + pf)
    flows = (f'<g class="flow f-energy"><path d="M{xm:.2f},0 L{X0 + 3:.2f},0"/><path d="M{xm:.2f},-0.6 L{xm:.2f},{-(rp + 0.5):.2f} L{pa - 1:.2f},-2.4 L{X0 + 6:.2f},-4.2"/>'
             f'<path d="M{xm:.2f},0.6 L{xm:.2f},{rp + 0.5:.2f} L{pa - 1:.2f},2.4 L{X0 + 6:.2f},4.2"/></g>'
             f'<g class="flow f-mass"><path d="M{X1 - 0.5:.2f},-1.2 L{f["cartridge"][1]:.2f},-1.2 L{pf + 0.3:.2f},{-(rp + 0.3):.2f} L{pa - 0.3:.2f},{-(rp + 0.3):.2f} L{X0 + 4:.2f},-3.6"/>'
             f'<path d="M{X1 - 0.5:.2f},1.2 L{f["cartridge"][1]:.2f},1.2 L{sh_a:.2f},3.1 L{ca - 0.35:.2f},{g["crown_inner_m"] + 0.55:.2f} L{X0 + 4:.2f},3.6"/></g>'
             f'<g class="flow f-heat"><path d="M{0.5 * (ca + cf):.2f},{-(g["crown_radius_m"] - 0.5):.2f} L{0.5 * (ca + cf):.2f},-11.4"/>'
             f'<path d="M{sh_a + 0.6:.2f},{-(rs1 - 0.5):.2f} L{sh_a + 0.6:.2f},-11.4"/>'
             f'<path d="M{0.5 * (pa + pf):.2f},{lat[1] + 0.4:.2f} L{sh_a:.2f},4.6 L{f["cartridge"][1]:.2f},4.0 L{X1 - 0.5:.2f},4.0"/></g>')
    text = (f'<text class="lbl" x="{X0 + 1.5:.2f}" y="-7.4">jet</text><text class="lbl" x="{X1 - 0.5:.2f}" y="-4.3" text-anchor="end">to the hub</text>'
            f'<text class="lbl" x="{f["exit"]:.2f}" y="12.4" text-anchor="middle">nozzle</text>'
            f'<text class="lbl" x="{xm:.2f}" y="12.4" text-anchor="middle">fusion region</text>'
            f'<text class="lbl" x="{sh_a + 1:.2f}" y="-11.9" text-anchor="middle">shield</text>')
    return (f'<svg class="fj-engine" viewBox="{X0} -13 {X1 - X0} 26" role="group" aria-label="Schematic cutaway of one Fiji engine: '
            f'choose a part to read what it does">'
            f'<defs><marker id="fj-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="context-stroke"/></marker>'
            f'<linearGradient id="fj-jet" x1="1" x2="0" y1="0" y2="0"><stop offset="0" stop-color="#D99AC9" stop-opacity="0.55"/>'
            f'<stop offset="1" stop-color="#D99AC9" stop-opacity="0"/></linearGradient></defs>'
            f'<line class="axis" x1="{X0}" y1="0" x2="{X1}" y2="0"/>{jet}{groups}{flows}{text}</svg>')


def crown_svg(d):
    """The crown seen from behind (looking forward): four engines on the 24 m pitch radius, the hub between them."""
    g = d['geometry']; R = g['pitch_m']; e = g['max_radius_m']
    out = [f'<circle class="hub" cx="0" cy="0" r="{g["hub_r_m"]:.2f}"/><text class="lbl c" x="0" y="0.9">hub</text>']
    for p in d['pairs']:
        a, b = (next(x for x in d['engines'] if x['id'] == n) for n in p)
        pt = lambda x: (-R * math.cos(math.radians(x['az_deg'])), -R * math.sin(math.radians(x['az_deg'])))   # from behind: +Y left, +Z up
        (x1, y1), (x2, y2) = pt(a), pt(b)
        out.append(f'<line class="pair" data-pair="{p[0]}{p[1]}" x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}"/>')
    for x in d['engines']:
        cx, cy = -R * math.cos(math.radians(x['az_deg'])), -R * math.sin(math.radians(x['az_deg']))
        out.append(f'<g class="eng" data-engine="{x["id"]}" tabindex="0" role="button" aria-label="Engine {x["id"]}: trip it">'
                   f'<circle class="env" cx="{cx:.2f}" cy="{cy:.2f}" r="{e:.2f}"/><circle class="core" cx="{cx:.2f}" cy="{cy:.2f}" r="5.6"/>'
                   f'<circle class="glow" cx="{cx:.2f}" cy="{cy:.2f}" r="2.4"/>'
                   f'<text class="lbl c" x="{cx:.2f}" y="{cy + 9.4:.2f}">{x["id"]}</text></g>')
    m = R + e + 1.5
    return (f'<svg class="fj-crown" viewBox="{-m:.1f} {-m:.1f} {2 * m:.1f} {2 * m:.1f}" role="group" '
            f'aria-label="The four Fiji engines seen from behind, with the hub between them: choose an engine to trip it">{"".join(out)}</svg>')


def build(spec, out_dir, revision, built, page):
    if spec.get('propulsion_representation', {}).get('active') != 'DISTRIBUTED_FIJI_CROWN' or 'fiji_crown' not in spec:
        return False
    if not (ROOT / spec['fiji_crown']['configurations']).exists():
        return False
    d = data(spec)
    out_dir.mkdir(parents=True, exist_ok=True)
    S, L, Rd, E = d['ship'], d['ledger'], d['radiation'], d['energy']
    ref, lw = d['reference']['ENGINEERING_REFERENCE'], d['reference']['LIGHTWEIGHT_DEVELOPMENT']
    per = S['fusion_TW'] / 4
    today = values.ship(); today_MN = today['thrust_MN']
    t = lambda v: f'{v:,.0f} t'
    modes = [m for m in d['modes'] if 'departure' in m]
    mode_btns = ''.join(f'<button type="button" data-mode="{m["id"]}" aria-pressed="{str(m["id"] == "economy").lower()}">{esc(m["id"].capitalize())} '
                        f'<b>{m["g"]:g} g</b></button>' for m in modes)
    part_btns = ''.join(f'<button type="button" data-part="{p["id"]}" aria-pressed="false">{esc(p["label"])}</button>' for p in d['parts'])
    ledger = ''.join(f'<tr><td>{esc(LEDGER_WORDS.get(k, k))}</td><td class="num">{v:,.1f} t</td></tr>' for k, v in L['per_engine_t'].items())
    reqs = ''.join(f'<tr><td><code>{esc(r["id"])}</code> {esc(r["name"])}</td><td>{esc(r["research"])}</td><td>{esc(r["fictional"])}</td>'
                   f'<td>{esc(r["register"])}</td></tr>' for r in d['requirements'])
    radreq = ''.join(f'<li><code>{esc(r["id"])}</code> {esc(r["name"])}: {esc(r["need"])}</li>' for r in Rd['requirements'])
    confs = ''.join(f'<tr><td>{esc(c["label"])}{" (selected)" if k == d["configuration"] else ""}</td><td>{esc(c["track"])}</td>'
                    f'<td class="num">{t(c["district_t"])}</td><td class="num">{c["design_g"]:g} g</td><td class="num">{c["v_c"]:.4f} c</td>'
                    f'<td class="num">{c["hot_K"]:,.0f} K</td></tr>' for k, c in d['reference'].items())
    research = ''.join(f'<li>{esc(x)}</li>' for x in d['research_items'])
    model = '../../viewer/#eng=N1'
    body = f'''<header><p class="eyebrow">Simulation · the drive</p><h1>{SIM_NAME["fiji-drive"]}</h1>
<p class="lead">Wayfarer is pushed by four fusion engines at its stern, IGNITION's fictional Fiji Drive. Open one engine, light all four, and see what a
harder push costs.</p></header>
<section class="ign fj" id="fj" data-tab="engine">
  <div class="ign-modes" role="tablist" aria-label="View">
    <button role="tab" id="t-engine" aria-controls="p-engine" data-tab="engine" aria-selected="true"><b>One engine</b><span>What each part does</span></button>
    <button role="tab" id="t-crown" aria-controls="p-crown" data-tab="crown" aria-selected="false" tabindex="-1"><b>The crown</b><span>Four engines, one hub, balanced pairs</span></button>
    <button role="tab" id="t-thrust" aria-controls="p-thrust" data-tab="thrust" aria-selected="false" tabindex="-1"><b>Thrust and mass</b><span>Same power, harder push</span></button></div>
  <div class="fj-panel" id="p-engine" role="tabpanel" aria-labelledby="t-engine">
    <div class="fj-main">
      <div class="fj-stage">{engine_svg(d)}
        <p class="fj-tag">Schematic cutaway from the engine stations · true proportions, simplified parts · not the production mesh</p></div>
      <div class="fj-side" id="fj-part" aria-live="polite"><h3>One Fiji engine</h3>
        <p>About {L["engine_t"]:,.0f} t, {per:,.0f} TW of fusion power and a quarter of the ship's thrust. Choose a part in the drawing or below.</p></div>
    </div>
    <p class="presets fj-parts" role="group" aria-label="Parts">{part_btns}</p>
    <p class="presets fj-flows" role="group" aria-label="Show a flow"><span class="meta">Show the flow of</span>
      <button type="button" data-flow="energy" aria-pressed="false"><i class="sw f-energy"></i>energy</button>
      <button type="button" data-flow="mass" aria-pressed="false"><i class="sw f-mass"></i>reaction mass</button>
      <button type="button" data-flow="heat" aria-pressed="false"><i class="sw f-heat"></i>waste heat</button></p>
    <p class="meta fj-flowtext" id="fj-flowtext" aria-live="polite"></p>
  </div>
  <div class="fj-panel" id="p-crown" role="tabpanel" aria-labelledby="t-crown" hidden>
    <div class="fj-main">
      <div class="fj-stage fj-stage-sq">{crown_svg(d)}<p class="fj-tag">Seen from behind · engines on the {d["geometry"]["pitch_m"]:g} m pitch radius, {d["geometry"]["cant_deg"]:g}° cant not drawn</p></div>
      <div class="fj-side" id="fj-crown-out" aria-live="polite"></div>
    </div>
    <p class="presets" role="group" aria-label="Engine set"><button type="button" data-set="N1,N2,N3,N4" aria-pressed="true">All four</button>
      <button type="button" data-set="N1,N4" aria-pressed="false">Pair N1 + N4</button><button type="button" data-set="N2,N3" aria-pressed="false">Pair N2 + N3</button>
      <button type="button" data-trip="N1" aria-pressed="false">Trip N1</button></p>
  </div>
  <div class="fj-panel" id="p-thrust" role="tabpanel" aria-labelledby="t-thrust" hidden>
    <p class="presets" role="group" aria-label="Acceleration">{mode_btns}</p>
    <p class="presets" role="group" aria-label="Ship mass"><button type="button" data-case="departure" aria-pressed="true">Full tanks (departure)</button>
      <button type="button" data-case="end" aria-pressed="false">Nearly empty (end)</button></p>
    <div class="fj-main">
      <div class="fj-stage fj-bars" id="fj-bars" role="img" aria-label="Bars of thrust, exhaust velocity and reaction-mass flow; the same numbers are in the table beside them"></div>
      <div class="fj-side" id="fj-thrust-out" aria-live="polite"></div>
    </div>
  </div>
</section>
<ul class="keynums" aria-label="The drive in three numbers">
  <li><b>{today_MN:,.1f} MN</b>is what the ship flies with today</li>
  <li><b>{S["thrust_MN"]:,.1f} MN</b>is what the drive could give; the ship's frame is not built for it</li>
  <li><b>{t(L["district_t"])}</b>four engines and their hub</li></ul>
<p><a class="go" href="{model}">See the engine in the 3D model</a> · <a href="../vertex/anatomy/">What the engine is made of</a></p>
<section id="how"><h2>From a burn to a push</h2>
<p><b>The physics.</b> {st("PHYSICS")} A rocket pushes by throwing mass backwards. With jet power P and exhaust velocity v, the thrust is F = 2P / v: the same power
pushes harder when it throws more mass more slowly, and the rocket equation then charges that mass to the tanks. A D-³He burn makes charged particles that a magnetic
field can steer, and also X-rays and neutrons that no field can hold: they stop only in matter. At the rating, the four engines release {S["fusion_TW"]:,.0f} TW of fusion
power and {S["jet_TW"]:,.0f} TW leaves as jet ({100 * d["eta"]:.0f} %, a chosen value). That is the drive's rating, {S["thrust_MN"]:,.1f} MN; today's ship uses {today_MN:,.1f} MN of it. The drive was designed with an exhaust of {d["ve_m_s"] / 1e6:.2f} Mm/s on a heavier ship ({S["departure_t"]:,.0f} t); today's {today["departure_t"]:,.0f} t ship
counts on {today["exhaust_Mm_s"]:.2f} Mm/s ({today["exhaust_Mm_s"] * 1e3:,.0f} km/s). Both are assumed, not shown.</p>
<p><b>The Fiji engine.</b> {st("PROPOSED")} Each engine holds a steady fusion column {d["geometry"]["plasma_radius_m"]:g} m in radius at β {d["geometry"]["beta"]:g} and
{d["geometry"]["B_T"]:,.0f} T inside its own Fiji lattice; two seed rings start and close the field. A curtain of hydrogen round the column is meant to catch the radiation
({Rd["intercepted_TW"]:,.1f} TW) and leave as part of the exhaust ({100 * Rd["curtain_share_of_exhaust_flow"]:.0f} % of the flow). Aft, a local shadow crown puts the
four nozzle loops in its shadow and the loops shape the jet. Nothing carries plasma between engines.</p>
<p><b>The hub.</b> One hub between the engines charges each seed field from its own banks ({d["hub"]["banks_per_engine"]} per engine; about
{E["charge_h_each"]:.0f} h per engine at {d["hub"]["bank"]["charge_MW"]:g} MW, one engine at a time), splits the propellant into two isolated diagonal halves, carries
the switchgear, the burn clock and the thermal headers, and keeps {d["hub"]["crawlers"]} maintenance crawlers and {d["hub"]["spares_racks"]} spares racks. It weighs
{L["hub_t"]:,.0f} t of the {t(L["district_t"])} drive district.</p>
<p><b>Independent protection.</b> Each engine keeps its own trip reference and fuel gate, so it does not need the hub to stop. A tripped engine
takes its diagonal partner with it in {d["partner_lag_s"]:g} s over a direct link; the other pair flies on at half thrust, with the same exhaust velocity and the same
delta-v, each burn taking twice as long. The {E["field_each_TJ"]:.2f} TJ seed field ramps back into the hub bank; a fast dump of the whole field into the engine's ring
would heat it by about {E["dump"]["drawn_ring_temperature_rise_K"]:,.0f} K, so the ring takes one lattice segment at a time {st("PROPOSED")}.</p>
<p><b>Waste heat.</b> The machinery may see at most 4 × 10⁻⁵ of the fusion power {st("PROPOSED")} (with the curtain). Today's physics gives
{Rd["gap"]["photons_and_neutrons"]:,.0f} times that {st("OPEN")}. What does arrive leaves through 3,000 K rim radiators on the crown and shield and lithium loops to the
ship's HOT radiator blades, which need {S["hot_T_needed_K"]:,.0f} K at this configuration's sizing point, inside the 2,400 K ceiling (FT-15). The R3 blade roots
keep the blades within their target ({d["root"]["blade_deposition_GW"]:.2f} of {d["root"]["blade_target_GW"]:.2f} GW) even if the curtain is lost, at the price of
{100 * (1 - d["root"]["hot_area_share"]):.1f} % of the HOT cell area.</p>
<p class="meta">Every number here is read from <a href="{REPO}{esc(d["sources"]["fiji_crown"])}" rel="noopener">one file of engine values</a>. Next on the journey, <a href="../fortress/">Spacecraft</a> asks what a harder push does to the rest of the ship.</p></section>
<section id="standing"><h2>What is real, what is proposed, what is open</h2>
<div class="scroll" tabindex="0"><table><thead><tr><th scope="col">Standing</th><th scope="col">What</th></tr></thead><tbody>
<tr><td>{st("PHYSICS")}</td><td>D-³He fusion; F = 2P / v and the rocket equation; magnetic nozzles steer charged exhaust; photons and neutrons stop only in matter; heat leaves a ship only as radiation (σT⁴).</td></tr>
<tr><td>{st("PROPOSED")}</td><td>The Fiji lattice holding a β {d["geometry"]["beta"]:g} column at {d["geometry"]["B_T"]:,.0f} T (FT-P3-04); the {t(L["district_t"])} district (FT-P3-02);
the radiation curtain (FT-13, FT-P3-03); surge mixing (FT-P3-05); the {d["ve_m_s"] / 1e6:.2f} Mm/s exhaust (FT-P3-06); field recovery (FT-P6-D). Each is a register entry, PROPOSED, not adopted.</td></tr>
<tr><td>{st("OPEN")}</td><td>The {Rd["gap"]["photons_and_neutrons"]:,.0f}× radiation gap; holding the curtain at {Rd["gas_pressure_GPa_at_1eV"]:,.0f} GPa against
{Rd["magnetic_pressure_GPa"]:.1f} GPa of field pressure and moving its energy into the exhaust; the 0.016 c four-burn full return (this configuration reaches
{S["four_burn_v_c"]:.4f} c at fixed tanks; closing it needs FORTRESS at most {d["needed"]["fortress_at_wsi_t"]:,.0f} t or {d["needed"]["ve_Mm_s"]:.2f} Mm/s).</td></tr>
</tbody></table></div>
<details><summary>The nine technology requirements</summary><div class="scroll" tabindex="0"><table><thead><tr><th scope="col">Requirement</th><th scope="col">Research</th>
<th scope="col">Fictional</th><th scope="col">Register</th></tr></thead><tbody>{reqs}</tbody></table></div>
<p>The curtain alone has seven:</p><ul>{radreq}</ul></details>
<details><summary>Still to be researched</summary><ul>{research}</ul></details></section>
<section id="canon"><h2>Released engineering and locked canon</h2>
<p>The ship in the 3D model carries four separate engines and a hub, and that is what this page shows. The older IGNITION description still has one fusion core that
feeds four nozzles. Both are kept until one of them is chosen.</p>
<details><summary>The three configurations of the drive district</summary><div class="scroll" tabindex="0"><table><thead><tr><th scope="col">Configuration</th>
<th scope="col">Track</th><th scope="col">District</th><th scope="col">Sized at</th><th scope="col">Four burns</th><th scope="col">HOT needed</th></tr></thead><tbody>{confs}</tbody></table></div>
<p class="meta">The engineering reference ({t(ref["district_t"])}) is calculated research; the lightweight development point ({t(lw["district_t"])}) is conditional on MAT2 and never
replaces the baseline; 0.016 c stays the intended maximum and canon reference.</p></details>
<details><summary>Mass of one engine ({L["engine_t"]:,.1f} t)</summary><div class="scroll" tabindex="0"><table><thead><tr><th scope="col">Part</th><th scope="col">Mass</th></tr></thead>
<tbody>{ledger}</tbody></table></div><p class="meta">Four engines, the hub ({L["hub_t"]:,.1f} t) and the cradles ({L["cradle_t"]:,.1f} t) make the {t(L["district_t"])} district.</p></details>
<p class="meta">More: <a href="../vertex/#fiji-crown">how the drive became four engines</a>.</p></section>
<script type="application/json" id="fiji-data">{json.dumps(d, separators=(",", ":")).replace("</", "<\\/")}</script>'''
    body = story_fold.records(body, keep=(), basis=('What is real, what is proposed, what is open',), rename={'What is real, what is proposed, what is open': 'Source and basis: what is real, proposed and open', 'Released engineering and locked canon': 'Two descriptions of the drive'})
    (out_dir / 'index.html').write_text(page(SIM_NAME['fiji-drive'], "How Wayfarer's four Fiji engines turn a fusion burn into a push: the engine, the hub, "
                                             'balanced pairs, reaction mass and waste heat, with what is physics, proposed and open.',
                                             body, 2, revision, built, HEAD, kind='sim', crumb=('Simulations', 'simulations/'),
                                             guide=('fiji', 'How one Fiji engine and the four-engine crown turn a fusion burn into a directed push.',
                                                    'Choose a part, show the energy flow, then trip an engine in The crown.', ('What is open', '#standing'))))
    return True
