"""The walk's ways into the storm refuge and the SP-45 storeroom: data/simulations/wf_refuge_store.json (PROTOTYPE, SIMULATION_ONLY).

    python3 src/wayfarer/refuge_store.py       # writes the package and prints the room left along every way

Each way is a loop from the crew trunk through the room's port, round the room and out again, weightless and with the drive on (+X is up, the
aft wall is the floor, the trunk ladder is the way to the port). The rooms, ports, ladder and hatch are human_entry's and storeroom's; this
module only lays a body through them. Vehicle frame.
"""
import json
import math
import sys
from functools import partial
from pathlib import Path

import crew_transfer
import human_entry
import storeroom
import survival_fit

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'data/simulations/wf_refuge_store.json'
FORE, AFT = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0)

BODY_RADIUS_M = 0.22
TUCKED_M, STANDING_M = 1.0, 1.75
EYE_BELOW_CROWN_M = 0.10
EYE_OVER_CARRIED_POINT_M = 0.20
HEAD_RAISED_M = 0.20
EYE_OVER_SOLES_M = STANDING_M-EYE_BELOW_CROWN_M
CRAWL_CLEAR_M = 0.03
TURN_RADIUS_M = 0.35
ROUNDED_OVER_M = 0.30
WORKED_STEP_M = 0.02
KEPT_STEP_M = 0.08
HAND_ACCEL_M_S2 = 0.5
LEAF_CLEAR_M = 0.03
SOLES_M = 0.03
LEAST_CLEAR_M = 0.02
LOOKED_FOR_WITHIN_M = 0.5
REFUGE_TIPS_AT_R_M = 1.70
REFUGE_FLOATING_R_M = 1.95
REFUGE_STANDING_R_M = 2.33
FLOATING_EYE_OVER_FLOOR_M = 1.25
AISLE_END_M = 0.60
LADDER_FOOT_OVER_HATCH_M = 0.20
SECOND_EXIT_DEG, SECOND_EXIT_R_M, SECOND_EXIT_CLEAR_M = 120.0, 2.00, 1.20  # placed by the study of #449, built by #455

add, sub, dot, unit, radial = crew_transfer.add, crew_transfer.sub, crew_transfer.dot, crew_transfer.unit, crew_transfer.radial


def minus(v):
    return tuple(-k for k in v)


def mixed(a, b, share):
    return tuple(p+(q-p)*share for p, q in zip(a, b))


def angle(a, b):
    return math.acos(max(-1.0, min(1.0, dot(a, b))))


def turned(a, b, share):
    between = angle(a, b)
    if between < 1e-6:
        return b
    return unit(tuple((math.sin((1-share)*between)*p+math.sin(share*between)*q)/math.sin(between) for p, q in zip(a, b)))


def pose(phase, centre, up, gaze, axis, length, raised=0.0):
    """A body by its middle: its head end lies along `axis`, its eyes near the head end and `raised` over it toward the view's up."""
    eye = add(add(centre, axis, length/2-EYE_BELOW_CROWN_M), up, raised)
    return dict(phase=phase, centre=centre, eye=eye, up=up, gaze=gaze, axis=axis, length=length, raised=raised)


def upright(phase, eye, gaze, length):
    return pose(phase, add(eye, FORE, EYE_BELOW_CROWN_M-length/2), FORE, gaze, FORE, length)


def ends(q):
    return add(q['centre'], q['axis'], q['length']/2), add(q['centre'], q['axis'], -q['length']/2)


def travel(a, b):
    moved = [math.dist(p, q) for p, q in zip((a['eye'], *ends(a)), (b['eye'], *ends(b)))]
    return max(*moved, TURN_RADIUS_M*angle(a['gaze'], b['gaze']), TURN_RADIUS_M*angle(a['up'], b['up']))


def between(a, b, share):
    return pose(b['phase'], mixed(a['centre'], b['centre'], share), turned(a['up'], b['up'], share), turned(a['gaze'], b['gaze'], share),
                turned(a['axis'], b['axis'], share), a['length']+(b['length']-a['length'])*share, a['raised']+(b['raised']-a['raised'])*share)


def evenly(keys, step):
    out = [keys[0]]
    for a, b in zip(keys, keys[1:]):
        n = max(1, math.ceil(travel(a, b)/step))
        out += [between(a, b, k/n) for k in range(1, n+1)]
    return out


