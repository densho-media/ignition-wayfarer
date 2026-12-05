"""Fortress-F geometry (lab variant, PROTOTYPE): the braced core, compartment bulkheads and ring burn stays placed inside WSI-1.1.

Pure Python, standard library. Every size comes from a study result; every placement that no study fixes is a named PROTOTYPE choice in
PROTO. Frame: metres, +X bow, +Z dorsal (Blender). Nothing in src/ reads this file.

  python3 lab/variants/fortress/fortress_geometry.py        # prints the part counts and writes results/parts.json
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LAB = ROOT / 'lab/studies'

PROTO = {                         # placements no study fixes (PROTOTYPE)
    'core_r': 3.5,                # strut circle radius, inside the six WSI rails (r 5 m) and outside a 2.5 m central utility lane
    'strut_phase_deg': 0.0,       # struts on the 0/60/... planes; WSI rails sit on the 30/90/... planes (between the struts)
    'batten_r': 0.22,             # drawn radius of a ring batten between struts (carries 6.6 MN, topology verify)
    'tie_r': 0.18,                # strut-to-rail tie (T1: the rails act as battens)
    'stay_r': 0.10,               # bay diagonals (tension stays)
    'node_r': 0.85,               # node fitting drawn as a sphere around the strut
    'bulkhead_t': 0.25,           # tank compartment bulkhead thickness as drawn
    'ring_stay_r': 0.16,          # ring burn stays (fortress-wsi: six per ring at 45 deg)
}


def load():
    w = json.loads((ROOT / 'data/architecture/wsi_1_0.json').read_text())
    top = json.loads((LAB / 'fortress-topology/results/topology.json').read_text())
    fw = json.loads((LAB / 'fortress-wsi/results/fortress_wsi.json').read_text())
    return w, top, fw


def parts(x_shift=0.0, ring_x=None):
    """x_shift: built production X minus the WSI study X (the saved ship's farm starts 33.25 m further aft in its own datum; make_review
    measures it from the built tanks). ring_x: the two ring planes of the built ship; default the WSI ring bay inset 3 m."""
    w, top, fw = load()
    D, V, A = w['dimensions'], top['verify'], top['assume']
    n, bays, bay = A['struts'], V['bays'], V['bay_m']
    x1 = D['farm_x'][0] + x_shift; x0 = x1 - bays * bay                     # the core ends at the farm deck and runs aft for the verified bays
    rc, rr = PROTO['core_r'], D['rail_radius_m']
    P = []

    def at(r, deg, x):
        a = math.radians(deg); return [x, r * math.cos(a), r * math.sin(a)]

    sd = [PROTO['strut_phase_deg'] + 360 * k / n for k in range(n)]
    for k, d in enumerate(sd):
        P.append({'kind': 'rod', 'group': 'CORE_STRUTS', 'name': f'VAR_FX_Strut_{k}', 'a': at(rc, d, x0), 'b': at(rc, d, x1), 'r': V['strut_radius_m']})
    for b in range(bays + 1):
        x = x0 + b * bay
        for k, d in enumerate(sd):
            d2 = sd[(k + 1) % n]
            if b < bays:                                            # the forward station is the farm-deck fitting, not a core node
                P.append({'kind': 'sphere', 'group': 'CORE_NODES', 'name': f'VAR_FX_Node_{b}_{k}', 'c': at(rc, d, x), 'r': PROTO['node_r']})
            P.append({'kind': 'rod', 'group': 'CORE_BATTENS', 'name': f'VAR_FX_Batten_{b}_{k}', 'a': at(rc, d, x), 'b': at(rc, d2, x), 'r': PROTO['batten_r']})
            P.append({'kind': 'rod', 'group': 'CORE_BATTENS', 'name': f'VAR_FX_RailTie_{b}_{k}', 'a': at(rc, d, x), 'b': at(rr, d + 30, x), 'r': PROTO['tie_r']})
            if b < bays:
                P.append({'kind': 'rod', 'group': 'CORE_STAYS', 'name': f'VAR_FX_Stay_{b}_{k}', 'a': at(rc, d, x), 'b': at(rc, d2, x + bay), 'r': PROTO['stay_r']})
    # four compartments in every farm vessel: three bulkheads at equal spacing
    for v in w['tanks']['vessels']:
        for i in range(1, A['compartments']):
            x = v['x'][0] + x_shift + i * (v['x'][1] - v['x'][0]) / A['compartments']
            P.append({'kind': 'disk', 'group': 'TANK_BULKHEADS', 'name': f'VAR_FX_Bulkhead_{v["id"]}_{i}', 'c': at(v['R'], v['az'], x), 'r': v['a'] * 0.98,
                      't': PROTO['bulkhead_t']})
    # habitat rings locked for a burn: six tension stays per ring, from the rim down and aft to the core at the stay angle
    ang = math.radians(fw['assume']['stay_angle_deg'])
    ring_x = ring_x or [93.65 + 3 + x_shift, 106.95 - 3 + x_shift]   # WSI-1.1 ring bay 93.65-106.95 m (study frame), PROTOTYPE inset 3 m
    for j, xr in enumerate(ring_x):
        for k in range(fw['assume']['ring_spokes']):
            d = 360 * k / fw['assume']['ring_spokes']
            dr = D['ring_radius_m'] - rc
            P.append({'kind': 'rod', 'group': 'RING_BURN_STAYS', 'name': f'VAR_FX_RingStay_{j}_{k}', 'a': at(D['ring_radius_m'], d, xr),
                      'b': at(rc, d, xr - dr / math.tan(ang) * 0.5), 'r': PROTO['ring_stay_r']})
    return P, {'x_shift': x_shift, 'ring_x': ring_x, 'x0': x0, 'x1': x1, 'bay_m': bay, 'bays': bays, 'struts': n, 'core_r': rc, 'proto': PROTO,
               'sources': {'wsi': 'data/architecture/wsi_1_0.json', 'topology': top['inputs_hash'], 'fortress_wsi': fw['inputs_hash']}}


if __name__ == '__main__':
    P, meta = parts()
    out = HERE / 'results'; out.mkdir(exist_ok=True)
    counts = {}
    for p in P:
        counts[p['group']] = counts.get(p['group'], 0) + 1
    (out / 'parts.json').write_text(json.dumps({'meta': meta, 'counts': counts, 'parts': P}, separators=(',', ':')) + '\n')
    print(json.dumps({'meta': {k: v for k, v in meta.items() if k != 'proto'}, 'counts': counts}, indent=1))
