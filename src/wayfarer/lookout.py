"""LOOK-001: the lookout ([lookout], PROTOTYPE), a bay that widens one ring corridor under a skylight through the ring's inner hoop, and its
fit screen.

Ring-local results. Bay coordinates (u, h, v): u along the ship axis, h up from the corridor floor toward the ring's axis, v along the ring
from the bay's middle. Standard library only.

    python3 src/wayfarer/lookout.py      # fit screen
"""
import math

import habitat_ring
import ring_circulation as rc
from helm_room import box, rod

SHUTTER_OVERLAP_M = 0.03
SHUTTER_RAIL_M = 0.03


def table(s):
    return s['lookout']


def here(s, ring, fill=None):
    q = s.get('lookout')
    return bool(q) and q['ring'] == ring and fill in (None, q['fill'])


def middle(s):
    return math.radians(table(s)['angle_deg'])


def span(s):
    """Ring-local angles of the bay's two ends."""
    half = table(s)['length_m']/2/rc.floor_r(s)
    return middle(s)-half, middle(s)+half


def ceiling_r(s):
    return s['habitat_ring']['sector_inner_radius_m']+table(s)['liner_m']


def height_m(s):
    return rc.floor_r(s)-ceiling_r(s)


def cavity(s):
    """Where the bay replaces the fill between two web frames: u from, u over the corridor from, u to, r0, r1, t0, t1."""
    q, tunnel = table(s), rc.section(s)['tunnel']
    t0, t1 = span(s)
    end = q['liner_m']/rc.floor_r(s)
    return tunnel[0], rc.section(s)['clear_u'][1]-q['liner_m'], q['forward_u_m']+q['liner_m'], s['habitat_ring']['sector_inner_radius_m'], tunnel[3], t0-end, t1+end


def clear_m3(s):
    """Clear volume the bay adds to its corridor: the widened floor strip up to the skylight, and nothing over the corridor's own ceiling."""
    t0, t1 = span(s)
    return (table(s)['forward_u_m']-rc.section(s)['clear_u'][1])*habitat_ring.annulus_area_factor(ceiling_r(s), rc.floor_r(s))*(t1-t0)


def point(s, u, h, v, base_t=None):
    t = middle(s) if base_t is None else base_t
    r = rc.floor_r(s)-h
    return u, r*math.cos(t)-v*math.sin(t), r*math.sin(t)+v*math.cos(t)


def opening(s):
    """The skylight's cut through the inner hoop in bay coordinates: u0, u1 and half its length along v."""
    q = table(s)
    f, (u0, u1) = q['window_frame_m'], q['window_u_m']
    return u0-f, u1+f, (q['panes']*q['pane_length_m']+(q['panes']+1)*f)/2


def hoop_box(s):
    """The cutter through the inner hoop: eight corners ordered along a right-handed (u, along the ring, up) frame."""
    u0, u1, half = opening(s)
    r, floor = s['habitat_ring'], rc.floor_r(s)
    inner, outer = floor-r['frame_inner_radius_m']+0.3, floor-r['sector_inner_radius_m']-0.1
    return [point(s, u, h, v) for u in (u0, u1) for v in (-half, half) for h in (outer, inner)]


def pane_stresses(s):
    """Uniform cabin pressure on a simply supported rectangular pane, each pressure pane carrying it alone (Roark, long edges governing)."""
    q = table(s)
    width = q['window_u_m'][1]-q['window_u_m'][0]
    a, b = max(width, q['pane_length_m']), min(width, q['pane_length_m'])
    pressure = s['habitat']['atmosphere']['cabin_pressure_kpa']*1000
    beta = 0.75/(1+1.61*(b/a)**3)
    return dict(ratio=a/b, beta=beta, stress_mpa=beta*pressure*(b/q['pressure_pane_m'])**2/1e6, allowable_mpa=q['glass_allowable_mpa'])


def glass_kg(s):
    q = table(s)
    area = q['panes']*q['pane_length_m']*(q['window_u_m'][1]-q['window_u_m'][0])
    return area*(2*q['pressure_pane_m']+q['debris_pane_m'])*q['glass_density_kg_m3']


def _slab(u, h, v):
    return box(((u[0]+u[1])/2, (h[0]+h[1])/2, (v[0]+v[1])/2), (u[1]-u[0], h[1]-h[0], v[1]-v[0]))


def _arc(u, r, t):
    return dict(shape='arc', u=u, r=r, t=t)


