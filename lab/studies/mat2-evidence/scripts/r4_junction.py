"""R4: the spine/deck transfer at the rotor-bay end of the spine (research X 106-110).

Phase III found the spine/deck junction (one node, X +107.65) catastrophic when lost whole; Phase IV.2 proposed distributing the
transfer over two or three spine stations. The hardened WSI-1.1 structure already has two transfer planes: the deck's bottom and
top chord layers at X 107.65 and 109.25, each joined to its own spine node by the SH-03 structural bulkhead spokes. This script asks
whether that is enough, on a given closure:

  1. the transfer split: spine axial force either side of each plane and the spoke forces per plane, at departure;
  2. whole-node loss: every element at the node removed, including the SH-03 spokes and the spine segments ending there (the
     fitting is gone), classified with the Phase III fail-safe rules (failsafe3.evaluate);
  3. split-fitting loss: one half of the node's members (failsafe3.split_half), the Phase III mitigation;
  4. the plane fitting mass from the Phase IV.2 lug and flange formulas (joints4), for the booked-once check.

    PSA_ROOT=... python3 r4_junction.py <closure json>
"""
import json
import sys
import time

import numpy as np

import _psa
from _psa import an, fs

PLANES = (107.65, 109.25)


def node_at(b, x):
    X = np.array(b.m.X)
    return int(min(b.spine.values(), key=lambda n: abs(X[n][0]-x)))


def all_members_at(b, n):
    return [i for i, e in enumerate(b.m.el) if e['kind'] != 'spring' and e['on'] and (e['a'] == n or e['b'] == n)]


def main(closure):
    t0 = time.time(); d, b, hs, st = _psa.load(closure); hs = [hs[0], hs[-1]]
    X = np.array(b.m.X); b.attach(hs[0]['cfg']['bodies']); r, f = an.solve(b)
    split = []
    for x in PLANES:
        n = node_at(b, x); ids = all_members_at(b, n); sp = {}
        for i in ids:
            md = b.meta[i]; N = f[i]['N'] if f[i] else 0.0
            key = 'spine aft' if md['fam'] == 'spine' and min(X[b.m.el[i]['a']][0], X[b.m.el[i]['b']][0]) < x-0.01 else \
                  'spine fwd' if md['fam'] == 'spine' else md['group']
            q = sp.setdefault(key, dict(n=0, sum_abs_N_MN=0.0, max_abs_N_MN=0.0))
            q['n'] += 1; q['sum_abs_N_MN'] += abs(N)/1e6; q['max_abs_N_MN'] = max(q['max_abs_N_MN'], abs(N)/1e6)
        split.append(dict(x=float(X[n][0]), node=n, members=len(ids), by_group=sp))
        print(f"plane X {X[n][0]:.2f} node {n}: " + ', '.join(f"{k} n{v['n']} sum|N| {v['sum_abs_N_MN']:.1f} MN" for k, v in sp.items()), flush=True)
    u0 = fs.intact_util(b, hs); rows = []
    for x in PLANES:
        n = node_at(b, x)
        for kind, off in (('whole node (spokes, spine ends and deck links)', all_members_at(b, n)),
                          ('whole node, Phase III rule (iface spokes kept)', fs.members_at(b, [n])),
                          ('split fitting, one half', fs.split_half(b, n))):
            rec = fs.evaluate(b, off, hs, u0); rec.update(event=f'X {X[n][0]:.2f} {kind}', node=n)
            rows.append(rec)
            print(f"{rec['cls']:14s} lam {rec['lam_min']:.2f} res {rec['lam_residual_min']:.2f} n {rec['n_off']:3d}  {rec['event']}  {rec.get('note', '')}", flush=True)
    out = dict(provenance=st, method=__doc__.split('\n\n')[1], transfer=split, events=rows, seconds=time.time()-t0)
    f_ = _psa.OUT/f"r4_{d['tag']}.json"; f_.write_text(json.dumps(out, indent=1, default=float)); print('wrote', f_)


if __name__ == '__main__':
    main(sys.argv[1])
