"""PSA Phase IV: local checks of the WSI hardening on a hardened closure (phase4/harden4.py), departure state, factor 1.0:
  SH-01  cone-leg forces at the spine-wall saddles (axial and the radial component the Ti inner frame takes as hoop load);
  SH-03  storm-shelter bulkhead demand per ring plane (sum of out-of-plane shear, peak radial link force, root moment);
  SH-08  the station frame under WSI-P17's radiator datum couple (3 x 2.7 MN radial, 120 deg, at the blade azimuths) on top of thrust.
STUDY / PROTOTYPE. Writes results/p4_hardening/<tag>_local.json.

    python3 phase4/harden_local4.py <hardened closure json>
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent/'phase3')); sys.path.insert(0, str(H.parent/'phase2'))
import analysis as an  # noqa: E402
import case3 as cs3  # noqa: E402
import failsafe3 as fs  # noqa: E402
import harden4  # noqa: E402

OUT = H.parent/'results'/'p4_hardening'; OUT.mkdir(parents=True, exist_ok=True)
BLADES = (30.0, 150.0, 270.0); F_DATUM = 2.7e6


def main(path):
    d, b, hs, _ = cs3.load_case(path, None, None, None, {}, n=3); X = np.array(b.m.X); out = dict(closure=Path(path).name)
    b.attach(hs[0]['cfg']['bodies']); r, f = an.solve(b)
    # SH-01
    legs = []
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if md['group'] == 'cone' and e['on']:
            A, B = X[e['a']], X[e['b']]; d_ = (B-A)/np.linalg.norm(B-A); N = f[i]['N']
            legs.append(dict(N_MN=N/1e6, axial_component_MN=N*abs(d_[0])/1e6, radial_component_MN=N*math.hypot(d_[1], d_[2])/1e6,
                             shear_MN=math.hypot(f[i]['Vy'], f[i]['Vz'])/1e6, moment_MNm=math.hypot(f[i]['My'], f[i]['Mz'])/1e6))
    out['SH-01'] = dict(legs=legs, note='saddle: carries N into the spine wall; the inner Ti frame (r 0.80, tube 0.14 x 50 mm) takes the radial components as hoop load')
    hoop = max(abs(q['radial_component_MN']) for q in legs)*1e6/(2*math.pi)   # ring with n=3 point loads: peak hoop ~ P/(2 pi) x ~1.5 (thin-ring)
    A_f = math.pi*(0.14**2-(0.14-0.05)**2); out['SH-01']['frame_hoop_stress_MPa_est'] = 1.5*hoop/A_f/1e6
    # SH-03
    planes = {}
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if md['group'].startswith('bulkhead') and e['on']:
            x = round(X[e['b']][0]+harden4.DX, 2); q = planes.setdefault(x, dict(V_sum_MN=0.0, N_peak_MN=0.0, M_root_peak_MNm=0.0, links=0))
            A, B = X[e['a']], X[e['b']]; d_ = (B-A)/np.linalg.norm(B-A)
            q['links'] += 1; q['N_peak_MN'] = max(q['N_peak_MN'], abs(f[i]['N'])/1e6)
            q['V_sum_MN'] += math.hypot(f[i]['Vy'], f[i]['Vz'])/1e6; q['M_root_peak_MNm'] = max(q['M_root_peak_MNm'], math.hypot(f[i]['My'], f[i]['Mz'])/1e6)
    out['SH-03'] = dict(planes=planes, note='massless link fan standing in for each bulkhead (r 0.30 x 30 mm Al-Li per link); a bulkhead must carry '
                        'V_sum out of plane from r 3.66 to the spine wall with the root moment, and be in each ring plane')
    # SH-08
    sf = [i for i, md in enumerate(b.meta) if md['group'].startswith('hard:SH-08')]
    fn = sorted({q for i in sf for q in (b.m.el[i]['a'], b.m.el[i]['b'])})
    loads = []
    for az in BLADES:
        n = min(fn, key=lambda q: abs(((math.degrees(math.atan2(X[q][2], X[q][1])) - az + 180) % 360) - 180))
        u = np.array([0.0, X[n][1], X[n][2]]); u /= np.linalg.norm(u); loads.append((n, tuple(F_DATUM*u)))
    rows = []
    for sign in (1, -1):
        r2, f2 = an.solve(b, extra=[(n, tuple(sign*np.array(F))) for n, F in loads]); u2 = fs.utils(b, f2, 1.0)
        rows.append(dict(direction='outward' if sign > 0 else 'inward', frame_util_max=float(max(u2[i] for i in sf)),
                         rail_util_max_near=float(max(u2[i] for i, md in enumerate(b.meta) if md['fam'] == 'rail' and abs(X[b.m.el[i]['a']][0]-X[fn[0]][0]) < 4.1 and b.m.el[i]['on']))))
    u0 = fs.utils(b, f, 1.0)
    out['SH-08'] = dict(rows=rows, thrust_only_frame_util=float(max(u0[i] for i in sf)), x_prod=float(X[fn[0]][0]+harden4.DX),
                        note='3 x 2.7 MN radial at the blade azimuths (WSI-P17 p17_roots), superposed on departure thrust')
    tag = Path(path).stem; (OUT/f'{tag}_local.json').write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))


if __name__ == '__main__':
    main(sys.argv[1])
