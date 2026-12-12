"""#74 step 2: the #57 Crown frames inside the whole-ship PSA model. STUDY, candidate evidence, not production.

Base: the hardened current-material record P4_WSI11i2h_byp (production structure since #22) on its WSI-1.1 snapshot with the released FDA
FICTIONAL_PRODUCTION masses (S2, 18,811 t; issue #23 method, lab/studies/mat2-integration/scripts/fe_fda.py, unchanged). In the archived
PSA model the 1,100 t Fiji district is one rigid body on the four nozzle pickups (r 2.6 m). Here it is replaced by the actual Crown frame of
lab/variants/habitat-crown-bracing (#57) exported by crown_export.py:

  * the frame's members (Ti-6Al-4V tubes, #57 walls sized at the stated rating) and rigid trunnion and hub links are added as they are;
  * its twelve thrust-ring foot nodes (production x -169.49, r 5.5) are tied by rigid links to the PSA thrust-ring nodes 1.0 m forward at
    the same azimuth (the rail-pair nodes at +-8.6 deg for 30/150/270): the 2 m deep ring is rigid through its depth, a stiff assumption;
  * the district's mass is split: 4 x 262.27 t engines on their engine nodes (own inertia), hub + surge injection on the hub, and the
    FDA cradle row (13.7 t) removed because the cradles are now members with their own mass;
  * the #66 (PR #76) candidate's installed stern loads ride along: Engine Armour and cowl frames (81.1 t) at each engine's cowl, the Stern
    Shield and its supports at x -186 on the hub (posts on the hub aft face); the Shield Skirt is a Bow Shield part, not on the Crown;
  * thrust acts at the four engine nodes (follower), so every PSA case (steady x DLF, shutdown reversal, engine-out 3 of 4, 10 %
    differential, TVC 2 %, attitude pair) and the stability, modal and damage tools run on the Crown-carried ship unchanged.

Options: --design PSA|B|C (PSA = the archived rigid district on the pickups, the #22/#23 control), --rating verified|wide|narrow (the #57
walls), --legs released|rerouted (#57 HD: the twelve ring-side collar:14 legs land on the x 55.51 nodes), --no-shield, --damage,
--thrust T_MN (every state at that thrust instead of the snapshot's 21.77 MN), --upgrade (first-order strength re-size of the hull
groups at the run's thrust plus a bounded re-check). Writes results/wsc_<tag>.json.

Coordinates: production x = PSA x - 33.2438 (the PSA thrust-ring top X_TRANS -127.25 is the production trans:00 top -160.4938).
"""
import argparse
import copy
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / 'lab' / 'studies' / 'mat2-integration' / 'scripts'))
import fe_fda  # noqa: E402  (installs the PSA archive, chdir to it)
import numpy as np  # noqa: E402
import analysis as an  # noqa: E402
import analysis3 as a3  # noqa: E402
import bypass4  # noqa: E402
import c11  # noqa: E402,F401
import case3 as cs3  # noqa: E402
import closure3 as c3  # noqa: E402
import failsafe3 as fs  # noqa: E402
import fe  # noqa: E402
import harden4  # noqa: E402,F401
import model as mdl  # noqa: E402

PSA = fe_fda.PSA
OUT = HERE / 'results'
OFF = mdl.X_TRANS - (-160.4938)
FR = json.loads((OUT / 'crown_frames.json').read_text())
DWS = json.loads((REPO / 'lab/variants/whole-ship-dust-protection/results/dws.json').read_text())
FDA = fe_fda.FDA
RATINGS = dict(verified=21.77, wide=43.4, narrow=46.1)
FREE_RADIUS = False      # --free-radius: each Crown group may take any outer radius up to the drawn one (lightest passing tube)
RIGID_SEC = fe.tube(0.8, 0.2)
RIGID_MAT = dict(E=2.0e12, G=8.0e11, rho=0.0, alpha=0.0)
LEG_LAND_X = 55.51 + OFF


