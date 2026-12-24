#!/usr/bin/env python3
"""One 3D file per film set room (issue 60), cut from the exported runtime package: ceiling, floor and each wall are separate named groups
that can be hidden to film into the room; furniture and fittings stay. Metres, +Y up from the deck, +X toward the bow.

  python3 tools/room_files.py <package dir> <out dir>     # package dir holds wayfarer_docked.glb and manifest_docked.json (or wayfarer.glb and manifest.json)
"""
import array
import json
import math
import struct
import sys
from pathlib import Path

ROOMS = {'garden': 'Mess', 'workshop': 'Medical_Couch', 'berths': 'Bunk_1'}
WALL_REACH_M = 0.14
HEADROOM_M = 2.9
IDENTITY = [1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0]
GLB_MAGIC, JSON_CHUNK, BINARY_CHUNK = 0x46546C67, 0x4E4F534A, 0x004E4942
FLOAT, UINT32 = 5126, 5125
INDEX_TYPE = {5121: 'B', 5123: 'H', 5125: 'I'}
GROUPS = ('Furniture', 'Floor', 'Ceiling', 'Wall_Aft', 'Wall_Forward', 'Wall_Side_1', 'Wall_Side_2')


def file_name(room_id):
    return f'wayfarer-{room_id}.glb'


def multiply(a, b):
    return [sum(a[i*4+k]*b[k*4+j] for k in range(4)) for i in range(4) for j in range(4)]


def transform(m, p):
    return tuple(m[i*4]*p[0]+m[i*4+1]*p[1]+m[i*4+2]*p[2]+m[i*4+3] for i in range(3))


def rigid_inverse(m):
    r = [m[0], m[4], m[8], m[1], m[5], m[9], m[2], m[6], m[10]]
    t = [-(r[i*3]*m[3]+r[i*3+1]*m[7]+r[i*3+2]*m[11]) for i in range(3)]
    return [r[0], r[1], r[2], t[0], r[3], r[4], r[5], t[1], r[6], r[7], r[8], t[2], 0, 0, 0, 1.0]


def node_matrix(node):
    if 'matrix' in node:
        c = node['matrix']
        return [c[j*4+i] for i in range(4) for j in range(4)]
    x, y, z, w = node.get('rotation', (0, 0, 0, 1))
    sx, sy, sz = node.get('scale', (1, 1, 1))
    tx, ty, tz = node.get('translation', (0, 0, 0))
    return [(1-2*(y*y+z*z))*sx, 2*(x*y-z*w)*sy, 2*(x*z+y*w)*sz, tx, 2*(x*y+z*w)*sx, (1-2*(x*x+z*z))*sy, 2*(y*z-x*w)*sz, ty,
            2*(x*z-y*w)*sx, 2*(y*z+x*w)*sy, (1-2*(x*x+y*y))*sz, tz, 0, 0, 0, 1.0]


class Package:
    def __init__(self, folder):
        folder = Path(folder)
        glb = next(p for p in (folder/'wayfarer_docked.glb', folder/'wayfarer.glb') if p.exists())
        data = glb.read_bytes()
        size = struct.unpack_from('<I', data, 12)[0]
        self.gltf = json.loads(data[20:20+size])
        self.binary = memoryview(data)[20+size+8:]
        manifest = folder/('manifest_docked.json' if glb.stem.endswith('_docked') else 'manifest.json')
        self.records = {r['node']: r for r in json.loads(manifest.read_text())['nodes']}
        self.world = {}
        for i in self.gltf['scenes'][self.gltf.get('scene', 0)]['nodes']:
            self._place(i, IDENTITY)

    def _place(self, i, parent):
        node = self.gltf['nodes'][i]
        self.world[i] = multiply(parent, node_matrix(node))
        for child in node.get('children', []):
            self._place(child, self.world[i])

    def record(self, i):
        return self.records.get(self.gltf['nodes'][i].get('name', '').split('.')[0], {})

    def placed(self):
        return [(i, self.gltf['nodes'][i], self.record(i)) for i in self.world if 'mesh' in self.gltf['nodes'][i]]

    def accessor_bytes(self, k):
        a = self.gltf['accessors'][k]
        v = self.gltf['bufferViews'][a['bufferView']]
        width = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]*{5121: 1, 5123: 2, 5125: 4, 5126: 4}[a['componentType']]
        start = v.get('byteOffset', 0)+a.get('byteOffset', 0)
        return bytes(self.binary[start:start+width*a['count']]), a

    def corners(self, i):
        for primitive in self.gltf['meshes'][self.gltf['nodes'][i]['mesh']]['primitives']:
            a = self.gltf['accessors'][primitive['attributes']['POSITION']]
            for n in range(8):
                yield tuple((a['max'] if n >> k & 1 else a['min'])[k] for k in range(3))


