"""Issue #23: the hardened current-material WSI-1.1 structure and MAT2 under the released FDA propulsion configuration. STUDY.

Both closures run through the archived PSA Phase IV tools unchanged (d6c7861, archived in lab/studies/primary-structural-architecture,
hardening from WSI 53c7a74 pinned there), each on its own WSI-1.1 body snapshot with the FDA FICTIONAL_PRODUCTION masses substituted the same way
as issue #22 (lab/studies/hardening-reconcile/scripts/verify_fe.py, fda_snapshot):
  S1  the 250 t drive package becomes the 1,100 t Fiji Crown district (four engines on a 24 m pitch, hub and cradles)
  S2  S1 + the FDA ledger rows that are not geometry: FORTRESS 1,061.5 t (mass only, no stiffness credit), HOT upgrade 493.4 t, surge
      injection 50 t: the 18,811 t FICTIONAL_PRODUCTION ship as masses on the WSI-1.1 structure
Designs:
  CUR   P4_WSI11i2h_byp  the hardened current-material record that production draws since #22 (it2 snapshot)
  MAT2  P4_MAT2_WSI11h_byp  the MAT2 candidate of #20 (it3 snapshot; it3 differs from it2 by +55 t of tank inventory, +0.31 m farm)
At the released operating thrust in the snapshot (21.77 MN). Forces are linear in thrust at a fixed mass distribution, so the strength
and robust-lambda limits are reported as thrusts and compared with the FDA rating (46.1 MN plain, 0.25 g). A first-order strength
re-size to a target thrust scales every over-utilised group's area by its utilisation (axial members; buckling-governed shells need
more): an estimate of the structure a higher rating would need, not a closure.

    python3 lab/studies/mat2-integration/scripts/fe_fda.py <design> <S1|S2|S0>        # PSA_ROOT overrides the archive
Writes lab/studies/mat2-integration/results/fe_<design>_<case>.json and leaves the closure copy P23_<design>_<case>.json in the PSA
results for the archived r9_4 / transient4 runs."""
import copy, json, math, os, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; REPO = HERE.parents[2]
sys.path.insert(0, str(REPO/'lab'/'studies'/'primary-structural-architecture'))
import psa_env  # noqa: E402
PSA = psa_env.install()
for sub in ('phase2', 'phase3', 'phase4'):
    sys.path.insert(0, str(PSA/sub))
os.chdir(PSA)
import numpy as np  # noqa: E402
OUT = HERE/'results'; OUT.mkdir(exist_ok=True)
FDA = json.loads((REPO/'data/architecture/fiji_crown.json').read_text())['configurations']['FICTIONAL_PRODUCTION']
CLOSURE = dict(CUR='P4_WSI11i2h_byp.json', MAT2='P4_MAT2_WSI11h_byp.json')
T_FDA = FDA['operations']['rating']['plain_thrust_MN']


def fda_snapshot(src, level, noz_x, tag):
    """src body snapshot with the FDA production district (level 1) and its non-geometric ledger rows (level 2); #22 method."""
    S = json.loads(Path(src).read_text()); S0 = copy.deepcopy(S); L = FDA['ledger']; W = FDA['wsi_substitution']
    eng = L['engine_t']*1e3; hub = (L['hub_t']+L['cradle_t'])*1e3
    xc = noz_x-13.8; rr = 24.0/math.sqrt(2); own = eng*(3*5.0**2+31.0**2)/12
    Ixx = 4*eng*rr**2+4*eng*5.0**2/2; Iyy = 4*eng*rr**2/2+4*own
    for st in S['states']:
        B = st['bodies']; dp = next(b for b in B if b['name'] == 'drive_package')
        dp.update(name='Fiji Crown district (FDA production, 1,100 t)', m=4*eng+hub, c=[xc, 0.0, 0.0], I=[[Ixx, 0, 0], [0, Iyy, 0], [0, 0, Iyy]])
        if level >= 2:
            hot = next(b for b in B if b['name'].startswith('hot loop H6a')); hot['m'] += W['plus_hot_upgrade_t']*1e3
            line = next(b for b in B if b['name'] == 'operating_inventory')
            B.append(dict(copy.deepcopy(line), name='FORTRESS braced core (FDA ledger row; mass only, not stiffness)', m=W['plus_fortress_t']*1e3,
                          c=[(noz_x+S['farm_x'][0])/2, 0.0, 0.0], x=[noz_x+2.0, S['farm_x'][0]], I=[[0]*3]*3))
            dp['m'] += W['plus_surge_injection_t']*1e3
    m0 = sum(b['m'] for b in S0['states'][0]['bodies']); S['departure_t'] += (sum(b['m'] for b in S['states'][0]['bodies'])-m0)/1e3
    S['config_id'] = f"{S0['config_id']} + FDA S{level}"
    p = PSA/f'inputs/psa_input_{tag}.json'; p.write_text(json.dumps(S)); return p


