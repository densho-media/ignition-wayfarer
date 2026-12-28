"""Cooling of flat, curved and straight-sided radiators in 3D. python3 lab/studies/radiator-shape/shapes.py"""
import json, math, os, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).parent; sys.path.insert(0, str(HERE.parent/'graded-thermal-blade'))
sys.path.insert(0, str(HERE.parents[2]/'src'/'wayfarer'))
import radmc as m, ship

AFT_M, FRONT_M = -133.25, 39.02
ROOT_M, TIP_M, CASING_M, CHAMFER_M = 6.5, 37.0, 6.0, 25.0
HOT_K, EMISSIVITY = 1800.0, 0.90
STRAIGHT_M = TIP_M/2
SHAPES = dict(flat=None, curved=10.0, half=13.0, almost_straight=16.0, straight=STRAIGHT_M)
RAYS = 60000
ONE_SIDED_PANEL_MASS = 1/math.sqrt(2)


def side(azimuth, mid_r_m, n=20):
    """Cross-section points from one tip to the next, passing the ship axis at mid_r_m."""
    p, q = (np.array([TIP_M*math.cos(a), TIP_M*math.sin(a)]) for a in (azimuth, azimuth+2*math.pi/3))
    mid = (p+q)/2; out = mid/np.linalg.norm(mid); chord = np.linalg.norm(q-p)/2; sag = np.linalg.norm(mid)-mid_r_m
    if sag < 1e-6:
        return [p, q]
    radius = (chord**2+sag**2)/(2*sag); centre = out*(mid_r_m+radius); half = math.asin(min(1.0, chord/radius))
    if sag > radius:
        half = math.pi-half
    along = (q-p)/np.linalg.norm(q-p)
    return [centre+radius*(-out*math.cos(t)+along*math.sin(t)) for t in np.linspace(-half, half, n+1)]


def scene(mid_r_m, casing=m.RERAD):
    sc = m.Scene(); hot = sc.group('HOT', dict(eps=[EMISSIVITY]*m.NB, spec=False), HOT_K); wrapped = sc.group('WRAPPED', m.RERAD); front = sc.group('SHIELD', m.POLISHED_BAFFLE)
    for azimuth in ship.PHASE:
        if mid_r_m is None:
            m.plate(sc, azimuth, AFT_M, FRONT_M, ROOT_M, TIP_M, hot, hot, nx=4)
            continue
        points = side(azimuth, mid_r_m)
        for p, q in zip(points, points[1:]):
            for a, b in zip(np.linspace(AFT_M, FRONT_M, 5), np.linspace(AFT_M, FRONT_M, 5)[1:]):
                sc.add_quad((a, *p), (a, *q), (b, *q), (b, *p), hot, wrapped)
    m.cylinder(sc, CASING_M, AFT_M, FRONT_M, None, sc.group('CASING', casing))
    m.annulus(sc, FRONT_M+0.5, CASING_M, TIP_M, front, None, n=36)
    return sc.compile()


def surroundings_K(mid_r_m):
    """Radiation temperature around the casing of the main beam; behind closed sides it stands in the full glow of their backs."""
    if mid_r_m is not None:
        return HOT_K
    sc = scene(None, m.BLACK); share = sc.trace('CASING', RAYS//3, bands=[2])[2]
    return HOT_K*float(share[sc.names.index('HOT')])**0.25


def leak_MW(surroundings, foils, inside_K=700.0, foil_emissivity=0.12):
    area = 2*math.pi*CASING_M*(FRONT_M-AFT_M); return m.SIGMA*(surroundings**4-inside_K**4)/((foils+1)*(2/foil_emissivity-1))*area/1e6


def panel_width_m(mid_r_m):
    return 3*(TIP_M-ROOT_M) if mid_r_m is None else 3*sum(np.linalg.norm(b-a) for a, b in zip(side(0.0, mid_r_m), side(0.0, mid_r_m)[1:]))


def result(name, mid_r_m):
    sc = scene(mid_r_m); share = sc.trace('HOT', RAYS, bands=[2])[2]; hot = sc.names.index('HOT')
    emitted = sc.emitted('HOT'); return dict(shape=name, mid_r_m=mid_r_m, panel_m2=panel_width_m(mid_r_m)*(FRONT_M-AFT_M), glowing_m2=sc.groups['HOT']['area'],
        to_space=float(share[-1]), back_on_radiators=float(share[hot]), cooling_GW=emitted*(1-share[hot])/1e9,
        casing_surroundings_K=surroundings_K(mid_r_m), leak_20_foils_MW=leak_MW(surroundings_K(mid_r_m), 20))


if __name__ == '__main__':
    rows = [result(*s) for s in SHAPES.items()]
    for r in rows:
        r['cooling_vs_flat'] = r['cooling_GW']/rows[0]['cooling_GW']; r['panel_vs_flat'] = r['panel_m2']/rows[0]['panel_m2']
        r['panel_mass_vs_flat'] = 1.0 if r['mid_r_m'] is None else r['panel_vs_flat']*ONE_SIDED_PANEL_MASS
        r['mass_for_same_cooling_vs_flat'] = r['panel_mass_vs_flat']/r['cooling_vs_flat']
        print({k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()})
    (HERE/'results'/'shapes.json').write_text(json.dumps(rows, indent=1, default=float)+'\n')
