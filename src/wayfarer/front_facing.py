"""Bumper plates of the far front layer on the steep shield (issue 91): whole and rim-trimmed hexagons over the lance field, and a band of plain
sector plates between the gun doors out to the rim guard. Pure geometry; forward_shield.bumper_plates returns these on the steep cone."""
import math
import forward_shield as fsh

BAND_PLATES_PER_BAY = 4
SMALLEST_TRIMMED_SHARE = 0.12
ARC_STEP_M = 1.3


def port_gap_m(s):
    return s['forward_shield']['gun_doors']['plate_gap_to_port_m']


def field_radius_m(s):
    """Outer radius of the hexagon field: a joint inside the beam ports."""
    return fsh.crown_ports(s)[0]['r0']-port_gap_m(s)


def clip_to_circle(polygon, radius):
    """A convex (y, z) polygon trimmed to a circle about the origin; the trimmed edge follows the arc."""
    out = []; n = len(polygon)
    for i in range(n):
        a, b = polygon[i], polygon[(i+1) % n]
        if math.hypot(*a) <= radius:
            out.append(a)
        d = (b[0]-a[0], b[1]-a[1]); A = d[0]**2+d[1]**2; B = 2*(a[0]*d[0]+a[1]*d[1]); C = a[0]**2+a[1]**2-radius**2; disc = B*B-4*A*C
        if disc > 0:
            out += [(a[0]+u*d[0], a[1]+u*d[1]) for u in sorted(((-B-math.sqrt(disc))/2/A, (-B+math.sqrt(disc))/2/A)) if 0 < u < 1]
    full = []
    for a, b in zip(out, out[1:]+out[:1]):
        full.append(a)
        if min(math.hypot(*a), math.hypot(*b)) > radius-1e-6:
            t0 = math.atan2(a[1], a[0]); dt = math.remainder(math.atan2(b[1], b[0])-t0, 2*math.pi); k = max(1, math.ceil(abs(dt)*radius/ARC_STEP_M))
            full += [(radius*math.cos(t0+dt*i/k), radius*math.sin(t0+dt*i/k)) for i in range(1, k)]
    return full


def area(polygon):
    return 0.5*sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(polygon, polygon[1:]+polygon[:1]))


def centroid(polygon):
    return tuple(sum(p[i] for p in polygon)/len(polygon) for i in (0, 1))


def sector_index(s, y, z):
    n = fsh.prototype(s)['crown_bay_count']; phase = fsh.crown(s)['bays'][0]['azimuth']
    return int(math.floor(((math.atan2(z, y)-phase)/(2*math.pi/n))+.5)) % n+1


def plates(s):
    return hexagon_field(s)+rim_band(s)


def hexagon_field(s):
    b = fsh.bumper(s); a = b['plate_side_m']; side = a-b['plate_gap_m']/fsh.SQRT3; limit = field_radius_m(s); whole = area(fsh.hexagon(side)); out = []
    keep = [k for k in fsh.bumper_keepouts(s) if k[0] != 'crown']; reach = int(limit/(1.5*a))+2
    for q in range(-reach, reach+1):
        for r in range(-2*reach, 2*reach+1):
            cy, cz = fsh._hex_lattice_centre(a, q, r)
            if math.hypot(cy, cz) > limit+a:
                continue
            outline = clip_to_circle(fsh.hexagon(side, cy, cz), limit)
            if len(outline) < 3 or area(outline) < SMALLEST_TRIMMED_SHARE*whole or any(fsh.polygon_gap(outline, k[2]) < b['closeout_m'] for k in keep):
                continue
            y, z = centroid(outline)
            out.append(dict(q=q, r=r, y=y, z=z, cell_y=cy, cell_z=cz, radius=math.hypot(y, z), outline=outline, sector=sector_index(s, y, z), band=False))
    return out


