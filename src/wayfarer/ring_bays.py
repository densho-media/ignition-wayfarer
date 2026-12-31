"""RING-BAYS: the table of the 48 places of both habitat rings ([ring_bays], PROTOTYPE) and the one shell every opened bay is built from,
its front, the shut fronts of the closed bays, the finished rings' mass, and the fit screen.

Ring-local results. A bay's own coordinates: u along the ship axis, r from the axis, t the angle from the bay's middle (for a rod: u, height
above the floor, metres along the ring). Standard library only.

    python3 src/wayfarer/ring_bays.py      # table, masses and fit screen
"""
import math

import habitat_ring
import lookout
import ring_circulation as rc
from helm_room import rod

PLACE_DEG = 15.0
FRONT_GAP_M = 0.012
SHUT_FRONT_PROUD_M = 0.010
LINTEL_M = 0.10
JAMB_M = 0.09
LIGHT_FROM_END_M = 0.25
RAIL_OFF_WALL_M = 0.07
RAIL_RADIUS_M = 0.0175
THRUST_G = 1.5


def table(s):
    return s['ring_bays']


def ceiling_r(s):
    return rc.floor_r(s)-table(s)['clear_height_m']


def corridor_wall_u(s):
    return rc.section(s)['clear_u'][1]


def depth_m(s):
    return table(s)['forward_u_m']-corridor_wall_u(s)


def web_half_angle(s):
    r = s['habitat_ring']
    return r['construction']['web_m']/(r['sector_inner_radius_m']+r['sector_outer_radius_m'])


def _full_span(s, middle):
    beside_frame = web_half_angle(s)+table(s)['liner_m']/rc.floor_r(s)
    reach = math.radians(PLACE_DEG)/2-beside_frame
    return middle-reach, middle+reach


def _part_span(s, middle, part):
    q, floor = table(s), rc.floor_r(s)
    start, stop = _full_span(s, middle)
    beside_spoke = math.radians(s['habitat_ring']['construction']['node_half_deg'])+q['liner_m']/floor
    lock_end = start+q['lock_length_m']/floor
    return {'': (start, stop), 'a': (start, middle-beside_spoke), 'b': (middle+beside_spoke, stop), 'near': (start, lock_end),
            'rest': (lock_end+q['partition_m']/floor, stop)}[part]


def places(s, ring):
    """Every row of the ring's table with its code, its angles and its length at the floor."""
    out = []
    for row in table(s)['ring_'+'ab'[ring-1]] if 'ring_bays' in s else []:
        part = row.get('part', '')
        t0, t1 = _part_span(s, math.radians(row['at_deg']), part)
        out.append(dict({'map': row['name'], **row}, ring=ring, part=part, code=f"{row['at_deg']:03}{part}", id=f"{'AB'[ring-1]}{row['at_deg']:03}{part}", t0=t0, t1=t1,
                        middle=(t0+t1)/2, length_m=(t1-t0)*rc.floor_r(s), object=f"Ring_{ring}_Bay_{row['at_deg']:03}{part}"))
    return out


def opened(s, ring):
    return [p for p in places(s, ring) if p['state'] == 'open']


def shut(s, ring):
    return [p for p in places(s, ring) if p['state'] == 'closed']


def clear_m3(s, place):
    return depth_m(s)*habitat_ring.annulus_area_factor(ceiling_r(s), rc.floor_r(s))*(place['t1']-place['t0'])


def corridor_opening(s, place):
    """What the corridor's own generator needs to know of an opened bay."""
    return dict(id=f"Bay_{place['code']}", name=place['name'], t0=place['t0'], t1=place['t1'], forward_u=table(s)['forward_u_m'], clear_m3=clear_m3(s, place), front=True)


# ---------- the front ----------------------------------------------------------------------------------------------------------------------

def leaf_height_m(s):
    return s['ring_circulation']['corridor_clear_height_m']/table(s)['front_leaves']