def shield_loads():
    """#66 C37K installed masses on the stern (t): Engine Armour + cowl frame per engine, Stern Shield panels + supports on the hub."""
    o = DWS['options']['C37K']; g = DWS['geometry']
    a_stern = sum(s['area_m2'] for s in g['segments']); a_skirt = sum(s['area_m2'] for s in g['skirt']['segments'])
    sup = g['supports']['C37K']; skirt_sup = sum(v.get('mass_kg', 0.0) for k, v in sup.items() if 'skirt' in k and isinstance(v, dict)) / 1e3
    stern_panels = o['panels_t'] * a_stern / (a_stern + a_skirt)
    stern_sup = o['supports_t'] - skirt_sup
    return dict(engine_armour_t=(o['armour_t'] + o['cowl_frame_t']) / 4, stern_shield_t=stern_panels + stern_sup,
                skirt_t=o['panels_t'] - stern_panels + skirt_sup, installed_t=o['installed_t'], engines=g['engines'], stern_x=g['stern_x'])


def build(rating_frame='verified', design='C', legs='released', shield=True, thrust_MN=None):
    src = PSA / 'results/p3_closure' / fe_fda.CLOSURE['CUR']; d0 = json.loads(src.read_text())
    _, b0, _, _ = cs3.load_case(str(src), None, None, None, {}, n=3)
    noz = float(np.mean([b0.m.X[n][0] for n in b0.noz]))
    bs = d0['snapshot']['body_snapshot']
    snap = fe_fda.fda_snapshot(PSA.parent.parent / bs if not Path(bs).is_absolute() else bs, 2, noz, 'CSR_FDA-S2')
    d = copy.deepcopy(d0); d['snapshot'] = dict(d['snapshot'], body_snapshot=str(snap), read_from=None); d['tag'] = 'P74_CSR_S2'
    p = PSA / 'results/p3_closure' / 'P74_CSR_S2.json'; p.write_text(json.dumps(d))
    d, b, hs, bkw = cs3.load_case(str(p), None, None, None, {}, n=3)
    if thrust_MN:
        for s_ in hs:
            s_['cfg']['thrust'] = thrust_MN * 1e6
        b.cfg['thrust'] = thrust_MN * 1e6; b.apply_thrust(b.cfg['thrust'])
    info = dict(design=design, rating_frame=rating_frame, legs=legs, shield=shield, closure=fe_fda.CLOSURE['CUR'], snapshot=str(snap.name),
                thrust_MN=hs[0]['cfg']['thrust'] / 1e6, states=[s['left'] for s in hs])
    if legs == 'rerouted':
        info['legs_moved'] = reroute_legs(b)
    if design != 'PSA':
        info['crown'] = add_crown(b, FR['frames'][f'{design}_{rating_frame}'], shield)
    elif shield:
        info['crown'] = add_shield_to_district(b)
    return d, b, hs, info


def reroute_legs(b):
    X = b.m.X; moved = []
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if md['group'] != 'collar:14' or e['kind'] == 'spring':
            continue
        for end in ('a', 'b'):
            q = X[e[end]]
            if math.hypot(q[1], q[2]) < 5.6:
                tgt = [n for n in range(len(X)) if abs(X[n][0] - LEG_LAND_X) < 0.02 and abs(X[n][1] - q[1]) < 0.02 and abs(X[n][2] - q[2]) < 0.02]
                assert len(tgt) == 1, (i, q, tgt)
                moved.append(dict(element=i, old=[float(v) for v in q], new=[float(v) for v in X[tgt[0]]]))
                e[end] = tgt[0]
    assert len(moved) == 12, len(moved)
    return moved


def _rigid(b, a, c, tag):
    if np.linalg.norm(b.m.X[a] - b.m.X[c]) < 1e-6:
        b.m.spring(a, c, [1.0e12] * 6, group=tag); b.meta.append(dict(fam='iface', group=tag)); return len(b.m.el) - 1
    i = b.m.beam(a, c, RIGID_SEC, RIGID_MAT, group=tag); b.meta.append(dict(fam='iface', group=tag)); return i


