#!/usr/bin/env python3
"""Builds the private review page: FDA Phase II on top, the Phase I page kept below it as the record.
Writes phase2/page/index.html and phase2/page/img/*.jpg (from phase2/renders/*.png).

    python3 lab/studies/fiji-drive-architecture/phase2/build_page.py
"""
import html
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
OUT = HERE/'page'
D = json.loads((HERE/'results/fda2.json').read_text())
BX = json.loads((HERE/'results/blade_exposure.json').read_text())
E = html.escape


def f(x, d=0):
    return '–' if x is None else f'{x:,.{d}f}'


def table(head, rows, num=()):
    h = ''.join(f'<th class="n">{E(c)}</th>' if i in num else f'<th>{E(c)}</th>' for i, c in enumerate(head))
    b = ''.join('<tr>'+''.join(f'<td class="n">{c}</td>' if i in num else f'<td>{c}</td>' for i, c in enumerate(r))+'</tr>' for r in rows)
    return f'<div class="scroll"><table class="stack"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def img(name, alt, cap, chip='MODEL'):
    return (f'<figure class="pic"><img src="img/{name}.jpg" alt="{E(alt)}" loading="lazy" width="1920" height="1080">'
            f'<figcaption><span class="chip cF">{chip}</span> {E(cap)}</figcaption></figure>')


