"""Surface construction of the EVA suit (build/eva_suit.py): smooth containing envelopes, limb sections rounded as gas-pressurised tubes
are, panels that lie on the soft layer and move with its skin weights and correctives, crisp region boundaries on the helmet, and boots.

Blender only; reads no Wayfarer data. Lengths are metres in the wearer's rest frame (+X left, -Y front, +Z up), angles are degrees.
"""
import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROW_M = .005
AZIMUTHS = 48


def smoothstep(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)


def containing_envelope(values, reach):
    """A smooth sequence that stays at or above `values`: a running maximum over `reach` neighbours, averaged over the same reach.
    The reach shrinks toward both ends, so the end values are kept."""
    n = len(values); span = [min(reach, i, n-1-i) for i in range(n)]
    top = [max(values[max(0, i-reach):i+reach+1]) if span[i] else values[i] for i in range(n)]
    return [max(values[i], sum(top[i-span[i]:i+span[i]+1])/(2*span[i]+1)) for i in range(n)]


def shoulder_profile(heights, widths, corner_m):
    """A fair outline over (height, width) points: up to the widest point it follows them, above it is convex, so the shell rounds over into
    the neck without a ledge. Corners are rounded over corner_m either way; it never cuts inside a point and keeps both end widths."""
    widest = max(range(len(widths)), key=lambda i: widths[i]); points = list(zip(heights, widths)); hull = points[:widest]; base = len(hull)
    for p in points[widest:]:
        while len(hull) > base+1 and (hull[-1][0]-hull[-2][0])*(p[1]-hull[-2][1])-(hull[-1][1]-hull[-2][1])*(p[0]-hull[-2][0]) >= 0:
            hull.pop()
        hull.append(p)
    def outline(h):
        (h0, w0), (h1, w1) = next((a, b) for a, b in zip(hull, hull[1:]) if h <= b[0]+1e-9); return w0+(w1-w0)*(h-h0)/(h1-h0)
    lo, hi = heights[0], heights[-1]; rounded = []
    for h in heights:
        reach = min(corner_m, h-lo, hi-h); rounded.append(sum(outline(h+reach*k/6)*(7-abs(k)) for k in range(-6, 7))/49)
    short = max(w-r for w, r in zip(widths, rounded)); lift = [short*min(1.0, (h-lo)/corner_m, (hi-h)/corner_m) for h in heights]
    return [max(w, r+q) for w, r, q in zip(widths, rounded, lift)]


def even_loop(points, count):
    """A closed loop resampled to `count` even steps and lightly faired; the first point is repeated at the end."""
    ring = [*points, points[0]]; at = [0.0]
    for a, b in zip(ring, ring[1:]):
        at.append(at[-1]+(b-a).length)
    out = []; k = 0
    for i in range(count):
        d = at[-1]*i/count
        while at[k+1] < d:
            k += 1
        out.append(ring[k].lerp(ring[k+1], (d-at[k])/max(1e-9, at[k+1]-at[k])))
    for _ in range(3):
        out = [(out[i-1]+out[i]*2+out[(i+1) % count])/4 for i in range(count)]
    return [*out, out[0]]