def add_crown(b, fr, shield):
    m = b.m; X0 = len(m.X)
    nid = {}
    used = {n for e in fr['elements'] for n in (e['n1'], e['n2'])}          # the #57 hull-stub nodes stay out (no isolated free nodes)
    for k, p in enumerate(fr['nodes']):
        if k in used:
            nid[k] = m.node((p[0] + OFF, p[1], p[2]))
    crown_groups = {}
    for e in fr['elements']:
        assert not any(e['o1']) and not any(e['o2'])
        a, c = nid[e['n1']], nid[e['n2']]
        if e['kind'] == 'rigid':
            _rigid(b, a, c, 'crown_rigid')
            continue
        g = 'crown:' + (e['sized'] or e['name'])
        if g not in b.sec:
            b.sec[g] = dict(r=e['r'], t=e['t'], mat='TI64', fam='crown', rmax=e['r'])
        m.beam(a, c, fe.tube(e['r'], e['t']), mdl.mat('TI64'), group=g); b.meta.append(dict(fam='crown', group=g, name=e['name']))
        crown_groups[g] = crown_groups.get(g, 0) + 1
    # thrust-ring foot nodes to the PSA ring
    ring0 = b.station_nodes[b.xs[0]]; links = {}
    for k in fr['tr_nodes']:
        q = m.X[nid[k]]; az = math.degrees(math.atan2(q[2], q[1])) % 360
        tg = [n for a_, n in ring0.items() if abs(((a_ - az + 180) % 360) - 180) < 0.5]
        if not tg:
            tg = [n for a_, n in ring0.items() if abs(abs(((a_ - az + 180) % 360) - 180) - b.pair_deg) < 0.5]
        assert tg, az
        links[nid[k]] = [_rigid(b, nid[k], n, 'crown_tr') for n in tg]
    # the #57 pickup square is the PSA nozzle-pickup square; members of the frame on it (if any) join it
    for k in fr['pickup_nodes']:
        if k not in nid:
            continue
        q = m.X[nid[k]]; n = min(b.noz, key=lambda z: np.linalg.norm(m.X[z] - q)); assert np.linalg.norm(m.X[n] - q) < 0.02
        _rigid(b, nid[k], n, 'crown_pickup')
    # district body: off the pickups, onto the hub
    dname = next(k for k in b.bnodes if 'Fiji Crown district' in str(k)); dn = b.bnodes[dname]; off = 0
    for i, e in enumerate(m.el):
        if e['kind'] != 'spring' and {e['a'], e['b']} & {dn} and ({e['a'], e['b']} - {dn}) <= set(b.noz):
            e['on'] = False; off += 1
    hub = nid[fr['hub_node']]; _rigid(b, dn, hub, 'crown_hub')
    eng = {j: nid[v['node']] for j, v in fr['engines'].items()}
    L = FDA['ledger']; me = L['engine_t'] * 1e3; mcr = L['cradle_t'] * 1e3
    sh = shield_loads(); extra = {}
    if shield:
        for j, v in fr['engines'].items():
            ex = next(q for q in sh['engines'] if q['engine'] == f'N{j}')['exit']
            cn = m.node((ex[0] + OFF, ex[1], ex[2])); _rigid(b, eng[j], cn, 'crown_cowl'); extra[cn] = sh['engine_armour_t'] * 1e3
        sn = m.node((sh['stern_x'] + OFF, 0.0, 0.0)); _rigid(b, hub, sn, 'crown_stern'); extra[sn] = sh['stern_shield_t'] * 1e3
    orig = b.attach

    def attach(bodies):
        orig(bodies)
        md = m.pm.get(dn, 0.0); rest = md - 4 * me - mcr
        assert rest > 0, rest
        m.pm[dn] = rest; m.pi[dn] = np.diag([rest * 9.0 / 2, rest * 9.0 / 4, rest * 9.0 / 4])
        for n in eng.values():
            m.pm[n] = m.pm.get(n, 0.0) + me; m.pi[n] = np.diag([me * 25.0 / 2, me * (3 * 25.0 + 31.0 ** 2) / 12, me * (3 * 25.0 + 31.0 ** 2) / 12])
        for n, w in extra.items():
            m.pm[n] = m.pm.get(n, 0.0) + w
        return 0.0
    b.attach = attach
    b.noz_pickups = list(b.noz); b.noz = [eng[j] for j in sorted(eng)]
    b.crown = dict(nodes=nid, eng=eng, hub=hub, tr_links=links, groups=crown_groups, district_node=dn)
    return dict(nodes_added=len(m.X) - X0, groups=len(crown_groups), district_links_off=off, engine_t=me / 1e3, cradle_row_removed_t=mcr / 1e3,
                shield=sh if shield else None, crown_mass_t=fr['crown_mass_t'], crown_mass_by_family_t=fr['crown_mass_by_family_t'])


