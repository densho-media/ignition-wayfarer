"""PSA -> WSI member-level structure export (WSI request 2026-12-03, R2).

Writes results/p4_members/<tag>@<wsi sha7>_members.json in the shape of WSI's data/architecture/wsi_1_0_structure.json:
nodes (WSI research frame, metres), members (a, b, fam, group, primary, r, t, mat, N_MN at departure under steady thrust),
structure_t (members + generic fittings, as in the handoff package), u_departure and the PSA provenance stamp. The closure is
rebuilt through case3.load_case from its own stamped snapshot and build options, so the file is reproducible from the commit.

    python3 phase4/export_members4.py <closure json> [...]

STUDY / PROTOTYPE. PSA writes nothing into WSI files; WSI converts frames and adopts it in its own snapshot.
"""
import json
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent/'phase3')); sys.path.insert(0, str(H.parent/'phase2'))
import analysis as an  # noqa: E402
import case3 as cs3  # noqa: E402
import matlib3  # noqa: E402,F401

OUT = H.parent/'results'/'p4_members'; OUT.mkdir(parents=True, exist_ok=True)
PRIMARY = {'rail', 'trans', 'ring', 'pickup', 'spine', 'hub', 'collar', 'keel', 'deck', 'cone', 'hubcone', 'modframe', 'guide'}


def export(path):
    d, b, hs, bkw = cs3.load_case(path, None, None, None, {}, n=3)
    st = cs3.provenance(d, [hs[0], hs[-1]], None, None, bkw)
    b.attach(hs[0]['cfg']['bodies']); r, f = an.solve(b)
    u = r['u'].reshape(-1, 6)[:, :3]; u = u-u.mean(axis=0)
    sm, _ = b.structure_mass()
    mem = []
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if e['kind'] == 'spring' or not e['on']:
            continue
        s = b.sec.get(md['group'], dict(r=0.3, t=0.02, mat='IFACE')); fi = f[i]
        mem.append(dict(i=i, a=int(e['a']), b=int(e['b']), fam=md['fam'], group=md['group'], primary=md['fam'] in PRIMARY,
                        r=float(s['r']), t=float(s['t']), mat=s['mat'], N_MN=(fi['N']/1e6 if fi else 0.0)))
    tag = d['tag']; pkg = H.parent/'results'/'p3_handoff'/f"{tag}@{st['wsi_sha'][:7]}.json"
    total = json.loads(pkg.read_text())['structure']['total_t'] if pkg.exists() else None
    out = dict(provenance=dict(st, closure=Path(path).name, variant=tag, mats=d.get('mats'), handoff_package=pkg.name if pkg.exists() else None,
                               frame_note='WSI research frame (as psa-input/1 frame wsi-research); WSI converts to production X'),
               structure_t=total, members_t=sm/1e3,
               structure_note='structure_t = members + generic fittings (handoff package). Explicit fittings (REPORT_PHASE4 IV.2) add '
                              '+110 t (single) to +147 t (split fail-safe) on top and are not in this number.',
               nodes=[list(map(float, x)) for x in b.m.X], members=mem, u_departure=[list(map(float, v)) for v in u],
               summary=dict(members=len(mem), primary=sum(m['primary'] for m in mem), materials=sorted({m['mat'] for m in mem})))
    o = OUT/f"{tag}@{st['wsi_sha'][:7]}_members.json"; o.write_text(json.dumps(out, default=float))
    print('wrote', o, out['summary'], 'structure_t', total, 'dirty', st.get('psa_code_dirty'))


if __name__ == '__main__':
    for p in sys.argv[1:]:
        export(p)
