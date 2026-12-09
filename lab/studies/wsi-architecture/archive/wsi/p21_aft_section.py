"""WSI-P21 (hardening brief 2026-12-03 section 4): connect the aft 21.65 m HOT sheet to H6a as section S0, or declare it inactive.

The canon HOT blade runs from the blade aft edge (WSI x -133.25) to the HOT front; ISSA's H6a headers start at -111.6 (ISSA Phase V/VI hot
length 162 m - L2), so the aft sheet had panels and fins but no coolant: no functional thermal connection, no credit (owner Q1 rule).

Design (this script is the one place the numbers come from; results -> data/architecture/wsi_1_0.json radiators.h6a.aft_section):
- The H6a column ends at the aft manifold (drive HX interface ring, EM pumps, accumulator), which the production promotion placed 1.2 m
  forward of the Vertex cluster bay, at the forward end of the aft sheet. Section S0 is fed from the manifold's trunk ends: one branch per
  trunk pair (pair A to the -z root header, pair B through the root band to the +z header), the same as S1-S6.
- S0 uses the S1 hardware set (four isolation valves, four bellows, cross-feed, inspection port), placed for an aft-flowing section:
  forward valves just aft of the HX ring, aft valves at the blade aft edge. The production blade-root coolant trunks are the section
  headers (as for S1-S6). The HOT fin manifolds continue aft on the 1.47 m grid.
- Expansion: S0 is anchored at its forward end (manifold, H6a anchor frame); the header grows aft ~10 mm/m x 21.65 m = 0.22 m to the aft
  bellows, which slide on the blade root. The trunk column is unchanged.
- Hydraulics: the loop flow is set by the drive heat (10.45 GW x 1.2), not by the area; S0 takes a share of the same flow next to the
  pumps (shortest path), so trunk and pump sizes are unchanged. Section head falls (seven sections share the flow).
- Credit: the sheet's per-metre rejection (89.12 MW/m at 1,800 K), no trunk-column shading (the column does not run over S0), taken at
  the ISSA 20 % rejection margin (capacity / 1.2) for the reserve. Conditional: the aft sheet's view of the drive bay and the Vertex cluster
  (radiative load from hot drive surfaces) is not assessed (WSI-P21b, OPEN), so the credit is a working result, like the rest of HOT.
- Mass: per blade the S1 hardware set (FT-01 valves 4 x 1.315 t, bellows, cross-feed, port) plus 14 fin manifolds (RAD-HOT-MAN share)
  plus the Li inventory of the added header and manifold length (ISSA H6a inventory per metre of section, ESTIMATE).

    python3 work/wayfarer-systems-integration/wsi/p21_aft_section.py      # -> results/hardening/p21_aft_section.json
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CFG = json.loads((ROOT/'data/architecture/wsi_1_0.json').read_text())
ASM = json.loads((ROOT/'data/architecture/wsi_1_0_assemblies.json').read_text())
H6 = json.loads((ROOT/'work/ship-systems-architecture/results/i3d_h6a.json').read_text())
OUT = ROOT/'work/wayfarer-systems-integration/results/hardening/p21_aft_section.json'
MARGIN = 1.2                                   # ISSA Phase I rejection margin


def main():
    lay = CFG['radiators']['layout']; hr = CFG['radiators']['hot_reserve']
    x_aft, x_hdr0 = lay['hot_x'][0], -111.6                           # WSI frame
    L = x_hdr0-x_aft; per_m = hr['per_m_hot_W']; pitch = lay['manifold_pitch_m']
    n_add = int((L-0.5)/pitch); x_man0 = x_hdr0-n_add*pitch            # first fin manifold >= 0.5 m inside the aft edge
    cap = L*per_m; credit = cap/MARGIN
    s1 = [p for p in ASM['parts'] if p['name'].startswith('H6A_30_S1_')]
    hw_t = sum(p['props']['mass_t'] for p in s1)
    man_each = CFG['provenance'].get('hardening', {}).get('base', {}).get('equipment.RAD-HOT-MAN-30.mass_t') or next(e for e in CFG['equipment'] if e['id'] == 'RAD-HOT-MAN-30')['mass_t']
    man_each /= 104
    sect_len = (lay['hot_x'][1]-0.0-x_hdr0)                            # active span the ISSA inventory is spread over (WSI frame)
    li_t = H6['network']['inventory_kg']/1e3/3*L/sect_len               # per blade, inventory per metre of active span (ESTIMATE, upper)
    per_blade = dict(hardware_t=hw_t, manifolds=n_add, manifolds_t=n_add*man_each, li_inventory_t=li_t)
    total = 3*(hw_t+n_add*man_each+li_t)
    # S0 hardware stations (WSI frame): forward valves 2.0 m aft of the HX interface ring, aft valves 0.3 m inside the aft edge
    hx = ASM['h6a_aft_x']; prod_station_wsi = -139.26725+26.21725      # the production aft manifold station mapped back (architecture_parts.h6a_aft_station)
    st = dict(branch_x=prod_station_wsi+0.27, fwd_valve_x=prod_station_wsi-2.10, aft_valve_x=x_aft+0.33, inspection_x=(prod_station_wsi-2.1+x_aft)/2)
    s1x = {p['name'].split('_S1_')[1]: p['matrix'][3] for p in s1}
    shifts = {k: (st['aft_valve_x']-v if k.endswith('1') and not k.startswith('Cross') else
                  st['inspection_x']-v if k == 'Inspection' else st['fwd_valve_x']-s1x['ValveA2']) for k, v in s1x.items()}
    res = dict(
        problem='WSI-P21', status='ACTIVE (section S0 connected; credit conditional on WSI-P21b)', frame='WSI (production = WSI + dx)',
        aft_sheet_x=[x_aft, x_hdr0], length_m=L, per_m_hot_W=per_m, capacity_W=cap, margin=MARGIN, reserve_credit_W=credit, trunk_shading_W=0.0,
        stations=st, s1_shift_m=shifts, first_manifold_x=x_man0, manifolds_per_blade_total=104-1+n_add, per_blade=per_blade, mass_total_t=total,
        reserve_after=dict(nominal_W=hr['nominal_after_W']+credit, reactive_W=hr['reactive_after_W']+credit),
        expansion=dict(anchor='S0 forward end (manifold station, H6a anchor frame)', growth_m=0.010*L, bellows='aft pair at the aft valves, slide on the blade root'),
        hydraulics='loop flow set by the drive heat (10.45 GW x 1.2); S0 shares it next to the pumps; trunk, pump and accumulator sizes unchanged',
        open=['WSI-P21b: aft sheet view to the drive bay and Vertex cluster hot surfaces (absorbed load) not assessed',
              'Li inventory per metre is an upper ESTIMATE (ISSA network inventory spread over the active span)'])
    OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ('length_m', 'capacity_W', 'reserve_credit_W', 'mass_total_t', 'reserve_after', 'first_manifold_x', 'manifolds_per_blade_total')}, indent=1))
    print(per_blade, st)


if __name__ == '__main__':
    main()