def _shell(s):
    q, sec = table(s), rc.section(s)
    d, (t0, t1), top, floor = q['liner_m'], span(s), ceiling_r(s), rc.floor_r(s)
    near, far, end = sec['clear_u'][1], q['forward_u_m'], d/floor
    u0, u1, half = opening(s)
    wall = [_arc((far, far+d), (top-d, floor+d), (t0-end, t1+end)), _arc((near-d, near), (top-d, sec['ceiling_r']+0.004), (t0-end, t1+end))]
    wall += [_arc((near, far), (top-d, floor+d), pair) for pair in ((t0-end, t0), (t1, t1+end))]
    h0, h1, reach = height_m(s), height_m(s)+d, q['length_m']/2+d
    ceiling = [_slab((near, u0), (h0, h1), (-reach, reach)), _slab((u1, far), (h0, h1), (-reach, reach))]
    ceiling += [_slab((u0, u1), (h0, h1), pair) for pair in ((-reach, -half), (half, reach))]
    return dict(wall=wall, ceiling=ceiling, floor=[_arc((near, far), (floor, floor+d), (t0, t1))])


def _window(s):
    q, r, floor = table(s), s['habitat_ring'], rc.floor_r(s)
    u0, u1, half = opening(s)
    f, inside, outside = q['window_frame_m'], height_m(s)-0.02, floor-r['frame_inner_radius_m']+0.05
    frame = [_slab(pair, (inside, outside), (-half, half)) for pair in ((u0, u0+f), (u1-f, u1))]
    pitch = q['pane_length_m']+f
    frame += [_slab((u0+f, u1-f), (inside, outside), (-half+k*pitch, -half+k*pitch+f)) for k in range(q['panes']+1)]
    glass = []
    for depth, thick in ((0.12, q['pressure_pane_m']), (0.24, q['pressure_pane_m']), (0.50, q['debris_pane_m'])):
        glass += [_slab((u0+f, u1-f), (inside+depth, inside+depth+thick), (-half+k*pitch+f, -half+(k+1)*pitch)) for k in range(q['panes'])]
    base = floor-r['frame_inner_radius_m']
    rails = [_slab((u, u+SHUTTER_RAIL_M), (base, base+q['shutter_m']+0.03), (-2*half-0.05, 2*half+0.05)) for u in (u0-SHUTTER_RAIL_M, u1)]
    leaves = [_slab((u0+0.01, u1-0.01), (base+0.055, base+0.055+q['shutter_m']), pair)
              for pair in ((-2*half-SHUTTER_OVERLAP_M, -half-SHUTTER_OVERLAP_M), (half+SHUTTER_OVERLAP_M, 2*half+SHUTTER_OVERLAP_M))]
    return dict(frame=frame, glass=glass, rails=rails, leaves=leaves)


def recliners(s):
    """Two recliners head outward, feet to the bay's middle: centre u, sign of the head's direction."""
    return [(table(s)['recliner_u_m'], side) for side in (-1, 1)]


def _turned(solids, u, side):
    """Solids drawn with the feet at 0 and the head toward +v, set at u and turned to the side's end of the bay."""
    out = []
    for q in solids:
        key = 'corners' if q['shape'] == 'box' else 'points'
        out.append(dict(q, **{key: [(u+side*c, h, side*v) for v, h, c in q[key]]}))
    return out


def _recliner():
    """Drawn as (along the body from the feet, up, across): a padded shell on a pedestal rail, the back raised for looking up."""
    cushion = [box((0.42, 0.40, 0), (0.56, 0.09, 0.56), -14.0), box((0.92, 0.38, 0), (0.50, 0.10, 0.56), 10.0),
               box((1.40, 0.62, 0), (0.70, 0.10, 0.56), -38.0), box((1.70, 0.90, 0), (0.24, 0.08, 0.32), -38.0)]
    shell = [box((0.42, 0.34, 0), (0.58, 0.03, 0.60), -14.0), box((0.92, 0.32, 0), (0.52, 0.03, 0.60), 10.0),
             box((1.44, 0.57, 0), (0.80, 0.03, 0.60), -38.0), box((0.95, 0.05, 0), (1.10, 0.06, 0.34)), box((0.95, 0.19, 0), (0.30, 0.24, 0.16))]
    arms = [box((1.06, 0.60, side*0.31), (0.44, 0.04, 0.07)) for side in (-1, 1)]
    posts = [rod((1.06, 0.33, side*0.29), (1.06, 0.58, side*0.31), radius=0.016) for side in (-1, 1)]
    belts = [box((0.98, 0.445, 0), (0.05, 0.012, 0.58), 10.0)]
    return dict(cushion=cushion, frame=shell+arms, rods=posts, belts=belts)