def add_shield_to_district(b):
    """Control (design PSA): the #66 stern masses join the rigid district body instead (no frame)."""
    sh = shield_loads(); dname = next(k for k in b.bnodes if 'Fiji Crown district' in str(k)); dn = b.bnodes[dname]; orig = b.attach
    w = (4 * sh['engine_armour_t'] + sh['stern_shield_t']) * 1e3

    def attach(bodies):
        orig(bodies); b.m.pm[dn] = b.m.pm.get(dn, 0.0) + w; return 0.0
    b.attach = attach
    return dict(shield=sh, added_to_district_t=w / 1e3)


# ---------------------------------------------------------------------------------------------------------------------------------

def fam_of(b, i):
    md = b.meta[i]; g = md['group']
    return 'crown' if md['fam'] == 'crown' else g.split(':')[0]


DIAG = (0, 3)          # engines N1 and N4 sit diagonally (N1 +y+z, N4 -y-z): the FDA's allowed two-engine mode and the partner-trip end state


def cases(b, hs):
    """PSA limit cases (an.cases, unchanged) plus, per state, the sustained diagonal pair N1+N4 at T/4 each x DLF (#57 LC2)."""
    cs = an.cases(b, hs); out = []
    for st in hs:
        lst = [c for c in cs if c['left'] == st['left']]; out += lst
        b.attach(st['cfg']['parts']); T = st['cfg']['thrust']
        b.apply_thrust(T)
        for i, n in enumerate(b.noz):
            if i not in DIAG:
                b.m.loads.pop(n, None); b.m.follow.pop(n, None)
        r = b.m.solve_static(inertia_relief=True); f = an.forces(b, r['u'])
        dlf = lst[0]['dlf']
        out.append(dict(name=f'diagonal pair N1+N4 (left {st["left"]:.2f})', scale=dlf, f=f, res=r['accel']['multiplier_residual'], left=st['left']))
    b.attach(hs[0]['cfg']['bodies']); b.apply_thrust(b.cfg['thrust'])
    return out


def group_util(b, cs):
    env = a3.envelope3(b, cs); u, mode = a3.utilisation(b, env); by = {}
    for i, md in enumerate(b.meta):
        if u[i] > 0 and u[i] > by.get(md['group'], (0,))[0]:
            by[md['group']] = (float(u[i]), env['gov'][i].split(' (')[0], mode[i])
    return by, env


def size_crown(b, env, monotone=False):
    """Wall thickness of every Crown member group at its drawn outer radius against the full PSA Phase III check (strength, column,
    shell local buckling): the #57 walls were sized without local shell buckling and fail it."""
    rep = {}
    for g in [g for g in b.sec if g.startswith('crown:')]:
        idx = [i for i, md in enumerate(b.meta) if md['group'] == g and b.m.el[i]['on']]
        sg = b.sec[g]; mat = mdl.mat(sg['mat']); L = np.array([b.m.frame(b.m.el[i])[0] for i in idx])
        Nc, Nt, M, T, V = (env[k][idx] for k in ('Nc', 'Nt', 'M', 'T', 'V'))
        r_d = sg.get('r_drawn', sg['r']); sg['r_drawn'] = r_d
        rr = np.concatenate([an.R_GRID[(an.R_GRID < r_d) & (an.R_GRID >= 0.15)], [r_d]]) if FREE_RADIUS else np.array([r_d])
        best = None
        for r_ in rr:
            tg = an.T_GRID[(an.T_GRID >= mat['tmin']) & (an.T_GRID <= r_ / 4)]
            tg = np.concatenate([tg, np.geomspace(tg[-1] * 1.05, r_ / 4, 12)]) if tg[-1] < r_ / 4 else tg
            A, I, S = an.tube_props(np.full_like(tg, r_), tg)
            u, _ = a3.check3(mat, A[:, None], I[:, None], S[:, None], r_, tg[:, None], L[None, :], Nc[None, :], Nt[None, :], M[None, :], T[None, :], V[None, :])
            um = u.max(axis=1)
            if monotone and abs(r_ - sg['r']) < 1e-9:
                ok_t = tg >= sg['t'] - 1e-12; um = np.where(ok_t, um, np.inf)
            elif monotone:
                continue
            for k in range(len(tg)):
                if um[k] <= 1.0:
                    m_ = A[k]; cand = (0, m_, r_, tg[k], um[k])
                    if best is None or cand < best:
                        best = cand
                    break
            if best is None or best[0] == 1:
                k = int(np.argmin(um)); cand = (1, um[k], r_, tg[k], um[k])
                if best is None or cand < best:
                    best = cand
        sg['r'], sg['t'] = float(best[2]), float(best[3]); rep[g] = dict(r=sg['r'], t=sg['t'], r_drawn=r_d, util=float(best[4]), passes=best[0] == 0)
    b.update_sections()
    return rep