def front_leaves(s):
    """The leaves of a front from the floor up: closed radii, axial station, and the scale about the ring's axis that parks each one in the housing."""
    q, floor, high = table(s), rc.floor_r(s), leaf_height_m(s)
    parked_top = floor-s['ring_circulation']['corridor_clear_height_m']-high
    out = []
    for k in range(q['front_leaves']):
        u = corridor_wall_u(s)+FRONT_GAP_M+k*q['front_leaf_pitch_m']
        r0, r1 = floor-(k+1)*high, floor-k*high
        out.append(dict(number=k+1, u=(u, u+q['front_leaf_m']), r=(r0, r1), overlap_r=r0-(q['front_overlap_m'] if k < q['front_leaves']-1 else 0.0),
                        parked_scale=parked_top/r0))
    return out


def housing(s):
    """The slot over the opening that takes the parked leaves: u and r limits of its clear space."""
    q = table(s)
    lowest = min(q_['overlap_r']*q_['parked_scale'] for q_ in front_leaves(s))
    return (corridor_wall_u(s), corridor_wall_u(s)+q['front_housing_m']), (lowest-0.02, rc.section(s)['ceiling_r'])


def latches(s, length_m):
    return max(2, math.ceil(length_m/table(s)['latch_pitch_m']))


def latch_load_N(s, length_m, equipment_kg=0.0):
    """Load on one latch when the engine thrusts: the front, and whatever leans on it, pressed toward the corridor."""
    front_kg = table(s)['front_kg_m2']*length_m*s['ring_circulation']['corridor_clear_height_m']
    return (front_kg+equipment_kg)*THRUST_G*habitat_ring.G0/latches(s, length_m)


# ---------- what is left of the ring's fill ------------------------------------------------------------------------------------------------

def cavities(s, ring, fill):
    """Where opened bays and the lookout replace the fill between two web frames: angles, and (u0, u1, r0, r1) of the room, the housing and the corridor."""
    out = []
    here = next(f for f in rc.fills(s, ring) if f['fill'] == fill)
    q = table(s) if 'ring_bays' in s else None
    tunnel = rc.section(s)['tunnel']
    for p in opened(s, ring):
        if here['t0'] < p['middle'] < here['t1']:
            d = q['liner_m']
            (_, slot_u), (slot_r, _) = housing(s)
            out.append(dict(t0=p['t0']-d/rc.floor_r(s), t1=p['t1']+d/rc.floor_r(s), corridor_u=tunnel[0], open_u=corridor_wall_u(s)-d, slot_u=slot_u+0.02,
                            slot_r=slot_r-0.02, forward_u=q['forward_u_m']+d, top_r=ceiling_r(s)-d, corridor_r=tunnel[2], deck_r=tunnel[3]))
    if lookout.here(s, ring, fill):
        corridor_u, open_u, forward_u, top_r, deck_r, t0, t1 = lookout.cavity(s)
        out.append(dict(t0=t0, t1=t1, corridor_u=corridor_u, open_u=open_u, slot_u=open_u, slot_r=top_r, forward_u=forward_u, top_r=top_r, corridor_r=tunnel[2], deck_r=deck_r))
    return sorted(out, key=lambda c: c['t0'])


def solids_left(cavity, u0, u1, r0, r1):
    """The pieces (u0, u1, r0, r1) of a fill cassette that stay round a cavity."""
    c = cavity
    return [(u0, c['corridor_u'], r0, r1), (c['corridor_u'], c['forward_u'], c['deck_r'], r1), (c['forward_u'], u1, r0, r1),
            (c['corridor_u'], c['open_u'], r0, c['corridor_r']), (c['open_u'], c['slot_u'], r0, c['slot_r']), (c['slot_u'], c['forward_u'], r0, c['top_r'])]


# ---------- the shell ----------------------------------------------------------------------------------------------------------------------

def _arc(u, r, t):
    return dict(shape='arc', u=u, r=r, t=t)


def _disc(u, height, along, radius, sides=40):
    return dict(shape='disc', u=u, height=height, along=along, radius=radius, sides=sides)


def _bands(half, count, gap):
    pitch = 2*half/count
    return [(-half+k*pitch+gap/2, -half+(k+1)*pitch-gap/2) for k in range(count)]


