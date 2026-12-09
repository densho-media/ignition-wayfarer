"""WSI-D6 (conditional): He-3 storage property check near the critical point.

No reference He-3 equation of state (Huang-Chen-Arp 2006 / REFPROP class) is available in this container, so the check bounds the
saturated-liquid density between two independent representations and sizes the ullage on the worse one:
  T  tabulated orthobaric liquid density (remaining.HE3, low-temperature literature class, approximate)
  S  critical scaling  rho_l = rho_c + B t^beta + A t,  t = 1 - T/Tc,  beta = 0.36 (3D Ising, He-3 measured ~0.36), Tc 3.3157 K,
     rho_c 41.45 kg/m3, B and A fitted through the tabulated 3.19 K (NBP) and 2.5 K points.
A constant expansion coefficient is NOT used: expansion over a control band is the density ratio at its two ends.
Vapour pressure: ln P = a - b/T through the tabulated 2.0 K and NBP points (sub-atmospheric below 3.19 K).

    python3 work/wayfarer-systems-integration/wsi/he3.py      # -> results/final/he3_eos.json

STUDY / PROTOTYPE. Status after this check: BOUNDED, not EOS-verified (reference EOS check remains OPEN).
"""
import json
import math

from common import R
import remaining as rm

TC, RHOC, BETA = 3.3157, 41.45, 0.36
CP_SAT = 4.5e3          # J/kg/K liquid He-3 near 3 K (order); rises toward Tc, so hold times below are upper-bound-like for the band


def _fit():
    (t1, r1), (t2, r2) = [(1-T/TC, rho) for T, rho, _ in rm.HE3 if T in (3.19, 2.5)]
    a11, a12, b1 = t1**BETA, t1, r1-RHOC
    a21, a22, b2 = t2**BETA, t2, r2-RHOC
    det = a11*a22-a12*a21
    return (b1*a22-a12*b2)/det, (a11*b2-a21*b1)/det


B, A = _fit()


def rho_scaling(T):
    t = max(1-T/TC, 0.0)
    return RHOC+B*t**BETA+A*t


def rho_table(T):
    pts = rm.HE3
    for (t0, r0, _), (t1, r1, _) in zip(pts, pts[1:]):
        if t0 <= T <= t1:
            return r0+(T-t0)/(t1-t0)*(r1-r0)
    raise ValueError(T)


def p_sat_kPa(T):
    (T1, P1), (T2, P2) = (2.0, 16.0), (3.19, 101.3)
    b = math.log(P2/P1)/(1/T1-1/T2); a = math.log(P2)+b/T2
    return math.exp(a-b/T)


def option(T0, band, ullage):
    exp_t = rho_table(T0)/rho_table(T0+band)-1; exp_s = rho_scaling(T0)/rho_scaling(T0+band)-1; worst = max(exp_t, exp_s)
    return dict(T_K=T0, control_band_K=band, ullage=ullage, rho_table=rho_table(T0), rho_scaling=rho_scaling(T0),
                rho_spread_pct=100*(rho_scaling(T0)/rho_table(T0)-1), expansion_table_pct=100*exp_t, expansion_scaling_pct=100*exp_s,
                needed_ullage=worst+0.01, passes=ullage >= worst+0.01, P_kPa=p_sat_kPa(T0), P_top_kPa=p_sat_kPa(T0+band),
                linear_beta_estimate_pct=100*rm.he3_at(T0)['beta_per_K']*band if T0 < 3.19 else None)


def main():
    rows = [option(3.0, 0.30, 0.08), option(3.0, 0.15, 0.08), option(3.0, 0.20, 0.10), option(2.8, 0.30, 0.08), option(2.5, 0.30, 0.08)]
    # inventory, hold time and usable fraction at the adopted point (3.0 K, +0.15 K band, 8 % ullage)
    he3_t = None
    try:
        P = json.loads((R/'final'/'final_point.json').read_text()); he3_t = P['loaded_by_species_t']['helium-3']
    except (FileNotFoundError, KeyError):
        pass
    sel = rows[1]
    out = dict(method=__doc__.split('\n\n')[1], fit=dict(B=B, A=A, beta=BETA, Tc_K=TC, rho_c=RHOC), options=rows, adopted=sel,
               findings=['The +0.3 K allowance of the earlier H1 (8 % ullage, linear beta 0.24 /K) is NOT valid: 3.3 K is 15 mK from the critical point; '
                         f'the non-linear expansion from 3.0 to 3.3 K is {rows[0]["expansion_table_pct"]:.0f} % (table) / {rows[0]["expansion_scaling_pct"]:.0f} % (scaling).',
                         f'With the control band cut to +0.15 K the worst-case expansion is {max(sel["expansion_table_pct"], sel["expansion_scaling_pct"]):.1f} %, so 8 % '
                         'ullage holds (1 % kept for dynamics and the dip tube).',
                         f'The 3.0 K density itself is uncertain by {sel["rho_spread_pct"]:.1f} % between the two representations; 61.6 kg/m3 (the lower) is kept for the '
                         'vessel volume, which is conservative.',
                         f'Vapour pressure {sel["P_kPa"]:.0f}-{sel["P_top_kPa"]:.0f} kPa in the band: below one atmosphere, so feed needs a cold pump or a He-3 '
                         'gas pressurant (no He-4), as before; vessel design pressure is set by the warm-up case, not the band.'],
               hold='Halving the band halves the one-head-lost hold time of the earlier H1 (about 1 year -> about 6 months, bulk); stratification '
                    'shortens it further unless the destratification pumps run (pump heat is inside the 3 K stage budget, PROTOTYPE).',
               status='BOUNDED (two independent representations); verification against a reference He-3 EOS remains OPEN (WSI-P09).',
               he3_loaded_t=he3_t)
    (R/'final').mkdir(exist_ok=True)
    (R/'final'/'he3_eos.json').write_text(json.dumps(out, indent=1, default=float))
    for r in rows:
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    print('fit B, A', round(B, 2), round(A, 2))


if __name__ == '__main__':
    main()
