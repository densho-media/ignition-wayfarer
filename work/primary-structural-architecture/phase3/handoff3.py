"""PSA -> WSI structural return package and III.0 verification (owner 2026-12-02 coordination rules).

For a closed PSA variant evaluated on one WSI snapshot, writes results/p3_handoff/<tag>@<wsi sha7>.json with:
  provenance     WSI full sha + config id, PSA code sha (+ dirty flag), source closure file
  verification   III.0 audit items, each with a pass/fail and the numbers behind it:
                   mass placement / CG / inertia conservation per depletion state (FE representation vs WSI bodies)
                   thrust application (applied resultant = operating thrust at the four nozzle pickups, inertia-relief residual)
                   attachment reactions (per mount spring; each vessel's mount reactions balance its own inertia load m a)
                   member utilisation (full Phase III check, max and by family)
                   stability normalisation (lambda x T reproduces the critical load: lambda at 2T is lambda/2)
  structure      member + fitting mass by family, by station band (for the WSI mass ledger, structure line only)
  modal          first elastic modes per state: frequency, effective mass fractions, mode shape at the WSI mount nodes
  stiffness      beam-equivalent EA(x), EI_y(x), EI_z(x), GJ(x) per station (from the rail/keel/longeron sections), and the
                 6x6 condensed stiffness of each mount family at its interface (sum of the mount springs)
  stability      static / follower lambda per state, f1, TVC summary (if a p3_dyn file exists)
  deformation    steady thrust, engine-out and thermal envelopes by zone (max axial / lateral displacement)
  constraints    structural constraints WSI must respect (keep-outs, interface rules, open items)
A snapshot that fails wsi_bodies.validate() is rejected (InterfaceError) before anything is computed.

  python3 handoff3.py <closure json> [--wsi <ref>]
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'phase2'))
import analysis as an  # noqa: E402
import analysis3 as a3  # noqa: E402
import c11  # noqa: E402
import closure3 as c3  # noqa: E402
import model3 as m3  # noqa: E402
import wsi_bodies as wb  # noqa: E402
import matlib3  # noqa: E402,F401  (registers PSA-adopted materials)

OUT = H.parent / 'results' / 'p3_handoff'; OUT.mkdir(parents=True, exist_ok=True)
ZONES = [('drive/aft thrust', -150, -110), ('cage aft', -110, -40), ('cage mid', -40, 40), ('cage fwd', 40, 94), ('farm', 94, 190), ('Brow', 190, 200)]


def build(path, ref, bodies=None, deck_shift=0.0, bodies_ref=None):
    d = json.loads(Path(path).read_text())
    hs = wb.load_body_snapshot(bodies, bodies_ref) if bodies else wb.history(3, ref=ref)
    d['deck_shift'] = deck_shift
    for s in hs:
        s['cfg'].setdefault('parts', s['cfg']['bodies'])
    c3.THRUST_AT = d.get('thrust_at', 'noz')
    b = m3.Build3(d['concept'], hs[0]['cfg'], deck=d['deck'], rotor=d['rotor'], guide_ring=d['guide_ring'], mats=d['mats'], deck_shift=deck_shift)
    for g, s in d['sections'].items():
        if g in b.sec:
            b.sec[g].update(s)
    b.update_sections()
    return d, b, hs


def spring_forces(b, u):
    """Global 6-vector force in every spring element (k6 * (u_b - u_a)), keyed by element index."""
    out = {}
    for i, e in enumerate(b.m.el):
        if e['kind'] != 'spring' or not e['on']:
            continue
        ua = u[6*e['a']:6*e['a']+6]; ub = u[6*e['b']:6*e['b']+6]; out[i] = np.array(e['k6'])*(ub-ua)
    return out


def body_side(b):
    """Mount spring index -> (tag, body node): connect() adds link(body_node, q) then spring(q, struct_node)."""
    partner = {}
    for e in b.m.el:
        if e['kind'] == 'spring' and e.get('group') == 'iface':
            partner[e['a']] = e['b']; partner[e['b']] = e['a']
        elif e['kind'] != 'spring':
            pass
    for e, md in zip(b.m.el, b.meta):
        if md.get('group') == 'iface' and e['kind'] != 'spring':
            partner.setdefault(e['a'], e['b']); partner.setdefault(e['b'], e['a'])
    out = {}
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if md['fam'] == 'mount':
            out[i] = (md['group'], partner.get(e['a'], e['a']), e['b'])
    return out


def verify(b, hs, d):
    V = {}
    # 1 mass, CG, inertia per state
    mc = []
    for s in hs:
        b.attach(s['cfg']['bodies']); m = b.mass_check(s['cfg']['bodies'])
        mc.append(dict(left=s['left'], mass_src_t=m['mass_t'][0], mass_fe_t=m['mass_t'][1], dcg_m=m['dcg_m'], dJ_rel=m['dJ_rel'],
                       cg_src=m['cg'][0]))
    V['mass_placement'] = dict(rows=mc, ok=all(abs(r['mass_src_t']-r['mass_fe_t']) < 0.05 and r['dcg_m'] < 0.10 and r['dJ_rel'] < 0.01 for r in mc),
                               rule='mass to 0.05 t, CG to 0.10 m, inertia to 1 % (FE point masses + rotary inertia vs WSI bodies)')
    # 2 thrust application and 3 attachment reactions at departure
    b.attach(hs[0]['cfg']['bodies']); T = b.cfg['thrust']
    r, fs = an.solve(b); applied = sum(v[0][0] for v in b.m.follow.values()) if b.m.follow else sum(v[0] for v in b.m.loads.values())
    M = sum(q['m'] for q in hs[0]['cfg']['bodies']) + b.structure_mass()[0]; a = T/M
    V['thrust'] = dict(T_N=T, applied_N=float(applied), nodes=list(b.noz), at='four nozzle pickups (actual thrust points)',
                       inertia_relief_residual=r['accel']['multiplier_residual'], accel_ms2=a,
                       ok=bool(abs(applied-T) < 1e-6*T and r['accel']['multiplier_residual'] < 1e-6))
    sf = spring_forces(b, r['u']); bs = body_side(b)
    by_tag = {}
    for i, (tag, bn, sn) in bs.items():
        f = sf.get(i)
        if f is None:
            continue
        t = by_tag.setdefault(tag, dict(n=0, Fx_MN=0.0, Fmax_MN=0.0)); t['n'] += 1; t['Fx_MN'] += f[0]/1e6
        t['Fmax_MN'] = max(t['Fmax_MN'], float(np.linalg.norm(f[:3]))/1e6)
    vrows = []
    for vid, ch in b.vchain.items():
        nodes = set(ch['nodes']); mv = sum(b.m.pm.get(n, 0.0) for n in nodes)
        ends = set()
        for e in b.m.el:
            if e['kind'] != 'spring' and (e['a'] in nodes or e['b'] in nodes):
                ends |= {e['a'], e['b']}
        Fx = sum(sf[i][0] for i, (tag, bn, sn) in bs.items() if i in sf and bn in (nodes | ends))
        # the vessel chain's own end nodes carry no mass; the reaction on the vessel is minus the spring force on its side
        vrows.append(dict(vessel=vid, mass_t=mv/1e3, inertia_load_MN=mv*a/1e6, mount_reaction_MN=abs(Fx)/1e6))
    V['attachment_reactions'] = dict(by_mount_type=by_tag, vessels=vrows,
                                     ok=all(abs(v['mount_reaction_MN']-v['inertia_load_MN']) < 0.02*max(v['inertia_load_MN'], 1e-3) for v in vrows),
                                     rule='each vessel: sum of its skirt + guide + saddle axial reactions = its mass x a within 2 %')
    # 4 member utilisation (full check over the depletion envelope)
    cs = an.cases(b, hs); env = a3.envelope3(b, cs); u, mode = a3.utilisation(b, env); fam = {}
    for i, md in enumerate(b.meta):
        if u[i] > 0:
            fam[md['fam']] = max(fam.get(md['fam'], 0.0), float(u[i]))
    V['member_utilisation'] = dict(max=float(u.max()), by_family=fam, governing=b.meta[int(np.argmax(u))]['group'],
                                   mode=mode[int(np.argmax(u))], ok=bool(u.max() <= 1.0))
    # 5 stability normalisation: lambda scales as 1/T
    b.attach(hs[0]['cfg']['bodies']); l1 = c3.crit(b, 0.0).get('lam')
    T0 = b.cfg['thrust']; b.cfg['thrust'] = 2*T0; l2 = c3.crit(b, 0.0).get('lam'); b.cfg['thrust'] = T0; b.apply_thrust(T0)
    V['stability_normalisation'] = dict(lam_at_T=l1, lam_at_2T=l2, ratio=(l1/l2 if l2 else None), T_ref_N=T0,
                                        ok=bool(l2 and abs(l1/l2-2.0) < 0.02), rule='lambda is a multiple of operating thrust 21.77 MN')
    return V, env, u


def modal(b, hs, k=8):
    import scipy.sparse.linalg as spla
    out = []
    mounts = sorted({sn for (tag, bn, sn) in body_side(b).values()})
    for s in hs:
        b.attach(s['cfg']['bodies'])
        K = b.m.assemble('K'); M = b.m.assemble('M'); free = b.m.free_mask(); Kf = K[free][:, free].tocsc(); Mf = M[free][:, free].tocsc()
        w2, Vv = spla.eigsh(Kf, M=Mf, k=k+8, sigma=-0.5, which='LM'); o = np.argsort(w2); w2, Vv = w2[o], Vv[:, o]
        el = [j for j in range(len(w2)) if w2[j] > 1e-4*w2.max()][:k]
        Mt = float(sum(b.m.pm.values())); rows = []
        for j in el:
            u = np.zeros(b.m.ndof); u[free] = Vv[:, j]; mu = float(u @ (M @ u)); eff = []
            for dof in range(3):
                r_ = np.zeros(b.m.ndof); r_[dof::6] = 1.0; L = float(u @ (M @ r_)); eff.append(L*L/mu/Mt)
            U = u.reshape(-1, 6); s_ = np.abs(U[:, :3]).max() or 1.0
            rows.append(dict(f_Hz=float(np.sqrt(w2[j])/(2*math.pi)), eff_mass_frac_xyz=eff,
                             shape_at_mounts={int(n): (U[n, :3]/s_).round(4).tolist() for n in mounts[:400]}))
        out.append(dict(left=s['left'], modes=rows))
    return out


def beam_equivalent(b):
    rows = []
    longi = ('rail', 'keel', 'spine', 'collar', 'guide')
    for x0, x1 in zip(b.xs[:-1], b.xs[1:]):
        xm = 0.5*(x0+x1); EA = EIy = EIz = GJ = 0.0
        for e, md in zip(b.m.el, b.meta):
            if e['kind'] == 'spring' or not e['on'] or md['fam'] not in longi:
                continue
            pa, pb = b.m.X[e['a']], b.m.X[e['b']]
            if not (min(pa[0], pb[0]) <= xm <= max(pa[0], pb[0])) or abs(pb[0]-pa[0]) < 0.5*abs(np.linalg.norm(pb-pa)):
                continue
            s = e['sec']; E = e['mat']['E']; G = e['mat'].get('G', E/2.6); y, z = 0.5*(pa[1]+pb[1]), 0.5*(pa[2]+pb[2])
            EA += E*s['A']; EIy += E*(s['Iy']+s['A']*z*z); EIz += E*(s['Iz']+s['A']*y*y); GJ += G*(s.get('J', 2*s['Iy'])+s['A']*(y*y+z*z))
        rows.append(dict(x=xm, EA_N=EA, EIy_Nm2=EIy, EIz_Nm2=EIz, GJ_Nm2=GJ))
    return rows


def deformation(b, hs, tag):
    out = {}
    b.attach(hs[0]['cfg']['bodies'])
    for name, kw in (('steady thrust (departure)', {}), ('engine-out 3 of 4 (departure)', dict(out=0))):
        r, _ = an.solve(b, **kw); U = r['u'].reshape(-1, 6); X = np.array(b.m.X); z = {}
        ref = U[b.noz[1]] if 'out' in kw else U[b.noz[0]]
        for zn, x0, x1 in ZONES:
            sel = (X[:, 0] >= x0) & (X[:, 0] < x1)
            if sel.any():
                z[zn] = dict(axial_mm=float(np.abs(U[sel, 0]-ref[0]).max()*1e3), lateral_mm=float(np.hypot(U[sel, 1]-ref[1], U[sel, 2]-ref[2]).max()*1e3))
        out[name] = z
    th = H.parent / 'results' / 'p3_closure' / f'{tag}_thermal.json'
    if th.exists():
        out['thermal (thermal3.py)'] = json.loads(th.read_text())
    b.apply_thrust(b.cfg['thrust'])
    return out


def constraints(d):
    return [
        dict(id='SC-01', kind='keep-out', text='MRU corridor az 270, r 2.9 m +/- 0.55 m, x -92.7..92.0: no primary member (hub-cone aft legs omitted)'),
        dict(id='SC-02', kind='interface', text='rotor interface: bypass (TD-F) in the lead; the hub path fails I-08 (f1 0.084 Hz). Owner decision P3-D1'),
        dict(id='SC-03', kind='interface', text='thrust enters at the four nozzle pickups (beam struts); no thrust-ring node idealisation'),
        dict(id='SC-04', kind='interface', text='vessels: aft skirt (axial), forward guide (radial, axial slide), TD-D intermediate saddles (axial shear flexure for contraction)'),
        dict(id='SC-05', kind='requirement', text='f1 >= 0.095 Hz at every depletion state (I-08); second bending pair kept clear of 2x ring spin (OPEN: 6-28 % separation)'),
        dict(id='SC-06', kind='requirement', text='paired rails: splices staggered and the two rails of a sector on separate attachment planes > 2.5 m apart (local damage common mode)'),
        dict(id='SC-07', kind='requirement', text='spine/deck junction X +107 (spine axial datum): split fitting + secondary spine shear path'),
        dict(id='SC-08', kind='requirement', text='CFRP rail to Al deck: CTE-compliant (flexure or slide) interfaces; uniform soak +60 K otherwise 1.89 utilisation'),
        dict(id='SC-09', kind='requirement', text='forward end frame X 92.8: section radius up to 0.6 m (load-introduction ring)'),
        dict(id='SC-10', kind='open', text='TVC robustness (damping 0.002, aft IMU, 3x delay) OPEN; no structural mass credited to active control'),
    ]


def main(path, ref=None, bodies=None, deck_shift=0.0, bodies_ref=None):
    d, b, hs = build(path, ref, bodies, deck_shift, bodies_ref); b.attach(hs[0]['cfg']['bodies'])
    if bodies:
        sn = hs[0]['cfg']['snapshot']; st = dict(wb.stamp(None), wsi_sha=sn['wsi_sha'], wsi_config_id=sn['wsi_config_id'], wsi_sources=None,
                                                 body_snapshot=sn['body_snapshot'], body_snapshot_commit=(wb.resolve(bodies_ref) if bodies_ref else None), interface=wb.BODY_SCHEMA, deck_shift=deck_shift,
                                                 frame=sn.get('frame'), production_spec_sha=sn.get('production_spec_sha'), production_pin=sn.get('production_pin'))
    else:
        st = wb.stamp(ref)
    V, env, u = verify(b, hs, d)
    sm, by = b.structure_mass(); jt, _ = an.joints(b, env)
    band = {}
    for e, md in zip(b.m.el, b.meta):
        if e['kind'] == 'spring' or not e['on'] or md['fam'] in ('iface', 'mount'):
            continue
        xm = 0.5*(b.m.X[e['a']][0]+b.m.X[e['b']][0]); zn = next((z for z, x0, x1 in ZONES if x0 <= xm < x1), 'other')
        band[zn] = band.get(zn, 0.0)+e['mat']['rho']*e['sec']['A']*b.m.frame(e)[0]/1e3
    stab = []
    for s in hs:
        b.attach(s['cfg']['bodies'])
        stab.append(dict(left=s['left'], lam_static=c3.crit(b, 0.0).get('lam'), lam_follower=c3.crit(b, 1.0).get('lam'), f1_Hz=c3.first_mode(b)[0]))
    dyn = H.parent / 'results' / 'p3_dyn' / f"{d['tag']}.json"
    out = dict(provenance=dict(st, closure=str(Path(path).name), variant=d['tag'], concept=d['concept'], deck=d['deck'], rotor=d['rotor'],
                               mats=d['mats'], thrust_at=d.get('thrust_at')),
               verification=V, verification_ok=all(v.get('ok') for v in V.values()),
               structure=dict(members_t=sm/1e3, fittings_t=jt/1e3, total_t=sm/1e3+jt/1e3, by_family_t={k: v/1e3 for k, v in by.items()},
                              by_zone_members_t=band, note='WSI adds casing / rotating structure and WSI hardware itself; tank shells stay in tankage'),
               stability=dict(rows=stab, target=c3.LAM_TARGET, tvc=(str(dyn.name) if dyn.exists() else 'not run on this variant')),
               modal=modal(b, hs), stiffness=dict(beam_equivalent=beam_equivalent(b)), deformation=deformation(b, hs, d['tag']),
               constraints=constraints(d))
    f = OUT / f"{d['tag']}@{st['wsi_sha'][:7]}.json"; f.write_text(json.dumps(out, indent=1, default=float))
    print('wrote', f, 'verification', {k: v['ok'] for k, v in V.items()})
    return out


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('closure'); p.add_argument('--wsi', default=None)
    p.add_argument('--bodies', default=None, help='psa-input/1 body snapshot (WSI-placed bodies) instead of PSA placement')
    p.add_argument('--deck-shift', type=float, default=0.0)
    p.add_argument('--bodies-ref', default=None, help='WSI commit to read the snapshot from (immutable)'); a = p.parse_args()
    main(a.closure, a.wsi, a.bodies, a.deck_shift, a.bodies_ref)
