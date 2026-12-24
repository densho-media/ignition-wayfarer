"""HELM-001: the helm room ([helm_room], PROTOTYPE), a walk-in control room straddling the spine in the forward collar, and its fit screen.

Room coordinates (a, u, t): a forward from the clear aft face along +X, u outward from the ship axis along the room's up direction, t to
starboard. With aft down the aft wall is the floor. Vehicle frame results; standard library only.

    python3 src/wayfarer/helm_room.py      # fit screen
"""
import math

import crew_transfer
import hull_geometry
import layout

SCREEN_DEPTH_M = 0.004
TUCKED_BODY_M = 1.0
EYE_OVER_TUCKED_CENTRE_M = 0.20
GRAPHIC_LIFT_M = 0.003


def table(s):
    return s['helm_room']


def axes(s):
    phi = math.radians(table(s)['angle_deg'])
    return (1.0, 0.0, 0.0), (0.0, math.cos(phi), math.sin(phi)), (0.0, -math.sin(phi), math.cos(phi))


def aft_face_x(s):
    return layout.at(s, table(s)['floor_x'])+s['human_entry']['chamber_wall_m']


def world(s, a, u, t):
    _, up, right = axes(s)
    return (aft_face_x(s)+a, u*up[1]+t*right[1], u*up[2]+t*right[2])


def direction(s, a, u, t):
    _, up, right = axes(s)
    return (a, u*up[1]+t*right[1], u*up[2]+t*right[2])


def section(s, grow=0.0):
    """The room's cross-section (u, t), counter-clockwise from the port well's floor: a raised deck over the spine between two wells."""
    q = table(s)
    half, deck_half = q['half_width_m']+grow, q['deck_half_width_m']-grow
    well, deck, ceiling = q['well_u_m']-grow, q['deck_u_m']-grow, q['ceiling_u_m']+grow
    return [(well, -half), (well, -deck_half), (deck, -deck_half), (deck, deck_half), (well, deck_half), (well, half), (ceiling, half), (ceiling, -half)]


def section_area_m2(s):
    q = table(s)
    return 2*q['half_width_m']*(q['ceiling_u_m']-q['well_u_m'])-2*q['deck_half_width_m']*(q['deck_u_m']-q['well_u_m'])


def clear_m3(s):
    return section_area_m2(s)*table(s)['clear_length_m']


def shell(s):
    """The pressure shell's outer and inner outlines as (a, u, t) rings: [outer aft, outer forward, inner aft, inner forward]."""
    wall = s['human_entry']['chamber_wall_m']
    length = table(s)['clear_length_m']
    return [[(a, u, t) for u, t in section(s, grow)] for a, grow in ((-wall, wall), (length+wall, wall), (0.0, 0.0), (length, 0.0))]


def port(s):
    """The radial port off the trunk up through the raised deck: station x, clear and outer radius, its ends."""
    q, c = table(s), s['crew_transfer']
    clear = q['port_clear_m']/2
    x = aft_face_x(s)+q['port_x_m']
    phi = math.radians(q['angle_deg'])
    return dict(x=x, clear=clear, outer=clear+c['passage_wall_m'], a=crew_transfer.radial(x, c['trunk_clear_radius_m'], phi),
                b=crew_transfer.radial(x, q['deck_u_m'], phi))


def leaf(s):
    """The round hatch leaf on the room side of the deck, hinged across the room at its aft edge and swung 90 deg up against the aft wall."""
    q, h = table(s), s['human_entry']
    radius, thickness = q['port_clear_m']/2+h['hatch_leaf_overlap_m'], h['hatch_leaf_thickness_m']
    hinge_a = q['port_x_m']-radius
    return dict(radius=radius, thickness=thickness, hinge=(hinge_a, q['deck_u_m'], 0.0), centre=(q['port_x_m'], q['deck_u_m']+thickness/2, 0.0),
                open_deg=90.0, open_centre=(hinge_a-thickness/2, q['deck_u_m']+radius, 0.0))


def level_u(s, seat):
    return table(s)[f"{seat['level']}_u_m"]


def eye(s, seat):
    q = table(s)
    return (seat['x_m']+q['seat_hip_x_m']-0.25, level_u(s, seat)+q['eye_height_m'], seat['t_m'])


def _rotated(a, u, deg):
    c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return a*c+u*n, u*c-a*n


