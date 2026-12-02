"""WSI closeout, structural dynamics and flexible-body flight control on the final configuration (WSI-P08, I-07, I-08).

Uses the PSA III.3 model (phase3/dyn3.py: modal basis, two TVC channels, PD on an IMU, actuator lag, Pade delay, sensor filter) on the
final WSI-1.0 structure at five depletion states, and adds two WSI options the PSA run did not have:
  IMU at the bending node   dyn3.node_imu: the spine node where the first elastic pair rotates least relative to the rigid attitude
  structural notch          a second-order notch on the attitude and rate measurements, scheduled on the propellant gauge to the
                            state's first elastic pair (s^2 + 2 zz w s + w^2) / (s^2 + 2 zp w s + w^2), zz 0.02, zp 0.40 (PROTOTYPE)
Criteria (PSA C2-C6, PROTOTYPE): nominal stable with damping margin, gain margin x2, delay margin x2, damping 0.002 stable, frequency
+-15 %, mass +-10 %, degradation (gimbal out, gain x0.5, delay x3, aft IMU), ramp-down C5, ring spin 1x / 2x separation C6.
Ring spin: 4.0 rpm (data/wayfarer_3d.toml habitat rpm) -> 1x 0.0667 Hz, 2x 0.1333 Hz; the elastic pair is scanned over 11 depletion
states for the 2x crossing.

    python3 work/wayfarer-systems-integration/wsi/dynamics.py <closure tag>      # -> results/final/dynamics.json
"""
import json
import math
import sys

import numpy as np

import common
from common import PSA, R
import final as F
import matlib
import closure3 as c3
import dyn3
import run3

ZZ, ZP = 0.02, 0.40


def plant_notch(b, B, lam, imu, f_notch, **kw):
    A0, gains = dyn3.plant(b, B, lam, imu, **kw)
    n = B['k'].shape[0]; N0 = A0.shape[0]; A = np.zeros((N0+8, N0+8)); A[:N0, :N0] = A0
    w = 2*math.pi*f_notch; b1 = 2*(ZZ-ZP)*w
    for j, rdof in enumerate((4, 5)):
        cy = dyn3.influence(b, B, [imu], rdof); o = 2*n+6*j; th, rt = o+2, o+3; s = N0+4*j
        for k, (src, tgt) in enumerate(((slice(0, n), th), (slice(n, 2*n), rt))):
            x1, x2 = s+2*k, s+2*k+1
            A[x1, x2] = 1.0; A[x2, x1] = -w*w; A[x2, x2] = -2*ZP*w; A[x2, src] = cy
            A[tgt, x2] += b1/dyn3.TAU_S
    return A, gains


def criteria(b, B, imu, f_notch=None):
    P = (lambda **kw: plant_notch(b, B, kw.pop('lam', 1.0), imu, f_notch, **kw)[0]) if f_notch else (lambda **kw: dyn3.plant(b, B, kw.pop('lam', 1.0), imu, **kw)[0])
    out = dict(nominal=dyn3.margins(P()))
    out['gain_margin_x'] = next((f for f in (1.5, 2.0, 3.0, 4.0, 6.0) if not dyn3.margins(P(gain=f))['stable']), '>6')
    t0 = dyn3.TAU_D; dm = '>5'
    for f in (1.5, 2.0, 3.0, 5.0):
        dyn3.TAU_D = t0*f
        if not dyn3.margins(P())['stable']:
            dm = f; break
    dyn3.TAU_D = t0
    out['delay_margin_x'] = dm
    out['uncertainty'] = {nm: dyn3.margins(P(**kw)) for nm, kw in (('k0.85', dict(kscale=0.85)), ('k1.15', dict(kscale=1.15)), ('m0.9', dict(mscale=0.9)),
                                                                   ('m1.1', dict(mscale=1.1)), ('zeta0.002', dict(zeta=0.002)))}
    out['degradation'] = dict(gimbal_out=dyn3.margins(P(authority=0.75)), gain_x0_5=dyn3.margins(P(gain=0.5)))
    dyn3.TAU_D = t0*3; out['degradation']['delay_x3'] = dyn3.margins(P()); dyn3.TAU_D = t0
    out['all_pass'] = bool(out['nominal']['stable'] and all(v['stable'] for v in out['uncertainty'].values())
                           and all(v['stable'] for v in out['degradation'].values()) and out['gain_margin_x'] != 1.5 and out['delay_margin_x'] not in (1.5,))
    return out


