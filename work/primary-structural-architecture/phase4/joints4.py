"""PSA Phase IV.2: explicit primary-fitting representation (owner 2026-12-03). Replaces the Phase II/III generic fitting estimate
(an.joints: transfer volume x 1.6) with a geometry-derived mass for every primary node, for two concepts:

  SINGLE  one Ti-6Al-4V node body with one clevis lug per member end, sized for the ultimate member force;
  SPLIT   the fail-safe split fitting: two independent half-lugs on separate planes per member end and a two-piece node body. Intact,
          each half carries half the ultimate load; with one half lost, the other must carry LIMIT load at its ultimate strength
          (fail-safe residual-strength rule, PROTOTYPE after the FAR/CS 25.571 practice). Each half is sized for max(Pu/2, Pu/LF).

Lug (per member end, per half): pin in double shear, lug net tension, bearing, shear-out (Bruhn/Melcher closed form, Kt 0.9 net
section, e = 1.5 D, W = 2.6 D), minimum-mass (D, t) over a grid. Member-end sleeve: CFRP-HM tubes: a Ti sleeve bonded + bolted
(overlap from adhesive shear 12 MPa design, shear-lag check of the CFRP/Ti CTE mismatch for the +60 K soak); metal tubes: a welded
or bolted Ti/Al end of 2 r + 0.1 m. Node body: 0.5 x the lugs it carries (PROTOTYPE ratio; the four critical nodes get a local
check below). Detailed nodes: the four classes the owner named (spine/deck junction, farm guide, nozzle pickup, collar).

  python3 joints4.py   (WSI-1.0 reference, snapshot 90b3dfd)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
P3 = H.parent / 'phase3'
sys.path.insert(0, str(P3)); sys.path.insert(0, str(H.parent / 'phase2'))
import analysis as an  # noqa: E402
import analysis3 as a3  # noqa: E402
import case3 as cs3  # noqa: E402
import failsafe3 as fs  # noqa: E402
import model as mdl  # noqa: E402

OUT = H.parent / 'results' / 'p4_joints'; OUT.mkdir(parents=True, exist_ok=True)
CLOSURE = H.parent / 'results' / 'p3_closure' / 'WSI10K_it0@e7871cd.json'
# optional argv[1]: any closure carrying its own WSI body snapshot (Phase IV+ closures); rebuilt from that snapshot
if len(sys.argv) > 1 and sys.argv[1].endswith('.json'):
    CLOSURE = Path(sys.argv[1]).resolve()
SNAP, SNAP_REF = 'work/wayfarer-systems-integration/results/final/psa_input_WSI-1.0.json', '90b3dfd'
LF = an.LF_ULT if hasattr(an, 'LF_ULT') else 1.4
TI = mdl.mat('TI64'); FTU, FSU, FBRU, RHO = TI['Ft'], 0.6*TI['Ft'], 1.5*TI['Ft'], 4430.0
TAU_ADH = 12e6          # bonded sleeve design shear (PROTO, epoxy/cyanate film, room T, with knockdown)
G_ADH, T_ADH = 1.0e9, 0.25e-3
PRIMARY = ('rail', 'spine', 'keel', 'deck', 'frame', 'modframe', 'ring', 'collar', 'guide', 'tie', 'trans', 'cone', 'hubcone', 'diag', 'pickup')


def lug(P):
    """Minimum-mass clevis lug + pin for axial ultimate load P (N). Returns D, t, W, mass (kg) of the lug pair (two clevis plates
    + tang) and the governing mode."""
    best = None
    for D in np.geomspace(0.008, 0.40, 60):
        if 2*math.pi*D*D/4*FSU < P:          # pin double shear
            continue
        W, e = 2.6*D, 1.5*D
        t = max(P/(0.9*(W-D)*FTU), P/(D*FBRU), P/(2*(e-D/2)*FSU), 0.004)
        m = RHO*t*(W*(e+W) + W*2.0*D)*2.0 + RHO*math.pi*D*D/4*(2.2*t)   # tang t + two clevis plates t/2 each, + pin
        gov = max((('net tension', P/(0.9*(W-D)*FTU)), ('bearing', P/(D*FBRU)), ('shear-out', P/(2*(e-D/2)*FSU))), key=lambda q: q[1])[0]
        if best is None or m < best[3]:
            best = (D, t, W, m, gov)
    return best


F_BOLT = 1.1e9           # A286 / Ti fastener ultimate tension (MMPDS class)


def flange(Pt, Pc, r):
    """Bolted circular flange pair at a tube end (the usual joint for large tubes): compression passes in bearing across the flange
    faces, tension and bending tension through a bolt circle. Bolt d 10-36 mm, pitch >= 4 d, rings 5 d wide x 1.2 d thick (two
    rings), bearing face sized for Pc at Fbru. Returns mass (kg) or None if the circle cannot hold enough bolts."""
    best = None; C = 2*math.pi*r
    for d in (0.010, 0.012, 0.016, 0.020, 0.024, 0.030, 0.036):
        Ab = math.pi*d*d/4*0.78; n = max(8, math.ceil(Pt/(Ab*F_BOLT)))
        if n*4*d > C:
            continue
        w = max(5*d, Pc/(C*FBRU)); tf = 1.2*d
        m = 2*RHO*C*w*tf + n*7850*Ab*(2*tf+2*d)
        if best is None or m < best[0]:
            best = (m, d, n)
    return best


def sleeve(P, r, t_tube, mat):
    if mat == 'CFRPHM':
        L = P/(2*math.pi*r*TAU_ADH); ts = max(P/(2*math.pi*r*FTU), 0.003)
        # shear-lag peak adhesive stress from the CTE mismatch (Ti 8.6e-6, CFRP -0.5e-6), +60 K soak, Volkersen form
        E1t1 = 114e9*ts; E2t2 = 260e9*t_tube; lam = math.sqrt(G_ADH/T_ADH*(1/E1t1+1/E2t2))
        tau_th = G_ADH*(9.1e-6*60)/(T_ADH*lam)
        return dict(L=L+0.1, m=RHO*2*math.pi*r*ts*(L+0.1), tau_thermal_MPa=tau_th/1e6, ts=ts)
    L = 2*r+0.1; ts = max(P/(2*math.pi*r*FTU), 0.003)
    return dict(L=L, m=RHO*2*math.pi*r*ts*L*0.5, tau_thermal_MPa=0.0, ts=ts)


def main():
    d, b, hs, bkw = (cs3.load_case(CLOSURE, None, SNAP, SNAP_REF, dict(deck_shift=0.65, mru_lanes=True)) if CLOSURE.name.startswith('WSI10K') else cs3.load_case(CLOSURE, None, None, None, {}, n=3))
    st = cs3.provenance(d, hs, None, SNAP_REF if CLOSURE.name.startswith('WSI10K') else None, bkw)
    b.attach(hs[0]['cfg']['bodies']); cs = an.cases(b, hs); env = a3.envelope3(b, cs)
    gen_t, gen_per = an.joints(b, env)
    ends = {}
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if e['kind'] == 'spring' or md['fam'] not in PRIMARY or md['group'] not in b.sec:
            continue
        s = b.sec[md['group']]; Mr = env['M'][i]/max(s['r'], 0.03)*2      # bending as extreme-fibre line load x circumference
        F = max(env['Nc'][i], env['Nt'][i]) + env['M'][i]/max(s['r'], 0.03)
        for n in (e['a'], e['b']):
            ends.setdefault(n, []).append(dict(el=i, fam=md['fam'], group=md['group'], Pu=LF*F, Pt=LF*(env['Nt'][i]+Mr), Pc=LF*(env['Nc'][i]+Mr),
                                                r=s['r'], t=s['t'], mat=s['mat']))
    rows = {}; tot = dict(single=0.0, split=0.0, sleeves=0.0); worst_tau = (0.0, None); kind_n = {}
    for n, lst in ends.items():
        if len(lst) < 2:
            continue
        single = split = sl = 0.0
        for q in lst:
            if q['Pu'] <= 0:
                continue
            l1 = lug(q['Pu']); l2 = lug(max(q['Pu']/2, q['Pu']/LF)); fl = flange(q['Pt'], q['Pc'], q['r'])
            fl2 = flange(max(q['Pt']/2, q['Pt']/LF), max(q['Pc']/2, q['Pc']/LF), q['r'])   # split: two independent bolt groups/half-rings
            sv = sleeve(q['Pu'], q['r'], q['t'], q['mat'])
            single += min(l1[3], fl[0] if fl else 9e9); split += min(2*l2[3], 2*fl2[0] if fl2 else 9e9); sl += sv['m']
            kind_n[('flange' if fl and fl[0] < l1[3] else 'lug')] = kind_n.get(('flange' if fl and fl[0] < l1[3] else 'lug'), 0)+1
            if sv['tau_thermal_MPa'] > worst_tau[0]:
                worst_tau = (sv['tau_thermal_MPa'], q['group'])
        single *= 1.5; split *= 1.5           # node body 0.5 x lugs
        rows[n] = dict(x=float(b.m.X[n][0]), single_kg=single, split_kg=split, sleeves_kg=sl, generic_kg=gen_per.get(n, 0.0), members=len(lst))
        tot['single'] += single; tot['split'] += split; tot['sleeves'] += sl
    # detailed critical nodes: top node per family class by summed ultimate member force
    F = fs.joint_rank(b, hs); crit = {}
    for n, lst in F.items():
        fams = {f for _, f in lst}
        key = 'spine/deck' if ('deck' in fams and 'spine' in fams) else 'guide' if 'guide' in fams else 'pickup' if 'pickup' in fams else \
            'collar' if 'collar' in fams else None
        if key:
            sF = sum(f for f, _ in lst)
            if key not in crit or sF > crit[key][0]:
                crit[key] = (sF, n)
    detail = {}
    for key, (sF, n) in crit.items():
        lst = ends.get(n, [])
        detail[key] = dict(node=int(n), x=float(b.m.X[n][0]), sum_Pu_MN=sum(q['Pu'] for q in lst)/1e6,
                           ends=[dict(fam=q['fam'], group=q['group'], mat=q['mat'], Pu_MN=q['Pu']/1e6, single=dict(zip(('D_m', 't_m', 'W_m', 'kg', 'governs'), lug(q['Pu']))), flange=dict(zip(('kg', 'bolt_d_m', 'bolts'), flange(q['Pt'], q['Pc'], q['r']) or (None, None, None))),
                                      half=dict(zip(('D_m', 't_m', 'W_m', 'kg', 'governs'), lug(max(q['Pu']/2, q['Pu']/LF)))),
                                      sleeve=sleeve(q['Pu'], q['r'], q['t'], q['mat'])) for q in lst if q['Pu'] > 0],
                           single_kg=rows.get(n, {}).get('single_kg'), split_kg=rows.get(n, {}).get('split_kg'), generic_kg=gen_per.get(n))
    out = dict(provenance=dict(st, closure=CLOSURE.name), LF_ult=LF, Ti=dict(Ftu=FTU, Fsu=FSU, Fbru=FBRU),
               totals_t=dict(generic=gen_t/1e3, single=tot['single']/1e3, split=tot['split']/1e3, sleeves=tot['sleeves']/1e3,
                             split_plus_sleeves=(tot['split']+tot['sleeves'])/1e3, single_plus_sleeves=(tot['single']+tot['sleeves'])/1e3),
               worst_cte_adhesive_shear=dict(MPa=worst_tau[0], group=worst_tau[1], note='+60 K soak, Volkersen peak; allowable ~20-30 MPa (film adhesive) before fatigue knockdown'),
               joint_kinds=kind_n, detail=detail, nodes={str(k): v for k, v in rows.items()})
    f = OUT/f"{d['tag']}@{st['wsi_sha'][:7]}.json"; f.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out['totals_t'], indent=1)); print(kind_n); print(out['worst_cte_adhesive_shear'])
    for k, v in detail.items():
        print(k, v['node'], round(v['x'], 1), 'sum Pu', round(v['sum_Pu_MN'], 1), 'MN  single', round(v['single_kg'] or 0), 'split', round(v['split_kg'] or 0), 'generic', round(v['generic_kg'] or 0))
    print('wrote', f)


if __name__ == '__main__':
    main()
