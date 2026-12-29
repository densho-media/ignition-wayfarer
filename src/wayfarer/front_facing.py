"""The closed face of the two front layers on the steep shield (issue 96): one lattice of six-sided plates from the middle to the edge guard, a round
cut-out with a collar at each lance, folded plates over the bend from the flat nose to the cone and plates trimmed round at the rim. One sixth of the
face is drawn and turned six times; both layers share it. Pure geometry; x is measured from the layer's front on the ship axis."""
import math
import forward_shield as fsh

ARC_STEP_M = 1.3
EDGE_STEP_M = 1.5
HOLE_SIDES = 24
SECTORS = 6
LIP_LIFT_M = 0.004
SKIN_RIBBON_M = 0.03
SKIN_LIFT_M = 0.004


def table(s):
    return s['forward_shield']['front_plates']


def lattice(s):
    """Distance between plate centres and side of a plate: the outer lances stand a whole number of plates from the middle one."""
    pitch = s['forward_shield']['lance_set']['outer_radius_m']/table(s)['plates_to_outer_lance']
    return dict(pitch=pitch, side=pitch/fsh.SQRT3)


def outer_radius_m(s):
    return fsh.bumper(s)['rim_guard_inner_radius_m']-table(s)['joint_m']/2


def centre(s, q, r):
    p = lattice(s)['pitch']
    return p*(q+r/2), p*fsh.SQRT3/2*r


# ---------- plane outlines (y, z), counter-clockwise ------------------------------------------------------------------------------------

def area(polygon):
    return 0.5*sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(polygon, polygon[1:]+polygon[:1]))


def centroid(polygon):
    A = area(polygon); cy = cz = 0.0
    for a, b in zip(polygon, polygon[1:]+polygon[:1]):
        k = a[0]*b[1]-b[0]*a[1]; cy += (a[0]+b[0])*k; cz += (a[1]+b[1])*k
    return cy/6/A, cz/6/A


def _cell(side, cy, cz):
    corners = [(cy+side*math.cos(math.radians(30+60*k)), cz+side*math.sin(math.radians(30+60*k))) for k in range(6)]; n = math.ceil(side/EDGE_STEP_M)
    return [(a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n) for a, b in zip(corners, corners[1:]+corners[:1]) for i in range(n)]


def _crossings(a, b, radius):
    d = (b[0]-a[0], b[1]-a[1]); A = d[0]**2+d[1]**2; B = 2*(a[0]*d[0]+a[1]*d[1]); C = a[0]**2+a[1]**2-radius**2; disc = B*B-4*A*C
    return [u for u in ((-B-math.sqrt(disc))/2/A, (-B+math.sqrt(disc))/2/A) if 1e-9 < u < 1-1e-9] if disc > 0 else []


def _arc(a, b, radius):
    """Points between a and b on the circle, without the ends."""
    t0 = math.atan2(a[1], a[0]); dt = math.remainder(math.atan2(b[1], b[0])-t0, 2*math.pi); k = max(1, math.ceil(abs(dt)*radius/ARC_STEP_M))
    return [(radius*math.cos(t0+dt*i/k), radius*math.sin(t0+dt*i/k)) for i in range(1, k)]


