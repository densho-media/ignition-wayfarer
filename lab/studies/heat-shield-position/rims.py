"""How much heat the stepped rims of the heat shield let forward. python3 lab/studies/heat-shield-position/rims.py"""
import json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parent/'graded-thermal-blade'), str(HERE.parents[2]/'src'/'wayfarer')]
import radmc as m, ship, radiator_zones, layout

S = ship.S; RAYS = 60000
SECTION_K = {q['id']: q['T_K'] for q in S['radiators']['zones']['sections']}


def scene(insets):
    sc = m.Scene(); x0 = layout.origin(S, 'RADIATOR_FRONT'); tip = ship.R1
    foil = S['radiators']['zones']['bulkhead']['foil']; layers = S['radiators']['zones']['bulkhead']['layers']
    for k, (inset, f, layer) in enumerate(zip(insets, foil, layers)):
        g = sc.group(f'LAYER_{k+1}', dict(eps=[layer['emissivity']]*m.NB, spec=True), f['T_K']); m.annulus(sc, x0+layer['offset_m'], ship.CASING, tip-inset, None, g, n=72)
    for plate in radiator_zones.plates(S):
        g = sc.group(plate['section'], m.WHITE, plate['T_K']); m.plate(sc, plate['azimuth'], plate['x0'], plate['x1'], plate['r0'], plate['r1'], g, g, nx=2)
    m.cylinder(sc, ship.CASING, x0, ship.RING_A-ship.HALF, None, sc.group('CASING', m.RERAD))
    m.annulus(sc, ship.RING_A-ship.HALF, ship.RING_R0, ship.RING_R1, sc.group('RING_A', m.BLACK), None, n=36)
    return sc.compile()


def from_layers_MW(sc, receiver):
    absorbed = sc.absorbed_from(receiver, sc.trace(receiver, RAYS//8)); return sum(v for k, v in absorbed.items() if k.startswith('LAYER'))/1e6


if __name__ == '__main__':
    out = {}
    for name, insets in dict(equal=(0, 0, 0), small_steps=(0, 0.6, 1.2), steps=(0, 1.2, 2.4)).items():
        sc = scene(insets); out[name] = {k: from_layers_MW(sc, k) for k in ('L2', 'WARM', 'LOW', 'RING_A')}; print(name, {k: round(v, 3) for k, v in out[name].items()})
    (HERE/'results'/'rims.json').write_text(json.dumps(out, indent=1)+'\n')
