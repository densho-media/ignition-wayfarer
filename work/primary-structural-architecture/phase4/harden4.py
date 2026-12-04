"""PSA Phase IV: the WSI-1.0 production hardening (data/architecture/structure_hardening.toml at a WSI commit) applied to the PSA FE
model, so PSA can re-verify it (WSI request 2026-12-03 21:00Z, item 3). STUDY / PROTOTYPE; reads WSI files at a fixed commit, writes none.

How: the closure's active members go through WSI's own hardened_members() (src/wayfarer/architecture.py at the same commit, run on the
PSA members in the production frame), and the result is mapped back onto the FE model:
  * members WSI leaves unchanged keep their element; clipped or repointed members are switched off and their surviving spans redrawn
    with the same group (section, material, sizing) between nodes at the new end points; added members (fam 'hard') get group
    'hard:<id>' with WSI's tube and material;
  * a cut end that WSI lands on an added ring or portal splits that ring member at the landing point (shared node);
  * a cut end with no landing within 1 m of its old end (SH-02, the annular collar on the spine wall) keeps the old node: the collar is
    a rigid offset of the same joint, so the FE topology does not change;
  * SH-07 (radial shift) moves the FE nodes before the other entries, as WSI applies it before them;
  * SH-01: the cone legs land on the spine wall at to_x; the spine is split there and each landing node is tied to it by a radial link
    with the Ti inner-frame tube (saddle + frame, hoop load). The frame circle itself is mass at the spine node;
  * SH-03: WSI states the alternative path as ring -> storm-shelter end bulkheads -> spine (bulkheads are a WSI row). Modelled as 24
    massless radial links per ring plane (Al-Li tube r 0.12 x 10 mm, a stand-in for the bulkhead disc) from the ring to the spine
    node of that plane; their forces are the bulkhead shear demand PSA reports;
  * SH-08: the station frame is drawn through the rail longerons: the rails are split at its X and the frame polygon runs through the
    rail nodes and WSI's circle points between them.
A body whose mount node is left as an island re-seats on the nearest surviving structural node (stiff spring, reported).

    used by case3.load_case when a closure carries "hardening": {"ref": <WSI commit>}
    python3 phase4/harden4.py <closure json> --ref 5a4d7c1 [--tag NAME]   # writes <tag>.json closure with the hardening record
"""
import argparse
import importlib.util
import json
import math
import subprocess
import sys
import tempfile
import types
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent/'phase3')); sys.path.insert(0, str(H.parent/'phase2'))
import fe  # noqa: E402
import model as mdl  # noqa: E402

REPO = H.parents[2]
DX = 67.38-93.5994            # WSI research frame -> production frame (the cone axis node, SH-01 from_x)
TOL = 2e-3
_CACHE = {}


def _git(ref, path):
    return subprocess.run(['git', '-C', str(REPO), 'show', f'{ref}:{path}'], capture_output=True, text=True, check=True).stdout


def wsi_module(ref):
    """WSI's architecture module and hardening TOML at ref (immutable), with only the member source replaced."""
    if ref in _CACHE:
        return _CACHE[ref]
    tmp = Path(tempfile.mkdtemp(prefix='wsi_hard_')); (tmp/'data'/'architecture').mkdir(parents=True)
    (tmp/'data'/'architecture'/'structure_hardening.toml').write_text(_git(ref, 'data/architecture/structure_hardening.toml'))
    src = tmp/'architecture_wsi.py'; src.write_text(_git(ref, 'src/wayfarer/architecture.py'))
    sys.modules.setdefault('layout', types.ModuleType('layout'))
    spec = importlib.util.spec_from_file_location('architecture_wsi', src); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    mod.ROOT = tmp; mod.enabled = lambda s: True
    import tomllib
    _CACHE[ref] = (mod, tomllib.loads((tmp/'data'/'architecture'/'structure_hardening.toml').read_text()))
    return _CACHE[ref]


def _key(p):
    return tuple(round(float(v), 3) for v in p)


def _r(p):
    return math.hypot(p[1], p[2])


