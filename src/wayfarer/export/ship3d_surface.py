"""Ship 3D's inspection surface for the aft Brow (#349): the production elements of M8.BROW.AFT drawn with a shared trim sheet on panel rims
and captive bolts, and letters painted on the panel faces from one distance-field atlas. A representation only: panels keep
their own vertices, bolts stay inside their element's box, and tools/meshopt/ship3d.mjs swaps the result into the exported nodes without a new identity.

blender -b --python-exit-code 1 --python src/wayfarer/export/ship3d_surface.py -- <root> <out>   (surface.json, surface.bin, three PNG)
"""
import json
import math
import struct
import sys
import zlib
from pathlib import Path

import bpy
import numpy as np

ROOT, OUT = (Path(a).resolve() for a in sys.argv[sys.argv.index('--') + 1:][:2])
sys.path[:0] = [str(ROOT / 'src/wayfarer'), str(ROOT / 'src/wayfarer/build'), str(ROOT / 'src/wayfarer/components')]
import production
import production_detail
from spec import load

ASSEMBLY = 'M8.BROW.AFT'
SHEET_W, SHEET_H, BOLT_CELL = 256, 512, 256
RIM_ROWS, RIM_TEXEL_MM, RIM_REPEAT_M = 224, .5, 20
FLAT_ROW = 230
BOLT_SEAT_M, BOLT_HEAD_RADIUS_M, EMBED_M = .006, .0145, .002
ATLAS_W, ATLAS_H, GLYPH_CELL, CAP_PX, SPREAD_PX = 512, 256, 64, 42, 8
SOLID_CELL = ATLAS_W // GLYPH_CELL * (ATLAS_H // GLYPH_CELL) - 1
LETTER_PAD_CAPS, CARD_LIFT_M, PAINTED_SHARE_MIN = .14, .003, .6
ENVELOPE_TOLERANCE_M = 1e-5


def write_png(path, pixels):
    rows, cols, channels = pixels.shape
    chunk = lambda tag, data: struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))
    raw = b''.join(b'\0' + row.tobytes() for row in np.round(pixels * 255).clip(0, 255).astype('u1'))
    colour_type = {2: 4, 3: 2}[channels]
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', cols, rows, 8, colour_type, 0, 0, 0))
                     + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def groove(across, centre, half_width):
    return np.clip(1 - np.abs(across - centre) / half_width, 0, 1)


def rim_profile():
    """Across a panel rim in mm: rolled outer edge, gasket line, forming line at the field's foot."""
    across = (np.arange(RIM_ROWS) + .5) * RIM_TEXEL_MM
    height = -1.2 * np.clip(1 - across / 3, 0, 1) ** 2 - .5 * groove(across, 14, 1.0) - .8 * groove(across, 101, 1.6)
    rough = 1 - .18 * np.clip(1 - across / 5, 0, 1) + .12 * np.exp(-((across - 101) / 6) ** 2)
    occlusion = 1 - .35 * groove(across, 101, 7) - .25 * groove(across, 14, 2)
    return height, rough, occlusion


def bolt_face(bolt_m):
    """The seat plate, hexagon head and socket of one captive bolt, seen from above."""
    texel_mm = bolt_m * 1e3 / BOLT_CELL
    y, x = (np.mgrid[0:BOLT_CELL, 0:BOLT_CELL] + .5 - BOLT_CELL / 2) * texel_mm
    hexagon = lambda turn: np.max([x * math.cos(k * math.pi / 3 + turn) + y * math.sin(k * math.pi / 3 + turn) for k in range(6)], 0)
    head, socket, flat = hexagon(math.pi / 6), hexagon(0), BOLT_HEAD_RADIUS_M * 1e3 * math.cos(math.pi / 6)
    in_head, in_socket = head < flat, socket < 5
    height = np.where(in_head, -.9 * np.clip(1 - (flat - head) / 1.6, 0, 1) ** 2,
                      -.8 * np.clip(1 - (bolt_m * 500 - np.maximum(abs(x), abs(y))) / 1.5, 0, 1) ** 2)
    height -= np.where(in_socket, 2.2 * np.clip((5 - socket) / .6, 0, 1), 0)
    rough = np.where(in_head, .75, 1.0) + np.where(in_socket, .25, 0)
    occlusion = np.where(in_head, np.where(in_socket, .45, 1), 1 - .5 * np.exp(-np.clip(head - flat, 0, None) / 2.2))
    return height, rough, occlusion, texel_mm


