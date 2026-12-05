#!/usr/bin/env python3
"""Regenerate the numeric sections of REPORT_P2.md from results/fda2.json. CP1 text stays as written (its numbers are refreshed by the
inputs hash only); everything from '## CP2' on is generated here.

    python3 work/fiji-drive-architecture/phase2/write_report.py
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
    o.append('\n### Crew dose behind the drive (RP-DOSE, Track R)\n')
    o.append(f"Neutron power {dose['neutron_W']/1e12:.1f} TW; habitat {dose['habitat_distance_m']:.0f} m from the burn. Unshielded "
             f"{dose['unshielded_Sv_s']:,.0f} Sv/s; behind the hardware shadow shield (1e-4) {dose['with_hardware_shield_Sv_h']:,.0f} Sv/h. A "
             f"{dose['budget_Sv']*1e3:.0f} mSv budget over {dose['burn_days']:.1f} burn days needs attenuation {dose['attenuation_needed']:.1e}: by the "
             f"shield alone about {dose['extra_LiH_m']:.1f} m more LiH, +{f0(dose['extra_shield_t'])} t dry (about 3x in departure mass). "
             "The propellant farm in the line of sight is a hydrogen shield whose column is not yet computed, so the reference does not include "
             "this mass. This is the largest open item after CP2.\n")
    return '\n'.join(o)+'\n'


def main():
    s = REP.read_text()
    s = re.sub(r'\(inputs hash [0-9a-f]+\)', f"(inputs hash {D['inputs_hash']})", s)
    i = s.find('## CP2')
    head = s if i < 0 else s[:i]
    REP.write_text(head.rstrip('\n')+'\n\n'+cp2())


if __name__ == '__main__':
    main()
