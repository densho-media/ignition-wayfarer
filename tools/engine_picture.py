"""Pictures of the real engine model, drawn while the site is built: the part geometry Explore Ship inspects (src/wayfarer/vertex_inspect.py)
seen by one fixed camera, as a PNG with the same projection for the labels and arrows laid over it. Standard library only."""
import math
import struct
import zlib
from array import array

WIDTH, HEIGHT = 1600, 700
CENTRE_M = (-20.5, 0.7, 0.0)
SPAN_M = 60.0
YAW_DEG, PITCH_DEG = 24.0, 16.0
LIGHT = (-0.25, 0.75, 0.61)
BACKGROUND = (9, 12, 17)


def _camera_axes():
    yaw, pitch = math.radians(YAW_DEG), math.radians(PITCH_DEG)
    right = (math.cos(yaw), 0.0, -math.sin(yaw))
    toward = (math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch))
    up = tuple(toward[(i + 1) % 3] * right[(i + 2) % 3] - toward[(i + 2) % 3] * right[(i + 1) % 3] for i in range(3))
    return right, up, toward


RIGHT, UP, TOWARD = _camera_axes()


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def project(point_m):
    """Engine frame (metres, +X forward, +Y dorsal) to picture pixels and the distance toward the camera."""
    relative = tuple(p - c for p, c in zip(point_m, CENTRE_M))
    scale = WIDTH / SPAN_M
    return WIDTH / 2 + _dot(relative, RIGHT) * scale, HEIGHT / 2 - _dot(relative, UP) * scale, _dot(relative, TOWARD)


CUT_BEHIND_M = -9.0


def _clipped(polygon, inside_distance):
    """The part of a polygon where `inside_distance` is not negative."""
    kept = []
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        da, db = inside_distance(a), inside_distance(b)
        if da >= 0:
            kept.append(a)
        if (da >= 0) != (db >= 0):
            t = da / (da - db)
            kept.append(tuple(p + t * (q - p) for p, q in zip(a, b)))
    return kept


def _without_front_quarter(corners):
    """The upper front quarter behind the cartridge is left out, so the burn and the magnets round it can be seen."""
    aft = _clipped(corners, lambda p: CUT_BEHIND_M - p[0])
    pieces = (_clipped(corners, lambda p: p[0] - CUT_BEHIND_M), _clipped(aft, lambda p: -p[1]),
              _clipped(_clipped(aft, lambda p: p[1]), lambda p: -p[2]))
    return [p for p in pieces if len(p) > 2]


def _buffers(manifest, geometry):
    split = manifest['geometry']['vertices'] * 6
    positions, indices = array('h'), array('H')
    positions.frombytes(geometry[:split])
    indices.frombytes(geometry[split:])
    return positions, indices, manifest['geometry']['quantum_m']


def _triangles(manifest, geometry):
    positions, indices, quantum = _buffers(manifest, geometry)
    for part in manifest['parts']:
        first_vertex, _, first_index, count = part['geo']
        for i in range(first_index, first_index + count, 3):
            yield part['category'], [tuple(positions[3 * (first_vertex + indices[i + k]) + axis] * quantum for axis in range(3)) for k in range(3)]


def _normal(a, b, c):
    u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    length = math.sqrt(_dot(n, n))
    return tuple(x / length for x in n) if length > 1e-12 else None


def _fill(corners, colour, pixels, depths):
    (xa, ya, za), (xb, yb, zb), (xc, yc, zc) = corners
    area = (xb - xa) * (yc - ya) - (xc - xa) * (yb - ya)
    if abs(area) < 1e-9:
        return
    dzdx = ((zb - za) * (yc - ya) - (zc - za) * (yb - ya)) / area
    dzdy = ((zc - za) * (xb - xa) - (zb - za) * (xc - xa)) / area
    edges = ((xa, ya, xb, yb), (xb, yb, xc, yc), (xc, yc, xa, ya))
    for row in range(max(0, math.ceil(min(ya, yb, yc) - 0.5)), min(HEIGHT - 1, math.floor(max(ya, yb, yc) - 0.5)) + 1):
        y = row + 0.5
        crossings = [x0 + (y - y0) * (x1 - x0) / (y1 - y0) for x0, y0, x1, y1 in edges if (y0 <= y) != (y1 <= y)]
        if len(crossings) < 2:
            continue
        start, end = max(0, math.ceil(min(crossings) - 0.5)), min(WIDTH - 1, math.floor(max(crossings) - 0.5))
        depth = za + (start + 0.5 - xa) * dzdx + (y - ya) * dzdy
        for at in range(row * WIDTH + start, row * WIDTH + end + 1):
            if depth > depths[at]:
                depths[at] = depth
                pixels[at] = colour
            depth += dzdx


def _png(pixels, palette):
    chunk = lambda kind, body: struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body))
    rows = b''.join(b'\x00' + bytes(pixels[y * WIDTH:(y + 1) * WIDTH]) for y in range(HEIGHT))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', WIDTH, HEIGHT, 8, 3, 0, 0, 0))
            + chunk(b'PLTE', b''.join(bytes(c) for c in palette)) + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b''))


SHADES = 20


class Drawing:
    """One engine, its upper front quarter cut away, rasterised once and coloured as often as needed."""

    def __init__(self, manifest, geometry):
        self.categories = [c['id'] for c in manifest['categories']]
        self.pixels, self.depths = bytearray(WIDTH * HEIGHT), array('f', [-1e9]) * (WIDTH * HEIGHT)
        for category, corners in _triangles(manifest, geometry):
            normal = _normal(*corners)
            if not normal:
                continue
            facing = _dot(normal, TOWARD)
            light = _dot(normal, LIGHT) * (1 if facing >= 0 else -1)
            shade = round((SHADES - 1) * min(1.0, max(0.0, 0.18 + 0.62 * max(0.0, light) + 0.2 * abs(facing))))
            for piece in _without_front_quarter(corners):
                seen = [project(c) for c in piece]
                for i in range(1, len(seen) - 1):
                    _fill((seen[0], seen[i], seen[i + 1]), 1 + self.categories.index(category) * SHADES + shade, self.pixels, self.depths)

    def point_near(self, category, x, y):
        """The visible point of a category nearest to a place in the picture, on a patch as wide as the category offers, in the engine frame."""
        first = 1 + self.categories.index(category) * SHADES
        mine = {i for i, shade in enumerate(self.pixels) if first <= shade < first + SHADES}
        for reach in (7, 5, 3, 1, 0):
            solid = [i for i in mine if all(i + dy * WIDTH + dx in mine for dy in (-reach, 0, reach) for dx in (-reach, 0, reach))]
            if solid:
                break
        at = min(solid, key=lambda i: (i % WIDTH - x) ** 2 + (i // WIDTH - y) ** 2)
        scale = WIDTH / SPAN_M
        across, along, toward = (at % WIDTH + 0.5 - WIDTH / 2) / scale, (HEIGHT / 2 - at // WIDTH - 0.5) / scale, self.depths[at]
        return tuple(c + across * r + along * u + toward * t for c, r, u, t in zip(CENTRE_M, RIGHT, UP, TOWARD))

    def png(self, colours):
        """The PNG bytes with each category in its colour (r, g, b from 0 to 255)."""
        return _png(self.pixels, [BACKGROUND] + [tuple(min(255, round(c * (0.22 + 0.9 * shade / (SHADES - 1)))) for c in colours[category])
                                                 for category in self.categories for shade in range(SHADES)])
