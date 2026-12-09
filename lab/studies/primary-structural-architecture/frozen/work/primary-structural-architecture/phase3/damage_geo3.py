"""PSA Phase III closeout / IV.5: local damage geometry (owner 2026-12-03, P3-D4: "a 2.5 m sphere has a 5 m diameter; separating the
rails by more than 2.5 m does not necessarily prevent one event from affecting both").

The Phase III cases removed every member with an END NODE inside the sphere, centred between the paired rails, and the 'separated'
sensitivity simply kept the partner rail. Here a member is lost when its tube (segment + its own radius) passes within the damage
volume, so the event geometry, not the node grid, decides. Events:

  spheres  R 1.5 / 2.5 / 3.5 m, centred at frame nodes and at mid-bay, between the pair, on one rail, outboard (+1.5 m) and inboard
           (-1.5 m) of the pair, at four cage stations;
  tracks   capsule radius 0.75 m, length 10 m (a debris or fragment path), axial, tangential and radial through the pair;
  geometry the minimum event radius that reaches both rails of a pair (and two sectors, and a rail + the spine) analytically.

Every event is classified with failsafe3.evaluate (nominal / reduced / coast / shutdown-only / catastrophic, residual stability and
progressive chain).   python3 damage_geo3.py <closure> [--bodies .. --bodies-ref .. --deck-shift .. --mru-lanes] [--quick]
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'phase2'))
import case3 as cs3  # noqa: E402
import failsafe3 as fs  # noqa: E402

OUT = H.parent / 'results' / 'p3_failsafe'


def seg_dist(p, a, b):
    ab = b-a; t = np.clip(np.dot(p-a, ab)/max(np.dot(ab, ab), 1e-12), 0, 1); return float(np.linalg.norm(p-(a+t*ab)))


def seg_seg(a0, a1, b0, b1, n=21):
    """Minimum distance between two segments (sampled; members are short relative to the events)."""
    return min(seg_dist(a0+(a1-a0)*t, b0, b1) for t in np.linspace(0, 1, n))


def hit(b, kind, c, R, d=None, L=0.0):
    X = np.array(b.m.X); out = []
    if kind == 'track':
        p0 = c-0.5*L*d; p1 = c+0.5*L*d
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if e['kind'] == 'spring' or not e['on'] or md['fam'] in fs.SKIP:
            continue
        s = b.sec.get(md['group']); r = s['r'] if s else 0.0; a, q = X[e['a']], X[e['b']]
        dist = seg_dist(c, a, q) if kind == 'sphere' else seg_seg(p0, p1, a, q)
        if dist <= R+r:
            out.append(i)
    return out


def rail_members(b, idx):
    """Rails of each sector hit by an event: {sector az: set(rail az)}."""
    X = np.array(b.m.X); hitaz = set()
    for i in idx:
        md = b.meta[i]
        if md['fam'] == 'rail':
            for n in (b.m.el[i]['a'], b.m.el[i]['b']):
                hitaz.add(round(math.degrees(math.atan2(X[n][2], X[n][1])) % 360, 1))
    return sorted(hitaz)


def geometry(b):
    """Smallest sphere radius (to the tube surfaces) that reaches both rails of a pair, two sectors, and a rail plus the spine."""
    rails = b.rail_az(); s = b.sec.get('rail:02') or next(v for k, v in b.sec.items() if k.startswith('rail')); rr = s['r']
    P = {a: np.array([0.0, b.R*math.cos(math.radians(a)), b.R*math.sin(math.radians(a))]) for a in rails}
    pair = np.linalg.norm(P[rails[0]]-P[rails[1]]); sect = min(np.linalg.norm(P[a]-P[q]) for a in rails for q in rails
                                                               if abs(((a-q+180) % 360)-180) > 60)
    import model as mdl
    return dict(rail_circle_r=b.R, rail_tube_r=rr, pair_gap_axis_m=float(pair), sector_gap_axis_m=float(sect),
                R_reach_pair=float(pair/2-rr), R_reach_two_sectors=float(sect/2-rr), R_reach_rail_and_spine=float((b.R-rr-mdl.R_SPINE)/2),
                note='an event of radius >= R_reach centred between the two tubes reaches both; with R 2.5 m, any pair gap < 5 m + 2 tube radii is a common mode')


def events(b, quick=False):
    rails = b.rail_az(); a0, a1 = rails[0], rails[1]; am = 0.5*(a0+a1); ev = []
    def P(x, r, az):
        return np.array([x, r*math.cos(math.radians(az)), r*math.sin(math.radians(az))])
    stations = (-111.25, -55.25, 0.75, 56.75) if not quick else (-55.25, 0.75)
    for x in stations:
        k = min(range(len(b.xs)), key=lambda i: abs(b.xs[i]-x)); xs = b.xs[k]
        for xo, xl in ((0.0, 'frame node'), (0.5*b.bay, 'mid-bay')):
            for (r, az, pl) in ((b.R, am, 'between pair'), (b.R, a0, 'on one rail'), (b.R+1.5, am, 'outboard 1.5 m'), (b.R-1.5, am, 'inboard 1.5 m')):
                ev.append(('sphere', f'sphere R 2.5 X {xs+xo:+.1f} ({xl}) {pl}', P(xs+xo, r, az), 2.5, None, 0.0))
        for R in (1.5, 3.5):
            ev.append(('sphere', f'sphere R {R} X {xs:+.1f} (frame node) between pair', P(xs, b.R, am), R, None, 0.0))
    for x in ((-55.25, 0.75) if not quick else (0.75,)):
        c = P(x+0.5*b.bay, b.R, am); t = np.array([0, -math.sin(math.radians(am)), math.cos(math.radians(am))]); rd = c.copy(); rd[0] = 0; rd /= np.linalg.norm(rd)
        for nm, d in (('axial', np.array([1.0, 0, 0])), ('tangential', t), ('radial', rd)):
            ev.append(('track', f'track r 0.75 L 10 {nm} X {x+0.5*b.bay:+.1f} through the pair', c, 0.75, d, 10.0))
    return ev


def main(a):
    t0 = time.time()
    d, b, hs, bkw = cs3.load_case(a.closure, None, a.bodies, a.bodies_ref, dict(deck_shift=a.deck_shift, mru_lanes=a.mru_lanes), n=3)
    hs = [hs[0], hs[-1]]; st = cs3.provenance(d, hs, None, a.bodies_ref, bkw)
    b.attach(hs[0]['cfg']['bodies']); u0 = fs.intact_util(b, hs); rows = []
    for kind, name, c, R, dvec, L in events(b, a.quick):
        off = hit(b, kind, c, R, dvec, L)
        r = fs.evaluate(b, off, hs, u0)
        r.update(kind=kind, name=name, center=c.tolist(), R=R, rails_hit=rail_members(b, off),
                 both_rails=len(rail_members(b, off)) >= 2)
        rows.append(r)
        print(f"{r['cls']:14s} lam {r['lam_min']:.2f} res {r['lam_residual_min']:.2f} f {r['f_reduced']:.2f} n {r['n_off']:3d} rails {r['rails_hit']}  {name}", flush=True)
    out = dict(provenance=dict(st, closure=Path(a.closure).name, variant=d['tag']), geometry=geometry(b), rows=rows, seconds=time.time()-t0,
               method='member lost when its tube passes within the event volume (segment distance <= R + tube radius); classes per failsafe3')
    f = OUT/f"{d['tag']}@{st['wsi_sha'][:7]}_damage_geo.json"; f.write_text(json.dumps(out, indent=1, default=float)); print('wrote', f)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('closure'); p.add_argument('--bodies'); p.add_argument('--bodies-ref')
    p.add_argument('--deck-shift', type=float, default=None); p.add_argument('--mru-lanes', action='store_true', default=None)
    p.add_argument('--quick', action='store_true'); main(p.parse_args())