def parts(s):
    """{object name: finish, role, solids} of the bay in bay coordinates; 'arc' solids are ring-local."""
    q, sec, reach = table(s), rc.section(s), table(s)['length_m']/2
    shell, window, chair = _shell(s), _window(s), _recliner()
    far, near = q['forward_u_m'], sec['clear_u'][1]
    chairs = {k: [x for u, side in recliners(s) for x in _turned(v, u, side)] for k, v in chair.items()}
    ledge_u = q['recliner_u_m']+0.34
    ledge = [_slab((ledge_u, far), (0.06, q['ledge_height_m']), (-reach+0.02, reach-0.02))]
    top = [_slab((ledge_u-0.02, far), (q['ledge_height_m'], q['ledge_height_m']+0.03), (-reach+0.02, reach-0.02))]
    doors = [_slab((ledge_u-0.012, ledge_u), (0.10, q['ledge_height_m']-0.04), (-reach+0.03+k*(2*reach-0.06)/6+0.008, -reach+0.03+(k+1)*(2*reach-0.06)/6-0.008)) for k in range(6)]
    seams = [_slab((far-0.012, far), (q['ledge_height_m']+0.10, height_m(s)-0.06), (-reach+0.02+k*(2*reach-0.04)/5+0.006, -reach+0.02+(k+1)*(2*reach-0.04)/5-0.006)) for k in range(5)]
    trim = [_slab((near-0.03, near+0.03), (sec['floor_r']-sec['ceiling_r']-0.02, sec['floor_r']-sec['ceiling_r']+0.04), (-reach, reach))]
    trim += [_slab((near-0.012, near+0.03), (0.0, sec['floor_r']-sec['ceiling_r']), sorted((side*reach, side*(reach-0.05)))) for side in (-1, 1)]
    u0, u1, half = opening(s)
    low = height_m(s)-0.10
    grab = [rod((u, low, -half+0.1), (u, low, half-0.1), radius=0.0175) for u in (u0-0.02, u1+0.02)]
    grab += [rod((u, low, k*(half-0.15)), (u, height_m(s), k*(half-0.15)), radius=0.012) for u in (u0-0.02, u1+0.02) for k in (-1, 0, 1)]
    grab += [rod((far-0.07, q['ledge_height_m']+0.13, -reach+0.15), (far-0.07, q['ledge_height_m']+0.13, reach-0.15), radius=0.0175)]
    grab += [rod((far-0.07, q['ledge_height_m']+0.13, k*(reach-0.2)), (far, q['ledge_height_m']+0.13, k*(reach-0.2)), radius=0.012) for k in (-1, 0, 1)]
    lights = [_slab((ledge_u-0.016, ledge_u-0.004), (0.065, 0.085), (-reach+0.10, reach-0.10))]

    def part(finish, role, solids, kind='lookout_fixture'):
        return dict(finish=finish, role=role, solids=solids, kind=kind)

    return {'Lookout_Walls': part('wall', 'bay wall panels', shell['wall']),
            'Lookout_Wall_Panels': part('bezel', 'replaceable wall panels', seams),
            'Lookout_Ceiling': part('ceiling', 'bay ceiling round the skylight', shell['ceiling']),
            'Lookout_Deck': part('deck', 'bay deck, level with the corridor', shell['floor']),
            'Lookout_Edge': part('frame', 'frame where the bay opens the corridor wall', trim),
            'Lookout_Recliner_Cushions': part('cushion', 'two recliners', chairs['cushion']),
            'Lookout_Recliner_Shells': part('frame', 'recliner shells and pedestals', chairs['frame']),
            'Lookout_Recliner_Posts': part('frame', 'armrest posts', chairs['rods']),
            'Lookout_Recliner_Belts': part('safety', 'lap belts for spin changes', chairs['belts']),
            'Lookout_Ledge': part('locker', 'ledge with stowage', ledge),
            'Lookout_Ledge_Top': part('cover', 'ledge top', top),
            'Lookout_Ledge_Doors': part('bezel', 'stowage doors', doors),
            'Lookout_Grab_Rails': part('rail', 'grab rails round the skylight and over the ledge', grab),
            'Lookout_Light': part('light', 'low floor light, so the eyes stay used to the dark', lights),
            'Lookout_Window_Frame': part('window_frame', 'skylight frame, a collar through the inner hoop', window['frame'], 'lookout_window'),
            'Lookout_Window_Glass': part('glass', 'two pressure panes and an outer debris pane in each opening', window['glass'], 'lookout_window'),
            'Lookout_Shutter_Rails': part('window_frame', 'shutter rails', window['rails'], 'lookout_window'),
            'Lookout_Shutters': part('shutter', 'storm and debris shutters, parked open', window['leaves'], 'lookout_window')}


