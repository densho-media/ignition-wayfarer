"""The head of a dust gun on its arm (issue 95): one mirror for light and hammer, one launcher tube for the curtain, a lid of leaves. Pure geometry in
the head frame: origin at the head's middle, local +X along the line of sight, +Y toward the arm. front_arms.py owns the arms and their motion."""
import math
import eye_telescope
import forward_shield as fsh
import front_arms
import front_lances

HEAD_SIDES = 40
MIRROR_CELL_RINGS = 4
FIN_COUNT = 24
WALL_M = 0.10
LIP_M = 0.07


def table(s):
    return s['forward_shield']['gun_arms']


def sizes(s):
    """The head's sizes in the form eye_telescope's lid and bearing take."""
    t = s['reconciled']['turrets']
    return dict(half=table(s)['head_len_m']/2, radius=table(s)['head_radius_m'], aperture=table(s)['head_radius_m']-LIP_M-WALL_M, arm=t['arm_radius_m'], lid=t['lid_thickness_m'])


def mirror_vertex_x(s):
    return sizes(s)['half']-table(s)['mirror_focus_m']


def mirror_x(s, r):
    return mirror_vertex_x(s)+r*r/(4*table(s)['mirror_focus_m'])


def light_area_m2(s):
    """Mirror area of one head that is left round the launcher tube."""
    return math.pi*(sizes(s)['aperture']**2-table(s)['launcher_radius_m']**2)


def shell_mesh(s):
    """Outer wall with two bands, domed back with cooling fins, front lip and the dark inside down to the mirror."""
    z = sizes(s); h, R, a = z['half'], z['radius'], z['aperture']; skin = R-0.06; back = mirror_vertex_x(s)-0.18; edge = mirror_x(s, a)-0.08
    profile = [(-h, 0.0), (-h, 0.50*R), (-h+0.35, 0.90*R), (-h+0.60, skin), (-0.35, skin), (-0.35, R), (-0.20, R), (-0.20, skin), (h-0.14, skin), (h-0.14, R), (h, R), (h, a), (edge, a), (back, 0.3*a), (back, 0.0)]
    parts = [front_lances.turned_profile(profile, HEAD_SIDES)]; w = 0.012
    for k in range(FIN_COUNT):
        t = 2*math.pi*(k+0.5)/FIN_COUNT; c, sn = math.cos(t), math.sin(t); outline = [(-h-0.10, 0.30*R), (-h+0.02, 0.30*R), (-h+0.02, 0.50*R), (-h+0.36, 0.90*R), (-h+0.26, 0.92*R), (-h-0.10, 0.52*R)]; n = len(outline)
        vs = [(x, r*c-q*sn, r*sn+q*c) for q in (-w, w) for x, r in outline]
        parts.append((vs, [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n)), *((i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n))]))
    return fsh.merged(parts)


def mirror_mesh(s):
    """Hexagonal cells on the dish with open joints; the cells the launcher tube passes are left out."""
    R = sizes(s)['aperture']-0.02; n = MIRROR_CELL_RINGS; side = R/(n*math.sqrt(3)+1); gap = 0.012; vs, fs = [], []
    for q in range(-n, n+1):
        for r in range(max(-n, -q-n), min(n, -q+n)+1):
            cy, cz = side*1.5*q, side*math.sqrt(3)*(r+q/2)
            if math.hypot(cy, cz) < table(s)['launcher_radius_m']:
                continue
            o = len(vs); vs.append((mirror_x(s, math.hypot(cy, cz)), cy, cz)); vs += [(mirror_x(s, math.hypot(y, w)), y, w) for y, w in fsh.hexagon(side-gap, cy, cz)]
            fs += [(o, o+1+k, o+1+(k+1) % 6) for k in range(6)]
    return vs, fs


def launcher_mesh(s):
    """The curtain's launcher tube through the middle of the mirror, with the small second mirror round its muzzle on three legs."""
    q = table(s); z = sizes(s); r = q['launcher_radius_m']; x1 = z['half']-0.06; x0 = x1-q['launcher_length_m']; wall = 0.03; a = z['aperture']+0.01
    tube = front_lances.turned_profile([(x0, 0.0), (x0, r), (x1-0.30, r), (x1-0.24, 1.25*r), (x1-0.08, 1.25*r), (x1, r), (x1, r-wall), (x1-0.5, r-wall), (x1-0.5, 0.0)], 28)
    legs = [front_lances.strut_mesh((x1-0.16, 1.2*r*math.cos(t), 1.2*r*math.sin(t)), (x1-0.16, a*math.cos(t), a*math.sin(t)), 0.028, 6) for t in (2*math.pi*(k+0.25)/3 for k in range(3))]
    return fsh.merged([tube, *legs])


def bearing_mesh(s):
    return eye_telescope.bearing_mesh(s, sizes(s))


def lid_leaf_mesh(s):
    return eye_telescope.leaf_mesh(s, sizes(s))


def lid_leaf_hinge(s):
    return eye_telescope.leaf_hinge(s, sizes(s))


def supply_lines_mesh(s, reach_m):
    """Power and cooling lines along the arm from the hinge to the roll joint, in the swing frame."""
    r = s['reconciled']['turrets']['arm_radius_m']+s['reconciled']['turret_guard']['sleeve_gap_m']+0.10
    return fsh.merged([front_lances.strut_mesh((r*math.cos(a), -0.75, r*math.sin(a)), (r*math.cos(a), -reach_m, r*math.sin(a)), w, 6) for a, w in ((math.pi-0.35, 0.06), (math.pi, 0.04), (math.pi+0.35, 0.06))])


def curtain_store_kg(s):
    """Folded film the launcher tube holds at the packing density of a pressed film roll."""
    q = table(s); inner = q['launcher_radius_m']-0.03
    return math.pi*inner**2*(q['launcher_length_m']-0.2)*q['film_packing_kg_m3']


def screen(s):
    """(name, ok, detail) for the gun head."""
    z = sizes(s); q = table(s); a = z['aperture']; out = []
    out.append(('mirror rim lies behind the lip', mirror_x(s, a) < z['half']-0.4, f"{z['half']-mirror_x(s, a):.2f} m"))
    out.append(('launcher tube leaves the mirror free', (q['launcher_radius_m']*1.25/a)**2 <= 0.12, f"{100*(q['launcher_radius_m']*1.25/a)**2:.1f} % of the opening"))
    out.append(('launcher tube fits the head', q['launcher_length_m'] <= q['head_len_m'], f"{q['launcher_length_m']:.2f} of {q['head_len_m']:.2f} m"))
    hx, hr = lid_leaf_hinge(s); opened = [eye_telescope.opened_leaf_point(s, p, 1.0) for p in lid_leaf_mesh(s)[0]]
    free = min(math.hypot(y+hr, w) for _, y, w in opened)-a
    out.append(('open lid leaves the beam free', free >= 0.0, f'{free:.2f} m'))
    return out
