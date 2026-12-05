"""WSI closeout: thermal and electrical items at the final WSI-1.0 point (WSI-D7 shutdown store, WSI-D8 LOW growth) and the thermal /
electrical ledgers. Reads results/final/final_point.json (final.py).

D8 LOW: the ISSA options O1-O3 (aft into HOT, radial past r 37, forward into the ring sweep) stay rejected and the forward tabs are
already at their ring-limited length, so the one-loop-lost growth is placed as O6: the LOW/WARM boundary moves aft on all three blades
(LOW takes WARM panel length); WARM keeps its load on less area and runs warmer. LOW stays at 320 K (no 332 K float).
D7 store: sized on the worst EM-pump part-flow model (remaining.c01) with usable energy = nameplate x depth of discharge x end-of-life
state of health, discharge power with a pack C-rate limit, and its heat into LOW.

    python3 work/wayfarer-systems-integration/wsi/systems.py      # -> results/final/systems.json
"""
import json

import common
from common import R, cs, issa_point, issa_c11
import final as F
import remaining as rm

SIG = 5.670374e-8


def psat(T):
    """Water saturation pressure, MPa (Antoine-type fit, 400-520 K, ~2 %)."""
    import math
    return math.exp(16.3872-3885.70/(T-42.98))/1e3


def main():
    pt = json.loads((R/'final'/'final_point.json').read_text())
    with F.he3_density():
        P = issa_point(pt['structure_total_t']-common.STRUCT_LINE_T+pt['wsi_rows_t'])
    C11, _ = issa_c11(); RP = P['RAD']['preferred']; lc = cs.low_cases(P['RAD'], P['C'])
    L0, W0 = cs.RD['low'], cs.RD['warm']
    have = lc['rows'][0]['capacity_W']; load = lc['rows'][0]['load_W']; one = L0['capacity_after_loop_loss']
    q_low = L0['design_W']/(20.0*6*30.5)*(RP['T_low_K']/L0['T_K'])**4          # LOW design flux at 320 K, W/m2 (two-sided panel area basis)
    need_one = max(0.0, load/one-have); area = need_one/q_low; dL = area/(6*30.5)
    warm_len = 22.5; T_w = RP['T_warm_K']; T_w_new = T_w*(warm_len/(warm_len-dL))**0.25
    after = dict(capacity_W=have+need_one, one_loop_W=(have+need_one)*one, nominal_margin_W=have+need_one-load, one_loop_margin_W=(have+need_one)*one-load,
                 recovery_load_W=lc['rows'][1]['load_W'], recovery_both_loops_margin_W=have+need_one-lc['rows'][1]['load_W'],
                 recovery_rule='both loops: the 125 % re-cool fits only partly; one loop lost: coolers capped at 100 % (no surge), re-cool at the operating rate')
    low = dict(T_low_K=RP['T_low_K'], before=lc['rows'], growth_W=need_one, growth_area_m2=area, area_convention='panel area counted on both faces (ISSA convention: '
               '6 faces x 30.5 m span per metre of blade length); view factor of the blade section 1.0 to space except the 10 % tab penalty already in the capacity',
               placement=dict(option='O6: LOW/WARM boundary moves aft on the three blades', boundary_x=(72.9-dL, 73.4-dL), low_x=(73.4-dL, 93.4), shift_m=dL,
                              warm_x=(50.4, 72.9-dL), T_warm_K=(T_w, T_w_new),
                              water_pressure_note=f'WARM water rises {T_w:.0f} -> {T_w_new:.0f} K: saturation pressure ~{psat(T_w):.2f} -> ~{psat(T_w_new):.2f} MPa, so the WARM loop design '
                                                  f'pressure goes from 1.1 to {1.2*psat(T_w_new):.1f} MPa (PROTOTYPE; Track R pressurised-water practice) and the WARM machinery '
                                                  'reject limit of FT-09 moves up with it',
                              brow='inside the blade envelope (r <= 37 m), so inside the Brow shadow (r 45 - 8 m)', habitat='the LOW forward end stays at x 93.4 (0.25 m aft of the ring sweep, unchanged) and the tabs are unchanged; the growth is at the aft end, 26 m from the sweep'),
               after=after, rule='one LOW loop lost: coolers capped at 100 % of the operating input; re-cool at the reduced rate; LOW never floats to 332 K',
               planform_m2=area/2, mass_t=area/2*5.0/1e3, mass_note='5 kg/m2 planform allowance in the ledger (LOW growth row); the panels replace WARM panels, the allowance covers the '
               'WARM pressure upgrade', convention_reconciliation='the 351 m2 starting value was a planform area at the ideal two-sided flux 2 x 0.85 sigma T^4; the ISSA LOW '
               'design flux (fin efficiency, both faces counted) is lower, so the same heat needs about 557 m2 planform (1,113 m2 of faces)')
    # D7 store
    c01 = rm.c01(P, C11); worst = max(c01['cases'], key=lambda r: r['bridge_J'])
    usable = 1.25*worst['bridge_J']; dod, soh = 0.8, 0.8; name = usable/(dod*soh); e_spec = 0.15e6; p_req = c01['P0_W']-c01['surplus_EOL_W']
    c_max = 60.0                                                                    # pulse C-rate limit of high-power Li-ion / LTO cells, 30 s (LIT order)
    name = max(name, p_req/c_max*3600.0)                                             # nameplate J so that the pulse stays within c_max
    mass_e = name/e_spec; c_rate = p_req/(name/3600.0); mass = max(mass_e, p_req/3.0e3)
    store = dict(bridge_worst_J=worst['bridge_J'], model=worst['model'], usable_J=usable, nameplate_J=name, depth_of_discharge=dod, end_of_life_soh=soh,
                 discharge_power_W=p_req, c_rate=c_rate, mass_t=mass/1e3, energy_limited_mass_t=mass_e/1e3, power_limited_mass_t=p_req/3.0e3/1e3,
                 transfer='services bus -> L2 tie + store within 50 ms (static transfer switch); store carries the ramp (30 s) and the gap until the L2 surplus covers',
                 heat_W=0.05*p_req, thermal=f'5 % of the discharge power ({0.05*p_req/1e3:.0f} kW) for 30 s = {0.05*p_req*30/1e6:.0f} MJ, absorbed by the pack (about {0.05*p_req*30/(mass*1000):.1f} K rise at '
                         '1 kJ/kg K) and rejected to LOW afterwards; cell limit 330 K with LOW at 320 K; trickle charge from the L2 surplus',
                 defense_buffer_J=c01['buffer_J'], defense_buffer_untouched=True,
                 c_rate_limit=c_max, sizing_note='power and C-rate govern (a 30 s, 7 MW pulse), not energy: the nameplate is set by the 60 C pulse limit',
                 status='ALLOCATED and sized; C-01 NOT resolved: EM-pump part-flow curve, drive decay heat, HOT loop at part flow and Li freeze margins remain OPEN')
    thermal = dict(cryo_input_W=P['C']['operating_input_W'], cryo_reject_W=RP['cryo_reject_at_T_W'], low=low['after'], T_low_K=RP['T_low_K'], T_warm_K=T_w_new,
                   hot_reserve_nominal_issa_W=P['RAD']['budget']['reserve_nominal_W'], hot_reserve_reactive_issa_W=P['RAD']['budget']['reserve_reactive_W'])
    import blades                                                       # radiator correction: the one place the corrected reserve is computed
    hr = blades.hot_reserve(blades.layout(placement=low['placement']), thermal['hot_reserve_nominal_issa_W'], thermal['hot_reserve_reactive_issa_W'])
    thermal.update(hot_reserve_nominal_W=hr['nominal_after_W'], hot_reserve_reactive_W=hr['reactive_after_W'], hot_reserve_items=hr['items'])
    out = dict(point=pt, low=low, store=store, c01_cases=c01['cases'], thermal_ledger=thermal,
               electrical=dict(units='3 x 3.5 MWe L2 (FT-03), services bus, L1 pickups (FT-04 conditional)', cryo_input_W=P['C']['operating_input_W'],
                               surplus_EOL_W=c01['surplus_EOL_W'], store=store['mass_t']))
    (R/'final'/'systems.json').write_text(json.dumps(out, indent=1, default=float))
    print('LOW growth', round(need_one/1e3), 'kW', round(area), 'm2, shift', round(dL, 2), 'm, WARM', round(T_w, 1), '->', round(T_w_new, 1), 'K; after', {k: round(v/1e3) for k, v in after.items() if k.endswith('W')})
    print('store', round(store['mass_t'], 2), 't', round(usable/1e6, 1), 'MJ usable', round(p_req/1e6, 2), 'MW C', round(c_rate, 1), 'thermal keys', list(P['RAD'].keys()))


if __name__ == '__main__':
    main()
