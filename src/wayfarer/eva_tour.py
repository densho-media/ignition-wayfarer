"""The flight round the ship (Explore Exterior tour): its stops and the network of flight lanes that joins them, all clear of the solid
parts (eva_ship.py) by the distances in data/eva_ops.toml [tour]. PROTOTYPE training simulation; standard library only.

    python3 src/wayfarer/eva_tour.py      # the stops, the shortest way between them, its length and clearance

The runtime flies along these lanes and joins them from wherever the astronaut is; it computes no ship geometry of its own.
Ship frame, metres, +X bow, +Z dorsal; azimuth about the ship axis from +Y towards +Z.
"""
import functools
import heapq
import math

import eva_ship
import forward_shield
import habitat_ring
import hull_geometry
import reconciled
import thermal_geometry

LANE_AZIMUTHS_DEG = tuple(range(0, 360, 45))
LANE_SPACING_M = 35.0
JOIN_CANDIDATES = 10
EXIT_HALF_LENGTH_M = 14
EXIT_HALF_WIDTH_M = 8
RAIL_CLEAR_R_M = 8
HOME = 'HOME'


def at(x, r, az_deg):
    a = math.radians(az_deg)
    return (x, r*math.cos(a), r*math.sin(a))


def places(s):
    """The stations along the ship axis that a stop is measured from."""
    fittings = {f['name']: f['x'] for f in hull_geometry.service_fittings(s)}; shield = forward_shield.stations(s)
    return dict(hatch=fittings['Airlock_EVA'], dock=fittings['Dock_Primary'], shield_rim=shield['truss_aft'], shield_face=shield['face'],
                ring_a=habitat_ring.centers(s)[0], blade_front=thermal_geometry.blade_of(s)['front_x_m'],
                engine_exit=reconciled.config(s)['engine_armour']['cowl_x_m'])


def captions(s):
    """One sentence per stop with the ship's own numbers."""
    import fuel_storage
    tanks = fuel_storage.tanks(s); blade = thermal_geometry.blade_of(s); shield = forward_shield.stations(s)
    rim_speed = habitat_ring.omega(s)*habitat_ring.outer(s); rpm = habitat_ring.omega(s)*60/(2*math.pi)
    return dict(
        TANKS=f"{len(tanks)} tanks, each {tanks[0]['length']:.0f} m long, hold the fuel and hydrogen for the way there and back.",
        EYE='Four telescopes sit behind the rim of the Bow Shield, folded away from the dust.',
        RAM_FACE=f"The {2*shield['shield_r']:.0f} m wide shield meets the dust first. In flight nobody goes here.",
        DOCK='Visiting craft dock here, in a lane kept open between the tanks.',
        RINGS=f'Two rings turn {rpm:.0f} times a minute in opposite directions. The rim passes at {rim_speed:.0f} m/s: stay outside.',
        RADIATORS=f"Three blades, {blade['front_x_m']-blade['aft_x_m']:.0f} m long, give off the drive's heat.",
        ENGINES='Four engines stand in a ring at the stern. The drive is off, but the engine armour still glows from the last burn.',
        STERN='The Stern Shield protects the engines when the ship flies tail first to brake.',
        CANYON='Two radiator blades rise on either side of the hull.',
        HOME='Back at the hatch you came out of.')


def stops(s, tour):
    where = places(s); text = captions(s); out = []
    for stop in tour['stop']:
        x0 = where[stop['from']]; p, q = stop['at'], stop['look']
        out.append(dict(id=stop['id'], title=stop['title'], caption=text[stop['id']], p=at(x0+p['x_m'], p['r_m'], p['az_deg']),
                        look=at(x0+q['x_m'], q['r_m'], q['az_deg'])))
    return out


class Space:
    """The free space round the ship: is a straight flight clear of every solid part?"""

    def __init__(self, s, tour):
        margin = {eva_ship.RADIATOR: tour['hot_clearance_m'], eva_ship.RING: tour['ring_clearance_m']}
        parts = eva_ship.solids(s)+eva_ship.bow_shield(s)+eva_ship.hull(s)
        self.parts = [(p, margin.get(p['part'], tour['path_clearance_m']), _bounds(p)) for p in parts]

    def clear(self, a, b):
        lo, hi = [min(a[i], b[i]) for i in range(3)], [max(a[i], b[i]) for i in range(3)]
        return all(eva_ship.segment_clearance_m(p, a, b) >= margin for p, margin, (plo, phi) in self.parts
                   if all(plo[i]-margin <= hi[i] and phi[i]+margin >= lo[i] for i in range(3)))

    def clearance_m(self, a, b):
        return min(eva_ship.segment_clearance_m(p, a, b) for p, _, _ in self.parts)