def rounded(way, over):
    """Every corner of a densely laid way rounded by a running mean; the ends stay where they are."""
    half, out = round(over/2/WORKED_STEP_M), []
    for i, q in enumerate(way):
        k = min(half, i, len(way)-1-i)
        near = way[i-k:i+k+1]
        mean = {name: tuple(sum(v)/len(near) for v in zip(*(p[name] for p in near))) for name in ('centre', 'up', 'gaze', 'axis')}
        out.append(pose(q['phase'], mean['centre'], unit(mean['up']), unit(mean['gaze']), unit(mean['axis']),
                        sum(p['length'] for p in near)/len(near), sum(p['raised'] for p in near)/len(near)))
    return out


def laid(keys):
    return rounded(evenly(keys, WORKED_STEP_M), ROUNDED_OVER_M)


def loop(way_in, round_the_room):
    return laid(way_in+round_the_room+[led_out(q) for q in reversed(way_in)])


def led_out(q):
    """A pose of the way in on the way out: again head first, looking where the hands go."""
    head_first = abs(dot(q['axis'], FORE)) < 0.5 and dot(q['axis'], q['gaze']) > 0.9
    return pose(q['phase'], q['centre'], q['up'], minus(q['gaze']), minus(q['axis']) if head_first else q['axis'], q['length'], q['raised'])


# ---------- the two ports and the trunk between them -----------------------------------------------------------------------------------------

def refuge_port(s):
    r = human_entry.refuge_station(s)
    return dict(x=r['x'], th=r['th'], clear=r['clear'], inner_face=r['inner'], floor=r['cavity_x0'], ceiling=r['cavity_x1'])


def store_port(s):
    p, st = storeroom.port(s), storeroom.station(s)
    return dict(x=p['x'], th=st['phi'], clear=p['clear'], inner_face=st['ui'], floor=st['xf'], ceiling=st['xc'])


def at(port, x, r, across=0.0):
    _, tangential, outward = human_entry.axes_at(port['th'])
    return add(add((x, 0.0, 0.0), outward, r), tangential, across)


def outward(port):
    return human_entry.axes_at(port['th'])[2]


def sideways(port):
    return human_entry.axes_at(port['th'])[1]


def crawling_eye_x(port):
    return port['x']-port['clear']+BODY_RADIUS_M+CRAWL_CLEAR_M+HEAD_RAISED_M


def through_the_port(port, x, phase, stands_up_at_r, length):
    """Head first along the port's own axis, the eyes raised over the body, and upright again once the feet are through."""
    out = outward(port)
    return [pose('step', at(port, x, 0.0), FORE, out, out, TUCKED_M, HEAD_RAISED_M),
            pose(phase, at(port, x, stands_up_at_r), FORE, out, out, TUCKED_M, HEAD_RAISED_M),
            pose('room', at(port, max(x, port['floor']+length/2+2*CRAWL_CLEAR_M), stands_up_at_r), FORE, out, FORE, length)]


def weightless_way_in(port, stands_up_at_r):
    """Off the trunk's rail (head aft, as the rail leads), rolled over about the line of sight until the room's own up is the body's, and tipped
    forward into the port."""
    out, side, middle = outward(port), sideways(port), at(port, port['x'], 0.0)
    on_the_rail = add(middle, AFT, EYE_OVER_CARRIED_POINT_M+EYE_BELOW_CROWN_M-TUCKED_M/2)
    return [pose('trunk', on_the_rail, AFT, out, AFT, TUCKED_M), pose('trunk', middle, side, out, side, TUCKED_M),
            pose('trunk', middle, FORE, out, FORE, TUCKED_M)]+through_the_port(port, port['x'], 'port', stands_up_at_r, TUCKED_M)


def on_the_ladder(s, x):
    """Facing the rungs, as close to the fall-arrest rail as the body allows."""
    steps = human_entry.trunk_ladder(s)
    off_the_axis = steps['rail_r']-steps['rail_rr']-BODY_RADIUS_M-CRAWL_CLEAR_M
    return upright('ladder', radial(x, off_the_axis, steps['th']), human_entry.axes_at(steps['th'])[2], STANDING_M)