class LimbAxis:
    """The centre line of a two-bone limb, parameterised by the distance `s` from its middle joint (negative toward the body)."""

    def __init__(self, root, joint, end, tree, first_t, last_t, blend_m=.06):
        self.root, self.joint, self.end = root, joint, end
        self.upper_m = (joint-root).length; self.lower_m = (end-joint).length
        self.d_upper = (joint-root).normalized(); self.d_lower = (end-joint).normalized(); self.blend_m = blend_m
        self.s_min = -self.upper_m*(1-first_t); self.s_max = self.lower_m*last_t
        n = max(2, round((self.s_max-self.s_min)/ROW_M)); self.rows = [self.s_min+(self.s_max-self.s_min)*i/n for i in range(n+1)]
        self.offsets = [Vector() for _ in self.rows]
        for _ in range(3):
            shift = []
            for s in self.rows:
                c, t = self.centre(s), self.tangent(s); x, y = self.plane(t); hits = []
                for k in range(AZIMUTHS):
                    a = 2*math.pi*k/AZIMUTHS; d = x*math.cos(a)+y*math.sin(a); h = tree.ray_cast(c, d, .16); hits.append(d*(h[3] if h[0] else .08))
                shift.append(sum(hits, Vector())/len(hits)*1.6)
            for _ in range(12):
                shift = [shift[0]]+[(shift[i-1]+shift[i]*2+shift[i+1])/4 for i in range(1, len(shift)-1)]+[shift[-1]]
            self.offsets = [o+q for o, q in zip(self.offsets, shift)]

    def at_upper(self, t):
        return -self.upper_m*(1-t)

    def at_lower(self, t):
        return self.lower_m*t

    def row(self, s):
        return max(0.0, min(len(self.rows)-1.0, (s-self.s_min)/(self.s_max-self.s_min)*(len(self.rows)-1)))

    def between(self, table, s):
        f = self.row(s); i = min(int(f), len(table)-2); return table[i]*(1-(f-i))+table[i+1]*(f-i)

    def centre(self, s):
        return self.joint+(self.d_upper if s < 0 else self.d_lower)*s+self.between(self.offsets, s)

    def tangent(self, s):
        return self.d_upper.lerp(self.d_lower, smoothstep(.5+s/(2*self.blend_m))).normalized()

    @staticmethod
    def plane(tangent, face=Vector((0, -1, 0))):
        x = (face-tangent*face.dot(tangent)).normalized(); return x, tangent.cross(x)

    def locate(self, p):
        """(s, azimuth, radius) of a point: the station whose plane holds it."""
        along_upper = (p-self.joint).dot(self.d_upper); along_lower = (p-self.joint).dot(self.d_lower)
        s = along_upper if along_upper+along_lower < 0 else along_lower
        for _ in range(6):
            s = max(self.s_min-.2, min(self.s_max+.2, s+(p-self.centre(s)).dot(self.tangent(s))*.8))
        t = self.tangent(s); x, y = self.plane(t); q = p-self.centre(s); return s, math.atan2(q.dot(y), q.dot(x)), (q-t*q.dot(t)).length


def mesh_tree(o):
    return BVHTree.FromPolygons([v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])


