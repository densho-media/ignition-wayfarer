"""R3: explicit fitting stiffness, not only mass.

Phase IV.2 sized every primary fitting (joints4: clevis lug or preloaded flange, whichever is lighter, plus a Ti sleeve on CFRP
tubes) and Phase IV.3 found that a uniform 10 % joint compliance costs 10 % of lambda. The robust target (lambda >= 2.2, f1 >= 0.105)
covers exactly that 10 %. Here the compliance of each fitting is estimated from its own geometry and put into the stability and
modal checks member by member, so the 10 % allowance becomes a checked number or a requirement:

  lug     pin in double shear: Huth's fastener-joint compliance (metallic, bolted: a = 2/3, b = 3.0, n = 2 shear planes) on the
          joints4 lug (tang t, clevis plates t/2, pin D), all Ti-6Al-4V;
  flange  preloaded flange pair in compression: two rings of width w and thickness 1.2 d bearing over the circumference; the bolts
          only matter in tension, which the compression members do not see at operating thrust;
  sleeve  CFRP tubes: the adhesive layer of the bonded Ti sleeve as a shear-lag spring over its characteristic length (G 1 GPa,
          0.25 mm, joints4 constants); metal tubes are welded, no added compliance.

Per element: k_eff = 1/(L/EA + c_end_a + c_end_b), applied as a modulus factor on EA and EI (the end rotation is not computed;
the same factor is used). Ends at a node with two or more members are fittings (joints4 rule). Cases: as sized by joints4 (the
mass-optimal kind), all flanges, all lugs, and the uniform 10 % / 20 % references. Slip (pin clearance) is a dead band at load
reversal, not a stiffness at thrust, and is reported as a requirement only.

    PSA_ROOT=... python3 r3_fittings.py <closure json>
"""
import copy
import json
import math
import sys
import time

import numpy as np

import _psa
from _psa import an

sys.argv = sys.argv[:1] + [a for a in sys.argv[1:]]
import analysis3 as a3  # noqa: E402
import closure3 as c3  # noqa: E402
import joints4 as j4  # noqa: E402

E_TI = 114e9
MIX_SHARE = 0.10        # an end pair whose lug would add more than 10 % of the member's axial compliance gets a flange
PRIM = j4.PRIMARY


def c_lug(P):
    D, t, W, m, gov = j4.lug(P)
    t1, t2, n = t, t/2, 2
    return ((t1+t2)/(2*D))**(2/3)*(3.0/n)*(1/(t1*E_TI)+1/(n*t2*E_TI)+1/(2*t1*E_TI)+1/(2*n*t2*E_TI))


def c_flange(Pt, Pc, r):
    fl = j4.flange(Pt, Pc, r)
    if not fl:
        return None
    m, d, nb = fl; C = 2*math.pi*r; w = max(5*d, Pc/(C*j4.FBRU)); tf = 1.2*d
    return 2*tf/(E_TI*C*w)


def c_sleeve(P, r, t, mat):
    if mat != 'CFRPHM':
        return 0.0
    sv = j4.sleeve(P, r, t, mat); E1t1 = 114e9*sv['ts']; E2t2 = 260e9*t
    lam = math.sqrt(j4.G_ADH/j4.T_ADH*(1/E1t1+1/E2t2))
    return 1.0/(j4.G_ADH/j4.T_ADH*2*math.pi*r/lam)


def evaluate(b, hs):
    r = {}
    for s in hs:
        b.attach(s['cfg']['bodies'])
        r[f"lam_static_{s['left']:.1f}"] = c3.crit(b, 0.0).get('lam'); r[f"lam_follower_{s['left']:.1f}"] = c3.crit(b, 1.0).get('lam')
        if s['left'] == 1.0:
            r['f1_Hz'] = c3.first_mode(b)[0]
    r['lam_min'] = min(v for k, v in r.items() if k.startswith('lam_') and v is not None)
    return r


