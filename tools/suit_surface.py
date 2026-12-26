"""The lighter EVA suit (#348, from #311): one material kind and one small texture sheet for the exported suit GLB.

    python3 tools/suit_surface.py eva_instructor.glb [--out lighter.glb]

`convert` changes only how surfaces are described; positions, normals, skin, morph targets, clips, nodes and extras keep their bytes:
  vertex colours  dropped where they are white or where Godot leaves them unused; where they vary (gloves) a ramp texture replaces them
  texture sheet   the suit shows the crew sheet's hood, face, neck and eyes only: those charts move by whole blocks of texels, so every
                  drawn texel stays as it was, and the clothing under the suit leaves the package
  roughness       copied to the red channel, where the ship's materials read it
`stage_import_settings` asks Godot for Basis Universal (UASTC) on that sheet; godot/scripts/eva/suit_surface.gd applies the shared material
kind and unpacks the sheet where a browser offers no compressed format. Standard library only; the same input gives the same bytes.
"""
import argparse
import json
from pathlib import Path
import struct
import zlib

GLB_HEADER, CHUNK_HEADER = struct.Struct('<4sII'), struct.Struct('<I4s')
COMPONENTS = {5121: ('B', 255), 5123: ('H', 65535), 5125: ('I', 1), 5126: ('f', 1)}
WIDTHS = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
FLOAT, ARRAY_BUFFER = 5126, 34962
UNUSED_COLOUR_MATERIAL = 'Pressure_Garment'
RAMP_WIDTH, RAMP_HEIGHT, RAMP_MARGIN = 1024, 4, 32
CHART_BLOCK, CHART_MARGIN = 16, 16
SHEET_SIZE = (1024, 2048)
SHEET_IMPORT = {'compress/mode': 4, 'compress/uastc_level': 2, 'mipmaps/generate': 'true', 'detect_3d/compress_to': 0}
RAMP_IMPORT = {'compress/mode': 0, 'mipmaps/generate': 'false', 'detect_3d/compress_to': 0}


class Glb:
    def __init__(self, path):
        data = Path(path).read_bytes()
        json_bytes = CHUNK_HEADER.unpack_from(data, GLB_HEADER.size)[0]
        start = GLB_HEADER.size + CHUNK_HEADER.size
        self.doc = json.loads(data[start:start + json_bytes])
        self.views = [data[(o := start + json_bytes + CHUNK_HEADER.size + v.get('byteOffset', 0)):o + v['byteLength']] for v in self.doc['bufferViews']]

    def primitives(self):
        for mesh in self.doc['meshes']:
            for primitive in mesh['primitives']:
                yield mesh['name'], primitive, self.doc['materials'][primitive['material']]

    def read(self, index):
        accessor = self.doc['accessors'][index]
        view = self.doc['bufferViews'][accessor['bufferView']]
        code, scale = COMPONENTS[accessor['componentType']]
        width = WIDTHS[accessor['type']]
        if view.get('byteStride') not in (None, width * struct.calcsize(code)) or 'sparse' in accessor:
            raise ValueError('suit GLB: interleaved or sparse data is not supported')
        values = struct.unpack_from(f"<{accessor['count'] * width}{code}", self.views[accessor['bufferView']], accessor.get('byteOffset', 0))
        if accessor.get('normalized'):
            values = [v / scale for v in values]
        return [values[i:i + width] for i in range(0, len(values), width)]

    def add_view(self, data, **fields):
        self.doc['bufferViews'].append(fields)
        self.views.append(data)
        return len(self.views) - 1

    def add_uv(self, uv):
        flat = [c for pair in uv for c in pair]
        data = struct.pack(f'<{len(flat)}f', *flat)
        stored = list(struct.iter_unpack('<2f', data))
        self.doc['accessors'].append({'bufferView': self.add_view(data, target=ARRAY_BUFFER), 'componentType': FLOAT, 'count': len(uv), 'type': 'VEC2',
                                      'min': [min(p[k] for p in stored) for k in (0, 1)], 'max': [max(p[k] for p in stored) for k in (0, 1)]})
        return len(self.doc['accessors']) - 1

    def image_of(self, texture):
        return self.doc['images'][self.doc['textures'][texture['index']]['source']]

    def save(self, path):
        """Writes only what is still referenced, in the order of the source file."""
        doc = self.doc
        used = sorted(_accessors_in_use(doc))
        renumber = {old: new for new, old in enumerate(used)}
        _renumber_accessors(doc, renumber)
        doc['accessors'] = [doc['accessors'][i] for i in used]
        sparse = [a['sparse'][part] for a in doc['accessors'] if 'sparse' in a for part in ('indices', 'values')]
        holders = doc['accessors'] + sparse + doc.get('images', [])
        views = sorted({h['bufferView'] for h in holders if 'bufferView' in h})
        place = {old: new for new, old in enumerate(views)}
        for holder in holders:
            if 'bufferView' in holder:
                holder['bufferView'] = place[holder['bufferView']]
        body, records = bytearray(), []
        for i in views:
            fields = {k: v for k, v in doc['bufferViews'][i].items() if k not in ('buffer', 'byteOffset', 'byteLength')}
            records.append({'buffer': 0, 'byteOffset': len(body), 'byteLength': len(self.views[i]), **fields})
            body += self.views[i] + bytes(-len(self.views[i]) % 4)
        doc['bufferViews'], doc['buffers'] = records, [{'byteLength': len(body)}]
        text = json.dumps(doc, separators=(',', ':')).encode()
        text += b' ' * (-len(text) % 4)
        total = GLB_HEADER.size + 2 * CHUNK_HEADER.size + len(text) + len(body)
        Path(path).write_bytes(GLB_HEADER.pack(b'glTF', 2, total) + CHUNK_HEADER.pack(len(text), b'JSON') + text + CHUNK_HEADER.pack(len(body), b'BIN\0') + body)