def climbing_way_in(s, port, stands_up_at_r):
    """Off the ladder with the eyes level with the crawl: turned to the port, the hands on its rails, and head first over the sill."""
    x = crawling_eye_x(port)
    return [on_the_ladder(s, x), upright('step', at(port, x, 0.0), outward(port), 1.5)]+through_the_port(port, x-HEAD_RAISED_M, 'sill', stands_up_at_r, 1.3)


def ladder(s):
    """The stretch of the trunk ladder between the two pressure hatches round both ports, as the eyes of a climber take it."""
    below = max(q['x']+q['depth']/2 for q in human_entry.trunk_hatches(s) if q['x'] < refuge_port(s)['x'])
    foot = min(x for x in human_entry.trunk_ladder(s)['rungs'] if x >= below+LADDER_FOOT_OVER_HATCH_M)
    return laid([on_the_ladder(s, foot+EYE_OVER_SOLES_M), on_the_ladder(s, crawling_eye_x(store_port(s)))])


# ---------- round the rooms ------------------------------------------------------------------------------------------------------------------

def round_the_refuge(port, eye_x, r, length):
    steps = 72
    angles = [port['th']+2*math.pi*k/steps for k in range(steps+1)]
    return [upright('room', radial(eye_x, r, th), human_entry.axes_at(th)[1], length) for th in angles]


def along_the_aisle(s, port, eye_x, length):
    (_, outer, _, _), (_, _, inner, _) = storeroom.rows(s)
    far, side, out = storeroom.station(s)['half']-AISLE_END_M, sideways(port), outward(port)
    stations = [(0.0, out), (0.0, minus(side)), (-far, minus(side)), (-far, out), (-far, side), (far, side), (far, out), (far, minus(side)), (0.0, minus(side))]
    return [upright('room', at(port, eye_x, (outer+inner)/2, t), gaze, length) for t, gaze in stations]


def refuge_way(s, under_thrust):
    port = refuge_port(s)
    if under_thrust:
        return loop(climbing_way_in(s, port, REFUGE_TIPS_AT_R_M), round_the_refuge(port, port['floor']+EYE_OVER_SOLES_M, REFUGE_STANDING_R_M, STANDING_M))
    return loop(weightless_way_in(port, REFUGE_TIPS_AT_R_M), round_the_refuge(port, port['x']+EYE_OVER_CARRIED_POINT_M, REFUGE_FLOATING_R_M, TUCKED_M))


def store_way(s, under_thrust):
    port = store_port(s)
    tips_at_r = port['inner_face']+TUCKED_M/2+0.05
    if under_thrust:
        return loop(climbing_way_in(s, port, tips_at_r), along_the_aisle(s, port, port['floor']+EYE_OVER_SOLES_M, STANDING_M))
    return loop(weightless_way_in(port, tips_at_r), along_the_aisle(s, port, port['floor']+FLOATING_EYE_OVER_FLOOR_M, TUCKED_M))


# ---------- the room left along a way --------------------------------------------------------------------------------------------------------

def to_rod(p, a, b, radius):
    along = sub(b, a)
    share = max(0.0, min(1.0, dot(sub(p, a), along)/max(dot(along, along), 1e-12)))
    return math.dist(p, add(a, along, share))-radius


def to_box(p, q):
    d = sub(p, q['world_centre'])
    return math.sqrt(sum(max(abs(dot(d, e))-size/2, 0.0)**2 for e, size in zip(q['axes'], q['size'])))


def to_ring(p, q):
    """A hatch frame (a ring) or a parked trunk leaf (a disc)."""
    along, off = sub(q['b'], q['a']), sub(p, q['a'])
    thick = math.dist(q['a'], q['b'])
    axial = dot(off, along)/thick
    rho = math.dist(off, tuple(k*axial/thick for k in along))
    return math.hypot(max(axial-thick, -axial, 0.0), max(rho-q['r1'], q['r0']-rho, 0.0))


def pieces(fixtures):
    """Every fixture as convex pieces: (name, distance from a point to its surface, middle, farthest point from the middle)."""
    out = []
    for q in fixtures:
        if 'world_centre' in q:
            out.append((q['name'], partial(to_box, q=q), q['world_centre'], math.hypot(*q['size'])/2))
        elif q['shape'] == 'tube':
            out.append((q['name'], partial(to_ring, q=q), mixed(q['a'], q['b'], 0.5), math.hypot(q['r1'], math.dist(q['a'], q['b'])/2)))
        else:
            for a, b in q['segments'] if 'segments' in q else zip(q['points'], q['points'][1:]):
                out.append((q['name'], partial(to_rod, a=a, b=b, radius=q['radius']), mixed(a, b, 0.5), math.dist(a, b)/2+q['radius']))
    return out