def group_util(b, u):
    import closure3 as c3
    gm = c3.group_mass(b); gu = {}
    for i, md in enumerate(b.meta):
        if u[i] > 0 and md['fam'] not in ('iface', 'mount'):
            gu[md['group']] = max(gu.get(md['group'], 0.0), float(u[i]))
    return {g: dict(u=gu[g], m_t=gm.get(g, 0.0)/1e3) for g in gu}


def resize(gu, k):
    """First-order strength re-size for a thrust k x the analysed one: area x (u k) on every group with u k > 1."""
    rows = {g: v['m_t']*(v['u']*k-1) for g, v in gu.items() if v['u']*k > 1.0}
    return dict(factor=k, added_t=sum(rows.values()), groups=len(rows), top=sorted(rows.items(), key=lambda kv: -kv[1])[:8])


def run(design, case):
    import case3 as cs3, closure3 as c3, handoff3 as h3
    t0 = time.time()
    src = PSA/'results/p3_closure'/CLOSURE[design]; d = json.loads(src.read_text())
    tag = f'P23_{design}_{case}'
    if case != 'S0':
        _, b0, _, _ = cs3.load_case(str(src), None, None, None, {}, n=3)
        noz = float(np.mean([b0.m.X[n][0] for n in b0.noz]))
        snap = fda_snapshot(PSA.parent.parent/d['snapshot']['body_snapshot'] if not Path(d['snapshot']['body_snapshot']).is_absolute() else d['snapshot']['body_snapshot'],
                            int(case[-1]), noz, f'{design}_FDA-{case}')
        d = copy.deepcopy(d); d['snapshot'] = dict(d['snapshot'], body_snapshot=str(snap), read_from=None)
    d['tag'] = tag; p = PSA/'results/p3_closure'/f'{tag}.json'; p.write_text(json.dumps(d))
    d, b, hs, bkw = cs3.load_case(str(p), None, None, None, {}, n=3)
    rows = []
    for s in hs:
        b.attach(s['cfg']['bodies'])
        rows.append(dict(left=s['left'], mass_t=s['M_kg']/1e3, lam_static=c3.crit(b, 0.0).get('lam'), lam_follower=c3.crit(b, 1.0).get('lam'),
                         f1_Hz=c3.first_mode(b)[0]))
    b.attach(hs[0]['cfg']['bodies']); V, env, u = h3.verify(b, hs, d)
    T = hs[0]['cfg']['thrust']/1e6; um = V['member_utilisation']['max']; lm = min(min(r['lam_static'], r['lam_follower']) for r in rows)
    gu = group_util(b, u)
    res = dict(design=design, case=case, closure=CLOSURE[design], closure_copy=p.name, snapshot=d['snapshot']['body_snapshot'],
               thrust_MN=T, members_t=b.structure_mass()[0]/1e3, departure_fe_t=hs[0]['M_kg']/1e3+b.structure_mass()[0]/1e3,
               stability=rows, lam_min=lm, f1_full_Hz=rows[0]['f1_Hz'], f1_min_Hz=min(r['f1_Hz'] for r in rows),
               verification={k: {kk: vv for kk, vv in v.items() if kk not in ('rows', 'vessels')} for k, v in V.items()},
               verification_ok=all(v.get('ok') for v in V.values()),
               thrust_limit_MN=dict(strength=T/um, governing=V['member_utilisation']['governing'], robust_lambda_2_2=lm*T/2.2),
               fda_rating=dict(thrust_MN=T_FDA, utilisation=um*T_FDA/T, lam_min=lm*T/T_FDA, resize=resize(gu, T_FDA/T)),
               groups_over_0_8=sorted([(g, round(v['u'], 3)) for g, v in gu.items() if v['u'] > 0.8], key=lambda x: -x[1]),
               seconds=time.time()-t0)
    (OUT/f'fe_{design}_{case}.json').write_text(json.dumps(res, indent=1, default=float))
    print(design, case, 'lam', round(lm, 3), 'f1', round(rows[0]['f1_Hz'], 4), round(res['f1_min_Hz'], 4), 'umax', round(um, 3),
          V['member_utilisation']['governing'], 'limits', {k: (round(v, 1) if isinstance(v, float) else v) for k, v in res['thrust_limit_MN'].items()},
          'resize@FDA', round(res['fda_rating']['resize']['added_t'], 1), 'ok', res['verification_ok'], f"{res['seconds']:.0f}s", flush=True)
    return res


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2])
