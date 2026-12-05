#!/usr/bin/env python3
"""Builds the private review page: FDA Phase IV (Distributed Fiji Crown, Concept D) on top, then Phase III, Phase II (research
configuration, not selected) and Phase I, all kept. Writes phase4/page/index.html and phase4/page/img/*.jpg.

    python3 lab/studies/fiji-drive-architecture/phase4/build_page4.py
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
import build_page3 as b3                                                    # noqa: E402  (table, img, layers, f helpers)

O = json.loads((HERE/'results/fda4.json').read_text())
E, f, table, layers = b3.E, b3.f, b3.table, b3.layers


def img(name, alt, cap, chip='MODEL'):
    return b3.img(name, alt, cap, chip)


def phase4():
    EP = O['equal_power']; CMP = EP['comparison']; S = O['ships']; EM = O['emergency']; IO = O['independent_ops']
    FO = O['fortress']; MP = O['mission_profiles']; VE = O['ve_ledger']; F4 = O['f4']; F31 = O['f3_01']; RT = O['radiation_thermal']
    D05, A05 = S['0.5g']['D'], S['0.5g']['A']
    fc = {(round(r['a_g'], 2), r['ve_case']): r for r in O['fictional_closure_D']['rows']}
    c05, c25 = fc[(0.5, 'ceiling')], fc[(0.25, 'ceiling')]
    o = []
    o.append('<section class="band top"><div class="wrap">')
    o.append('<p class="mut small">FDA Phase IV · Distributed Fiji Crown (Concept D) · Design-led Hard Science Fiction · a Track F study for owner '
             'review, not canon, not deployed · WSI-1.1 stays the production ship · canon topology stays one core, four nozzles</p>')
    o.append('<h1>Four self-contained Fiji engines in the Vertex positions, inside the 390 m ship</h1>')
    o.append('<p>Each Vertex engine becomes a whole Fiji engine: its own fusion column, lattice, seed rings, forward shield, local shadow crown, '
             'reaction-mass injector and magnetic nozzle. A central hub carries propellant, power, ignition charging, synchronisation and '
             'maintenance. No plasma moves between parts of the ship. D fits the envelope (A +30.5 m, C +41 m); it pays in mass and radiation.</p>')
    o.append(img('fda4_d2_aft3q', 'Concept D on the WSI-1.1 ship, aft three-quarter view',
                 'D2 "Open technological" on the approved ship: four engines at the Vertex pitch, hub between them, blade tips swept (pink).'))
    o.append(table(['At A\'s design power, equal assumptions', 'A Crown Core (Phase III)', 'D Distributed Fiji Crown'], [
        ['Length in the 390 m envelope', '+30.5 m', 'fits'],
        ['Fusion regions', 'one column, a 2.05 m', 'four columns, a 1.40 m'],
        ['Core field', f"{CMP['core_field_TJ']['A']:.2f} TJ + {CMP['plasma_transport_field_TJ']['A']:.2f} TJ channels", f"{CMP['core_field_TJ']['D']:.2f} TJ, no channels"],
        ['Drive district', f"{f(CMP['drive_district_t']['A'])} t", f"{f(CMP['drive_district_t']['D'])} t (×{EP['mass_factor_D_over_A']:.2f})"],
        ['Radiated power meeting hardware', f"{CMP['in_sight_share']['A']:.0%}", f"{CMP['in_sight_share']['D']:.0%}"],
        ['Radiation gap vs the 4e-5 budget', f"{CMP['gap_factor']['A']:,.0f}×", f"{CMP['gap_factor']['D']:,.0f}×"],
        ['Ship at 0.5 g', f"{f(A05['departure_t'])} t", f"{f(D05['departure_t'])} t"],
        ['HOT temperature needed at 0.5 g', f"{A05['hot_T_needed_K']:,.0f} K", f"{D05['hot_T_needed_K']:,.0f} K"],
        ['Largest field dump in one event', f"{CMP['core_field_TJ']['A']:.2f} TJ", f"{EP['D']['field_each_TJ']:.2f} TJ"],
        ['Seed-field charge at 100 MW', f"{CMP['seed_field_charge_h_at_100MW']['A']:.1f} h", f"{CMP['seed_field_charge_h_at_100MW']['D']:.1f} h per engine"],
        ['Engine out', 'no (one core)', 'yes: 3 engines, diagonal pair']]))
    o.append('<p><b>Finding:</b> distribution buys length, modularity and fault tolerance, and costs about half again the drive mass. '
             'Four engines against three radiator blades put two engines 6.2 m from a blade plane, so every engine needs a big shield and crown. '
             'The radiation gap grows from 1,000× to 1,737×; it is a finding, not closed.</p>')
    o.append('</div></section>')

    o.append('<section class="band" id="p4engine"><div class="wrap">')
    o.append('<h2>The engine: a Vertex evolution with its own fusion region</h2>')
    o.append(img('fda4_engine', 'One Distributed Fiji Crown engine with a 1.8 m person', 'One D2 engine, 32 m long, r 11.4 m (the Vertex envelope); 1.8 m person at the collar.'))
    o.append(img('fda4_cutaway', 'Engine quadrant cutaway', 'Quadrant cutaway: shield, seed rings, lattice vanes around the plasma column, shadow crown, nozzle loops.'))
    o.append('<details><summary>Per-engine mass at A\'s power</summary>' + table(['Item', 't'], [[E(k.replace('_', ' ')), f(v)] for k, v in EP['D']['per_engine_t'].items()]
             + [['<b>engine</b>', f"<b>{f(EP['D']['engine_t'])}</b>"], ['hub (shared)', f(EP['D']['hub_t'])]], num=(1,)) + '</details>')
    o.append(img('fda4_d1_d2_pair', 'D1 and D2 treatments side by side',
                 'Two treatments of the same engine: D1 "Compact mechanical" (jacketed, service housings) above, D2 "Open technological" below.'))
    o.append('</div></section>')

    o.append('<section class="band" id="p4district"><div class="wrap">')
    o.append('<h2>The district: four engines, one hub, the kept Vertex cradle</h2>')
    o.append(img('fda4_d2_district', 'Propulsion district close-up', 'District: engines at the production poses, hub machinery between them, the Vertex cradle and thrust ring kept.'))
    o.append('<details><summary>Rear and whole-ship views, D1 treatment</summary>' + img('fda4_d2_rear', 'Rear view', 'From astern.') +
             img('fda4_d2_side', 'Side view', 'Whole ship, side.') + img('fda4_d1_aft3q', 'D1 on the ship', 'D1 "Compact mechanical" on the ship.') +
             img('fda4_d1_district', 'D1 district', 'D1 district.') + '</details>')
    o.append(img('fda4_compare_sterns', 'Sterns at one scale', 'Same scale: WSI-1.1 approved Vertex, A Crown Core, C Open Lattice Crown, D Distributed Fiji Crown.'))
    o.append(img('fda4_compare_ships', 'Ships at one scale', 'Same scale: WSI-1.1, A, C, D, and the Phase II research configuration (not selected).'))
    o.append('</div></section>')

    o.append('<section class="band" id="p4modes"><div class="wrap">')
    o.append('<h2>Operating envelope: same jet power, more reaction mass</h2>')
    rows = [('10 g for 60 s, 20 s smoothstep ramps', EM['smoothstep_10g']), ('10 g for 60 s, hold only', EM['hold_only_10g']),
            ('10 g, 0.5 g/s linear ramps', EM['linear_0p5gs_10g']), ('3 g for 1 h', EM['surge_3g_1h']),
            ('1.5 g for 6 h', EM['high_performance_1p5g_6h']), ('Three engines, 7.5 g for 60 s', EM['three_engines_7p5g']),
            ('Diagonal pair, 5 g for 60 s', EM['diagonal_pair_5g'])]
    o.append(table(['Burn', 'Engines', 'Per engine MN', 've km/s', 'Propellant t'],
                   [[E(n), r['engines'], f(r['peak_per_engine_MN']), f(r['ve_min_km_s']), f(r['propellant_t'], 1)] for n, r in rows], num=(1, 2, 3, 4)))
    o.append(f"<p>The ramps cost more than Phase III's {EM['phase3_reference_t']:.0f} t hold-only figure: 174 t for the 10 g minute. "
             f"Holding one 10 g minute and one 3 g hour in reserve keeps {f(MP['reserve_t'])} t aside.</p>")
    o.append(f"<p><b>Independent operation.</b> {E(IO['trip_rule'])}. {E(IO['verdict'])}</p>")
    o.append(layers([
        ('Real Science', 'Thrust is 2P/ve at fixed jet power; a ramp spends propellant on the way up and down. Torque from an off-axis thrust turns the ship.'),
        ('Engineering Research', f"One engine tripping at 10 g puts {IO['engine_trip']['moment_GNm']:.1f} GN·m on the ship; dropping its diagonal partner in 0.2 s limits the turn to 0.05°."),
        ('Technological Gap', 'No engine today throttles 514 MN in 20 s, or mixes 582 kg/s of hydrogen into a PW jet.'),
        ('IGNITION Technology', 'FD-S1 surge injector per engine (approved); FT-P3-05 mixing (proposed, kept per engine).'),
        ('Wayfarer Implementation', 'One injector ring with 12 nozzles on each crown; master clock in the hub; pair-trip interlock.')]))
    o.append('</div></section>')

    o.append('<section class="band" id="p4rad"><div class="wrap">')
    o.append('<h2>Radiation and heat: the gap grows, and stays a finding</h2>')
    o.append(layers([
        ('Real Science', 'Photons and neutrons travel straight and are stopped only by matter; whatever stops them gets hot.'),
        ('Engineering Research', f"{CMP['in_sight_share']['D']:.1%} of the radiated power meets hardware: own shield 23 %, own crown 22 %, neighbours 3.7 %, hub 3.3 %. "
                                 'Cross-fire vanes between engines were tested and removed: they would catch 13 % to save 3 %.'),
        ('Technological Gap', f"{CMP['gap_factor']['D']:,.0f}× the canon 4e-5 heat budget (A 1,000×). Crew dose needs 3.2 m of LiH at the shield core."),
        ('IGNITION Technology', f"FT-12 lattice area ×{CMP['lattice_surface_m2']['D']/CMP['lattice_surface_m2']['A']:.2f}, flux per m² ×{RT['ft12']['wall_flux_ratio_D_over_A']:.2f}; "
                                'FT-13 curtain ×0.63 column density; FT-15 HOT 2,617 K at 0.5 g (FT-15 2,400 K).'),
        ('Wayfarer Implementation', 'Two-grade forward shield and local shadow crown per engine, rim radiators at 3,000 K, HOT blade roots swept 55 m (16 % of HOT area).')]))
    o.append('</div></section>')

    o.append('<section class="band" id="p4mass"><div class="wrap">')
    o.append('<h2>Mass: what the ledger owns, what is drawn, what closes</h2>')
    o.append(f"<p><b>F3-01.</b> The drawn Vertex engine is {f(F31['drawn_per_engine_t'])} t; the calculated Track F engine "
             f"{f(F31['calculated_track_f_engine_t'])} t; the same items at today's materials {f(F31['calculated_today_engine_t'])} t. The ledger owns the mass; nothing adopted.</p>")
    o.append(f"<p><b>F4.</b> Phase I's four-core 0.202 g and one-core 1.388 g used different bases. Rebased on Phase IV's D/A factors: 0.165 g on the F2 basis, "
             f"0.844 g on the F3 basis. The four-core penalty is real, not the 6.9× the raw numbers suggest.</p>")
    o.append(table(['Exhaust velocity case', 've Mm/s', 'District allowance t'], [[E(r['case']), f"{r['ve_Mm_s']:.2f}", f(r['district_allowance_t']) if r['district_allowance_t'] > 0 else 'none fits'] for r in VE['rows']], num=(1, 2)))
    o.append(f"<p>At the D-He3 ceiling the district must weigh ≤ {f(c05['drive_allowance_t'])} t at 0.5 g (×{c05['specific_mass_factor_needed']:.1f} lighter than D) "
             f"or ≤ {f(c25['drive_allowance_t'])} t at 0.25 g (×{c25['specific_mass_factor_needed']:.1f}). FORTRESS for D: {f(FO['net_t'])} t at Phase III topology "
             f"(A {f(FO['net_A_t'])} t; FORTRESS thread now {f(FO['latest_fortress_thread_t'])} t), four pickups of {f(FO['pickups']['load_10g_each_MN'])} MN at 10 g.</p>")
    o.append(table(['Mission with the reserve held', 'Burns (c)'], [[E(r['profile']), ' / '.join(f'{v:.4f}' for v in r['v_c'])] for r in MP['rows']]))
    o.append('</div></section>')

    o.append('<section class="band" id="p4reg"><div class="wrap">')
    o.append('<h2>FT-P3-01..06 reassessed for D; nothing adopted</h2>')
    o.append(table(['ID', 'Name', 'Verdict for D', 'Why'], [[r['id'], E(r['name']), E(r['verdict']), E(r['reason'])] for r in O['register']]))
    o.append('<h3>Owner decisions</h3><ol>'
             '<li>D or A: D fits 390 m and survives an engine loss; A is ×0.64 the drive mass and half the radiation gap. Recommendation: keep A as the reference and D as the in-envelope alternative.</li>'
             '<li>Topology: D would replace the canon one-core topology; that is the owner\'s call, not proposed here as canon.</li>'
             '<li>Treatment if D: D2 "Open technological" (recommended, reads as Vertex) or D1 "Compact mechanical".</li>'
             '<li>Blade-root sweep of 55 m (16 % of HOT area) or a shield-only solution.</li>'
             '<li>Adopted vs calculated mass (F3-01): let the ledger own the engine mass (recommended).</li>'
             '<li>FT-P3 reassessment: withdraw FT-P3-01 for D, keep the others proposed.</li></ol>')
    o.append('<p class="small mut">Source: lab/studies/fiji-drive-architecture/phase4 (fda4.py → results/fda4.json, REPORT_P4.md, register_proposals_p4.toml, '
             'REVIEW_FDA4_DISTRIBUTED_CROWN.blend) on branch claude/cloud/fiji-drive-architecture. Values are PROTOTYPE and Track F.</p>')
    o.append('</div></section>')
    o.append('<div class="band" id="phase3" style="border-top:2px solid var(--line)"><div class="wrap"><p class="mut small">Below: FDA Phase III '
             '(compact Fiji Drive, Concepts A, B, C), unchanged. Phase II and Phase I follow it.</p></div></div>')
    return '\n'.join(o)


def main():
    subprocess.run([sys.executable, str(TASK/'phase3/build_page3.py')], check=True)
    p3 = (TASK/'phase3/page/index.html').read_text()
    p3 = p3.replace('Fiji Drive study, Phase III', 'Fiji Drive study, Phase IV')
    i = p3.index('<section class="band top">')
    page = p3[:i]+phase4()+'\n'+p3[i:].replace('<section class="band top">', '<section class="band">', 1)
    OUT.mkdir(exist_ok=True); (OUT/'img').mkdir(exist_ok=True)
    for jpg in (TASK/'phase3/page/img').glob('*.jpg'):
        shutil.copy(jpg, OUT/'img'/jpg.name)
    for png in sorted((HERE/'renders').glob('*.png')):
        Image.open(png).convert('RGB').save(OUT/'img'/(png.stem+'.jpg'), quality=80, optimize=True, progressive=True)
    (OUT/'index.html').write_text(page)
    print('page', len(page), 'bytes', len(list((OUT/'img').glob('*.jpg'))), 'images')


if __name__ == '__main__':
    main()
