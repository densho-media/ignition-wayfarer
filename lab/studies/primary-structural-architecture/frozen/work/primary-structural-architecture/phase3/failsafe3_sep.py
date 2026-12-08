"""PSA Phase III.4 mitigation sensitivity: the paired-rail local damage cases with the partner rail kept, i.e. the same 2.5 m event
when the two rails of a sector are separated by more than the damage radius (separate attachment planes / wider pair spacing).
Members on the partner rail's nodes stay intact; everything else inside the sphere is lost.   python3 failsafe3_sep.py <closure json>"""
import json
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'phase2'))
import failsafe3 as fs  # noqa: E402


def main(path):
    d, b, hs = fs.load(path, 2); b.attach(hs[0]['cfg']['bodies']); u0 = fs.intact_util(b, hs); rails = b.rail_az(); rows = []
    for x in (-111.25, -55.25, 0.75, 56.75):
        k = min(range(len(b.xs)), key=lambda i: abs(b.xs[i]-x)); xs = b.xs[k]
        na = b.station_nodes[xs][rails[0]]; partner = {b.station_nodes[q][rails[1]] for q in b.xs}
        c = 0.5*(fs.xyz(b, na)+fs.xyz(b, b.station_nodes[xs][rails[1]]))
        off = [i for i in fs.members_at(b, fs.sphere(b, c, fs.R_LOCAL)) if not ({b.m.el[i]['a'], b.m.el[i]['b']} & partner)]
        r = fs.evaluate(b, off, hs, u0); r.update(kind='local_sep', name=f'local damage r {fs.R_LOCAL} m at X {xs:+.0f}, partner rail kept', node=na)
        rows.append(r); print(f"{r['cls']:14s} lam {r['lam_min']:.2f} res {r['lam_residual_min']:.2f} f_red {r['f_reduced']:.2f}  {r['name']} ({r['n_off']})", flush=True)
    p = fs.OUT / f"{d['tag']}.json"; D = json.loads(p.read_text()); D['rows'] = [q for q in D['rows'] if q['kind'] != 'local_sep'] + rows
    p.write_text(json.dumps(D, indent=1, default=float))


if __name__ == '__main__':
    main(sys.argv[1])