def box(centre, size, lean_deg=0.0):
    """Eight corners of a box (sizes along a, u, t) leaned about t: positive lean tips its top forward."""
    (a, u, t), (da, du, dt) = centre, size
    out = []
    for i in (-1, 1):
        for j in (-1, 1):
            for k in (-1, 1):
                x, y = _rotated(i*da/2, j*du/2, lean_deg)
                out.append((a+x, u+y, t+k*dt/2))
    return dict(shape='box', corners=out)


def prism(profile, t0, t1):
    return dict(shape='prism', profile=profile, t=(t0, t1))


def rod(*points, radius):
    return dict(shape='rod', points=points, radius=radius)


def screens(s):
    """Every screen as a plane: id, station, centre, right and up directions, normal toward the crew (room coordinates), width and height."""
    q, out = table(s), []

    def plane(name, station, kind, centre, right, up, width, height):
        normal = tuple(right[i]*up[j]-right[j]*up[i] for i, j in ((1, 2), (2, 0), (0, 1)))
        out.append(dict(id=name, station=station, kind=kind, centre=centre, right=right, up=up, normal=normal, width=width, height=height))

    length = q['clear_length_m']
    u0, u1 = q['forward_screen_u_m']
    half = q['forward_screen_width_m']/2
    plane('VIEW_AHEAD', 'HELM', 'view', (length-0.07, (u0+u1)/2, 0.0), (0, 0, 1), (0, 1, 0), 2*half, u1-u0)
    u0, u1 = q['wing_screen_u_m']
    turn, width = math.radians(q['wing_screen_turn_deg']), q['wing_screen_width_m']
    for side, name, station in ((-1, 'VIEW_PORT', 'ENGINES'), (1, 'VIEW_STARBOARD', 'NAVIGATION')):
        start = half+0.05
        centre = (length-0.07-width/2*math.sin(turn), (u0+u1)/2, side*(start+width/2*math.cos(turn)))
        plane(name, station, 'view', centre, (-side*math.sin(turn), 0, math.cos(turn)), (0, 1, 0), width, u1-u0)
    (xa, xf), (ua, uf) = q['console_x_m'], q['console_height_m']
    top = xf-0.10
    slope = math.atan2(uf-ua-0.04, top-xa)
    up = (math.cos(slope), math.sin(slope), 0)
    for seat in q['seats']:
        base = level_u(s, seat)+(ua+0.04+uf)/2
        for part, dt, width in (('MAIN', 0.0, 0.62), ('LEFT', -0.50, 0.32), ('RIGHT', 0.50, 0.32)):
            plane(f"{seat['id']}_{part}", seat['id'], 'console', (seat['x_m']+(xa+top)/2, base, seat['t_m']+dt), (0, 0, 1), up, width, 0.34)
    width, height = q['side_screen_m']
    for side, name, station in ((-1, 'SHIP_STATUS', 'ENGINES'), (1, 'ROUTE', 'NAVIGATION')):
        plane(name, station, 'status', (1.45, q['well_u_m']+1.55, side*(q['half_width_m']-0.05)), (-side, 0, 0), (0, 1, 0), width, height)
    return out


def screen_slab(screen, grow, depth, back):
    """The eight corners of a slab on a screen's plane, `back` behind it."""
    c, r, u, n = (screen[k] for k in ('centre', 'right', 'up', 'normal'))
    corners = []
    for d in (-back-depth, -back):
        for i in (-1, 1):
            for j in (-1, 1):
                corners.append(tuple(c[k]+r[k]*i*(screen['width']/2+grow)+u[k]*j*(screen['height']/2+grow)+n[k]*d for k in range(3)))
    return dict(shape='box', corners=corners)


def screen_mark(screen, p, q, width, height):
    """A bright mark on a screen: centre (p, q) and size as fractions of the screen's half width and half height."""
    c, r, u, n = (screen[k] for k in ('centre', 'right', 'up', 'normal'))
    w, h = screen['width']/2, screen['height']/2
    corners = []
    for d in (0.0, GRAPHIC_LIFT_M):
        for i in (-1, 1):
            for j in (-1, 1):
                corners.append(tuple(c[k]+r[k]*w*(p+i*width/2)+u[k]*h*(q+j*height/2)+n[k]*d for k in range(3)))
    return dict(shape='box', corners=corners)


def _ring_marks(screen, p, q, radius, n=24, dots=0.06):
    aspect = screen['height']/screen['width']
    return [screen_mark(screen, p+radius*aspect*math.cos(math.tau*k/n), q+radius*math.sin(math.tau*k/n), dots*aspect, dots) for k in range(n)]


