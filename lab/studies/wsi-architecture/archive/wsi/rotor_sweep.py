"""WSI-P26 full-revolution swept-volume clearance at the habitat hubs.

A body turning about the ship axis (+X) sweeps exactly the solid of revolution of its (x, r) footprint, so a stationary part clears the
rotating set over the whole cycle iff its own (x, r) footprint, grown by the allowance, misses the rotating footprint. Both footprints are
rasterized on a 0.05 m grid from the evaluated meshes (triangles split to <= 0.4 m, each piece covered by its x range and exact radial
range). Rotating parts are those whose evaluated vertices move between frames 1 and 46 (rings turn); everything else near the hubs is
stationary. Static walkthroughs and the inspection's quarter-turn samples do not establish this.

Region: x 58-90 m, r < 12.5 m (parts reaching inside it; triangles wholly outside are skipped).

Allowance (PROTOTYPE, added to every stationary footprint): structural deflection of the ring hub under spin and thrust 0.05 m,
bearing radial and axial play 0.03 m, manufacturing and assembly 0.02 m: 0.10 m.

    /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python work/wayfarer-systems-integration/wsi/rotor_sweep.py -- out.json
"""
import json
import math
import sys
from pathlib import Path

import bpy

ALLOW = float(__import__("os").environ.get("WF_SWEEP_ALLOW", "0.10"))
CELL = 0.05
X0, X1, RMAX = 58.0, 90.0, 12.5      # the hub region: crew tubes, spokes, drums, couplings (the ring rims and the collar are checked by the inspection's rotor sweep)
OUT = Path(sys.argv[sys.argv.index('--')+1])
# Designed running gaps (reported apart, never hidden): the hub bearing, motor, power, data and touchdown stators against their own rotors
# (15-30 mm bearing clearances by design, below one raster cell plus the allowance).
from fnmatch import fnmatch
DESIGNED = [('Hub?_*_S?', 'Hub?_*_Rotor', 'hub stator/rotor pair: designed bearing running gap')]
SKIP = {'scale_reference', 'hull_envelope', 'annotation', 'sweep_proxy', 'body_proxy'}


def meshes(frame):
    bpy.context.scene.frame_set(frame); out = {}
    for it in bpy.context.evaluated_depsgraph_get().object_instances:
        o = it.object
        if o.type != 'MESH' or o.get('kind') in SKIP or o.hide_render or o.name.startswith(('WSI_', 'PROXY', 'SIM_')):
            continue
        mw = it.matrix_world.copy(); me = o.to_mesh()
        if me and me.polygons:
            v = [tuple(mw @ q.co) for q in me.vertices]
            if max(p[0] for p in v) >= X0 and min(p[0] for p in v) <= X1 and min(math.hypot(p[1], p[2]) for p in v) < RMAX:
                tris = []
                for lt in me.loop_triangles if me.loop_triangles else []:
                    tris.append(tuple(lt.vertices))
                if not tris:
                    me.calc_loop_triangles(); tris = [tuple(lt.vertices) for lt in me.loop_triangles]
                key = o.name
                while key in out:
                    key += "'"
                out[key] = (v, tris, o.get('kind', ''))
        o.to_mesh_clear()
    return out


def seg_r(a, b):
    """Radial range of a straight segment about the x axis."""
    ya, za, yb, zb = a[1], a[2], b[1], b[2]; dy, dz = yb-ya, zb-za; L2 = dy*dy+dz*dz
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, -(ya*dy+za*dz)/L2))
    return math.hypot(ya+t*dy, za+t*dz)


def tri_cells(a, b, c, cells, grow=0.0):
    e = max(math.dist(a, b), math.dist(b, c), math.dist(c, a))
    if e > 0.4:
        ab = tuple((a[i]+b[i])/2 for i in range(3)); bc = tuple((b[i]+c[i])/2 for i in range(3)); ca = tuple((c[i]+a[i])/2 for i in range(3))
        for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)):
            tri_cells(*t, cells, grow)
        return
    xs = (a[0], b[0], c[0]); rs = [math.hypot(p[1], p[2]) for p in (a, b, c)]
    rlo = min(seg_r(a, b), seg_r(b, c), seg_r(c, a)); rhi = max(rs)
    i0 = int((min(xs)-grow-X0)/CELL); i1 = int((max(xs)+grow-X0)/CELL); j0 = max(0, int((rlo-grow)/CELL)); j1 = int((rhi+grow)/CELL)
    for i in range(i0, i1+1):
        for j in range(j0, j1+1):
            cells.add((i, j))


def footprint(v, tris, grow=0.0):
    cells = set(); rv = [math.hypot(p[1], p[2]) for p in v]
    for t in tris:
        if min(rv[t[0]], rv[t[1]], rv[t[2]]) > RMAX+0.5:
            continue          # wholly outside the hub region
        tri_cells(v[t[0]], v[t[1]], v[t[2]], cells, grow)
    return cells


A = meshes(1); B = meshes(46)
rot = {n for n in A if n in B and any(math.dist(p, q) > 1e-4 for p, q in zip(A[n][0][:200], B[n][0][:200]))}
ring = lambda n: 1 if A[n][0][0][0] < 74.0 else 2        # ring A hub near x 71, ring B near x 77
sweep = {1: set(), 2: set()}; owners = {1: {}, 2: {}}
for n in sorted(rot):
    v, t, _ = A[n]; c = footprint(v, t); sweep[ring(n)] |= c
    for q in c:
        owners[ring(n)].setdefault(q, n)
rows, designed = [], []
for n, (v, t, kind) in sorted(A.items()):
    if n in rot:
        continue
    r_min = min(math.hypot(p[1], p[2]) for p in v); xs = [p[0] for p in v]
    if max(xs) < 64 or min(xs) > 82:
        continue
    fp = footprint(v, t, ALLOW)
    for j in (1, 2):
        hit = fp & sweep[j]
        if hit:
            by = {}
            for q in hit:
                by[owners[j][q]] = by.get(owners[j][q], 0)+1
            xr = [(X0+q[0]*CELL, q[1]*CELL) for q in hit]
            row = dict(stationary=n, kind=kind, ring='AB'[j-1], cells=len(hit), rotating=sorted(by, key=by.get, reverse=True)[:6],
                       x=[round(min(p[0] for p in xr), 2), round(max(p[0] for p in xr), 2)], r=[round(min(p[1] for p in xr), 2), round(max(p[1] for p in xr), 2)])
            d = next((d for d in DESIGNED if fnmatch(n, d[0]) and all(fnmatch(o, d[1]) for o in by)), None)
            (designed.append(dict(row, designed=d[2])) if d else rows.append(row))
occ = {}
for j in (1, 2):          # rotating occupancy per x column (0.05 m): radial intervals swept, for placing stationary parts
    cols = {}
    for i, k in sweep[j]:
        cols.setdefault(i, []).append(k)
    for i, ks in cols.items():
        ks.sort(); iv = [[ks[0], ks[0]]]
        for k in ks[1:]:
            if k == iv[-1][1]+1:
                iv[-1][1] = k
            else:
                iv.append([k, k])
        occ.setdefault(round(X0+i*CELL, 2), []).extend([round(a*CELL, 2), round((b+1)*CELL, 2), 'AB'[j-1]] for a, b in iv)
OUT.write_text(json.dumps(dict(allowance_m=ALLOW, cell_m=CELL, rotating=len(rot), conflicts=rows, designed=designed, occupancy={str(k): occ[k] for k in sorted(occ)}), indent=1))
print('WF_ROTOR_SWEEP rotating', len(rot), 'conflicts', len(rows), 'designed', len(designed), OUT)