def write_trim_sheet(bolt_m):
    slope_x, slope_y, rough, occlusion = np.zeros((SHEET_H, SHEET_W)), np.zeros((SHEET_H, SHEET_W)), np.ones((SHEET_H, SHEET_W)), np.ones((SHEET_H, SHEET_W))
    height, rim_rough, rim_occlusion = rim_profile()
    slope_y[:RIM_ROWS] = (np.gradient(height) / RIM_TEXEL_MM)[:, None]
    rough[:RIM_ROWS], occlusion[:RIM_ROWS] = rim_rough[:, None], rim_occlusion[:, None]
    face, rough[BOLT_CELL:], occlusion[BOLT_CELL:], texel_mm = bolt_face(bolt_m)
    slope_y[BOLT_CELL:], slope_x[BOLT_CELL:] = np.gradient(face, texel_mm)
    normal = np.stack([-slope_x, slope_y, np.ones_like(slope_x)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    write_png(OUT / 'trim_normal.png', normal * .5 + .5)
    write_png(OUT / 'trim_orm.png', np.stack([occlusion, rough, np.ones_like(rough)], -1))


class Surface:
    def __init__(self):
        self.rows, self.indices = [], []

    def polygon(self, points, normal=None, uv=None):
        points = np.asarray(points, float)
        area = sum(np.cross(points[k] - points[0], points[k + 1] - points[0]) for k in range(1, len(points) - 1))
        if np.linalg.norm(area) < 1e-12:
            return
        normal = area / np.linalg.norm(area) if normal is None else np.asarray(normal, float)
        base, inward = len(self.rows), area @ normal < 0
        for k, point in enumerate(points):
            self.rows.append([*point, *normal, *(uv[k] if uv is not None else (0, 0))])
        for k in range(1, len(points) - 1):
            self.indices += [base, base + k + 1, base + k] if inward else [base, base + k, base + k + 1]

    def packed(self):
        """Y-up rows, equal ones once, in value order: the same elements give the same bytes."""
        rows = np.array(self.rows)
        p, n, uv = rows[:, :3], rows[:, 3:6], rows[:, 6:]
        y_up = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], -1)
        rows = np.hstack([np.round(y_up(p), 5), np.round(y_up(n), 4), np.round(uv, 6)]).astype('<f4') + 0.0
        rows, inverse = np.unique(rows, axis=0, return_inverse=True)
        return rows, inverse.reshape(-1)[np.array(self.indices)].astype('<u4')


def box_frame(vertices):
    """Centre, unit axes (along, across, outward) and sizes of a production_detail.box."""
    edges = [vertices[k] - vertices[0] for k in (4, 2, 1)]
    sizes = [np.linalg.norm(e) for e in edges]
    along, across, outward = (e / size for e, size in zip(edges, sizes))
    return vertices.mean(0), along, across, outward, sizes


def add_bolt(surface, vertices):
    centre, along, _, outward, (size, _, height) = box_frame(vertices)
    first_row = len(surface.rows)
    across, foot, half = np.cross(outward, along), centre - outward * height / 2, size / 2
    at = lambda a, b, z: foot + along * a + across * b + outward * z
    on_sheet = lambda a, b: (.5 + a / size, (BOLT_CELL * 1.5 + b / size * BOLT_CELL) / SHEET_H)
    plate = [(-half, -half), (half, -half), (half, half), (-half, half)]
    head = [(BOLT_HEAD_RADIUS_M * math.cos(k * math.pi / 3), BOLT_HEAD_RADIUS_M * math.sin(k * math.pi / 3)) for k in range(6)]
    for ring, low, high in ((plate, 0, BOLT_SEAT_M + EMBED_M), (head, BOLT_SEAT_M + EMBED_M, height - EMBED_M)):
        surface.polygon([at(*p, high) for p in ring], outward, [on_sheet(*p) for p in ring])
        for a, b in zip(ring, ring[1:] + ring[:1]):
            side = along * (a[0] + b[0]) + across * (a[1] + b[1])
            surface.polygon([at(*a, low), at(*b, low), at(*b, high), at(*a, high)], side / np.linalg.norm(side), [(.5, (FLAT_ROW + .5) / SHEET_H)] * 4)
    made = np.array(surface.rows[first_row:])[:, :3] - centre
    outside = max(np.abs(made @ axis).max() - extent / 2 for axis, extent in ((along, size), (across, size), (outward, height)))
    if outside > ENVELOPE_TOLERANCE_M:
        raise ValueError(f'a bolt leaves its element box by {outside * 1e3:.3f} mm')


