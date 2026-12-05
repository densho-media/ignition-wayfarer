"""PSA Phase IV.3: robustness of the passive stability margin of the WSI-1.0 reference (owner 2026-12-03: the minimum margin is only
~6 % in lambda and ~3 % in f1). Each case perturbs ONE thing (plus a combined case) and recomputes the static and follower lambda at
departure and half propellant and f1 at departure:

  E low                      every material at its low modulus (CFRP-HM 230 vs 260 GPa, Al-Li 74 vs 76, Ti 110 vs 114)
  joint compliance 10 %      bolted / bonded joints soften every primary member's effective EA and EI by 10 % (PROTOTYPE)
  joint compliance 20 %
  nose mass +10 %            every body ahead of the deck forward layer +10 % (equipment and Brow mass growth)
  sector propellant +10/-5   the vessels of one sector 10 % fuller, the other two 5 % emptier (asymmetric draining)
  combined                   E low + joint 10 % + nose +10 %

Second-order imperfect response (amplified-first-order, EN 1993 'equivalent geometric imperfection' practice): the critical mode is
imposed as an initial bow e0 = L/1000 and L/3000; its equivalent destabilising load p Kg phi0 is solved with inertia relief and
amplified by 1/(1 - p/lambda) at p = 1 (operating thrust); the bending it adds is put on the strength envelope. This is a geometric
second-order check, not a large-rotation post-buckling path (a corotational solver is the next step, OPEN).

  python3 robust4.py
"""
import copy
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
import closure3 as c3  # noqa: E402
import model as mdl  # noqa: E402

OUT = H.parent / 'results' / 'p4_robust'; OUT.mkdir(parents=True, exist_ok=True)
CLOSURE = H.parent / 'results' / 'p3_closure' / 'WSI10K_it0@e7871cd.json'
# optional argv[1]: any closure carrying its own WSI body snapshot (Phase IV+ closures); rebuilt from that snapshot
if len(sys.argv) > 1 and sys.argv[1].endswith('.json'):
    CLOSURE = Path(sys.argv[1]).resolve()
SNAP, SNAP_REF = 'work/wayfarer-systems-integration/results/final/psa_input_WSI-1.0.json', '90b3dfd'
PRIM = ('rail', 'spine', 'keel', 'deck', 'frame', 'modframe', 'ring', 'collar', 'guide', 'tie', 'trans', 'cone', 'hubcone', 'diag', 'pickup')


def soften(b, k_of):
    for e, md in zip(b.m.el, b.meta):
        if e['kind'] == 'spring' or md['fam'] not in PRIM or md['group'] not in b.sec:
            continue
        k = k_of(b.sec[md['group']]['mat'])
        if k != 1.0:
            e['mat'] = dict(e['mat'], E=e['mat']['E']*k, G=e['mat']['G']*k)


def e_low(mid):
    return mdl.mat(mid, 'low')['E']/mdl.mat(mid)['E']


def bodies_nose(bodies, x, f):
    out = []
    for q in bodies:
        q = dict(q)
        if np.asarray(q['c'])[0] >= x and q['kind'] != 'vessel':
            q['m'] = q['m']*f; q['I'] = np.asarray(q['I'])*f
        out.append(q)
    return out


def bodies_sector(bodies, az0=30.0, up=1.10, dn=0.95):
    out = []
    for q in bodies:
        q = dict(q)
        if q['kind'] == 'vessel' and q.get('cls') == 'PROPELLANT':
            az = q.get('az', 0.0); da = abs(((az-az0+180) % 360)-180); f = up if da < 60 else dn
            q['m'] = q['m']*f; q['I'] = np.asarray(q['I'])*f
        out.append(q)
    return out


def evaluate(b, hs, bset):
    r = {}
    for s, bodies in zip(hs, bset):
        b.attach(bodies)
        r[f"lam_static_{s['left']:.1f}"] = c3.crit(b, 0.0).get('lam'); r[f"lam_follower_{s['left']:.1f}"] = c3.crit(b, 1.0).get('lam')
        if s['left'] == 1.0:
            r['f1_Hz'] = c3.first_mode(b)[0]
    r['lam_min'] = min(v for k, v in r.items() if k.startswith('lam_') and v is not None)
    return r


