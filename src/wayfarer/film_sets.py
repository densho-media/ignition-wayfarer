"""Film sets (issue 60; [look.film_sets], presentation only): the finished spaces of the ship with their saved cameras and light moods,
resolved from the ship's own frames for the walk's Set view (set_view.gd) and the Sets page.

    python3 src/wayfarer/film_sets.py      # the resolved cameras and any that stand outside their space
"""
import math
import crew_transfer
import habitat_interior
import habitat_ring
import helm_room
import hero_cameras
import lookout
import ring_circulation
import station

RING = 1
RING_FRAMES = ('sector', 'corridor', 'lookout')


def cfg(s):
    return s['look']['film_sets']


def _sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def _unit(a):
    n = math.hypot(*a)
    return tuple(x/n for x in a)


def _sector_angle(s, q):
    return habitat_ring.sector_angles(s)[q['sector']-1]


def _ring_point(s, q, p):
    if q['frame'] == 'sector':
        return ring_circulation.sector_to_ring(s, _sector_angle(s, q), p)
    if q['frame'] == 'lookout':
        return lookout.point(s, *p)
    u, height, along = p
    r = ring_circulation.floor_r(s)
    fill = next(f for f in ring_circulation.fills(s, RING) if f['from_sector'] == q['sector'])
    return ring_circulation.radial(u, r-height, fill['t0']+along/r)


def vehicle_point(s, q, p):
    if q['frame'] == 'ship':
        anchor, *offset = p
        return crew_transfer.add(hero_cameras.anchors(s)[anchor], offset)
    if q['frame'] == 'helm':
        return helm_room.world(s, *p)
    if q['frame'] == 'station':
        along, angle_deg, r = p
        return station.world(s, station.stations(s)['node'][0]+along, r, math.radians(angle_deg))
    return ring_circulation.at_index(s, RING, _ring_point(s, q, p))


def camera_up(s, q, at, look):
    """Toward the spin axis; along the ship when the camera looks along the spoke."""
    if q['frame'] in ('ship', 'helm'):
        return (0.0, 0.0, 1.0)
    if q['frame'] == 'station':
        return _unit(_sub(vehicle_point(s, q, [0.0, 15.0, 0.0]), vehicle_point(s, q, [0.0, 15.0, 1.0])))
    centre_x = ring_circulation.rotor(s, RING)['x']
    inward = _unit(_sub((at[0], 0.0, 0.0), at))
    along_spoke = abs(sum(a*b for a, b in zip(inward, _unit(_sub(look, at))))) > 0.95
    return (1.0, 0.0, 0.0) if along_spoke or math.hypot(at[1], at[2]) < 3.0 and abs(at[0]-centre_x) > 3.0 else inward


def vertical_fov_deg(s, lens_mm):
    c = cfg(s)
    width, height = c['aspect']
    return math.degrees(2*math.atan(c['sensor_mm']/2/lens_mm*height/width))


def size_m(s, q):
    if q['frame'] == 'sector' and q['id'] != 'tube':
        room = habitat_interior.section(s)
        return dict(length=round(room['deck_width_m'], 1), width=round(room['length_m'], 1), height=round(room['headroom_m'], 1))
    if q['frame'] == 'corridor':
        c = s['ring_circulation']
        return dict(length=round(ring_circulation.corridor_length_m(s)/3, 1), width=c['corridor_clear_width_m'], height=c['corridor_clear_height_m'])
    if q['frame'] == 'helm':
        room = helm_room.table(s)
        return dict(length=round(room['clear_length_m'], 1), width=round(2*room['half_width_m'], 1), height=round(room['ceiling_u_m']-room['well_u_m'], 1))
    if q['frame'] == 'lookout':
        return dict(length=round(lookout.table(s)['length_m'], 1), width=round(lookout.table(s)['forward_u_m']-ring_circulation.section(s)['clear_u'][0], 1),
                    height=round(lookout.height_m(s), 1))
    if q['id'] == 'tube':
        inner, outer = (math.hypot(*p[1:]) for p in (crew_transfer.tube_path(s, RING, _sector_angle(s, q))[i] for i in (0, -1)))
        return dict(length=round(outer-inner, 1), width=round(2*crew_transfer.tube_radii(s, RING)[1], 1))
    if q['frame'] == 'station':
        near, far = station.stations(s)['node']
        return dict(length=round(far-near, 1), width=round(2*station.stations(s)['node_r'], 1))
    return {}


def resolved(s):
    """Every set with its cameras in the vehicle frame (metres), vertical field of view and near cut."""
    out = []
    for q in cfg(s)['sets']:
        cameras = []
        for c in q['cameras']:
            at, look = vehicle_point(s, q, c['at']), vehicle_point(s, q, c['look'])
            cameras.append(dict(id=c['id'], name=c['name'], at=at, look=look, up=camera_up(s, q, at, look),
                                fov_deg=vertical_fov_deg(s, c['lens_mm']), lens_mm=c['lens_mm'], cut_m=c.get('cut_m', 0.05),
                                range_m=[c.get('cut_m', 0.05), 1.6*math.dist(at, look)]))
        out.append(dict(id=q['id'], name=q['name'], state=q['state'], frame=q['frame'], ring=RING if q['frame'] in RING_FRAMES else None, size_m=size_m(s, q),
                        cameras=cameras))
    return out


def runtime(s):
    """The manifest's `sets` record: runtime axes (x, z, -y)."""
    axes = lambda p: [round(p[0], 4), round(p[2], 4), round(-p[1], 4)]
    sets = resolved(s)
    for q in sets:
        for c in q['cameras']:
            c.update(at=axes(c['at']), look=axes(c['look']), up=axes(c['up']), fov_deg=round(c['fov_deg'], 3), range_m=[round(v, 3) for v in c['range_m']])
    return dict(status=cfg(s)['status'], moods=cfg(s)['moods'], sets=sets)


if __name__ == '__main__':
    import spec
    s = spec.load()[0]
    for q in resolved(s):
        print(q['name'], q['size_m'])
        for c in q['cameras']:
            print('  ', c['name'], [round(v, 2) for v in c['at']], '->', [round(v, 2) for v in c['look']], 'up', [round(v, 2) for v in c['up']], f"{c['fov_deg']:.1f} deg")