def crown_mass(b):
    w = {}
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if md['fam'] == 'crown' and e['on']:
            k = md.get('name', '').split('_')[0]
            L = b.m.frame(e)[0]; w[md['group']] = w.get(md['group'], 0.0) + e['mat']['rho'] * e['sec']['A'] * L / 1e3
    return sum(w.values()), w


def check(b, hs, size=True):
    """Whole-ship checks at the snapshot thrust over every state: the PSA envelope (with the sustained 3-of-4 engine-out it prescribes)
    and the FDA operations envelope (the same without sustained 3-of-4: the released isolation trips the diagonal partner within 0.05 s,
    leaving the diagonal pair, which is added), stability per state, first mode, thrust-ring node loads, engine displacement and the Fiji
    field-load sensitivity (LC5 of #57). With size=True the Crown walls are first re-sized to the FDA operations envelope under the full
    PSA check (four passes, the last three only thicken, so load shed by stiffening cannot leave a member over)."""
    t0 = time.time(); T = b.cfg['thrust']; sizing = []
    has_crown = getattr(b, 'crown', None) is not None
    if has_crown and size:
        m0 = crown_mass(b)[0]
        for it in range(4):
            cs = cases(b, hs); ops = [c for c in cs if not c['name'].startswith('engine-out')]
            env = a3.envelope3(b, ops); rep = size_crown(b, env, monotone=it > 0)
            sizing.append(dict(mass_t=crown_mass(b)[0], failing=[g for g, v in rep.items() if not v['passes']]))
        sizing = dict(mass_57_walls_t=m0, passes=sizing, groups=rep)
    cs = cases(b, hs)
    ops = [c for c in cs if not c['name'].startswith('engine-out')]
    by_all, _ = group_util(b, cs); by_ops, _ = group_util(b, ops)
    def summary(by):
        hull = {g: v for g, v in by.items() if not g.startswith('crown:')}; crown = {g: v for g, v in by.items() if g.startswith('crown:')}
        gh = max(hull, key=lambda g: hull[g][0])
        return dict(util_hull_max=hull[gh][0], util_hull_governing=gh, governing_case=hull[gh][1], governing_mode=hull[gh][2],
                    util_crown_max=max((v[0] for v in crown.values()), default=None),
                    util_crown_governing=max(crown, key=lambda g: crown[g][0]) if crown else None,
                    strength_limit_MN=T / 1e6 / hull[gh][0],
                    aft_groups={g: round(v[0], 4) for g, v in hull.items() if g in ('ring', 'pickup', 'trans:00', 'collar:14', 'rail:00', 'diag:00', 'frame:00')},
                    over_1=sorted([(g, round(v[0], 3), v[1]) for g, v in by.items() if v[0] > 1.0], key=lambda x: -x[1])[:25],
                    group_util={g: round(v[0], 4) for g, v in by.items()})
    rows = []
    for s in hs:
        b.attach(s['cfg']['bodies'])
        rows.append(dict(left=s['left'], lam_static=c3.crit(b, 0.0).get('lam'), lam_follower=c3.crit(b, 1.0).get('lam'), f1_Hz=c3.first_mode(b)[0]))
    b.attach(hs[0]['cfg']['bodies'])
    lam = min(min(r['lam_static'] or 99, r['lam_follower'] or 99) for r in rows)
    res = dict(thrust_MN=T / 1e6, structure_t=b.structure_mass()[0] / 1e3, structure_by_family_t={k: v / 1e3 for k, v in b.structure_mass()[1].items()},
               crown_sizing=sizing or None, crown_mass_t=crown_mass(b)[0] if has_crown else None,
               crown_mass_by_group_t=crown_mass(b)[1] if has_crown else None,
               psa_envelope=summary(by_all), fda_operations=summary(by_ops),
               stability=rows, lam_min=lam, f1_full_Hz=rows[0]['f1_Hz'], robust_lambda_limit_MN=lam * T / 1e6 / 2.2)
    if has_crown:
        res.update(node_and_engine(b))
        res['field_case'] = field_case(b)
    res['seconds'] = time.time() - t0
    return res


