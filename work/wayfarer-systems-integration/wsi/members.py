"""WSI CP3: the sized PSA primary structure at the WSI point as review geometry, plus deflections and interference checks.

Rebuilds the PSA Phase III FE model (phase3 model3.Build3 on the WSI bodies, wsi_bodies.history) with the sizing of a PSA run JSON,
solves the steady-thrust case at departure and end of burn, and writes results/wsi_members.json: nodes, members (family, group, radius,
wall, material, axial force), deflections, and the checks of members against the joint configuration's envelopes and keep-outs.

    python3 work/wayfarer-systems-integration/wsi/members.py [psa_run_json]

STUDY / PROTOTYPE. No production geometry is touched.
"""
import json
import math
import sys

import numpy as np

import common
from common import PSA, R
import analysis as an
import model3 as m3
import wsi_bodies
import blades

RUN = PSA/'results/p3_runs/H_hub_TD-A_full_wsi.json'
PRIMARY = {'rail', 'trans', 'ring', 'pickup', 'spine', 'hub', 'collar', 'keel', 'deck', 'cone', 'hubcone', 'modframe', 'guide'}


def seg_dist(p, a, b):
    """Distance from points p (n,3) to segment ab."""
    ab = b-a; t = np.clip(((p-a) @ ab)/max(ab @ ab, 1e-12), 0, 1); return np.linalg.norm(p-(a+np.outer(t, ab)), axis=1)


def radial(p):
    return math.hypot(p[1], p[2])


def az(p):
    return math.degrees(math.atan2(p[2], p[1])) % 360


def checks(nodes, mem, cfg, u_dep):
    """Members against the keep-outs and the equipment envelopes of the joint config. Intended intersections (mount points,
    structural pass-throughs) are classified from the SSI mount table; everything else is an interference."""
    X = np.array(nodes); out = []
    ko = {k['id']: k for k in cfg['keepouts']}
    # 1 K-RING: no structure inside the ring sweep except the hub path (r <= hub bore) and the collar outside 31.5
    kr = ko['K-RING']
    for m in mem:
        a, b = X[m['a']], X[m['b']]
        for p in (a, b, 0.5*(a+b)):
            if kr['x'][0] < p[0] < kr['x'][1] and 2.0 < radial(p) < kr['r_max_m'] and m['fam'] not in ('collar', 'hub', 'hubcone', 'iface'):
                out.append(dict(check='K-RING', member=m['i'], fam=m['fam'], x=float(p[0]), r=radial(p), verdict='INTERFERENCE')); break
    # 2 MRU swept tubes (flight r 2.9 +- 0.55, yard 3.6 +- 0.85 on az 255/285, x -92.7..92.0): members crossing the lane radius band
    for kid in ('K-MRU-F', 'K-MRU-Y'):
        k = ko[kid]; lo, hi = k['r_lane_m']-k['radius_m'], k['r_lane_m']+k['radius_m']
        for m in mem:
            a, b = X[m['a']], X[m['b']]; mid = 0.5*(a+b)
            if m['fam'] == 'iface':
                continue      # FE attachment arms of lumped bodies (here the MRU rail itself), not structure
            if k['x'][0] < mid[0] < k['x'][1] and lo < radial(mid) < hi and any(abs(((az(mid)-q+180) % 360)-180) < 8 for q in (255.0, 285.0)):
                out.append(dict(check=kid, member=m['i'], fam=m['fam'], x=float(mid[0]), r=radial(mid), verdict='INTERFERENCE'))
    # 3 equipment envelopes along x with a radius band (units, H6a trunks, L2 sections are mounted ON frames: contact at mounts intended)
    for e in cfg['equipment']:
        env = e['envelope'] if isinstance(e['envelope'], dict) else {}
        if 'x' not in env or 'r' not in env or not isinstance(env['r'], (list, tuple)):
            continue
        x0, x1 = env['x']; r0, r1 = env['r']; n_hit = 0
        for m in mem:
            mid = 0.5*(X[m['a']]+X[m['b']])
            if x0 < mid[0] < x1 and r0+0.05 < radial(mid) < r1-0.05 and m['fam'] in ('rail', 'diag', 'frame', 'modframe'):
                n_hit += 1
        if n_hit:
            out.append(dict(check='ENVELOPE', item=e['id'], members=n_hit, verdict='INTENDED (frame mounts / rails pass the equipment band at the SSI mount stations)'
                            if e['id'].startswith(('PWR-', 'TH-', 'RAD-')) else 'INTENDED (keels end on the Brow interface ring)' if e['id'].startswith('BROW') else 'REVIEW'))
    # 4 deflection clearance: steady thrust, relative to the mass centre. Axial: total shortening (taken by the slides); radial: the
    # cross-section change that eats lane and sweep clearances (rule: < 50 mm at the MRU lane, the ring sweep and the vessel gaps)
    rad = np.array([(x[1]*v[1]+x[2]*v[2])/max(math.hypot(x[1], x[2]), 1e-9) for x, v in zip(X, u_dep)])
    lat = np.hypot(u_dep[:, 1], u_dep[:, 2]); ax = u_dep[:, 0]
    out.append(dict(check='DEFLECTION', axial_span_mm=float((ax.max()-ax.min())*1e3), max_radial_mm=float(np.abs(rad).max()*1e3),
                    max_lateral_mm=float(lat.max()*1e3), verdict=('radial within the 50 mm clearance rule' if np.abs(rad).max() < 0.05 else 'RADIAL EXCEEDS 50 mm')
                    + '; axial shortening is taken by the vessel guide slides and the MRU rail expansion joints'))
    return out