def shape_of(place):
    """Bays of one shape share their meshes."""
    return round(place['length_m'], 4), place['kind'] == 'machine', place['kind'] == 'exit'


def parts(s, place):
    """{part: finish, role, solids, kind} of an opened bay's shell about its own middle."""
    q, floor, top = table(s), rc.floor_r(s), ceiling_r(s)
    corridor_top = rc.section(s)['ceiling_r']
    near, far, d = corridor_wall_u(s), q['forward_u_m'], q['liner_m']
    half, end, m = place['length_m']/2/floor, d/floor, 1/floor
    high = lambda h: floor-h
    (_, slot_u), (slot_r, _) = housing(s)
    count = max(1, round(place['length_m']/1.16))

    wall = [_arc((far, far+d), (top-d, floor+d), (-half-end, half+end))]
    wall += [_arc((slot_u, far), (top-d, floor+d), t) for t in ((-half-end, -half), (half, half+end))]
    wall += [_arc((near, slot_u), (slot_r, floor+d), t) for t in ((-half-end, -half), (half, half+end))]
    lintel = [_arc((slot_u-0.015, slot_u), (slot_r, corridor_top+0.01), (-half, half)), _arc((near-0.03, near), (slot_r, corridor_top+0.004), (-half, half))]
    panels = [_arc((far-0.012, far), (high(2.24), high(0.16)), t) for t in _bands(half-0.03*m, count, 0.012*m)]
    panels += [_arc((slot_u+0.03, far-0.03), (high(2.24), high(0.16)), t) for t in ((-half, -half+0.012*m), (half-0.012*m, half))]
    ceiling = [_arc((slot_u, far), (top-d, top), (-half, half))]
    deck = [_arc((near, far), (floor, floor+d), (-half, half))]
    skirting = [_arc((far-0.02, far), (high(0.12), floor), (-half, half))]
    skirting += [_arc((slot_u, far-0.02), (high(0.12), floor), t) for t in ((-half, -half+0.02*m), (half-0.02*m, half))]
    tracks = [_arc((u-0.02, u+0.02), (high(0.004), floor), (-half+0.10*m, half-0.10*m)) for u in (near+0.45, far-0.35)]
    tracks += [_arc((far-0.020, far-0.012), (high(h+0.02), high(h-0.02)), (-half+0.10*m, half-0.10*m)) for h in (0.50, 1.90)]
    trim = [_arc((near-0.012, slot_u), (corridor_top, floor), t) for t in ((-half, -half+0.03*m), (half-0.03*m, half))]
    trim += [_arc((near-0.012, near), (corridor_top, corridor_top+0.04), (-half, half))]
    sockets = [_arc((front_leaves(s)[0]['u'][0]-0.012, front_leaves(s)[0]['u'][1]+0.012), (high(0.003), floor), (t-0.04*m, t+0.04*m)) for t in _latch_angles(s, place)]
    lamps = [_arc((u-0.04, u+0.04), (top, top+0.02), t) for u in ((slot_u+far)/2,) for t in _bands(half-LIGHT_FROM_END_M*m, max(1, count//2), 0.35*m)]
    rail_h, reach = s['ring_circulation']['handrail_height_m'], place['length_m']/2-0.20
    stations = [-reach+k*2*reach/max(1, count) for k in range(max(1, count)+1)]
    bow = lambda along: floor-math.sqrt(floor**2-along**2)
    at = lambda along, u: (u, rail_h+bow(along), along)
    rails = [rod(*[at(v, far-RAIL_OFF_WALL_M) for v in stations], radius=RAIL_RADIUS_M)]
    rails += [rod(at(v, far-RAIL_OFF_WALL_M), at(v, far), radius=0.011) for v in stations]

    def part(finish, role, solids, kind='ring_bay_fixture'):
        return dict(finish=finish, role=role, solids=solids, kind=kind)

    out = {'Walls': part('wall', 'bay walls', wall+lintel), 'Wall_Panels': part('bezel', 'replaceable wall panels', panels), 'Ceiling': part('ceiling', 'bay ceiling', ceiling),
           'Deck': part('deck', 'bay deck, level with the corridor', deck), 'Skirting': part('cover', 'skirting', skirting),
           'Tracks': part('frame', 'fixing tracks in the deck and the wall for the bay\'s equipment', tracks),
           'Edge': part('frame', 'guides of the front and frame of the opening', trim), 'Latch_Sockets': part('safety', 'floor sockets of the front\'s latches', sockets),
           'Light': part('light', 'ceiling light', lamps), 'Rail': part('rail', 'grab rail', rails)}
    if place['kind'] == 'exit':
        out |= _roof_hatch(s, part)
    return out


def _roof_hatch(s, part):
    q, high = table(s), table(s)['clear_height_m']
    u, r = (housing(s)[0][1]+q['forward_u_m'])/2, q['hatch_clear_m']/2
    return {'Hatch_Collar': part('safety', 'collar of the roof hatch', [_disc(u, (high-0.025, high), 0.0, r+q['hatch_collar_m'])]),
            'Hatch': part('cover', 'roof hatch, drawn shut; the hoop behind it is not open yet', [_disc(u, (high-0.07, high-0.025), 0.0, r)]),
            'Hatch_Wheel': part('rail', 'hand wheel of the roof hatch', [_disc(u, (high-0.11, high-0.07), 0.0, 0.05, 16), _disc(u, (high-0.13, high-0.11), 0.0, 0.17, 24)])}


def _latch_angles(s, place):
    floor, n = rc.floor_r(s), latches(s, place['length_m'])
    return [(-place['length_m']/2+place['length_m']*(k+0.5)/n)/floor for k in range(n)]


def front_parts(s, place):
    """One record per leaf, closed: its solids per finish and the scale that parks it."""
    floor, m, out = rc.floor_r(s), 1/rc.floor_r(s), []
    half = place['length_m']/2/floor-0.032*m
    clear, pressure = place['kind'] == 'machine', place['kind'] == 'exit'
    for leaf in front_leaves(s):
        (u0, u1), (r0, r1), rim = leaf['u'], leaf['r'], 0.045
        r0 = leaf['overlap_r']
        panes = _bands(half-rim*m, max(1, round(place['length_m']/1.16)), rim*m)
        frame = [_arc((u0, u1), (r0, r0+rim), (-half, half)), _arc((u0, u1), (r1-rim, r1), (-half, half))]
        stiles = [(-half, panes[0][0])]+[(a[1], b[0]) for a, b in zip(panes, panes[1:])]+[(panes[-1][1], half)]
        frame += [_arc((u0, u1), (r0+rim, r1-rim), t) for t in stiles]
        middle, thin = (u0+u1)/2, 0.004 if clear else 0.007
        solids = dict(frame=frame)
        solids['glass' if clear else 'safety_panel' if pressure else 'panel'] = [_arc((middle-thin, middle+thin), (r0+rim, r1-rim), t) for t in panes]
        if leaf['number'] == 1:
            solids['safety'] = [_arc((u0-0.004, u1+0.004), (r1-0.10, r1-0.003), (t-0.03*m, t+0.03*m)) for t in _latch_angles(s, place)]
        out.append(dict(number=leaf['number'], object=f"{place['object']}_Front_{leaf['number']}", parked_scale=leaf['parked_scale'], solids=solids))
    return out


def shut_front(s, place):
    """The corridor face of a bay that is not open yet: its frame and its shut, latched leaves, in the wall's plane."""
    floor, m, half = rc.floor_r(s), 1/rc.floor_r(s), place['length_m']/2/rc.floor_r(s)
    u, top = corridor_wall_u(s), rc.section(s)['ceiling_r']
    face = lambda proud, r, t: _arc((u-proud, u), r, t)
    foot, high = floor-0.012, lambda h: floor-h
    frame = [face(SHUT_FRONT_PROUD_M, (top, foot), t) for t in ((-half, -half+JAMB_M*m), (half-JAMB_M*m, half))]
    frame += [face(SHUT_FRONT_PROUD_M, (top, top+LINTEL_M), (-half+JAMB_M*m, half-JAMB_M*m))]
    inner = half-JAMB_M*m
    leaf = leaf_height_m(s)
    frame += [face(0.003, (high(k*leaf+0.008), high(k*leaf-0.008)), (-inner, inner)) for k in range(1, table(s)['front_leaves'])]
    seams = _bands(inner, max(1, round(place['length_m']/1.16)), 0.014*m)
    frame += [face(0.003, (top+LINTEL_M, foot), (a[1], b[0])) for a, b in zip(seams, seams[1:])]
    return dict(frame=frame, safety=[face(0.007, (high(0.13), high(0.03)), (t-0.03*m, t+0.03*m)) for t in _latch_angles(s, place)])


# ---------- the walk -----------------------------------------------------------------------------------------------------------------------

def _tangent_box(u, r, t):
    middle = (t[0]+t[1])/2
    radius = sum(r)/2
    axes = ((1.0, 0.0, 0.0), (0.0, -math.cos(middle), -math.sin(middle)), (0.0, -math.sin(middle), math.cos(middle)))
    half = ((u[1]-u[0])/2, (r[1]-r[0])/2, radius*math.tan((t[1]-t[0])/2))
    return rc.radial(sum(u)/2, radius, middle), axes, half


def obstacles(s, ring):
    """Boxes a walker meets in the opened bays: (name, centre, axes, half sizes), ring-local."""
    q, floor = table(s), rc.floor_r(s)
    rail_r = floor-s['ring_circulation']['handrail_height_m']
    out = []
    for p in opened(s, ring):
        ts = rc._arc(p['t0']+0.20/floor, p['t1']-0.20/floor)
        out += [(f"{p['object']}_Rail", *_tangent_box((q['forward_u_m']-RAIL_OFF_WALL_M-RAIL_RADIUS_M, q['forward_u_m']), (rail_r-RAIL_RADIUS_M, rail_r+RAIL_RADIUS_M), t))
                for t in zip(ts, ts[1:])]
    return out


def stage(s, ring):
    """The rig's record of every place: names for the map, and for an opened bay the leaves that move and the boxes of its closed front."""
    leaves = front_leaves(s) if 'ring_bays' in s else []
    out = []
    for p in places(s, ring):
        row = {k: p[k] for k in ('id', 'name', 'state')} | {'at_deg': p['at_deg'], 't_rad': [p['t0'], p['t1']]}
        if p['state'] == 'open':
            u = (leaves[0]['u'][0], leaves[-1]['u'][1])
            ts = rc._arc(p['t0'], p['t1'])
            boxes = [_tangent_box(u, (rc.section(s)['ceiling_r'], rc.floor_r(s)), t) for t in zip(ts, ts[1:])]
            row |= {'kind': p['kind'], 'map_name': p['map'], 'u_m': [corridor_wall_u(s), table(s)['forward_u_m']],
                    'front': {'leaves': [{'name': f['object'], 'parked_scale': f['parked_scale']} for f in front_parts(s, p)],
                              'boxes': [{'centre_m': list(rc.at_index(s, ring, c)), 'axes': [list(rc.at_index(s, ring, a, False)) for a in axes], 'half_m': list(half)}
                                        for c, axes, half in boxes]}}
        out.append(row)
    return out


# ---------- the finished rings' mass, beside the present allowance -------------------------------------------------------------------------

def finished_kg(s, place):
    """Shell and equipment of one bay when every piece of the program is done; nothing for the rooms that stand today."""
    if place['state'] == 'built':
        return 0.0
    q = table(s)
    return q['shell_kg_per_m']*place['length_m']+q['shell_ends_kg']+q['equipment_kg'][place['kind']]


def finished_mass(s):
    """Turning mass and imbalance of the finished rings. PROTOTYPE, beside the 330 t allowance: no budget, flight or mass total reads it."""
    q, r = table(s), (ceiling_r(s)+rc.floor_r(s))/2
    allowance = s['physics']['rotor_sizing']['mass_kg']
    corridors = rc.budget(s)['mass_kg']['total']
    rows = [p for j in (1, 2) for p in places(s, j) if p['state'] != 'built']
    counted = sum(q['equipment_kg'][p['kind']] for p in rows if p['name'] in q['already_turning'])
    bays = sum(finished_kg(s, p) for p in rows)
    rings = {}
    for j in (1, 2):
        mine = [p for p in rows if p['ring'] == j]
        y, z = (sum(finished_kg(s, p)*r*f(p['middle']) for p in mine) for f in (math.cos, math.sin))
        rings['AB'[j-1]] = dict(bays_kg=sum(finished_kg(s, p) for p in mine), imbalance_kg_m=math.hypot(y, z), direction_deg=math.degrees(math.atan2(z, y)) % 360)
    return dict(status='PROTOTYPE, beside the present allowance', allowance_kg=allowance, corridors_kg=corridors, bays_kg=bays, already_counted_kg=counted,
                turning_kg=allowance+corridors+bays-counted, rings=rings)


# ---------- fit screen ---------------------------------------------------------------------------------------------------------------------

def check(s):
    q, r, floor, failures = table(s), s['habitat_ring'], rc.floor_r(s), []

    def need(ok, message):
        if not ok:
            failures.append(message)

    web, liner = web_half_angle(s), q['liner_m']/floor
    node = math.radians(r['construction']['node_half_deg'])
    need(q['forward_u_m']+q['liner_m'] <= r['frame_axial_m']/2-r['construction']['inset_m']-q['fill_forward_of_bay_m']+1e-9, 'Less fill is left forward of a bay than it needs')
    need(q['clear_height_m'] >= s['interior']['min_headroom_m'], 'Headroom in a bay')
    need(ceiling_r(s)-q['liner_m'] > r['sector_inner_radius_m'], 'A bay reaches the inner hoop')
    need(housing(s)[1][0]-0.02 > r['sector_inner_radius_m'], 'The parked front reaches the inner hoop')
    need(all(leaf['u'][1] < housing(s)[0][1]-0.015 for leaf in front_leaves(s)), 'The parked leaves do not fit into their housing')
    longest_latch_N = 0.0
    for j in (1, 2):
        rows = places(s, j)
        need({p['at_deg'] for p in rows} == set(range(0, 360, int(PLACE_DEG))), f'Ring {j} does not name all 24 places')
        joints = [t for f in rc.fills(s, j) for t in f['joints']]
        for p in opened(s, j):
            t0, t1 = p['t0']-liner, p['t1']+liner
            need(all(t1 <= a-web+1e-9 or a+web <= t0+1e-9 for a in joints), f"{p['id']} cuts a web frame")
            need(all(t1 <= f['tn']-node+1e-9 or f['tn']+node <= t0+1e-9 for f in rc.fills(s, j)), f"{p['id']} cuts the block under a spoke")
            need(any(g['kind'] == 'corridor' and g['t0'] <= p['t0'] and p['t1'] <= g['t1'] for g in rc.segments(s, j)), f"{p['id']} reaches past a corridor door")
            longest_latch_N = max(longest_latch_N, latch_load_N(s, p['length_m']))
    need(longest_latch_N <= q['latch_rated_N'], f'A latch carries {longest_latch_N:.0f} N under thrust')
    return dict(open=[p['id'] for j in (1, 2) for p in opened(s, j)], clear_m3={p['id']: round(clear_m3(s, p), 2) for j in (1, 2) for p in opened(s, j)},
                latch_load_N=longest_latch_N, housing=housing(s), finished_mass=finished_mass(s)), failures


if __name__ == '__main__':
    from spec import load
    spec = load()[0]
    for ring in (1, 2):
        for row in places(spec, ring):
            print(f"{row['id']:9s}{row['name']:32s}{row['state']:8s}{row['length_m']:6.2f} m")
    facts, problems = check(spec)
    for key, value in facts.items():
        print(f'{key}: {value}')
    print('failures:', problems or 'none')