def graphics(s):
    """Illustrative standing pictures on the screens (no ship values): {finish: solids}. The walk lays its live pictures over them."""
    cool, warm, green = [], [], []
    for sc in screens(s):
        if sc['kind'] == 'view':
            cool += [screen_mark(sc, 0.0, v, 0.10 if v else 0.30, 0.008) for v in (-0.6, -0.3, 0.0, 0.3, 0.6)]
            cool += [screen_mark(sc, side*0.93, 0.0, 0.006, 1.5) for side in (-1, 1)]
            cool += [screen_mark(sc, side*0.90, v/5, 0.03, 0.01) for side in (-1, 1) for v in range(-3, 4)]
            if sc['id'] == 'VIEW_AHEAD':
                warm += _ring_marks(sc, 0.0, 0.0, 0.42, 36, 0.02)
        elif sc['id'].endswith('_MAIN'):
            green += _ring_marks(sc, -0.45, 0.05, 0.62, 30, 0.05)
            cool += [screen_mark(sc, 0.50, 0.62-0.24*k, 0.72-0.11*((k*3) % 5), 0.07) for k in range(6)]
        elif sc['kind'] == 'console':
            cool += [screen_mark(sc, -0.62+0.25*k, -0.55+0.09*(1+(k*5) % 7), 0.14, 0.18*(1+(k*5) % 7)) for k in range(6)]
            warm += [screen_mark(sc, 0.0, 0.82, 1.6, 0.03)]
        else:
            cool += [screen_mark(sc, -0.30, 0.70-0.20*k, 0.95-0.16*((k*2) % 5), 0.05) for k in range(8)]
            green += [screen_mark(sc, 0.62, 0.70-0.20*k, 0.10, 0.09) for k in range(8)]
    return dict(data=cool, data_warm=warm, data_green=green)


def _seat(s, seat):
    q, base, t = table(s), level_u(s, seat), seat['t_m']
    lean = -q['seat_recline_deg']
    hip, pan = seat['x_m']+q['seat_hip_x_m'], base+q['seat_pan_height_m']
    cushion = [box((hip, pan, t), (0.50, 0.10, 0.50), -8.0), box((hip-0.33, pan+0.42, t), (0.11, 0.78, 0.50), lean),
               box((hip-0.42, pan+0.87, t), (0.09, 0.20, 0.28), lean), box((hip+0.37, pan-0.11, t), (0.36, 0.07, 0.44), 38.0)]
    cushion += [box((hip-0.27, pan+0.38, t+side*0.265), (0.18, 0.60, 0.05), lean) for side in (-1, 1)]
    frame = [box((hip-0.38, pan+0.42, t), (0.03, 0.86, 0.42), lean), box((hip, pan-0.07, t), (0.46, 0.04, 0.42), -8.0)]
    frame += [box((hip-0.05, base+0.03, t+side*0.20), (1.20, 0.06, 0.06)) for side in (-1, 1)]
    frame += [box((hip-0.08, pan+0.25, t+side*0.34), (0.44, 0.05, 0.08)) for side in (-1, 1)]
    legs = [rod((hip+0.15, base+0.05, t+side*0.20), (hip+0.10, pan-0.08, t+side*0.18), radius=0.022) for side in (-1, 1)]
    legs += [rod((hip-0.60, base+0.05, t+side*0.20), (hip-0.42, pan+0.42, t+side*0.18), radius=0.022) for side in (-1, 1)]
    legs += [rod((hip-0.60, base+0.05, t+side*0.20), (hip-0.15, pan-0.08, t+side*0.18), radius=0.018) for side in (-1, 1)]
    belts = [box((hip-0.262, pan+0.44, t+side*0.10), (0.008, 0.62, 0.045), lean) for side in (-1, 1)]
    belts += [box((hip-0.02, pan+0.062, t), (0.05, 0.012, 0.46), -8.0)]
    grips = [rod((hip+0.12, pan+0.27, t+side*0.34), (hip+0.14, pan+0.40, t+side*0.34), radius=0.018) for side in (-1, 1)]
    return dict(cushion=cushion, frame=frame, rods=legs, belts=belts, grips=grips)