def obstacles(s):
    """Boxes a walker meets in the bay: (name, centre, axes, half sizes), ring-local."""
    t, q, out = middle(s), table(s), []
    axes = ((1.0, 0.0, 0.0), (0.0, -math.cos(t), -math.sin(t)), (0.0, -math.sin(t), math.cos(t)))
    ledge_u = q['recliner_u_m']+0.34
    for name, centre, half in ([(f'Lookout_Recliner_{k+1}', (u, 0.35, side*0.98), (0.33, 0.35, 0.88)) for k, (u, side) in enumerate(recliners(s))]
                               + [('Lookout_Ledge', ((ledge_u+q['forward_u_m'])/2, q['ledge_height_m']/2, 0.0),
                                   ((q['forward_u_m']-ledge_u)/2, q['ledge_height_m']/2, q['length_m']/2))]):
        out.append((name, point(s, *centre), axes, half))
    return out


def eye(s, seated=True):
    q = table(s)
    return (q['recliner_u_m'], 1.02, -1.62) if seated else (rc.section(s)['clear_u'][1]+0.15, 1.62, 0.0)


def view_to_ring_deg(s, viewer, target_u, target_r):
    """Lean from the vertical, in the (u, up) plane, at which a viewer sees a point across the ship at the ring's far side."""
    u, h, _ = viewer
    return math.degrees(math.atan2(target_u-u, rc.floor_r(s)-h+target_r))


def window_lean_deg(s, viewer):
    u, h, _ = viewer
    u0, u1 = table(s)['window_u_m']
    rise = rc.floor_r(s)-h-s['habitat_ring']['frame_inner_radius_m']
    return tuple(math.degrees(math.atan2(x-u, rise)) for x in (u0, u1))


def cameras(s):
    return [dict(name='CAM_LOOKOUT_EYE', at=eye(s, False), look=(0.45, 5.0, 0.25), lens=17.0)]


def check(s):
    q, r, failures = table(s), s['habitat_ring'], []

    def need(ok, message):
        if not ok:
            failures.append(message)

    t0, t1 = span(s)
    web = r['construction']['web_m']/2/rc.floor_r(s)
    joints = next(f for f in rc.fills(s, q['ring']) if f['fill'] == q['fill'])['joints']
    end = q['liner_m']/rc.floor_r(s)
    need(any(a+web < t0-end and t1+end < b-web for a, b in zip(joints, joints[1:])), 'The bay cuts a web frame')
    u0, u1, half = opening(s)
    shutter_half = 2*half+0.05
    need(any(a+web < middle(s)-shutter_half/r['frame_inner_radius_m'] and middle(s)+shutter_half/r['frame_inner_radius_m'] < b-web for a, b in zip(joints, joints[1:])),
         'The open shutters reach a web frame')
    need(all(abs(math.remainder(x['angle']-middle(s), math.tau)) > (shutter_half+0.3)/r['frame_inner_radius_m'] for x in habitat_ring.spokes(s) if x['ring'] == q['ring']),
         'The skylight stands under a spoke')
    need(q['forward_u_m']+q['liner_m'] <= r['frame_axial_m']/2-r['construction']['inset_m']-0.5, 'Less than 0.5 m of fill is left forward of the bay')
    need(half <= q['length_m']/2 and rc.section(s)['clear_u'][1]-1e-9 <= u0 and u1 <= q['forward_u_m'], 'The skylight leaves the bay')
    pane = pane_stresses(s)
    need(pane['stress_mpa'] <= pane['allowable_mpa'], f"Pressure pane at {pane['stress_mpa']:.1f} MPa")
    need(height_m(s) >= s['interior']['min_headroom_m'], 'Headroom in the bay')
    passage = q['recliner_u_m']-0.33-rc.section(s)['clear_u'][0]
    need(passage >= s['ring_circulation']['corridor_clear_width_m'], 'The recliners narrow the corridor')
    centres = habitat_ring.centers(s)
    other = (centres[2-q['ring']]-centres[q['ring']-1])
    lo, hi = window_lean_deg(s, eye(s))
    lean = view_to_ring_deg(s, eye(s), other, r['frame_inner_radius_m'])
    need(lo < 0 < hi and lo < lean < hi, f'From a recliner the far side of a ring is outside the skylight ({lo:.1f} to {hi:.1f} deg, ring at {lean:.1f} deg)')
    return dict(clear_m3=clear_m3(s), height_m=height_m(s), opening_m=(u1-u0, 2*half), pane=pane, glass_kg=glass_kg(s), passage_m=passage,
                window_lean_deg=(lo, hi), far_ring_lean_deg=lean), failures


if __name__ == '__main__':
    from spec import load
    facts, problems = check(load()[0])
    for name, value in facts.items():
        print(f'{name}: {value}')
    print('failures:', problems or 'none')