def node_and_engine(b):
    """Thrust-ring node loads (resultant through each foot node's rigid links) and engine axial displacement relative to the PSA ring,
    steady thrust (no DLF) and engine-out."""
    out = {}
    ring0 = list(b.station_nodes[b.xs[0]].values())
    for tag, kw in (('steady', {}), ('engine_out', dict(out=0))):
        r, f = an.solve(b, **kw); u = r['u'].reshape(-1, 6)
        F = {}
        for n, idx in b.crown['tr_links'].items():
            v = np.zeros(3)
            for i in idx:
                fo = f[i]; e = b.m.el[i]; L, Rm = b.m.frame(e)[:2]
                v += abs(fo['N']) * Rm[0]
            F[n] = float(np.linalg.norm(v))
        vals = np.array(list(F.values()))
        ux0 = np.mean([u[n][0] for n in ring0])
        out[tag] = dict(tr_node_peak_MN=float(vals.max()) / 1e6, tr_node_mean_MN=float(vals.mean()) / 1e6, peak_to_mean=float(vals.max() / vals.mean()),
                        engine_axial_rel_ring_mm={j: float((u[n][0] - ux0) * 1e3) for j, n in b.crown['eng'].items()},
                        engine_lateral_mm={j: float(np.hypot(u[n][1], u[n][2]) * 1e3) for j, n in b.crown['eng'].items()})
    return dict(node_loads=out)


def field_case(b):
    """LC5 of #57: steady thrust plus 13.94 MN radial inward per engine (Vertex NOMINAL coil-set value; the Fiji value is OPEN). Self-
    equilibrated; ultimate factor 1.4, no DLF on the field. Utilisation of the aft groups and the Crown, against steady thrust alone."""
    fr = 13.94e6; ex = []
    for j, n in b.crown['eng'].items():
        q = b.m.X[n]; L = math.hypot(q[1], q[2]); ex.append((n, (0.0, -fr * q[1] / L, -fr * q[2] / L)))
    out = {}
    for tag, extra in (('steady', None), ('steady_plus_field', ex)):
        r, f = an.solve(b, extra=extra); uu = fs.utils(b, f, a3.LF)
        aft = {}
        for i, md in enumerate(b.meta):
            g = md['group']
            if g in ('ring', 'pickup', 'trans:00') or g.startswith('crown:'):
                k = 'crown' if g.startswith('crown:') else g
                aft[k] = max(aft.get(k, 0.0), float(uu[i]))
        out[tag] = aft
    return out


def damage(b, hs):
    """Damaged-bypass screen (bypass4 rules: accidental factor 1.0, no surviving member above max(1, 1.02 intact), damaged lambda >= 1.2)
    at the two pair-loss bypass stations (union envelope) and for single-member losses in the Crown, the thrust ring and the rerouted legs.
    Departure and end states (bypass4 uses the same two)."""
    h2 = [hs[0], hs[-1]]; u0 = fs.intact_util(b, h2); X = np.array(b.m.X); out = {}
    events = {}
    for x in bypass4.STATIONS:
        off, xs = bypass4.envelope(b, x); events[f'bypass pair loss X {xs:+.2f} (union envelope)'] = off
    if getattr(b, 'crown', None):
        names = [md.get('name', '') for md in b.meta]
        def first(pred):
            return [next(i for i, n in enumerate(names) if pred(n))]
        frs = [n for n in names if n]
        if any('VAR_CT_N1_AFrame' in n for n in frs):
            events['Crown: N1 A-frame member lost'] = first(lambda n: n.startswith('VAR_CT_N1_AFrame_A'))
            events['Crown: N1 flank strut lost'] = first(lambda n: n.startswith('VAR_CT_N1_Flank_A'))
            events['Crown: aft-ring segment 00 lost'] = first(lambda n: n == 'VAR_CT_AftRing_00')
        else:
            events['Crown: N1 thrust strut lost'] = first(lambda n: 'N1' in n and '_Thrust_Strut_' in n and not n.startswith('CL_Hub'))
            events['Crown: N1 flank tie lost'] = first(lambda n: 'N1' in n and 'Flank_Tie' in n)
    ring = [i for i, md in enumerate(b.meta) if md['group'] == 'ring' and b.m.el[i]['kind'] != 'spring']
    i0 = min(ring, key=lambda i: abs(math.degrees(math.atan2(X[b.m.el[i]['a']][2], X[b.m.el[i]['a']][1])) - 45))
    events['thrust ring segment near N1 lost'] = [i0]
    legs = [i for i, md in enumerate(b.meta) if md['group'] == 'collar:14' and b.m.el[i]['kind'] != 'spring'
            and min(math.hypot(*X[b.m.el[i]['a']][1:]), math.hypot(*X[b.m.el[i]['b']][1:])) < 5.6]
    events['collar:14 ring-side leg lost (az 150 sector)'] = [min(legs, key=lambda i: abs(X[b.m.el[i]['a']][1] + 3.91) + abs(X[b.m.el[i]['a']][2] - 3.12))]
    for nm, off in events.items():
        rows, ratio = bypass4.damaged(b, off, h2, u0)
        out[nm] = dict(members_lost=len(off), lam_damaged=min(r['lam'] for r in rows), rows=rows,
                       overloaded={g: round(q, 3) for g, q in sorted(ratio.items(), key=lambda kv: -kv[1])[:8]},
                       ok=bool(min(r['lam'] for r in rows) >= bypass4.LAM_DMG and not ratio))
        print(f"  damage {nm}: lam {out[nm]['lam_damaged']:.3f} overloaded {out[nm]['overloaded']}", flush=True)
    return out