def split_at_circle(polygon, radius):
    """(part inside the circle, part outside it); either may be empty. The circle may cross the outline at most twice."""
    marked = []
    for a, b in zip(polygon, polygon[1:]+polygon[:1]):
        marked.append((a, None)); marked += [((a[0]+u*(b[0]-a[0]), a[1]+u*(b[1]-a[1])), 'cut') for u in _crossings(a, b, radius)]
    cuts = [i for i, (_, m) in enumerate(marked) if m]
    if not cuts:
        return (polygon, []) if math.hypot(*centroid(polygon)) < radius else ([], polygon)
    if len(cuts) != 2:
        raise ValueError(f'a plate meets the circle r {radius:g} m {len(cuts)} times')
    i, j = cuts; n = len(marked); one = [marked[k][0] for k in range(i, j+1)]; two = [marked[k % n][0] for k in range(j, i+n+1)]
    inside, outside = (one, two) if math.hypot(*one[len(one)//2]) < math.hypot(*two[len(two)//2]) else (two, one)
    if len(inside) == 2 or len(outside) == 2:
        inside, outside = (one, two) if len(two) > 2 and math.hypot(*centroid(two)) > radius else (two, one)
    return inside+_arc(inside[-1], inside[0], radius), outside+_arc(outside[-1], outside[0], radius)


def _key(p):
    return round(p[0], 5), round(p[1], 5)


def union(polygons):
    """Outline of neighbouring polygons that share whole edges."""
    edges = {}
    for polygon in polygons:
        for a, b in zip(polygon, polygon[1:]+polygon[:1]):
            if (_key(b), _key(a)) in edges:
                del edges[_key(b), _key(a)]
            else:
                edges[_key(a), _key(b)] = (a, b)
    follow = {ka: (a, kb) for (ka, kb), (a, _) in edges.items()}; at = start = min(follow); out = []
    while True:
        p, at_next = follow[at]; out.append(p); at = at_next
        if at == start:
            return out


def inset(polygon, distance):
    """The outline moved inward by the same distance on every edge."""
    out = []; n = len(polygon)
    for i in range(n):
        a, p, b = polygon[i-1], polygon[i], polygon[(i+1) % n]; u, v = ((p[0]-a[0], p[1]-a[1]), (b[0]-p[0], b[1]-p[1])); lu, lv = math.hypot(*u), math.hypot(*v)
        n1, n2 = (-u[1]/lu, u[0]/lu), (-v[1]/lv, v[0]/lv); k = distance/max(0.25, 1+n1[0]*n2[0]+n1[1]*n2[1]); out.append((p[0]+k*(n1[0]+n2[0]), p[1]+k*(n1[1]+n2[1])))
    return out


# ---------- the plates ------------------------------------------------------------------------------------------------------------------

_KEPT = {}


def plates(s):
    """Every plate of one layer: id (q, r), kind (WHOLE, LANCE, FOLDED, RIM), centre, joint outline (y, z) and the sixth it belongs to (0 the middle plate)."""
    key = (lattice(s)['pitch'], outer_radius_m(s), table(s)['joint_m'], table(s)['smallest_share'], fsh.cone_start_radius(s))
    if key not in _KEPT:
        _KEPT[key] = _plates(s)
    return [dict(p) for p in _KEPT[key]]


def _plates(s):
    q_ = table(s); a = lattice(s)['side']; R = outer_radius_m(s); whole = area(_cell(a, 0.0, 0.0)); reach = int(R/lattice(s)['pitch'])+3; cells = {}
    for q in range(-2*reach, 2*reach+1):
        for r in range(-2*reach, 2*reach+1):
            at = centre(s, q, r)
            if math.hypot(*at) > R+a:
                continue
            cell = _cell(a, *at); inner = cell if max(math.hypot(*p) for p in cell) <= R else split_at_circle(cell, R)[0] if min(math.hypot(*p) for p in cell) < R else []
            if inner and area(inner) > 1e-6*whole:
                cells[q, r] = inner
    small = {k for k, c in cells.items() if area(c) < q_['smallest_share']*whole}; members = {k: [c] for k, c in cells.items() if k not in small}
    for k in sorted(small):
        members[_host(s, k, cells, small)].append(cells[k])
    lances = {(round(c['y'], 4), round(c['z'], 4)) for c in __import__('front_lances').axes(s)}; bend = fsh.cone_start_radius(s); out = []
    for (q, r), parts in sorted(members.items()):
        cy, cz = centre(s, q, r); outline = inset(union(parts), q_['joint_m']/2); radii = [math.hypot(*p) for p in outline]
        rim = len(parts) > 1 or area(parts[0]) < whole*(1-1e-6)
        kind = 'LANCE' if (round(cy, 4), round(cz, 4)) in lances else 'RIM' if rim else 'FOLDED' if min(radii) < bend < max(radii) else 'WHOLE'
        sixth = 0 if q == r == 0 else int(math.floor((math.degrees(math.atan2(cz, cy))+30+1e-6)/60)) % SECTORS+1
        out.append(dict(q=q, r=r, y=cy, z=cz, radius=math.hypot(cy, cz), outline=outline, kind=kind, sector=sixth, area_m2=area(outline)))
    return out


def _host(s, k, cells, small):
    """The neighbour that takes over a sliver at the rim: the one with the longest common edge, of two equal ones the one ahead in azimuth."""
    mine = {(_key(a), _key(b)): math.dist(a, b) for a, b in zip(cells[k], cells[k][1:]+cells[k][:1])}; az = math.atan2(*centre(s, *k)[::-1]); best = None
    for dq, dr in ((1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)):
        other = (k[0]+dq, k[1]+dr)
        if other not in cells or other in small:
            continue
        c = cells[other]; shared = sum(mine.get((_key(b), _key(a)), 0.0) for a, b in zip(c, c[1:]+c[:1])); ahead = math.remainder(math.atan2(*centre(s, *other)[::-1])-az, 2*math.pi)
        best = max(best or (-1.0, 0.0, None), (round(shared, 4), round(ahead, 4), other))
    return best[2]


def shape_count(s):
    """Different plate shapes on the whole ship: plates that a turn or a mirror image brings onto each other count once."""
    def signature(p):
        c = centroid(p['outline']); return (p['kind'], round(p['area_m2'], 2), round(math.hypot(*c), 2) if p['kind'] in ('FOLDED', 'RIM') else 0)
    return len({signature(p) for p in plates(s)})


def whole_plate_area_m2(s):
    return area(inset(_cell(lattice(s)['side'], 0.0, 0.0), table(s)['joint_m']/2))


def whole_plate_mass_kg(s):
    return whole_plate_area_m2(s)*table(s)['areal_mass_kg_m2']


def core_density_kg_m3(s):
    """Density the filling between the two skins may have, so that the drawn thickness weighs what the layer study counts."""
    q = table(s); t = fsh.bumper(s)['plate_thickness_m']
    return (q['areal_mass_kg_m2']-2*q['skin_m']*q['skin_density_kg_m3'])/(t-2*q['skin_m'])


# ---------- meshes; x from the layer's front on the axis ---------------------------------------------------------------------------------

def surface_x(s, y, z):
    return fsh.face_x_at(s, math.hypot(y, z))-fsh.stations(s)['face']


def _fan(polygon):
    """Triangles over a polygon: from its middle where that sees every corner, else corner by corner."""
    c = centroid(polygon); n = len(polygon); at = [*polygon, c]
    if all((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]) > 1e-9 for a, b in zip(polygon, polygon[1:]+polygon[:1])):
        return at, [(i, (i+1) % n, n) for i in range(n)]
    left = list(range(n)); faces = []; turn = lambda a, b, d: (b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0])
    while len(left) > 3:
        for k in range(len(left)):
            i, j, m = left[k-1], left[k], left[(k+1) % len(left)]; a, b, d = polygon[i], polygon[j], polygon[m]
            if turn(a, b, d) > 1e-12 and not any(turn(a, b, polygon[o]) > 0 and turn(b, d, polygon[o]) > 0 and turn(d, a, polygon[o]) > 0 for o in left if o not in (i, j, m)):
                faces.append((i, j, m)); left.pop(k); break
        else:
            raise ValueError('plate outline crosses itself')
    return polygon, [*faces, tuple(left)]


