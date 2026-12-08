"""WSI-1.1 T1-B (owner decision 2026-12-04 06:28Z): improved propellant-farm insulation instead of more LOW radiator, bounded.

The cryogenic load is two stages (ISSA consolidate.cryo, the model behind the WSI-1.1 ledger): a 20 K shield round all 13 vessels and a
3 K stage on the 6 helium-3 vessels. Each stage's lift is heat leak (MLI radiation + support conduction, support_factor 1.5: one third
of the leak is supports) plus a small nuclear term. Rejection into LOW is input + lift, input = lift x W/W (60 at 20 K, 1500 at 3 K).
So a cut in heat ingress reaches LOW multiplied by (W/W + 1) of its stage, the nuclear term and the avionics do not shrink, and a
uniform 13 % cut is not 13 % of the LOW load.

T1-B design (PROTOTYPE, Track F register TR-T1B):
  20 K outer blanket: 40 conventional MLI layers (1.8 kg/m2) -> 50 IMLI-class layers (discrete low-conductance spacers, 0.030 kg/m2 per
      layer incl. cover = 1.5 kg/m2). Radiative share scales 40/50; supports unchanged -> 20 K leak x 0.867 (-13.3 %).
  3 K stage (6 helium-3 vessels): an inner blanket of 10 IMLI-class layers between the 20 K shield and the vessel wall (radiative share
      x 2/3 against the present inner wrap) and support thermal intercepts at the 20 K shield (3 K support share x 0.75) -> 3 K leak x 0.694.
Cooler heads are re-sized to the new input (same 125 % installation rule).

    python3 work/wayfarer-systems-integration/wsi/t1b.py          # -> results/wsi11/t1b.json (read by t1b_apply.py)
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT/'work/wayfarer-systems-integration/results/wsi11/t1b.json'

# the WSI-1.1 cryogenic point (consolidate.cryo at the it3 shell area, reproduced in this session: input 1,471.37 kW)
STAGE = {'20K': dict(T=20.0, leak_W=12501.393478923897, nuclear_W=33.11815117548668, W_per_W=60.0),
         '3K': dict(T=3.0, leak_W=404.3973137850073, nuclear_W=75.13868628720701, W_per_W=1500.0)}
SUPPORT_FACTOR = 1.5                      # lift = area x flux x 1.5: the radiative (blanket) share is 1/1.5, supports 0.5/1.5
INSTALLED = 1.25                          # cooler heads installed at 125 % of the operating need
COOLER_T_PER_KW = 0.012                   # t per kW installed input (consolidate.cryo)
AREA_MLI_M2 = 51173.6754                  # fuel_loads.dry_mass: 92.11 t at 1.8 kg/m2 (all 13 vessels)
AREA_HE3_M2 = 404.3973137850073/(0.01*SUPPORT_FACTOR)   # the 3 K stage area (he3_stage_flux 0.01 W/m2)
LAYERS_20K = (40, 50); AREAL = (1.8, 1.5)  # kg/m2 before / after
INNER_LAYERS = 10; INNER_KG_M2_LAYER = 0.030; INNER_RAD = 2/3; SUPPORT_3K = 0.75; INTERCEPT_T = 0.5   # per helium-3 vessel
LAYER_MM = 0.4                            # IMLI-class layer pitch (25 layers per cm, conventional blankets 20-30 per cm)


def factor(rad, sup):
    return rad/SUPPORT_FACTOR+sup*(SUPPORT_FACTOR-1)/SUPPORT_FACTOR


def balance(f20, f3, avionics_W):
    rows, inp, lift = {}, 0.0, 0.0
    for k, f in (('20K', f20), ('3K', f3)):
        st = STAGE[k]; leak = st['leak_W']*f; l = leak+st['nuclear_W']; i = l*st['W_per_W']
        rows[k] = dict(leak_W=leak, lift_W=l, input_W=i, reject_W=i+l); inp += i; lift += l
    return dict(stages=rows, input_W=inp, lift_W=lift, reject_W=inp+lift, low_load_W=inp+lift+avionics_W,
                installed_input_W=inp*INSTALLED, recovery_reject_W=(inp+lift)*INSTALLED)


def main():
    C = json.loads((ROOT/'data/architecture/wsi_1_0.json').read_text()); low = C['thermal_ledger']['low']
    cap2 = low['capacity_W']; cap1 = low['one_loop_W']+low['one_loop_margin_W']             # one-loop capacity (load + margin)
    base = balance(1.0, 1.0, 0.0)
    avionics = low['one_loop_W']-base['reject_W']                                          # the non-cryo LOW load in the ledger
    f20 = factor(LAYERS_20K[0]/LAYERS_20K[1], 1.0); f3 = factor(INNER_RAD, SUPPORT_3K)
    new = balance(f20, f3, avionics); old = balance(1.0, 1.0, avionics)
    uni = balance(0.87, 0.87, avionics)                                                     # the owner's "about 13 %" applied uniformly
    def cases(b):
        rec_load = b['recovery_reject_W']+avionics
        one_margin = cap1-b['low_load_W']
        return dict(both_nominal_margin_W=cap2-b['low_load_W'], one_loop_nominal_margin_W=one_margin,
                    both_recovery_margin_W=cap2-rec_load,
                    one_loop_recovery=dict(surge_reject_W=max(0.0, one_margin), surge_fraction_of_nominal=max(0.0, one_margin)/b['reject_W'],
                                           rate_vs_full_recovery=max(0.0, one_margin)/(b['reject_W']*(INSTALLED-1))))
    # mass and volume
    he3 = [v for v in C['tanks']['vessels'] if v['species'] == 'helium-3']
    m_20k = (AREAL[1]-AREAL[0])*AREA_MLI_M2/1e3
    m_inner = INNER_LAYERS*INNER_KG_M2_LAYER*AREA_HE3_M2/1e3; m_int = INTERCEPT_T*len(he3)
    m_cool = -(old['installed_input_W']-new['installed_input_W'])/1e3*COOLER_T_PER_KW
    mass = dict(blanket_20K_t=m_20k, inner_3K_t=m_inner, intercepts_3K_t=m_int, cooler_heads_t=m_cool, net_t=m_20k+m_inner+m_int+m_cool,
                if_imli_areal_unmet_t=(LAYERS_20K[1]*0.045-AREAL[0])*AREA_MLI_M2/1e3+INNER_LAYERS*0.045*AREA_HE3_M2/1e3+m_int+m_cool)
    vol = dict(blanket_20K_thickness_mm=(LAYERS_20K[1]*LAYER_MM, LAYERS_20K[0]*10/25), inner_3K_thickness_mm=INNER_LAYERS*LAYER_MM,
               envelope_growth_mm=LAYERS_20K[1]*LAYER_MM-LAYERS_20K[0]*10/25+INNER_LAYERS*LAYER_MM)
    # thermal hold: all cooling of a vessel lost (both heads), the stage leak goes into the liquid; one head lost: 37.5 % of it
    latent = {'hydrogen': 446e3, 'deuterium': 304e3, 'helium-3': 8.6e3}
    n20 = len(C['tanks']['vessels'])
    def hold(b):
        out = {}
        for v in C['tanks']['vessels']:
            sp = v['species']; q = b['stages']['20K']['leak_W']/n20 if sp != 'helium-3' else b['stages']['3K']['leak_W']/len(he3)
            kg_day = q/latent[sp]*86400; lim = 0.001*v['loaded_t']*1e3
            out.setdefault(sp, dict(per_vessel_leak_W=q, boiloff_kg_day=kg_day, days_to_0p1pct_both_heads_lost=lim/kg_day,
                                     days_to_0p1pct_one_head_lost=lim/(kg_day*(1-0.625))))
        return out
    res = dict(status='STUDY / PROTOTYPE (WSI-1.1 release closeout, owner T1-B 2026-12-04)', model=__doc__.split('\n\n')[1],
               factors=dict(leak_20K=f20, leak_3K=f3, ingress_total=(new['stages']['20K']['leak_W']+new['stages']['3K']['leak_W'])/(old['stages']['20K']['leak_W']+old['stages']['3K']['leak_W'])),
               before=dict(**old, cases=cases(old), hold=hold(old)), after=dict(**new, cases=cases(new), hold=hold(new)),
               uniform_13pct=dict(input_W=uni['input_W'], cases=cases(uni), note='a uniform 13 % ingress cut on both stages leaves the one-loop case short'),
               capacity=dict(both_loops_W=cap2, one_loop_W=cap1, avionics_and_other_W=avionics),
               electrical=dict(L2_bus_saving_W=old['input_W']-new['input_W']), mass=mass, volume=vol,
               requirements=['One LOW loop lost: nominal cryogenic operation with >= 5 % of the one-loop capacity in hand (WSI-D8 rule plus margin)',
                             'Both loops: full 125 % re-cool after a fault within the LOW capacity',
                             'One loop lost: re-cool at the reduced rate the margin allows (surge fraction below), no boil-off',
                             'Head swap (ORU) inside the helium-3 hold time with both heads of a station lost',
                             'IMLI-class blanket: 0.030 kg/m2 per layer at conventional per-layer performance, 6-year life, MMOD cover (TR-T1B)',
                             'Vessel envelope growth within the farm clearances (radial, inter-vessel, skirt and guide gaps)'])
    OUT.write_text(json.dumps(res, indent=1, default=float))
    a, b = res['after'], res['before']
    print(f"ingress x{res['factors']['ingress_total']:.3f} (20K x{f20:.3f}, 3K x{f3:.3f}); input {b['input_W']/1e3:.0f} -> {a['input_W']/1e3:.0f} kW; "
          f"LOW reject {b['reject_W']/1e3:.0f} -> {a['reject_W']/1e3:.0f} kW ({100*(a['reject_W']/b['reject_W']-1):.1f} %)")
    for k in ('both_nominal_margin_W', 'one_loop_nominal_margin_W', 'both_recovery_margin_W'):
        print(f"  {k}: {b['cases'][k]/1e3:.0f} -> {a['cases'][k]/1e3:.0f} kW")
    print(f"  one-loop recovery rate {a['cases']['one_loop_recovery']['rate_vs_full_recovery']:.2f} of full; uniform 13 %: one-loop {res['uniform_13pct']['cases']['one_loop_nominal_margin_W']/1e3:.0f} kW")
    print(f"  mass {mass}; volume {vol}")
    print(f"  hold after {json.dumps(a['hold'], default=lambda x: round(x, 2))}")


if __name__ == '__main__':
    main()
