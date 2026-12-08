#!/usr/bin/env python3
"""Regenerate the numeric sections of REPORT_P2.md from results/fda2.json. CP1 text stays as written (its numbers are refreshed by the
inputs hash only); everything from '## CP2' on is generated here.

    python3 lab/studies/fiji-drive-architecture/phase2/write_report.py
"""
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = json.loads((HERE/'results/fda2.json').read_text())
REP = HERE/'REPORT_P2.md'


def f0(x): return f'{x:,.0f}'
def f1(x): return f'{x:,.1f}'
def t(kg): return f'{kg/1e3:,.0f} t'


def cp2():
    R = D['reference']; sh = R['ship']; rad = R['radiation']; cage = R['cage']; drv = R['drive']; hot = R['hot']; tiers = R['tiers']
    led = D['energy_ledger']; ops = D['operations']; tr = D['transients']; dose = D['crew_dose']
    o = []
    o.append('## CP2: cage, exposure, curtain ledger, 2,400 K HOT, operations\n')

    # II-E cage
    m = cage['material']
    o.append('### Field cage FT-14 (II-E)\n')
    o.append(f"Nominal {cage['B_nominal_T']:.1f} T over {f0(cage['field_volume_m3'])} m3 (field extent {cage['extent_actual']:.2f} of the plasma volume, "
             f"plasma radius optimized for the least stored field) stores {cage['W_nominal_J']/1e12:.2f} TJ at {cage['pressure_nominal_GPa']:.1f} GPa; at "
             f"saturation {cage['B_saturation_T']:.0f} T it is {cage['W_saturation_J']/1e12:.2f} TJ at {cage['pressure_saturation_GPa']:.1f} GPa.\n")
    o.append('| Value | Basis | Number |\n| --- | --- | --- |')
    o.append(f"| Constituent fibre | FT-14B | {m['fibre_J_kg']/1e6:.0f} MJ/kg |")
    o.append(f"| Composite ultimate | x Vf 0.6 x knockdown 0.625 | {m['composite_ultimate_J_kg']/1e6:.1f} MJ/kg ({m['ultimate_stress_GPa']:.1f} GPa) |")
    o.append(f"| Working allowable | / 1.5 | {m['working_J_kg']/1e6:.1f} MJ/kg ({m['working_stress_GPa']:.1f} GPa) |")
    o.append(f"| Saturation at ultimate | W_sat / ultimate capacity | factor {m['saturation_safety_factor']:.2f} |")
    o.append(f"| Member efficiency | bending, buckling, off-axis | 0.6 |\n")
    o.append('| Cage item | Mass |\n| --- | --- |')
    for k, v in cage['items_kg'].items():
        o.append(f"| {k.replace('_', ' ')} | {t(v)} |")
    o.append(f"| **field system total** | **{t(cage['total_kg'])}** |\n")
    o.append(f"Stored-energy failure: {cage['W_nominal_J']/4.184e12:.1f} kt TNT-equivalent at nominal. Quench and loss of cooling route it to the "
             "flush dump (hydrogen reserve); the cage is segmented so that a broken member unloads its neighbours inward. Qualification chain: "
             "fibre lot, coupon, element, member, joint, subscale coil at full stress, fatigue over the burn count, neutron fluence (register FT-14).\n")

    # II-C exposure
    o.append('### Exposure of every drive component (II-C, FT-12)\n')
    o.append(f"Track R ray cast, {rad['raycast']['rays']:,} rays from the plasma volume, Te {rad['raycast']['Te_keV']:.0f} keV. Geometric interception "
             "(first-hit share of directions) and species-dependent deposition (share of each emission that the part's layer stack keeps) are "
             "separate columns. Open sky (rays that leave without a hit): " f"{rad['raycast']['open_sky_share']*100:.1f} %.\n")
    o.append('| Component | Tier | First hit | Bremsstrahlung deposited | Neutrons deposited | Synchrotron deposited | Absorbed share of fusion |\n| --- | --- | --- | --- | --- | --- | --- |')
    for g, v in rad['raycast']['groups'].items():
        a = rad['absorbed'][g]
        o.append(f"| {g} | {'/'.join(v['tier'])} | {v['first_hit_share']:.4f} | {v['brems_dep_share']:.4f} | {v['neutron_dep_share']:.4f} | "
                 f"{v['synch_dep_share']:.4f} | {a['share_of_fusion']:.2e} |")
    o.append(f"\nDrawn total {rad['f_abs_drawn']*100:.2f} % of fusion power against the Track F {rad['f_abs_target_FT']:.0e}: the declared FT-12 x FT-13 "
             f"advance is a factor {rad['gap_factor']:,.0f}. The Track F allocation by tier (proportions of the drawing):\n")
    o.append('| Tier | Temperature | Drawn share | Proportional heat | Budget | Further shadowing required |\n| --- | --- | --- | --- | --- | --- |')
    for k, v in tiers['tiers'].items():
        prop = v.get('proportional_W', v['design_W']); bud = v.get('budget_W')
        o.append(f"| {k} | {tiers['temperatures_K'][k]:.0f} K | {v['drawn_share']*100:.1f} % | {prop/1e9:,.2f} GW | "
                 f"{(f'{bud/1e6:,.2f} MW' if bud else 'rest to HOT')} | {(f'x {v['extra_shadow_factor']:,.0f}' if bud else '-')} |")
    o.append('\nStand-off a shield or part needs to subtend FT-12\'s 5e-4 of the sky on its own (half-angle where the cap = 5e-4):\n')
    o.append('| Item | Radius | Distance now | Sky share now | Distance for 5e-4 |\n| --- | --- | --- | --- | --- |')
    for r in rad['silhouette']['rows']:
        need = r['radius_m']/math.tan(math.acos(1-2*5e-4))
        o.append(f"| {r['item']} | {r['radius_m']:.1f} m | {r['distance_m']:.0f} m | {r['sky_share']:.4f} | {need:,.0f} m |")
    bx = json.loads((HERE/'results/blade_exposure.json').read_text())
    o.append(f"\n**The HOT blades are in the burn's sky (RP-BLADE).** A post-convergence ray cast with the blades and casing added "
             f"({bx['rays']:,} rays) finds the casing fully shadowed by the shield but the three 2,400 K blades hit by "
             f"{bx['first_hit_share']['HOT blades']:.2e} of all rays, at grazing incidence through the open sky between the shield rim and the "
             f"lattice. As drawn that is {bx['blade_absorbed_W']/1e9:,.0f} GW on the blade faces, more than the whole HOT design load "
             f"({bx['hot_design_W']/1e9:,.0f} GW), and {bx['extra_shadow_needed']:.1f}x the entire FT-12 budget for the blades alone. FT-12 covers it "
             "by declaration; the drawing needs a shadow collar or a different blade root before Phase III treats it as closed.\n")
    o.append('\nNo drawn hardware reaches 5e-4 by distance alone: FT-12 is a property of the arrangement (shadowing by the shield, the curtain '
             'and edge-on blades), not a stand-off. Research problems carried: **RP-SYN** (1 % synchrotron needs a reflecting lattice face of '
             'about 0.99), **RP-BOOT** (ignition at partial field), **RP-DOSE** (below).\n')

    # II-D ledger
    o.append('### Energy and mass-flow ledger (II-D, FT-13)\n')
    rows = [('Fusion', led['fusion_W']), ('Charged products', led['charged_W']), ('Bremsstrahlung', led['bremsstrahlung_W']),
            ('Synchrotron', led['synchrotron_W']), ('Neutrons', led['neutron_W']), ('Curtain (soft X-rays to propellant)', led['curtain_absorbed_W']),
            ('To hardware (FT-12 x FT-13, 4e-5)', led['to_hardware_W']), ('Escaped photons', led['escaped_photons_W']),
            ('Escaped neutrons', led['escaped_neutrons_W']), ('Plasma into nozzle', led['plasma_into_nozzle_W']), ('Jet', led['jet_W']),
            ('Nozzle losses (leave with the exhaust)', led['nozzle_losses_W'])]
    o.append('| Flow | Power |\n| --- | --- |')
    for k, v in rows:
        o.append(f"| {k} | {v/1e12:,.3f} TW |")
    o.append(f"\nEnergy closes to {led['checks']['energy_closes']:.1e}. Required nozzle efficiency {led['nozzle_efficiency_required']:.3f} (FT-16 PROPOSED). "
             f"Mass flow {led['mass_flow_kg_s']:.2f} kg/s = reacted {led['reacted_kg_s']:.2f} (He-3 {led['he3_kg_s']:.2f}, D {led['d_kg_s']:.2f}) + unburned "
             f"{led['unburned_feed_lost_kg_s']:.2f} + hydrogen {led['hydrogen_kg_s']:.2f} kg/s; the curtain hydrogen is part of the hydrogen and counted once. "
             "The 0.1 deposited share applies only to soft X-rays in curtain sight lines; hard X-rays and neutrons are never credited to it.\n")

    # II-F HOT
    o.append('### 2,400 K HOT section (II-F, FT-15)\n')
    o.append('| Quantity | Value |\n| --- | --- |')
    o.append(f"| Drive heat / other committed / design (10 % reserve, S0 excluded) | {hot['drive_heat_W']/1e9:,.1f} / {hot['other_committed_W']/1e9:,.2f} / {hot['design_W']/1e9:,.1f} GW |")
    o.append(f"| Surface / lithium vapour / source walls | {hot['surface_T_K']:.0f} / {hot['vapour_T_K']:.0f} / {hot['wall_T_K']:.0f} K |")
    o.append(f"| Lithium vapour pressure | {hot['li_vapour_pressure_MPa']:.1f} MPa |")
    o.append(f"| Vapour flow (latent 20 MJ/kg) vs WSI liquid flow | {f0(hot['vapour_flow_kg_s'])} vs {f0(hot['wsi_liquid_flow_kg_s'])} kg/s |")
    o.append(f"| Planform (WSI) | {f0(hot['planform_m2'])} m2 ({f0(hot['wsi_planform_m2'])} m2) |")
    o.append(f"| Three blades, r {6.5:.1f} to {hot['r_outer_m']:.0f} m, HOT length (WSI) | {hot['hot_length_m']:.0f} m ({hot['wsi_hot_length_m']:.0f} m) |")
    o.append(f"| Masses: area / transport / machinery / P13 bulkhead | {t(hot['masses_kg']['radiating_area'])} / {t(hot['masses_kg']['transport'])} / {t(hot['masses_kg']['machinery'])} / {t(hot['masses_kg']['bulkhead_P13'])} |")
    o.append(f"| Pumping (liquid return) | {hot['pump_W']/1e6:.1f} MW |")
    e = hot['expansion']
    o.append(f"| Expansion 300 to 2,450 K: C/C fins / Mo-Re trunks | {e['fin_CC_mm_per_m']:.1f} / {e['trunk_MoRe_mm_per_m']:.1f} mm/m ({e['trunk_total_m']:.1f} m per trunk run; {e['joints']}) |")
    fs = hot['frozen_start']
    o.append(f"| Frozen start (FDA-RQ-04) | {fs['warm_energy_J']/1e12:.1f} TJ at 5 % power: {fs['thaw_time_s']/60:.0f} min; keeping HOT above 454 K would take {fs['hold_above_freeze_W']/1e9:.2f} GW |")
    o.append(f"| One blade of three lost | thrust limited to {hot['degraded_one_blade_thrust_share']*100:.0f} % |")
    o.append(f"| S0 (conditional, not credited) | {hot['s0_conditional_W']/1e9:.1f} GW |")
    o.append('\nBlade trade (three blades kept, D-F; width chosen, PROTOTYPE r 60 m):\n')
    o.append('| r outer | Span | HOT length | Growth vs WSI |\n| --- | --- | --- | --- |')
    for b in hot['blade_trade']:
        o.append(f"| {b['r_outer_m']:.0f} m | {b['span_m']:.0f} m | {b['hot_length_m']:.0f} m | {b['growth_vs_wsi_m']:+.0f} m |")
    o.append('\nOnly the radiating area scales as 1/T^4. Transport keeps 0.55 of the WSI per-watt mass (refractory walls at 4 MPa instead of '
             'liquid lithium at 300 K sensible heat), so HOT mass is dominated by transport, not fins. The P13 bulkhead becomes a refractory '
             'W/C-C stack; L2 (896 K), WARM (490 K) and LOW (320 K) keep their blades and their own budgets, separated from HOT by P13. The '
             'blades stay edge-on to the burn (planes through the axis), so only their aft edges and the off-axis plasma see them.\n')

    # Section 12 P21b
    p = D['p21b']
    o.append('### P21b and the HOT budget without S0 (section 12)\n')
    o.append(f"At jet power {p['jet_W']/1e12:,.0f} TW the plume-photon share that fills the S0 credit is {p['allowed_ppm_of_jet']:.0f} ppm of jet power "
             f"(784 ppm at WSI-1.1, scaling as 1/P_jet). S0 ({hot['s0_conditional_W']/1e9:.1f} GW) is not credited; the HOT design carries a "
             f"{hot['reserve_W']/1e9:.1f} GW reserve on its own area.\n")

    # II-G operations
    o.append('### Operating sequence (II-G)\n')
    o.append('| State | Lattice | Field | Fusion | Duration | Energy |\n| --- | --- | --- | --- | --- | --- |')
    for r in ops['sequence']:
        o.append(f"| {r['state']} | {r['T_K']} | {r['field']} | {r['fusion']} | {r['duration']} | {r['energy']} |")
    o.append('\nStartup options (FDA-RQ-03):\n')
    o.append('| Option | Time | Mass | Verdict |\n| --- | --- | --- | --- |')
    for r in ops['startup_options']:
        o.append(f"| {r['id']} {r['name']} | {r['time_h']:.2f} h | {f0(r['mass_t'])} t | {r['verdict']} |")
    o.append(f"\n{ops['recommendation']}.\n")
    o.append(f"R8 reconciliation: the event is a shutdown (emergency thrust reduction), not a startup; the drive delivers "
             f"{tr['r8_impulse_s']:.2f} full-thrust-equivalent seconds against the {tr['r8_required_s']:.2f} s commanded (fuel burn-down 0.10 s). "
             "Thrust-time cases for PSA:\n")
    o.append('| Case | Event | Profile | Dynamic load factor |\n| --- | --- | --- | --- |')
    for c in tr['cases']:
        o.append(f"| {c['id']} | {c['event']} | {c['profile']} | {c['dlf']} |")

    # RP-DOSE
    o.append('\n### Crew dose behind the drive (RP-DOSE)\n')
    o.append(f"The habitat rings sit aft of the propellant farm, so the farm does not shadow them; the forward shield does it alone. Neutron power "
             f"{dose['neutron_W']/1e12:.1f} TW, rings {dose['habitat_distance_m']:.0f} m from the burn: unshielded {dose['unshielded_Sv_s']:,.0f} Sv/s. "
             f"The shield is therefore sized for the crew, not only the hardware: attenuation {dose['shield_attenuation']:.0e} = {dose['LiH_m']:.1f} m LiH "
             f"behind {dose['W_cm']:.0f} cm W. Mission dose from the drive over {dose['burn_days']:.1f} burn days: neutrons {dose['neutron_Sv_mission']*1e3:.1f} mSv, "
             f"hard photons {dose['photon_Sv_mission']*1e3:.4f} mSv, against a {dose['budget_Sv']*1e3:.0f} mSv planning budget "
             f"({'closes' if dose['closes'] else 'DOES NOT CLOSE'}). Scatter from the HOT blades and capture gammas in the shield stay OPEN.\n")
    return '\n'.join(o)+'\n'