def _console(s, seat):
    q, base, t = table(s), level_u(s, seat), seat['t_m']
    (xa, xf), (ua, uf) = q['console_x_m'], q['console_height_m']
    dx, half = seat['x_m'], q['console_half_width_m']
    profile = [(xa+0.12, 0.06), (xa+0.12, ua-0.12), (xa, ua), (xa, ua+0.04), (xf-0.10, uf), (xf, uf), (xf, 0.06)]
    body = [prism([(a+dx, u+base) for a, u in profile], t-half, t+half)]
    covers = [box((xa+0.112+dx, base+0.27, t+k*half*2/3), (0.012, 0.36, half*2/3-0.02)) for k in (-1, 0, 1)]
    keys = [box((xa+0.018+dx, base+ua+0.046, t-0.56+0.08*k), (0.022, 0.014, 0.05)) for k in range(15)]
    rail = [rod((xa-0.05+dx, base+ua+0.01, t-half+0.05), (xa-0.05+dx, base+ua+0.01, t+half-0.05), radius=0.014)]
    rail += [rod((xa-0.05+dx, base+ua+0.01, t+k*(half-0.05)), (xa+0.03+dx, base+ua+0.01, t+k*(half-0.05)), radius=0.010) for k in (-1, 1)]
    return dict(body=body, covers=covers, keys=keys, rail=rail)


def _tiles(a, b, n, seam):
    pitch = (b-a)/n
    return [(a+pitch*k+seam/2, a+pitch*(k+1)-seam/2) for k in range(n)]


def _lining(s):
    """Replaceable wall panels on the room's faces, leaving the port, the racks and the lockers' footprint."""
    q = table(s)
    seam, d, length = q['panel_seam_m'], q['panel_thickness_m'], q['clear_length_m']
    half, deck_half, deck, well, ceiling = q['half_width_m'], q['deck_half_width_m'], q['deck_u_m'], q['well_u_m'], q['ceiling_u_m']
    span = lambda a, b: ((a+b)/2, b-a)
    floor, upper = [], []
    for a in _tiles(0.0, length, 5, seam):
        (ac, al) = span(*a)
        for t in _tiles(-half, half, 6, seam):
            tc, tl = span(*t)
            upper.append(box((ac, ceiling-d/2, tc), (al, d, tl)))
        for side in (-1, 1):
            for t in _tiles(deck_half, half, 2, seam):
                tc, tl = span(*t)
                floor.append(box((ac, well+d/2, side*tc), (al, d, tl)))
            uc, ul = span(well+d+seam, deck-seam/2)
            upper.append(box((ac, uc, side*(deck_half+d/2)), (al, ul, d)))
            uc, ul = span(well+d+seam, ceiling-d-seam)
            upper.append(box((ac, uc, side*(half-d/2)), (al, ul, d)))
    clear_of_hatch = q['port_x_m']+leaf(s)['radius']+0.03
    for a in _tiles(clear_of_hatch, length, 3, seam):
        ac, al = span(*a)
        for t in _tiles(-deck_half, deck_half, 3, seam):
            tc, tl = span(*t)
            floor.append(box((ac, deck+d/2, tc), (al, d, tl)))
    beside = leaf(s)['radius']+0.03
    for side in (-1, 1):
        tc, tl = span(beside, deck_half-seam/2)
        floor.append(box((clear_of_hatch/2-seam/4, deck+d/2, side*tc), (clear_of_hatch-seam, d, tl)))
    for t in _tiles(-half, half, 6, seam):
        tc, tl = span(*t)
        low = deck if abs(tc) < deck_half else well
        uc, ul = span(low+d+seam, ceiling-d-seam)
        upper.append(box((length-d/2, uc, tc), (d, ul, tl)))
        if abs(tc) > beside:
            upper.append(box((d/2, uc, tc), (d, ul, tl)))
    return dict(floor=floor, upper=upper)