def _split(b, i, x_or_p):
    """Split element i at a point (or at X for an axial member); returns the new middle node."""
    e = b.m.el[i]; A, B = np.array(b.m.X[e['a']]), np.array(b.m.X[e['b']])
    if np.isscalar(x_or_p):
        t = (x_or_p-A[0])/(B[0]-A[0]); P = A+t*(B-A)
    else:
        P = np.array(x_or_p, float)
    n = b.m.node(P); md = b.meta[i]; old_b = e['b']
    e['b'] = n
    b.m.beam(n, old_b, e['sec'], e['mat'], kind=e['kind'], group=md['group']); b.meta.append(dict(md))
    return n


def _spine_node(b, x):
    for xs, n in b.spine.items():
        if abs(xs-x) < 0.02:
            return n
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if md['fam'] in ('spine', 'hub') and e['kind'] != 'spring' and e['on']:
            x0, x1 = sorted((b.m.X[e['a']][0], b.m.X[e['b']][0]))
            if x0 < x < x1:
                n = _split(b, i, x); b.spine[round(x, 4)] = n; return n
    raise ValueError(f'no spine at {x}')


def _ints(v):
    if isinstance(v, (int, np.integer)):
        return [int(v)]
    if isinstance(v, (list, tuple)):
        return [q for u in v for q in _ints(u)]
    return []