def _bounds(p):
    if p['kind'] in ('capsule', 'cylinder'):
        return [min(p['a'][i], p['b'][i])-p['radius_m'] for i in range(3)], [max(p['a'][i], p['b'][i])+p['radius_m'] for i in range(3)]
    if p['kind'] == 'disc':
        return [p['x0'], -p['r1'], -p['r1']], [p['x1'], p['r1'], p['r1']]
    half = [sum(abs(axis[i])*size/2 for axis, size in zip(p['axes'], p['size'])) for i in range(3)]
    return [p['centre'][i]-half[i] for i in range(3)], [p['centre'][i]+half[i] for i in range(3)]


def _shortest_cells(start, arrived, room):
    """The shortest way over neighbouring cells of a 1 m grid from `start` to the first cell that has `arrived`, through cells with `room`."""
    steps = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) if (i, j, k) != (0, 0, 0)]
    best, came, queue = {start: 0.0}, {}, [(0.0, start)]
    while queue:
        d, c = heapq.heappop(queue)
        if arrived(c):
            cells = [c]
            while cells[-1] != start:
                cells.append(came[cells[-1]])
            return cells[::-1]
        for step in steps:
            e = tuple(c[i]+step[i] for i in range(3)); w = d+math.hypot(*step)
            if room(e) and w < best.get(e, math.inf):
                best[e] = w; came[e] = c; heapq.heappush(queue, (w, e))
    raise AssertionError(f'no clear way from {start}')


def _straight_runs(points, clear):
    way = points[:1]; i = 0
    while i < len(points)-1:
        i = max(j for j in range(i+1, len(points)) if j == i+1 or clear(points[i], points[j])); way.append(points[i])
    return way


def _beside(s, x):
    """Cells of a 1 m grid to ship axes: along the ship from x, outward on the hatch's azimuth, and across it."""
    a = math.radians(s['prototype']['airlock_angle_deg']); out, across = (0.0, math.cos(a), math.sin(a)), (0.0, -math.sin(a), math.cos(a))
    return lambda c: tuple((x+c[0], 0.0, 0.0)[i]+out[i]*c[1]+across[i]*c[2] for i in range(3))


def way_out(s, space, tour, exit_dx):
    """From the exit hold beside the hatch out between the tanks and the frames' members to the flight lanes: the shortest way on a 1 m grid that keeps the exit
    clearance, with its straight runs joined. It starts at the clear point nearest the hold."""
    margin = tour['exit_clearance_m']; hatch_x = places(s)['hatch']; point = _beside(s, hatch_x); r0, r1 = 8, round(tour['lane_r_m'])
    near = [p for p, _, (lo, hi) in space.parts if lo[0]-margin <= hatch_x+EXIT_HALF_LENGTH_M and hi[0]+margin >= hatch_x-EXIT_HALF_LENGTH_M]
    clear_at = functools.cache(lambda c: all(eva_ship.distance_m(p, point(c)) >= margin for p in near))
    def room(c):
        return abs(c[0]) <= EXIT_HALF_LENGTH_M and abs(c[2]) <= EXIT_HALF_WIDTH_M and c[1] >= r0 and clear_at(c)
    def clear(p, q):
        return all(eva_ship.segment_clearance_m(k, p, q, 0.5) >= margin for k in near)
    start = min((c for c in ((x, r, w) for x in range(-6, 7) for r in range(r0, r0+6) for w in range(-4, 5)) if room(c)),
                key=lambda c: math.dist(point(c), point((exit_dx, r0, 0))))
    return _straight_runs([point(c) for c in _shortest_cells(start, lambda c: c[1] >= r1, room)], clear)