def in_the_bore(port, p):
    off = sub(p, (port['x'], 0.0, 0.0))
    along = dot(off, outward(port))
    return port['clear']-math.dist(off, tuple(k*along for k in outward(port))) if along > 0.0 else -math.inf


def free_in_the_trunk(s):
    trunk_r = s['crew_transfer']['trunk_clear_radius_m']
    return lambda p: trunk_r-math.hypot(p[1], p[2])


def free_in_the_refuge(s):
    r = human_entry.refuge_station(s)
    return lambda p: min(math.hypot(p[1], p[2])-r['inner'], r['pressure']-math.hypot(p[1], p[2]), p[0]-r['cavity_x0'], r['cavity_x1']-p[0])


def free_in_the_store(s):
    st, (_, eu, et) = storeroom.station(s), storeroom.frame(s)
    return lambda p: min(dot(p, eu)-st['ui'], st['uo']-dot(p, eu), st['half']-abs(dot(p, et)), p[0]-st['xf'], st['xc']-p[0])


def parked_leaf(s):
    leaf, st = storeroom.leaf(s), storeroom.station(s)
    t0, t1 = leaf['park']
    return storeroom._box('Storeroom_Hatch_Leaf', 'parked leaf', storeroom.port(s)['x'], st['ui']+1.5*leaf['thickness'], (t0+t1)/2,
                          (2*leaf['radius'], t1-t0, leaf['thickness']), s)


def body_points(q):
    """The middle line of the body's capsule, a little short of the soles, which may stand on the floor."""
    crown, soles = ends(q)
    soles = add(soles, q['axis'], SOLES_M)
    shortened = BODY_RADIUS_M/q['length']
    return [mixed(crown, soles, shortened+(1-2*shortened)*k/8) for k in range(9)]


def clearance_m(s, room, way):
    """The least free space round the body along a way: to the walls of trunk, port and room and to every fixture in them. Returns it (at most
    LOOKED_FOR_WITHIN_M), what is nearest there and the pose's number."""
    port, in_the_room = (refuge_port(s), free_in_the_refuge(s)) if room == 'refuge' else (store_port(s), free_in_the_store(s))
    in_the_trunk = free_in_the_trunk(s)
    fixtures = human_entry.refuge_fixtures(s)+survival_fit.refuge(s) if room == 'refuge' else storeroom.fixtures(s)+[parked_leaf(s)]
    about = pieces(human_entry.trunk_fixtures(s)+fixtures)
    worst = (LOOKED_FOR_WITHIN_M, '', 0)
    for i in range(0, len(way), 4):
        q = way[i]
        reach = q['length']/2+LOOKED_FOR_WITHIN_M
        near = [(name, distance) for name, distance, middle, size in about if math.dist(middle, q['centre']) < reach+size]
        for p in body_points(q):
            walls = max(in_the_trunk(p), in_the_bore(port, p), in_the_room(p))
            worst = min(worst, (walls-BODY_RADIUS_M, 'walls', i), *((distance(p)-BODY_RADIUS_M, name, i) for name, distance in near))
    return worst


def leaf_can_turn(s):
    """Tells of a body whether the storeroom's leaf can turn without touching it."""
    leaf, port_x, (_, eu, et) = storeroom.leaf(s), storeroom.port(s)['x'], storeroom.frame(s)
    wall, hinge = storeroom.station(s)['ui'], leaf['hinge']
    swings_over = 2*leaf['radius']+BODY_RADIUS_M+LEAF_CLEAR_M

    def is_clear(p):
        d = sub(p, hinge)
        return dot(p, eu)+BODY_RADIUS_M < wall or abs(p[0]-port_x) > leaf['radius']+BODY_RADIUS_M or math.hypot(dot(d, eu), dot(d, et)) > swings_over
    return lambda q: all(is_clear(p) for p in body_points(q))


# ---------- the package ----------------------------------------------------------------------------------------------------------------------