def round_limb(outer, axis, bones, roundness, seats, limit_m=.022):
    """Swell a limb's soft layer toward the round section a pressurised sleeve takes, never inward; at each seat (s, half width) the
    section becomes a true circle for a bearing. Returns {s: seat radius}."""
    tree = mesh_tree(outer); grid = []
    for s in axis.rows:
        c = axis.centre(s); x, y = axis.plane(axis.tangent(s)); row = []
        for k in range(AZIMUTHS):
            a = 2*math.pi*k/AZIMUTHS; h = tree.ray_cast(c, x*math.cos(a)+y*math.sin(a), .16); row.append(h[3] if h[0] else None)
        known = [r for r in row if r] or [.05]; mean = sum(known)/len(known); grid.append([r or mean for r in row])
    mean = containing_envelope([sum(r)/AZIMUTHS for r in grid], 8)
    target = [[max(r, r+(m-r)*roundness) for r in row] for row, m in zip(grid, mean)]
    columns = [containing_envelope([row[k] for row in target], 5) for k in range(AZIMUTHS)]
    target = [[columns[k][i] for k in range(AZIMUTHS)] for i in range(len(grid))]
    for _ in range(4):
        target = [[max(row[k], (row[k-1]+2*row[k]+row[(k+1) % AZIMUTHS])/4) for k in range(AZIMUTHS)] for row in target]
    radii = {}
    for s_seat, half_m in seats:
        near = [i for i, s in enumerate(axis.rows) if abs(s-s_seat) <= half_m] or [round(axis.row(s_seat))]
        radii[s_seat] = R = max(max(target[i]) for i in near)+.0015
        for i, s in enumerate(axis.rows):
            w = 1-smoothstep((abs(s-s_seat)-half_m)/.035)
            target[i] = [r+(R-r)*w for r in target[i]]
    swell = [[t-r for t, r in zip(ta, ga)] for ta, ga in zip(target, grid)]
    index = {outer.vertex_groups[b].index for b in bones if b in outer.vertex_groups}
    bm = bmesh.new(); bm.from_mesh(outer.data); shapes = bm.verts.layers.shape.values(); deform = bm.verts.layers.deform.verify()
    for v in bm.verts:
        share = sum(w for g, w in v[deform].items() if g in index)
        if share < .02:
            continue
        s, az, r = axis.locate(v.co); ends = smoothstep((s-axis.s_min)/.03)*smoothstep((axis.s_max+.02-s)/.03)
        if ends <= 0 or r > .18:
            continue
        f = axis.row(s); i = min(int(f), len(swell)-2); a = (az/(2*math.pi) % 1.0)*AZIMUTHS; k = int(a) % AZIMUTHS; fa = a-int(a)
        d = sum(w*(swell[ii][k]*(1-fa)+swell[ii][(k+1) % AZIMUTHS]*fa) for ii, w in ((i, 1-(f-i)), (i+1, f-i)))
        q = v.co-axis.centre(s); t = axis.tangent(s); out = (q-t*q.dot(t)).normalized()*min(limit_m, d)*min(1.0, share)*ends
        v.co += out
        for layer in shapes:
            v[layer] = v[layer]+out
    bm.to_mesh(outer.data); bm.free(); outer.data.update()
    return radii


def relax_region(outer, body, weight_of, passes, least_m):
    """Fair the soft layer where weight_of(point) > 0 by neighbour averaging, keeping every vertex at least least_m outside the body."""
    skin = mesh_tree(body); bm = bmesh.new(); bm.from_mesh(outer.data); bm.verts.ensure_lookup_table(); shapes = bm.verts.layers.shape.values()
    weight = [weight_of(v.co) for v in bm.verts]; start = [v.co.copy() for v in bm.verts]; pos = [c.copy() for c in start]
    ring = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]; active = [i for i, w in enumerate(weight) if w > 0 and ring[i]]
    for _ in range(passes):
        new = pos[:]
        for i in active:
            q = pos[i].lerp(sum((pos[j] for j in ring[i]), Vector())/len(ring[i]), .5*weight[i])
            near, normal, _, _ = skin.find_nearest(q); short = least_m-(q-near).dot(normal); new[i] = q+normal*short if short > 0 else q
        pos = new
    for v in bm.verts:
        d = pos[v.index]-start[v.index]; v.co += d
        for layer in shapes:
            v[layer] = v[layer]+d
    bm.to_mesh(outer.data); bm.free(); outer.data.update()


