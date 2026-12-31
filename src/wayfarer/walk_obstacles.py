"""Collision boxes for what stands on the ring decks (standard library only): every fitting the generators draw from the sector fit-out
(route_fitout), the landing (human_entry) and the detail packs (production_detail) that rises above TRIP_HEIGHT_M and reaches out of its
sector's furniture envelopes, and the corridors' handrails. The boxes come from the same element records the meshes are built from, so an
object and what stops the walker cannot drift apart. ring_circulation.sector_colliders holds the envelopes themselves."""
import math

import habitat_interior
import habitat_ring
import human_entry
import lookout
import modules
import production_detail
import ring_bays
import ring_circulation
import route_fitout

TRIP_HEIGHT_M = 0.20       # PROTOTYPE: lower things are stepped over (issue 38)
OVERHEAD_FROM_M = 2.05     # above a standing 1.75 m body and its hop
FLUSH_M = 0.015            # a placard or a tag this flat on its block is no obstacle
SECTOR_AXES = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def rod_box(a, b, radius):
    along = [b[i]-a[i] for i in range(3)]; length = math.hypot(*along); d = tuple(x/length for x in along)
    helper = (1.0, 0.0, 0.0) if abs(d[0]) < .9 else (0.0, 1.0, 0.0)
    u = production_detail.cross(d, helper); n = math.hypot(*u); u = tuple(x/n for x in u)
    return [(a[i]+b[i])/2 for i in range(3)], (d, u, production_detail.cross(d, u)), [length/2+radius, radius, radius]


def bounding_box(points):
    lo = [min(p[i] for p in points) for i in range(3)]; hi = [max(p[i] for p in points) for i in range(3)]
    return [(lo[i]+hi[i])/2 for i in range(3)], SECTOR_AXES, [(hi[i]-lo[i])/2 for i in range(3)]


def span(box, axis):
    centre, axes, half = box; reach = sum(abs(axes[m][axis])*half[m] for m in range(3))
    return centre[axis]-reach, centre[axis]+reach


def detail_boxes(s, anchor_suffix):
    for name, manifest in production_detail.pack_assemblies(s).items():
        if manifest['anchor'].endswith(anchor_suffix) and production_detail.enabled(s, name):
            for q in production_detail.elements(s, name):
                if q['vs']:
                    yield from ((q['name'], box) for box in q.get('stops', [bounding_box(q['vs'])]))


def fitout_boxes(s, function):
    elements = (route_fitout.sector_elements(s, function)+route_fitout.sector_sign(s, function)+route_fitout.seraph_elements(s, function)[0]
                + route_fitout.landing_elements(s))
    for q in elements:
        if q.get('state') == route_fitout.GARDEN_EXPANSION:
            continue
        if q['shape'] == 'wbox':
            yield q['name'], (list(q['centre']), q['axes'], [x/2 for x in q['size']])
        elif q['shape'] == 'rod':
            for a, b in zip(q['points'], q['points'][1:]):
                yield q['name'], rod_box(a, b, q['radius'])


def landing_boxes(s):
    for q in human_entry.landing_fixtures(s):
        if q['shape'] == 'box':
            yield q['name'], (list(q['world_centre']), q['axes'], [x/2 for x in q['size']])
        elif q['shape'] in ('rod', 'rods'):
            for a, b in human_entry.segments(q):
                yield q['name'], rod_box(a, b, q['radius'])


def reaches_out(box, envelopes):
    spans = [span(box, i) for i in range(3)]
    return not any(all(spans[i][0] >= b['min'][i]-FLUSH_M and spans[i][1] <= b['max'][i]+FLUSH_M for i in range(3)) for b in envelopes)


def in_the_walkers_height(box):
    lowest_y, highest_y = span(box, 1)[1], span(box, 1)[0]      # sector y points down to the deck at 0
    return -highest_y > TRIP_HEIGHT_M and -lowest_y < OVERHEAD_FROM_M


def sector_boxes(s, ring, sector, function):
    envelopes = habitat_interior.zones(s, function)
    chase = next(b for n, b in landing_boxes(s) if n == 'Sector_Landing_Chase')
    envelopes = envelopes+[dict(min=[span(chase, i)[0] for i in range(3)], max=[span(chase, i)[1] for i in range(3)])]
    for source in (detail_boxes(s, f'.SECTOR.{ring}.{sector}'), fitout_boxes(s, function), landing_boxes(s)):
        for name, box in source:
            if in_the_walkers_height(box) and reaches_out(box, envelopes):
                yield name, box


def bay_boxes(s, ring, angle_deg):
    for name, box in detail_boxes(s, f'.BAY.{ring}.{angle_deg:03d}'):
        if in_the_walkers_height(box):
            yield name, box


def bay_to_ring(s, angle_rad, point):
    x, down, along = point; radius_m = ring_circulation.floor_r(s)+down
    return (x, radius_m*math.cos(angle_rad)-along*math.sin(angle_rad), radius_m*math.sin(angle_rad)+along*math.cos(angle_rad))


def handrail_boxes(s, j):
    r = ring_circulation.section(s)['floor_r']-s['ring_circulation']['handrail_height_m']
    for fill in ring_circulation.fills(s, j):
        for side, u, stations in ring_circulation.handrail_runs(s, fill):
            for a, b in zip(stations, stations[1:]):
                yield (f"Ring_{j}_Circ_Handrail{side}_{fill['fill']}", rod_box(ring_circulation.radial(u, r, a), ring_circulation.radial(u, r, b),
                                                                             ring_circulation.HANDRAIL_RADIUS_M))


def ring_obstacles(s, j):
    """The obstacles of ring j for the rig (vehicle frame at the index pose), as ring_circulation.stage lists its boxes."""
    out = []
    def add(part, sector, centre, axes, half):
        out.append({'part': part, 'sector': sector, 'centre_m': list(ring_circulation.at_index(s, j, centre)),
                    'axes': [list(ring_circulation.at_index(s, j, a, False)) for a in axes], 'half_m': list(half)})
    for q in habitat_ring.sectors(s):
        if q['ring'] == j:
            for name, (centre, axes, half) in sector_boxes(s, j, q['index'], q['function']):
                add(name, q['index'], ring_circulation.sector_to_ring(s, q['angle'], centre),
                    [ring_circulation.sector_dir(q['angle'], a) for a in axes], half)
    for angle_deg in range(0, 360, modules.BAY_PITCH_DEG):
        angle_rad = math.radians(angle_deg)
        for name, (centre, axes, half) in bay_boxes(s, j, angle_deg):
            add(name, None, bay_to_ring(s, angle_rad, centre), [ring_circulation.sector_dir(angle_rad, a) for a in axes], half)
    for name, (centre, axes, half) in handrail_boxes(s, j):
        add(name, None, centre, axes, half)
    if lookout.here(s, j):
        for name, centre, axes, half in lookout.obstacles(s):
            add(name, None, centre, axes, half)
    for name, centre, axes, half in ring_bays.obstacles(s, j):
        add(name, None, centre, axes, half)
    return out


if __name__ == '__main__':
    from spec import load
    spec = load()[0]
    for ring in range(1, habitat_ring.ring_count(spec)+1):
        rows = ring_obstacles(spec, ring)
        print(f"ring {'AB'[ring-1]}: {len(rows)} obstacle boxes")
        for sector in (1, 2, 3, None):
            print('  ', sector, sorted({r['part'] for r in rows if r['sector'] == sector}))