def add_rimmed_panel(surfaces, material, vertices, faces, rim_m):
    """The panel's own faces; the clamping rim between its second and third vertex ring takes the trim sheet, metres along its edge."""
    count = len(vertices) // 4
    rim_edge = np.vstack([vertices[count:2 * count], vertices[count:count + 1]])
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rim_edge, axis=0), axis=1))])
    for face in faces:
        if {i // count for i in face} != {1, 2}:
            surfaces['panels', material, 'plain'].polygon(vertices[list(face)])
            continue
        corners = {i % count for i in face}
        first = count - 1 if corners == {0, count - 1} else min(corners)
        uv = [(along[first if i % count == first else first + 1] / RIM_REPEAT_M, (0 if i // count == 1 else rim_m * 1e3 / RIM_TEXEL_MM) / SHEET_H) for i in face]
        surfaces['panels', material, 'trim'].polygon(vertices[list(face)], None, uv)


def doubled_area(u, v, w):
    return (v[..., 0] - u[..., 0]) * (w[..., 1] - u[..., 1]) - (v[..., 1] - u[..., 1]) * (w[..., 0] - u[..., 0])


def polygon_area(points):
    return abs(sum(doubled_area(points[0], points[k], points[k + 1]) for k in range(1, len(points) - 1))) / 2


def clipped(polygon, triangle):
    """A convex polygon inside a triangle, both (y, z), the triangle anticlockwise."""
    for a, b in zip(triangle, np.roll(triangle, -1, 0)):
        side = [doubled_area(a, b, p) for p in polygon]
        kept = []
        for k, (p, q) in enumerate(zip(polygon, np.roll(polygon, -1, 0))):
            s, t = side[k], side[(k + 1) % len(polygon)]
            if s >= 0:
                kept.append(p)
            if (s > 0) != (t > 0) and s != t:
                kept.append(p + (q - p) * s / (s - t))
        polygon = np.array(kept)
        if len(polygon) < 3:
            return None
    return polygon


class PanelFaces:
    """The cladding's aft faces, which a letter is painted on: nothing is painted over a seam."""
    def __init__(self, surfaces):
        corners = np.concatenate([np.array(s.rows)[np.array(s.indices)].reshape(-1, 3, 8)
                                  for (family, material, _), s in sorted(surfaces.items()) if family == 'panels' and material != 'xf_joint'])
        aft = corners[corners[:, 0, 3] < -.1]
        self.triangles, self.normals = aft[..., :3], aft[:, 0, 3:6]
        backward = doubled_area(*self.triangles[..., 1:].transpose(1, 0, 2)) < 0
        self.triangles[backward] = self.triangles[backward][:, ::-1]
        self.low, self.high = self.triangles[..., 1:].min(1), self.triangles[..., 1:].max(1)

    def under(self, outline):
        near = np.flatnonzero(((self.low < outline.max(0)) & (self.high > outline.min(0))).all(1))
        for k in near:
            piece = clipped(outline, self.triangles[k][:, 1:])
            if piece is not None:
                yield piece, self.triangles[k][0], self.normals[k]


def letters(element):
    """The drawn letters of one line, left to right: character, outline points in cap heights from the line's centre, triangles."""
    vertices, faces = production.text_geometry(bpy.context.scene.collection, element)
    offset = (np.array(vertices) - element['centre']) / element['height']
    flat = np.stack([offset @ np.array(element['right']), offset @ np.array(element['up'])], -1)
    outward = np.cross(element['right'], element['up'])
    front = [f for f in faces if all((offset[i] @ outward) > 0 for i in f)]
    group = list(range(len(flat)))
    def root(i):
        while group[i] != i:
            i = group[i]
        return i
    for face in front:
        for i in face[1:]:
            group[root(i)] = root(face[0])
    drawn = {}
    for face in front:
        drawn.setdefault(root(face[0]), []).extend([(face[0], face[k], face[k + 1]) for k in range(1, len(face) - 1)])
    shapes = sorted((flat[np.array(triangles)] for triangles in drawn.values()), key=lambda t: t[..., 0].min())
    characters = element['text'].replace(' ', '')
    if len(shapes) != len(characters):
        raise ValueError(f"{element['text']}: {len(shapes)} drawn letters for {len(characters)} characters")
    return list(zip(characters, shapes))


def signed_distance(points, triangles):
    a, b, c = triangles.transpose(1, 0, 2)
    sides = np.stack([doubled_area(p, q, points[:, None]) for p, q in ((a, b), (b, c), (c, a))])
    inside = ((sides >= 0).all(0) | (sides <= 0).all(0)).any(1)
    edges = {}
    for triangle in np.round(triangles, 6).tolist():
        for p, q in zip(triangle, triangle[1:] + triangle[:1]):
            edges.setdefault(frozenset((tuple(p), tuple(q))), []).append((p, q))
    start, end = np.array([e[0] for e in edges.values() if len(e) == 1]).transpose(1, 0, 2)
    step = end - start
    t = np.clip(((points[:, None] - start) * step).sum(-1) / np.maximum((step ** 2).sum(-1), 1e-18), 0, 1)
    away = np.linalg.norm(points[:, None] - start - t[..., None] * step, axis=-1).min(1)
    return np.where(inside, away, -away)


class LetterAtlas:
    """One distance field per character, in the alpha channel: a page without the card shader still reads it as a cut-out letter."""
    def __init__(self):
        self.field, self.cells = np.zeros((ATLAS_H, ATLAS_W)), {}
        x, y = self.corner(SOLID_CELL)
        self.field[y:y + GLYPH_CELL, x:x + GLYPH_CELL] = 1

    @staticmethod
    def corner(cell):
        return cell % (ATLAS_W // GLYPH_CELL) * GLYPH_CELL, cell // (ATLAS_W // GLYPH_CELL) * GLYPH_CELL

    def place(self, character, outline):
        """The card's extent round the drawn letter in cap heights, and the same extent on the atlas."""
        low, high = outline.reshape(-1, 2).min(0), outline.reshape(-1, 2).max(0)
        middle, half = (low + high) / 2, (high - low) / 2 + LETTER_PAD_CAPS
        if character not in self.cells:
            cell = self.cells[character] = len(self.cells)
            if cell >= SOLID_CELL or max(half) * CAP_PX > GLYPH_CELL / 2:
                raise ValueError(f'letter {character!r} does not fit the atlas')
            x, y = self.corner(cell)
            row, column = np.mgrid[0:GLYPH_CELL, 0:GLYPH_CELL] + .5 - GLYPH_CELL / 2
            points = np.stack([column.ravel(), -row.ravel()], -1) / CAP_PX + middle
            self.field[y:y + GLYPH_CELL, x:x + GLYPH_CELL] = (.5 + signed_distance(points, outline).reshape(GLYPH_CELL, -1) * CAP_PX / 2 / SPREAD_PX).clip(0, 1)
        x, y = self.corner(self.cells[character])
        centre = np.array([x, y]) + GLYPH_CELL / 2
        size = np.array([ATLAS_W, ATLAS_H])
        return middle, half, (centre - half * CAP_PX) / size, (centre + half * CAP_PX) / size

    def solid(self):
        return (np.array(self.corner(SOLID_CELL)) + GLYPH_CELL / 2) / (ATLAS_W, ATLAS_H)

    def write(self):
        write_png(OUT / 'marks.png', np.stack([np.ones_like(self.field), self.field], -1))


def add_tick(surface, centre, right, up, half, uv):
    surface.polygon([centre + right * a * half[0] + up * b * half[1] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], np.cross(right, up), [uv] * 4)


def paint_letter(surface, panels, centre, right, up, half, uv_low, uv_high):
    """One letter on the panel faces under it, seen along the ship, CARD_LIFT_M aft of them."""
    corners = np.array([centre + right * a * half[0] + up * b * half[1] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])[:, 1:]
    if doubled_area(*corners[:3]) < 0:
        corners = corners[::-1]
    to_card = np.linalg.inv(np.stack([right[1:], up[1:]], 1))
    for piece, on_face, normal in panels.under(corners):
        aft = on_face[0] - ((piece - on_face[1:]) @ normal[1:]) / normal[0] - CARD_LIFT_M
        across, height = ((piece - centre[1:]) @ to_card.T / half).T
        uv = np.stack([uv_low[0] + (across + 1) / 2 * (uv_high[0] - uv_low[0]), uv_low[1] + (1 - height) / 2 * (uv_high[1] - uv_low[1])], -1)
        surface.polygon(np.column_stack([aft, piece]), normal, uv)


def painted_share(panels, line, outline):
    """How much of a drawn letter's strokes has a panel behind it; the rest falls on a seam."""
    to_ship = np.stack([line['right'], line['up']])[:, 1:] * line['height']
    strokes = np.array(line['centre'])[1:] + outline @ to_ship
    painted = sum(polygon_area(piece) for stroke in strokes for piece, _, _ in panels.under(stroke if doubled_area(*stroke) > 0 else stroke[::-1]))
    return painted / sum(polygon_area(stroke) for stroke in strokes)


def is_captive_bolt(element, bolt_m):
    if element['family'] != 'fasteners' or element['material'] != 'xf_fastener' or len(element['vs']) != 8:
        return False
    return np.allclose(sorted(box_frame(np.array(element['vs']))[4]), sorted((*bolt_m[:2], bolt_m[2] + .004)), atol=1e-6)


def build(spec):
    brow = production_detail.params(spec, 'm8_forward')['brow']
    bolt_m, rim_m = brow['retainer']['bolt_m'], brow['panel']['rim_m']
    atlas, lines, counts = LetterAtlas(), [], dict(bolts=0, rimmed_panels=0, letters=0, ticks=0)

    class Surfaces(dict):
        def __missing__(self, key):
            return self.setdefault(key, Surface())
    surfaces = Surfaces()
    for element in production_detail.elements(spec, ASSEMBLY):
        family, material = element['family'], element['material']
        if family not in ('fasteners', 'panels', 'markings'):
            continue
        if 'text' in element:
            lines.append(element)
            continue
        vertices = np.array(element['vs'])
        if family == 'markings':
            centre, along, across, outward, (width, height, thickness) = box_frame(vertices)
            along = along if np.cross(along, across) @ outward > 0 else -along
            add_tick(surfaces[family, material, 'card'], centre + outward * thickness / 2, along, across, (width / 2, height / 2), atlas.solid())
            counts['ticks'] += 1
        elif is_captive_bolt(element, bolt_m):
            add_bolt(surfaces[family, material, 'trim'], vertices)
            counts['bolts'] += 1
        elif family == 'panels' and 'Prod_BrowPanel_' in element['name'] and material != brow['lane_material']:
            add_rimmed_panel(surfaces, material, vertices, element['fs'], rim_m)
            counts['rimmed_panels'] += 1
        else:
            for face in element['fs']:
                surfaces[family, material, 'plain'].polygon(vertices[list(face)])
    panels, least_painted = PanelFaces(surfaces), 1
    for line in lines:
        right, up = np.array(line['right']), np.array(line['up'])
        for character, outline in letters(line):
            middle, half, uv_low, uv_high = atlas.place(character, outline)
            centre = np.array(line['centre']) + (right * middle[0] + up * middle[1]) * line['height']
            paint_letter(surfaces['markings', line['material'], 'card'], panels, centre, right, up, half * line['height'], uv_low, uv_high)
            share = painted_share(panels, line, outline)
            if share < PAINTED_SHARE_MIN:
                raise ValueError(f"{line['text']}: only {share:.0%} of the strokes of {character!r} lie on a panel")
            counts['letters'] += 1
            least_painted = min(least_painted, share)
    write_trim_sheet(bolt_m[0])
    atlas.write()
    blob, primitives = b'', []
    for (family, material, kind), surface in sorted(surfaces.items()):
        rows, indices = surface.packed()
        primitives.append(dict(object=production_detail.object_name(ASSEMBLY, family), material=material, kind=kind, at=len(blob), vertices=len(rows), indices=len(indices)))
        blob += rows.tobytes() + indices.tobytes()
    (OUT / 'surface.bin').write_bytes(blob)
    (OUT / 'surface.json').write_text(json.dumps(dict(assembly=ASSEMBLY, counts=counts, card_lift_m=CARD_LIFT_M, least_painted_share=round(float(least_painted), 3), primitives=primitives), indent=1))
    print('SHIP3D_SURFACE', counts, f'least painted letter {least_painted:.3f}', len(blob))


OUT.mkdir(parents=True, exist_ok=True)
build(load(ROOT)[0])