def size_hull_groups(b, env, groups):
    """PSA grid sizing (analysis3.size3: radius from the group's current radius up to its rmax, wall grid, full Phase III check, lightest
    passing tube) for the named hull groups only; every other group keeps its closed section. A group never gets lighter or smaller in
    radius than it was, so no re-sized group loses bending stiffness (a first run without the radius floor lowered lambda 1.83 to 1.36)."""
    rep = {}
    for g in groups:
        idx = [i for i, (e, md) in enumerate(zip(b.m.el, b.meta)) if md['group'] == g and e['kind'] != 'spring' and e['on']]
        s_ = b.sec[g]; mat = mdl.mat(s_['mat']); L = np.array([b.m.frame(b.m.el[i])[0] for i in idx])
        Nc, Nt, M, T, V = (env[k][idx] for k in ('Nc', 'Nt', 'M', 'T', 'V'))
        rr = np.array([mdl.R_SPINE]) if s_['fam'] in ('spine', 'hub') else an.R_GRID[(an.R_GRID <= s_['rmax']) & (an.R_GRID >= s_['r'] - 1e-9)]
        if not len(rr):
            rr = np.array([s_['r']])
        R, Tt = np.meshgrid(rr, an.T_GRID, indexing='ij'); ok = (Tt >= mat['tmin']) & (Tt <= R / 4); R, Tt = R[ok], Tt[ok]
        A, I, S = an.tube_props(R, Tt)
        u, _ = a3.check3(mat, A[:, None], I[:, None], S[:, None], R[:, None], Tt[:, None], L[None, :], Nc[None, :], Nt[None, :], M[None, :], T[None, :], V[None, :])
        um = u.max(axis=1); A0 = an.tube_props(np.array(s_['r']), np.array(s_['t']))[0]
        good = (um <= 1.0) & (A >= A0)
        k = int(np.argmin(np.where(good, A, np.inf))) if good.any() else int(np.argmin(um))
        rep[g] = dict(r0=s_['r'], t0=s_['t'], r=float(R[k]), t=float(Tt[k]), util=float(um[k]), passes=bool(good.any()), mass_factor=float(A[k] / A0))
        s_['r'], s_['t'] = float(R[k]), float(Tt[k])
    b.update_sections()
    return rep