def _racks(s):
    """Equipment racks on the aft wall of both wells (standing on the floor with aft down) and lockers under the side screens."""
    q = table(s)
    depth, well = q['rack_depth_m'], q['well_u_m']
    bodies, faces, lamps, handles, lockers = [], [], [], [], []
    for side in (-1, 1):
        for t0, t1 in _tiles(q['deck_half_width_m']+0.10, q['half_width_m']-0.04, 2, 0.02):
            tc, width = side*(t0+t1)/2, t1-t0
            bodies.append(box((depth/2+0.015, well+1.12, tc), (depth-0.03, 2.10, width)))
            for k in range(5):
                u = well+0.29+0.41*k
                faces.append(box((depth+0.005, u, tc), (0.02, 0.385, width-0.03)))
                handles.append(rod((depth+0.015, u-0.10, tc-width*0.36), (depth+0.045, u-0.10, tc-width*0.36), (depth+0.045, u+0.10, tc-width*0.36),
                                   (depth+0.015, u+0.10, tc-width*0.36), radius=0.007))
                lamps += [box((depth+0.017, u+0.13, tc+width*(0.12+0.09*j)), (0.006, 0.014, 0.030)) for j in range(4)]
        d = q['locker_depth_m']
        for a0, a1 in _tiles(0.55, 2.45, 3, 0.015):
            for u0, u1 in ((well+0.05, well+0.56), (well+0.575, well+1.10)):
                lockers.append(box(((a0+a1)/2, (u0+u1)/2, side*(q['half_width_m']-d/2-0.012)), (a1-a0, u1-u0, d)))
                handles.append(rod(((a0+a1)/2-0.08, u1-0.07, side*(q['half_width_m']-d-0.012)), ((a0+a1)/2-0.08, u1-0.07, side*(q['half_width_m']-d-0.045)),
                                   ((a0+a1)/2+0.08, u1-0.07, side*(q['half_width_m']-d-0.045)), ((a0+a1)/2+0.08, u1-0.07, side*(q['half_width_m']-d-0.012)), radius=0.007))
    return dict(bodies=bodies, faces=faces, lamps=lamps, handles=handles, lockers=lockers)


def _overhead(s):
    """The switch panel above the helm seat."""
    q = table(s)
    ceiling, hip = q['ceiling_u_m'], q['seat_hip_x_m']
    panel = [box((hip+0.30, ceiling-0.055, 0.0), (0.75, 0.085, 1.10), -4.0)]
    switches = [box((hip+0.02+0.075*i, ceiling-0.104+0.0052*(i-3.7), -0.47+0.072*j), (0.022, 0.022, 0.026)) for i in range(8) for j in range(14) if (i*5+j*3) % 7]
    return dict(panel=panel, switches=switches)


def _rails(s):
    """Handrails: along the ceiling over both edges of the raised deck, and a guard rail with posts on each edge beside the helm seat."""
    q = table(s)
    ceiling, deck, edge = q['ceiling_u_m'], q['deck_u_m'], q['deck_half_width_m']-0.05
    out = []
    for side in (-1, 1):
        out.append(rod((0.30, ceiling-0.08, side*0.80), (3.20, ceiling-0.08, side*0.80), radius=0.0175))
        out += [rod((a, ceiling-0.08, side*0.80), (a, ceiling-0.005, side*0.80), radius=0.012) for a in (0.35, 1.30, 2.25, 3.15)]
        out.append(rod((1.20, deck+0.02, side*edge), (1.20, deck+0.42, side*edge), (2.45, deck+0.42, side*edge), (2.45, deck+0.02, side*edge), radius=0.0175))
        out.append(rod((1.82, deck+0.02, side*edge), (1.82, deck+0.42, side*edge), radius=0.014))
        out.append(rod((0.75, q['well_u_m']+1.25, side*(q['half_width_m']-0.08)), (2.35, q['well_u_m']+1.25, side*(q['half_width_m']-0.08)), radius=0.0175))
        out += [rod((a, q['well_u_m']+1.25, side*(q['half_width_m']-0.08)), (a, q['well_u_m']+1.25, side*(q['half_width_m']-0.005)), radius=0.012) for a in (0.8, 2.3)]
    return out


def _lights(s):
    q = table(s)
    ceiling, half = q['ceiling_u_m'], q['half_width_m']
    out = {}
    for side, name in ((-1, 'Port'), (1, 'Starboard')):
        out[f'Ceiling_{name}'] = [box((1.45, ceiling-0.022, side*1.75), (1.90, 0.02, 0.07))]
        out[f'Edge_{name}'] = [box((1.70, q['deck_u_m']-0.06, side*(q['deck_half_width_m']+0.022)), (2.60, 0.02, 0.018))]
    out['Hatch'] = [box((0.60, ceiling-0.022, 0.0), (0.07, 0.02, 0.80))]
    return out


