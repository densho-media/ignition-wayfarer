"""PSA Phase IV review export: results/p4_review/<tag>.json for make_review_p4.py. Same content as phase3/post3.py (nodes, members
with family, group, material, radius, departure axial force, envelope utilisation, critical buckling and first mode shapes, WSI
bodies) plus the Phase IV layers: pair-loss bypass zones, WSI hardening members, spine slides with their FE travel, damage stations.

  python3 phase4/post4.py <closure json> [slide travel json]
"""
import json
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H.parent/'phase3'), str(H.parent/'phase2')]
import analysis as an  # noqa: E402
import analysis3 as a3  # noqa: E402
import case3 as cs3  # noqa: E402
import closure3 as c3  # noqa: E402

OUT = H.parent/'results'/'p4_review'; OUT.mkdir(parents=True, exist_ok=True)
# pair-loss bypass zones (bypass4 per-event sizing, byp4 stations), research X
BYPASS = {-55.25: ['diag:04', 'diag:05', 'frame:04', 'frame:05', 'modframe:04', 'modframe:05', 'modframe:06', 'rail:04', 'rail:05'],
          0.75: ['diag:07', 'diag:08', 'diag:09', 'frame:07', 'frame:08', 'frame:09', 'modframe:08', 'modframe:09', 'rail:07', 'rail:08', 'rail:09'],
          56.75: ['diag:11', 'diag:12', 'frame:11', 'frame:12', 'modframe:11', 'modframe:12', 'rail:11', 'rail:12']}


def shape(u):
    U = np.asarray(u).reshape(-1, 6)[:, :3]; s = np.abs(U).max() or 1.0
    return (U/s).round(4).tolist()


def main(path, slide=None):
    d, b, hs, bkw = cs3.load_case(path, None, None, None, {}, n=3)
    b.attach(hs[0]['cfg']['bodies'])
    cs = an.cases(b, hs); env = a3.envelope3(b, cs); u, mode = a3.utilisation(b, env)
    b.attach(hs[0]['cfg']['bodies']); r, f = an.solve(b)
    g = c3.crit(b, 0.0); f1, v1 = c3.first_mode(b)
    zone = {gr: x for x, gs in BYPASS.items() for gr in gs}
    mem, slides = [], []
    X = np.asarray(b.m.X)
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if e['kind'] == 'spring':
            if md['group'] == 'slide':
                slides.append(dict(a=e['a'], b=e['b'], x=float(X[e['a']][0])))
            continue
        if not e['on']:
            continue
        s = b.sec.get(md['group'])
        mem.append(dict(a=e['a'], b=e['b'], fam=md['fam'], group=md['group'], mat=(s['mat'] if s else 'IFACE'), r=(s['r'] if s else 0.05),
                        N=(f[i]['N']/1e6 if f[i] else 0.0), util=float(u[i]), umode=mode[i], bypass=zone.get(md['group']),
                        hard=(md['group'].startswith('hard:') or md['group'].endswith('-hp'))))
    trav = {}
    if slide and Path(slide).exists():
        trav = {float(k): v for k, v in json.loads(Path(slide).read_text())['1.0'].items()}
    for s in slides:
        s['travel_m'] = trav.get(round(s['x'], 2))
    bodies = []
    for q in hs[0]['cfg']['bodies']:
        bb = dict(name=q['name'], m_t=q['m']/1e3, c=list(map(float, q['c'])), kind=q['kind'], cls=q['cls'])
        for k in ('a', 'R', 'az', 'x0', 'x1', 'x', 'r'):
            if k in q:
                bb[k] = q[k] if not isinstance(q[k], tuple) else list(q[k])
        bodies.append(bb)
    mt = b.structure_mass()[0]/1e3
    out = dict(tag=d['tag'], structure_t=mt, lam=g.get('lam'), f1=f1, nodes=X.round(3).tolist(), members=mem, slides=slides,
               buckle=shape(g['mode']) if g.get('mode') is not None else None, mode1=shape(v1), bodies=bodies,
               stations=sorted(BYPASS), sleeve=dict(x0=93.6, x1=109.25, r=1.5), wsi_dx=-33.24,
               provenance=cs3.provenance(d, hs, None, None, bkw))
    (OUT/f"{d['tag']}.json").write_text(json.dumps(out, default=float))
    print('wrote', OUT/f"{d['tag']}.json", len(mem), 'members', len(slides), 'slides', round(mt, 1), 't')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