def phase2():
    R = D['reference']; sh = R['ship']; mp = D['mass_properties']; dose = D['crew_dose']; cage = R['cage']; hot = R['hot']; tk = D['tanks']
    rad = R['radiation']; led = D['energy_ledger']; ops = D['operations']; tr = D['transients']; gr = R['growth']
    o = []
    o.append('<section class="band top"><div class="wrap">')
    o.append('<p class="mut small">FDA Phase II · Fiji Lattice Core engineering and 3D · Track F review (fictional, declared advances), not canon, '
             'not deployed · WSI-1.1 stays the production ship</p>')
    o.append(f"<h1>At 0.5 g the Fiji Lattice Core closes at {sh['departure_t']/1e3:.0f} kt: a {mp['ship_length_m']:.0f} m ship with a "
             f"{sh['drive_t']/1e3:.1f} kt drive, a crew-rated shadow shield and 2,400 K blades out to {hot['r_outer_m']:.0f} m.</h1>")
    o.append('<p>Phase I estimated 23.7 kt. Owning every component honestly (field cage, shields, three heat tiers, lithium-vapour HOT transport, '
             'a load path, the stretched T-A farm, the crew shield and the longer casing) multiplies through the rocket equation. With the '
             'approved 3 MJ/kg cage the 0.5 g ship no longer closes; the owner\'s stronger 6 MJ/kg cage (FT-14B) is what keeps it.</p>')
    k = [(f"{sh['departure_t']:,.0f} t", 'departure, 0.5 g sizing'), (f"{sh['thrust_MN']:.0f} MN", f"thrust ({sh['thrust_MN']/21.8:.0f}x WSI-1.1)"),
         (f"{sh['fusion_TW']:,.0f} TW", 'fusion power at 1,000 K / 132 T'), (f"{mp['ship_length_m']:.0f} m", 'ship length (WSI-1.1 356 m)'),
         (f"{dose['total_Sv_mission']*1e3:.0f} mSv", 'crew dose from the drive per mission'), (f"{rad['f_abs_drawn']*100:.1f} %", 'absorbed as drawn vs 0.004 % declared')]
    o.append('<div class="kpis">'+''.join(f'<div class="k"><b>{a}</b><span>{E(b)}</span></div>' for a, b in k)+'</div>')
    o.append(img('fda2_ship_3q', 'The Phase II review ship, three-quarter view', 'The 0.5 g review ship: drive aft (left), 2,400 K HOT blades, L2/WARM/LOW, habitat rings, stretched T-A farm, Brow.'))
    o.append('</div></section>')
    o.append('<nav class="scroll"><a href="#p2ship">Whole ship</a><a href="#p2core">Core</a><a href="#p2rad">Radiation</a><a href="#p2heat">Heat</a>'
             '<a href="#p2ops">Operations</a><a href="#p2struct">Structure and crew</a><a href="#p2reg">Register and next</a><a href="#phase1">Phase I</a></nav>')

    # whole ship
    o.append('<section class="band" id="p2ship"><div class="wrap">')
    o.append('<h2>The drive is a third of the dry mass, and its heat and propellant stretch the ship to twice its length</h2>')
    o.append(img('fda2_compare', 'Side views of the Phase II ship and WSI-1.1 at the same scale', 'Same scale: the Phase II ship (top) and the approved WSI-1.1 (below, appended unchanged).'))
    rows = []
    for kname, v in D['structure_runs'].items():
        if v is None:
            rows.append([E(kname), '<span class="no">no closure</span>', '', '', '', '', ''])
            continue
        s = v['ship']
        rows.append([E(kname), f"{s['departure_t']:,.0f} t", f"{s['dry_t']:,.0f} t", f"{s['drive_t']:,.0f} t", f"{s['hot_t']:,.0f} t",
                     f"{s['structure_t']:,.0f} t", f"{s['thrust_MN']:.0f} MN"])
    o.append(table(['Load path', 'Departure', 'Dry', 'Drive', 'HOT', 'Structure', 'Thrust'], rows, num=(1, 2, 3, 4, 5, 6)))
    scan = {(x['working_J_kg']/1e6, x['T_lattice_K'], x['a0_g']): x['departure_t'] for x in D['closure_scan']}
    srows = [[f'{w:.0f} MJ/kg', f'{T:.0f} K']+[(f"{scan[(w, T, a)]/1e3:.1f} kt" if scan.get((w, T, a)) else '<span class="no">no closure</span>') for a in (0.136, 0.25, 0.35, 0.5)]
             for w in (3.0, 6.0, 9.0) for T in (1000.0, 1100.0)]
    o.append('<details><summary>Closure by cage strength, lattice state and departure acceleration</summary>'
             + table(['Cage working', 'Lattice', '0.136 g', '0.25 g', '0.35 g', '0.5 g'], srows, num=(2, 3, 4, 5))+'</details>')
    o.append(f"<p class='small mut'>Everything forward of HOT moves {gr['forward_shift_m']:.0f} m forward (HOT +{gr['hot_growth_m']:.0f} m, LOW +{gr['low_extension_m']:.0f} m); "
             f"T-A keeps its 13 vessels and stretches from {tk['wsi_farm_length_m']:.0f} m to {tk['farm_length_m']:.0f} m. MAT2 stays an alternative (not promoted); "
             "the existing r 5 m rails diverge on stability over a path this long.</p>")
    o.append('</div></section>')

    # core
    m = cage['material']; st = D['fiji_states']
    o.append('<section class="band" id="p2core"><div class="wrap grid2"><div>')
    o.append(f"<h2>The core runs at 1,000 K and 132 T; 150 T is the saturation limit, not the operating point</h2>")
    o.append(f"<p>The Fiji law is a Track F material law: the field follows lattice temperature, which ordinary magnetization cannot do (it saturates "
             f"near 2-3.5 T). At 1,000 K the burn power moves about 1 % per kelvin, so the lattice is held within ±1 K. The stored field is "
             f"{cage['W_nominal_J']/1e12:.1f} TJ at {cage['pressure_nominal_GPa']:.1f} GPa; the cage is built from {m['fibre_J_kg']/1e6:.0f} MJ/kg fibre "
             f"to a {m['working_J_kg']/1e6:.0f} MJ/kg working allowable and weighs {cage['total_kg']/1e6:.1f} kt with joints, cryostats and dump.</p>")
    o.append(table(['State', 'Field', 'Plasma', 'Field energy', 'Power per K'],
                   [[f"{s['T_K']:.0f} K", f"{s['B_T']:.0f} T", f"{s['plasma_volume_m3']:,.0f} m³", f"{s['field_energy_J']/1e12:.1f} TJ",
                     f"{s['power_sensitivity_per_K']*100:.1f} %"] for s in st], num=(1, 2, 3, 4)))
    o.append('<details><summary>Cage build-up, item by item</summary>'+table(['Item', 'Mass'], [[E(k.replace('_', ' ')), f'{v/1e3:,.0f} t'] for k, v in cage['items_kg'].items()], num=(1,))+'</details>')
    o.append('</div><div>')
    o.append(img('fda2_drive_section', 'Section through the Fiji Lattice Core', 'Section: plasma column, radial Fiji lattice vanes with tip blankets, hoop bands and seed coils, end plug and shadow shield; manifold, four channels and nozzle coils aft.'))
    o.append('</div></div></section>')

    # radiation
    o.append('<section class="band" id="p2rad"><div class="wrap grid2"><div>')
    o.append(f"<h2>As drawn the open lattice absorbs {rad['f_abs_drawn']*100:.1f} % of the fusion power; FT-12 and FT-13 declare 0.004 %</h2>")
    o.append(f"<p>Straight-line transport from the plasma volume ({rad['raycast']['rays']:,} rays, XCOM attenuation by band) separates geometric "
             f"interception from what each part's materials keep. The gap to the declared value is a factor {rad['gap_factor']:,.0f}: that is the size of "
             "the FT-12 x FT-13 advance, reported, not hidden.</p>")
    rows = [[E(g), '/'.join(v['tier']), f"{v['first_hit_share']:.3f}", f"{rad['absorbed'][g]['share_of_fusion']:.1e}"] for g, v in rad['raycast']['groups'].items()]
    o.append(table(['Component', 'Tier', 'First hit', 'Absorbed share'], rows, num=(2, 3)))
    o.append(f"<p><b>Found in 3D (RP-BLADE):</b> the 2,400 K blades are in the burn's sky at grazing incidence ({BX['first_hit_share']['HOT blades']:.1e} of rays): "
             f"{BX['blade_absorbed_W']/1e9:,.0f} GW as drawn, more than the HOT design load. They need {BX['extra_shadow_needed']:.1f}x more shadowing than the "
             "whole FT-12 budget allows (collar or blade-root change, Phase III).</p>")
    o.append('</div><div>')
    o.append(img('fda2_drive_rays', 'Ray sample from the burn', 'Ray sample: hits on HOT-tier hardware orange, lattice violet, cryogenic seed coils cyan, open sky grey; plume keepouts and the shield shadow cone yellow.', 'SIM'))
    t = D['reference']['tiers']['tiers']
    o.append(table(['Tier', 'Drawn share', 'Budget', 'Extra shadowing'],
                   [[k, f"{v['drawn_share']*100:.1f} %", (f"{v['budget_W']/1e6:,.2f} MW" if v.get('budget_W') else 'rest to HOT'),
                     (f"×{v['extra_shadow_factor']:,.0f}" if v.get('budget_W') else '–')] for k, v in t.items()], num=(1, 2, 3)))
    o.append('</div></div></section>')

    # heat
    o.append('<section class="band" id="p2heat"><div class="wrap">')
    o.append(f"<h2>2,400 K HOT: lithium vapour at {hot['li_vapour_pressure_MPa']:.1f} MPa on three blades widened to r {hot['r_outer_m']:.0f} m</h2>")
    o.append(f"<p>Only the radiating area falls as 1/T⁴. Transport stays heavy (refractory walls under pressure), so HOT is "
             f"{hot['total_kg']/1e6:.1f} kt for {hot['design_W']/1e9:.0f} GW with a 10 % reserve and no S0 credit. Lithium freezes between burns, so every "
             f"start holds 5 % power for about {hot['frozen_start']['thaw_time_s']/60:.0f} min (FDA-RQ-04). Losing one blade limits thrust to "
             f"{hot['degraded_one_blade_thrust_share']*100:.0f} %. P21b on the jet basis: {D['p21b']['allowed_ppm_of_jet']:.0f} ppm.</p>")
    o.append(table(['Blade tip radius', 'HOT length', 'vs WSI'], [[f"r {b['r_outer_m']:.0f} m", f"{b['hot_length_m']:.0f} m", f"{b['growth_vs_wsi_m']:+.0f} m"] for b in hot['blade_trade']], num=(1, 2)))
    o.append('</div></section>')

    # operations
    o.append('<section class="band" id="p2ops"><div class="wrap">')
    o.append('<h2>Start by thermal bootstrap, wait in hot standby, stop in 2.3 s</h2>')
    o.append(table(['State', 'Lattice', 'Field', 'Fusion', 'Duration'], [[E(r['state']), E(r['T_K']), E(r['field']), E(r['fusion']), E(r['duration'])] for r in ops['sequence']]))
    o.append('<details><summary>Startup options (FDA-RQ-03) and the PSA load cases</summary>'
             + table(['Option', 'Mass', 'Verdict'], [[E(r['id']+' '+r['name']), f"{r['mass_t']:,.0f} t", E(r['verdict'])] for r in ops['startup_options']], num=(1,))
             + table(['Case', 'Event', 'Profile'], [[E(c['id']), E(c['event']), E(c['profile'])] for c in tr['cases']])+'</details>')
    o.append(f"<p class='small mut'>R8 is a shutdown event: the drive delivers {tr['r8_impulse_s']:.2f} full-thrust seconds against the {tr['r8_required_s']:.2f} s command.</p>")
    o.append('</div></section>')

    # structure and crew
    o.append('<section class="band" id="p2struct"><div class="wrap grid2"><div>')
    o.append('<h2>Fly it acceleration-limited at 1.0 g</h2>')
    hm = {r['profile']: r for r in D['human']['rows']}
    o.append(table(['Profile', 'Burn days', 'Peak'], [[E(p['profile']), f"{p['total_burn_days']:.1f}", f"{p['max_g']:.2f} g"] for p in D['profiles']], num=(1, 2)))
    o.append(f"<p class='small mut'>{E(D['human']['recommendation'])} Limits from FORTRESS FX-H2.</p>")
    o.append('</div><div>')
    o.append(f"<h2>The crew shield carries the whole dose budget</h2><p>The habitat rings sit aft of the propellant farm, so the farm does not shadow them. "
             f"The shield is {dose['LiH_m']:.1f} m of LiH behind {dose['W_cm']:.0f} cm of tungsten (attenuation {dose['shield_attenuation']:.0e}): "
             f"{dose['total_Sv_mission']*1e3:.0f} mSv per mission against a 50 mSv planning budget. CG travels {mp['cg_travel_m']:.0f} m over the mission; "
             f"thrust-vector control is differential channel flux.</p>")
    mis = [m for m in D['missions'] if m['cap_g'] == 1.0][0]['missions']
    o.append(table(['Destination', 'Round trip at 1.0 g'], [[E(m['destination']), f"{m['round_trip_d']:.0f} d"] for m in mis[:6]], num=(1,)))
    o.append('</div></div></section>')

    # register and next
    o.append('<section class="band" id="p2reg"><div class="wrap">')
    o.append('<h2>Four approved advances, one proposed, two requirements, three open problems</h2><ul>')
    for line in ('<b>FT-12</b> shadowed open lattice (APPROVED): hardware in sight ≤ 5×10⁻⁴ of the sky; tier and blade sub-requirements.',
                 '<b>FT-13</b> propellant photon curtain (APPROVED): soft X-rays only, part of the reaction mass, counted once.',
                 '<b>FT-14B</b> field cage at 6 MJ/kg working (APPROVED, owner card 2026-12-05): constituent → composite → working → member → joint chain.',
                 '<b>FT-15</b> 2,400 K refractory HOT (APPROVED): lithium vapour at 4.2 MPa, refractory P13.',
                 '<b>FT-16</b> hot-ion regime and 0.925 nozzle efficiency (PROPOSED): the canon η 0.8 is impossible at 100 keV 1:1.',
                 '<b>FDA-RQ-03</b> thermal bootstrap + 620 K hot standby; <b>FDA-RQ-04</b> HOT frozen start.',
                 'Open: <b>RP-BLADE</b> (blades in the burn\'s sky), <b>RP-DOSE</b> (blade scatter, capture gammas), <b>RP-SYN</b> (1 % synchrotron), <b>RP-BOOT</b> (ignition at partial field).'):
        o.append(f'<li>{line}</li>')
    o.append('</ul><details><summary>Phase III proposal</summary><ul>'
             '<li>Close RP-BLADE: a shadow collar or a blade root forward of the shield cone, re-run the coupled closure.</li>'
             '<li>Farm and casing: vessels in the T-A keepout gaps (if the keepouts allow) to shorten the 764 m ship; PSA structural pass at 299 MN.</li>'
             '<li>Promote the review geometry from M2 to M3 for the core, shield and HOT blades; one Godot/three.js view of the drive section.</li>'
             '<li>Decide 0.5 g versus 0.35 g with the honest masses (61 kt vs about 36 kt at 1,000 K).</li></ul></details>')
    o.append('<p class="small mut">Source: lab/studies/fiji-drive-architecture/phase2 (fda2.py → results/fda2.json, REPORT_P2.md, REVIEW_FIJI_DRIVE_ARCHITECTURE.blend) on '
             'branch claude/cloud/fiji-drive-architecture. Values are PROTOTYPE; Track F rows rest on the register entries named.</p>')
    o.append('</div></section>')
    o.append('<div class="band" id="phase1" style="border-top:2px solid var(--line)"><div class="wrap"><p class="mut small">Below: FDA Phase I, kept as the record (2026-12-05 07:09Z brief). Its numbers are superseded by Phase II above.</p></div></div>')
    return '\n'.join(o)


def main():
    subprocess.run([sys.executable, str(TASK/'build_preview.py')], check=True)
    p1 = (TASK/'preview.html').read_text()
    extra_css = ('.pic{margin:14px 0}.pic img{width:100%;height:auto;border-radius:12px;border:1px solid var(--line);display:block}'
                 'figcaption{font-size:13px;color:var(--mut);margin-top:6px}')
    p1 = p1.replace('<title>Fiji Drive study</title>', '<title>Fiji Drive study, Phase II</title>').replace('</style>', extra_css+'</style>', 1)
    i = p1.index('<section class="band top">')
    page = p1[:i]+phase2()+'\n'+p1[i:]
    OUT.mkdir(exist_ok=True); (OUT/'img').mkdir(exist_ok=True)
    for png in sorted((HERE/'renders').glob('*.png')):
        Image.open(png).convert('RGB').save(OUT/'img'/(png.stem+'.jpg'), quality=82, optimize=True, progressive=True)
    (OUT/'index.html').write_text(page)
    print('page', len(page), 'bytes', sorted(p.name for p in (OUT/'img').glob('*.jpg')))


if __name__ == '__main__':
    main()