def parts(s):
    """Every fitting of the room as {object name: {finish, role, solids}}, solids in room coordinates."""
    out = {}

    def add(name, finish, role, solids):
        out[f'Helm_{name}'] = dict(finish=finish, role=role, solids=solids)

    lining, racks, overhead = _lining(s), _racks(s), _overhead(s)
    add('Deck_Panels', 'deck', 'deck panels', lining['floor'])
    add('Wall_Panels', 'wall', 'replaceable wall and ceiling panels', lining['upper'])
    seats, consoles = [_seat(s, q) for q in table(s)['seats']], [_console(s, q) for q in table(s)['seats']]
    gather = lambda groups, key: [q for g in groups for q in g[key]]
    add('Seat_Cushions', 'cushion', 'three acceleration couches facing forward', gather(seats, 'cushion'))
    add('Seat_Frames', 'frame', 'couch frames on floor rails', gather(seats, 'frame')+gather(seats, 'rods'))
    add('Seat_Belts', 'safety', 'couch harnesses', gather(seats, 'belts'))
    add('Hand_Controllers', 'frame', 'hand controllers', gather(seats, 'grips'))
    add('Consoles', 'console', 'control consoles', gather(consoles, 'body')+overhead['panel'])
    add('Console_Covers', 'cover', 'console service covers', gather(consoles, 'covers'))
    add('Console_Keys', 'bezel', 'keys and overhead switches', gather(consoles, 'keys')+overhead['switches'])
    add('Console_Rails', 'rail', 'console grab rails', gather(consoles, 'rail'))
    add('Equipment_Racks', 'frame', 'equipment racks', racks['bodies'])
    add('Equipment_Faces', 'cover', 'rack drawer faces', racks['faces'])
    add('Equipment_Lamps', 'data_green', 'rack status lamps', racks['lamps'])
    add('Lockers', 'locker', 'lockers', racks['lockers'])
    add('Locker_Handles', 'bezel', 'drawer and locker handles', racks['handles'])
    add('Handrails', 'rail', 'handrails', _rails(s))
    add('Screen_Frames', 'frame', 'screen frames', [screen_slab(q, 0.03 if q['kind'] != 'console' else 0.012, 0.03 if q['kind'] != 'console' else 0.008, SCREEN_DEPTH_M+0.001) for q in screens(s)])
    add('Screens', 'screen', 'screens', [screen_slab(q, 0.0, SCREEN_DEPTH_M, 0.0) for q in screens(s)])
    for finish, marks in graphics(s).items():
        add(f'Screen_{finish.title()}', finish, 'illustrative screen picture (no ship values)', marks)
    for name, solids in _lights(s).items():
        add(f'Light_{name}', 'light', 'light strip', solids)
    return out


def placards(s):
    """Station names on the consoles and the room's name over the hatch (route_fitout elements)."""
    import route_fitout
    q = table(s)
    _, up, right = axes(s)
    out = []
    for seat in q['seats']:
        out.append(route_fitout.element(f"Helm_Fit_Placard_{seat['id'].title()}", 'GREAT_UNION', 'station name', 'ARTISTIC', 'placard', 'wbox', signage=True,
                                        centre=world(s, seat['x_m']+q['console_x_m'][0]+0.112, level_u(s, seat)+0.47, seat['t_m']),
                                        axes=(right, up, (-1.0, 0.0, 0.0)), size=(0.34, 0.06, 0.012), text=seat['label']))
    port_side = tuple(-v for v in right)
    out.append(route_fitout.element('Helm_Fit_Placard_Room', 'GREAT_UNION', 'room name', 'ARTISTIC', 'placard', 'wbox', signage=True,
                                    centre=world(s, 0.02, q['ceiling_u_m']-0.28, 0.0), axes=(port_side, up, (1.0, 0.0, 0.0)), size=(0.52, 0.16, 0.012), text='HELM'))
    return out


def figure(s):
    """A generic figure seated at the helm (non-canon scale guide): capsules (name, points, radius) in the vehicle frame."""
    q = table(s)
    seat = q['seats'][0]
    hip, pan, t = seat['x_m']+q['seat_hip_x_m'], level_u(s, seat)+q['seat_pan_height_m'], seat['t_m']
    at = lambda a, u, dt: world(s, a, u, t+dt)
    rods = [('Human_Helm_Torso', [at(hip-0.08, pan+0.18, 0), at(hip-0.18, pan+0.52, 0)], 0.13),
            ('Human_Helm_Head', [at(hip-0.24, pan+0.78, 0), at(hip-0.25, pan+0.86, 0)], 0.11)]
    for side in (-1, 1):
        rods += [(f'Human_Helm_Thigh_{side}', [at(hip-0.05, pan+0.14, side*0.11), at(hip+0.38, pan+0.17, side*0.13)], 0.07),
                 (f'Human_Helm_Shin_{side}', [at(hip+0.38, pan+0.17, side*0.13), at(hip+0.62, pan-0.22, side*0.13)], 0.055),
                 (f'Human_Helm_Arm_{side}', [at(hip-0.18, pan+0.52, side*0.20), at(hip-0.10, pan+0.32, side*0.33), at(hip+0.12, pan+0.35, side*0.34)], 0.045)]
    return rods