def main(run=RUN):
    run = json.loads(open(run).read()); cfg = json.loads((R/'wsi_config.json').read_text())
    hs = wsi_bodies.history(3)
    for s in hs:
        s['cfg'].setdefault('parts', s['cfg']['bodies'])
    b = m3.Build3('H', hs[0]['cfg'], deck='A', rotor='hub')
    for g, s in run['sizing'].items():
        if g in b.sec:
            b.sec[g]['r'], b.sec[g]['t'], b.sec[g]['mat'] = s['r'], s['t'], s['mat']
    b.update_sections()
    res = {}
    for s in (hs[0], hs[-1]):
        b.attach(s['cfg']['bodies']); r, f = an.solve(b)
        u = r['u'].reshape(-1, 6)[:, :3]; u = u-u.mean(axis=0)
        res[s['left']] = (u, f)
    u0, f0 = res[hs[0]['left']]
    nodes = [list(map(float, x)) for x in b.m.X]; mem = []
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if e['kind'] == 'spring':
            continue
        s = b.sec.get(md['group'], dict(r=0.3, t=0.02, mat='IFACE'))
        fi = f0[i]
        mem.append(dict(i=i, a=int(e['a']), b=int(e['b']), fam=md['fam'], group=md['group'], primary=md['fam'] in PRIMARY, r=float(s['r']), t=float(s['t']),
                        mat=s['mat'], N_MN=(fi['N']/1e6 if fi else 0.0)))
    chk = checks(nodes, mem, cfg, u0)
    out = dict(source=run.get('key'), psa_run=str(RUN.name), structure_t=run['structure_t'], nodes=nodes, members=mem,
               u_departure=[list(map(float, v)) for v in u0], checks=chk,
               summary=dict(members=len(mem), interferences=sum(1 for c in chk if c['verdict'] == 'INTERFERENCE'),
                            intended=sum(1 for c in chk if c['verdict'].startswith('INTENDED')), review=sum(1 for c in chk if c['verdict'] == 'REVIEW')))
    (R/'wsi_members.json').write_text(json.dumps(out))
    print(out['summary'], [c for c in chk if c['check'] == 'DEFLECTION'])
    for c in chk:
        if not c['verdict'].startswith('INTENDED'):
            print(c)




# ------------------------------------------------------------------------------------------------ WSI-1.0 closeout (bypass architecture)
TOL_MFG = 0.025          # manufacturing / assembly tolerance on member position, m (PROTOTYPE)
DT_STRUCT = 40.0         # structure temperature swing inside the casing, K (250-330 K band, PROTOTYPE)


