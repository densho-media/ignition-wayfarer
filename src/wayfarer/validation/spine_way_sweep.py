"""Sweeps the refuge's exits in the built ship: whether a suited, a carried and a helping person get through, and whether each door swings free.

    blender -b assets/wayfarer/WF_WAYFARER_001.blend --python src/wayfarer/validation/spine_way_sweep.py -- <result.json>

Needs a ship built with the switches of data/spine_ways.toml on. A body is a stiff capsule that stays in one plane through the ship's axis and may
travel and tilt in it; the search finds the way with the most room. Sampled, not a proof of continuous movement.
"""
import heapq
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'src/wayfarer/build')]
import crew_transfer as ct
import hull_geometry
import spec
import spine_ways as ways
from common import revolve_mesh

CELL_M, STEP_M, STEP_DEG = 0.02, 0.04, 3.0
NEIGHBOURS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (1, 1, 0), (-1, -1, 0), (1, -1, 0), (-1, 1, 0)]
PEOPLE = {'scale_reference'}
SWING_STEPS = 24


def set_controls(door, **values):
    control = bpy.data.objects[f'SPINE_WAY_{door.upper()}_CTRL']
    for name, value in values.items():
        control[name] = float(value)
    control.update_tag()
    for obj in bpy.data.objects:
        if obj.name.startswith('Spine_Way_') and obj.name.endswith('_Hinge'):
            obj.update_tag()


def open_only(*doors):
    for door in ways.doors(SHIP):
        set_controls(door, open=door in doors)


def surfaces(low_x, high_x, reach_m, leave_out=()):
    out = []
    for instance in bpy.context.evaluated_depsgraph_get().object_instances:
        obj = instance.object
        if obj.type not in {'MESH', 'CURVE'} or obj.get('kind') in PEOPLE or obj.name in leave_out:
            continue
        corners = [instance.matrix_world @ Vector(c) for c in obj.bound_box]
        if min(c.x for c in corners) > high_x or max(c.x for c in corners) < low_x or min(c.y for c in corners) > reach_m or max(c.y for c in corners) < -reach_m \
                or min(c.z for c in corners) > reach_m or max(c.z for c in corners) < -reach_m:
            continue
        data = obj.to_mesh()
        vertices, faces = [instance.matrix_world @ v.co for v in data.vertices], [tuple(p.vertices) for p in data.polygons]
        obj.to_mesh_clear()
        if faces:
            out.append((obj.name, vertices, faces))
    return out


def joined(records):
    vertices, faces, owner = [], [], []
    for name, vs, fs in records:
        shift = len(vertices)
        vertices += vs
        faces += [tuple(i+shift for i in f) for f in fs]
        owner += [name]*len(fs)
    return BVHTree.FromPolygons(vertices, faces), owner


def capsule_points(body):
    half = (body['length_m']-body['round_m'])/2
    return np.linspace(-half, half, max(2, math.ceil(2*half/0.12)+1)), body['round_m']/2