def rim_band(s):
    """Sector plates between neighbouring beam ports, from the hexagon field to the rim guard."""
    b = fsh.bumper(s); ports = fsh.crown_ports(s); joint = b['plate_gap_m']; r0 = field_radius_m(s)+joint; r1 = b['rim_guard_inner_radius_m']-joint; out = []; pitch = 2*math.pi/len(ports)
    for i, port in enumerate(ports):
        def arc(r, k):
            """Points of plate k's edge at radius r: the end plates run parallel to the port sides, the joints between plates are radial."""
            port_side = math.asin((port['width']/2+port_gap_m(s))/r); step = (pitch-2*port_side)/BAND_PLATES_PER_BAY
            lo = port['azimuth']+port_side+k*step+(joint/2/r if k else 0); hi = port['azimuth']+port_side+(k+1)*step-(joint/2/r if k < BAND_PLATES_PER_BAY-1 else 0)
            n = max(1, math.ceil((hi-lo)*r1/ARC_STEP_M))
            return [(r*math.cos(lo+(hi-lo)*j/n), r*math.sin(lo+(hi-lo)*j/n)) for j in range(n+1)]
        for k in range(BAND_PLATES_PER_BAY):
            outline = arc(r1, k)+arc(r0, k)[::-1]; y, z = centroid(outline)
            out.append(dict(q=1000+i, r=k, y=y, z=z, radius=math.hypot(y, z), outline=outline, sector=sector_index(s, y, z), band=True))
    return out


SKIN_RIBBON_M = 0.03
SKIN_LIFT_M = 0.004


def sensor_skin_mesh(s, plate):
    """The sensor film's conductors on one plate: a ribbon along every edge and one from the middle to every corner, just proud of the plate."""
    b = fsh.bumper(s); cy, cz = plate['y'], plate['z']; vs, fs = [], []
    at = lambda y, z: (fsh.layer_front_at(s, math.hypot(y, z))+b['plate_thickness_m']+SKIN_LIFT_M, y, z)
    corners = []
    for y, z in plate['outline']:
        d = math.hypot(y-cy, z-cz); k = max(0.0, 1-2.2*b['plate_bevel_m']/d); corners.append((cy+(y-cy)*k, cz+(z-cz)*k))
    def ribbon(a, e):
        dy, dz = e[0]-a[0], e[1]-a[1]; d = math.hypot(dy, dz); ny, nz = -dz/d*SKIN_RIBBON_M/2, dy/d*SKIN_RIBBON_M/2; o = len(vs)
        vs.extend(at(p[0]+k*ny, p[1]+k*nz) for p, k in ((a, -1), (e, -1), (e, 1), (a, 1))); fs.append((o, o+1, o+2, o+3))
    for a, e in zip(corners, corners[1:]+corners[:1]):
        ribbon(a, e); ribbon((cy, cz), a)
    return vs, fs


def plate_mesh(s, plate):
    """Bottom outline on the layer, a short edge, a bevel to the inset top; a fan from the centre keeps the top on the cone."""
    b = fsh.bumper(s); rim = plate['outline']; n = len(rim); cy, cz = plate['y'], plate['z']; bevel = b['plate_bevel_m']; vs = []
    inset = []
    for y, z in rim:
        d = math.hypot(y-cy, z-cz); k = max(0.0, 1-1.15*bevel/d); inset.append((cy+(y-cy)*k, cz+(z-cz)*k))
    for ring, dx in ((rim, 0.0), (rim, b['plate_edge_m']), (inset, b['plate_thickness_m'])):
        vs += [(fsh.layer_front_at(s, math.hypot(y, z))+dx, y, z) for y, z in ring]
    vs.append((fsh.layer_front_at(s, math.hypot(cy, cz))+b['plate_thickness_m'], cy, cz))
    fs = [(o+i, o+(i+1) % n, o+n+(i+1) % n, o+n+i) for o in (0, n) for i in range(n)]
    return vs, fs+[(2*n+i, 2*n+(i+1) % n, 3*n) for i in range(n)]