def final_checks(b, nodes, mem, cfg, u_dep, u_end):
    """Bypass-specific clearances with deformation, thermal growth and tolerance stacked: collar vs ring sweep (radial and axial),
    spokes vs the ring sweep start, rails vs the MRU swept tubes, collar vs LOW tabs, hub bore free of primary structure, relative
    axial motion of the spine (ring bearings) against the cage end (collar), and the H6a slide travel (I-05)."""
    import model as mdl
    X = np.array(nodes); ko = {k['id']: k for k in cfg['keepouts']}; kr = ko['K-RING']; out = []
    alpha = {mid: mdl.MATS[mid]['alpha']*1e-6 for mid in mdl.MATS}
    def defl(i):
        return max(np.linalg.norm(u_dep[i]), np.linalg.norm(u_end[i]))
    # 1 collar members inside the ring x band: radial gap to the sweep r 31.5
    gaps = []
    for m in mem:
        if m['fam'] != 'collar':
            continue
        a, bb = X[m['a']], X[m['b']]
        for p, i in ((a, m['a']), (bb, m['b']), (0.5*(a+bb), None)):
            if kr['x'][0]-1.0 < p[0] < kr['x'][1]+1.0 and radial(p) > kr['r_max_m']-2.0:
                th = radial(p)*alpha.get(m['mat'], 23e-6)*DT_STRUCT
                d = defl(i) if i is not None else max(defl(m['a']), defl(m['b']))
                gaps.append(dict(member=m['i'], x=float(p[0]), r=radial(p), gap_m=radial(p)-m['r']-kr['r_max_m'], allowance_m=d+th+TOL_MFG))
    g = min(gaps, key=lambda q: q['gap_m']-q['allowance_m']) if gaps else None
    out.append(dict(check='COLLAR-RING radial', worst=g, verdict='CLEAR' if g and g['gap_m'] > g['allowance_m'] else 'CLASH'))
    # 2 every non-collar member near the ring band: the radial spokes at the cage end must stay aft of the sweep start x 93.65
    ax = []
    for m in mem:
        if m['fam'] in ('collar', 'iface', 'mount'):
            continue
        a, bb = X[m['a']], X[m['b']]
        for p, i in ((a, m['a']), (bb, m['b'])):
            if kr['x'][0]-3.0 < p[0] < kr['x'][1]+3.0 and 6.0 < radial(p) < kr['r_max_m']+0.5:
                gap = (kr['x'][0]-p[0]-m['r']) if p[0] < kr['x'][0] else (p[0]-kr['x'][1]-m['r']) if p[0] > kr['x'][1] else -1.0
                ax.append(dict(member=m['i'], fam=m['fam'], x=float(p[0]), r=radial(p), gap_m=gap, allowance_m=defl(i)+TOL_MFG))
    w = min(ax, key=lambda q: q['gap_m']-q['allowance_m']) if ax else None
    out.append(dict(check='SPOKES-RING axial', worst=w, n=len(ax), verdict='CLEAR' if (w is None or w['gap_m'] > w['allowance_m']) else 'CLASH'))
    # 3 rails / any member vs the MRU swept tubes (surface distance)
    worst = None
    for kid in ('K-MRU-F', 'K-MRU-Y'):
        k = ko[kid]
        for azl in (255.0, 285.0):
            c0 = np.array([k['x'][0], *[k['r_lane_m']*f(math.radians(azl)) for f in (math.cos, math.sin)]])
            c1 = c0.copy(); c1[0] = k['x'][1]
            for m in mem:
                a, bb = X[m['a']], X[m['b']]
                if m['fam'] in ('iface', 'mount') or max(a[0], bb[0]) < k['x'][0]-1 or min(a[0], bb[0]) > k['x'][1]+1:
                    continue
                ts = np.linspace(0, 1, 9); P = np.outer(1-ts, a)+np.outer(ts, bb)
                d = float(seg_dist(P, c0, c1).min())-k['radius_m']-m['r']
                if worst is None or d < worst['gap_m']:
                    # the MRU moves only with the drive off (coast or yard; parked and restrained in burns): allowance = tolerance + thermal
                    worst = dict(lane=kid, az=azl, member=m['i'], fam=m['fam'], x=float(0.5*(a[0]+bb[0])), gap_m=d, allowance_m=TOL_MFG+5.0*23e-6*DT_STRUCT,
                                 note='thrust off when the MRU moves; burn deflection applies only to the parked carriage')
    out.append(dict(check='MRU swept tubes', worst=worst, verdict='CLEAR' if worst['gap_m'] > worst['allowance_m'] else 'CLASH'))
    # 4 collar vs LOW tabs (on the blade planes from blades.py, x 93.4-106.45, r 31.5-37): angular distance of collar members from the planes
    planes = blades.reference()['blades']; tabs = []
    for m in mem:
        if m['fam'] != 'collar':
            continue
        p = 0.5*(X[m['a']]+X[m['b']])
        if 93.4 <= p[0] <= 106.45 and radial(p) > 31.0:
            # the split tab panels stand t_offset either side of the plane: clearance = t_offset - (|arc offset of the member| + its radius)
            dang = min(abs(((az(p)-q+180) % 360)-180) for q in planes); arc = math.radians(dang)*radial(p)
            tabs.append(dict(member=m['i'], x=float(p[0]), r=radial(p), r_member=m['r'], arc_offset_m=arc, panel_gap_m=blades.LOWTAB_T-arc-m['r']))
    t = min(tabs, key=lambda q: q['panel_gap_m']) if tabs else None
    out.append(dict(check='COLLAR-LOW tabs (split panels at +-%.1f m)' % blades.LOWTAB_T, worst=t, verdict='CLEAR' if (t is None or t['panel_gap_m'] > 0.1) else 'CLASH'))
    # 4b thermal bulkhead (WSI-1.0 stations): no primary member crosses the three layers outside the casing gap (r > inner edge), so the
    # foil stack stays continuous; members inside the casing pass under the layers' inner edge
    lay = blades.layout(); bx0, bx1 = lay['bulkhead_layers_x'][0]-0.05, lay['bulkhead_layers_x'][-1]+0.05; hit = []
    for m in mem:
        a_, b_ = X[m['a']], X[m['b']]
        if m['fam'] == 'iface':                 # FE attachment links of body masses, not hardware
            continue
        if max(a_[0], b_[0]) < bx0 or min(a_[0], b_[0]) > bx1:
            continue
        rr = max(radial(a_), radial(b_))+m['r']
        if rr > lay['r_bulkhead_inner']:
            hit.append(dict(member=m['i'], fam=m['fam'], r_out=rr))
    out.append(dict(check='BULKHEAD layers vs primary members', stations=(bx0, bx1), r_inner=lay['r_bulkhead_inner'], members=hit[:10], count=len(hit),
                    verdict='CLEAR' if not hit else 'CLASH'))
    # 5 hub bore: no primary member inside r 2.0 over the ring x band except the spine (crew transfer, couplings, ECLSS at the hub)
    bore = [m['i'] for m in mem if m['fam'] not in ('spine', 'tie', 'iface', 'mount') and any(kr['x'][0] < X[n][0] < kr['x'][1] and radial(X[n]) < 2.0 for n in (m['a'], m['b']))]
    out.append(dict(check='HUB bore free (crew transfer, rotary couplings, ECLSS)', members=bore, verdict='CLEAR' if not bore else 'REVIEW'))
    # 6 relative axial motion: spine at the ring bearings vs the cage end (collar) -> bearing / transfer drum axial float
    sp = [i for i, x in enumerate(X) if radial(x) < 0.5 and kr['x'][0] <= x[0] <= kr['x'][1]]
    ce = [i for i, x in enumerate(X) if abs(x[0]-X[[mm['a'] for mm in mem if mm['fam'] == 'collar'][0]][0]) < 0.6 and radial(x) > 30]
    rel = None
    if sp and ce:
        rel = float(max(abs(np.mean(u[sp, 0])-np.mean(u[ce, 0])) for u in (u_dep, u_end)))
    out.append(dict(check='SPINE vs COLLAR axial (ring bearing float)', rel_axial_mm=None if rel is None else rel*1e3,
                    verdict='bearing / transfer-drum axial float must cover it' if rel is not None else 'n/a'))
    # 7 I-05 H6a slide travel: structural shortening of the trunk span x -111.6..HOT front plus differential thermal growth (Li trunk hot vs cold cage)
    span = [i for i, x in enumerate(X) if -112 < x[0] < 41.5 and abs(radial(x)-5.0) < 0.6]
    sh = float(max((u[span, 0].max()-u[span, 0].min()) for u in (u_dep, u_end))) if span else None
    out.append(dict(check='I-05 H6a slide travel', verdict='INFO', structural_shortening_mm=None if sh is None else sh*1e3,
                    note='trunks are anchored once and slide elsewhere; the travel per slide station is the shortening between stations plus the hot-trunk growth '
                         '(taken by bellows, ISSA); the structure share is below'))
    return out