class SoftSkin:
    """A snapshot of the finished soft layer that panels are laid on. A panel is one sheet whose rim is sunk into the fabric; it takes the
    fabric's skin weights and corrective shapes at every point, so it bends with the limb instead of floating over it."""

    def __init__(self, outer):
        me = outer.data; me.calc_loop_triangles(); self.co = [v.co.copy() for v in me.vertices]; self.normal = [v.normal.copy() for v in me.vertices]
        self.tris = [tuple(t.vertices) for t in me.loop_triangles]; self.tree = BVHTree.FromPolygons(self.co, self.tris)
        self.weights = [{g.group: g.weight for g in v.groups} for v in me.vertices]
        keys = me.shape_keys.key_blocks if me.shape_keys else []
        self.shapes = {k.name: [k.data[i].co-me.vertices[i].co for i in range(len(self.co))] for k in keys}
        self.verts = []; self.faces = []

    def sample(self, origin, direction, far=.20):
        hit = self.tree.ray_cast(origin, direction, far)
        if hit[0] is None:
            hit = self.tree.find_nearest(origin+direction*.06)
        return self.blend(hit[0], hit[2])

    def nearest(self, point):
        p, _, face, _ = self.tree.find_nearest(point); return self.blend(p, face)

    def blend(self, p, face):
        """Point, normal, skin weights and corrective offsets of the soft layer at p on triangle `face`."""
        tri = self.tris[face]; a, b, c = (self.co[i] for i in tri)
        n = (b-a).cross(c-a); area = max(1e-12, n.dot(n)); u = max(0.0, (b-p).cross(c-p).dot(n)/area); v = max(0.0, (c-p).cross(a-p).dot(n)/area)
        share = (u, v, max(0.0, 1-u-v)); total = sum(share); share = [x/total for x in share]
        weights = {}
        for i, x in zip(tri, share):
            for g, w in self.weights[i].items():
                weights[g] = weights.get(g, 0.0)+w*x
        shapes = {k: sum((d[i]*x for i, x in zip(tri, share)), Vector()) for k, d in self.shapes.items()}
        return p, sum((self.normal[i]*x for i, x in zip(tri, share)), Vector()).normalized(), weights, shapes

    def add(self, points, faces, materials):
        base = len(self.verts); self.verts += points
        self.faces += [(tuple(base+i for i in f), m) for f, m in zip(faces, materials)]

    def plate(self, axis, s0, s1, face, half_arc_deg, lift_m, material, nu=16, nv=12, corner=5.0, rim_m=.004, under=None, sunk_m=.0015):
        """A rounded plate on a limb from s0 to s1, half_arc_deg either side of the direction `face`; `under(s)` is what it lies over."""
        mid, half = (s0+s1)/2, (s1-s0)/2; points = []
        radius = self.tree.ray_cast(axis.centre(mid), axis.plane(axis.tangent(mid), face)[0], .2)[3] or .06
        def stations(n, half_m):
            e = min(.45, rim_m/half_m); inner = [-(1-e)+2*(1-e)*i/(n-2) for i in range(n-1)]; return [-1.0]+inner+[1.0]
        us, vs = stations(nu, math.radians(half_arc_deg)*radius), stations(nv, half)
        for v in vs:
            for u in us:
                m = max(abs(u), abs(v)); k = m/max(1e-9, (abs(u)**corner+abs(v)**corner)**(1/corner)); s = mid+half*v*k; a = math.radians(half_arc_deg)*u*k
                t = axis.tangent(s); x, y = axis.plane(t, face); d = x*math.cos(a)+y*math.sin(a)
                p, n, weights, shapes = self.sample(axis.centre(s), d)
                lift = -sunk_m if m >= 1 else lift_m+(under(s) if under else 0.0)
                points.append((p+(n+d).normalized()*lift, weights, shapes))
        w = len(us); self.add(points, [(j*w+i, j*w+i+1, (j+1)*w+i+1, (j+1)*w+i) for j in range(len(vs)-1) for i in range(w-1)], [material]*((len(vs)-1)*(w-1)))

    def sleeve(self, axis, s0, s1, lift, material, rows, columns=40, near=None):
        """A closed band round a limb; lift(f) and material(f) give the height and the material key along it (f = 0..1), both ends sunk.
        near(azimuth) may move the band's two ends per direction."""
        points = []
        for j in range(rows+1):
            f = 0.0 if j == 0 else 1.0 if j == rows else (j-1)/(rows-2); wall = .0008 if j == 0 else -.0008 if j == rows else 0.0
            for i in range(columns):
                a = 2*math.pi*i/columns; e0, e1 = near(a) if near else (s0, s1); s = e0+(e1-e0)*f-wall; x, y = axis.plane(axis.tangent(s))
                d = x*math.cos(a)+y*math.sin(a); p, n, weights, shapes = self.sample(axis.centre(s), d)
                points.append((p+(n+d).normalized()*(-.0035 if j in (0, rows) else lift(f)), weights, shapes))
        faces = [(j*columns+i, j*columns+(i+1) % columns, (j+1)*columns+(i+1) % columns, (j+1)*columns+i) for j in range(rows) for i in range(columns)]
        self.add(points, faces, [material(min(1-1e-6, max(1e-6, (j-.5)/(rows-2)))) for j in range(rows) for _ in range(columns)])

    def attach(self, outer, materials):
        """Append every panel to the soft layer's mesh, with weights, corrective shapes and materials."""
        me = outer.data; slot = {}
        for key in dict.fromkeys(m for _, m in self.faces):
            if materials[key].name not in [m.name for m in me.materials]:
                me.materials.append(materials[key])
            slot[key] = [m.name for m in me.materials].index(materials[key].name)
        bm = bmesh.new(); bm.from_mesh(me); deform = bm.verts.layers.deform.verify(); colour = bm.verts.layers.float_color.get('wf_zone')
        layers = bm.verts.layers.shape; made = []
        for p, weights, shapes in self.verts:
            v = bm.verts.new(p); made.append(v); top = sorted(weights.items(), key=lambda x: -x[1])[:8]
            for g, w in top:
                if w > 1e-4:
                    v[deform][g] = w
            for name in layers.keys():
                v[layers[name]] = p+shapes.get(name, Vector())
            if colour:
                v[colour] = (*self.base_colour, 1.0)
        for ids, key in self.faces:
            f = bm.faces.new([made[i] for i in ids]); f.material_index = slot[key]; f.smooth = True
        bm.to_mesh(me); bm.free(); me.update()
        return dict(verts=len(self.verts), faces=len(self.faces))

    base_colour = (1.0, 1.0, 1.0)