def cp3():
    R = D['reference']; sh = R['ship']; gr = R['growth']; tk = D['tanks']; mp = D['mass_properties']; runs = D['structure_runs']
    o = ['## CP3: whole-ship convergence, structure handover, tanks, mass properties, crew profiles\n']
    o.append('### Coupled convergence (II-I)\n')
    o.append('Every iteration now carries the whole-ship consequences: thrust → fusion power → core layout → exposure, cage, drive → HOT area and blade '
             'length → propellant → T-A farm and LOW growth → ship length → casing and thrust-path mass (stability included) → departure mass. '
             'Convergence step < 0.5 %.\n')
    o.append('| Structure | Departure | Dry | Drive | HOT | Structure | Thrust | Fusion | Ship length shift | Iterations |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |')
    for k, v in runs.items():
        if v is None:
            o.append(f"| {k} | no closure (diverges: stability of the long thrust path) | | | | | | | | |")
            continue
        s = v['ship']
        o.append(f"| {k} | {f0(s['departure_t'])} t | {f0(s['dry_t'])} t | {f0(s['drive_t'])} t | {f0(s['hot_t'])} t | {f0(s['structure_t'])} t | "
                 f"{s['thrust_MN']:.0f} MN | {f0(s['fusion_TW'])} TW | +{v['growth']['forward_shift_m']:.0f} m | {len(v['history'])} |")
    scan = {(x['working_J_kg']/1e6, x['T_lattice_K'], x['a0_g']): x['departure_t'] for x in D['closure_scan']}
    o.append('\nWhole-ship closure scan (quick runs, Fortress keel; departure mass by FT-14 working strength, lattice state and departure acceleration):\n')
    o.append('| FT-14 working | Lattice | 0.136 g | 0.25 g | 0.35 g | 0.5 g |\n| --- | --- | --- | --- | --- | --- |')
    for w in (3.0, 6.0, 9.0):
        for T in (1000.0, 1100.0):
            cells = [(f"{scan[(w, T, a)]/1e3:.1f} kt" if scan.get((w, T, a)) else 'no closure') for a in (0.136, 0.25, 0.35, 0.5)]
            o.append(f"| {w:.0f} MJ/kg | {T:.0f} K | "+' | '.join(cells)+' |')
    o.append('\nThe Fortress keel (r 10 m) is the lead load path. MAT2 is reported as the alternative and is not promoted (owner rule); the '
             'existing H rails at r 5 m are too slender for a path this long.\n')
    pa = R['path']
    o.append(f"Thrust path (lead): {pa['layout']}, r {pa['path_radius_m']:.0f} m, length {pa['path_length_m']:.0f} m, root load {pa['root_load_N']/1e6:.0f} MN "
             f"(ultimate 1.4), {pa['governs']} governs, {t(pa['mass_kg'])}.\n")
    o.append('### Propellant, tanks and LOW (T-A)\n')
    o.append('| Species | Loaded | WSI-1.1 | Volume | Growth |\n| --- | --- | --- | --- | --- |')
    for k, v in tk['species'].items():
        o.append(f"| {k} | {f0(v['loaded_t'])} t | {f0(v['wsi_loaded_t'])} t | {f0(v['volume_m3'])} m3 | x {v['growth']:.2f} |")
    o.append(f"\nT-A keeps the WSI-1.1 arrangement (9 outer vessels a 6.45 m at R 27.75 m, 4 inner a 5.45 m at R 13.5 m, keepout gaps unchanged) and "
             f"all {tk['vessels']} stretch from {tk['wsi_farm_length_m']:.0f} m to {tk['farm_length_m']:.0f} m. Adding vessels in the gaps would shorten "
             f"the farm but has to clear the WSI keepouts first (option for Phase III). Cryocooler input {tk['cryo_input_W']/1e6:.2f} MW; LOW grows "
             f"{tk['low_extension_m']:.1f} m to restore its one-loop margin. The habitat is unchanged and moves forward with everything forward of HOT.\n")
    o.append('### Mass properties and attitude\n')
    o.append('| Item | Mass | x |\n| --- | --- | --- |')
    for it in mp['items']:
        o.append(f"| {it['item']} | {f0(it['mass_t'])} t | {it['x_m']:.0f} m |")
    o.append(f"\nShip x {mp['ship_x'][0]:.0f} to {mp['ship_x'][1]:.0f} m: {mp['ship_length_m']:.0f} m (WSI-1.1 {mp['wsi_length_m']:.0f} m). CG full "
             f"{mp['full']['cg_x_m']:.0f} m, empty {mp['empty']['cg_x_m']:.0f} m (travel {mp['cg_travel_m']:.0f} m). Pitch inertia full "
             f"{mp['full']['I_pitch_kg_m2']:.2e} kg m2. A 0.1 deg thrust misalignment at full thrust makes {mp['misalignment_torque_0p1deg_MNm']:.0f} MN m; "
             "thrust-vector control is differential channel flux (T-6), not RCS.\n")
    o.append('### Acceleration profiles and the crew (II-J)\n')
    o.append('| Profile | Total burn | Max | Longest burn | Upright work | Couch week |\n| --- | --- | --- | --- | --- | --- |')
    hm = {r['profile']: r for r in D['human']['rows']}
    for pr in D['profiles']:
        h = hm.get(pr['profile'], {})
        o.append(f"| {pr['profile']} | {pr['total_burn_days']:.1f} d | {pr['max_g']:.2f} g | {h.get('longest_burn_d', 0):.1f} d | "
                 f"{'yes' if h.get('upright_work') else 'no'} | {'yes' if h.get('couch_week') else 'no'} |")
    o.append(f"\n{D['human']['recommendation']} Limits imported from FORTRESS FX-H2 (not independent medical facts).\n")
    o.append('Missions at the 1.0 g cap (round trip, 0.016 c ceiling, full return reserve):\n')
    o.append('| Destination | Cruise | Round trip | Propellant used |\n| --- | --- | --- | --- |')
    mis = [m for m in D['missions'] if m['cap_g'] == 1.0][0]['missions']
    for m in mis:
        o.append(f"| {m['destination']} | {m['v_selected_c']:.4f} c | {m['round_trip_d']:.0f} d | {m['propellant_used_share']*100:.0f} % |")
    return '\n'.join(o)+'\n'


