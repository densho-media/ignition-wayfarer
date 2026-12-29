"""The EYE telescope head, its leaf lid and its joints (issue 92). Pure geometry in the head frame: origin at the head's centre, local +X along
the line of sight, +Y towards the arm's hinge. reconciled.turrets owns position, length, radius and aperture."""
import math
import forward_shield as fsh
import front_lances

BARREL_SIDES = 40
DISH_CELL_RINGS = 4


def table(s):
    return s['reconciled']['telescope']


def sizes(s):
    t = s['reconciled']['turrets']
    return dict(half=t['head_len_m']/2, radius=t['head_radius_m'], aperture=t['aperture_m']/2, arm=t['arm_radius_m'], lid=t['lid_thickness_m'])


def dish_x(s, r):
    q = table(s)
    return q['mirror_vertex_x_m']+r*r/(4*q['mirror_focal_length_m'])


def _strut(a, b, radius, sides=6):
    return front_lances.strut_mesh(a, b, radius, sides)


def _polar(x, r, deg):
    return (x, r*math.cos(math.radians(deg)), r*math.sin(math.radians(deg)))


def barrel_mesh(s):
    """Outer barrel with its stiffening bands, closed domed back and the front lip round the aperture."""
    z = sizes(s); q = table(s); h, R = z['half'], z['radius']; skin = R-q['band_height_m']; w = q['band_width_m']; profile = [(-h, 0.0), (-h, 0.55*R), (-h+0.22, skin)]
    for x in q['band_x_m']:
        profile += [(x-w/2, skin), (x-w/2, R), (x+w/2, R), (x+w/2, skin)]
    profile += [(h-0.12, skin), (h-0.12, R), (h, R), (h, z['aperture']), (h-0.10, z['aperture']), (h-0.10, z['aperture']+0.04)]
    return front_lances.turned_profile(profile, BARREL_SIDES)


def inner_tube_mesh(s):
    """The dark inner tube with knife-edge rings that swallow stray light, and the cell that holds the mirror."""
    z = sizes(s); q = table(s); h, a = z['half'], z['aperture']; wall = a+0.04; x_edge = dish_x(s, a); profile = [(h-0.10, wall)]
    for k in range(q['stray_light_ring_count']):
        x = h-0.30-k*(h-0.45-x_edge)/q['stray_light_ring_count']
        profile += [(x+0.04, wall), (x, a), (x-0.04, wall)]
    profile += [(x_edge-0.10, wall), (x_edge-0.10-0.02, 0.9*a), (q['mirror_vertex_x_m']-0.10, 0.0)]
    return front_lances.turned_profile(profile, BARREL_SIDES)


def mirror_mesh(s):
    """The deep mirror: hexagonal cells on a paraboloid with open joints and a hole for the light path in the middle."""
    R = sizes(s)['aperture']-0.03; n = DISH_CELL_RINGS; side = R/(n*math.sqrt(3)+1); gap = table(s)['mirror_joint_m']/2; vs, fs = [], []
    for q in range(-n, n+1):
        for r in range(max(-n, -q-n), min(n, -q+n)+1):
            cy, cz = side*1.5*q, side*math.sqrt(3)*(r+q/2)
            if q == r == 0:
                continue
            o = len(vs); vs.append((dish_x(s, math.hypot(cy, cz)), cy, cz))
            vs += [(dish_x(s, math.hypot(y, w)), y, w) for y, w in fsh.hexagon(side-gap, cy, cz)]
            fs += [(o, o+1+k, o+1+(k+1) % 6) for k in range(6)]
    return vs, fs


def secondary_mesh(s):
    """Small second mirror in its housing on three thin legs, and the baffle cone in the main mirror's hole."""
    z = sizes(s); q = table(s); x = q['secondary_x_m']; r = q['secondary_radius_m']; a = z['aperture']+0.02
    housing = front_lances.turned_profile([(x-0.02, 0.0), (x, r), (x+0.12, r), (x+0.26, 0.55*r), (x+0.28, 0.0)], 20)
    cone_r = table(s)['cone_radius_m']; x0 = q['mirror_vertex_x_m']
    cone = front_lances.turned_profile([(x0-0.05, cone_r), (x0+0.45, 0.6*cone_r), (x0+0.45, 0.5*cone_r), (x0-0.05, 0.85*cone_r), (x0-0.05, cone_r)], 18)
    legs = [_strut(_polar(x+0.08, 0.95*r, d+side*14), _polar(x+0.02, a, d), 0.014, 5) for d in (90.0, 210.0, 330.0) for side in (-1, 1)]
    return fsh.merged([housing, cone, *legs])


