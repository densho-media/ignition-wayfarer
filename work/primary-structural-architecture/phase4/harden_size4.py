"""PSA Phase IV: size the members the WSI hardening changed (hard:* and the portal spans *-hp) to intact strength <= 1 under the handoff's
limit-load envelope over the depletion states (the same check as handoff3), on a hardened closure (phase4/harden4.py). Only those groups change; the rest of the closure is fixed.
Writes the sections back into the closure (sections) with a sizing log. STUDY / PROTOTYPE.

    python3 phase4/harden_size4.py <hardened closure json> [--passes 6]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent/'phase3')); sys.path.insert(0, str(H.parent/'phase2'))
import analysis as an  # noqa: E402
import case3 as cs3  # noqa: E402
import failsafe3 as fs  # noqa: E402
import analysis3 as a3  # noqa: E402


def main(a):
    p = Path(a.closure); log = []
    for it in range(a.passes):
        d, b, hs, _ = cs3.load_case(p, None, None, None, {}, n=3)
        own = {g for g in b.sec if g.startswith('hard:') or g.endswith('-hp')}; over = {}; lam = 9.0
        for s in (hs[0], hs[-1]):
            b.attach(s['cfg']['bodies']); lam = min(lam, fs.lam_at(b, 1.0)[0])
        # the handoff's full member check: limit-load envelope over the depletion states (an.cases + a3.envelope3/utilisation)
        cs = an.cases(b, hs); env = a3.envelope3(b, cs); u, _ = a3.utilisation(b, env)
        for i in np.where(np.asarray(u)[:len(b.meta)] > 1.0)[0]:
            g = b.meta[i]['group']; over[g] = max(over.get(g, 0.0), float(u[i]))
        mine = {g: q for g, q in over.items() if g in own}; other = {g: q for g, q in over.items() if g not in own}
        m = b.structure_mass()[0]/1e3; log.append(dict(it=it, lam=lam, members_t=m, over_own=mine, over_other=other))
        print(f'it {it} lam {lam:.3f} mass {m:.1f} own {mine} other {other}', flush=True)
        if a.all:
            mine = dict(mine, **other)
        if not mine:
            break
        for g, q in mine.items():
            f_ = min(q*1.05, a.cap); s0 = b.sec[g]
            if s0['t']*f_ > 0.15*s0['r']:
                # a thick wall stops helping (column and shell checks): grow the radius instead, wall ratio kept
                d['sections'][g] = dict(s0, r=float(s0['r']*f_**0.5), t=float(s0['t']*f_**0.5))
            else:
                d['sections'][g] = dict(s0, t=float(s0['t']*f_))
            d['sections'][g].pop('fam', None); d['sections'][g].pop('rmax', None)
        d.setdefault('hardening_sizing', []).append(dict(it=it, groups={g: d['sections'][g] for g in mine}))
        p.write_text(json.dumps(d, indent=1, default=float))
    d = json.loads(p.read_text()); d['hardening_sizing_log'] = log; p.write_text(json.dumps(d, indent=1, default=float))


if __name__ == '__main__':
    q = argparse.ArgumentParser(); q.add_argument('closure'); q.add_argument('--passes', type=int, default=6); q.add_argument('--cap', type=float, default=1.6)
    q.add_argument('--all', action='store_true', help='also resize package groups the hardening overloads (recorded as package deltas)')
    main(q.parse_args())