def brow_site(s, space, c, release_dx):
    """The panel fixture behind the Bow Shield that the drone inspects, and its way there from the handrail where the astronaut waits: the shortest way
    on a 1 m grid between the tanks, the frames and the shield's truss, with its straight runs joined, to a stand-off straight aft of the fixture."""
    fixture = forward_shield.brow_panel_fixture_grips(s)[c['assembly']][c['fixture']]; margin = c['way_clearance_m']
    stand = (fixture[0]-c['standoff_m'], *fixture[1:]); hatch_x = places(s)['hatch']; point = _beside(s, hatch_x); r_max = math.hypot(*fixture[1:])+c['way_half_width_m']
    solids = [p for p, _, _ in space.parts if p['id'] != eva_ship.BOW_SHIELD]+eva_ship.bow_truss(s)
    near = [q for q in ((p, *_bounds(p)) for p in solids) if q[2][0]+margin >= hatch_x]
    def keeps(a, b, gap):
        lo, hi = [min(a[i], b[i])-gap for i in range(3)], [max(a[i], b[i])+gap for i in range(3)]
        return all(eva_ship.segment_clearance_m(p, a, b, 0.25) >= gap for p, plo, phi in near
                   if plo[0] <= hi[0] and phi[0] >= lo[0] and plo[1] <= hi[1] and phi[1] >= lo[1] and plo[2] <= hi[2] and phi[2] >= lo[2])
    clear_at = functools.cache(lambda cell: keeps(point(cell), point(cell), margin))
    def room(cell):
        return point(cell)[0] <= stand[0] and RAIL_CLEAR_R_M <= cell[1] <= r_max and abs(cell[2]) <= c['way_half_width_m'] and clear_at(cell)
    release = (release_dx, RAIL_CLEAR_R_M, 0)
    start = min((e for e in ((round(release_dx)+x, RAIL_CLEAR_R_M+r, w) for x in range(-4, 5) for r in range(6) for w in range(-4, 5)) if room(e)), key=lambda e: math.dist(e, release))
    def arrived(cell):
        return math.dist(point(cell), stand) < 1.5 and keeps(point(cell), stand, c['standoff_clearance_m'])
    way = _straight_runs([point(e) for e in _shortest_cells(start, arrived, room)], lambda a, b: keeps(a, b, margin))
    return dict(p=fixture, way=way+[stand])


def work_site(s, c):
    """The training fixtures on the tank beside the exit, each with its outward normal, and the point they are all reached from in a straight
    line."""
    a = math.radians(s['prototype']['airlock_angle_deg']); hatch_x = places(s)['hatch']; line = (math.cos(a), math.sin(a))
    parts = eva_ship.solids(s)+eva_ship.hull(s); tank = next(p for p in parts if p['id'] == c['tank']); centre = tank['a'][1:]
    approach = (hatch_x+c['approach_from_hatch_m'], line[0]*c['approach_r_m'], line[1]*c['approach_r_m'])
    near = [p for p in parts if p is not tank and eva_ship.distance_m(p, approach) < 20]; fixtures = []
    for lane_r in c['lane_r_m']:
        dy, dz = (line[k]*lane_r-centre[k] for k in range(2)); d = math.hypot(dy, dz); normal = (0.0, dy/d, dz/d)
        for dx in c['from_hatch_m']:
            p = (hatch_x+dx, *(centre[k]+normal[k+1]*tank['radius_m'] for k in range(2)))
            stand = tuple(p[k]+normal[k]*c['clearance_m'] for k in range(3))
            clear = min(eva_ship.segment_clearance_m(q, approach, stand) for q in near)
            assert clear >= c['clearance_m'], f'work fixture {dx} m, lane {lane_r} m: only {clear:.2f} m clear'
            fixtures.append((p, normal))
    return dict(approach=approach, fixtures=fixtures)


def lanes(s, tour):
    """Lane nodes: circles of eight points beside the body, round the shield's rim and in front of it."""
    where = places(s); body_r, rim_r = tour['lane_r_m'], tour['rim_lane_r_m']
    widening_x = where['shield_rim']-28.0; aft_x = where['engine_exit']-4.0; n = math.ceil((widening_x-aft_x)/LANE_SPACING_M)
    circles = [(aft_x+(widening_x-aft_x)*k/n, body_r) for k in range(n+1)]
    circles += [(widening_x, rim_r), (where['shield_rim']-9.0, rim_r), (where['shield_face']+18.0, rim_r), (where['shield_face']+18.0, body_r*0.6)]
    return [[at(x, r, az) for az in LANE_AZIMUTHS_DEG] for x, r in circles]


