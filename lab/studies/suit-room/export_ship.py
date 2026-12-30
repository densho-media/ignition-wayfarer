"""Triangles of the built ship around the collar and the ring bay at 60 degrees, for siting.py and ring_exit.py.

  /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --factory-startup --python lab/studies/suit-room/export_ship.py -- OUT.npz
"""
import json
import sys

import bpy
import numpy as np

COLLAR_X_M = (94.0, 112.0)
COLLAR_RADIUS_M = 7.0
RING_X_M = (60.0, 74.0)
RING_RADIUS_M = (18.0, 29.5)


def wanted(triangles):
    x, r = triangles[:, :, 0], np.hypot(triangles[:, :, 1], triangles[:, :, 2])
    in_x = lambda limits: (x.max(1) > limits[0]) & (x.min(1) < limits[1])
    collar = in_x(COLLAR_X_M) & (r.min(1) < COLLAR_RADIUS_M + 6)
    return collar | (in_x(RING_X_M) & (r.max(1) > RING_RADIUS_M[0]) & (r.min(1) < RING_RADIUS_M[1]))


def world_triangles(instance):
    mesh = instance.object.to_mesh()
    if not mesh or not mesh.polygons:
        return np.empty((0, 3, 3))
    mesh.calc_loop_triangles()
    verts = np.empty(len(mesh.vertices)*3)
    mesh.vertices.foreach_get('co', verts)
    corners = np.empty(len(mesh.loop_triangles)*3, dtype=np.int64)
    mesh.loop_triangles.foreach_get('vertices', corners)
    matrix = np.array(instance.matrix_world)
    return (verts.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3])[corners.reshape(-1, 3)]


triangles, parts, total = [], [], 0
for instance in bpy.context.evaluated_depsgraph_get().object_instances:
    if instance.object.type != 'MESH':
        continue
    box = np.array([list(c) + [1] for c in instance.object.bound_box]) @ np.array(instance.matrix_world).T
    if box[:, 0].max() < RING_X_M[0] or box[:, 0].min() > COLLAR_X_M[1]:
        continue
    kept = world_triangles(instance)
    kept = kept[wanted(kept)] if len(kept) else kept
    if len(kept):
        parts.append((instance.object.name, total, total + len(kept)))
        total += len(kept)
        triangles.append(kept)
    instance.object.to_mesh_clear()
np.savez(sys.argv[-1], triangles=np.concatenate(triangles), parts=json.dumps(parts))
print('exported', len(parts), 'parts', total, 'triangles')