def _accessor_slots(doc):
    for mesh in doc['meshes']:
        for primitive in mesh['primitives']:
            for attributes in (primitive['attributes'], *primitive.get('targets', [])):
                yield from ((attributes, name) for name in attributes)
            if 'indices' in primitive:
                yield primitive, 'indices'
    for skin in doc.get('skins', []):
        if 'inverseBindMatrices' in skin:
            yield skin, 'inverseBindMatrices'
    for animation in doc.get('animations', []):
        for sampler in animation['samplers']:
            yield sampler, 'input'
            yield sampler, 'output'


def _accessors_in_use(doc):
    return {holder[key] for holder, key in _accessor_slots(doc)}


def _renumber_accessors(doc, renumber):
    for holder, key in _accessor_slots(doc):
        holder[key] = renumber[holder[key]]


def read_png(data):
    """8-bit RGB PNG -> (width, height, rows as bytearrays)."""
    position, packed = 8, b''
    while position < len(data):
        length, kind = struct.unpack_from('>I4s', data, position)
        chunk = data[position + 8:position + 8 + length]
        if kind == b'IHDR':
            width, height, *layout = struct.unpack('>IIBBBBB', chunk)
            if layout != [8, 2, 0, 0, 0]:
                raise ValueError(f'suit sheet: expected 8-bit RGB PNG, found {layout}')
        elif kind == b'IDAT':
            packed += chunk
        position += length + 12
    raw, stride, rows = zlib.decompress(packed), width * 3, []
    above = bytearray(stride)
    for y in range(height):
        start = y * (stride + 1)
        row = bytearray(raw[start + 1:start + 1 + stride])
        _unfilter(raw[start], row, above)
        rows.append(row)
        above = row
    return width, height, rows


def _unfilter(kind, row, above):
    if kind == 2:
        row[:] = bytes((a + b) & 255 for a, b in zip(row, above))
    elif kind:
        for i in range(len(row)):
            left, up, corner = (row[i - 3], above[i], above[i - 3]) if i >= 3 else (0, above[i], 0)
            if kind == 1:
                guess = left
            elif kind == 3:
                guess = (left + up) >> 1
            else:
                estimate = left + up - corner
                guess = min((abs(estimate - left), 0, left), (abs(estimate - up), 1, up), (abs(estimate - corner), 2, corner))[2]
            row[i] = (row[i] + guess) & 255


def write_png(width, height, rows):
    chunk = lambda kind, data: struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(b''.join(b'\0' + bytes(r) for r in rows), 9)) + chunk(b'IEND', b''))