def ribs(count, height_m, base_m=.0012):
    """Convolute folds along a sleeve (f = 0..1): `count` rounded ridges."""
    return lambda f: base_m+height_m*math.sin(math.pi*((f*count) % 1.0))**.8


def rib_material(count, ridge, valley, share=.52):
    return lambda f: ridge if abs((f*count) % 1.0-.5) < share/2 else valley


def split_by_field(verts, faces, kind, only, field, move, inside, snap=.22):
    """Cut the faces whose kind is in `only` along field(co) = 0 and name the negative side `inside`. Edge crossings are shared, so the
    boundary is one clean curve; a vertex closer than `snap` of an edge to it is moved onto it by move(co)."""
    value = {}
    def val(i):
        if i not in value:
            value[i] = field(verts[i])
        return value[i]
    todo = [k for k, name in enumerate(kind) if name in only]
    for k in todo:
        f = faces[k]
        for a, b in zip(f, f[1:]+f[:1]):
            va, vb = val(a), val(b)
            if va*vb < 0:
                t = va/(va-vb)
                if t < snap or t > 1-snap:
                    i = a if t < snap else b; verts[i] = move(verts[i]); value[i] = 0.0
    cuts = {}
    def crossing(a, b):
        key = (min(a, b), max(a, b))
        if key not in cuts:
            lo, hi = (a, b) if val(a) < 0 else (b, a); p, q = verts[lo], verts[hi]
            for _ in range(24):
                m = (p+q)/2
                if field(m) < 0:
                    p = m
                else:
                    q = m
            verts.append(move((p+q)/2)); value[len(verts)-1] = 0.0; cuts[key] = len(verts)-1
        return cuts[key]
    for k in todo:
        f = faces[k]; signs = [val(i) for i in f]
        if all(s >= 0 for s in signs):
            continue
        if all(s <= 0 for s in signs):
            kind[k] = inside; continue
        neg, pos = [], []
        for a, b in zip(f, f[1:]+f[:1]):
            if val(a) <= 0:
                neg.append(a)
            if val(a) >= 0:
                pos.append(a)
            if val(a)*val(b) < 0:
                c = crossing(a, b); neg.append(c); pos.append(c)
        if len(neg) < 3 or len(pos) < 3:
            kind[k] = inside if len(neg) >= 3 else kind[k]; continue
        outside = kind[k]; faces[k] = tuple(neg); kind[k] = inside; faces.append(tuple(pos)); kind.append(outside)