def main(closure):
    t0 = time.time(); d, b, hs, st = _psa.load(closure)
    hs = [h for h in hs if h['left'] in (1.0, 0.5)]
    b.attach(hs[0]['cfg']['bodies']); cs = an.cases(b, hs); env = a3.envelope3(b, cs)
    X = np.array(b.m.X); deg = {}
    for e, md in zip(b.m.el, b.meta):
        if e['kind'] != 'spring' and md['fam'] in PRIM and md['group'] in b.sec:
            for n in (e['a'], e['b']):
                deg[n] = deg.get(n, 0)+1
    fac = {k: {} for k in ('as sized', 'all flanges', 'all lugs', 'flange where a lug exceeds 10 %')}; ratio = {k: [] for k in fac}; kinds = {}; nolug = []
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if e['kind'] == 'spring' or md['fam'] not in PRIM or md['group'] not in b.sec:
            continue
        s = b.sec[md['group']]; L = float(np.linalg.norm(X[e['a']]-X[e['b']]))
        Mr = env['M'][i]/max(s['r'], 0.03)*2; F = max(env['Nc'][i], env['Nt'][i])+env['M'][i]/max(s['r'], 0.03)
        Pu, Pt, Pc = j4.LF*F, j4.LF*(env['Nt'][i]+Mr), j4.LF*(env['Nc'][i]+Mr)
        if Pu <= 0 or L <= 0:
            continue
        ct = L/(e['mat']['E']*e['sec']['A']); nends = sum(1 for n in (e['a'], e['b']) if deg.get(n, 0) >= 2)
        cl = c_lug(Pu); cf = c_flange(Pt, Pc, s['r']); cs_ = c_sleeve(Pu, s['r'], s['t'], s['mat'])
        l1 = j4.lug(Pu); fl = j4.flange(Pt, Pc, s['r']); sized_flange = bool(fl and fl[0] < l1[3])
        if cf is None:
            nolug.append(md['group'])
        kinds[sized_flange] = kinds.get(sized_flange, 0)+1
        lug_share = nends*(cl+cs_)/(ct+nends*(cl+cs_))
        mix = cf if (cf is not None and lug_share > MIX_SHARE) else cl
        for k, cend in (('as sized', cf if sized_flange else cl), ('all flanges', cf if cf is not None else cl), ('all lugs', cl),
                        ('flange where a lug exceeds 10 %', mix)):
            c_end = nends*(cend+cs_); f_ = ct/(ct+c_end); fac[k][i] = f_; ratio[k].append((c_end/(ct+c_end), md['fam'], md['group']))
    rows = []; mats0 = copy.deepcopy([e['mat'] for e in b.m.el])

    def reset():
        for e, m in zip(b.m.el, mats0):
            e['mat'] = m
    cases = [('nominal (rigid fittings)', None), ('uniform 10 % (robust allowance)', 'u10'), ('uniform 20 %', 'u20')] + [(k, k) for k in fac]
    for name, key in cases:
        reset()
        for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
            if e['kind'] == 'spring' or md['fam'] not in PRIM or md['group'] not in b.sec:
                continue
            k = 0.9 if key == 'u10' else 0.8 if key == 'u20' else (fac[key].get(i, 1.0) if key else 1.0)
            if k != 1.0:
                e['mat'] = dict(e['mat'], E=e['mat']['E']*k, G=e['mat']['G']*k)
        r = evaluate(b, hs); r['case'] = name
        if key in fac:
            c = np.array([q[0] for q in ratio[key]]); r['compliance_share'] = dict(mean=float(c.mean()), p50=float(np.median(c)), p90=float(np.percentile(c, 90)), max=float(c.max()))
            by = {}
            for q, fam, g in ratio[key]:
                by.setdefault(fam, []).append(q)
            r['compliance_share_by_family_mean'] = {k: float(np.mean(v)) for k, v in sorted(by.items())}
            gq = {}
            for q, fam, g in ratio[key]:
                gq[g] = max(gq.get(g, 0.0), q)
            r['softest_groups'] = sorted(gq.items(), key=lambda kv: -kv[1])[:12]
            if key == 'all flanges':
                r['lug_fallback_groups'] = sorted(set(nolug))
        rows.append(r)
        print(f"{name:34s} lam_min {r['lam_min']:.3f}  f1 {r['f1_Hz']:.4f} Hz  {r.get('compliance_share', '')} {r.get('softest_groups', [])[:6]}", flush=True)
    reset()
    out = dict(provenance=st, method=__doc__.split('\n\n')[1], sized_kinds=dict(flange=kinds.get(True, 0), lug=kinds.get(False, 0)), rows=rows,
               lug_fallback_groups=sorted(set(nolug)), seconds=time.time()-t0)
    f_ = _psa.OUT/f"r3_fittings_{d['tag']}.json"; f_.write_text(json.dumps(out, indent=1, default=float)); print('wrote', f_)


if __name__ == '__main__':
    main(sys.argv[1])