def laser_window_mesh(s):
    """The laser port in the front lip: a hooded frame round a small round window. Returns (frame, glass)."""
    z = sizes(s); q = table(s); r = q['laser_window_radius_m']; cy, cz = (z['radius']+z['aperture'])/2*math.cos(math.radians(q['laser_window_deg'])), (z['radius']+z['aperture'])/2*math.sin(math.radians(q['laser_window_deg']))
    h = z['half']; frame = front_lances.turned_profile([(h, r+0.03), (h+0.02, r+0.03), (h+0.02, r), (h-0.02, r), (h-0.02, r+0.03), (h, r+0.03)], 20); glass = front_lances.turned_profile([(h+0.004, 0.0), (h+0.004, r), (h, r), (h, 0.0)], 20)
    return tuple(([(x, y+cy, w+cz) for x, y, w in vs], fs) for vs, fs in (frame, glass))


def cooling_mesh(s):
    """Cooling lines from the bearing round the barrel to the back, where the detector and the laser give off their heat to the finned plates."""
    z = sizes(s); q = table(s); r = q['cooling_line_radius_m']; R = z['radius']-q['band_height_m']+r; h = z['half']; parts = []
    for side in (-1, 1):
        for k in range(2):
            deg = side*(q['cooling_line_deg']+k*5.0); parts.append(_strut(_polar(-h+0.30, R, deg), _polar(h-0.20, R, deg), r))
        arc = [_polar(-0.10+0.10*side, R, side*(20.0+(q['cooling_line_deg']-20.0)*i/6)) for i in range(7)]
        parts += [_strut(a, b, r) for a, b in zip(arc, arc[1:])]
    fin = 0.010
    for k in range(q['fin_count']):
        deg = 180.0+(k-(q['fin_count']-1)/2)*q['fin_step_deg']; c, sn = math.cos(math.radians(deg)), math.sin(math.radians(deg)); R0, R1 = z['radius']-q['band_height_m']-0.01, z['radius']-0.004
        x0, x1 = -h+0.35, 0.10; vs = [(x, rr*c-t*sn, rr*sn+t*c) for t in (-fin, fin) for x, rr in ((x0, R0), (x1, R0), (x1, R1), (x0, R1))]
        parts.append((vs, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]))
    return fsh.merged(parts)


def bearing_mesh(s, head=None):
    """The pointing bearing where the arm meets the barrel: two rings with their bolts round the arm axis (local +Y)."""
    z = head or sizes(s); q = table(s); y0 = z['radius']-0.02; r = z['arm']; about_x = front_lances.turned_profile([(y0, 0.0), (y0, r+0.42), (y0+0.10, r+0.42), (y0+0.10, r+0.34), (y0+0.13, r+0.34), (y0+0.13, r+0.26), (y0+0.24, r+0.26), (y0+0.24, 0.0)], 32)
    bolts = [front_lances.turned_profile([(y0+0.10, 0.0), (y0+0.10, 0.022), (y0+0.125, 0.022), (y0+0.125, 0.0)], 6) for _ in range(q['bearing_bolt_count'])]
    parts = [about_x]
    for k, (vs, fs) in enumerate(bolts):
        a = 2*math.pi*k/q['bearing_bolt_count']; parts.append(([(x, y+(r+0.38)*math.cos(a), w+(r+0.38)*math.sin(a)) for x, y, w in vs], fs))
    vs, fs = fsh.merged(parts)
    return [(-y, x, w) for x, y, w in vs], fs


def lid_leaf_count(s):
    return table(s)['lid_leaf_count']


def leaf_hinge(s, head=None):
    """Hinge of leaf 0 (x, radius) on the front lip; leaf k is the same turned by k shares about the line of sight."""
    z = head or sizes(s)
    return z['half']+0.03, z['radius']