def apply(b, ref, report=None, opts=None):
    mod, HD = wsi_module(ref); rep = report if report is not None else {}
    import os
    o_ = dict(opts or {}); env = lambda k, dflt=None: os.environ.get(k, o_.get(k, dflt))
    skip = set(filter(None, env('HARDEN_SKIP', '').split(',')))
    if skip:
        HD = {k: ([e for e in v if e.get('id') not in skip] if isinstance(v, list) else v) for k, v in HD.items()}
        mod_txt_skip = skip
    else:
        mod_txt_skip = set()
    X = b.m.X
    # WSI numbers members by their position in the PSA member export (non-spring, active elements in FE order): translate
    # panel_split member numbers (SH-09/10) to FE element indices before anything changes the element list
    order = [i for i, e in enumerate(b.m.el) if e['kind'] != 'spring' and e['on']]
    # the numbers refer to the export WSI read (HARDEN_REF_MEMBERS, default the WSI-1.0 byp4 export): match by end points, so a
    # design with a different element list (other materials, lane-cap splits) maps to the same physical members
    ref = Path(env('HARDEN_REF_MEMBERS', str(Path(__file__).resolve().parents[1]/'results'/'p4_members'/'P4_WSI10_robust_byp4@9c94eaf_members.json')))
    RM = json.loads(ref.read_text()) if ref.exists() else None
    def _tr(k):
        if RM is None:
            return order[k]
        m = RM['members'][k]; pa, pb = np.array(RM['nodes'][m['a']], float), np.array(RM['nodes'][m['b']], float)
        best = min(order, key=lambda i: min(np.linalg.norm(X[b.m.el[i]['a']]-pa)+np.linalg.norm(X[b.m.el[i]['b']]-pb),
                                            np.linalg.norm(X[b.m.el[i]['a']]-pb)+np.linalg.norm(X[b.m.el[i]['b']]-pa)))
        dd = min(np.linalg.norm(X[b.m.el[best]['a']]-pa)+np.linalg.norm(X[b.m.el[best]['b']]-pb),
                 np.linalg.norm(X[b.m.el[best]['a']]-pb)+np.linalg.norm(X[b.m.el[best]['b']]-pa))
        assert dd < 0.05, f'panel_split member {k} not found in the FE model (end-point miss {dd:.3f} m)'
        return best
    for e in HD.get('panel_split', []):
        e['diagonals'] = [_tr(k) for k in e['diagonals']]; e['frames'] = [_tr(k) for k in e['frames']]
    # SH-07 first (WSI applies radial_shift before repoint and keepouts): move the FE nodes
    for e in HD.get('radial_shift', []):
        n_mv = 0
        for k, p in enumerate(X):
            h = _r(p)
            if h >= e['r_from']:
                X[k] = np.array([p[0], p[1]*(h+e['dr'])/h, p[2]*(h+e['dr'])/h]); n_mv += 1
        rep[e['id']] = dict(problem=e['problem'], moved_nodes=n_mv)
    HD2 = {k: v for k, v in HD.items() if k not in ('radial_shift', 'station_frame')}
    # members in the production frame; the spine is protected from SH-02 (it IS the crew-trunk wall) by presenting it as 'rail'
    M0 = []
    vnodes = {q for ch in getattr(b, 'vchain', {}).values() for q in ch['nodes']+[ch.get('aft')]}
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if e['kind'] == 'spring' or not e['on']:
            continue
        if md['fam'] == 'iface' and (e['a'] in vnodes or e['b'] in vnodes):
            continue          # vessel mount links (T-A farm load path, WSI-owned vessels): not cut by a keepout in the FE
        s = b.sec.get(md['group'], dict(r=0.6, t=0.06, mat='TI64'))
        M0.append(dict(i=i, fam='rail' if md['fam'] in ('spine', 'hub') else md['fam'], group=md['group'], mat=s['mat'] if s['mat'] in mod.DENSITY else 'TI64',
                       primary=True, p0=tuple(X[e['a']]+[DX, 0, 0]), p1=tuple(X[e['b']]+[DX, 0, 0]), r=s['r'], t=s['t'], N_MN=0.0))
    mod.members = lambda s: [dict(m) for m in M0]
    import tomllib  # noqa: F401
    p = mod.ROOT/mod.HARDENING; full = p.read_text()
    # run WSI's function without the two entries handled natively here
    import re
    def drop(txt, kind, sid=None):
        pat = r'\[\[%s\]\]\n%s(?:(?!\n\[\[|\n\[fitting_limit\]).)*' % (kind, 'id = "%s"' % sid if sid else '')
        return re.sub(pat, '', txt, flags=re.S)
    txt = drop(drop(full, 'radial_shift'), 'station_frame')
    for sid in mod_txt_skip:
        txt = drop(drop(drop(txt, 'keepout', sid), 'repoint', sid), 'panel_split', sid)
    import tomllib as _tl
    T_ = _tl.loads(txt)
    if T_.get('panel_split'):
        # same translation inside WSI's function (it reads the TOML text itself)
        tr = {e['id']: e for e in HD.get('panel_split', [])}
        for q in T_['panel_split']:
            pat = r'(id = "%s"\ndiagonals = )\[[^\]]*\](\nframes = )\[[^\]]*\]' % q['id']
            txt = re.sub(pat, lambda mo: f"{mo.group(1)}{tr[q['id']]['diagonals']}{mo.group(2)}{tr[q['id']]['frames']}", txt)
    p.write_text(txt)
    try:
        Hm, hrep = mod.hardened_members({})
    finally:
        p.write_text(full)
    for k, v in hrep.items():
        rep.setdefault(k, {}).update(v)
    orig = {m['i']: m for m in M0}
    added = [m for m in Hm if m['i'] == -1]
    spans = {}
    for m in Hm:
        if m['i'] != -1:
            spans.setdefault(m['i'], []).append(m)
    # landing points on added members -> split them
    ends = {_key(q) for ms in spans.values() for m in ms for q in (m['p0'], m['p1'])}
    seg = []
    for a in added:
        A, B = np.array(a['p0']), np.array(a['p1']); L = np.linalg.norm(B-A); d = (B-A)/L; pts = [0.0, 1.0]
        for q in ends:
            Q = np.array(q); t = float(np.dot(Q-A, d))
            if 1e-3 < t < L-1e-3 and np.linalg.norm(A+t*d-Q) < 5e-3:
                pts.append(t/L)
        pts = sorted(set(round(t, 6) for t in pts))
        for t0, t1 in zip(pts, pts[1:]):
            seg.append(dict(a, p0=tuple(A+t0*(B-A)), p1=tuple(A+t1*(B-A))))
    # node lookup by production coordinate (existing nodes first)
    nodes = {}
    for e in b.m.el:
        if e['on'] and e['kind'] != 'spring':
            for q in (e['a'], e['b']):
                nodes.setdefault(_key(X[q]+[DX, 0, 0]), q)
    def find(p, tol=5e-3):
        k = _key(p)
        if k in nodes:
            return nodes[k]
        P = np.array(p, float)
        for kk, n in nodes.items():
            if abs(kk[0]-P[0]) < tol and abs(kk[1]-P[1]) < tol and abs(kk[2]-P[2]) < tol:
                return n
        return None
    def node(p):
        n = find(p)
        if n is None:
            n = nodes[_key(p)] = b.m.node(np.array(p, float)-[DX, 0, 0])
        return n
    off, new_el, dropped, kept_offset = [], [], 0, 0
    portal_ids = {e['id'] for e in HD.get('keepout', []) if e.get('land') == 'portal'}
    for i, ms in spans.items():
        o = orig[i]
        if len(ms) == 1 and _key(ms[0]['p0']) == _key(o['p0']) and _key(ms[0]['p1']) == _key(o['p1']):
            continue
        e = b.m.el[i]; md = b.meta[i]; e['on'] = False; off.append(i)
        for m in ms:
            ends_ = []
            for end, oe in (('p0', e['a']), ('p1', e['b'])):
                q = m[end]
                if find(q) is not None or any(np.allclose(q, s_[w], atol=5e-3) for s_ in seg for w in ('p0', 'p1')) or m.get('hardening') == 'SH-01':
                    ends_.append(node(q))
                else:
                    o_near = min((e['a'], e['b']), key=lambda n: np.linalg.norm(X[n]+[DX, 0, 0]-np.array(q)))
                    if np.linalg.norm(X[o_near]+[DX, 0, 0]-np.array(q)) < 1.0:
                        ends_.append(o_near); kept_offset += 1
                    else:
                        ends_.append(None)
            if None in ends_ or ends_[0] == ends_[1]:
                dropped += 1; rep.setdefault('_dropped', []).append(dict(group=md['group'], by=m.get('hardening'), p0=[round(v, 2) for v in m['p0']], p1=[round(v, 2) for v in m['p1']]))
                continue
            g = md['group']
            if m.get('hardening') in portal_ids and md['fam'] != 'iface':
                # spans cut back to a portal get their own section group (sized locally, not the whole zone group)
                g = f"{md['group']}-hp"; b.sec.setdefault(g, dict(b.sec[md['group']]))
            b.m.beam(ends_[0], ends_[1], e['sec'], e['mat'], kind=e['kind'], group=g); b.meta.append(dict(md, group=g)); new_el.append(len(b.m.el)-1)
    rp = {e['id'] for e in HD.get('repoint', [])}
    for m in seg:
        if m.get('hardening') in rp:
            continue          # the inner frame sits inside the spine bore: its mass goes to the spine node below, its hoop action is the link
        g = m['group']
        b.sec.setdefault(g, dict(r=m['r'], t=m['t'], mat=m['mat'], fam='hard', rmax=1.0))
        s = b.sec[g]; b.m.beam(node(m['p0']), node(m['p1']), fe.tube(s['r'], s['t']), mdl.mat(s['mat']), group=g); b.meta.append(dict(fam='hard', group=g))
    # SH-01: landing nodes on the spine wall -> spine node at to_x (radial links, Ti inner frame); frame circle mass at the spine node
    for e in HD.get('repoint', []):
        xr = e['to_x']-DX; sn = _spine_node(b, xr); f = e.get('inner_frame'); g = f"hard:{e['id']}-link"
        b.sec[g] = dict(r=f['tube_r'], t=f['t'], mat=f['mat'], fam='hard', rmax=0.3)
        lands = [n for k, n in nodes.items() if abs(k[0]-e['to_x']) < 0.01 and abs(math.hypot(k[1], k[2])-e['to_r']) < 0.01]
        # the landing point is on the spine wall: a rigid offset of the spine section (plane sections); the saddle and the inner frame
        # are checked by hand from the leg forces (report), not as beams
        for n in lands:
            b.m.beam(n, sn, fe.tube(0.6, 0.06), dict(E=2e11, G=8e10, rho=0.0, alpha=0.0), group=g); b.meta.append(dict(fam='iface', group=g))
        circ = 2*math.pi*f['r']*2*math.pi*f['tube_r']*f['t']*mdl.mat(f['mat'])['rho']
        b.m.mass(sn, circ); rep[e['id']].update(spine_node_x=xr, landings=len(lands), inner_frame_kg=circ)
    # SH-03: ring -> shelter bulkhead -> spine (massless stand-in, WSI row)
    for e in HD.get('keepout', []):
        if e.get('land') != 'ring':
            continue
        rg = f"hard:{e['id']}"; planes = sorted({k[0] for k, n in nodes.items() if abs(math.hypot(k[1], k[2])-e['ring']['r']) < 0.01 and e['x'][0] <= k[0] <= e['x'][1]})
        bk = env('HARDEN_BULK_SEC', '0.12,0.010').split(',')
        bsec = fe.tube(float(bk[0]), float(bk[1])); bmat = dict(mdl.mat('ALLI2195'), rho=0.0); nb = 0
        slide = env('HARDEN_BULK', 'fixed') == 'slide'
        for xp in planes:
            sn = _spine_node(b, xp-DX); hub = sn
            if slide:
                # the bulkhead disc meets the spine through an axial slide like every tie (keeps the single axial datum at the cone)
                hub = b.m.node(np.array(b.m.X[sn], float)); b.m.spring(sn, hub, [1.0, 1e10, 1e10, 1e9, 1e9, 1e9], group='slide'); b.meta.append(dict(fam='slide', group='slide'))
            # spoke count per plane (an open spoked frame between seat bays): "81.431=6@30" = 6 spokes from az 30; default every ring node
            sp_n = {}
            for q in filter(None, str(env('HARDEN_SPOKES', '')).split(';')):
                xk, v = q.split('='); n_, _, off_ = v.partition('@'); sp_n[float(xk)] = (int(n_), float(off_ or 0.0))
            nsp, off0 = next((v for xk, v in sp_n.items() if abs(xk-xp) < 0.01), (None, 0.0))
            for k, n in list(nodes.items()):
                if abs(k[0]-xp) < 0.01 and abs(math.hypot(k[1], k[2])-e['ring']['r']) < 0.01:
                    if nsp:
                        a_ = (math.degrees(math.atan2(k[2], k[1]))-off0) % 360; st_ = 360.0/nsp
                        if min(a_ % st_, st_-(a_ % st_)) > 0.05:
                            continue
                    b.m.beam(n, hub, bsec, bmat, group=f"bulkhead:{e['id']}"); b.meta.append(dict(fam='iface', group=f"bulkhead:{e['id']}")); nb += 1
        nw = 0
        if env('HARDEN_WEB') and len(planes) == 2:
            # PSA proposal SH-03W: a cylindrical truss between the two ring planes (posts + diagonals at r = ring r) replaces the deck web
            # the keepout removed; it sits on the keepout boundary, outside the shelter (r 3.09)
            gw = f"hard:{e['id']}W"; b.sec[gw] = dict(r=0.15, t=0.015, mat='ALLI2195', fam='hard', rmax=0.4)
            C0 = [find(p) for p in mod._circle(planes[0], e['ring']['r'], 24)]; C1 = [find(p) for p in mod._circle(planes[1], e['ring']['r'], 24)]
            for k_ in range(24):
                for a_, c_ in ((C0[k_], C1[k_]), (C0[k_], C1[(k_+1) % 24])):
                    if a_ is not None and c_ is not None:
                        b.m.beam(a_, c_, fe.tube(0.15, 0.015), mdl.mat('ALLI2195'), group=gw); b.meta.append(dict(fam='hard', group=gw)); nw += 1
        rep[e['id']].update(ring_planes_prod_x=planes, bulkhead_links=nb, web_members=nw, bulkhead_spine_joint='axial slide' if slide else 'fixed')
    # SH-08: station frame through the rails
    for e in HD.get('station_frame', []):
        g = f"hard:{e['id']}"; b.sec[g] = dict(r=e['tube_r'], t=e['t'], mat=e['mat'], fam='hard', rmax=0.6); nr = 0
        for xp in e['x']:
            xr = xp-DX; ring = []
            for i, (el, md) in enumerate(list(zip(b.m.el, b.meta))):
                if md['fam'] == 'rail' and el['on'] and el['kind'] != 'spring':
                    x0, x1 = sorted((X[el['a']][0], X[el['b']][0]))
                    if x0+1e-3 < xr < x1-1e-3:
                        ring.append(_split(b, i, xr)); nr += 1
                    elif min(abs(x0-xr), abs(x1-xr)) <= 1e-3:
                        ring.append(el['a'] if abs(X[el['a']][0]-xr) <= 1e-3 else el['b'])
            ring = sorted(set(ring), key=lambda n: math.atan2(X[n][2], X[n][1]))
            az_r = [math.atan2(X[n][2], X[n][1]) for n in ring]
            pts = list(ring)
            for p in mod._circle(xp, e['r'], 24):
                a = math.atan2(p[2], p[1])
                if min(abs((a-q+math.pi) % (2*math.pi)-math.pi) for q in az_r) > math.radians(5):
                    pts.append(b.m.node(np.array(p)-[DX, 0, 0]))
            pts = sorted(pts, key=lambda n: math.atan2(X[n][2], X[n][1]))
            for a_, c_ in zip(pts, pts[1:]+pts[:1]):
                b.m.beam(a_, c_, fe.tube(e['tube_r'], e['t']), mdl.mat(e['mat']), group=g); b.meta.append(dict(fam='hard', group=g))
        rep[e['id']] = dict(problem=e['problem'], rails_split=nr, frame_nodes=len(pts))
    # islands: bodies whose mount node lost its structure re-seat on the nearest surviving structural node (stiff 6-dof spring)
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    n = len(X); A_ = [e['a'] for e in b.m.el if e['on']]; B_ = [e['b'] for e in b.m.el if e['on']]
    k, lab = connected_components(sp.coo_matrix((np.ones(len(A_)), (A_, B_)), shape=(n, n)), directed=False)
    main_c = int(np.argmax(np.bincount(lab[np.array(A_)], minlength=k)))
    struct = np.array(sorted({e[q] for e, md in zip(b.m.el, b.meta) if e['on'] and e['kind'] != 'spring' and md['fam'] not in ('iface', 'mount') and lab[e['a']] == main_c for q in ('a', 'b')}))
    bodyn = {}
    for nm, v in getattr(b, 'bnodes', {}).items():
        for q in _ints(v):
            bodyn[q] = str(nm)
    for vid, ch in getattr(b, 'vchain', {}).items():
        for q in ch['nodes']+[ch.get('aft')]:
            if q is not None:
                bodyn[q] = f'vessel {vid}'
    remount = []
    for c in range(k):
        if c == main_c:
            continue
        nds = [q for q in np.where(lab == c)[0] if int(q) in bodyn]
        if not nds:
            continue
        q = nds[0]; t = int(struct[np.argmin(np.linalg.norm(np.array(X)[struct]-X[q], axis=1))])
        b.m.spring(int(q), t, [1.0e9]*6, group='remount'); b.meta.append(dict(fam='iface', group='remount'))
        remount.append(dict(body=str(bodyn[q]), to_x=float(X[t][0]+DX), to_r=float(_r(X[t])), dist=float(np.linalg.norm(X[t]-X[q]))))
    rep['_remount'] = remount
    rep['_options'] = dict(skip=sorted(skip), bulkhead=env('HARDEN_BULK', 'fixed'), bulkhead_link_tube=env('HARDEN_BULK_SEC', '0.12,0.010'), web=bool(env('HARDEN_WEB')))
    rep['_map'] = dict(elements_off=len(off), spans_redrawn=len(new_el), spans_dropped_unlanded=dropped, ends_kept_on_old_joint=kept_offset,
                       added_segments=len(seg), islands=k-1, ref=ref)
    b.hardening = dict(ref=ref, report=rep)
    return rep


def main(a):
    import case3 as cs3
    d = json.loads(Path(a.closure).read_text())
    d['hardening'] = dict(ref=a.ref, source='data/architecture/structure_hardening.toml + src/wayfarer/architecture.py hardened_members')
    d['tag'] = a.tag or d['tag']+'_hard'
    out = H.parent/'results'/'p3_closure'/f"{d['tag']}.json"; out.write_text(json.dumps(d, indent=1, default=float))
    _, b, hs, _ = cs3.load_case(out, None, None, None, {}, n=3)
    rep = b.hardening['report']
    print(json.dumps(rep, indent=1, default=float)[:4000])
    print('wrote', out, 'members', b.structure_mass()[0]/1e3)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('closure'); p.add_argument('--ref', default='5a4d7c1'); p.add_argument('--tag')
    main(p.parse_args())
