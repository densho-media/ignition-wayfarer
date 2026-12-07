"""R3 fitting mass when the stiffness requirement picks the joint kind (mixed: a flange wherever a lug would add more than 10 % of the member's axial compliance, the
r3_fittings 'flange where a lug exceeds 10 %' case).

joints4 takes the lighter of a clevis lug and a preloaded flange at every member end. r3_fittings.py shows that pinned lugs on the
primary members are too compliant. This recomputes the joints4 totals with the flange forced wherever the bolt circle can hold it
(lug only where it cannot), single and split, plus the sleeves, and reports the increment over the generic joint line that the
closure already carries (members + generic joints), i.e. the mass to book once as R3.

    PSA_ROOT=... python3 r3_mass.py <closure json>
"""
import json
import sys
import time

import _psa
from _psa import an

import analysis3 as a3  # noqa: E402
import joints4 as j4  # noqa: E402
import numpy as np  # noqa: E402
import r3_fittings as r3f  # noqa: E402


def main(closure):
    t0 = time.time(); d, b, hs, st = _psa.load(closure)
    b.attach(hs[0]['cfg']['bodies']); cs = an.cases(b, hs); env = a3.envelope3(b, cs)
    gen_t, _ = an.joints(b, env)
    ends = {}; X = np.array(b.m.X); deg = {}
    for e, md in zip(b.m.el, b.meta):
        if e['kind'] != 'spring' and md['fam'] in j4.PRIMARY and md['group'] in b.sec:
            for n in (e['a'], e['b']):
                deg[n] = deg.get(n, 0)+1
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if e['kind'] == 'spring' or md['fam'] not in j4.PRIMARY or md['group'] not in b.sec:
            continue
        s = b.sec[md['group']]; Mr = env['M'][i]/max(s['r'], 0.03)*2; F = max(env['Nc'][i], env['Nt'][i])+env['M'][i]/max(s['r'], 0.03)
        Pu = j4.LF*F; L = float(np.linalg.norm(X[e['a']]-X[e['b']])); ct = L/(e['mat']['E']*e['sec']['A']) if L > 0 else 1.0
        nends = sum(1 for n in (e['a'], e['b']) if deg.get(n, 0) >= 2); need = False
        if Pu > 0:
            cl = r3f.c_lug(Pu); cs_ = r3f.c_sleeve(Pu, s['r'], s['t'], s['mat'])
            need = nends*(cl+cs_)/(ct+nends*(cl+cs_)) > r3f.MIX_SHARE
        for n in (e['a'], e['b']):
            ends.setdefault(n, []).append(dict(need_flange=need, Pu=Pu, Pt=j4.LF*(env['Nt'][i]+Mr), Pc=j4.LF*(env['Nc'][i]+Mr), r=s['r'], t=s['t'], mat=s['mat'], fam=md['fam']))
    tot = dict(opt_single=0.0, opt_split=0.0, flange_single=0.0, flange_split=0.0, mixed_single=0.0, mixed_split=0.0, sleeves=0.0); nlug = 0; nfl = 0
    for n, lst in ends.items():
        if len(lst) < 2:
            continue
        acc = dict.fromkeys(tot, 0.0)
        for q in lst:
            if q['Pu'] <= 0:
                continue
            l1 = j4.lug(q['Pu']); l2 = j4.lug(max(q['Pu']/2, q['Pu']/j4.LF))
            fl = j4.flange(q['Pt'], q['Pc'], q['r']); fl2 = j4.flange(max(q['Pt']/2, q['Pt']/j4.LF), max(q['Pc']/2, q['Pc']/j4.LF), q['r'])
            acc['opt_single'] += min(l1[3], fl[0] if fl else 9e9); acc['opt_split'] += min(2*l2[3], 2*fl2[0] if fl2 else 9e9)
            acc['flange_single'] += fl[0] if fl else l1[3]; acc['flange_split'] += 2*fl2[0] if fl2 else 2*l2[3]
            acc['mixed_single'] += (fl[0] if fl else l1[3]) if q['need_flange'] else min(l1[3], fl[0] if fl else 9e9)
            acc['mixed_split'] += (2*fl2[0] if fl2 else 2*l2[3]) if q['need_flange'] else min(2*l2[3], 2*fl2[0] if fl2 else 9e9)
            acc['sleeves'] += j4.sleeve(q['Pu'], q['r'], q['t'], q['mat'])['m']
            nfl += bool(fl); nlug += not fl
        for k in tot:
            tot[k] += acc[k]*(1.5 if k != 'sleeves' else 1.0)        # node body 0.5 x lugs/flanges (joints4)
    t = {k: v/1e3 for k, v in tot.items()}; g = gen_t/1e3
    out = dict(provenance=st, method=__doc__.split('\n\n')[1], generic_joints_t=g, totals_t=t,
               r3_increment_t={k: t[k]+t['sleeves']-g for k in ('opt_single', 'opt_split', 'flange_single', 'flange_split', 'mixed_single', 'mixed_split')},
               ends_flange_possible=nfl, ends_lug_only=nlug, seconds=time.time()-t0)
    print(json.dumps({k: v for k, v in out.items() if k not in ('provenance', 'method')}, indent=1, default=float))
    f_ = _psa.OUT/f"r3_mass_{d['tag']}.json"; f_.write_text(json.dumps(out, indent=1, default=float)); print('wrote', f_)


if __name__ == '__main__':
    main(sys.argv[1])