def kept(way, leaf_clear):
    """The way as the walk takes it: the carried point under the eyes, the view's up, where the eyes look, the travel along the way and the pace
    its bends allow the hands."""
    along = [0.0]
    for a, b in zip(way, way[1:]):
        along.append(along[-1]+travel(a, b))
    last, out = -math.inf, []
    for i, q in enumerate(way):
        if along[i]-last < KEPT_STEP_M and i != len(way)-1:
            continue
        beside = min(5, i, len(way)-1-i)
        a, b = way[i-beside], way[i+beside]
        bend = math.dist(add(a['eye'], b['eye']), tuple(2*k for k in q['eye']))/max(((along[i+beside]-along[i-beside])/2)**2, 1e-9)
        last = along[i]
        out.append(dict(phase=q['phase'], p=[round(k, 4) for k in add(q['eye'], q['up'], -EYE_OVER_CARRIED_POINT_M)], up=[round(k, 3) for k in q['up']],
                        gaze=[round(k, 3) for k in q['gaze']], s_m=round(last, 4), pace_m_s=round(min(2.0, math.sqrt(HAND_ACCEL_M_S2/max(bend, 1e-3))), 3),
                        leaf_clear=leaf_clear(q)))
    return out


def hatch_stops(way):
    """Where the body waits for the storeroom's hatch, in metres along the way: [in the trunk, in the room] on the way in and on the way out."""
    in_the_way = [i for i, q in enumerate(way) if not q['leaf_clear'] and q['phase'] != 'room']
    room = [i for i, q in enumerate(way) if q['phase'] == 'room']
    first, last = room[0], room[-1]
    entry, leaving = [i for i in in_the_way if i < first], [i for i in in_the_way if i > last]
    inside_from = next(i for i in range(first, last) if way[i]['leaf_clear'])
    inside_to = next(i for i in range(last, first, -1) if way[i]['leaf_clear'])
    return [[way[entry[0]-1]['s_m'], way[inside_from]['s_m']], [way[inside_to]['s_m'], way[leaving[-1]+1]['s_m']]]


def second_way_out(s):
    """Where the refuge's second exit will open in its forward wall; the way round the room passes it, so a branch can start there."""
    return dict(status='OPEN', x_m=round(human_entry.refuge_station(s)['cavity_x1'], 4), angle_deg=SECOND_EXIT_DEG, r_m=SECOND_EXIT_R_M, clear_radius_m=SECOND_EXIT_CLEAR_M/2)


def package(s):
    leaf = storeroom.leaf(s)
    clear = {'refuge': lambda _: True, 'store': leaf_can_turn(s)}
    laid_out = {'weightless': {'refuge': refuge_way(s, False), 'store': store_way(s, False)},
                'under_thrust': {'refuge': refuge_way(s, True), 'store': store_way(s, True)}}
    ways = {state: {room: kept(way, clear[room]) for room, way in rooms.items()} for state, rooms in laid_out.items()}
    made = dict(schema=1, status='PROTOTYPE', use='SIMULATION_ONLY', frame='vehicle', source='src/wayfarer/refuge_store.py',
                rooms=dict(refuge=dict(port=_port(refuge_port(s)), second_way_out=second_way_out(s)),
                           store=dict(port=_port(store_port(s)), leaf=dict(source_name='Storeroom_Hatch_Leaf', hinge_m=_r(leaf['hinge']), axis=list(FORE),
                                                                          opens_deg=leaf['open_deg']),
                                      hatch_stops_m={state: hatch_stops(ways[state]['store']) for state in ways})),
                ladder=kept(ladder(s), lambda _: True), ways=ways)
    return made, {f'{room} {state}': clearance_m(s, room, way) for state, rooms in laid_out.items() for room, way in rooms.items()}


def _r(v):
    return [round(k, 4) for k in v]


def _port(port):
    return dict(x_m=round(port['x'], 4), angle_deg=round(math.degrees(port['th']), 3), clear_radius_m=port['clear'], floor_x_m=round(port['floor'], 4))


def text(made):
    return json.dumps(made, separators=(',', ':'))+'\n'


if __name__ == '__main__':
    import spec
    made, free = package(spec.load()[0])
    OUT.write_text(text(made))
    for name, (least, against, _) in free.items():
        print(f'{name}: {least*100:.1f} cm free, least at {against}')
    print('second way out of the refuge:', made['rooms']['refuge']['second_way_out'])
    sys.exit(1 if min(least for least, _, _ in free.values()) < LEAST_CLEAR_M else 0)
