"""PSA Phase III re-size check at the reconverged WSI point: every body mass scaled by the WSI departure ratio (13,641.9 / 13,212.0;
propellant and dry alike, first order), lambda (static, follower) and f1 per depletion state, and the ultimate utilisation of the
lead sections under the scaled loads.   python3 resize_check3.py <closure json> [ratio]"""
import json
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'phase2'))
import analysis as an  # noqa: E402
import analysis3 as a3  # noqa: E402
import audit3  # noqa: E402
import closure3 as c3  # noqa: E402
import failsafe3 as fs3  # noqa: E402


def main(path, ratio=13641.9/13212.0):
    d, b, hs = fs3.load(path, 3)
    hs2 = [dict(s, cfg=dict(s['cfg'], bodies=audit3.scaled(s['cfg']['bodies'], ratio))) for s in hs]
    rows = []
    for s in hs2:
        b.attach(s['cfg']['bodies'])
        ls = c3.crit(b, 0.0).get('lam') or 12.0; lf = c3.crit(b, 1.0).get('lam') or 12.0; f1 = c3.first_mode(b)[0]
        rows.append(dict(left=s['left'], lam_static=ls, lam_follower=lf, f1=f1)); print(rows[-1], flush=True)
    cs = an.cases(b, hs2); env = a3.envelope3(b, cs); u, _ = a3.utilisation(b, env)
    over = sorted({b.meta[i]['group'] for i in np.where(u > 1.0)[0]})
    out = dict(source=path, ratio=ratio, rows=rows, u_max=float(u.max()), groups_over=over)
    (H.parent / 'results' / 'p3_closure' / f"{d['tag']}_resize_check.json").write_text(json.dumps(out, indent=1, default=float))
    print('u_max', round(float(u.max()), 3), 'over', over)


if __name__ == '__main__':
    main(sys.argv[1], *(float(a) for a in sys.argv[2:]))
