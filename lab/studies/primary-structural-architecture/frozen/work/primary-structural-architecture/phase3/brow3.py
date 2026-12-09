"""PSA Phase III closeout: Brow displacement investigation (owner 2026-12-03 §3).

Datum. The FE is free-free with inertia relief: the solution is defined up to a rigid motion, and PSA reports displacement relative
to a datum. handoff3 used nozzle pickup 0 (axial) as the datum, so its 'Brow 412 mm' is the axial closing of the whole ship between the
thrust point and the Brow, not a local Brow deformation. Here the datum is the mean of the four nozzle pickups (the thrust plane), and
the axial shortening is split into structural districts:

  drive/thrust (pickups -> thrust ring) | cage (ring -> forward end frame) | rotor bay + deck (frame -> deck forward layer)
  | farm (deck -> farm forward end) | Brow mount (farm forward end -> Brow structure nodes) | Brow equipment (structure -> bodies)

Profile: mean axial and lateral displacement of the primary structural nodes per 2.5 m station, and the Brow body nodes relative
to their own attachment nodes (local/mount part). Cases: steady thrust, engine-out (3 of 4), at every depletion state; startup and
shutdown as quasi-static x dynamic amplification (step 2.0 bound; the measured 2 s ramp elastic peak from p3_dyn as evidence);
thermal from thermal3 where present.

  python3 brow3.py <closure> [--bodies <snapshot path> --bodies-ref <commit>] [--deck-shift 0.65] [--mru-lanes]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'phase2'))
import analysis as an  # noqa: E402
import case3 as cs3  # noqa: E402
import model as mdl  # noqa: E402

OUT = H.parent / 'results' / 'p3_brow'; OUT.mkdir(parents=True, exist_ok=True)
PRIMARY = ('rail', 'spine', 'keel', 'deck', 'frame', 'modframe', 'ring', 'collar', 'guide', 'tie', 'trans', 'cone', 'hubcone', 'brow', 'diag', 'pickup')


def primary_nodes(b):
    ns = set()
    for e, md in zip(b.m.el, b.meta):
        if e['kind'] != 'spring' and md['fam'] in PRIMARY:
            ns.add(e['a']); ns.add(e['b'])
    return np.array(sorted(ns))


def profile(b, U, nodes, datum, dx=2.5):
    X = np.array(b.m.X); x = X[nodes, 0]; out = []
    for x0 in np.arange(np.floor(x.min()/dx)*dx, x.max()+dx, dx):
        sel = nodes[(x >= x0) & (x < x0+dx)]
        if len(sel):
            ua = U[sel, 0]-datum[0]; ul = np.hypot(U[sel, 1]-datum[1], U[sel, 2]-datum[2])
            out.append(dict(x=float(x0+dx/2), n=int(len(sel)), ux_mm=float(ua.mean()*1e3), ux_min_mm=float(ua.min()*1e3), ux_max_mm=float(ua.max()*1e3),
                            ulat_max_mm=float(ul.max()*1e3)))
    return out


def station_u(prof, x):
    xs = np.array([p['x'] for p in prof]); us = np.array([p['ux_mm'] for p in prof])
    return float(np.interp(x, xs, us))


def districts(b, prof):
    marks = [('thrust plane (nozzle pickups)', float(np.mean([b.m.X[n][0] for n in b.noz]))), ('thrust ring', float(mdl.X_RING)),
             ('forward end frame', float(mdl.X_CAGE_END)), ('deck forward layer (skirt plane)', float(b.x_skirt)), ('farm forward end', float(b.farm[1])),
             ('Brow structure (keel end)', float(np.mean([b.m.X[n][0] for n in b.brow_nodes])))]
    u = [(k, x, station_u(prof, x)) for k, x in marks]
    return dict(stations=[dict(name=k, x=x, ux_mm=v) for k, x, v in u],
                shortening_mm={f'{u[i][0]} -> {u[i+1][0]}': u[i+1][2]-u[i][2] for i in range(len(u)-1)})


def brow_bodies(b, U, bodies):
    out = []
    bn = np.array(b.brow_nodes); ub = U[bn].mean(axis=0)
    for q in bodies:
        if q['kind'] == 'brow' and q['name'] in b.bnodes:
            n = b.bnodes[q['name']]
            out.append(dict(name=q['name'], m_t=q['m']/1e3, x=float(b.m.X[n][0]), rel_axial_mm=float((U[n, 0]-ub[0])*1e3),
                            rel_lat_mm=float(np.hypot(U[n, 1]-ub[1], U[n, 2]-ub[2])*1e3)))
    return out


def mass_ahead(bodies, x):
    return sum(q['m'] for q in bodies if np.asarray(q['c'])[0] >= x)/1e3


def main(a):
    d, b, hs, bkw = cs3.load_case(a.closure, None, a.bodies, a.bodies_ref, dict(deck_shift=a.deck_shift, mru_lanes=a.mru_lanes), n=3)
    st = cs3.provenance(d, hs, None, a.bodies_ref, bkw)
    pn = primary_nodes(b); rows = []
    for s in hs:
        b.attach(s['cfg']['bodies'])
        for case, kw in (('steady', {}), ('engine-out', dict(out=0))):
            r, _ = an.solve(b, **kw); U = r['u'].reshape(-1, 6)
            datum = U[np.array(b.noz)].mean(axis=0)
            prof = profile(b, U, pn, datum); dist = districts(b, prof)
            brow_u = [p for p in prof if p['x'] >= dist['stations'][-1]['x']-2.5]
            bn = np.array(b.brow_nodes); rot = np.degrees(np.abs(U[bn, 3:6].mean(axis=0)-datum[3:6]))
            rows.append(dict(left=s['left'], case=case, brow_rot_deg=dict(roll=float(rot[0]), pitch=float(rot[1]), yaw=float(rot[2]),
                                                                       tilt=float(np.hypot(rot[1], rot[2]))), accel_ms2=b.cfg['thrust']/s['M_kg'], districts=dist, brow_bodies=brow_bodies(b, U, s['cfg']['bodies']),
                             brow_struct_ux_mm=max(p['ux_max_mm'] for p in brow_u), brow_struct_ulat_mm=max(p['ulat_max_mm'] for p in brow_u),
                             mass_ahead_of_deck_t=mass_ahead(s['cfg']['bodies'], b.x_skirt), mass_ahead_of_farm_end_t=mass_ahead(s['cfg']['bodies'], b.farm[1]),
                             profile=prof))
            print(f"left {s['left']:.2f} {case:10s} Brow tilt {rows[-1]['brow_rot_deg']['tilt']:.4f} deg lat {rows[-1]['brow_struct_ulat_mm']:.1f} mm  " +
                  '  '.join(f"{k.split(' -> ')[1][:12]} {v:6.1f}" for k, v in dist['shortening_mm'].items()))
    dyn = H.parent/'results'/'p3_dyn'/'D_byp_ring_HM_nozf1.json'
    out = dict(provenance=dict(st, closure=Path(a.closure).name, variant=d['tag']),
               datum='mean of the four nozzle pickups (thrust plane); free-free with inertia relief, so absolute displacement has no meaning',
               handoff3_note='handoff3 zone values are max |u - u(nozzle pickup 0)| over all nodes in an X band, including body nodes',
               transient=dict(step_startup_daf=2.0, evidence=str(dyn.name) if dyn.exists() else None,
                              note='startup/shutdown peak = quasi-static x DAF (<= 2 for a step; a 2 s ramp at f1 0.1 Hz is ~1.3-1.6)'),
               rows=rows)
    f = OUT/f"{d['tag']}@{st['wsi_sha'][:7]}.json"; f.write_text(json.dumps(out, indent=1, default=float)); print('wrote', f)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('closure'); p.add_argument('--bodies'); p.add_argument('--bodies-ref')
    p.add_argument('--deck-shift', type=float, default=None); p.add_argument('--mru-lanes', action='store_true', default=None)
    main(p.parse_args())
