"""Triangles of the built ship along the spine from the refuge to the airlock, for placing.py and figures.py.

  /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --factory-startup --python lab/studies/spine-heart/export_ship.py -- SHIP.npz
"""
import json
import sys

import bpy
import numpy as np

ALONG_X_M = (72.0, 107.0)
WITHIN_RADIUS_M = 7.2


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


def near_the_spine(triangles):
    x, across = triangles[:, :, 0], triangles[:, :, 1:]
    return (x.max(1) > ALONG_X_M[0]) & (x.min(1) < ALONG_X_M[1]) & (across.max(1) > -WITHIN_RADIUS_M).all(1) & (across.min(1) < WITHIN_RADIUS_M).all(1)


triangles, parts, total = [], [], 0
for instance in bpy.context.evaluated_depsgraph_get().object_instances:
    if instance.object.type != 'MESH':
        continue
    box = np.array([list(c) + [1] for c in instance.object.bound_box]) @ np.array(instance.matrix_world).T
    if box[:, 0].max() < ALONG_X_M[0] or box[:, 0].min() > ALONG_X_M[1]:
        continue
    kept = world_triangles(instance)
    kept = kept[near_the_spine(kept)] if len(kept) else kept
    if len(kept):
        parts.append((instance.object.name, total, total + len(kept)))
        total += len(kept)
        triangles.append(kept)
    instance.object.to_mesh_clear()
np.savez(sys.argv[-1], triangles=np.concatenate(triangles), parts=json.dumps(parts))
print('exported', len(parts), 'parts', total, 'triangles')