def build(tag, n_states):
    clo = json.loads((PSA/'results/p3_closure'/f'{tag}.json').read_text()); rows = F.wsi_rows()
    F.configure(clo, 'dyn', rows); matlib.register()
    hs = run3.hist(n_states, 'wsi')
    b = c3.m3.Build3(clo['concept'], hs[0]['cfg'], deck=clo['deck'], rotor=clo['rotor'], guide_ring=clo['guide_ring'], mats=clo['mats'])
    for g, s in clo['sections'].items():
        if g in b.sec:
            b.sec[g].update(s)
    b.update_sections()
    return clo, b, hs


def main(tag):
    clo, b, hs = build(tag, 5); fs = 4.0/60.0; out = dict(tag=tag, ring_rpm=4.0, f_spin_1x=fs, f_spin_2x=2*fs, states=[])
    c3.THRUST_AT = 'noz'; b.attach(hs[0]['cfg']['bodies'])
    out['stability_5_states'] = [{k: v for k, v in r.items() if k != 'mode'} for r in c3.sweep(b, hs, print)]
    (R/'final'/'dynamics.json').write_text(json.dumps(out, indent=1, default=float))
    for s in hs:
        r, B = dyn3.evaluate(b, s['cfg']['bodies'], label=f"left {s['left']:.2f}")
        f1 = r['f_elastic_Hz'][0]; imu40 = b.sp(min(b.spine, key=lambda x: abs(x-40.0))); nr, nnode, nx = dyn3.node_imu(b, B)
        st = dict(left=s['left'], f_elastic_Hz=r['f_elastic_Hz'], psa_baseline=r['planes'], ring_spin=r['ring_spin'], node_imu_x=nx, node_imu_ratio=nr)
        st['notch_imu40'] = criteria(b, B, imu40, f_notch=f1)
        st['node_imu'] = criteria(b, B, nnode)
        st['notch_node_imu'] = criteria(b, B, nnode, f_notch=f1)
        aft = b.sp(min(b.spine, key=lambda x: abs(x-(-80.0))))
        st['notch_aft_imu'] = dyn3.margins(plant_notch(b, B, 1.0, aft, f1)[0])
        st['ramp_notch_node'] = [dyn3.ramp_down(b, B, nnode, t) for t in (2.0, 30.0)]
        out['states'].append(st)
        print(f"left {s['left']:.2f}: f {[round(x, 3) for x in r['f_elastic_Hz'][:4]]}, node IMU x {nx:.0f}; baseline zeta0.002 "
              f"{r['planes']['uncertainty']['zeta0.002']['stable']}, aft {r['planes']['degradation']['imu_aft']['stable']}; notch40 {st['notch_imu40']['all_pass']}, "
              f"node {st['node_imu']['all_pass']}, notch+node {st['notch_node_imu']['all_pass']}, notch aft {st['notch_aft_imu']['stable']}", flush=True)
        (R/'final'/'dynamics.json').write_text(json.dumps(out, indent=1, default=float))
    # 2x spin crossing scan: elastic pair frequency over 11 depletion states (lambda 0 and lambda 1 give nearly the same pair)
    clo, b, hs = build(tag, 11); scan = []
    for s in hs:
        b.attach(s['cfg']['bodies']); f, _ = c3.first_mode(b); scan.append(dict(left=s['left'], f1_Hz=f, sep_2x=f/(2*fs)-1, sep_1x=f/fs-1))
    out['spin_scan'] = scan
    cross = [(a, c) for a, c in zip(scan, scan[1:]) if (a['sep_2x'])*(c['sep_2x']) <= 0]
    out['crossing_2x'] = [dict(between_left=(a['left'], c['left'])) for a, c in cross]
    out['band15_2x_left'] = [x['left'] for x in scan if abs(x['sep_2x']) < 0.15]
    (R/'final'/'dynamics.json').write_text(json.dumps(out, indent=1, default=float))
    print('scan', [(round(x['left'], 1), round(x['f1_Hz'], 4)) for x in scan], 'crossing', out['crossing_2x'])


if __name__ == '__main__':
    main(sys.argv[1])