def _with_hole(polygon, cy, cz, radius):
    """The ring between a plate outline and its round cut-out."""
    turns = sorted({round(math.atan2(z-cz, y-cy), 9) for y, z in polygon} | {round(math.pi*(2*k/HOLE_SIDES-1)+1e-4, 9) for k in range(HOLE_SIDES)}); outer = []
    for t in turns:
        u = (math.cos(t), math.sin(t)); far = math.inf
        for a, b in zip(polygon, polygon[1:]+polygon[:1]):
            d = (b[0]-a[0], b[1]-a[1]); det = u[0]*-d[1]+u[1]*d[0]
            if abs(det) > 1e-12:
                w = (a[0]-cy, a[1]-cz); k = (w[0]*-d[1]+w[1]*d[0])/det; m = (u[0]*w[1]-u[1]*w[0])/det
                if k > 0 and -1e-6 <= m <= 1+1e-6:
                    far = min(far, k)
        outer.append((cy+far*u[0], cz+far*u[1]))
    n = len(turns); hole = [(cy+radius*math.cos(t), cz+radius*math.sin(t)) for t in turns]
    return hole+outer, [(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)]


def _top(s, plate, polygon):
    if plate['kind'] == 'LANCE':
        return [_with_hole(polygon, plate['y'], plate['z'], cut_radius_m(s))]
    radii = [math.hypot(*p) for p in polygon]; bend = fsh.cone_start_radius(s)
    return [_fan(part) for part in (split_at_circle(polygon, bend) if min(radii) < bend < max(radii) else (polygon,)) if part]


