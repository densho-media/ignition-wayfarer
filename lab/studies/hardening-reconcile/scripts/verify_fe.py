"""Issue #22 step 2: verify the drawn production structure (this branch) with the archived PSA Phase IV FE tools. STUDY.

Cases (all at the released operating thrust in the snapshot, 21.77 MN; the PSA closure rules: robust lambda >= 2.2, f1 >= 0.105 Hz,
ultimate member utilisation <= 1, damaged lambda >= 1.35 after a rail-pair loss at X -55.25 / 0.75 / 56.75):
  main       main as drawn: it2 sections + SH geometry, SH-03 ring 30 mm, no collar fix (stability only: the documented limitation)
  prod       this branch: the hardened record's sections on the production hardening (full verification + bypass events)
  fda_s1     prod + the released Fiji Crown district: the 250 t drive package becomes the 1,100 t district (four engines, hub, cradles)
  fda_s2     fda_s1 + the FDA ledger rows that are not geometry (FORTRESS 1,061.5 t as non-structural core mass, HOT upgrade 493.4 t on
             the radiators, surge injection 50 t at the drive): departure 18,811 t, the FICTIONAL_PRODUCTION ship, as mass without stiffness

    PSA_ROOT=<psa worktree>/work/primary-structural-architecture python3 lab/studies/hardening-reconcile/scripts/verify_fe.py <branch commit> [cases]
Writes lab/studies/hardening-reconcile/results/verify_<case>.json."""
import copy, json, math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _prod_fe as P
import numpy as np
OUT = P.HERE/'results'; OUT.mkdir(exist_ok=True)
SNAP = P.PSA/'inputs/psa_input_WSI-1.1_it2_2026-12-04.json'
FDA = json.loads((P.REPO/'data/architecture/fiji_crown.json').read_text())['configurations']['FICTIONAL_PRODUCTION']


def fda_snapshot(level, noz_x):
    """The it2 body snapshot with the FDA production district (level 1) and its non-geometric ledger rows (level 2)."""
    S = json.loads(SNAP.read_text()); L = FDA['ledger']; W = FDA['wsi_substitution']
    eng = L['engine_t']*1e3; hub = (L['hub_t']+L['cradle_t'])*1e3
    # engine CG 13.8 m aft of the cartridge forward face (mass-weighted engine-frame stations of the per-engine ledger); the face sits on
    # the nozzle pickups (cradles on the thrust ring). Four engines on a 24 m square pitch: 16.97 m from the axis.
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
    m0 = sum(b['m'] for b in json.loads(SNAP.read_text())['states'][0]['bodies']); S['departure_t'] += (sum(b['m'] for b in S['states'][0]['bodies'])-m0)/1e3
    S['config_id'] = f"WSI-1.1 + FDA S{level}"
    p = P.PSA/f'inputs/psa_input_WSI-1.1_it2_FDA-S{level}.json'; p.write_text(json.dumps(S)); return p


def stability(b, hs):
    import closure3 as c3
    rows = []
    for s in hs:
        b.attach(s['cfg']['bodies'])
        rows.append(dict(left=s['left'], mass_t=s['M_kg']/1e3, lam_static=c3.crit(b, 0.0).get('lam'), lam_follower=c3.crit(b, 1.0).get('lam'),
                         f1_Hz=c3.first_mode(b)[0]))
    return rows


def bypass(b, hs):
    import bypass4 as bp, failsafe3 as fs
    hs2 = [hs[0], hs[-1]]; u0 = fs.intact_util(b, hs2); out = {}
    for x in (-55.25, 0.75, 56.75):
        sets, xs = bp.event_sets(b, x); rows = []
        for off, nm in sets:
            r, ratio = bp.damaged(b, off, hs2, u0)
            rows.append(dict(event=nm, members=len(off), lam=min(q['lam'] for q in r), over=sum(q['over'] for q in r)))
        out[str(x)] = dict(station=xs, events=len(rows), lam_dmg_min=min(r['lam'] for r in rows), overloads=sum(r['over'] for r in rows),
                           worst=min(rows, key=lambda r: r['lam']))
    return out


def run(ref, case):
    t0 = time.time(); snap = None
    if case.startswith('fda'):
        import case3 as cs3
        _, b0, _, _, _ = P.load(ref, tag='probe'); noz = float(np.mean([b0.m.X[n][0] for n in b0.noz]))
        snap = fda_snapshot(int(case[-1]), noz)
    d, b, hs, info, cp = P.load(ref, snapshot=snap, tag=case)
    if case == 'main':
        it2 = json.loads((P.PSA/'results/p3_closure/P4_WSI11i2_robust_byp.json').read_text())['sections']
        for g in ('collar:18', 'collar:19', 'collar:20', 'deck:15-b4', 'frame:16'):
            b.sec[g].update(r=it2[g]['r'], t=it2[g]['t'])
        for g in ('diag:16-hp', 'keel:17-hp'):
            base = g[:-3]; b.sec[g].update(r=it2[base]['r'], t=it2[base]['t'])
        b.sec['hard:SH-03'].update(t=0.030); b.update_sections()
    res = dict(case=case, ref=ref, closure=cp.name, snapshot=str(snap or SNAP.name), thrust_MN=hs[0]['cfg']['thrust']/1e6,
               dx=info['dx'], sections_match_production=info['sections_match'] if case != 'main' else 'main sections (it2) by construction',
               members_t=b.structure_mass()[0]/1e3, stability=stability(b, hs if case != 'main' else hs[:1]))
    if case != 'main':
        import handoff3 as h3
        b.attach(hs[0]['cfg']['bodies']); V, env, u = h3.verify(b, hs, d)
        res['verification'] = V; res['verification_ok'] = all(v.get('ok') for v in V.values())
        T = res['thrust_MN']; um = V['member_utilisation']['max']; lm = min(min(r['lam_static'], r['lam_follower']) for r in res['stability'])
        res['production_overrides'] = info.get('production_overrides', {})
        # linear: member forces scale with thrust for a fixed mass distribution (fortress-wsi method); ultimate factors are inside the check
        res['thrust_limit_MN'] = dict(strength=T/um, governing=V['member_utilisation']['governing'], robust_lambda_2_2=lm*T/2.2,
                                      note='at this mass distribution; above it the structure needs re-sizing or Fortress-F')
    if case == 'prod':
        res['bypass'] = bypass(b, hs)
    res['seconds'] = time.time()-t0
    (OUT/f'verify_{case}.json').write_text(json.dumps(res, indent=1, default=float))
    s = res['stability']
    print(case, 'members', round(res['members_t'], 1), 'lam min', round(min(min(r['lam_static'], r['lam_follower']) for r in s), 3),
          'f1 full', round(s[0]['f1_Hz'], 4), 'ok', res.get('verification_ok'), 'umax', res.get('verification', {}).get('member_utilisation', {}).get('max'), 'limits', res.get('thrust_limit_MN'), 'bypass', {k: round(v['lam_dmg_min'], 2) for k, v in res.get('bypass', {}).items()},
          f"{res['seconds']:.0f}s", flush=True)
    return res


if __name__ == '__main__':
    ref, cases = sys.argv[1], sys.argv[2:] or ['main', 'prod', 'fda_s1', 'fda_s2']
    if len(cases) == 1:
        run(ref, cases[0])
    else:                   # one case per process: harden4 caches the hardening and translates SH-09/10 member numbers in place
        import subprocess
        for c in cases:
            subprocess.run([sys.executable, __file__, ref, c], check=True)