def cp4():
    bx = json.loads((HERE/'results/blade_exposure.json').read_text())
    o = ['## CP4: parametric assemblies, integrated review model, renders, review page\n']
    o.append('`phase2/make_review.py` (Blender 5.2) builds `lab/studies/fiji-drive-architecture/REVIEW_FIJI_DRIVE_ARCHITECTURE.blend` from '
             '`phase2/results/layout.json`: every drive component once (24 tip blankets, 24 Fiji lattice vanes, 10 hoop bands, 10 seed coils, '
             'end plug, shadow shield at its sized radius, 3 manifold coils, 16 channel coils, 12 nozzle coils, 4 longerons, service bay), the '
             'thrust ring, casing and Fortress keel, the three HOT blades at r 87 m, P13, L2/WARM/LOW, the WSI habitat rings and Brow as proxies '
             'moved forward, and the 13 stretched T-A vessels, in `WORK_FDA2_11..16` groups with the system colours. Field region, plasma, ray '
             'sample and clearance volumes (plume keepouts, shield shadow cone) are separate helper collections. Scenes: FDA2_SHIP (opens), '
             'FDA2_DRIVE_SECTION (100-degree wedge removed), FDA2_DRIVE_RAYS, WSI_1_1_APPROVED (the built production ship, appended unchanged) '
             'and COMPARE. The file is packed and self-contained; production assets and `src/` are untouched.\n')
    o.append('Maturity: drive core, shield, HOT blades M2 (parametric, dimensioned from the converged model); habitat, Brow, farm M1 proxies '
             '(WSI dimensions, positions moved). Renders (Cycles, software, relative only): `phase2/page/img/fda2_ship_3q`, `_side`, '
             '`_drive_section`, `_drive_rays`, `_compare` (JPEG; the PNGs stay local).\n')
    o.append(f"The 3D ray sample found a problem the 1D accounting missed (RP-BLADE): the blades see the burn at grazing incidence, "
             f"{bx['first_hit_share']['HOT blades']:.1e} of rays, {bx['blade_absorbed_W']/1e9:,.0f} GW as drawn (`phase2/blade_check.py`).\n")
    o.append('## Deliverables (brief section 20)\n')
    rows = [('1 Reconciled FDA-F3 reference', 'Current reference above; CP1 reconciliation table'),
            ('2 Technology register', '`data/technology_register.toml` 1.5: FT-12..15 APPROVED (FT-14B), FT-16 PROPOSED, FDA-RQ-03/04'),
            ('3 Fiji operating temperature and field state', 'CP1 Fiji law (D5): 1,000 K / 132 T nominal, 1,100 K / 150 T saturation'),
            ('4 Functional Lattice Core architecture', 'CP2 cage and exposure tables; layout.json; review model'),
            ('5 Manifold and four-nozzle architecture', 'layout.json manifold/channels/nozzles; review model; T-6 channel loss'),
            ('6 Energy and mass-flow ledger', 'CP2 ledger'), ('7 Field cage mass and interfaces', 'CP2 cage build-up; FT-14 register'),
            ('8 FT-15 thermal system', 'CP2 HOT table, blade trade, frozen start, degraded operation'),
            ('9 Radiation and S0 accounting', 'CP2 exposure, tiers, RP-BLADE; P21b without S0'),
            ('10 Ignition and shutdown requirements', 'CP2 operating sequence, startup options, R8, T-1..T-7'),
            ('11 PSA structural handover', 'CP3; sent to the structural-architecture thread'),
            ('12 MAT2 comparison', 'CP3 load-path table (alternative, not promoted)'),
            ('13 Convergence history', '`results/fda2.json` structure_runs[*].history; CP3'),
            ('14 Propellant and tankage', 'CP3 T-A and LOW'), ('15 Mission and acceleration profiles', 'CP3 profiles, missions'),
            ('16 Parametric Fiji Drive assemblies', '`fda2.py` layout()/components() → layout.json; make_review.py'),
            ('17 Integrated Blender review model', '`REVIEW_FIJI_DRIVE_ARCHITECTURE.blend`'),
            ('18 Renders', '`phase2/page/img/`'), ('19 Review page', '`phase2/page/` (private artifact, Phase I kept below)'),
            ('20 Remaining problems and assumptions', 'RP-BLADE, RP-DOSE, RP-SYN, RP-BOOT; register entries'),
            ('21 Commit SHA and validation', 'given in the thread reply with the final commit; unit tests and production-unchanged check below'),
            ('22 Phase III proposal', 'below')]
    o.append('| Deliverable | Where |\n| --- | --- |')
    o += [f'| {a} | {b} |' for a, b in rows]
    o.append('\n## Validation\n')
    o.append('- Unit tests: `python3 -m unittest discover -s tests`: 527 tests OK (1 skipped), 2026-12-05.\n'
             '- Production unchanged: against main the branch changes only `data/technology_register.toml` (nothing in src/, tools/, tests/, godot/, web/ or CI reads it), TODO and `work/`; '
             'a full build of the approved ship from this branch left every tracked file unchanged. No full pipeline: no generator or geometry infrastructure changed.\n'
             '- Model checks: energy ledger closes to 0; convergence step < 0.5 % for every closing run; crew dose 47 mSv against 50 mSv.\n')
    o.append('\n## Phase III proposal (production integration)\n')
    o.append('1. Close RP-BLADE first: a shadow collar at the shield rim or blade roots forward of the shield cone; rerun the coupled closure.\n'
             '2. Shorten the ship: vessels in the T-A keepout gaps where the keepouts allow; recheck LOW and the thrust path.\n'
             '3. PSA structural pass at the converged loads (Fortress keel lead, MAT2 alternative), dynamics with the 0.1 deg TVC case.\n'
             '4. Decide the design point with the honest masses: 0.5 g (61 kt) or 0.35 g (about 36 kt) with 0.5-1.36 g surge.\n'
             '5. Then promote: generators in `src/wayfarer/components/` for the Lattice Core, shield and HOT blades (M3), parameters into '
             '`data/wayfarer_3d.toml` with register refs, full pipeline and accept; runtime export for the web viewer.\n')
    return '\n'.join(o)+'\n'


