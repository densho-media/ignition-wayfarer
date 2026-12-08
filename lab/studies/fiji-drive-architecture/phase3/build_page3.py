#!/usr/bin/env python3
"""Builds the private review page: FDA Phase III on top, then Phase II (marked as a research configuration, not selected) and Phase I.
Writes phase3/page/index.html and phase3/page/img/*.jpg (Phase III renders + the Phase II images).

    python3 lab/studies/fiji-drive-architecture/phase3/build_page3.py
"""
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
OUT = HERE/'page'
O = json.loads((HERE/'results/fda3.json').read_text())
E = html.escape


def f(x, d=0):
    return '–' if x is None else f'{x:,.{d}f}'


def table(head, rows, num=()):
    h = ''.join(f'<th class="n">{E(c)}</th>' if i in num else f'<th>{E(c)}</th>' for i, c in enumerate(head))
    b = ''.join('<tr>'+''.join(f'<td class="n">{c}</td>' if i in num else f'<td>{c}</td>' for i, c in enumerate(r))+'</tr>' for r in rows)
    return f'<div class="scroll"><table class="stack"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def img(name, alt, cap, chip='MODEL'):
    return (f'<figure class="pic"><img src="img/{name}.jpg" alt="{E(alt)}" loading="lazy" width="1600" height="900">'
            f'<figcaption><span class="chip cF">{chip}</span> {E(cap)}</figcaption></figure>')


def layers(rows):
    """The five presentation layers of the brief (section 21)."""
    return table(['Layer', 'What it says'], [[f'<b>{E(k)}</b>', E(v)] for k, v in rows])


