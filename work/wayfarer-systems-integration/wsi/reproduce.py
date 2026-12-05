"""WSI closeout step 1: reproduce the PSA lead (D_byp_ring_HM_lead, PSA dd6b3dd) on the committed WSI-0.1 configuration: rebuild the FE
model from the saved sections, recompute stability (static and follower, three depletion states), f1 and strength utilisation.

    python3 work/wayfarer-systems-integration/wsi/reproduce.py [tag]     # -> results/final/reproduce_<tag>.json
"""
import json
import sys
import time

import common  # noqa: F401  (paths)
from common import PSA, R
import analysis as an
import analysis3 as a3
import closure3 as c3
import failsafe3 as fs3


def main(tag='D_byp_ring_HM_lead'):
    t0 = time.time(); path = PSA/f'results/p3_closure/{tag}.json'
    d, b, hs = fs3.load(path, 3); b.attach(hs[0]['cfg']['bodies'])
    st = c3.sweep(b, hs, print); f1 = {}
    for s in hs:
        b.attach(s['cfg']['bodies']); f1[f"{s['left']:.1f}"] = c3.first_mode(b)[0]
    cs = an.cases(b, hs); env = a3.envelope3(b, cs); u, _ = a3.utilisation(b, env)
    jt, _ = an.joints(b, env); sm = b.structure_mass()[0]/1e3
    out = dict(tag=tag, source=hs[0]['cfg']['id'], members_t=sm, joints_t=jt/1e3, structure_t=sm+jt/1e3, saved_structure_t=d['structure_t'],
               stability=[{k: v for k, v in r.items() if k != 'mode'} for r in st], saved_stability=d['stability'], f1_Hz=f1, saved_f1_Hz=d['f1_Hz'],
               max_utilisation=float(u.max()), failing=sorted({b.meta[i]['group'] for i in range(len(u)) if u[i] > 1.0}), seconds=time.time()-t0)
    (R/'final'/f'reproduce_{tag}.json').write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({k: v for k, v in out.items() if k not in ('stability', 'saved_stability')}, default=float))
    print('lam', [(r['left'], r['case'], round(r['lam'], 3)) for r in out['stability']])


if __name__ == '__main__':
    main(*sys.argv[1:])
