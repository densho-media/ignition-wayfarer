"""Where the systems engineer stands, reaches and lets the visitor try things on ring A's deck in the walk (issue #200). Standard library only.

The places are read off the fit-out's own elements (production_detail, sector_whitebox) and written in the vehicle frame at the index pose,
like the rig's circuit; godot/scripts/excursion/habitat_mentor.gd finds the engineer's places in them. What the engineer teaches is
computed at run time from the rig (wf_sim_rig.json) and the ring services (wf_ring_services.json). Standing places and levers are
PROTOTYPE: training props of the walk, no part of the ship's geometry.

    python3 src/wayfarer/habitat_mentor.py      # print the document
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILE = 'wf_habitat_mentor.json'
SCHEMA = 'WF_HABITAT_MENTOR'
RING = 1
LEVER_PROUD_M = 0.012

# Sector frame: x along the ship, z along the deck (spinward), height above the deck.
STANDS = {
    'weight': dict(sector=1, x_m=0.05, z_m=0.15, faces=(-1.0, -0.55)),
    'ball': dict(sector=1, x_m=-0.62, z_m=1.35, faces=(-0.1, -1.0)),
    'life': dict(sector=3, x_m=1.40, z_m=0.14, faces=(-1.0, -0.25)),
}
BALL_HELD_AT = dict(x_m=-0.84, z_m=0.98, height_m=1.45)
MARKED_TUBE_SHARES = (0.75, 0.5, 0.25)
OUTSIDE_VIEW_FROM_RING_M = (-6.0, 84.0, 52.0)
OUTSIDE_VIEW_TO_RING_M = (-40.0, 0.0, -8.0)


def extent(points):
    return [min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]


def garden_part(s, name):
    import production_detail
    return extent(next(q['vs'] for q in production_detail.elements(s, 'RA3.GDN') if q['name'] == name))


def in_ship(s, sector, x_m, height_m, z_m):
    import habitat_ring
    import ring_circulation
    angle = next(q['angle'] for q in habitat_ring.sectors(s) if q['ring'] == RING and q['index'] == sector)
    return [round(v, 5) for v in ring_circulation.at_index(s, RING, ring_circulation.sector_to_ring(s, angle, (x_m, -height_m, z_m)))]


def direction_in_ship(s, sector, x, z):
    import habitat_ring
    import ring_circulation
    angle = next(q['angle'] for q in habitat_ring.sectors(s) if q['ring'] == RING and q['index'] == sector)
    n = math.hypot(x, z)
    return [round(v, 5) for v in ring_circulation.at_index(s, RING, ring_circulation.sector_dir(angle, (x/n, 0.0, z/n)), False)]


def levers(s):
    """The two training levers: on the front of the CO2 unit, and on the water unit's for the cooling."""
    (air_x, _, air_z0), (_, _, air_z1) = garden_part(s, 'RA3_ECLSS_CO2_Front')
    (water_x, _, water_z0), (_, _, water_z1) = garden_part(s, 'RA3_ECLSS_H2O_Front')
    return {
        'air': dict(sector=3, x_m=air_x-LEVER_PROUD_M, z_m=(air_z0+air_z1)/2+0.10, height_m=0.92, out=(-1.0, 0.0)),
        'cooling': dict(sector=3, x_m=water_x-LEVER_PROUD_M, z_m=(water_z0+water_z1)/2, height_m=1.30, out=(-1.0, 0.0)),
    }


def warm_hand(s):
    """Under a grow-light bar at chest height, at the rack's open front."""
    (x0, _, z0), (x1, bar_y, _) = garden_part(s, 'RA3_Growlight_Tray_2_1')
    return dict(sector=3, x_m=x1-0.40, z_m=z0-0.03, height_m=-bar_y-0.05)


def heat_surfaces(s):
    """The temperature each kind of heat-shedding surface reaches at most, by the start of its parts' names."""
    zones = {f"Radiator_Zone_{q['id']}_": q['T_K'] for q in s['radiators']['zones']['sections']}
    return dict(rings=s['thermal']['loops']['cold']['temperature_K'], Blade_Cell_=s['radiators']['temperature']['value'], **zones)


def document(s):
    stands = {k: dict(floor_m=in_ship(s, q['sector'], q['x_m'], 0.0, q['z_m']), faces=direction_in_ship(s, q['sector'], *q['faces']))
              for k, q in STANDS.items()}
    marked = {k: dict(at_m=in_ship(s, q['sector'], q['x_m'], q['height_m'], q['z_m']), out=direction_in_ship(s, q['sector'], *q['out']))
              for k, q in levers(s).items()}
    lamp = warm_hand(s)
    centre_x = in_ship(s, 1, 0.0, 0.0, 0.0)[0]
    return dict(schema=SCHEMA, version=1, status='PROTOTYPE', ring='RING_A',
                note='Standing places, levers and marks of the walk\'s training; the levers work on a training copy of the ring services.',
                stands=stands, levers=marked,
                ball_held_at_m=in_ship(s, 1, BALL_HELD_AT['x_m'], BALL_HELD_AT['height_m'], BALL_HELD_AT['z_m']),
                warm_hand_m=in_ship(s, lamp['sector'], lamp['x_m'], lamp['height_m'], lamp['z_m']),
                tube_marks_m=[round(share*s['habitat']['floor_radius']['value'], 4) for share in MARKED_TUBE_SHARES],
                outside_view=dict(eye=[round(centre_x+OUTSIDE_VIEW_FROM_RING_M[0], 3), *OUTSIDE_VIEW_FROM_RING_M[1:]], target=[round(centre_x+OUTSIDE_VIEW_TO_RING_M[0], 3), *OUTSIDE_VIEW_TO_RING_M[1:]]),
                surfaces_at_most_K=heat_surfaces(s))


def write(root, path):
    from spec import load
    Path(path).write_text(json.dumps(document(load(root)[0]), indent=1)+'\n')


def main():
    from spec import load
    print(json.dumps(document(load()[0]), indent=1))


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