class Plane:
    """The free room in one plane through the ship's axis, as the distance of every cell to the nearest surface."""
    def __init__(self, tree, azimuth, low, high, aside_m):
        self.azimuth, self.low, self.aside = azimuth, low, aside_m
        self.shape = tuple(math.ceil((b-a)/CELL_M)+1 for a, b in zip(low, high))
        self.room = np.array([[tree.find_nearest(Vector(ways.at(azimuth, low[0]+i*CELL_M, low[1]+j*CELL_M, aside_m)))[3] for j in range(self.shape[1])] for i in range(self.shape[0])])
        self.size = tuple(int((b-a)/STEP_M)+1 for a, b in zip(low, high))

    def margins(self, body, tilts_deg):
        points, radius = capsule_points(body)
        x, out = np.meshgrid(self.low[0]+STEP_M*np.arange(self.size[0]), self.low[1]+STEP_M*np.arange(self.size[1]), indexing='ij')
        grid = np.full((*self.size, len(tilts_deg)), 9.0)
        for k, tilt in enumerate(np.radians(tilts_deg)):
            for t in points:
                i, j = (x+t*math.cos(tilt)-self.low[0])/CELL_M, (out+t*math.sin(tilt)-self.low[1])/CELL_M
                near = np.where((i < 0) | (j < 0) | (i >= self.shape[0]-1) | (j >= self.shape[1]-1), 0.0, self._between(i, j))
                grid[:, :, k] = np.minimum(grid[:, :, k], near)
        return grid-radius

    def _between(self, i, j):
        i, j = np.clip(i, 0, self.shape[0]-1.001), np.clip(j, 0, self.shape[1]-1.001)
        a, b = i.astype(int), j.astype(int)
        u, v, r = i-a, j-b, self.room
        return (1-u)*(1-v)*r[a, b]+u*(1-v)*r[a+1, b]+(1-u)*v*r[a, b+1]+u*v*r[a+1, b+1]

    def widest(self, body, tilts_deg, start, end):
        """The way from start to end whose narrowest pose has the most room; poses are (x, out, tilt in degrees)."""
        grid = self.margins(body, tilts_deg)
        cell = lambda p: (round((p[0]-self.low[0])/STEP_M), round((p[1]-self.low[1])/STEP_M), int(np.abs(tilts_deg-p[2]).argmin()))
        first, last = cell(start), cell(end)
        came, queue = {first: None}, [(-grid[first], first)]
        narrowest = math.inf
        while queue:
            margin, here = heapq.heappop(queue)
            narrowest = min(narrowest, -margin)
            if here == last:
                break
            for step in NEIGHBOURS:
                there = tuple(a+b for a, b in zip(here, step))
                if there in came or any(c < 0 or c >= n for c, n in zip(there, grid.shape)):
                    continue
                came[there] = here
                heapq.heappush(queue, (-grid[there], there))
        way = []
        while here is not None:
            way.append((here, grid[here]))
            here = came[here]
        return narrowest, [(self.low[0]+i*STEP_M, self.low[1]+j*STEP_M, float(tilts_deg[k]), float(m)) for (i, j, k), m in reversed(way)]

    def touches(self, tree, owner, body, pose):
        points, _ = capsule_points(body)
        tilt = math.radians(pose[2])
        hits = [tree.find_nearest(Vector(ways.at(self.azimuth, pose[0]+t*math.cos(tilt), pose[1]+t*math.sin(tilt), self.aside))) for t in points]
        return owner[min(hits, key=lambda h: h[3])[2]]


def airlock_chamber():
    """The airlock is a solid block in the ship's model; this is the room the walk gives it, open toward the trunk."""
    lock, opening = ways._airlock(SHIP), ways.table()['airlock_opening']
    place = lambda out: ways.at(lock['theta'], lock['x'], out)
    radius, floor = ways.airlock_room()['clear_radius_m'], ways.airlock_room()['inner_bulkhead_r_m']
    wall = revolve_mesh(place(floor), place(floor+4.0), [(0.0, radius), (4.0, radius), (4.0, radius+0.05), (0.0, radius+0.05)])
    x = ways.airlock_x(SHIP)
    clear, outer = opening['clear_m']/2, 1.0
    sill = revolve_mesh(ways.at(lock['theta'], x, lock['r0']), ways.at(lock['theta'], x, floor), [(0.0, clear), (floor-lock['r0'], clear), (floor-lock['r0'], outer), (0.0, outer)])
    return [(name, [Vector(v) for v in vs], fs) for name, (vs, fs) in (('airlock chamber', wall), ('airlock opening', sill))]


def way_rows():
    e, body = ways.second_exit(SHIP), ways.table()['body']
    port, lock = ways.refuge_port(SHIP), ways._airlock(SHIP)
    in_lock = ((e['aft']+e['forward'])/2, e['out'], 0.0)
    in_refuge = (e['cavity']-1.2, e['out'], 0.0)
    trunk = (e['on_axis']+2.0, 0.0, 0.0)
    exit_plane = dict(azimuth=e['azimuth'], asides=(0.0, -0.03, -0.06))
    helpers = ('suited', 'carried', 'rescuer')
    rows = [dict(name='refuge to lock', open=('Lock_Aft',), low=(e['cavity']-2.4, 1.0), high=(e['vestibule'], 3.0), tilts=(-60, 60), start=in_refuge, end=in_lock, people=helpers, **exit_plane),
            dict(name='lock to trunk', open=('Lock_Fwd',), low=(e['aft'], -0.8), high=(trunk[0]+1.2, 2.9), tilts=(-64, 24), start=in_lock, end=trunk, people=helpers, **exit_plane),
            dict(name='trunk to refuge', open=('Refuge_Door',), azimuth=port['azimuth'], asides=(0.0,), low=(port['x']-2.2, -0.8), high=(port['x']+1.2, 2.9), tilts=(-92, 92),
                 start=(port['x']-1.2, 0.0, 0.0), end=(port['x'], 2.1, 0.0), people=('plain', 'rescuer', 'suited')),
            dict(name='trunk to airlock', open=('Airlock_Door',), azimuth=lock['theta'], asides=(0.0, 0.02, 0.01), low=(lock['x']-3.2, -0.8), high=(lock['x']+1.1, 4.9), tilts=(-4, 96),
                 start=(lock['x']-1.9, 0.0, 0.0), end=(lock['x'], 3.4, 90.0), people=helpers)]
    return [row | dict(body={k: body[k] for k in row['people']}) for row in rows]