def network(s, tour, exit_dx):
    """Nodes and clear edges: lane circles, neighbouring circles, and every stop and the hatch lane joined to their nearest clear nodes."""
    space = Space(s, tour); circles = lanes(s, tour); nodes = [p for c in circles for p in c]; edges = set(); n = len(LANE_AZIMUTHS_DEG)
    for c in range(len(circles)):
        for k in range(n):
            here = c*n+k; near = [c*n+(k+1) % n]+([(c+1)*n+k] if c+1 < len(circles) else [])
            edges |= {(here, there) for there in near if space.clear(nodes[here], nodes[there])}
    way = way_out(s, space, tour, exit_dx); index = {}; first = len(nodes); nodes += way
    edges |= {(first+k, first+k+1) for k in range(len(way)-1)}
    def join(i):
        near = [j for j in sorted((j for j in range(first)), key=lambda j: math.dist(nodes[j], nodes[i]))[:JOIN_CANDIDATES] if space.clear(nodes[i], nodes[j])]
        assert near, f'node {i} at {nodes[i]} joins no clear lane'
        edges.update((j, i) for j in near)
    join(len(nodes)-1)
    for q in stops(s, tour):
        if q['id'] == HOME:
            index[HOME] = first; continue
        index[q['id']] = i = len(nodes); nodes.append(q['p']); join(i)
    return dict(nodes=nodes, edges=sorted(edges), stop_node=index), space


def transport_ways(s, space, tour, exit_dx, net, c):
    """What the lanes need for the transport drone, whose middle keeps its own clearance: its way between the tanks up from the hatch and its cradle on the
    outside of a tank, as nodes and edges added to the network's. The tour's own way out of the hatch is too tight for it."""
    way = way_out(s, space, dict(tour, exit_clearance_m=c['clearance_m']), exit_dx); cradle = c['cradle']; lane_count = net['stop_node'][HOME]
    tank = next(p for p in eva_ship.solids(s) if p['id'] == cradle['tank']); y, z = tank['a'][1:]; off_axis = math.hypot(y, z); az = math.degrees(math.atan2(z, y))
    x = places(s)['hatch']+cradle['from_hatch_m']; middle_r = off_axis+tank['radius_m']+cradle['deck_above_tank_m']+c['centre_above_deck_m']
    others = [p for p in eva_ship.solids(s)+eva_ship.hull(s) if p['id'] != tank['id']]
    moored, free = at(x, middle_r, az), at(x, middle_r+cradle['clears_the_tank_m'], az)
    assert min(eva_ship.segment_clearance_m(p, moored, free) for p in others) >= tour['path_clearance_m'], 'the cradle stands too near another part'
    first = len(net['nodes']); nodes = way+[free, moored]; edges = [(first+k, first+k+1) for k in range(len(way)-1)]+[(len(way)+first, len(way)+first+1)]
    for i in (len(way)-1, len(way)):
        near = [j for j in sorted(range(lane_count), key=lambda j: math.dist(net['nodes'][j], nodes[i]))[:JOIN_CANDIDATES] if space.clear(nodes[i], net['nodes'][j])]
        assert near, f'the transport drone finds no lane from {nodes[i]}'
        edges += [(j, first+i) for j in near]
    return dict(nodes=nodes, edges=edges, hatch=first, moored=first+len(nodes)-1, closed=[net['stop_node'][HOME]], out=at(0.0, 1.0, az))


def shortest(net, a, b):
    links = {}
    for i, j in net['edges']:
        d = math.dist(net['nodes'][i], net['nodes'][j]); links.setdefault(i, []).append((j, d)); links.setdefault(j, []).append((i, d))
    best = {a: 0.0}; came = {}; queue = [(0.0, a)]
    while queue:
        d, i = heapq.heappop(queue)
        if i == b:
            break
        for j, w in links.get(i, []):
            if d+w < best.get(j, math.inf):
                best[j] = d+w; came[j] = i; heapq.heappush(queue, (d+w, j))
    path = [b]
    while path[-1] != a:
        path.append(came[path[-1]])
    return path[::-1], best[b]


def main():
    import tomllib
    import spec
    s = spec.load()[0]; ops = tomllib.loads((spec.ROOT/'data/eva_ops.toml').read_text()); tour = ops['tour']
    net, space = network(s, tour, ops['exit']['hold_from_hatch_m'])
    order = [q['id'] for q in stops(s, tour)]; total = 0.0
    print(len(net['nodes']), 'nodes', len(net['edges']), 'edges')
    for a, b in zip(['HOME']+order, order):
        path, length = shortest(net, net['stop_node'][a], net['stop_node'][b]); total += length
        clearance = min(space.clearance_m(net['nodes'][i], net['nodes'][j]) for i, j in zip(path, path[1:]))
        print(f'{a:>10} -> {b:<10} {length:6.0f} m  {len(path)} nodes  clear by {clearance:.1f} m')
    print(f'whole flight {total:.0f} m')


if __name__ == '__main__':
    main()
