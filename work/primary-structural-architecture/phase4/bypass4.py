"""SC-06R pair-loss bypass sizing (owner decision 2026-12-03 09:33Z via WSI: keep the paired rails, add a bypass at X -55 and X +1).

For each bypass station the damage envelope is the union of the members lost to (a) a 3.5 m sphere at the frame node between the
pair, (b) a 2.5 m sphere at mid-bay between the pair and (c) a 10 m axial track through the pair (damage_geo3 geometry). With
that envelope removed, at every propellant state:
  - accidental (factor 1.0) utilisation of every surviving member must stay at or below max(1, intact) (no progressive chain), and
  - the damaged static and follower lambda must reach LAM_DMG (failsafe3.LAM_SHUT = 1.2: rides through detection and shutdown,
    class COAST or better).
Only the families around the gap are resized: the shear-transfer members (diag, frame, modframe, trans) and the rail groups of the
zone, whose surviving sectors take the lost pair's share; deck, collar, keel and spine stay as closed. A group that overloads gets its wall thickened by the overload ratio; a station short of lambda gets the radius of its
frame and diagonal groups (the zone of the station and its neighbours) raised 4 % per pass. The radial track that cuts the spine
is a spine event, not a pair loss, and is reported separately.

    python3 phase4/bypass4.py <closure json> [--tag NAME]

Writes results/p3_closure/<tag>.json (the closure with the bypass sections, rebuildable by case3.load_case) and
results/p4_bypass/<tag>.json (iteration log, masses, residual lambda per station). STUDY / PROTOTYPE.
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
import analysis as an  # noqa: E402
import case3 as cs3  # noqa: E402
import closure3 as c3  # noqa: E402
import failsafe3 as fs  # noqa: E402
import damage_geo3 as dg  # noqa: E402
import matlib3  # noqa: E402,F401

STATIONS = (-55.25, 0.75)
FAMS = ('diag', 'frame', 'modframe', 'trans', 'rail')
LAM_DMG = fs.LAM_SHUT
OUT = H.parent/'results'/'p4_bypass'; OUT.mkdir(parents=True, exist_ok=True)


def envelope(b, x):
    rails = b.rail_az(); am = 0.5*(rails[0]+rails[1])
    k = min(range(len(b.xs)), key=lambda i: abs(b.xs[i]-x)); xs = b.xs[k]
    P = lambda x_, r, az: np.array([x_, r*math.cos(math.radians(az)), r*math.sin(math.radians(az))])  # noqa: E731
    off = set(dg.hit(b, 'sphere', P(xs, b.R, am), 3.5)) | set(dg.hit(b, 'sphere', P(xs+0.5*b.bay, b.R, am), 2.5))
    off |= set(dg.hit(b, 'track', P(xs+0.5*b.bay, b.R, am), 0.75, np.array([1.0, 0, 0]), 10.0))
    return sorted(off), xs


def event_sets(b, x):
    """The distinct member sets lost to the damage_geo3 events at station x (spheres at frame node and mid-bay, all positions,
    and the axial and tangential tracks); the radial track cuts the spine and is a spine event, not a pair loss."""
    k = min(range(len(b.xs)), key=lambda i: abs(b.xs[i]-x)); xs = b.xs[k]; seen = {}
    for kind, nm, c, R, d, L in dg.events(b):
        if 'radial' in nm or not (xs-0.1 <= c[0] <= xs+b.bay+0.1):
            continue
        off = tuple(sorted(dg.hit(b, kind, c, R, d, L) if kind == 'track' else dg.hit(b, kind, c, R)))
        seen.setdefault(off, nm)
    return [(list(o), nm) for o, nm in seen.items()], xs


def zone_groups(b, off):
    """Groups of the shear families whose members touch the stations of the damaged envelope or the neighbouring stations."""
    X = np.array(b.m.X); xs = sorted({round(X[b.m.el[i][q]][0], 2) for i in off for q in ('a', 'b')})
    lo, hi = min(xs)-b.bay-0.1, max(xs)+b.bay+0.1; g = set()
    for e, md in zip(b.m.el, b.meta):
        if e['kind'] != 'spring' and md['fam'] in FAMS and md['group'] in b.sec:
            if lo <= 0.5*(X[e['a']][0]+X[e['b']][0]) <= hi:
                g.add(md['group'])
    return sorted(g)


def damaged(b, off, hs, u0):
    """Per state: damaged lambda and the overload ratio per resizable group (accidental, factor 1.0)."""
    for i in off:
        b.m.el[i]['on'] = False
    added = fs.reattach(b, off); rows = []; ratio = {}
    try:
        for s in hs:
            b.attach(s['cfg']['bodies']); base = np.maximum(1.0, 1.02*u0[s['left']])
            ls, _ = fs.lam_at(b, 0.0); lf, _ = fs.lam_at(b, 1.0); r, f = an.solve(b)
            ua = fs.utils(b, f, 1.0)[:len(base)]; q = ua/base
            for i in np.where(q > 1.0)[0]:
                md = b.meta[i]
                ratio[md['group']] = max(ratio.get(md['group'], 0.0), float(q[i]))
            rows.append(dict(left=s['left'], lam_static=ls, lam_follower=lf, lam=min(ls, lf), over=int((q > 1.0).sum()),
                             worst=(b.meta[int(np.argmax(q))]['group'], float(q.max()))))
    finally:
        for i in off:
            b.m.el[i]['on'] = True
        for i in sorted(added, reverse=True):
            del b.m.el[i]; del b.meta[i]
    return rows, ratio


def intact(b, hs):
    out = []
    for s in hs:
        b.attach(s['cfg']['bodies'])
        out.append(dict(left=s['left'], lam_static=c3.crit(b, 0.0).get('lam'), lam_follower=c3.crit(b, 1.0).get('lam'),
                        f1_Hz=c3.first_mode(b)[0]))
    return out


def main(a):
    t0 = time.time()
    d, b, hs, bkw = cs3.load_case(a.closure, None, None, None, {}, n=3); hs = [hs[0], hs[-1]]
    st = cs3.provenance(d, hs, None, None, bkw); tag = a.tag or d['tag']+'_byp'
    global STATIONS
    if a.stations:
        STATIONS = tuple(a.stations)
    m0 = b.structure_mass()[0]/1e3
    if a.events:
        sets = {x: event_sets(b, x)[0] for x in STATIONS}
    else:
        sets = {x: [(envelope(b, x)[0], 'union envelope')] for x in STATIONS}
    zones = {x: zone_groups(b, sorted(set().union(*[set(o) for o, _ in sets[x]]))) for x in STATIONS}
    if a.zone_mat:            # bypass zone material (the zone's diag/frame/modframe groups), recorded in the closure
        for g in sorted(set().union(*zones.values())):
            if g.split(':')[0] in ('diag', 'frame', 'modframe') and b.sec[g]['mat'] != a.zone_mat:
                print('zone material', g, b.sec[g]['mat'], '->', a.zone_mat, flush=True); b.sec[g]['mat'] = a.zone_mat
        b.update_sections()
    print('event sets', {x: [(len(o), nm) for o, nm in v] for x, v in sets.items()}, 'zones', zones, flush=True)
    log = []; ok = False
    for it in range(a.passes):
        u0 = fs.intact_util(b, hs); step = dict(it=it, stations={}); grow = {}; stiff = set()
        for x in STATIONS:
            rows, ratio = [], {}
            for o, nm in sets[x]:
                rr, ra = damaged(b, o, hs, u0)
                rows += [dict(r, event=nm) for r in rr]
                for g, q in ra.items():
                    ratio[g] = max(ratio.get(g, 0.0), q)
            res = [g for g in ratio if g.split(':')[0] in FAMS]; fixed = [g for g in ratio if g.split(':')[0] not in FAMS]
            lam = min(r['lam'] for r in rows)
            step['stations'][x] = dict(lam_damaged=lam, rows=rows, overloaded=ratio, not_resizable=fixed)
            for g in res:
                grow[g] = max(grow.get(g, 1.0), ratio[g])
            if lam < a.lam_dmg:
                stiff |= set(g for g in zones[x] if g.split(':')[0] in ('diag', 'frame', 'modframe'))
            print(f"it {it} X {x:+.1f} lam_dmg {lam:.3f} overloaded {len(ratio)} {sorted(ratio.items(), key=lambda kv: -kv[1])[:5]}", flush=True)
        step['mass_t'] = b.structure_mass()[0]/1e3; log.append(step)
        if not grow and not stiff:
            ok = True; break
        for g, q in grow.items():
            b.sec[g]['t'] = float(b.sec[g]['t']*min(q*1.03, a.cap))
        for g in stiff:
            b.sec[g]['r'] = float(b.sec[g]['r']*1.04)
        b.update_sections()
        ck = dict(d); ck['tag'] = tag; ck['sections'] = {g: dict(r=s_['r'], t=s_['t'], mat=s_['mat']) for g, s_ in b.sec.items() if g in d['sections']}
        ck['bypass_checkpoint'] = dict(it=it, source=Path(a.closure).name)
        (H.parent/'results'/'p3_closure'/f'{tag}_ck.json').write_text(json.dumps(ck, indent=1, default=float))
    m1 = b.structure_mass()[0]/1e3; I = intact(b, hs)
    by = {g: dict(r=b.sec[g]['r'], t=b.sec[g]['t'], r0=d['sections'][g]['r'], t0=d['sections'][g]['t'], mat=b.sec[g]['mat'])
          for g in sorted(set().union(*zones.values())) if g in d['sections'] and (abs(b.sec[g]['r']-d['sections'][g]['r']) > 1e-9 or abs(b.sec[g]['t']-d['sections'][g]['t']) > 1e-9)}
    cl = dict(d); cl['tag'] = tag; cl['sections'] = {g: dict(r=s['r'], t=s['t'], mat=s['mat']) for g, s in b.sec.items() if g in d['sections']}
    cl['members_t'] = m1; cl['bypass'] = dict(source=Path(a.closure).name, stations=list(STATIONS), sizing='per damage_geo3 event' if a.events else 'union envelope', added_members_t=m1-m0, closed=ok, groups=by)
    (H.parent/'results'/'p3_closure'/f'{tag}.json').write_text(json.dumps(cl, indent=1, default=float))
    out = dict(provenance=dict(st, closure=Path(a.closure).name, variant=tag), method=__doc__.split('\n\n')[1], lam_damaged_target=a.lam_dmg,
               closed=ok, members_t_before=m0, members_t_after=m1, added_t=m1-m0, groups=by, intact=I, log=log, seconds=time.time()-t0)
    (OUT/f'{tag}.json').write_text(json.dumps(out, indent=1, default=float))
    print(f'{tag}: closed {ok}, members {m0:.1f} -> {m1:.1f} t (+{m1-m0:.1f}), intact', [(r['left'], round(min(r['lam_static'], r['lam_follower']), 3), round(r['f1_Hz'], 4)) for r in I], flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('closure'); p.add_argument('--tag'); p.add_argument('--passes', type=int, default=12); p.add_argument('--cap', type=float, default=2.0, help='max wall growth per pass')
    p.add_argument('--events', action='store_true', help='size against each distinct damage_geo3 event set instead of the union envelope')
    p.add_argument('--stations', type=float, nargs='*'); p.add_argument('--zone-mat', help='material of the bypass zone diag/frame/modframe groups')
    p.add_argument('--lam-dmg', type=float, default=LAM_DMG, help='damaged lambda target (1.2; 1.35 with the IV.3 stiffness knockdown 0.886)')
    main(p.parse_args())
