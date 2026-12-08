"""WSI-P21b (owner brief 2026-12-03 section 9): bounded check of the aft HOT sheet S0 credit (1.61 GW reactive reserve at /1.2).

    python3 work/wayfarer-systems-integration/wsi/p21b.py      # -> results/wsi11/p21b.json

Questions: is the 1.61 GW available once the sheet's view of the drive bay, the plume, the other blades and the loop hydraulics are counted?
Bounded 2-D / reciprocity estimates, STUDY / PROTOTYPE:
- Drive-bay blockage: each S0 face is a radial plane next to the drive bay (a coaxial cylinder of radius A_BAY over the same x span). For a
  point at radius r on a radial plane, a coaxial cylinder of radius a fills the directions from grazing to asin(a/r) off the plane on each
  face, a 2-D view factor (1 - cos(asin(a/r)))/2 per face. The blocked view does not reject to space; the bay returns (T_bay/T_sheet)^4 of it.
- Plume: the blades are planes through the ship axis, so a thin on-axis plume sees them edge-on. A plume of radius A_PLUME aft of the sheet
  sees the sheets at most through the same 2-D factor, halved for the aft offset (upper bound); intercepted = P_rad x A_sheet F_sheet,plume / A_plume.
- Blade-to-blade: all three blades are at the same temperature: their mutual view is in the per-metre rejection already (common to S0-S6).
- Hydraulics: S0 is a parallel section next to the pumps (ISSA H6a network: 2,765 kg/s per blade, T_in 1,990 K, T_out 1,690 K); the reserve
  heat at fixed flow raises the loop temperature rise.
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CFG = json.loads((ROOT/'data/architecture/wsi_1_0.json').read_text())
H6 = json.loads((ROOT/'work/ship-systems-architecture/results/i3d_h6a.json').read_text())
P21 = json.loads((ROOT/'work/wayfarer-systems-integration/results/hardening/p21_aft_section.json').read_text())
OUT = ROOT/'work/wayfarer-systems-integration/results/wsi11'
A_BAY = 6.5            # drive-bay envelope radius (body radius; upper bound for the cluster's outer surfaces)
A_PLUME = 3.0          # plume radius near the nozzle exits (bound)
L_PLUME = 100.0        # emitting plume length (bound)
CP_LI = 4170.0
T_SHEET = 1800.0
T_BAY = dict(coast=300.0, burn=1000.0)      # bay surface temperatures seen by the sheet (cryostat covers; hot shield bound)
F_LI_LIMIT = 2050.0    # PROTOTYPE upper loop temperature for the Li / refractory hot side (ISSA wall check: below its limit at 1,990 K)


def f_face(a, r0, r1, n=2000):
    """Area-mean 2-D view factor from one face of a radial strip r0..r1 to a coaxial cylinder of radius a."""
    s = 0.0
    for i in range(n):
        r = r0+(r1-r0)*(i+.5)/n
        s += (1-math.sqrt(max(0.0, 1-(a/r)**2)))/2 if r > a else .5
    return s/n


def main():
    net = H6['network']; mdot = net['mdot']; dT = net['T_in']-net['T_out']; blades = 3
    width = H6['geometry']['blade_width_m']; r0 = H6['geometry']['r_trunk_axis']+H6['geometry']['hull_clear_m']; r1 = r0+width
    L = P21['length_m']; A_sheet = L*width*2*blades                          # both faces, three blades
    cap = P21['capacity_W']; credit = P21['reserve_credit_W']
    F_bay = f_face(A_BAY, r0, r1)
    blk = {k: cap*F_bay*(1-(T/T_SHEET)**4) for k, T in T_BAY.items()}
    F_pl = f_face(A_PLUME, r0, r1)*0.5
    A_pl = 2*math.pi*A_PLUME*L_PLUME
    frac_intercept = A_sheet*F_pl/A_pl if A_pl > 0 else 0.0
    thrust = CFG['owner_decisions']['Q2_propulsion']['thrust_N']; ve = 19201172.08; P_jet = thrust*ve/2
    plume_per_ppm = P_jet*1e-6*min(frac_intercept, 1.0)
    # how much plume radiation (ppm of jet power) eats the remaining credit
    credit_after_bay = cap*(1-F_bay*(1-(T_BAY['burn']/T_SHEET)**4))/1.2
    ppm_to_zero = credit_after_bay/plume_per_ppm if plume_per_ppm > 0 else math.inf
    dT_res = credit/(blades*mdot*CP_LI)
    res = dict(status='STUDY / PROTOTYPE (WSI-1.1 CP2, WSI-P21b bounded)',
               sheet=dict(x=P21['aft_sheet_x'], r=[r0, r1], area_m2=A_sheet, capacity_W=cap, credit_W=credit),
               drive_bay=dict(a_m=A_BAY, view_factor_per_face=F_bay, blocked_W=blk,
                              credit_after_W={k: (cap-v)/1.2 for k, v in blk.items()}),
               plume=dict(a_m=A_PLUME, length_m=L_PLUME, view_factor_bound=F_pl, fraction_of_plume_emission_on_sheets=frac_intercept,
                          jet_power_W=P_jet, load_per_ppm_W=plume_per_ppm, ppm_that_cancels_credit=ppm_to_zero,
                          reconciliation=dict(sheet_area_m2=A_sheet, plume_area_m2=A_pl, area_ratio=A_sheet/A_pl,
                                              view_factor_sheet_to_plume=F_pl, fraction_plume_to_sheet=frac_intercept,
                                              naive_W_per_ppm=P_jet*1e-6*F_pl,
                                              note=('Owner 2026-12-04: 209.3 TW x 0.0045 gives 0.94 MW/ppm. The 0.0045 is the view factor FROM a sheet face TO the plume. '
                                                    'The share of plume emission that lands on the sheets is the reverse factor, by reciprocity '
                                                    'F_plume->sheets = A_sheets F_sheet->plume / A_plume = 3,962 x 0.00447 / 1,885 = 0.94 %, which is 2.10 x the sheet-side factor '
                                                    '(the six sheet faces are larger than the 3 m x 100 m plume surface). So 2.0 MW/ppm is the consistent value; no extra '
                                                    'surface or absorption factor enters (absorptivity 1, grey, bounding). It stays an upper bound: the 2-D factor ignores '
                                                    'that the plume starts aft of the nozzles, about 70 m behind the aft end of S0, so the real share is far lower.')),
                          note='Vertex 1.5: the drive must keep photons below 0.59 % of yield; the plume photon share of the current Track F drive is '
                               'OPEN. The sheet credit survives a plume radiating up to the ppm above; beyond it S0 becomes a heat sink.'),
               blades='mutual view of the three blades is inside the per-metre rejection (common to all sections); no S0-specific term',
               hydraulics=dict(mdot_per_blade_kg_s=mdot, loop_dT_K=dT, reserve_dT_K=dT_res, T_in_with_reserve_K=net['T_in']+dT_res,
                               limit_K=F_LI_LIMIT, ok=net['T_in']+dT_res <= F_LI_LIMIT,
                               note='S0 is in parallel next to the pumps: it lowers the network resistance; a balancing orifice keeps its 1/7 flow share. '
                                    'Pumps, trunk and accumulator unchanged.'),
               obstruction='the H6a column does not run over S0 (P21); the aft manifold ring and the S0 valves shade < 0.5 % of the sheet (not credited)',
               answer=None)
    ok_h = res['hydraulics']['ok']
    res['answer'] = (f"Coast: {res['drive_bay']['credit_after_W']['coast']/1e9:.2f} GW of the 1.61 GW is available (bay blockage {F_bay:.1%} per face). "
                     f"Burn: {res['drive_bay']['credit_after_W']['burn']/1e9:.2f} GW before plume radiation; the plume takes {plume_per_ppm/1e6:.1f} MW per ppm "
                     f"of jet power radiated, so the credit holds while the plume radiates below about {ppm_to_zero:.0f} ppm. Hydraulics: the reserve at fixed flow "
                     f"raises T_in by {dT_res:.0f} K to {net['T_in']+dT_res:.0f} K ({'inside' if ok_h else 'above'} the {F_LI_LIMIT:.0f} K PROTOTYPE limit).")
    OUT.mkdir(parents=True, exist_ok=True); (OUT/'p21b.json').write_text(json.dumps(res, indent=1, default=float))
    print(res['answer'])


if __name__ == '__main__':
    main()