def drop_vertex_colours(glb, report):
    for mesh, primitive, material in glb.primitives():
        if 'COLOR_0' not in primitive['attributes']:
            continue
        colours = [c[:3] for c in glb.read(primitive['attributes'].pop('COLOR_0'))]
        spread = max(max(axis) - min(axis) for axis in zip(*colours))
        if spread < 1e-6 and max(abs(c - 1) for c in colours[0]) < 1e-6:
            report['white_vertex_colours_dropped'] += 1
        elif UNUSED_COLOUR_MATERIAL in material['name']:
            report['unused_vertex_colours_dropped'] += 1
        else:
            if 'TEXCOORD_0' in primitive['attributes'] and 'baseColorTexture' in material['pbrMetallicRoughness']:
                raise ValueError(f'{mesh}: vertex colours on a textured surface')
            if sum(m is material for _, _, m in glb.primitives()) != 1:
                raise ValueError(f"{material['name']}: varying vertex colours on a shared material")
            _use_ramp(glb, primitive, material, colours, report)


def _main_direction(offsets):
    spread = [[sum(o[i] * o[j] for o in offsets) for j in range(3)] for i in range(3)]
    direction = [1.0, 1.0, 1.0]
    for _ in range(200):
        direction = [sum(spread[i][j] * direction[j] for j in range(3)) for i in range(3)]
        length = sum(d * d for d in direction) ** 0.5
        direction = [d / length for d in direction]
    return direction


def _use_ramp(glb, primitive, material, colours, report):
    middle = [sum(axis) / len(colours) for axis in zip(*colours)]
    offsets = [[c - m for c, m in zip(colour, middle)] for colour in colours]
    direction = _main_direction(offsets)
    along = [sum(o * d for o, d in zip(offset, direction)) for offset in offsets]
    low, high = min(along), max(along)
    inner = RAMP_WIDTH - 1 - 2 * RAMP_MARGIN
    row = bytearray()
    for x in range(RAMP_WIDTH):
        t = low + (high - low) * min(max((x - RAMP_MARGIN) / inner, 0), 1)
        row += bytes(round(min(max(m + t * d, 0), 1) * 255) for m, d in zip(middle, direction))
    doc = glb.doc
    doc['images'].append({'bufferView': glb.add_view(write_png(RAMP_WIDTH, RAMP_HEIGHT, [row] * RAMP_HEIGHT)), 'mimeType': 'image/png',
                          'name': 'ramp_' + material['name']})
    doc['textures'].append({'sampler': 0, 'source': len(doc['images']) - 1})
    primitive['attributes']['TEXCOORD_0'] = glb.add_uv([((RAMP_MARGIN + 0.5 + (t - low) / (high - low) * inner) / RAMP_WIDTH, 0.5) for t in along])
    material['pbrMetallicRoughness']['baseColorTexture'] = {'index': len(doc['textures']) - 1}
    material['pbrMetallicRoughness'].pop('baseColorFactor', None)
    report['ramps'][material['name']] = round(max(abs(o - t * d) for offset, t in zip(offsets, along) for o, d in zip(offset, direction)), 5)