def cut_radius_m(s):
    """Round cut-out for a lance: inside the collar, clear of the widest hole of the two layers."""
    import front_lances
    return max(h['radius'] for layer in fsh.disruptor_layers(s) for h in front_lances.layer_holes(s, layer))+0.02


def _shares_at_bend(edges, bend):
    """Shares along parallel edges (outer, inner) where they pass the bend line; an edge that misses it takes the share of the other."""
    shares = [_crossings(a, b, bend) for a, b in edges]; most = max(shares, key=len)
    return [u if len(u) == len(most) else most for u in shares]


def _between(a, b, share):
    return a[0]+share*(b[0]-a[0]), a[1]+share*(b[1]-a[1])


def _bent(s, rings):
    """Matching outlines with a corner added wherever they pass the bend line, so that their edges follow the bend."""
    bend = fsh.cone_start_radius(s); out = [[] for _ in rings]; n = len(rings[0])
    for i in range(n):
        edges = [(ring[i], ring[(i+1) % n]) for ring in rings]
        for bent, (a, b), shares in zip(out, edges, _shares_at_bend(edges, bend)):
            bent += [a, *(_between(a, b, u) for u in shares)]
    return out


def plate_mesh(s, plate):
    """Edge, bevel and top face of one plate; the top follows the flat nose and the cone, a folded plate bends on the line between them."""
    b = fsh.bumper(s); top = inset(plate['outline'], b['plate_bevel_m']); rim, slope = _bent(s, (plate['outline'], top)); n = len(rim); vs = []; fs = []
    for ring, dx in ((rim, 0.0), (rim, b['plate_edge_m']), (slope, b['plate_thickness_m'])):
        vs += [(surface_x(s, y, z)+dx, y, z) for y, z in ring]
    fs = [(o+i, o+(i+1) % n, o+n+(i+1) % n, o+n+i) for o in (0, n) for i in range(n)]
    parts = [(vs, fs)]+[([(surface_x(s, y, z)+b['plate_thickness_m'], y, z) for y, z in points], faces) for points, faces in _top(s, plate, top)]
    return fsh.merged(parts)


