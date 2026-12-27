"""What the outer beams do to the radiators and what the radiators do to the beams. python3 lab/studies/outer-frame/heat.py"""
import json, math, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).parent; sys.path.insert(0, str(HERE.parent/'radiator-shape'))
import shapes
from shapes import m, ship

INNER_M, OUTER_M, HALF_WIDTH_M = 37.6, 40.2, 2.0
KNEE_M = -107.8
SOLIDITY = 0.30
RAYS = 60000
SHINY, DARK = 0.10, 0.90


def with_beams(beam_coat):
    """Each truss as a closed box: it hides more than the real open lattice, which covers SOLIDITY of the box."""
    sc = m.Scene(); hot = sc.group('HOT', dict(eps=[shapes.EMISSIVITY]*m.NB, spec=False), shapes.HOT_K); m.cylinder(sc, shapes.CASING_M, shapes.AFT_M, shapes.FRONT_M, None, sc.group('CASING', m.RERAD))
    front = sc.group('SHIELD', m.POLISHED_BAFFLE); m.annulus(sc, shapes.FRONT_M+0.5, shapes.CASING_M, shapes.TIP_M, front, None, n=36)
    faces = {k: sc.group(k, beam_coat) for k in ('INNER', 'SIDES', 'OUTER')} if beam_coat else {}
    for azimuth in ship.PHASE:
        m.plate(sc, azimuth, shapes.AFT_M, shapes.FRONT_M, shapes.ROOT_M, shapes.TIP_M, hot, hot, nx=4)
        r = np.array([math.cos(azimuth), math.sin(azimuth)]); t = np.array([-r[1], r[0]])
        corners = [(INNER_M, -HALF_WIDTH_M), (INNER_M, HALF_WIDTH_M), (OUTER_M, HALF_WIDTH_M), (OUTER_M, -HALF_WIDTH_M)]
        for (a, b), name in zip(zip(corners, corners[1:]+corners[:1]), ('INNER', 'SIDES', 'OUTER', 'SIDES')):
            p, q = a[0]*r+a[1]*t, b[0]*r+b[1]*t
            if faces:
                sc.add_quad((KNEE_M, *p), (KNEE_M, *q), (shapes.FRONT_M, *q), (shapes.FRONT_M, *p), None, faces[name])
    return sc.compile()


def cooling_GW(sc):
    return sc.emitted('HOT')*(1-sc.trace('HOT', RAYS, bands=[2])[2][sc.names.index('HOT')])/1e9


def hot_view(sc, face):
    return float(sc.trace(face, RAYS//3, bands=[2])[2][sc.names.index('HOT')])


if __name__ == '__main__':
    bare = cooling_GW(with_beams(None)); boxed = cooling_GW(with_beams(m.RERAD)); black = with_beams(m.BLACK)
    views = {k: hot_view(black, k) for k in ('INNER', 'SIDES', 'OUTER')}; area = dict(INNER=2*HALF_WIDTH_M, SIDES=2*(OUTER_M-INNER_M), OUTER=2*HALF_WIDTH_M)
    mean = sum(views[k]*area[k] for k in area)/sum(area.values())
    tube = dict(bare_K=shapes.HOT_K*mean**0.25, shiny_inside_K=shapes.HOT_K*(SHINY*mean/(0.5*SHINY+0.5*DARK))**0.25)
    out = dict(cooling_without_beams_GW=bare, cooling_with_closed_boxes_GW=boxed, loss_closed_box=1-boxed/bare, loss_lattice=SOLIDITY*(1-boxed/bare), hot_view=views,
               beam_K=tube, inner_chord_bare_K=shapes.HOT_K*(views['INNER']/2)**0.25)
    print(json.dumps(out, indent=1)); (HERE/'results'/'heat.json').write_text(json.dumps(out, indent=1)+'\n')
