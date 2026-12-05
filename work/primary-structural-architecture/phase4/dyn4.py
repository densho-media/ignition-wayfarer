"""PSA Phase IV.4: active flexible-body control, robustness (owner 2026-12-03, P3-D5: continue; no mass credit until robust).

Built on phase3/dyn3.py (modal plant: rigid pitch/yaw + 40 elastic modes, gimbal lag, Pade delay, first-order sensor filter, PD on an
IMU) with these changes:

  thrust field   the geometric stiffness of the plant now comes from thrust at the four nozzle pickups (dyn3 still used the retired
                 12 thrust-ring nodes, owner P3-D2);
  notch          a second-order notch at the first elastic frequency in both sensor paths (depth zeta_z/zeta_p = 0.05/0.5), tuned
                 from the FE (mistuned x0.8 / x1.2 as modal-estimation error);
  IMU            WSI-agreed navigation plate at the first-bending node, WSI-frame X 88.75 (with the star trackers), against the dyn3
                 X 40 spine node and an aft backup at X -80 (sensor failure: switch to the backup);
  checks         delay x1..x5, structural damping 0.002, gimbal-out, gain x0.5, saturation (gimbal +-2 deg position limit) in time;
  histories      startup 0 -> 1 and shutdown 1 -> 0 with a 0.5 deg gimbal hard-over, ramp times from the coupled response: a ramp of
                 k x T1 (T1 = 1/f1) leaves no residual first-mode vibration (input shaping), so the profile is derived, not assumed;
  ring           rotor imbalance (PROTOTYPE 15 000 kg m: 500 kg at 30 m) at 1x and 2x spin (4 rpm), closed-loop forced response.

  python3 dyn4.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
P3 = H.parent / 'phase3'
sys.path.insert(0, str(P3)); sys.path.insert(0, str(H.parent / 'phase2'))
import case3 as cs3  # noqa: E402
import dyn3  # noqa: E402

OUT = H.parent / 'results' / 'p4_dyn'; OUT.mkdir(parents=True, exist_ok=True)
CLOSURE = H.parent / 'results' / 'p3_closure' / 'WSI10K_it0@e7871cd.json'
# optional argv[1]: any closure carrying its own WSI body snapshot (Phase IV+ closures); rebuilt from that snapshot
if len(sys.argv) > 1 and sys.argv[1].endswith('.json'):
    CLOSURE = Path(sys.argv[1]).resolve()
SNAP, SNAP_REF = 'work/wayfarer-systems-integration/results/final/psa_input_WSI-1.0.json', '90b3dfd'
ZZ, ZP = 0.05, 0.5
DMAX = math.radians(2.0)
IMBALANCE = 15000.0      # kg m


def thrust_field_noz(b, lam=1.0):
    T = b.cfg['thrust']*lam; b.m.loads = {}; b.m.follow = {}
    for n in b.noz:
        b.m.thrust(n, (T/4, 0.0, 0.0), follower=True)
    r = b.m.solve_static(inertia_relief=True); fs = b.m.element_forces(r['u'])
    return [f['N'] if f else 0.0 for f in fs], b.m.follower_stiffness(), list(b.noz)


def plant4(b, B, lam, imu, notch_hz=None, authority=1.0, kscale=1.0, mscale=1.0, zeta=dyn3.ZETA, gain=1.0, tau_d=dyn3.TAU_D):
    n = B['k'].shape[0]; T = b.cfg['thrust']*lam
    w = B['w']*math.sqrt(kscale/mscale); m = B['m']*mscale; k = np.diag(w**2)*mscale; k[:2, :2] = 0.0
    k = k + lam*(B['g'] + B['lf']); c = np.diag(2*zeta*w)*mscale
    X = np.array(b.m.X); l = abs(B['c'][0] - X[b.noz[0]][0]); Tn = max(b.cfg['thrust'], 1.0)
    mi = np.linalg.inv(m); NS = 2*n+16; A = np.zeros((NS, NS)); Bd = np.zeros((NS, 2))
    A[:n, n:2*n] = np.eye(n); A[n:2*n, :n] = -mi @ k; A[n:2*n, n:2*n] = -mi @ c
    wn = 2*math.pi*notch_hz if notch_hz else None; kN = 2*(ZZ-ZP)*wn if wn else 0.0
    for j, (pl, fdof, rdof, sgn) in enumerate((('pitch', 2, 4, 1.0), ('yaw', 1, 5, -1.0))):
        o = 2*n+8*j; dl, pd, lt, lr, a1, a2, c1, c2 = range(o, o+8)
        bu = sgn*dyn3.influence(b, B, b.noz, fdof)*T*authority; cy = dyn3.influence(b, B, [imu], rdof)
        J = dyn3.rigid_inertia(b, B, pl)*mscale
        Kp = gain*J*dyn3.WC**2/(Tn*l); Kd = gain*2*dyn3.ZC*dyn3.WC*J/(Tn*l)
        A[n:2*n, dl] = mi @ bu; Bd[n:2*n, j] = mi @ bu
        A[lt, :n] = cy/dyn3.TAU_S; A[lt, lt] -= 1/dyn3.TAU_S
        A[lr, n:2*n] = cy/dyn3.TAU_S; A[lr, lr] -= 1/dyn3.TAU_S
        yth = np.zeros(NS); yrt = np.zeros(NS); yth[lt] = 1.0; yrt[lr] = 1.0
        for (s1, s2, src, y) in ((a1, a2, lt, yth), (c1, c2, lr, yrt)):
            if wn:
                A[s1, s2] = 1.0; A[s2, s1] = -wn*wn; A[s2, s2] = -2*ZP*wn; A[s2, src] += 1.0; y[s2] += kN
            else:
                A[s1, s1] = A[s2, s2] = -1.0
        u_row = -Kp*yth - Kd*yrt
        A[pd, :] += (2.0/tau_d)*u_row; A[pd, pd] -= 2.0/tau_d
        ud = 2*np.eye(NS)[pd] - u_row
        A[dl, :] += ud/dyn3.TAU_A; A[dl, dl] -= 1.0/dyn3.TAU_A
    return A, Bd


def first_elastic_hz(B):
    return float(B['w'][2]/(2*math.pi))


def criteria(b, B, imu, notch):
    m = lambda A: dyn3.margins(A)  # noqa: E731
    r = dict(nominal=m(plant4(b, B, 1.0, imu, notch)[0]))
    r['gain_margin_x'] = next((f for f in (1.5, 2, 3, 4, 6) if not m(plant4(b, B, 1.0, imu, notch, gain=f)[0])['stable']), '>6')
    r['delay_margin_x'] = next((f for f in (1.5, 2, 3, 4, 5) if not m(plant4(b, B, 1.0, imu, notch, tau_d=dyn3.TAU_D*f)[0])['stable']), '>5')
    r['zeta_0.002'] = m(plant4(b, B, 1.0, imu, notch, zeta=0.002)[0])
    r['k0.85'] = m(plant4(b, B, 1.0, imu, notch, kscale=0.85)[0]); r['k1.15'] = m(plant4(b, B, 1.0, imu, notch, kscale=1.15)[0])
    r['gimbal_out'] = m(plant4(b, B, 1.0, imu, notch, authority=0.75)[0]); r['gain_x0.5'] = m(plant4(b, B, 1.0, imu, notch, gain=0.5)[0])
    r['delay_x3_zeta_0.002'] = m(plant4(b, B, 1.0, imu, notch, zeta=0.002, tau_d=3*dyn3.TAU_D)[0])
    return r


def history(b, B, imu, notch, profile, t_ramp, t_end=None, dt=0.05, hardover=math.radians(0.5)):
    """Startup ('up', 0 -> 1) or shutdown ('down', 1 -> 0) with a hard-over gimbal offset while thrust is on; gimbal position
    limited to +-2 deg. Implicit trapezoid with lambda-interpolated plant (all lambda terms are linear)."""
    n = B['k'].shape[0]; A1, Bd = plant4(b, B, 1.0, imu, notch); A0, _ = plant4(b, B, 0.0, imu, notch); NS = A1.shape[0]
    t_end = t_end or (t_ramp + 60.0); x = np.zeros(NS); peak = 0.0; resid = 0.0; dl = [2*n, 2*n+8]; I = np.eye(NS)
    for i in range(int(t_end/dt)):
        t = i*dt; s = min(1.0, t/t_ramp) if t_ramp > 0 else 1.0
        lam = s if profile == 'up' else 1.0-s
        A = A0+lam*(A1-A0); f = np.zeros(NS)
        if lam > 0:
            f += (Bd[:, 0]+Bd[:, 1])*0.0
            f[2*n] += hardover/dyn3.TAU_A*lam
        x = np.linalg.solve(I-0.5*dt*A, (I+0.5*dt*A) @ x + dt*f)
        for d in dl:
            x[d] = max(-DMAX, min(DMAX, x[d]))
        if i % 4 == 0:
            up = B['Phi'][:, 2:] @ x[2:n]; a = float(np.abs(up).max()); peak = max(peak, a)
            if t > t_ramp + 20.0:
                resid = max(resid, a)
    return dict(profile=profile, t_ramp=t_ramp, peak_elastic_m=peak, residual_after_ramp_m=resid)


def ring_forced(b, B, imu, notch, harmonic):
    """Closed-loop steady response to a rotating imbalance force at the ring station (both lateral axes, quadrature)."""
    n = B['k'].shape[0]; A, _ = plant4(b, B, 1.0, imu, notch); NS = A.shape[0]
    Om = dyn3.RING_RPM*2*math.pi/60*harmonic; F = IMBALANCE*(dyn3.RING_RPM*2*math.pi/60)**2*(1.0 if harmonic == 1 else 0.2)
    xr = min(b.spine, key=lambda x: abs(x-97.3)); nd = b.sp(xr)
    by = np.zeros(NS); bz = np.zeros(NS); mi = np.linalg.inv(B['m'])
    by[n:2*n] = mi @ dyn3.influence(b, B, [nd], 1); bz[n:2*n] = mi @ dyn3.influence(b, B, [nd], 2)
    rhs = F*(by + 1j*bz); x = np.linalg.solve(1j*Om*np.eye(NS)-A, rhs)
    u = B['Phi'][:, 2:] @ x[2:n]
    return dict(harmonic=harmonic, f_Hz=Om/(2*math.pi), force_N=F, peak_elastic_m=float(np.abs(u).max()),
                nearest_mode_sep=float(np.min(np.abs(B['w'][2:12]/Om-1))))


def main():
    d, b, hs, bkw = (cs3.load_case(CLOSURE, None, SNAP, SNAP_REF, dict(deck_shift=0.65, mru_lanes=True)) if CLOSURE.name.startswith('WSI10K') else cs3.load_case(CLOSURE, None, None, None, {}, n=3))
    st = cs3.provenance(d, hs, None, SNAP_REF if CLOSURE.name.startswith('WSI10K') else None, bkw); rows = []
    imus = {'nav plate X 88.75': min(b.spine, key=lambda x: abs(x-88.75)), 'dyn3 X 40': min(b.spine, key=lambda x: abs(x-40.0)),
            'aft backup X -80': min(b.spine, key=lambda x: abs(x+80.0))}
    for s in [h for h in hs if h['left'] in (1.0, 0.5, 0.0)]:
        b.attach(s['cfg']['bodies']); N, Lf, _ = thrust_field_noz(b, 1.0); B = dyn3.basis(b, N, Lf); f1 = first_elastic_hz(B)
        row = dict(left=s['left'], f_elastic_Hz=[float(x/(2*math.pi)) for x in B['w'][2:8]], f1_Hz=f1, imu={})
        for name, xs in imus.items():
            imu = b.sp(xs); row['imu'][name] = {}
            for nm, nf in (('no notch', None), ('notch', f1), ('notch x0.8', 0.8*f1), ('notch x1.2', 1.2*f1)):
                row['imu'][name][nm] = criteria(b, B, imu, nf)
            print(f"left {s['left']:.2f} {name:18s} " + '  '.join(f"{nm}: {'S' if v['nominal']['stable'] else 'U'} gm {v['gain_margin_x']} dm {v['delay_margin_x']} z2 {'S' if v['zeta_0.002']['stable'] else 'U'} d3z2 {'S' if v['delay_x3_zeta_0.002']['stable'] else 'U'}"
                                                                for nm, v in row['imu'][name].items()), flush=True)
        imu = b.sp(imus['nav plate X 88.75']); T1 = 1/f1
        row['histories'] = [history(b, B, imu, f1, p, t) for p in ('down', 'up') for t in (2.0, 0.5*T1, T1, 1.5*T1, 2*T1, 30.0)]
        for h in row['histories']:
            print(f"   {h['profile']:4s} ramp {h['t_ramp']:6.1f} s  peak {h['peak_elastic_m']:.3f} m  residual {h['residual_after_ramp_m']:.4f} m", flush=True)
        row['ring'] = [ring_forced(b, B, imu, f1, hh) for hh in (1, 2)]
        print('   ring', [(r['harmonic'], round(r['peak_elastic_m']*1e3, 2), round(r['nearest_mode_sep'], 2)) for r in row['ring']], flush=True)
        rows.append(row)
    out = dict(provenance=dict(st, closure=CLOSURE.name), notch=dict(zeta_z=ZZ, zeta_p=ZP), gimbal_limit_deg=2.0, imbalance_kgm=IMBALANCE, rows=rows)
    f = OUT/f"{d['tag']}@{st['wsi_sha'][:7]}.json"; f.write_text(json.dumps(out, indent=1, default=float)); print('wrote', f)


if __name__ == '__main__':
    main()
