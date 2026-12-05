"""PSA Phase III thermal deformation of a closed variant (Phase II thermal.py cases on the Phase III model, spine on its datum +
slides): uniform soak +60 K, hot sector +50 K (az 240-300), rail through-section gradient 20 K, warm spine +40 K. Free-free, no
thrust. Output: peak thermal utilisation, axial growth and the Brow bow relative to the nozzle pickups.

  python3 thermal3.py <closure json>
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'phase2'))
import analysis as an  # noqa: E402
import failsafe3 as fs3  # noqa: E402
import model as mdl  # noqa: E402
import thermal  # noqa: E402

CASES = ('uniform soak +60 K', 'hot sector +50 K (az 240-300)', 'rail through-section gradient 20 K', 'warm spine +40 K')


def main(path):
    d, b, hs = fs3.load(path, 2); b.attach(hs[0]['cfg']['bodies']); out = []
    for case in CASES:
        thermal.apply(b, case); b.m.loads = {}; b.m.follow = {}
        r = b.m.solve_static(inertia_relief=True, thermal=True); fs = b.m.element_forces(r['u']); u = []
        for e, md, f in zip(b.m.el, b.meta, fs):
            if f is None or md['fam'] in ('iface', 'mount') or md['group'] not in b.sec:
                continue
            s = b.sec[md['group']]; mat = mdl.mat(s['mat']); A, I, S = an.tube_props(np.array(s['r']), np.array(s['t']))
            u.append((float((abs(f['N'])/A + math.hypot(f['My'], f['Mz'])/S)/min(mat['Fc'], mat['Ft'])), md['group']))
        u.sort(reverse=True); ux, uy, uz = r['u'][0::6], r['u'][1::6], r['u'][2::6]; bn = b.brow_nodes[0]; nz = b.noz[0]
        out.append(dict(case=case, max_util=u[0][0], at=u[0][1], growth_mm=float((ux[bn]-ux[nz])*1e3),
                        brow_bow_mm=float(math.hypot(uy[bn]-uy[nz], uz[bn]-uz[nz])*1e3)))
        print(out[-1], flush=True)
    for e in b.m.el:
        e['dT'] = e['dTy'] = e['dTz'] = 0.0
    (H.parent / 'results' / 'p3_closure' / f"{d['tag']}_thermal.json").write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
