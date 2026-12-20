#!/usr/bin/env python3
"""Discover imagery (#156): portrait crops derived from the committed WOS thumbnails, plus the record of every Discover picture.

  python3 work/wayfarer-discover-media/crops.py          # writes out/*.webp and media.json next to this file

Wide pictures reuse web/thumbs/ unchanged. Portrait pictures crop the largest committed WebP of the same subject at native
resolution (never upscaled), so the result is reproducible from the repository alone, without Blender, a site build or a browser."""

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from web_export import START_IMAGE_BUDGET as START_IMAGE_BUDGET_BYTES  # noqa: E402

HERE = Path(__file__).resolve().parent
THUMBS = ROOT / 'web/thumbs'
OUT = HERE / 'out'
WEBP_QUALITY = 78
PORTRAIT_RATIO = (4, 5)

SUBJECTS = {
    'ship': {
        'wide': ['ship-side-960.webp', 'ship-side-1920.webp'],
        'portrait_source': 'ship-3d-960.webp',
        'portrait_box': (528, 0, 960, 540),
        'portrait_alt': 'The bow half of Wayfarer from three-quarter view: the closed Bow Shield in front of the tank farm',
        'text_space': 'wide: dark bands above and below the hull; portrait: the empty upper left third',
    },
    'drive': {
        'wide': ['sim-build-480.webp', 'sim-build-960.webp'],
        'portrait_source': 'sim-build-960.webp',
        'portrait_box': (180, 0, 612, 540),
        'portrait_alt': 'The drive engines at the stern of Wayfarer, their exhaust cones drawn behind them, the radiator wing beside the spine',
        'text_space': 'wide: upper and lower left between the exhaust cones; portrait: bottom fifth, behind the scrim',
    },
    'habitat': {
        'wide': ['interior-480.webp', 'interior-960.webp'],
        'portrait_source': 'interior-960.webp',
        'portrait_box': (264, 0, 696, 540),
        'portrait_alt': 'Inside a habitat ring: the ladder well rising to the spoke hatch, the door of the next room beside it',
        'text_space': 'wide and portrait: bottom fifth behind the scrim; the walls are light grey, so text never sits on them unscreened',
    },
    'technical': {
        'wide': ['engineering-480.webp'],
        'portrait_source': 'engineering-960.webp',
        'portrait_box': (240, 0, 672, 540),
        'portrait_alt': 'Wayfarer in subsystem colours: the radiator wings along the spine, the habitat ring and the start of the tank farm, each subsystem in its own colour',
        'text_space': 'wide: lower left and upper right are empty space; portrait: the empty top and bottom left corners',
    },
}


def start_page_image_bytes(records):
    largest_wide = sum(max(record['wide']['bytes'].values()) for record in records.values())
    return largest_wide + sum(record['portrait']['bytes'] for record in records.values())


def portrait_size(box):
    width, height = box[2] - box[0], box[3] - box[1]
    if width * PORTRAIT_RATIO[1] != height * PORTRAIT_RATIO[0]:
        sys.exit(f'portrait box {box} is not {PORTRAIT_RATIO[0]}:{PORTRAIT_RATIO[1]}')
    return width, height


def thumb_record(file_name):
    records = json.loads((THUMBS / 'thumbs.json').read_text())['thumbs']
    for name, record in records.items():
        if file_name in record['files']:
            return name, record
    sys.exit(f'{file_name} is not in web/thumbs/thumbs.json')


def make_portrait(subject, spec):
    box = spec['portrait_box']
    width, height = portrait_size(box)
    source = Image.open(THUMBS / spec['portrait_source']).convert('RGB')
    target = OUT / f'discover-{subject}-portrait-{width}.webp'
    source.crop(box).save(target, 'WEBP', quality=WEBP_QUALITY, method=6)
    return {'file': f'out/{target.name}', 'bytes': target.stat().st_size, 'size': [width, height]}


def main():
    OUT.mkdir(exist_ok=True)
    records = {}
    for subject, spec in SUBJECTS.items():
        thumb, record = thumb_record(spec['portrait_source'])
        records[subject] = {
            'class': record['class'],
            'source_thumb': thumb,
            'source_method': record['method'],
            'model': (record.get('model') or {}).get('identity'),
            'wide': {'files': [f'web/thumbs/{f}' for f in spec['wide']],
                     'bytes': {f: (THUMBS / f).stat().st_size for f in spec['wide']},
                     'alt': thumb_record(spec['wide'][-1])[1]['alt']},
            'portrait': {**make_portrait(subject, spec), 'source': f'web/thumbs/{spec["portrait_source"]}',
                         'box': list(spec['portrait_box']), 'quality': WEBP_QUALITY, 'alt': spec['portrait_alt']},
            'text_space': spec['text_space'],
        }
    start_image_bytes = start_page_image_bytes(records)
    (HERE / 'media.json').write_text(json.dumps({'contract': 'WF_DISCOVER_MEDIA_DRAFT', 'start_image_budget_bytes': START_IMAGE_BUDGET_BYTES,
                                                 'start_image_bytes': start_image_bytes, 'subjects': records}, indent=1) + '\n')
    for subject, record in records.items():
        print(f'{subject:10s} portrait {record["portrait"]["bytes"]:6d} B  wide {sum(record["wide"]["bytes"].values()):6d} B')
    print(f'start page pictures {start_image_bytes} B of {START_IMAGE_BUDGET_BYTES} B (largest file of each picture, tools/web_export.py rule)')


if __name__ == '__main__':
    main()