def main():
    s = REP.read_text()
    s = re.sub(r'\(inputs hash [0-9a-f]+\)', f"(inputs hash {D['inputs_hash']})", s)
    sh = D['reference']['ship']; mp = D['mass_properties']; dose = D['crew_dose']
    ref = (f"<!-- REF -->\n**Current reference (0.5 g at loaded departure, lattice 1,000 K / 132 T, FT-14B 6 MJ/kg, Fortress keel, whole-ship coupling):** "
           f"departure {sh['departure_t']:,.0f} t, dry {sh['dry_t']:,.0f} t, thrust {sh['thrust_MN']:.0f} MN, fusion {sh['fusion_TW']:,.0f} TW, "
           f"drive {sh['drive_t']:,.0f} t, HOT {sh['hot_t']:,.0f} t, ship length {mp['ship_length_m']:.0f} m, end acceleration at constant thrust "
           f"{sh['end_accel_g']:.2f} g, crew dose from the drive {dose['total_Sv_mission']*1e3:.0f} mSv per mission.\n<!-- /REF -->")
    s = re.sub(r'<!-- REF -->.*?<!-- /REF -->', ref, s, flags=re.S)
    i = s.find('## CP2')
    head = s if i < 0 else s[:i]
    REP.write_text(head.rstrip('\n')+'\n\n'+cp2()+'\n'+cp3()+'\n'+cp4())


if __name__ == '__main__':
    main()