class Room:
    """The output document: one root turned +Y up, the named groups, meshes copied as they are, the pressure skin split by wall."""

    def __init__(self, package, name):
        self.package, self.binary, self.meshes, self.materials = package, bytearray(), {}, {}
        half = math.sqrt(0.5)
        self.out = {'asset': {'version': '2.0', 'generator': 'wayfarer room_files.py'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
                    'extensionsUsed': package.gltf.get('extensionsUsed', []), 'materials': [], 'meshes': [], 'accessors': [], 'bufferViews': [],
                    'nodes': [{'name': f'WAYFARER_{name}', 'rotation': [-half, 0, 0, half], 'children': list(range(1, 1+len(GROUPS)))}]
                    + [{'name': g, 'children': []} for g in GROUPS]}

    def material(self, k):
        if k not in self.materials:
            self.materials[k] = len(self.out['materials'])
            self.out['materials'].append(self.package.gltf['materials'][k])
        return self.materials[k]

    def accessor(self, raw, like, count=None):
        view = {'buffer': 0, 'byteOffset': len(self.binary), 'byteLength': len(raw)}
        self.binary += raw+bytes(-len(raw) % 4)
        self.out['bufferViews'].append(view)
        a = {k: like[k] for k in ('componentType', 'type', 'min', 'max', 'normalized') if k in like}
        self.out['accessors'].append({**a, 'bufferView': len(self.out['bufferViews'])-1, 'count': like['count'] if count is None else count})
        return len(self.out['accessors'])-1

    def mesh(self, k):
        if k not in self.meshes:
            primitives = []
            for p in self.package.gltf['meshes'][k]['primitives']:
                q = {'attributes': {n: self.accessor(*self.package.accessor_bytes(a)) for n, a in p['attributes'].items()},
                     'indices': self.accessor(*self.package.accessor_bytes(p['indices']))}
                primitives.append({**q, **({'material': self.material(p['material'])} if 'material' in p else {})})
            self.meshes[k] = len(self.out['meshes'])
            self.out['meshes'].append({'primitives': primitives})
        return self.meshes[k]

    def add(self, group, name, mesh, matrix):
        self.out['nodes'][1+GROUPS.index(group)]['children'].append(len(self.out['nodes']))
        self.out['nodes'].append({'name': name, 'mesh': mesh, 'matrix': [round(matrix[i*4+j], 6) for j in range(4) for i in range(4)]})

    def add_skin(self, node):
        """The pressure envelope, its triangles sorted to floor, ceiling and the four walls."""
        primitive = self.package.gltf['meshes'][node['mesh']]['primitives'][0]
        raw, positions = self.package.accessor_bytes(primitive['attributes']['POSITION'])
        normals = self.package.accessor_bytes(primitive['attributes']['NORMAL'])
        index_raw, index = self.package.accessor_bytes(primitive['indices'])
        points = array.array('f', raw)
        order = array.array(INDEX_TYPE[index['componentType']], index_raw)
        parts = {}
        half_x, half_y = positions['max'][0], positions['max'][1]
        for t in range(0, len(order), 3):
            corners = order[t:t+3]
            x, y, z = (sum(points[3*c+k] for c in corners)/3 for k in range(3))
            depth = {'Floor': z, 'Ceiling': HEADROOM_M-z, 'Wall_Aft': x+half_x, 'Wall_Forward': half_x-x, 'Wall_Side_1': y+half_y, 'Wall_Side_2': half_y-y}
            parts.setdefault(min(depth, key=depth.get), array.array('I')).extend(list(corners))
        attributes = {'POSITION': self.accessor(raw, positions), 'NORMAL': self.accessor(*normals)}
        for group, corners in parts.items():
            indices = self.accessor(corners.tobytes(), {'componentType': UINT32, 'type': 'SCALAR'}, len(corners))
            self.out['meshes'].append({'primitives': [{'attributes': attributes, 'indices': indices, 'material': self.material(primitive['material'])}]})
            self.add(group, f'{group}_Skin', len(self.out['meshes'])-1, IDENTITY)

    def write(self, path):
        self.out['buffers'] = [{'byteLength': len(self.binary)}]
        self.out['nodes'] = [{k: v for k, v in n.items() if k != 'children' or v} for n in self.out['nodes']]
        text = json.dumps(self.out, separators=(',', ':')).encode()
        text += b' '*(-len(text) % 4)
        body = struct.pack('<II', len(text), JSON_CHUNK)+text+struct.pack('<II', len(self.binary), BINARY_CHUNK)+bytes(self.binary)
        path.write_bytes(struct.pack('<III', GLB_MAGIC, 2, 12+len(body))+body)


def group_of(low, high, half_x, half_y):
    """The wall, floor or ceiling a part hangs on when it lies within WALL_REACH_M of it, else the furniture."""
    flush = {'Ceiling': HEADROOM_M-low[2], 'Floor': high[2], 'Wall_Aft': high[0]+half_x, 'Wall_Forward': half_x-low[0],
             'Wall_Side_1': high[1]+half_y, 'Wall_Side_2': half_y-low[1]}
    nearest = min(flush, key=flush.get)
    return nearest if flush[nearest] < WALL_REACH_M*(2.0 if nearest == 'Ceiling' else 1.0) else 'Furniture'


def write_rooms(folder, out):
    package = Package(folder)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    placed = package.placed()
    envelopes = [(i, n) for i, n, r in placed if r.get('source_name') == 'Sector_Pressure_Envelope']
    ring_a_x = min(package.world[i][3] for i, _ in envelopes)
    sizes = {}
    for room_id, key_part in ROOMS.items():
        key_nodes = [i for i, _, r in placed if r.get('source_name') == key_part and r.get('zone') == 'INTERIOR:RING_A']
        key_at = package.world[key_nodes[0]]
        envelope, node = min(((i, n) for i, n in envelopes if abs(package.world[i][3]-ring_a_x) < 0.1),
                             key=lambda e: math.dist(package.world[e[0]][3::4][:3], key_at[3::4][:3]))
        to_room = rigid_inverse(package.world[envelope])
        half_x, half_y = package.gltf['accessors'][package.gltf['meshes'][node['mesh']]['primitives'][0]['attributes']['POSITION']]['max'][:2]
        room = Room(package, room_id.upper())
        room.add_skin(node)
        for i, n, r in placed:
            if i == envelope or r.get('zone') != 'INTERIOR:RING_A':
                continue
            matrix = multiply(to_room, package.world[i])
            corners = [transform(matrix, p) for p in package.corners(i)]
            low, high = ([f(c[k] for c in corners) for k in range(3)] for f in (min, max))
            centre = [(a+b)/2 for a, b in zip(low, high)]
            if abs(centre[0]) < half_x and abs(centre[1]) < half_y and -0.1 < centre[2] < HEADROOM_M+0.1 and high[2]-low[2] < HEADROOM_M+0.6:
                name = r.get('source_name') or n['name']
                group = {'Interior_Overhead': 'Ceiling', 'Interior_Deck': 'Floor'}.get(name) or group_of(low, high, half_x, half_y)
                room.add(group, name, room.mesh(n['mesh']), matrix)
        path = out/file_name(room_id)
        room.write(path)
        sizes[path.name] = path.stat().st_size
    return sizes


if __name__ == '__main__':
    print(json.dumps(write_rooms(sys.argv[1], sys.argv[2]), indent=1))
