"""PSA Phase IV.5b: damaged-state transient (owner 2026-12-03 15:02Z: quasi-static residual lambda is not evidence of a safe shutdown).

The ship is in steady thrust (intact inertia-relief equilibrium u0). At t = 0 the damage removes its members instantly (or over a
rupture time t_r: their stiffness is phased out linearly). The structure then responds dynamically while the propulsion system
detects the fault (delay t_d) and ramps thrust to zero over t_s (R8: fast shutdown). Linear implicit Newmark (average acceleration)
on the full free-free FE model:

    M u'' + C u' + (K_d + K_G) u = P F(t)

  - u is deformation in the inertia-relief frame; P removes the rigid-body share of the load (the ship accelerates as a whole);
  - K_G is the geometric stiffness of the damaged static solution at full thrust, held constant: conservative during the ramp-down,
    since the compressive preload that softens the structure falls with thrust;
  - C = beta K (stiffness-proportional, zeta at the reference frequency); mass-proportional damping would drag the rigid modes;
  - rupture: the removed members' end forces at t = 0 are released over t_r (equivalent to removing their stiffness for a linear
    structure that starts in equilibrium).

Outputs per event and state: peak accidental (factor 1.0) utilisation per member over the history, its time, the dynamic
amplification on the redistributed increment DAF = (u_dyn - u_intact)/(u_static_damaged - u_intact) for the governing members,
members newly above max(1, 1.02 x intact) (a dynamic chain the quasi-static check does not see), and peak displacement.

    python3 phase4/transient4.py <closure json> --event <name substring> [--event ...] [--td 0.2 --ts 2.0 --tr 0.0 --zeta 0.01]
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent/'phase3')); sys.path.insert(0, str(H.parent/'phase2'))
import analysis as an  # noqa: E402
import case3 as cs3  # noqa: E402
import failsafe3 as fs  # noqa: E402
import damage_geo3 as dg  # noqa: E402
import matlib3  # noqa: E402,F401

OUT = H.parent/'results'/'p4_transient'; OUT.mkdir(parents=True, exist_ok=True)


def thrust_scale(t, td, ts, shut=True):
    if not shut or t <= td:
        return 1.0
    return max(0.0, 1.0-(t-td)/ts) if ts > 0 else 0.0


def zone_members(b, off, bays=3):
    X = np.array(b.m.X); xs = [X[b.m.el[i][q]][0] for i in off for q in ('a', 'b')]
    lo, hi = min(xs)-bays*b.bay, max(xs)+bays*b.bay; out = []
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if e['kind'] == 'spring' or not e['on'] or md['fam'] in fs.SKIP or md['group'] not in b.sec:
            continue
        xm = 0.5*(X[e['a']][0]+X[e['b']][0])
        if lo <= xm <= hi or md['fam'] in ('spine',):
            out.append(i)
    return out


def utils_subset(b, u, idx, factor=1.0):
    """fs.utils for a subset of members (forces from the displacement field u)."""
    import analysis3 as a3
    import model as mdl
    out = np.zeros(len(idx))
    for j, i in enumerate(idx):
        e = b.m.el[i]; md = b.meta[i]
        L, R, T = b.m.frame(e); ul = T @ u[b.m._dofs(e)]; f = b.m.k_local(L, e['sec'], e['mat'], e['kind']) @ ul
        s = b.sec[md['group']]; mat = mdl.mat(s['mat']); A, I, S = an.tube_props(np.array(s['r']), np.array(s['t']))
        k = factor/a3.LF
        v, _ = a3.check3(mat, A, I, S, s['r'], s['t'], L, k*max(-f[6], 0), k*max(f[6], 0),
                         k*math.hypot(max(abs(f[4]), abs(f[10])), max(abs(f[5]), abs(f[11]))), k*abs(f[9]), k*math.hypot(f[7], f[8]))
        out[j] = float(v)
    return out


def run_event(b, off, s, args, label):
    b.attach(s['cfg']['bodies'])
    # intact equilibrium
    r0, f0 = an.solve(b); u0 = r0['u']; F = b.m.load_vector()
    M = b.m.assemble('M'); Phi, _ = b.m.rigid_modes(M)
    MPhi = M @ Phi; P = lambda v: v - MPhi @ np.linalg.solve(Phi.T @ MPhi, Phi.T @ v)  # noqa: E731
    Fd = P(F)
    zone = [i for i in zone_members(b, off) if i not in set(off)]
    ui = utils_subset(b, u0, zone)
    Ki = b.m.assemble('K')
    for i in off:
        b.m.el[i]['on'] = False
    Kd0 = b.m.assemble('K'); Krem = (Ki - Kd0).tocsr()
    added = fs.reattach(b, off)
    try:
        rd, fd = an.solve(b); ud = rd['u']
        Nd = np.array([f['N'] if f is not None else 0.0 for f in fd])
        Kd = b.m.assemble('K'); KG = b.m.assemble('G', N=Nd)
        Keff = (Kd + (KG if args.kg else 0*KG)).tocsr()
        uds = utils_subset(b, ud, zone)
        # pre-damage equilibrium with the same operator: (Keff + Krem) u_init = Fd, rigid content removed (Lagrange, as solve_static)
        Cm = sp.csr_matrix(MPhi)
        sol = spla.splu(sp.bmat([[Keff + Krem, Cm], [Cm.T, None]]).tocsc()).solve(np.r_[Fd, np.zeros(6)]); u_init = sol[:b.m.ndof]
        fe0 = P(Krem @ u_init)
        # Newmark average acceleration; the lost members' force fe0 is released over t_r (>= one step): Keff u = Fd s(t) + (1-rel) fe0
        dt = args.dt; beta_n, gamma = 0.25, 0.5; tr = max(args.tr, dt)
        w_ref = 2*math.pi*args.fref; C = (2*args.zeta/w_ref)*Keff
        a0 = 1/(beta_n*dt*dt); a1 = gamma/(beta_n*dt)
        lu = spla.splu((Keff + a0*M + a1*C).tocsc())
        def force(t):
            return Fd*thrust_scale(t, args.td, args.ts, not args.no_shutdown) + (1.0-min(1.0, t/tr))*fe0
        u = u_init.copy(); v = np.zeros_like(u); acc = np.zeros_like(u)
        ui = utils_subset(b, u_init, zone)
        nsteps = int(round(args.tend/dt)); peak = ui.copy(); tpeak = np.zeros(len(zone)); umax = 0.0
        hist = []
        for n in range(1, nsteps+1):
            t = n*dt
            rhs = force(t) + M @ (a0*u + (1/(beta_n*dt))*v + (1/(2*beta_n)-1)*acc) + C @ (a1*u + (gamma/beta_n-1)*v + dt*(gamma/(2*beta_n)-1)*acc)
            un = lu.solve(rhs)
            an_ = a0*(un-u) - (1/(beta_n*dt))*v - (1/(2*beta_n)-1)*acc
            v = v + dt*((1-gamma)*acc + gamma*an_); u = un; acc = an_
            if n % args.every == 0 or n < 40:
                uz = utils_subset(b, u, zone); m_ = uz > peak; peak[m_] = uz[m_]; tpeak[m_] = t
                du = (u-u_init).reshape(-1, 6)[:, :3]; umax = max(umax, float(np.linalg.norm(du, axis=1).max()))
                hist.append((round(t, 4), float(uz.max()), thrust_scale(t, args.td, args.ts, not args.no_shutdown)))
        base = np.maximum(1.0, 1.02*ui)
        inc_s = uds-ui; inc_d = peak-ui
        g = [j for j in np.argsort(-uds)[:8]]
        daf = [dict(group=b.meta[zone[j]]['group'], u_intact=float(ui[j]), u_static_damaged=float(uds[j]), u_dyn_peak=float(peak[j]), t_peak=float(tpeak[j]),
                    daf=float(inc_d[j]/inc_s[j]) if abs(inc_s[j]) > 1e-6 else None) for j in g]
        newly = [dict(group=b.meta[zone[j]]['group'], u=float(peak[j]), static=float(uds[j]), t=float(tpeak[j])) for j in np.where((peak > base) & (uds <= base))[0]]
        over = [dict(group=b.meta[zone[j]]['group'], u=float(peak[j]), static=float(uds[j])) for j in np.where(peak > base)[0]]
        rec = dict(event=label, left=s['left'], n_off=len(off), zone_members=len(zone), u_static_damaged_max=float(uds.max()), u_dyn_max=float(peak.max()),
                   daf_governing=daf, over_dynamic=sorted(over, key=lambda d_: -d_['u'])[:12], newly_over_dynamic=sorted(newly, key=lambda d_: -d_['u'])[:12],
                   n_over_static=int((uds > base).sum()), n_over_dynamic=int((peak > base).sum()), max_disp_change_m=umax, history=hist[::max(1, len(hist)//60)])
    finally:
        for i in off:
            b.m.el[i]['on'] = True
        for i in sorted(added, reverse=True):
            del b.m.el[i]; del b.meta[i]
    return rec


def main(a):
    t0 = time.time()
    d, b, hs, bkw = cs3.load_case(a.closure, None, None, None, {}, n=3); hs = [hs[0], hs[-1]] if a.all_states else [hs[0]]
    st = cs3.provenance(d, hs, None, None, bkw)
    for spec in a.soften:      # stiffness uncertainty: scale the section stiffness of a family (joint compliance, low E); strength unchanged
        fam, k = spec.split('='); k = float(k)
        for e, md in zip(b.m.el, b.meta):
            if md['fam'] == fam and e['kind'] != 'spring':
                e['sec'] = {q: (v*k if q in ('A', 'Iy', 'Iz', 'J') else v) for q, v in e['sec'].items()}
    evs = [e for e in dg.events(b) if any(q in e[1] for q in a.event)]
    if a.spine:
        evs += spine_events(b, a.spine)
    out = []
    for kind, nm, c, R, dd, L in evs:
        off = dg.hit(b, kind, c, R, dd, L) if kind == 'track' else (dg.hit(b, kind, c, R) if kind == 'sphere' else list(c))
        for s in hs:
            rec = run_event(b, off, s, a, nm); out.append(rec)
            print(f"{nm[:60]:60s} left {s['left']:.2f} static {rec['u_static_damaged_max']:.2f} dyn {rec['u_dyn_max']:.2f} over s/d {rec['n_over_static']}/{rec['n_over_dynamic']} "
                  f"newly {[(x['group'], round(x['u'], 2)) for x in rec['newly_over_dynamic'][:4]]} DAF {[(x['group'], x['daf'] and round(x['daf'], 2)) for x in rec['daf_governing'][:3]]}", flush=True)
    tag = a.tag or d['tag']
    res = dict(provenance=dict(st, closure=Path(a.closure).name), method=__doc__.split('\n\n')[1],
               settings=dict(soften=a.soften, td=a.td, ts=a.ts, tr=a.tr, zeta=a.zeta, fref=a.fref, dt=a.dt, tend=a.tend, shutdown=not a.no_shutdown), events=out, seconds=time.time()-t0)
    f = OUT/f"{tag}_{a.label}.json"; f.write_text(json.dumps(res, indent=1, default=float)); print('wrote', f)


def spine_events(b, names):
    """Spine damage classes as explicit member sets (kind 'set'): see r9 study."""
    import r9_classes4 as r9
    return [ev for ev in r9.classes(b) if any(n in ev[1] for n in names)]


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('closure'); p.add_argument('--event', action='append', default=[])
    p.add_argument('--spine', action='append', default=[]); p.add_argument('--tag'); p.add_argument('--label', default='transient')
    p.add_argument('--td', type=float, default=0.2, help='fault detection delay before the ramp-down starts (s)')
    p.add_argument('--ts', type=float, default=2.0, help='thrust ramp-down time (s), R8')
    p.add_argument('--tr', type=float, default=0.0, help='member rupture time (s); 0 = instantaneous')
    p.add_argument('--zeta', type=float, default=0.01); p.add_argument('--fref', type=float, default=5.0)
    p.add_argument('--dt', type=float, default=0.002); p.add_argument('--tend', type=float, default=3.0); p.add_argument('--every', type=int, default=5)
    p.add_argument('--no-shutdown', action='store_true'); p.add_argument('--kg', action='store_true', help='include K_G (unstable for free-free rotations without the follower and inertia terms)'); p.add_argument('--all-states', action='store_true')
    p.add_argument('--soften', action='append', default=[], help='fam=factor, section stiffness scale (e.g. rail=0.88)')
    main(p.parse_args())