def phase3():
    S = O['ship']; C = O['concepts']; M = O['modes']; MI = O['mission']; FC = O['fictional_closure']; CR = O['crew']; F = O['fortress']
    A = C['A']; em = [r for r in M['rows'] if r['mode'] == 'emergency 10 g' and r['mass_case'] == 'departure'][0]
    s3 = [r for r in M['rows'] if r['mode'] == 'surge 3 g' and r['mass_case'] == 'departure'][0]
    ret = [c for c in MI['cases'] if c['case'].startswith('compact, no')][0]
    r05 = [r for r in FC['rows'] if abs(r['a_g']-0.5) < 1e-9 and r['ve_case'] == 'ceiling'][0]
    r25 = [r for r in FC['rows'] if abs(r['a_g']-0.25) < 1e-9 and r['ve_case'] == 'ceiling'][0]
    o = []
    o.append('<section class="band top"><div class="wrap">')
    o.append('<p class="mut small">FDA Phase III · Compact Fiji Drive and FORTRESS Integration · Design-led Hard Science Fiction · Track F concepts for owner '
             'selection, not canon, not deployed · WSI-1.1 stays the production ship</p>')
    o.append('<h1>Keep the WSI-1.1 ship and give its stern one Fiji core feeding four Vertex-derived assemblies</h1>')
    o.append('<p>Three concepts are drawn on the approved ship, with farm, blades, rings and Brow unchanged. All three keep the canon topology: one core, '
             'one manifold, four channels and four magnetic nozzles. The four assemblies are the production Vertex engines, '
             'reinterpreted as nozzle, mixing and reaction-mass machinery; their own fusion is gone.</p>')
    o.append(img('fda3_compare_sterns', 'Three compact sterns next to the approved Vertex stern',
                 'Same scale, back to front: WSI-1.1 approved Vertex cluster, A Crown Core, B Integrated Barrel, C Open Lattice Crown.'))
    o.append(table(['', 'A Crown Core', 'B Integrated Barrel', 'C Open Lattice Crown'], [
        ['Drive district'] + [f"{f(C[k]['drive_total_t'])} t" for k in 'ABC'],
        ['Length (envelope 390 m)'] + [f"{C[k]['geometry']['overall_length_m']:.0f} m (+{C[k]['geometry']['envelope']['excess_m']:.0f})" for k in 'ABC'],
        ['Stern diameter'] + [f"{C[k]['geometry']['envelope']['stern_diameter_m']:.0f} m" for k in 'ABC'],
        ['Burn radiation on hardware'] + [f"{C[k]['radiation']['in_sight_share']:.0%}" for k in 'ABC'],
        ['Maintenance'] + ['own rails and trunnions', 'tightest (barrel doors)', 'best (open, pylons)'],
        ['Look'] + ['the Vertex stern image stays', 'compact, enclosed', 'most expressive lantern']], num=()))
    o.append('<p><b>Recommendation: A, Crown Core.</b> It keeps four big assemblies at the Vertex pitch and reuses the most production geometry. '
             'C\'s open lattice could become its look if expression matters more than 10 m of length.</p>')
    o.append('</div></section>')

    for k, name in (('A', 'Crown Core'), ('B', 'Integrated Barrel'), ('C', 'Open Lattice Crown')):
        c = C[k]
        o.append(f'<section class="band" id="p3{k}"><div class="wrap">')
        o.append(f"<h2>Concept {k}: {E(name)}</h2><p>{E(c['idea'])}</p>")
        o.append(img(f'fda3_{k}_aft3q', f'Concept {k} aft three-quarter view', f'Concept {k} on the WSI-1.1 ship, aft three-quarter view.'))
        o.append(img(f'fda3_{k}_stern_side', f'Concept {k} propulsion district side view',
                     'Propulsion district from the side: forward shield, Fiji core with cage hoops, shadow collar with its rim radiator, manifold, '
                     'coil-lined channels, FORTRESS pickups, assemblies.'))
        o.append(img(f'fda3_{k}_section', f'Concept {k} core cutaway', 'Core cutaway: a wedge removed from shield, lattice, collar and manifold; the burn column glows.'))
        o.append('<details><summary>Rear and whole-ship side views</summary>' + img(f'fda3_{k}_rear', 'Rear view', 'From astern.') +
                 img(f'fda3_{k}_side', 'Side view', 'Whole ship, side, same scale as the other concepts.') + '</details>')
        reuse = c['reuse']
        o.append('<details><summary>Vertex reuse, equipment, maintenance, pros and cons</summary><ul>' +
                 ''.join(f"<li><b>{kk.capitalize()}:</b> {E('; '.join(reuse[kk]))}</li>" for kk in ('direct', 'adapted', 'reinterpreted', 'replaced')) +
                 f"<li><b>Masses:</b> {E(', '.join(f'{m.replace(chr(95), chr(32))} {v:,.0f} t' for m, v in c['masses_t'].items() if v))}</li>"
                 f"<li><b>Maintenance:</b> {E(c['maintenance'])}</li><li><b>Fiction:</b> {E('; '.join(c['fiction']))}</li>"
                 f"<li><b>Advantages:</b> {E('; '.join(c['advantages']))}</li><li><b>Limitations:</b> {E('; '.join(c['limitations']))}</li></ul></details>")
        o.append('</div></section>')

    o.append('<section class="band" id="p3ships"><div class="wrap">')
    o.append('<h2>The compact ship stays the WSI-1.1 ship; the 764 m Phase II ship stays research</h2>')
    o.append(img('fda3_compare_ships', 'Ship comparison at one scale',
                 'Same scale, top to bottom: WSI-1.1 approved, A, B, C, and the Phase II research configuration (764 m, 61 kt), which was not selected.'))
    o.append('</div></section>')

    o.append('<section class="band" id="p3drive"><div class="wrap">')
    o.append('<h2>One drive, four regimes: the same jet power into more reaction mass</h2>')
    o.append(f"<p>Ordinary sustained thrust at canon exhaust velocity. 1.5 g, 3 g and 10 g push the same {S['jet_W']/1e12:,.0f} TW jet through FD-S1 "
             'into more, slower reaction mass. The heat the ship keeps does not change.</p>')
    o.append(table(['Mode', 'g', 'Thrust MN', 've km/s', 'Duration', 'Propellant t', 'Per assembly MN'], [
        [r['mode'], f"{r['accel_g']:.2f}", f(r['thrust_MN']), f(r['ve_km_s']),
         (f"{r['duration_s']/3600:.0f} h" if r['duration_s'] and r['duration_s'] >= 3600 else (f"{r['duration_s']:.0f} s" if r['duration_s'] else 'burns')),
         f(r['propellant_t']) if r['propellant_t'] else '–', f(r['force_per_assembly_MN'])] for r in M['rows'] if r['mass_case'] == 'departure'], num=(1, 2, 3, 5, 6)))
    o.append(layers([
        ('Real Science', 'Thrust is 2P/ve at fixed jet power: slower exhaust, more thrust, more propellant. Momentum and energy are conserved.'),
        ('Engineering Research', f"10 g for 60 s at departure takes {f(em['propellant_t'])} t at {f(em['ve_km_s'])} km/s; 3 g for an hour {f(s3['propellant_t'])} t."),
        ('Technological Gap', 'No machine mixes cold hydrogen into a PW plasma jet and keeps 92 % of the jet power, or regen-cools at about 10 times today\'s largest engines.'),
        ('IGNITION Technology', 'FD-S1 surge injector (approved) with FT-P3-05 mixing efficiency (proposed).'),
        ('Wayfarer Implementation', 'The old Vertex burn chamber becomes the mixing chamber; the launcher bore becomes the channel receiver.')]))
    o.append('</div></section>')

    o.append('<section class="band" id="p3mission"><div class="wrap">')
    o.append('<h2>The farm stays; what keeps 0.016 c is a faster exhaust and a lighter drive, not bigger tanks</h2>')
    o.append(f"<p>With today's approved assumptions the 0.5 g ship weighs {f(S['departure_t'])} t ({f(S['dry_t'])} t dry). "
             f"On the WSI-1.1 farm that is outbound 0.016 c and a return at {ret['return_c']:.4f} c. "
             f"Restoring four burns by growth would need +{f(ret['farm_growth_for_four_burns']['propellant_extra_t'])} t of propellant, which is not proposed.</p>")
    o.append(layers([
        ('Real Science', 'The rocket equation. The exhaust cannot carry more than the directed share of D-He3 reaction energy: ve ≤ 23.8 Mm/s.'),
        ('Engineering Research', 'At the canon 19.2 Mm/s no dry mass can be added at all without losing a full four-burn mission.'),
        ('Technological Gap', f"At the D-He3 ceiling the dry budget is {f(r05['dry_max_t'])} t. The drive district must then weigh ≤ {f(r05['drive_allowance_t'])} t at 0.5 g "
                              f"({r05['specific_mass_factor_needed']:.1f}× lighter than Concept A) or ≤ {f(r25['drive_allowance_t'])} t at 0.25 g ({r25['specific_mass_factor_needed']:.1f}×)."),
        ('IGNITION Technology', 'FT-P3-06 full burn-up exhaust and FT-P3-02 compact drive specific mass (proposed), on FT-P3-04 high-beta core.'),
        ('Wayfarer Implementation', 'Same tanks and blades. 0.25 g sustained is recommended as the ordinary point and 0.5 g as the stretch.')]))
    o.append('</div></section>')

    o.append('<section class="band" id="p3rad"><div class="wrap">')
    o.append('<h2>Radiation: the shadow crown protects the ship, and what it stops is heat</h2>')
    o.append(layers([
        ('Real Science', 'Photons and neutrons travel straight and are stopped only by matter; fields do not bend them. Whatever stops them gets hot.'),
        ('Engineering Research', f"Shield and collar that keep the ship and the assemblies in shadow intercept {A['radiation']['in_sight_share']:.0%} "
                                 f"of the radiated {A['radiation']['radiated_TW']:.0f} TW. A hydrogen sleeve would need about 2e5 T (rejected)."),
        ('Technological Gap', f"{A['radiation']['gap_factor_after_rims']:,.0f}× more heat than the canon 4e-5 budget allows, even with 3,000 K rim radiators taking "
                              f"{A['radiation']['rim_radiator_GW']:.0f} GW."),
        ('IGNITION Technology', 'FT-12/13 (approved requirements) and the FT-P3-03 shadow-crown assembly (proposed). The remaining gap is declared, not solved.'),
        ('Wayfarer Implementation', f"Two-grade forward shield, shadow collar with rim radiators, HOT blade tips swept {A['shield']['chosen']['sweep_m']:.0f} m into the umbra "
                                    f"({A['shield']['chosen']['blade_area_lost_share']:.0%} of blade area).")]))
    o.append('</div></section>')

    o.append('<section class="band" id="p3fortress"><div class="wrap">')
    o.append('<h2>FORTRESS and the Burn Stack carry the 10 g minute</h2>')
    o.append(f"<p>{E(F['compact']['reconciliation'])}. The rails serve as battens and stays, so no second structure is added. MAT2 would bring it to {f(F['compact_mat2']['net_t'])} t.</p>")
    o.append(table(['Regime', 'Natural upright', 'Natural couch', 'Stack upright', 'Stack couch'], [
        [r['regime']] + [f"{r[k]['limit_g']} g {'✓' if r[k]['ok'] else '✗'}" for k in ('upright:natural', 'couch:natural', 'upright:stack', 'couch:stack')] for r in CR['rows']]))
    o.append('<p class="small mut">Burn Stack limits are fictional capabilities from the human-acceleration model, not medical facts.</p>')
    o.append('</div></section>')

    o.append('<section class="band" id="p3reg"><div class="wrap">')
    o.append('<h2>Six proposed technology deltas; nothing adopted</h2>')
    o.append(table(['ID', 'Name', 'Class', 'Required', 'Factor'], [[p['id'], E(p['name']), E(p['klass']), E(p['required']), E(p['factor'])] for p in O['proposals']]))
    o.append('<h3>Owner decisions</h3><ol>'
             '<li>Concept: A (recommended), B or C, or A with C\'s open lattice look.</li>'
             f"<li>Length: accept A's +{A['geometry']['envelope']['excess_m']:.0f} m beyond 390 m, or an in-envelope variant with shortened assemblies.</li>"
             '<li>Mission: fiction closes four 0.016 c burns (FT-P3-06 + FT-P3-02, recommended), or a mission-dependent profile with a slower return.</li>'
             '<li>Ordinary sustained point: 0.25 g (recommended) or 0.5 g.</li>'
             '<li>Adopt FT-P3-01..06 as Track F working assumptions, or keep them proposed.</li>'
             '<li>Accept the radiation gap as a declared requirement with the shadow crown as its implementation.</li>'
             '<li>Findings F3-01 (the WSI ledger books 250 t for a drawn stern of about 5 kt) and F3-02 (MRU into the drive district).</li></ol>')
    o.append('<p class="small mut">Source: lab/studies/fiji-drive-architecture/phase3 (fda3.py → results/fda3.json, REPORT_P3.md, register_proposals_p3.toml, '
             'REVIEW_FDA3_COMPACT_DRIVE.blend) on branch claude/cloud/fiji-drive-architecture. Values are PROTOTYPE and Track F.</p>')
    o.append('</div></section>')
    o.append('<div class="band" id="phase2" style="border-top:2px solid var(--line)"><div class="wrap"><p class="mut small">Below: FDA Phase II, '
             '<b>a research configuration that was not selected for artistic development</b> (owner 2026-12-05). It shows what unconstrained growth '
             'under the same assumptions produces: 61 kt and 764 m. Its findings stand unchanged. Phase I follows it.</p></div></div>')
    return '\n'.join(o)


def main():
    subprocess.run([sys.executable, str(TASK/'phase2/build_page.py')], check=True)
    p2 = (TASK/'phase2/page/index.html').read_text()
    p2 = p2.replace('Fiji Drive study, Phase II', 'Fiji Drive study, Phase III')
    i = p2.index('<section class="band top">')
    page = p2[:i]+phase3()+'\n'+p2[i:]
    OUT.mkdir(exist_ok=True); (OUT/'img').mkdir(exist_ok=True)
    for jpg in (TASK/'phase2/page/img').glob('*.jpg'):
        shutil.copy(jpg, OUT/'img'/jpg.name)
    for png in sorted((HERE/'renders').glob('*.png')):
        Image.open(png).convert('RGB').save(OUT/'img'/(png.stem+'.jpg'), quality=80, optimize=True, progressive=True)
    (OUT/'index.html').write_text(page)
    print('page', len(page), 'bytes', len(list((OUT/'img').glob('*.jpg'))), 'images')


if __name__ == '__main__':
    main()