def lip_mesh(s, plate, everyone):
    """The strip on the back of a plate that reaches under its outer neighbours and closes the joint."""
    q = table(s); vs, fs = [], []; side = lattice(s)['side']; mine = (round(plate['radius'], 4), round(math.atan2(plate['z'], plate['y']), 4)); rim_r = outer_radius_m(s)-q['joint_m']
    near = [p for p in everyone if 0 < math.dist((p['y'], p['z']), (plate['y'], plate['z'])) < 1.9*fsh.SQRT3*side]
    for a, b in zip(plate['outline'], plate['outline'][1:]+plate['outline'][:1]):
        if min(math.hypot(*a), math.hypot(*b)) > rim_r:
            continue
        L = math.dist(a, b); out = ((b[1]-a[1])/L, -(b[0]-a[0])/L); mid = ((a[0]+b[0])/2+out[0]*q['joint_m'], (a[1]+b[1])/2+out[1]*q['joint_m'])
        other = min(near, key=lambda p: math.dist((p['y'], p['z']), mid)); theirs = (round(other['radius'], 4), round(math.atan2(other['z'], other['y']), 4))
        if mine[0] > theirs[0] or mine[0] == theirs[0] and math.remainder(theirs[1]-mine[1], 2*math.pi) < 0:
            continue
        w = q['joint_m']+q['lip_m']; edges = [(a, b), tuple((p[0]+out[0]*w, p[1]+out[1]*w) for p in (a, b))]; o = len(vs)
        stops = list(zip(*([0.0, *shares, 1.0] for shares in _shares_at_bend(edges, fsh.cone_start_radius(s)))))
        for y, z in (_between(*edge, share) for pair in stops for edge, share in zip(edges, pair)):
            vs.append((surface_x(s, y, z)+LIP_LIFT_M, y, z))
        fs += [(k, k+1, k+3, k+2) for k in range(o, o+2*len(stops)-2, 2)]
    return vs, fs


def sector_mesh(s, sector):
    """All plates of one sixth (1), or the middle plate (0), with their lips."""
    everyone = plates(s); mine = [p for p in everyone if p['sector'] == sector]
    return fsh.merged([plate_mesh(s, p) for p in mine]+[m for m in (lip_mesh(s, p, everyone) for p in mine) if m[1]])


def collar_mesh(s, layer):
    """The raised ring round a lance where it passes through a plate, about the lance axis."""
    import front_lances
    q = table(s); t = fsh.bumper(s)['plate_thickness_m']; stage = front_lances.layer_stage(s, layer)['index']; last = len(front_lances.stages(s)); r = front_lances.stages(s)[min(stage, last-1)]['radius']+0.02
    inner = r+(0.01 if stage == last else q['collar_slide_gap_m']); outer = cut_radius_m(s)+q['collar_width_m']; h = q['collar_height_m']
    return front_lances.turned_profile([(-0.02, inner), (-0.02, outer), (t+0.4*h, outer), (t+h, outer-0.6*h), (t+h, inner+0.3*h), (t+0.7*h, inner), (-0.02, inner)], 36)


def sensor_skin_mesh(s, sector):
    """The sensor film's conductors on the plates of one sixth: a ribbon along every edge and one from the middle to every corner, just proud of the plate."""
    b = fsh.bumper(s); vs, fs = [], []; lift = b['plate_thickness_m']+SKIN_LIFT_M
    def ribbon(a, e):
        dy, dz = e[0]-a[0], e[1]-a[1]; d = math.hypot(dy, dz); ny, nz = -dz/d*SKIN_RIBBON_M/2, dy/d*SKIN_RIBBON_M/2; o = len(vs)
        vs.extend((surface_x(s, p[0]+k*ny, p[1]+k*nz)+lift, p[0]+k*ny, p[1]+k*nz) for p, k in ((a, -1), (e, -1), (e, 1), (a, 1))); fs.append((o, o+1, o+2, o+3))
    for p in plates(s):
        if p['sector'] != sector:
            continue
        line = inset(p['outline'], 2.2*b['plate_bevel_m']); c = (p['y'], p['z']); hole = cut_radius_m(s)+table(s)['collar_width_m'] if p['kind'] == 'LANCE' else 0.0
        for a, e in zip(line, line[1:]+line[:1]):
            ribbon(a, e)
        for corner in (q for i, q in enumerate(line) if p['kind'] != 'RIM' and i % 2 == 0):
            d = math.dist(c, corner); ribbon((c[0]+(corner[0]-c[0])*hole/d, c[1]+(corner[1]-c[1])*hole/d), corner)
    return vs, fs