def charts(uv, triangles, size):
    """Bounding boxes (x0, y0, x1, y1), in texels on whole blocks, of the connected pieces of a UV layout, margin included."""
    parent = list(range(len(uv)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b, c in triangles:
        parent[root(b)] = root(a)
        parent[root(c)] = root(a)
    boxes = {}
    for i in {i for t in triangles for i in t}:
        x, y = uv[i][0] * size[0], uv[i][1] * size[1]
        box = boxes.setdefault(root(i), [x, y, x, y])
        box[:] = [min(box[0], x), min(box[1], y), max(box[2], x), max(box[3], y)]
    down = lambda v: max(int(v - CHART_MARGIN) // CHART_BLOCK * CHART_BLOCK, 0)
    up = lambda v, limit: min(-(-int(v + 1 + CHART_MARGIN) // CHART_BLOCK) * CHART_BLOCK, limit)
    return [(down(x0), down(y0), up(x1, size[0]), up(y1, size[1])) for x0, y0, x1, y1 in boxes.values()]


def merged(boxes):
    boxes = [list(b) for b in boxes]
    changed = True
    while changed:
        changed = False
        for i, a in enumerate(boxes):
            for j in range(len(boxes) - 1, i, -1):
                b = boxes[j]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    a[:] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
                    del boxes[j]
                    changed = True
    return sorted((tuple(b) for b in boxes), key=lambda b: (b[1] - b[3], b[0], b[1]))


def placed(boxes, size):
    """{box: (x, y)}: each box, tallest first, at the first free block from the top left."""
    places = {}
    for box in boxes:
        width, height = box[2] - box[0], box[3] - box[1]
        spots = ((x, y) for y in range(0, size[1] - height + 1, CHART_BLOCK) for x in range(0, size[0] - width + 1, CHART_BLOCK))
        free = lambda x, y: all(x >= px + b[2] - b[0] or px >= x + width or y >= py + b[3] - b[1] or py >= y + height for b, (px, py) in places.items())
        spot = next((s for s in spots if free(*s)), None)
        if spot is None:
            raise ValueError(f'suit sheet: the charts do not fit {size}')
        places[box] = spot
    return places


def keep_worn_charts(glb, report):
    """Moves the charts the suit shows onto a smaller sheet and copies roughness to red. Whole-block moves keep texels and their blocks."""
    users = [(p, m) for _, p, m in glb.primitives() if 'metallicRoughnessTexture' in m.get('pbrMetallicRoughness', {})]
    materials = {m['name']: m for _, m in users}
    if len(materials) != 1:
        raise ValueError(f'suit sheet: expected one textured material, found {sorted(materials)}')
    surface = next(iter(materials.values()))['pbrMetallicRoughness']
    colour, rough = glb.image_of(surface['baseColorTexture']), glb.image_of(surface['metallicRoughnessTexture'])
    width, height, colour_rows = read_png(glb.views[colour['bufferView']])
    rough_width, rough_height, rough_rows = read_png(glb.views[rough['bufferView']])
    layouts = [(p, glb.read(p['attributes']['TEXCOORD_0']), [i[0] for i in glb.read(p['indices'])]) for p, _ in users]
    boxes = merged(box for _, uv, index in layouts for box in charts(uv, list(zip(*[iter(index)] * 3)), (width, height)))
    places = placed(boxes, SHEET_SIZE)
    for primitive, uv, _ in layouts:
        moved = []
        for u, v in uv:
            box = next((b for b in boxes if b[0] <= u * width <= b[2] and b[1] <= v * height <= b[3]), None)
            dx, dy = (places[box][0] - box[0], places[box][1] - box[1]) if box else (0, 0)
            moved.append(((u * width + dx) / SHEET_SIZE[0], (v * height + dy) / SHEET_SIZE[1]))
        primitive['attributes']['TEXCOORD_0'] = glb.add_uv(moved)
    for row in rough_rows:
        row[0::3] = row[1::3]
    for image, rows, scale in ((colour, colour_rows, 1), (rough, rough_rows, width // rough_width)):
        sheet = [bytearray(SHEET_SIZE[0] // scale * 3) for _ in range(SHEET_SIZE[1] // scale)]
        for (x0, y0, x1, y1), (x, y) in places.items():
            for k in range((y1 - y0) // scale):
                sheet[y // scale + k][x // scale * 3:(x + x1 - x0) // scale * 3] = rows[y0 // scale + k][x0 // scale * 3:x1 // scale * 3]
        image['bufferView'] = glb.add_view(write_png(SHEET_SIZE[0] // scale, SHEET_SIZE[1] // scale, sheet))
    report['charts'] = {str(b): list(p) for b, p in places.items()}
    report['sheet'] = {'from': [width, height, rough_width, rough_height], 'to': [*SHEET_SIZE, SHEET_SIZE[0] // (width // rough_width), SHEET_SIZE[1] // (width // rough_width)]}


def convert(source, target):
    glb = Glb(source)
    report = {'white_vertex_colours_dropped': 0, 'unused_vertex_colours_dropped': 0, 'ramps': {}}
    before = Path(source).stat().st_size
    keep_worn_charts(glb, report)
    drop_vertex_colours(glb, report)
    glb.save(target)
    return {**report, 'glb_bytes': [before, Path(target).stat().st_size]}


def stage_import_settings(characters):
    """Puts every suit's images and their import settings where Godot's glTF import extracts them, so its first import already uses them."""
    for path in sorted(Path(characters).glob('eva_*.glb')):
        glb = Glb(path)
        for image in glb.doc.get('images', []):
            chosen = RAMP_IMPORT if image['name'].startswith('ramp_') else SHEET_IMPORT
            lines = ['[remap]', '', 'importer="texture"', 'type="CompressedTexture2D"', '', '[params]', '', *(f'{k}={v}' for k, v in chosen.items()), '']
            extracted = path.parent / f"{path.stem}_{image['name']}.png"
            extracted.write_bytes(glb.views[image['bufferView']])
            extracted.with_name(extracted.name + '.import').write_text('\n'.join(lines))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('glb', type=Path)
    parser.add_argument('--out', type=Path)
    a = parser.parse_args()
    print(json.dumps(convert(a.glb, a.out or a.glb), indent=1))
