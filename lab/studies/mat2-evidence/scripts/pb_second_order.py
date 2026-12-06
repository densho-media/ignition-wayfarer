"""Post-buckling bound: second-order response with a global bow, up to the ultimate load factor, on the nominal and the softened
structure.

Phase IV.3 imposed the critical mode as a bow (L/1000, L/3000) and amplified it to operating thrust (p = 1). A corotational
large-rotation path is still not built. This bounds what such a path could change: if the structure does not reach a bifurcation or a
strength limit below the ultimate load factor (p = 1.4) with a worst-case bow and the stiffness knockdowns, the ship never enters a
post-buckled state in design, and no post-buckling reserve is needed or credited. HM CFRP has little post-buckling reserve anyway
(brittle compression after local buckling), so first bifurcation is treated as failure.

  For p in (1.0, 1.4) and e0 in (L/1000, L/500): equivalent destabilising load p K_G phi0, inertia relief, amplification
  1/(1 - p/lambda); the added bending is put on the ultimate strength envelope (factored like the envelope). Repeated with every
  primary member's modulus scaled by the knockdown (low E x 10 % joint compliance), with its own lambda and mode.

    PSA_ROOT=... python3 pb_second_order.py <closure json>
"""
import copy
import json
import math
import sys
import time

import numpy as np

import _psa
from _psa import an

import analysis3 as a3  # noqa: E402
import closure3 as c3  # noqa: E402
import robust4 as r4  # noqa: E402

LF = a3.LF


def bow(b, hs, e0_over_L, ps):
    b.attach(hs[0]['cfg']['bodies'])
    g = c3.crit(b, 0.0); lam = g['lam']; phi = np.asarray(g['mode'], float)
    X = np.array(b.m.X); L = X[:, 0].max()-X[:, 0].min(); lat = np.hypot(phi.reshape(-1, 6)[:, 1], phi.reshape(-1, 6)[:, 2]).max()
    phi0 = phi*(e0_over_L*L/lat)
    T = b.cfg['thrust']; b.m.loads = {}; b.m.follow = {}
    for n in b.noz:
        b.m.thrust(n, (T/4, 0.0, 0.0), follower=True)
    r = b.m.solve_static(inertia_relief=True); N = [f['N'] if f else 0.0 for f in b.m.element_forces(r['u'])]
    G = b.m.assemble('G', N=N); feq = -(G @ phi0)
    b.m.loads = {}; b.m.follow = {}
    u1 = b.m.solve_static(F=feq, inertia_relief=True)['u']
    M1 = np.array([math.hypot(f['My'], f['Mz']) if f else 0.0 for f in b.m.element_forces(u1)])
    b.apply_thrust(T)
    cs = an.cases(b, hs[:1]); env = a3.envelope3(b, cs); u0, _ = a3.utilisation(b, env); out = []
    for p in ps:
        if p >= lam:
            out.append(dict(p=p, e0_over_L=e0_over_L, lam=lam, amplification=None, util_max=None, note='p >= lambda: bifurcation'))
            continue
        AF = 1.0/(1.0-p/lam); env2 = dict(env); env2['M'] = np.asarray(env['M'])+M1*p*AF/LF
        u2, _ = a3.utilisation(b, env2); i2 = int(np.argmax(u2))
        out.append(dict(p=p, e0_over_L=e0_over_L, e0_m=e0_over_L*L, lam=lam, amplification=AF, util_max_perfect=float(u0.max()),
                        util_max=float(u2.max()), governing=b.meta[i2]['group'],
                        failing=sorted({b.meta[i]['group'] for i in range(len(u2)) if u2[i] > 1.0})[:12]))
    return out


def main(closure):
    t0 = time.time(); d, b, hs, st = _psa.load(closure); hs = [h for h in hs if h['left'] in (1.0, 0.5)]
    mats0 = copy.deepcopy([e['mat'] for e in b.m.el]); rows = []
    for name, kf in (('nominal', None), ('knocked down: low E x joints 10 %', lambda m: r4.e_low(m)*0.90)):
        for e, m in zip(b.m.el, mats0):
            e['mat'] = m
        if kf:
            r4.soften(b, kf)
        for e0 in (1/1000, 1/500):
            for q in bow(b, hs, e0, (1.0, 1.4)):
                q['stiffness'] = name; rows.append(q)
                print(f"{name:36s} e0 L/{round(1/e0)} p {q['p']}: lam {q['lam']:.2f} AF {q['amplification'] and round(q['amplification'], 2)} util {q.get('util_max') and round(q['util_max'], 3)} ({q.get('governing')}) fail {q.get('failing')}", flush=True)
    out = dict(provenance=st, method=__doc__.split('\n\n')[1], rows=rows, seconds=time.time()-t0)
    f_ = _psa.OUT/f"pb_{d['tag']}.json"; f_.write_text(json.dumps(out, indent=1, default=float)); print('wrote', f_)


if __name__ == '__main__':
    main(sys.argv[1])
