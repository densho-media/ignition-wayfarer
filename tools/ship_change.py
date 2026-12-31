"""Where one drawn ship differs from another: the spots at which a surface came, went or moved, and which parts only changed their name.

Used by tools/visibility.py to draw again only what a change of the ship can affect. A surface that is only cut into other triangles, or that
another part now carries, is no change. Standard library only.
"""
from array import array
import json
import math
from pathlib import Path
import struct

GLB_JSON = 0x4E4F534A
COMPONENTS = {5126: 'f', 5125: 'I', 5123: 'H', 5121: 'B'}
SAME_POINT_M = 0.001
SAMPLE_M = 0.1
FROM_THE_RIM_M = 0.005
LOOKUP_CELL_M = 0.5
SPOT_M = 0.4
SAME_WAY = 0.999


class Glb:
    """Triangles of the ship's GLB by node name, in the node's own axes."""

    def __init__(self, path):
        data = Path(path).read_bytes()
        length, kind = struct.unpack_from('<II', data, 12)
        if data[:4] != b'glTF' or kind != GLB_JSON:
            raise ValueError(f'{path}: not a GLB')
        self.doc = json.loads(data[20:20 + length])
        self.blob = memoryview(data)[20 + length + 8:]
        self.meshes = {n['name']: self.doc['meshes'][n['mesh']] for n in self.doc['nodes'] if 'mesh' in n and 'name' in n}

    def _values(self, index, width):
        accessor = self.doc['accessors'][index]
        view = self.doc['bufferViews'][accessor['bufferView']]
        out = array(COMPONENTS[accessor['componentType']])
        if view.get('byteStride', out.itemsize * width) != out.itemsize * width:
            raise ValueError('interleaved vertices')
        start = view.get('byteOffset', 0) + accessor.get('byteOffset', 0)
        out.frombytes(self.blob[start:start + out.itemsize * width * accessor['count']])
        return out

    def drawn(self, name):
        """[(sides drawn and transparency, x y z of every vertex, vertices of the triangles)], [] for a part without a mesh."""
        out = []
        for p in self.meshes[name]['primitives'] if name in self.meshes else ():
            material = self.doc['materials'][p['material']] if 'material' in p else {}
            xyz = self._values(p['attributes']['POSITION'], 3)
            out.append((f"{material.get('alphaMode', 'OPAQUE')} {material.get('doubleSided', False)}", xyz,
                        self._values(p['indices'], 1) if 'indices' in p else array('I', range(len(xyz) // 3))))
        return out

    def triangles(self, name):
        """[(sides drawn and transparency, corner, corner, corner)]"""
        out = []
        for look, xyz, corners in self.drawn(name):
            points = list(zip(xyz[0::3], xyz[1::3], xyz[2::3]))
            out += [(look, points[corners[i]], points[corners[i + 1]], points[corners[i + 2]]) for i in range(0, len(corners), 3)]
        return out


class Ship:
    """One staged project as the walk draws it. `scene` is what tools/visibility_bake.gd --job=scene wrote about it."""

    def __init__(self, glb, manifest, scene):
        self.glb = glb if isinstance(glb, Glb) else Glb(glb)
        self.names = [n['node'] for n in manifest['nodes']]
        self.rest_m = scene['rest_m']
        self.moved = {}
        for name, placed in scene['moved']:
            self.moved.setdefault(name, []).append(placed)
        self.opened = scene.get('opened', {})
        self.parts, self.exactly = {}, {}
        for index, item, role, always, visible, meshes, placed, frame, exactly in scene['fixed']:
            name = self.names[int(index)]
            if name in self.parts or name != item:
                raise ValueError(f'{name} is drawn in several pieces')
            self.parts[name] = {'role': role, 'always': always, 'visible': visible, 'meshes': meshes, 'placed': placed, 'frame': frame}
            self.exactly[name] = exactly

    def drawn(self, name):
        """[(how it is drawn, corner, corner, corner)] of the part as the ship's file holds it and, where the walk cuts it open, as cut."""
        out = list(self.glb.triangles(name))
        for n, numbers in enumerate(self.opened.get(name, ())):
            points = list(zip(numbers[0::3], numbers[1::3], numbers[2::3]))
            out += [(f'cut open {n}', *points[i:i + 3]) for i in range(0, len(points), 3)]
        return out

    def surface(self, name, recut):
        """{triangle and how it is drawn: its corners}, in ship metres with every ring at its index position."""
        part = self.parts[name]
        x, rest = self.exactly[name], self.rest_m[part['frame']]
        kind = json.dumps([part['frame'], part['role'], part['always'], part['visible'], self.moved.get(name), part['meshes'] if recut and name not in self.opened else None])
        out = {}
        for look, *corners in self.drawn(name):
            at = [tuple(x[i] * p[0] + x[3 + i] * p[1] + x[6 + i] * p[2] + x[9 + i] + rest[i] for i in range(3)) for p in corners]
            key = [tuple(round(c / SAME_POINT_M) for c in p) for p in at]
            first = key.index(min(key))
            out[(part['frame'], kind, look, *key[first:], *key[:first])] = at
        return out


def _minus(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _normal(t):
    a, b = _minus(t[1], t[0]), _minus(t[2], t[0])
    n = a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]
    size = math.sqrt(_dot(n, n))
    return (n[0] / size, n[1] / size, n[2] / size) if size > 1e-12 else None


def _samples(t):
    """Points spread over a triangle and just inside its rim, so that a wall that ends a finger's breadth earlier is noticed."""
    middle = tuple(sum(p[k] for p in t) / 3 for k in range(3))
    for i in range(3):
        a, b = t[i - 1], t[i]
        pieces = math.ceil(math.dist(a, b) / SAMPLE_M)
        for j in range(pieces + 1):
            p = tuple(a[k] + (b[k] - a[k]) * j / max(pieces, 1) for k in range(3))
            inward = min(FROM_THE_RIM_M / (math.dist(p, middle) or 1.0), 0.3)
            yield tuple(p[k] + (middle[k] - p[k]) * inward for k in range(3))
    tip = max(range(3), key=lambda i: math.dist(t[i], t[i - 1]) + math.dist(t[i], t[i - 2]))
    top, left, right = t[tip], t[tip - 2], t[tip - 1]
    rows = max(1, math.ceil(max(math.dist(top, left), math.dist(top, right)) / SAMPLE_M))
    for i in range(rows):
        down = (i + 2 / 3) / rows
        across = max(1, math.ceil(math.dist(left, right) * down / SAMPLE_M))
        for j in range(across):
            aside = (j + 0.5) / across
            yield tuple(top[k] + down * (left[k] - top[k] + aside * (right[k] - left[k])) for k in range(3))


def _edges(t, n):
    """The triangle as four half spaces [(outward normal, offset)]: both sides of its plane and nothing beyond its rim."""
    out = [(n, _dot(n, t[0]) + SAME_POINT_M), (tuple(-c for c in n), SAME_POINT_M - _dot(n, t[0]))]
    for i in range(3):
        e = _minus(t[(i + 1) % 3], t[i])
        size = math.sqrt(_dot(e, e)) or 1.0
        away = (e[1] * n[2] - e[2] * n[1]) / size, (e[2] * n[0] - e[0] * n[2]) / size, (e[0] * n[1] - e[1] * n[0]) / size
        out.append((away, _dot(away, t[i]) + SAME_POINT_M))
    return out


def _covers(edges, p):
    x, y, z = p
    for (a, b, c), most in edges:
        if a * x + b * y + c * z > most:
            return False
    return True


def uncovered(surface, other):
    """Sample points {frame: [point]} of `surface` where `other` has no surface that looks and faces the same."""
    cells = {}
    for key, t in other.items():
        n = _normal(t)
        if n is None:
            continue
        edges = _edges(t, n)
        spans = [range(math.floor((min(p[i] for p in t) - SAME_POINT_M) / LOOKUP_CELL_M), math.floor((max(p[i] for p in t) + SAME_POINT_M) / LOOKUP_CELL_M) + 1) for i in range(3)]
        for x in spans[0]:
            for y in spans[1]:
                for z in spans[2]:
                    cells.setdefault((key[:3], x, y, z), []).append((n, edges))
    out = {}
    for key, t in surface.items():
        n = _normal(t)
        if n is None:
            continue
        facing, last = {}, None
        for p in _samples(t):
            if last is not None and _covers(last, p):
                continue
            cell = math.floor(p[0] / LOOKUP_CELL_M), math.floor(p[1] / LOOKUP_CELL_M), math.floor(p[2] / LOOKUP_CELL_M)
            if cell not in facing:
                facing[cell] = [edges for m, edges in cells.get((key[:3], *cell), ()) if _dot(n, m) > SAME_WAY]
            last = next((edges for edges in facing[cell] if _covers(edges, p)), None)
            if last is None:
                out.setdefault(key[0], []).append(p)
    return out


def thinned(points):
    """One of the points in every cell of SPOT_M."""
    return list({tuple(math.floor(c / SPOT_M) for c in p): p for p in points}.values())


def compare(old, new):
    """{'why': '' or why nothing can be kept, 'spots': {frame: [point]}, 'successors': {old part: [new parts]}, 'changed': [parts that are not as before]}"""
    if old.rest_m != new.rest_m or any(old.moved.get(f) != new.moved.get(f) for f in old.rest_m):
        return {'why': 'the rings or drums stand or turn differently', 'spots': {}, 'successors': {}, 'changed': []}
    same_mesh = {}

    def equal(name):
        a, b = old.parts.get(name), new.parts.get(name)
        if a is None or b is None:
            return False
        same_mesh[name] = old.glb.drawn(name) == new.glb.drawn(name)
        return same_mesh[name] and a == b and old.opened.get(name) == new.opened.get(name) and old.moved.get(name) == new.moved.get(name)

    changed = [n for n in {**old.parts, **new.parts} if not equal(n)]
    before, after = {}, {}
    for name in changed:
        for ship, surfaces in ((old, before), (new, after)):
            if name in ship.parts:
                recut = ship.parts[name]['role'] == 'airlock' or same_mesh.get(name, False)
                for key, t in ship.surface(name, recut).items():
                    surfaces.setdefault(key, (t, set()))[1].add(name)
    successors = {}
    for key in before.keys() & after.keys():
        for a in before[key][1]:
            successors.setdefault(a, set()).update(after[key][1] - {a})
    gone = {k: v[0] for k, v in before.items() if k not in after}
    come = {k: v[0] for k, v in after.items() if k not in before}
    spots = {}
    for found in (uncovered(gone, come), uncovered(come, gone)):
        for frame, points in found.items():
            spots.setdefault(frame, []).extend(points)
    return {'why': '', 'spots': {f: thinned(p) for f, p in spots.items()}, 'successors': {a: sorted(b) for a, b in successors.items() if b}, 'changed': changed}