def cameras(s):
    seat = table(s)['seats'][0]
    a, u, t = eye(s, seat)
    lens = s['human_entry']['mannequin']['camera_lens_mm']
    return [dict(name='CAM_HELM_EYE', at=world(s, a+0.15, u, t), look=direction(s, 1.0, -0.12, 0.0), up=direction(s, 0, 1, 0), lens=lens, clip_start=0.05,
                 role='eye of the crew member at the helm, looking at the forward screens')]


def way_in(s):
    """The tucked body's way from the trunk to the helm seat: {phase, p centre, up head direction, s_m along the line} in the vehicle frame."""
    q = table(s)
    seat = q['seats'][0]
    port_a, deck = q['port_x_m'], q['deck_u_m']
    a, u, t = eye(s, seat)
    side, front = q['console_half_width_m'], seat['x_m']+q['console_x_m'][0]-0.40
    aft, up, tilted = (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (-math.sqrt(.5), math.sqrt(.5), 0.0)
    poses = [('trunk', (port_a, 0.0, 0.0), aft), ('trunk', (port_a, 0.30, 0.0), tilted), ('hatch', (port_a, 0.60, 0.0), up), ('room', (port_a, deck+0.70, 0.0), up),
             ('room', (port_a+0.20, deck+0.72, side*0.7), up), ('room', (a, deck+0.80, side), up), ('room', (front, deck+0.85, side*0.8), up),
             ('room', (front, deck+0.90, side*0.2), up), ('seat', (a, u-EYE_OVER_TUCKED_CENTRE_M, t), up)]
    out, along, before = [], 0.0, None
    for phase, centre, head in poses:
        if before:
            turn = math.acos(max(-1.0, min(1.0, sum(x*y for x, y in zip(before[1], head)))))
            along += max(math.dist(before[0], centre), turn*TUCKED_BODY_M/2)
        out.append(dict(phase=phase, p=list(world(s, *centre)), up=list(direction(s, *head)), s_m=along))
        before = (centre, head)
    return out


def stage(s):
    """The walk's stage: the port, the way to the helm seat and the screens, in the vehicle frame."""
    q, p = table(s), port(s)
    length, well, ceiling = q['clear_length_m'], q['well_u_m'], q['ceiling_u_m']
    a, u, t = eye(s, q['seats'][0])

    def w(*point):
        return list(world(s, *point))

    return dict(frame='SHIP', status='PROTOTYPE', source='helm_room.stage', name='Helm', opening='Crew_Helm_Port', axes=[list(v) for v in axes(s)],
                port=dict(x_m=p['x'], clear_radius_m=p['clear'], a_m=list(p['a']), b_m=list(p['b'])), closure='Helm_Hatch',
                eye_m=w(a, u, t), centre_m=w(length/2, (well+ceiling)/2, 0.0), line=way_in(s), body_height_m=TUCKED_BODY_M,
                screens=[dict(id=c['id'], station=c['station'], kind=c['kind'], centre_m=w(*c['centre']), right=list(direction(s, *c['right'])),
                              up=list(direction(s, *c['up'])), size_m=[c['width'], c['height']]) for c in screens(s)])


def _outline(s, step=0.1):
    wall, length = s['human_entry']['chamber_wall_m'], table(s)['clear_length_m']
    ring, points = section(s, wall), []
    for (u0, t0), (u1, t1) in zip(ring, ring[1:]+ring[:1]):
        n = max(1, round(math.dist((u0, t0), (u1, t1))/step))
        points += [(u0+(u1-u0)*k/n, t0+(t1-t0)*k/n) for k in range(n)]
    stations = max(1, round((length+2*wall)/step))
    return [world(s, -wall+(length+2*wall)*k/stations, u, t) for k in range(stations+1) for u, t in points]


def _segment_gap(p, a, b):
    ab, ap = crew_transfer.sub(b, a), crew_transfer.sub(p, a)
    k = max(0.0, min(1.0, crew_transfer.dot(ap, ab)/crew_transfer.dot(ab, ab)))
    return math.dist(p, crew_transfer.add(a, ab, k))


def structure_gap_m(s):
    """The least distance from the shell to the surface of a primary member that is not the spine itself."""
    import architecture
    if not architecture.enabled(s):
        return None, None
    points, best = _outline(s, 0.2), (math.inf, None)
    x0, x1 = points[0][0]-1.0, points[-1][0]+1.0
    for m in architecture.members(s):
        a, b = m['p0'], m['p1']
        if max(a[0], b[0]) < x0 or min(a[0], b[0]) > x1 or a == b or max(math.hypot(*a[1:]), math.hypot(*b[1:])) < 1.0:
            continue
        gap = min(_segment_gap(p, a, b) for p in points)-m['r']
        if gap < best[0]:
            best = (gap, f"{m['group']} {m['fam']} {m['i']}")
    return best


def check(s):
    """Fit screen (PROTOTYPE): the shell against the spine, primary structure, hull, service fittings, storeroom and survival packs; the port
    against the trunk's other branches and hatches; headroom at the seats. Returns (rows, failures)."""
    import human_entry
    import power_storage
    import storeroom
    q, p = table(s), port(s)
    clearance = s['prototype']['mechanical_clearance_m']
    wall = s['human_entry']['chamber_wall_m']
    points, rows = _outline(s), {}
    x0, x1 = aft_face_x(s)-wall, aft_face_x(s)+q['clear_length_m']+wall
    spine = max(layout.spine_radius_at(s, x) for x in (x0, x1))
    rows['spine_gap_m'] = min(math.hypot(*v[1:]) for v in points)-spine
    rows['structure_gap_m'], rows['structure_nearest'] = structure_gap_m(s)
    rows['hull_gap_m'] = min(hull_geometry.inner_radius_at(s, v[0])-math.hypot(*v[1:]) for v in points)
    rows['storeroom_gap_m'] = x0-storeroom.station(s)['x1']
    rows['fitting_gap_m'] = min(_segment_gap(v, crew_transfer.radial(f['x'], f['r0'], f['theta']), crew_transfer.radial(f['x'], f['r1'], f['theta']))-f['radius']
                                for f in hull_geometry.service_fittings(s) for v in points)
    rows['pack_gap_m'] = min(math.dist(v, k['center'])-math.hypot((k['x1']-k['x0'])/2, k['width']/2, (k['r1']-k['r0'])/2) for k in power_storage.packs(s) for v in points)
    phi, trunk = math.radians(q['angle_deg']), s['crew_transfer']['trunk_clear_radius_m']
    gaps = []
    for name, x, theta, r in human_entry.openings(s):
        d = crew_transfer.angle_diff(phi, theta)
        if name != 'Crew_Helm_Port' and math.cos(d) > 0:
            gaps.append((max(abs(x-p['x'])-r-p['outer'], trunk*abs(math.sin(d))-r-p['outer']), name))
    gaps += [(abs(h['x']-p['x'])-h['depth']/2-p['outer'], h['name']) for h in human_entry.trunk_hatches(s)]
    rows['port_gap_m'], rows['port_nearest'] = min(gaps)
    rows['clear_m3'] = clear_m3(s)
    rows['well_headroom_m'] = q['ceiling_u_m']-q['well_u_m']
    seated = q['seat_pan_height_m']+0.97
    rows['seated_headroom_m'] = min(q['ceiling_u_m']-level_u(s, seat)-seated for seat in q['seats'])
    rows['hatch_swing_gap_m'] = q['ceiling_u_m']-q['deck_u_m']-2*leaf(s)['radius']
    failures = [f'{key} {rows[key]:.3f} m below {clearance} m' for key in
                ('spine_gap_m', 'structure_gap_m', 'hull_gap_m', 'storeroom_gap_m', 'fitting_gap_m', 'pack_gap_m')
                if rows[key] is not None and rows[key] < clearance-1e-6]
    margin = s['human_entry']['opening_margin_m']
    if rows['port_gap_m'] < margin-1e-6:
        failures.append(f"port within {rows['port_gap_m']:.3f} m of {rows['port_nearest']} (opening margin {margin} m)")
    failures += [f'{key} {rows[key]:.3f} m' for key in ('seated_headroom_m', 'hatch_swing_gap_m') if rows[key] < 0.05]
    return rows, failures


if __name__ == '__main__':
    import json
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import spec
    s, *_ = spec.load()
    rows, failures = check(s)
    print(json.dumps({**rows, 'failures': failures}, indent=1))
    sys.exit(1 if failures else 0)
