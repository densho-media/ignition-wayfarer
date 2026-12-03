"""WSI-1.1 spine thermal owner (owner brief 2026-12-03 section 8): temperature distribution of the Momentum Spine, radiative and conductive
exchange, cold soak, machinery heat, insulation, active control, expansion against the cage and the combined tie displacement.

    python3 work/wayfarer-systems-integration/wsi/spine_thermal.py      # -> results/wsi11/spine_thermal.json

Bounded first-order model (STUDY / PROTOTYPE): the spine (Al 6061 tube r 0.95 m, t 38.5 mm, WSI X -87.25..118.5) in 1-D axial cells; each cell
radiates through its MLI to the casing interior; the casing (r 6.0-6.5 m, outer emissivity 0.85) radiates to space and, near the Sun, absorbs
sunlight on its projected area; along the spine, conduction in the wall; local heat from the services and machinery that touch it. The
200-340 K band of the R9 package was an initial estimate; this replaces it with a controlled band and an uncontrolled cold-soak time.
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT/'work/wayfarer-systems-integration/results/wsi11'
SIG = 5.670374e-8
R_S, T_S = 0.95, 0.038545                   # spine tube (wsi_1_0_structure.json, group spine)
X0, X1, DATUM = -87.25, 118.5, 93.6         # WSI frame; the axial datum cone at 93.6
K_AL, RHO_AL, CP_AL, ALPHA_AL = 167.0, 2700.0, 900.0, 23.6e-6
ALPHA_CAGE = -0.5e-6                         # CFRP-HM rails set the cage length
R_C = 6.25                                    # casing mid radius
EPS_CASE_OUT, ALPHA_CASE_SOLAR = 0.85, 0.30
EPS_MLI = 0.03                                # effective emittance of 20-layer MLI with seams and tie penetrations (1.5-3x ideal)
MLI_KG_M2 = 0.45
T_INT = 293.0                                 # integration temperature (ties set at 293 K)
STROKE = 0.60                                 # tie slide stroke, m (aft end)
FE_TIE_MM = dict(departure_aft=58.0, empty_aft=43.0, x81=(17.0, 28.0))     # PSA byp4 FE, intact thrust
CONTROL = (278.0, 330.0)                      # controlled band, K: heated to 278 K; the upper edge is the machinery district's own peak (no cooling)
LOW_LOOP_K = 320.0


def cells(n=82):
    dx = (X1-X0)/n
    return [X0+dx*(i+.5) for i in range(n)], dx


def sources(x):
    """Local heat into the spine wall (W per m of spine): conduction through ties and service mounts. First-order: the services bus and L2
    machinery district (X -92..-79.7) put 150 W/m into the aft spine through their mounts; the hub services and ECLSS rack (X 85..109) 60 W/m;
    the cryogenic farm deck (X > 109.25) pulls 40 W/m out through the deck nodes."""
    if -92.0 <= x <= -79.7:
        return 150.0
    if 85.0 <= x <= 109.25:
        return 60.0
    if x > 109.25:
        return -40.0
    return 0.0


def casing_T(env, q_in_per_m):
    """Casing interior temperature: the casing radiates from its outer face to space and takes q_in from the spine (per m of length);
    near the Sun it also absorbs on its projected area (2 R_C per m)."""
    A_out = 2*math.pi*R_C
    solar = dict(deep=0.0, sun_1au=1361.0, sun_04au=8506.0)[env]*ALPHA_CASE_SOLAR*2*R_C
    return ((q_in_per_m+solar)/(EPS_CASE_OUT*SIG*A_out)+3.0**4)**0.25


def steady(env, mli=True, heater=None):
    """Steady spine temperature per cell (W/m balance, iterated with the casing). heater: K set point of a thermostatic heater (adds only
    heat). Returns per-cell T, heater power and casing T."""
    xs, dx = cells(); eps = EPS_MLI if mli else 0.85
    A = 2*math.pi*R_S                                  # per m
    Ts = [T_INT]*len(xs); Tc = 150.0
    for _ in range(400):
        q_rad_total = 0.0; Tn = []; Pheat = 0.0
        for i, x in enumerate(xs):
            q_src = sources(x)
            # conduction from neighbours (wall section)
            k_ax = K_AL*2*math.pi*R_S*T_S/dx**2
            nb = [Ts[j] for j in (i-1, i+1) if 0 <= j < len(xs)]
            # solve: q_src + k_ax*sum(nb - T) = eps*SIG*A*(T^4 - Tc^4)  (Newton, one step from previous)
            T = Ts[i]
            for _n in range(6):
                f = q_src+k_ax*sum(t-T for t in nb)-eps*SIG*A*(T**4-Tc**4)
                df = -k_ax*len(nb)-4*eps*SIG*A*T**3
                T -= f/df
            if heater and T < heater:
                Pheat += eps*SIG*A*(heater**4-Tc**4)-q_src-k_ax*sum(t-heater for t in nb); T = heater
            Tn.append(T); q_rad_total += eps*SIG*A*(T**4-Tc**4)
        Ts = Tn
        Tc_new = casing_T(env, max(q_rad_total*dx, 0.0)/(X1-X0))
        if abs(Tc_new-Tc) < 1e-3:
            Tc = Tc_new; break
        Tc = 0.5*Tc+0.5*Tc_new
    return dict(T=Ts, heater_W=Pheat*dx, casing_K=Tc)


def travel(Ts):
    """Spine point displacement relative to the cage (m, +X forward) at each cell: integral of (alpha_spine dT - alpha_cage dT_cage) from the
    datum; the cage's own term is negligible with CFRP-HM (alpha -0.5 ppm/K)."""
    xs, dx = cells(); out = []
    for x in xs:
        lo, hi = sorted((x, DATUM)); sgn = 1.0 if x > DATUM else -1.0
        s = sum((ALPHA_AL-ALPHA_CAGE)*(T-T_INT)*dx for xx, T in zip(xs, Ts) if lo <= xx <= hi)
        out.append(sgn*s)
    return out


