"""PSA Phase IV R9: Momentum Spine damage (owner 2026-12-03 15:02Z: do not accept spine severance as non-survivable yet).

Present load path (the closure model): the spine is one AL6061 tube (r 0.95 m) from X -87 to X 118.5, tied to the cage frames by three
radial ties per station (az 90/210/330). Every tie carries the spine laterally and in rotation but SLIDES axially (thermal and strain
compliance, 1 N/m); the only axial datum is the cone at X 93.6 (spine to the cage end, one bay aft). The rotor-bay segment
(X 93.6-107.7) carries the hub masses (46 t) and reaches the deck through the tie:15 stations at X 107.65 / 109.25 (also sliding).
Consequence: a spine cut anywhere leaves the piece on the far side of the cut from the datum axially free -> a mechanism under
thrust (the radial-track result of the SC-06 sweep), whatever the cage can carry.

Damage classes (owner section 4), each placed at several stations:
  S1 member     partial loss of the spine shell (a penetration through one side): spine section at the station keeps a
                fraction f_keep of A and I (a hole, the tube still connects);
  S2 connection loss of one station's ties and its slide (all three ties of the station, or one tie);
  S3 severance  the spine segment at the station removed (a full local cut);
  S4 combined   spine segment + the rail pair, its diagonal and the frame members at the station (the radial track of SC-06);
  S5 multi-path a 6 m sphere on the axis: spine, ties and every rail sector at the station (the ship cut through).

Concepts evaluated on the same damage:
  base   as closed (frictionless unlimited slides);
  A      R9-A slide stops: every tie slide gets an axial end stop with a gap above the thermal travel; after the gap closes the stop is
         an axial spring k_stop (the freed spine piece hangs on the ties of its own segment). Linear damaged state = stops engaged on the
         freed piece; the engagement impact is a separate drop calculation (gap, relative acceleration, stop stiffness);
  A+     A with the ties of the freed piece resized for the stop load (bending of the 5 m radial tie) -> tie mass;
  C      R9-C segmented spine: the spine is a chain of modules, each with its own axial stop pair (= A by construction) plus
         a module joint that fails before the cage (isolation): modelled as A with the cut confined to one module.
Each case runs through failsafe3.evaluate (lambda, progressive chain, residual lambda, class).

    python3 phase4/r9_4.py <closure json> [--k-stop 5e7] [--stations ...] [--classes S1 S2 ...] [--tag NAME]
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent/'phase3')); sys.path.insert(0, str(H.parent/'phase2'))
import analysis as an  # noqa: E402
import case3 as cs3  # noqa: E402
import failsafe3 as fs  # noqa: E402
import damage_geo3 as dg  # noqa: E402
import matlib3  # noqa: E402,F401

OUT = H.parent/'results'/'p4_r9'; OUT.mkdir(parents=True, exist_ok=True)
STATIONS = (-83.25, -53.25, 44.75, 90.75, 95.5, 98.8, 101.8, 105.5)
X_DATUM = 93.6
S5_RADII = [6.0]


def spine_elems(b):
    X = np.array(b.m.X); out = []
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if md['fam'] == 'spine' and e['kind'] != 'spring':
            out.append((min(X[e['a']][0], X[e['b']][0]), max(X[e['a']][0], X[e['b']][0]), i))
    return sorted(out)


def spine_at(b, x):
    for x0, x1, i in spine_elems(b):
        if x0 <= x <= x1:
            return i, x0, x1
    raise ValueError(x)


def ties_at(b, xs):
    """Tie beams and the slide spring of the spine station nearest xs."""
    X = np.array(b.m.X); sx = min(b.spine, key=lambda q: abs(q-xs)); sn = b.spine[sx]; ties, slides = [], []
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if e['kind'] == 'spring' and md['group'] == 'slide' and sn in (e['a'], e['b']):
            slides.append(i)
            mid = e['b'] if e['a'] == sn else e['a']
            for j, (e2, md2) in enumerate(zip(b.m.el, b.meta)):
                if md2['fam'] == 'tie' and e2['kind'] != 'spring' and mid in (e2['a'], e2['b']):
                    ties.append(j)
    return ties, slides, sx


def classes(b, stations=STATIONS):
    """Events: (name, cls, station, off members, section edits {elem: f_keep})."""
    ev = []; X = np.array(b.m.X)
    rails = b.rail_az(); am = 0.5*(rails[0]+rails[1])
    for x in stations:
        i, x0, x1 = spine_at(b, x); xm = 0.5*(x0+x1)
        ev.append((f'S1 spine shell holed (keeps 50 % A, I) X {xm:+.1f}', 'S1', xm, [], {i: 0.5}))
        t, s, sx = ties_at(b, x0)
        if t:
            ev.append((f'S2 spine station ties lost X {sx:+.1f}', 'S2', sx, t+s, {}))
        ev.append((f'S3 spine severed X {xm:+.1f}', 'S3', xm, [i], {}))
        c = np.array([xm, b.R*math.cos(math.radians(am)), b.R*math.sin(math.radians(am))]); rd = c.copy(); rd[0] = 0; rd /= np.linalg.norm(rd)
        off = sorted(set(dg.hit(b, 'track', c, 0.75, rd, 10.0)) | {i})
        ev.append((f'S4 spine + rail pair + frame (radial track) X {xm:+.1f}', 'S4', xm, off, {}))
        for rad in S5_RADII:
            off5 = sorted(set(dg.hit(b, 'sphere', np.array([xm, 0.0, 0.0]), rad)) | {i})
            ev.append((f'S5 multi-path, {rad:g} m sphere on the axis X {xm:+.1f}', 'S5', xm, off5, {}))
    return ev


def engage_stops(b, x_cut, k_stop):
    """Stops engage on the spine piece cut off from the datum (aft of the cut when the cut is aft of the datum, forward otherwise)."""
    changed = []
    for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
        if e['kind'] == 'spring' and md['group'] == 'slide' and e['on']:
            xn = b.m.X[e['a']][0]
            freed = xn < x_cut if x_cut < X_DATUM else xn > x_cut
            if freed:
                changed.append((i, e['k6'][0])); e['k6'] = [k_stop]+list(e['k6'][1:])
    return changed


def restore_stops(b, changed):
    for i, k in changed:
        e = b.m.el[i]; e['k6'] = [k]+list(e['k6'][1:])


def freed_piece(b, x_cut):
    """Mass (structure + spine-node masses) and ties of the freed spine piece."""
    X = np.array(b.m.X); m = 0.0; n_st = 0
    for x0, x1, i in spine_elems(b):
        xm = 0.5*(x0+x1)
        if (xm < x_cut) if x_cut < X_DATUM else (xm > x_cut):
            e = b.m.el[i]; m += e['sec']['A']*e['mat']['rho']*(x1-x0)
    for x, n in b.spine.items():
        if (x < x_cut) if x_cut < X_DATUM else (x > x_cut):
            m += b.m.pm.get(n, 0.0); n_st += 1
    return m, n_st


def drop(m, a, g, k_total):
    """Peak stop force for a mass m accelerating at a relative to the cage across a gap g onto a linear stop of total stiffness k."""
    return m*a + math.sqrt((m*a)**2 + 2*m*a*g*k_total)


def run(b, hs, u0, ev, concept, k_stop):
    name, cls, xm, off, edits = ev
    saved = {}
    for i, fk in edits.items():
        e = b.m.el[i]; saved[i] = e['sec']; s = dict(e['sec'])
        for q in ('A', 'Iy', 'Iz', 'J'):
            if q in s:
                s[q] = s[q]*fk
        e['sec'] = s
    ch = engage_stops(b, xm, k_stop) if concept in ('A', 'C') and cls in ('S3', 'S4', 'S5', 'S2') else []
    try:
        rec = fs.evaluate(b, off, hs, u0)
    finally:
        restore_stops(b, ch)
        for i, s in saved.items():
            b.m.el[i]['sec'] = s
    rec.update(name=name, cls_damage=cls, x=xm, concept=concept, stops_engaged=len(ch))
    return rec


def main(a):
    t0 = time.time(); S5_RADII[:] = a.s5_radii
    d, b, hs, bkw = cs3.load_case(a.closure, None, None, None, {}, n=3); hs = [hs[0], hs[-1]]
    st = cs3.provenance(d, hs, None, None, bkw)
    u0 = fs.intact_util(b, hs)
    evs = [e for e in classes(b, a.stations or STATIONS) if e[1] in a.classes]
    rows = []
    for ev in evs:
        for concept in a.concepts:
            if concept != 'base' and ev[1] == 'S1':
                continue
            r = run(b, hs, u0, ev, concept, a.k_stop); rows.append(r)
            (OUT/f"{a.tag or d['tag']}_r9_partial.json").write_text(json.dumps(dict(provenance=dict(st, closure=Path(a.closure).name), rows=rows), default=float))
            print(f"{r['cls']:13s} {concept:4s} lam {r['lam_min']:.2f} res {r['lam_residual_min']:.2f} f {r['f_reduced']:.2f} stops {r['stops_engaged']:3d} n {r['n_off']:3d}  {r['name']}  chain {r.get('chain', [])[:4]} {r.get('note', '')}", flush=True)
    # stop engagement: drop calculation per cut station (departure acceleration, gap = thermal travel + 20 mm)
    b.attach(hs[0]['cfg']['bodies']); r0, _ = an.solve(b); acc = float(np.linalg.norm(r0['accel']['lin']))
    drops = []
    for x in (a.stations or STATIONS):
        m, n = freed_piece(b, x)
        F = m*acc
        for g in (0.05, 0.15, 0.30, 0.60):
            drops.append(dict(x_cut=x, freed_mass_t=m/1e3, stations=n, kind='rigid stop after gap', gap_m=g, a=acc,
                              F_peak_kN=drop(m, acc, g, a.k_stop*n)/1e3, F_static_kN=F/1e3))
            # energy absorber (constant crush force over a stroke s after the gap): F = m a (1 + g/s)
            for st_ in (0.1, 0.3):
                drops.append(dict(x_cut=x, freed_mass_t=m/1e3, stations=n, kind=f'absorber stroke {st_} m after gap', gap_m=g, a=acc,
                                  F_peak_kN=F*(1+g/st_)/1e3, F_static_kN=F/1e3))
        # shock-transmission unit (rate lock): free for thermal creep, locks under sudden motion -> no gap; step load DAF <= 2
        drops.append(dict(x_cut=x, freed_mass_t=m/1e3, stations=n, kind='shock-transmission unit (rate lock, no gap)', gap_m=0.0, a=acc,
                          F_peak_kN=2*F/1e3, F_static_kN=F/1e3))
    tag = a.tag or d['tag']
    out = dict(provenance=dict(st, closure=Path(a.closure).name), method=__doc__.split('\n\n')[1], k_stop=a.k_stop, rows=rows, drops=drops, seconds=time.time()-t0)
    f = OUT/f'{tag}_r9.json'; f.write_text(json.dumps(out, indent=1, default=float)); print('wrote', f)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('closure'); p.add_argument('--k-stop', type=float, default=5.0e7)
    p.add_argument('--stations', type=float, nargs='*'); p.add_argument('--classes', nargs='*', default=['S1', 'S2', 'S3', 'S4', 'S5'])
    p.add_argument('--concepts', nargs='*', default=['base', 'A']); p.add_argument('--tag')
    p.add_argument('--s5-radii', type=float, nargs='*', default=[6.0], help='radii of the on-axis spheres of class S5 (damage radius sweep)')
    main(p.parse_args())