def imperfection(b, hs, e0_over_L):
    """Second-order effect of a global bow in the shape of the critical mode at departure."""
    b.attach(hs[0]['cfg']['bodies'])
    g = c3.crit(b, 0.0); lam = g['lam']; phi = np.asarray(g['mode'], float)
    X = np.array(b.m.X); L = X[:, 0].max()-X[:, 0].min(); lat = np.hypot(phi.reshape(-1, 6)[:, 1], phi.reshape(-1, 6)[:, 2]).max()
    phi0 = phi*(e0_over_L*L/lat)
    T = b.cfg['thrust']; b.m.loads = {}; b.m.follow = {}
    for n in b.noz:
        b.m.thrust(n, (T/4, 0.0, 0.0), follower=True)
    r = b.m.solve_static(inertia_relief=True); N = [f['N'] if f else 0.0 for f in b.m.element_forces(r['u'])]
    G = b.m.assemble('G', N=N); feq = -(G @ phi0)              # destabilising equivalent load at p = 1
    b.m.loads = {}; b.m.follow = {}
    u1 = b.m.solve_static(F=feq, inertia_relief=True)['u']
    AF = 1.0/(1.0-1.0/lam); fs = b.m.element_forces(u1)
    Madd = np.array([math.hypot(f['My'], f['Mz'])*AF if f else 0.0 for f in fs])
    b.apply_thrust(T)
    cs = an.cases(b, hs[:1]); env = a3.envelope3(b, cs); u0, _ = a3.utilisation(b, env)
    env2 = dict(env); env2['M'] = np.asarray(env['M'])+Madd     # unfactored, like the envelope
    u2, mode = a3.utilisation(b, env2)
    i0 = int(np.argmax(u0)); i2 = int(np.argmax(u2))
    return dict(e0_over_L=e0_over_L, e0_m=e0_over_L*L, lam=lam, amplification=AF, util_max_perfect=float(u0.max()), util_max_imperfect=float(u2.max()),
                governing_perfect=b.meta[i0]['group'], governing_imperfect=b.meta[i2]['group'],
                failing_groups=sorted({b.meta[i]['group'] for i in range(len(u2)) if u2[i] > 1.0}))


def main():
    d, b, hs, bkw = (cs3.load_case(CLOSURE, None, SNAP, SNAP_REF, dict(deck_shift=0.65, mru_lanes=True)) if CLOSURE.name.startswith('WSI10K') else cs3.load_case(CLOSURE, None, None, None, {}, n=3))
    st = cs3.provenance(d, hs, None, SNAP_REF if CLOSURE.name.startswith('WSI10K') else None, bkw)
    hs = [h for h in hs if h['left'] in (1.0, 0.5)]
    base = [h['cfg']['bodies'] for h in hs]; xdeck = b.x_skirt; rows = []
    els0 = copy.deepcopy([e['mat'] for e in b.m.el])

    def reset():
        for e, m in zip(b.m.el, els0):
            e['mat'] = m
    cases = [('nominal', None, base), ('E low', e_low, base), ('joint compliance 10 %', lambda m: 0.90, base),
             ('joint compliance 20 %', lambda m: 0.80, base), ('nose mass +10 %', None, [bodies_nose(x, xdeck, 1.10) for x in base]),
             ('sector propellant +10/-5 %', None, [bodies_sector(x) for x in base]),
             ('combined: E low + joint 10 % + nose +10 %', lambda m: e_low(m)*0.90, [bodies_nose(x, xdeck, 1.10) for x in base])]
    for name, kf, bset in cases:
        reset()
        if kf:
            soften(b, kf)
        r = evaluate(b, hs, bset); r['case'] = name; rows.append(r)
        print(f"{name:42s} lam_min {r['lam_min']:.3f} (target 1.95)  f1 {r['f1_Hz']:.4f} Hz (0.095)", flush=True)
    reset()
    imp = [imperfection(b, hs, q) for q in (1/1000, 1/3000)]
    for q in imp:
        print('imperfection', {k: (round(v, 3) if isinstance(v, float) else v) for k, v in q.items()}, flush=True)
    out = dict(provenance=dict(st, closure=CLOSURE.name), rows=rows, imperfection=imp)
    f = OUT/f"{d['tag']}@{st['wsi_sha'][:7]}.json"; f.write_text(json.dumps(out, indent=1, default=float)); print('wrote', f)


if __name__ == '__main__':
    main()