def cold_soak_days(T_from, T_to, env='deep'):
    """Days for the uncontrolled spine (MLI, no heater) to fall from T_from to T_to (lumped, casing at its own deep-space balance)."""
    m = 2*math.pi*R_S*T_S*RHO_AL*(X1-X0); C = m*CP_AL; A = 2*math.pi*R_S*(X1-X0); t = 0.0; T = T_from; dt = 600.0
    while T > T_to and t < 400*86400:
        Tc = casing_T(env, EPS_MLI*SIG*A*(T**4)/(X1-X0))
        q = EPS_MLI*SIG*A*(T**4-Tc**4)-sum(sources(x) for x in [X0+i*(X1-X0)/200 for i in range(200)])*(X1-X0)/200
        T -= q*dt/C; t += dt
    return (t/86400 if T <= T_to else None), m


def main():
    xs, dx = cells()
    runs = {}
    for env in ('deep', 'sun_1au'):          # departure from the Earth-Moon system; no perihelion passage in the mission
        for label, mli, heat in (('bare', False, None), ('mli', True, None), ('mli+control', True, CONTROL[0])):
            r = steady(env, mli, heat); tr = travel(r['T'])
            runs[f'{env}/{label}'] = dict(T_min=min(r['T']), T_max=max(r['T']), casing_K=r['casing_K'], heater_W=r['heater_W'],
                                          aft_travel_mm=tr[0]*1e3, fwd_travel_mm=tr[-1]*1e3)
    days, m = cold_soak_days(CONTROL[0], 200.0); days150, _ = cold_soak_days(CONTROL[0], 150.0)
    A = 2*math.pi*R_S*(X1-X0)
    band = [(ALPHA_AL-ALPHA_CAGE)*(T-T_INT)*(DATUM-X0)*1e3 for T in CONTROL]
    per_K = (ALPHA_AL-ALPHA_CAGE)*(DATUM-X0)*1e3
    combined = dict(controlled_thermal_mm=[min(band), max(band)], fe_tie_mm=FE_TIE_MM['departure_aft'], tolerance_mm=25.0,
                    worst_mm=max(abs(b) for b in band)+FE_TIE_MM['departure_aft']+25.0, stroke_mm=STROKE*1e3)
    combined['margin_mm'] = combined['stroke_mm']-combined['worst_mm']
    heater = max(v['heater_W'] for k, v in runs.items() if k.endswith('mli+control'))
    res = dict(
        status='STUDY / PROTOTYPE (WSI-1.1 CP2): bounded 1-D model; replaces the 200-340 K estimate of the R9 package',
        spine=dict(r_m=R_S, t_m=T_S, x=[X0, X1], mass_t=m/1e3, area_m2=A, per_K_aft_mm=per_K),
        runs=runs,
        control=dict(band_K=CONTROL, method='MLI (20 layers, effective 0.03) over the spine shell; LOW-loop return (320 K) in trace lines on the spine as the '
                     'heat source, thermostatic valves per 10 m zone; electric trace heaters on the survival bus as the backup',
                     power_W=heater, from_LOW_loop='the heat is LOW-loop waste heat: no electrical load in normal operation; the LOW radiators reject that much less',
                     backup_electric_W=heater, mass_t=dict(MLI=A*MLI_KG_M2/1e3, trace_lines_valves=0.9, heaters_sensors=0.25)),
        cold_soak=dict(from_K=CONTROL[0], days_to_200K=days, days_to_150K=days150, note_150K='None: the lumped spine settles above 150 K (local cells reach ~104 K at the cold forward end)',
                       note='uncontrolled (MLI only, no heat): the spine falls below the 200 K edge of the stroke in about %.0f days; restoring control has that long' % days),
        travel=dict(datum_x=DATUM, rule='ties slide; the datum cone fixes the spine; travel = (alpha_spine - alpha_cage) dT x distance from the datum',
                    reconciliation='4.36 mm/K (R9 package) = (23.6 + 0.5) ppm/K x 180.85 m; PSA FE tie travel 58 mm (departure) / 43 mm (empty) is the '
                                   'mechanical part (cage shortening under thrust at the tie stations), not thermal; the 415 mm of the R9 package section 3 was '
                                   'the cage axial-span deflection, not the tie-relative travel, and is superseded by the PSA tie values'),
        combined=combined,
        r9_stops=dict(note='with the spine held in the controlled band the R9-A crush-stop gap can be the combined envelope (about %.0f mm at the aft end) '
                           'instead of the full +-0.6 m stroke, which lowers the engagement speed after a cut; PSA to confirm' % combined['worst_mm']),
        compliant_ties='the existing sliding ties (axial friction about 1 N/m, PSA) are the compliant ties: no axial restraint except the datum cone',
        mass_t_total=A*MLI_KG_M2/1e3+0.9+0.25,
        open=['local machinery heat into the aft spine is first-order (150 W/m); ISSA district loads would refine it',
              'drive-bay view onto the aft spine during a burn (WSI-P21b) is not in the deep/sun cases; the controlled band holds only while the trace '
              'lines can absorb it (LOW loop capacity)', 'MLI penetrations at 144 ties and the service mounts'])
    OUT.mkdir(parents=True, exist_ok=True); (OUT/'spine_thermal.json').write_text(json.dumps(res, indent=1, default=float))
    for k, v in runs.items():
        print(f"{k:22s} T {v['T_min']:6.1f}-{v['T_max']:6.1f} K casing {v['casing_K']:6.1f} K heater {v['heater_W']/1e3:6.2f} kW aft {v['aft_travel_mm']:+7.0f} mm")
    print(f"control {CONTROL} K: heater {heater/1e3:.1f} kW, combined worst {combined['worst_mm']:.0f} mm of {combined['stroke_mm']:.0f}; cold soak to 200 K {days:.0f} d, "
          f"150 K {days150} d; mass {res['mass_t_total']:.2f} t")


if __name__ == '__main__':
    main()