def upgrade(b, hs, base, env_key='fda_operations', passes=3):
    """Hull upgrade at the run's thrust: the hull groups above utilisation 1 in the FDA operations envelope are re-sized by the PSA grid
    rule (radius up to rmax, so column- and shell-governed members can stiffen, not only thicken), the Crown is re-sized again with them,
    and the envelope is recomputed; three passes, then one re-check with stability. Strength closure only: lambda is reported, not targeted."""
    import closure3 as _c3
    m0 = {g: v for g, v in _c3.group_mass(b).items()}; touched = set(); log = []
    for it in range(passes):
        cs = cases(b, hs); ops = [c for c in cs if not c['name'].startswith('engine-out')]
        by, env = group_util(b, ops)
        over = [g for g, v in by.items() if v[0] > 1.0 and not g.startswith('crown:') and g in b.sec]
        log.append(dict(it=it, over=len(over), worst=sorted(((g, round(by[g][0], 3)) for g in over), key=lambda x: -x[1])[:8]))
        print('  upgrade pass', it, len(over), log[-1]['worst'][:4], flush=True)
        if not over:
            break
        touched |= set(over); size_hull_groups(b, env, over)
        size_crown(b, env, monotone=True)
    m1 = _c3.group_mass(b); added = {g: (m1[g] - m0.get(g, 0.0)) / 1e3 for g in touched}; fam = {}
    for g, dm in added.items():
        fam[g.split(':')[0]] = fam.get(g.split(':')[0], 0.0) + dm
    chk = check(b, hs, size=False); c = chk[env_key]
    return dict(thrust_MN=chk['thrust_MN'], envelope=env_key, added_hull_t=sum(added.values()), added_by_family_t=fam, groups=len(touched),
                top=sorted(added.items(), key=lambda kv: -kv[1])[:12], crown_mass_t=chk['crown_mass_t'], log=log,
                recheck=dict(util_hull_max=c['util_hull_max'], governing=c['util_hull_governing'], governing_case=c['governing_case'],
                             util_crown_max=c['util_crown_max'], lam_min=chk['lam_min'], f1_full_Hz=chk['f1_full_Hz'],
                             strength_closes=bool(c['util_hull_max'] <= 1.0), lambda_closes=bool(chk['lam_min'] >= 2.2),
                             psa_envelope_util=chk['psa_envelope']['util_hull_max'], over_1=c['over_1'][:10]),
                recheck_full=chk)


def main(a):
    global FREE_RADIUS
    FREE_RADIUS = a.free_radius
    t0 = time.time()
    d, b, hs, info = build(a.rating, a.design, a.legs, not a.no_shield, a.thrust)
    tag = a.tag or f"{a.design}_{a.rating}_{a.legs}{'_noshield' if a.no_shield else ''}{'_T%.1f' % a.thrust if a.thrust else ''}{'_freeR' if a.free_radius else ''}"
    res = dict(tag=tag, info=info, inputs=dict(crown_frames=FR['inputs_hash'], dws=DWS['inputs_hash'], closure=fe_fda.CLOSURE['CUR']))
    res['check'] = check(b, hs)
    c = res['check']
    for k_ in ('fda_operations', 'psa_envelope'):
        e_ = c[k_]
        print(f"{tag} {k_}: hull u {e_['util_hull_max']:.3f} {e_['util_hull_governing']} ({e_['governing_case']}, {e_['governing_mode']}) crown u {e_['util_crown_max']} "
              f"limit {e_['strength_limit_MN']:.1f} MN aft {e_['aft_groups']}", flush=True)
    print(f"{tag}: lam {c['lam_min']:.3f} f1 {c['f1_full_Hz']:.4f} crown {c['crown_mass_t']} t sizing {c['crown_sizing'] and [p['mass_t'] for p in c['crown_sizing']['passes']]} {c['seconds']:.0f}s", flush=True)
    if a.damage:
        res['damage'] = damage(b, hs)
    if a.upgrade:
        res['upgrade'] = upgrade(b, hs, c)
        u = res['upgrade']
        print(f"  upgrade: +{u['added_hull_t']:.1f} t {u['added_by_family_t']} recheck {u['recheck']}", flush=True)
    res['seconds'] = time.time() - t0
    OUT.mkdir(exist_ok=True)
    (OUT / f'wsc_{tag}.json').write_text(json.dumps(res, indent=1, default=float))
    print('WF_CSR', tag, 'written', f'{res["seconds"]:.0f}s', flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--design', default='C', choices=('PSA', 'B', 'C')); p.add_argument('--rating', default='verified', choices=tuple(RATINGS))
    p.add_argument('--legs', default='released', choices=('released', 'rerouted')); p.add_argument('--no-shield', action='store_true')
    p.add_argument('--damage', action='store_true'); p.add_argument('--upgrade', action='store_true'); p.add_argument('--free-radius', action='store_true'); p.add_argument('--thrust', type=float); p.add_argument('--tag')
    main(p.parse_args())