def rim_guard_mesh(s):
    """The edge guard over one sixth of the rim: it covers the plates' trimmed ends and wraps the layer's edge."""
    b = fsh.bumper(s); R = fsh.shield_radius(s); r0 = b['rim_guard_inner_radius_m']; n = b['rim_guard_segments']//SECTORS; t = b['rim_guard_thickness_m']; back = fsh.disruptor_layers(s)[-1]['thickness']
    half = b['rim_guard_joint_m']/2/R; step = 2*math.pi/b['rim_guard_segments']; at = lambda r: surface_x(s, r, 0.0); cover = r0-table(s)['rim_cover_m']; plate = b['plate_thickness_m']
    profile = [(cover, at(cover)+plate+0.005), (r0+0.10, at(r0+0.10)+t), (R-0.06, at(R-0.06)+t), (R, at(R)+t-0.06), (R, at(R)-back-b['rim_guard_wrap_m']), (R-0.10, at(R)-back-b['rim_guard_wrap_m']), (R-0.10, at(R)-back)]
    parts = []; P = len(profile); m = 5
    for k in range(n):
        a0 = (k-n/2)*step+half; a1 = (k+1-n/2)*step-half; turns = [a0+(a1-a0)*i/m for i in range(m+1)]; vs = [(x, r*math.cos(a), r*math.sin(a)) for a in turns for r, x in profile]
        faces = [(i*P+j, i*P+(j+1) % P, (i+1)*P+(j+1) % P, (i+1)*P+j) for i in range(m) for j in range(P)]
        parts.append((vs, faces+[tuple(range(P-1, -1, -1)), tuple(m*P+j for j in range(P))]))
    return fsh.merged(parts)


def screen(s):
    """(name, ok, detail) for the closed face."""
    q = table(s); every = plates(s); R = outer_radius_m(s); out = []; whole = whole_plate_area_m2(s)
    out.append(('six equal sixths round one middle plate', len(every) % SECTORS == 1 and len({sum(p['sector'] == k for p in every) for k in range(1, SECTORS+1)}) == 1, f'{len(every)} plates'))
    covered = sum(p['area_m2'] for p in every)/(math.pi*R*R)
    out.append(('plates cover the whole face but the joints', 0.985 <= covered <= 1.0, f'{100*covered:.1f} %'))
    lances = [p for p in every if p['kind'] == 'LANCE']; edge = lattice(s)['pitch']/2-q['joint_m']-cut_radius_m(s)-q['collar_width_m']
    out.append(('each lance stands in the middle of a plate', len(lances) == len(__import__('front_lances').axes(s)) and edge > 0.3, f'{len(lances)} plates, {edge:.2f} m from collar to edge'))
    out.append(('no slivers at the rim', min(p['area_m2'] for p in every) >= 0.9*q['smallest_share']*whole, f"{min(p['area_m2'] for p in every)/whole:.2f} of a whole plate"))
    out.append(('a filling light enough exists for the drawn thickness', core_density_kg_m3(s) >= q['lightest_core_kg_m3'], f'{core_density_kg_m3(s):.1f} kg/m3'))
    return out


if __name__ == '__main__':
    from pathlib import Path
    import spec
    ship = spec.load(Path(__file__).resolve().parents[2])[0]
    for name, ok, detail in screen(ship):
        print('PASS' if ok else 'FAIL', name, detail)
    print('shapes', shape_count(ship), 'whole plate', round(whole_plate_area_m2(ship), 2), 'm2', round(whole_plate_mass_kg(ship), 1), 'kg')
