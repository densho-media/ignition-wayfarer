"""PSA Phase IV R9-B: second path around the rotor bay (S-HUB spine cut, X 93.6-107.65). STUDY / PROTOTYPE.

Finding that drives it (r9_4 on byp2): a spine cut anywhere inside the rotor bay is CATASTROPHIC with or without slide stops
(lambda 0.02). The existing bypass collar (collar:14, r 35-37 m, three legs at az 30/150/270) does pick up the full 19.7 MN, but the
forward core load (r 5 cage, farm deck centre) reaches it only by bending the farm deck from r 0-5 out to r 35 (deck:15-t4 at 490x)
and by running forward to the bow guide frame and back along the forward collar (collar:17-20 at 150-240x). The radial jogs are
plates in bending: no resizing of the existing members closes that.

R9-B prototype: two transfer cones that turn the core load out to the collar and back in without bending:
  aft cone  : collar root (X 93.6, r 35) -> the rail pair nodes of the cage at X_aft (r 5), 2 struts per collar leg (6);
  fwd cone  : collar (X 109.25, r 35)   -> the rail pair nodes of the cage at X_fwd (r 5), 6 struts;
  hoops     : a tension/compression ring between the three collar nodes at each cone head (3 chords per end).
The cones sit outside the rotor bay (no ring clearance conflict) but cross the volume between r 5 and r 35 over ~29 m aft of
X 93.6 and forward of X 109.25: WSI owns that volume (radiator roots, farm vessel), so the geometry is a question to WSI.
Sizing: per S-HUB spine-cut event (S3 at four positions, both propellant states), damaged lambda >= --lam-dmg and no member above
max(1, 1.02 x intact) at factor 1.0. Overloaded groups get thicker walls (any family, recorded); a lambda shortfall raises the
radius of the cone and hoop groups. Mass reported as added structure over the input closure.

    python3 phase4/r9b4.py <closure json> [--x-aft 64.75 --x-fwd 137.25] [--tag NAME] [--passes 16]
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent/'phase3')); sys.path.insert(0, str(H.parent/'phase2'))
import case3 as cs3  # noqa: E402
import failsafe3 as fs  # noqa: E402
import fe  # noqa: E402
import model as mdl  # noqa: E402
import matlib3  # noqa: E402,F401
import r9_4  # noqa: E402

OUT = H.parent/'results'/'p4_r9'; OUT.mkdir(parents=True, exist_ok=True)
HUB_CUTS = (95.4, 98.8, 101.8, 105.5)
NEW = ('r9b:aft', 'r9b:fwd', 'r9b:hoop')


def nodes_at(b, x, r, tol=0.05):
    X = np.array(b.m.X); R = np.hypot(X[:, 1], X[:, 2])
    struct = {e[q] for e, md in zip(b.m.el, b.meta) if e['kind'] != 'spring' and md['fam'] in ('rail', 'frame', 'collar', 'deck', 'keel', 'diag') for q in ('a', 'b')}
    return sorted(i for i in struct if abs(X[i][0]-x) < tol and abs(R[i]-r) < 0.1)


def az(b, i):
    p = b.m.X[i]; return math.degrees(math.atan2(p[2], p[1])) % 360


def add_cones(b, x_aft, x_fwd, sec0):
    for g in NEW:
        b.sec[g] = dict(sec0)
    added = []
    def beam(a_, b_, g):
        s = b.sec[g]; b.m.beam(a_, b_, fe.tube(s['r'], s['t']), mdl.mat(s['mat']), group=g); b.meta.append(dict(fam='r9b', group=g)); added.append(len(b.m.el)-1)
    for xc, xk, g in ((93.6, x_aft, 'r9b:aft'), (109.25, x_fwd, 'r9b:fwd')):
        heads = nodes_at(b, xc, 35.0); feet = nodes_at(b, xk, 5.0)
        assert len(heads) == 3 and feet, (xc, heads, xk, feet)
        for h in heads:
            near = sorted(feet, key=lambda f: abs(((az(b, f)-az(b, h)+180) % 360)-180))[:2]
            for f in near:
                beam(h, f, g)
        hs_ = sorted(heads, key=lambda h: az(b, h))
        for k in range(3):
            beam(hs_[k], hs_[(k+1) % 3], 'r9b:hoop')
    return added


def events(b):
    ev = []
    for x in HUB_CUTS:
        i, x0, x1 = r9_4.spine_at(b, x); ev.append((f'S3 spine severed X {0.5*(x0+x1):+.1f}', [i]))
    return list({tuple(o): (nm, o) for nm, o in ev}.values())


def damaged(b, off, hs, u0):
    for i in off:
        b.m.el[i]['on'] = False
    added = fs.reattach(b, off); rows = []; ratio = {}
    try:
        import analysis as an
        for s in hs:
            b.attach(s['cfg']['bodies']); base = np.maximum(1.0, 1.02*u0[s['left']])
            ls, _ = fs.lam_at(b, 0.0); lf, _ = fs.lam_at(b, 1.0); r, f = an.solve(b)
            ua = fs.utils(b, f, 1.0)[:len(base)]; q = ua/base
            for i in np.where(q > 1.0)[0]:
                g = b.meta[i]['group']; ratio[g] = max(ratio.get(g, 0.0), float(q[i]))
            rows.append(dict(left=s['left'], lam=min(ls, lf), over=int((q > 1.0).sum()), worst=(b.meta[int(np.argmax(q))]['group'], float(q.max()))))
    finally:
        for i in off:
            b.m.el[i]['on'] = True
        for i in sorted(added, reverse=True):
            del b.m.el[i]; del b.meta[i]
    return rows, ratio


def main(a):
    t0 = time.time()
    d, b, hs, bkw = cs3.load_case(a.closure, None, None, None, {}, n=3); hs = [hs[0], hs[-1]]
    st = cs3.provenance(d, hs, None, None, bkw); tag = a.tag or d['tag']+'_r9b'
    m0 = b.structure_mass()[0]/1e3
    sec0 = dict(r=a.r0, t=a.t0, mat=a.mat)
    if not a.no_cones:
        add_cones(b, a.x_aft, a.x_fwd, sec0)
    m_c = b.structure_mass()[0]/1e3; evs = events(b); s0 = {g: dict(s) for g, s in b.sec.items()}
    print(f'{tag}: {len(evs)} events, cones +{m_c-m0:.1f} t at start', flush=True)
    log = []; ok = False
    for it in range(a.passes):
        u0 = fs.intact_util(b, hs); grow = {}; lam_min = 9.0; rows_all = []
        for nm, off in evs:
            rows, ratio = damaged(b, off, hs, u0); rows_all += [dict(r, event=nm) for r in rows]
            lam_min = min(lam_min, min(r['lam'] for r in rows))
            for g, q in ratio.items():
                grow[g] = max(grow.get(g, 1.0), q)
        m = b.structure_mass()[0]/1e3
        log.append(dict(it=it, lam_min=lam_min, mass_t=m, overloaded=dict(sorted(grow.items(), key=lambda kv: -kv[1])[:12]), rows=rows_all))
        print(f'it {it} lam {lam_min:.3f} mass {m:.1f} t (+{m-m0:.1f}) over {len(grow)} {sorted(grow.items(), key=lambda kv: -kv[1])[:6]}', flush=True)
        (OUT/f'{tag}_partial.json').write_text(json.dumps(dict(log=log), default=float))
        if not grow and lam_min >= a.lam_dmg:
            ok = True; break
        for g, q in grow.items():
            if g in b.sec:
                b.sec[g]['t'] = float(b.sec[g]['t']*min(q*1.03, a.cap))
        if lam_min < a.lam_dmg:
            f = min((a.lam_dmg/max(lam_min, 1e-3))**(1/3), a.rcap)
            for g in (NEW if not a.no_cones else ()):
                b.sec[g]['r'] = float(b.sec[g]['r']*f)
        b.update_sections()
        for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
            if md['fam'] == 'r9b':
                s = b.sec[md['group']]; e['sec'] = fe.tube(s['r'], s['t']); e['mat'] = mdl.mat(s['mat'])
    m1 = b.structure_mass()[0]/1e3
    changed = {g: dict(r=b.sec[g]['r'], t=b.sec[g]['t'], r0=s0[g]['r'], t0=s0[g]['t'], mat=b.sec[g]['mat']) for g in b.sec
               if abs(b.sec[g]['r']-s0[g]['r']) > 1e-9 or abs(b.sec[g]['t']-s0[g]['t']) > 1e-9 or g in NEW}
    out = dict(provenance=dict(st, closure=Path(a.closure).name, variant=tag), method=__doc__.split('\n\n')[1], lam_damaged_target=a.lam_dmg,
               cones=None if a.no_cones else dict(x_aft=a.x_aft, x_fwd=a.x_fwd, start=sec0), closed=ok, members_t_before=m0,
               members_t_after=m1, added_t=m1-m0, groups=changed, log=log, seconds=time.time()-t0)
    (OUT/f'{tag}.json').write_text(json.dumps(out, indent=1, default=float))
    print(f'{tag}: closed {ok}, members {m0:.1f} -> {m1:.1f} t (+{m1-m0:.1f})', flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('closure'); p.add_argument('--tag'); p.add_argument('--passes', type=int, default=16)
    p.add_argument('--x-aft', type=float, default=64.75); p.add_argument('--x-fwd', type=float, default=137.25)
    p.add_argument('--r0', type=float, default=0.6); p.add_argument('--t0', type=float, default=0.02); p.add_argument('--mat', default='ALLI2195')
    p.add_argument('--lam-dmg', type=float, default=1.35); p.add_argument('--cap', type=float, default=1.6); p.add_argument('--rcap', type=float, default=1.3)
    p.add_argument('--no-cones', action='store_true', help='resize the existing members only (the R9-A/B "existing path" bound)')
    main(p.parse_args())