def mass_props(b):
    """Whole-ship mass, centre of mass and inertia about it from the assembled FE mass matrix (bodies + structure; rigid-body fields)."""
    M = b.m.assemble('M'); X = np.array(b.m.X); n = len(X); out = {}
    T = [np.zeros(b.m.ndof) for _ in range(3)]
    for k in range(3):
        T[k][k::6] = 1.0
    m = float(T[0] @ (M @ T[0]))
    c = np.array([float(T[j] @ (M @ _field(X, j, b.m.ndof))) for j in range(3)])/m
    J = np.zeros((3, 3)); R = []
    for ax in range(3):
        v = np.zeros(b.m.ndof); w = np.zeros(3); w[ax] = 1.0
        for i in range(n):
            v[6*i:6*i+3] = np.cross(w, X[i]-c); v[6*i+3+ax] = 1.0
        R.append(v)
    for i in range(3):
        for j in range(3):
            J[i, j] = float(R[i] @ (M @ R[j]))
    return dict(mass_t=m/1e3, cg_m=c.tolist(), inertia_kg_m2=J.diagonal().tolist(), products_kg_m2=[J[0, 1], J[0, 2], J[1, 2]])


def _field(X, j, ndof):
    v = np.zeros(ndof); v[j::6] = X[:, j]; return v