def leaf_mesh(s, head=None):
    """One closed lid leaf in its hinge frame: origin on the hinge, local +Y outward. Two skins with a gap, like a small shield, on a frame of ribs."""
    z = head or sizes(s); q = table(s); n = lid_leaf_count(s); hx, hr = leaf_hinge(s, z); half = math.pi/n; joint = q['lid_joint_m']/2; t = q['lid_skin_m']; tip = q['lid_boss_radius_m']; parts = []
    def sector(x0, x1, inset):
        outline = []
        for r in (tip+inset, hr-inset):
            reach = half-math.asin(min(1.0, (joint+inset)/r)); samples = 2 if r < hr/2 else 7
            row = [(r*math.cos(a), r*math.sin(a)) for a in (reach*(2*i/(samples-1)-1) for i in range(samples))]
            outline += row if r < hr/2 else row[::-1]
        m = len(outline); vs = [(x-hx, y-hr, w) for x in (x0, x1) for y, w in outline]
        return vs, [tuple(range(m-1, -1, -1)) if x0 < x1 else tuple(range(m)), tuple(range(m, 2*m)), *((i, (i+1) % m, m+(i+1) % m, m+i) for i in range(m))]
    parts.append(sector(hx, hx+t, 0.03)); parts.append(sector(hx+z['lid']-t, hx+z['lid'], 0.0))
    for a in (-0.55*half, 0.0, 0.55*half):
        parts.append(_strut((t, 0.30*hr*math.cos(a)-hr, 0.30*hr*math.sin(a)), (z['lid']-t, 0.90*hr*math.cos(a)-hr, 0.90*hr*math.sin(a)), 0.022, 5))
    parts.append(_strut((0.03, 0.0, -0.26), (0.03, 0.0, 0.26), 0.045, 10))
    c, sn = math.cos(half), math.sin(half); w = q['lid_lap_m']/2; lap = [(x, r*c-t_*sn-hr, r*sn+t_*c) for x in (z['lid'], z['lid']+0.02) for r, t_ in ((0.12, -w/3), (hr-0.06, -w), (hr-0.06, w), (0.12, w/3))]
    parts.append((lap, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]))
    return fsh.merged(parts)


def opened_leaf_point(s, p, opening):
    """A leaf point (hinge frame) after the leaf has turned about its tangential hinge; opening runs from 0 (closed) to 1."""
    a = math.radians(table(s)['lid_open_deg'])*opening; x, y, w = p
    return x*math.cos(a)-y*math.sin(a), x*math.sin(a)+y*math.cos(a), w


def screen(s):
    """(name, ok, detail) for the telescope head."""
    z = sizes(s); q = table(s); out = []; a = z['aperture']; far = max(r for x, r in ((0, q['secondary_radius_m']), (0, 0.0)))
    out.append(('mirror fills the opening', dish_x(s, a) < q['secondary_x_m']-0.5, f"{dish_x(s, a):.2f} m edge, {dish_x(s, a)-dish_x(s, 0):.2f} m deep"))
    out.append(('second mirror blocks little light', (far/a)**2 <= 0.08, f'{100*(far/a)**2:.1f} % of the opening'))
    vs = leaf_mesh(s)[0]; hx, hr = leaf_hinge(s); clear = []
    for k in range(1, 21):
        for p in vs:
            x, y, w = opened_leaf_point(s, p, k/20); r = math.hypot(y+hr, w)
            if x+hx < z['half']:
                clear.append(r-z['radius'])
    out.append(('leaves open clear of the barrel', not clear or min(clear) >= -0.05, f'{min(clear):.3f} m' if clear else 'never behind the lip'))
    opened = [opened_leaf_point(s, p, 1.0) for p in vs]
    out.append(('open leaves leave the view free', min(math.hypot(y+hr, w) for _, y, w in opened) >= a, f"{min(math.hypot(y+hr, w) for _, y, w in opened)-a:.2f} m"))
    band = z['radius']-a
    out.append(('laser window fits the lip', 2*q['laser_window_radius_m']+0.06 <= band, f"{band:.2f} m lip"))
    return out