def swept_way(row):
    open_only(*row['open'])
    airlock = row['name'] == 'trunk to airlock'
    records = surfaces(row['low'][0]-0.5, row['high'][0]+0.5, 4.0, ('Airlock_EVA',) if airlock else ())+(airlock_chamber() if airlock else [])
    tree, owner = joined(records)
    tilts = np.arange(row['tilts'][0], row['tilts'][1]+0.1, STEP_DEG)
    found = {}
    for aside in row['asides']:
        plane = Plane(tree, row['azimuth'], row['low'], row['high'], aside)
        for key, body in row['body'].items():
            margin, way = plane.widest(body, tilts, row['start'], row['end'])
            if key not in found or margin > found[key]['room_m']:
                tightest = min(way, key=lambda p: p[3])
                found[key] = dict(room_m=round(float(margin), 3), aside_m=aside, tightest_at=[round(v, 2) for v in tightest[:3]], beside=plane.touches(tree, owner, body, tightest),
                                  passes=bool(margin >= ways.table()['check']['pass_m']), way=[[round(v, 2) for v in p[:3]] for p in way[::4]+way[-1:]])
    return found


def together_in_the_lock():
    """A carried person and a rescuer side by side between both shut doors."""
    open_only()
    e, body = ways.second_exit(SHIP), ways.table()['body']
    tree, owner = joined(surfaces(e['aft']-0.5, e['vestibule']+0.5, 4.0))
    middle = (e['aft']+e['forward'])/2
    def room(person, aside):
        points, radius = capsule_points(person)
        return min(tree.find_nearest(Vector(ways.at(e['azimuth'], middle+t, e['out'], aside)))[3] for t in points)-radius
    out = {}
    for helper in ('rescuer', 'suited'):
        between = (body['carried']['round_m']+body[helper]['round_m'])/2
        best = max((min(room(body['carried'], a), room(body[helper], a+side*between)), a) for side in (-1, 1) for a in np.arange(-0.45, 0.46, 0.01))
        out[helper] = dict(room_m=round(float(best[0]), 3), fits=bool(best[0] >= 0.0))
    return out


def door_swings():
    """Every other part a door's leaf and wheels touch on their way from shut to open."""
    out = {}
    open_only()
    for door, facts in ways.doors(SHIP).items():
        movers, pieces = ways.moving_and_fixed(SHIP, facts['switch'])
        moving = {p['name'] for p in pieces if p['mover'] and p['mover'].startswith(door) and 'Valve' not in p['mover'] and 'Override' not in p['mover']}
        at = next(m['origin'] for m in movers if m['key'] in (f'{door}_Leaf', f'{door}_Turn'))
        region = (at[0]-2.0, at[0]+2.0, 4.0)
        still = [(name, BVHTree.FromPolygons(vs, fs)) for name, vs, fs in surfaces(*region) if name not in moving and name != 'Airlock_EVA']
        touched = {}
        for step in range(1, SWING_STEPS+1):
            set_controls(door, open=step/SWING_STEPS)
            bpy.context.view_layer.update()
            for name, vs, fs in surfaces(*region):
                if name in moving:
                    tree = BVHTree.FromPolygons(vs, fs)
                    for other, other_tree in still:
                        if tree.overlap(other_tree):
                            touched.setdefault(other, []).append(round(step/SWING_STEPS, 2))
        set_controls(door, open=0.0)
        out[door] = {name: [steps[0], steps[-1]] for name, steps in sorted(touched.items())}
    return out


if __name__ == '__main__':
    SHIP = spec.load()[0]
    result = dict(ways={}, together_in_the_lock=together_in_the_lock(), doors_touch=door_swings())
    for row in way_rows():
        result['ways'][row['name']] = swept_way(row)
        print(row['name'], {k: (v['room_m'], v['tightest_at'], v['beside'], v['aside_m']) for k, v in result['ways'][row['name']].items()}, flush=True)
    print(json.dumps({k: result[k] for k in ('together_in_the_lock', 'doors_touch')}, indent=1))
    Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(result, indent=1)+'\n')