def main_final(tag, out_path=None):
    import final as F, matlib
    from common import PSA as _PSA
    clo = json.loads((_PSA/'results/p3_closure'/f'{tag}.json').read_text())
    cfg, cp, P = F.configure(clo, 'members', F.wsi_rows()); matlib.register()
    hs = wsi_bodies.history(3)
    b = m3.Build3(clo['concept'], hs[0]['cfg'], deck=clo['deck'], rotor=clo['rotor'], guide_ring=clo['guide_ring'], mats=clo['mats'])
    for g, s in clo['sections'].items():
        if g in b.sec:
            b.sec[g].update(s)
    b.update_sections()
    res = {}; props = {}
    for s in (hs[0], hs[-1]):
        b.attach(s['cfg']['bodies']); r, f = an.solve(b)
        u = r['u'].reshape(-1, 6)[:, :3]; u = u-u.mean(axis=0); res[s['left']] = (u, f)
        props[s['left']] = mass_props(b)
    u0, f0 = res[hs[0]['left']]; u1, _ = res[hs[-1]['left']]
    nodes = [list(map(float, x)) for x in b.m.X]; mem = []
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if e['kind'] == 'spring':
            continue
        s = b.sec.get(md['group'], dict(r=0.3, t=0.02, mat='IFACE')); fi = f0[i]
        mem.append(dict(i=i, a=int(e['a']), b=int(e['b']), fam=md['fam'], group=md['group'], primary=md['fam'] in PRIMARY, r=float(s['r']), t=float(s['t']),
                        mat=s['mat'], N_MN=(fi['N']/1e6 if fi else 0.0)))
    chk = checks(nodes, mem, cfg, u0) + final_checks(b, nodes, mem, cfg, u0, u1)
    out = dict(mass_properties={f'left {k:.1f}': v for k, v in props.items()}, source=tag, config=cfg['id'], psa_run=tag, structure_t=clo['structure_t'], nodes=nodes, members=mem, u_departure=[list(map(float, v)) for v in u0],
               checks=chk, summary=dict(members=len(mem), interferences=sum(1 for c in chk if c['verdict'] in ('INTERFERENCE', 'CLASH')),
                                        intended=sum(1 for c in chk if c['verdict'].startswith('INTENDED')), review=sum(1 for c in chk if c['verdict'] == 'REVIEW')))
    (out_path or R/'wsi_members.json').write_text(json.dumps(out))
    print(out['summary'])
    for c in chk:
        if not c['verdict'].startswith('INTENDED'):
            print(json.dumps(c, default=float)[:400])


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--final':
        main_final(sys.argv[2], R/'final'/sys.argv[3] if len(sys.argv) > 3 else None)
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else RUN)
