#!/usr/bin/env python3
"""Builds the private review page: FDA Phase V (refined Distributed Fiji Crown, owner-preferred) on top, then Phases IV, III, II and I,
all kept. Writes phase5/page/index.html and phase5/page/img/*.jpg.

    python3 lab/studies/fiji-drive-architecture/phase5/build_page5.py
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
OUT = HERE/'page'
sys.path.insert(0, str(TASK/'phase3'))
import build_page3 as b3                                                    # noqa: E402

O = json.loads((HERE/'results/fda5.json').read_text())
E, f, table = b3.E, b3.f, b3.table


def img(name, alt, cap, chip='MODEL'):
    return b3.img(name, alt, cap, chip)


def phase5():
    RT = O['root']; AL = {a['id']: a for a in RT['alternatives']}; RL = O['radiation_ledger']; C = RL['curtain']; M = O['mass']
    SH = O['ships']; calc = SH['calculated|canon|0.5g']; fic = SH['fictional_stretch_mat2|recovered|0.5g']
    EC = {(r['regime'], r['mass_case']): r for r in O['envelope_calculated']['rows']}
    EF = {(r['regime'], r['mass_case']): r for r in O['envelope_fictional']['rows']}
    FO = O['fortress']; FF = O['fortress_fictional']
    o = ['<section class="band top"><div class="wrap">']
    o.append('<p class="mut small">FDA Phase V · Distributed Fiji Crown refinement · Concept D and treatment D2 are the owner-preferred fictional '
             'propulsion (2026-12-05) · Track F development candidate for review, not canon, not deployed · WSI-1.1 unchanged</p>')
    o.append('<h1>The Distributed Fiji Crown, refined: four engines, one hub, a fail-safe blade root</h1>')
    o.append('<p>Four self-contained engines and a common hub, no plasma manifold, inside the 390 m ship and the Vertex engine radius. '
             'The preferred blade root, R3, cuts a 25 m chamfer instead of 55 m and gives each engine a 9 m shield: it meets the blade-heat '
             'target by geometry alone. The radiation gap (1,843×) and the calculated drive mass (3,633 t) stay findings; the 1,100 t district '
             'is a fictional target with named advances.</p>')
    o.append(img('fda5_d2_aft3q', 'Refined D2 district on the WSI-1.1 ship, aft three-quarter view',
                 'D2 on the approved ship: R3 blade root (pink chamfers), 9 m shields with rim fins, the developed hub, MRU rail extension.'))
    o.append(img('fda5_wsi_aft3q', 'WSI-1.1 approved ship, same camera', 'WSI-1.1 as released, same camera and light, for comparison.'))
    o.append('<h2>Blade root: three alternatives, one camera</h2>')
    o.append(img('fda5_root_r1', 'Blade root R1', 'R1 swept 55 m (Phase IV), 7 m shields.'))
    o.append(img('fda5_root_r2', 'Blade root R2', 'R2 preserved profile, 11 m shields, 3,000 K guard tiles (orange).'))
    o.append(img('fda5_root_r3', 'Blade root R3', 'R3 reduced sweep 25 m, 9 m shields: preferred.'))
    rows = []
    for k, lab in (('R_outer_m', 'Shield outer radius'), ('sweep_m', 'Sweep')):
        rows.append([lab]+[f"{AL[r][k]:.0f} m" for r in ('R1', 'R2', 'R3')])
    rows.append([f"Blade heat (target {AL['R1']['blade_target_GW']:.1f} GW)"]+[f"{AL[r]['blade_deposition_GW']:.1f} GW" for r in ('R1', 'R2', 'R3')])
    rows.append(['HOT radiating area']+[f"{AL[r]['radiating_area_share']:.0%} ({f(AL[r]['radiating_area_m2'])} m²)" for r in ('R1', 'R2', 'R3')])
    rows.append(['Shields, four engines']+[f"{f(AL[r]['shields_t'])} t" for r in ('R1', 'R2', 'R3')])
    rows.append(['Ship at 0.5 g']+[f"{f(AL[r]['ship_0p5g_departure_t'])} t" for r in ('R1', 'R2', 'R3')])
    rows.append(['HOT temperature needed']+[f"{AL[r]['hot_T_needed_K']:,.0f} K" for r in ('R1', 'R2', 'R3')])
    rows.append(['If the curtain fails']+[f"{AL[r]['blade_GW_curtain_lost']:.1f} GW until shutdown" for r in ('R1', 'R2', 'R3')])
    o.append(table(['At the calculated 0.5 g point', 'R1 swept', 'R2 preserved', 'R3 reduced (preferred)'], rows))
    o.append('<p><b>Recommendation: R3.</b> R2 cannot work: shields move heat, they do not remove it, its guard tiles would cover about one blade '
             'face, and its cage leaves the engine envelope by 0.3 m. R1 misses the target unless the speculative curtain works. R3 meets it by '
             'geometry, so losing the curtain is a trip, not blade damage. It changes the HOT blade outline, which needs the owner.</p>')
    o.append('<details><summary>Top views of the three roots</summary>' + img('fda5_root_r1_top', 'R1 top', 'R1 from above.') +
             img('fda5_root_r2_top', 'R2 top', 'R2 from above.') + img('fda5_root_r3_top', 'R3 top', 'R3 from above.') + '</details>')
    o.append('<h2>The engine and the hub</h2>')
    o.append(img('fda5_engine', 'Refined D2 engine with a 1.8 m person', 'One refined D2 engine: Vertex loops, exposed seed rings and lattice, 9 m shield and rim fins, pickup pads.'))
    o.append(img('fda5_engine_cutaway', 'Engine quadrant cutaway', 'Cutaway: burn, FT-13 curtain (blue, speculative), lattice, seed rings, field-dump ring, crown, injector ring, nozzle loops.'))
    o.append(img('fda5_district_cutaway', 'District cutaway with N2 withdrawn', 'District cutaway, N2 withdrawn as for a shipyard exchange: decks, charging banks, manifold halves, trunks with expansion loops, headers to the blade roots, ring rail, boom, garage.'))
    o.append(img('fda5_maintenance', 'Maintenance route', 'MRU rail extended 42.5 m along the hull into the hub garage; ring rail and spurs to each collar.'))
    o.append(table(['Function', 'Where it lives'], [
        ['Ignition', 'hub charging bank per engine (0.71 TJ, 2.0 h at 100 MW), one engine at a time; a diagonal pair is lit together'],
        ['Coordination', 'hub supervisor and master clock; engines keep their own schedule and shut down without it'],
        ['Isolation', 'valve block and switchgear per engine; two manifold halves by diagonal pair, cross-tie normally closed'],
        ['Emergency shutdown', 'local: fuel gating (0.10 s burn-down), 1.4 s ramp, field dumped in the engine\'s own resistor ring'],
        ['Reduced thrust', 'diagonal pair at 50 %, balanced; 1 % pair differential gives 7.7 MN·m of trim'],
        ['Pair-trip interlock', 'above 1.5 g the tripping engine trips its diagonal partner within 0.05 s over a direct link (FORTRESS interface requirement): 0.39 GN·m instead of 10.9 (FICTIONAL, needs dynamic verification)'],
        ['Stray field', 'polarity set at each charge: quadrupole for four (2.2 µT at the rings), anti-parallel for a planned pair (37 µT); after an unplanned trip 251 µT until recharged'],
        ['Maintenance', 'in flight: rim fins, injector nozzles, armour shoes, valve cartridges by crawler and boom; seed rings, loops and engines at the shipyard']]))
    o.append('<h2>Radiation: where every terawatt goes</h2>')
    o.append(table(['Energy path at 1,271 TW fusion', 'TW', 'Class'], [[E(r['item']), f"{r['TW']:.2f}", E(r['evidence'].split(' (')[0])] for r in RL['rows']], num=(1,)))
    o.append(f"<p>Nothing disappears. The only route that conserves energy is to stop the radiation in matter that leaves the ship: the FT-13 "
             f"hydrogen curtain, optical depth {C['optical_depth']:.1f}, {C['column_g_cm2']:.0f} g/cm², {C['inventory_t']:.0f} t in four engines, "
             f"{C['flow_kg_s']:.2f} kg/s. Its gas pressure ({C['gas_pressure_GPa_at_1eV']:.0f} GPa) exceeds the magnetic pressure "
             f"({C['magnetic_pressure_GPa']:.1f} GPa): no known confinement holds it. <b>SPECULATIVE premise (FT-P3-03).</b> The gap without it is "
             f"{RL['gap_photons_and_neutrons']:,.0f}× (Phase IV 1,737× counted photons only).</p>")
    o.append('<h2>Mass: calculated, drawn, adopted</h2>')
    o.append(table(['Drive district', 't', 'Class'], [
        ['Phase IV reference (R1, no cradle)', f(M['calculated_phase4_t']), 'CALCULATED'],
        ['Same, cradle booked', f(M['calculated_R1_with_cradle_t']), 'CALCULATED'],
        ['Phase V, R3 and cradle', f(M['calculated_district_t']), 'CALCULATED (authoritative)'],
        ['Drawn geometry', f(M['drawn_district_t']), 'REPRESENTATION estimate'],
        ['Fictional design target', f(M['fictional_district_t']), 'TARGET (FT-P3-02)'],
        ['Fictional stretch', f(M['fictional_stretch_district_t']), 'TARGET']], num=(1,)))
    o.append('<p>Advances behind the target: field cage at 24 MJ/kg working (stretch 30), 4.8 GPa structure, a curtain-moderated crew shield core, '
             'shield rings rated for a 1.4 s curtain-loss transient, integrated equipment. No item counted twice: services in the engines, shared '
             'machinery in the hub, the cradle once, FORTRESS and HOT in the ship ledger.</p>')
    o.append('<h2>Requirements vs calculation</h2>')
    def rq(reg, case='departure'):
        a, b = EC[(reg, case)], EF[(reg, case)]
        pa = f" · {f(a['propellant_t'])} t" if a['propellant_t'] else ''
        pb = f" · {f(b['propellant_t'])} t" if b['propellant_t'] else ''
        return [E(reg), f"{a['thrust_per_engine_MN']:.0f} MN/engine{pa}", f"{b['thrust_per_engine_MN']:.0f} MN/engine{pb}"]
    rows = [rq(r) for r in ('ordinary 0.5 g', 'lower-performance 0.25 g', 'high-performance 1.5 g', 'surge 3 g', 'emergency 10 g')]
    rows.append(['0.016 c four-burn full return', f"{calc['four_burn_v_c']:.4f} c: not met", f"{fic['four_burn_v_c']:.4f} c: met"])
    o.append(table(['Requirement (FD-S1, 8 % mixing loss, mass changing)', f"Calculated ship {f(calc['departure_t'])} t, canon ve",
                    f"Fictional design ship {f(fic['departure_t'])} t"], rows))
    o.append('<p>Reserves on the fictional ship: 10 g minute 126 t, plus a 3 g hour 654 t, plus 6 h at 1.5 g 1,435 t. The reference four-burn '
             '0.016 c full return is met with no reserve; a standard mission holding the emergency reserve flies 0.0157 c. Not every reserve on every '
             'mission; nothing removed.</p>')
    o.append('<h2>FORTRESS and the Burn Stack</h2>')
    o.append(f"<p>888 t vs 705 t reconciled: Phase IV added a rails-as-battens credit to FORTRESS-F; the FORTRESS thread's topology already uses the "
             f"rails. Phase V uses that topology only: {f(FO['fortress_topology_t'])} t on the calculated ship, {f(fic['fortress_t'])} t on the fictional "
             "design ship. Four pickups per engine on the trunnions, the kept Vertex cradle and struts, the WSI thrust ring at x −172.7: no extra "
             "structure. 10 g and the Burn Stack stay; FE qualification remains Track R work.</p>")
    o.append('<h2>Readiness and limitations</h2>')
    o.append(table(['Item', 'State', 'Note'], [[E(r['item']), E(r['state']), E(r['note'])] for r in O['readiness']]))
    o.append('<p class="small mut">Limits: curtain SPECULATIVE; fictional masses are allocations; exposure from a 300,000-ray Monte Carlo on proxy '
             'geometry; stray field from point dipoles; pair trip rigid-body; no FE, vibration or plasma model of four burns. Canon amendment '
             '(four cores) is a draft only; Drive unchanged.</p>')
    o.append('<p class="small mut">Source: lab/studies/fiji-drive-architecture/phase5 (fda5.py → results/fda5.json, engine5.py, REPORT_P5.md, '
             'register_proposals_p5.toml, CANON_AMENDMENT_P5.md, REVIEW_FDA5_DISTRIBUTED_CROWN.blend) on branch claude/cloud/fiji-drive-architecture.</p>')
    o.append('</div></section>')
    o.append('<div class="band" id="phase4" style="border-top:2px solid var(--line)"><div class="wrap"><p class="mut small">Below: FDA Phase IV '
             '(Concept D introduced), unchanged. Phases III, II and I follow it.</p></div></div>')
    return '\n'.join(o)


def main():
    subprocess.run([sys.executable, str(TASK/'phase4/build_page4.py')], check=True)
    p4 = (TASK/'phase4/page/index.html').read_text()
    p4 = p4.replace('Fiji Drive study, Phase IV', 'Fiji Drive study, Phase V')
    i = p4.index('<section class="band top">')
    page = p4[:i]+phase5()+'\n'+p4[i:].replace('<section class="band top">', '<section class="band">', 1)
    OUT.mkdir(exist_ok=True); (OUT/'img').mkdir(exist_ok=True)
    for jpg in (TASK/'phase4/page/img').glob('*.jpg'):
        shutil.copy(jpg, OUT/'img'/jpg.name)
    for png in sorted((HERE/'renders').glob('*.png')):
        Image.open(png).convert('RGB').save(OUT/'img'/(png.stem+'.jpg'), quality=80, optimize=True, progressive=True)
    (OUT/'index.html').write_text(page)
    print('page', len(page), 'bytes', len(list((OUT/'img').glob('*.jpg'))), 'images')


if __name__ == '__main__':
    main()