def smooth_boot(name, hulls, floor_z, sole_m, axis, top_s, materials, upper, body, least_m, voxel_m=.006, triangles=2600):
    """One boot from overlapping convex point sets (slices along the foot, and the shaft): fused, faired, with a flat sole and an open
    shaft top, at least least_m outside the body.
    materials: shell, sole, and the shaft above the plane `upper` (point, normal)."""
    bm = bmesh.new()
    for points in hulls:
        made = [bm.verts.new(p) for p in points]; bmesh.ops.convex_hull(bm, input=made)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    fuse = o.modifiers.new('Fuse', 'REMESH'); fuse.mode = 'VOXEL'; fuse.voxel_size = voxel_m
    fair = o.modifiers.new('Fair', 'SMOOTH'); fair.factor = .5; fair.iterations = 24
    thin = o.modifiers.new('Thin', 'DECIMATE'); bpy.context.view_layer.update()
    count = sum(len(p.vertices)-2 for p in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons); thin.ratio = min(1.0, triangles/max(1, count))
    baked = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = baked; bpy.data.meshes.remove(me); baked.name = name
    bm = bmesh.new(); bm.from_mesh(baked); bm.normal_update(); skin = mesh_tree(body)
    for v in bm.verts:
        near, normal, _, _ = skin.find_nearest(v.co); short = least_m-(v.co-near).dot(normal)
        if short > 0:
            v.co += normal*short
        if v.co.z < floor_z+.010 or v.normal.z < -.8 and v.co.z < floor_z+.025:
            v.co.z = floor_z
    bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, 0, floor_z+sole_m), plane_no=(0, 0, 1))
    bm.normal_update()
    welt = {v: v.normal.copy() for v in bm.verts if v.co.z < floor_z+sole_m-1e-5}
    for v, n in welt.items():
        flat = Vector((n.x, n.y, 0)); v.co += flat*.003 if flat.length > .3 else Vector()
    whole = lambda: [*bm.verts, *bm.edges, *bm.faces]
    bmesh.ops.bisect_plane(bm, geom=whole(), plane_co=axis.centre(top_s-.004), plane_no=-axis.tangent(top_s), clear_outer=True)
    bmesh.ops.bisect_plane(bm, geom=whole(), plane_co=upper[0], plane_no=upper[1])
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bm.to_mesh(baked); bm.free(); baked.materials.clear()
    for m in materials:
        baked.materials.append(m)
    for p in baked.polygons:
        p.use_smooth = True; p.material_index = 1 if p.center.z < floor_z+sole_m-1e-4 else 2 if (p.center-upper[0]).dot(upper[1]) > 0 else 0
    return o


def raised_patch(name, place, lift_m, material, nu=12, nv=8, corner=5.0, rim=.06, sunk_m=.0012):
    """A rounded cover on a rigid shell: place(u, v) gives the shell's point and normal over -1..1; the rim is sunk into the shell."""
    points = []; inner = lambda n: [-1.0]+[-(1-rim)+2*(1-rim)*i/(n-2) for i in range(n-1)]+[1.0]; us, vs = inner(nu), inner(nv)
    for v in vs:
        for u in us:
            m = max(abs(u), abs(v)); k = m/max(1e-9, (abs(u)**corner+abs(v)**corner)**(1/corner)); p, n = place(u*k, v*k)
            points.append(p+n*(-sunk_m if m >= 1 else lift_m))
    w = len(us); me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in points], [], [(j*w+i, j*w+i+1, (j+1)*w+i+1, (j+1)*w+i) for j in range(len(vs)-1) for i in range(w-1)]); me.update()
    centre = place(0, 0)[1]
    if me.polygons[len(me.polygons)//2].normal.dot(centre) < 0:
        me.flip_normals()
    me.materials.append(material); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for p in me.polygons:
        p.use_smooth = True
    return o
