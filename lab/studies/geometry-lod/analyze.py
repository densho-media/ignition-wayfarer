"""#126: combine the staged variants' bytes, identity comparisons, native stills and bench records into results/summary.json and the
matched-view sheets in results/stills/. Lab code: nothing in src, tests, tools, web or CI reads it.

  python3 lab/studies/geometry-lod/analyze.py --staged <stage.py --out dir> --web <dir of bench.mjs records>
      --three-stills <dir with plain/ and meshopt/ stills> --out <results dir>

Image measures against the full-detail reference (nolod: every mesh at LOD0), per fixed view and per dolly step:
  mad        mean absolute difference over RGB, in 0-255 steps
  over16     share of pixels whose largest channel difference exceeds 16
  silhouette share of pixels whose coverage (not the clear colour) differs from the reference
LOD threshold: the current variant at mesh_lod_threshold 4 and 16 px (native-threshold-<px>.json, stills-th<px>/), against the same
reference. Transitions: along the dolly, the change from one step to the next beyond what the reference changes between the same two poses
(excess_step_mad), and the number of steps where the primitive count does not fall monotonically with distance.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

CLEAR = np.array([0.025, 0.035, 0.05]) * 255
VARIANTS = ('current', 'selective', 'nolod', 'meshopt')
REFERENCE = 'nolod'


def load(path):
    return np.asarray(Image.open(path).convert('RGB'), dtype=np.int16)


def coverage(img):
    return np.abs(img - CLEAR).max(axis=2) > 6


def measure(img, ref):
    d = np.abs(img - ref)
    return {'mad': round(float(d.mean()), 3), 'over16': round(float((d.max(axis=2) > 16).mean()), 5),
            'silhouette': round(float((coverage(img) != coverage(ref)).mean()), 5)}


def median(xs):
    xs = sorted(x for x in xs if x is not None)
    return xs[len(xs) // 2] if xs else None


def web_medians(runs):
    """Medians over runs of one page: load and decode, PSS at the end, and per view frame time, draw calls and primitives."""
    pages = [r['page'] for r in runs]
    load = pages[0].get('load', {})
    out = {'runs': len(runs), 'errors': sum(len(r['errors']) for r in runs), 'wire_bytes': median(r['wire_bytes'] for r in runs),
           'seconds_to_result': median(r['seconds_to_result'] for r in runs),
           'pss_total_mb': median(r['pss']['total_mb'] for r in runs), 'pss_renderer_mb': median(r['pss']['renderer_mb'] for r in runs),
           'pss_gpu_mb': median(r['pss']['gpu_mb'] for r in runs)}
    for key in ('load_ms', 'parse_ms', 'instantiate_ms'):
        if key in load:
            out[key] = median(p['load'][key] for p in pages)
    for key in ('fetch_ms', 'decode_ms', 'compile_ms', 'bytes'):
        if key in pages[0]:
            out[key] = median(p[key] for p in pages)
    if 'memory' in pages[0]:
        out['godot_buffer_mb'] = median(p['memory']['buffer_mb'] for p in pages)
    out['views'] = {view: {k: median(p['views'][view][k] for p in pages) for k in ('frame_ms_median', 'frame_ms_p95', 'draw_calls', 'primitives')}
                    for view in pages[0]['views']}
    return out


def sheet(staged, view, out):
    """reference | current | selective | meshopt | |current - reference| x8, each 640 x 400."""
    tiles = []
    for v in ('nolod', 'current', 'selective', 'meshopt'):
        p = staged / v / 'stills' / f'{view}.png'
        if p.exists():
            tiles.append(Image.open(p).convert('RGB').resize((640, 400), Image.LANCZOS))
    ref, cur = staged / 'nolod/stills' / f'{view}.png', staged / 'current/stills' / f'{view}.png'
    if ref.exists() and cur.exists():
        diff = np.clip(np.abs(load(cur) - load(ref)) * 8, 0, 255).astype(np.uint8)
        tiles.append(Image.fromarray(diff).resize((640, 400), Image.LANCZOS))
    canvas = Image.new('RGB', (640 * len(tiles), 400))
    for i, t in enumerate(tiles):
        canvas.paste(t, (640 * i, 0))
    canvas.save(out / f'{view}.webp', quality=82)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--staged', type=Path, required=True)
    ap.add_argument('--web', type=Path, required=True)
    ap.add_argument('--three-stills', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    staged, out = a.staged.resolve(), a.out.resolve()
    (out / 'stills').mkdir(parents=True, exist_ok=True)
    summary = {'bytes': json.loads((staged / 'bytes.json').read_text()), 'identity': {}, 'native': {}, 'web': {}, 'images': {},
               'dolly': {}, 'reference': REFERENCE}
    for p in sorted(staged.glob('compare-*.json')):
        summary['identity'][p.stem.replace('compare-', '')] = json.loads(p.read_text())
    native = {v: json.loads((staged / v / 'native.json').read_text()) for v in VARIANTS if (staged / v / 'native.json').exists()}
    views = list(native[REFERENCE]['views'])
    for v, rec in native.items():
        summary['native'][v] = {'renderer': rec['renderer'], 'size': rec['size'], 'load': rec['load'], 'memory': rec['memory'],
                                'views': rec['views']}
        summary['images'][v] = {view: measure(load(staged / v / 'stills' / f'{view}.png'), load(staged / REFERENCE / 'stills' / f'{view}.png'))
                                for view in views}
        steps = rec['dolly']
        ref_steps = native[REFERENCE]['dolly']
        rows, prev, prev_ref = [], None, None
        for s, r in zip(steps, ref_steps):
            img = load(staged / v / 'stills' / f"{s['id']}.png")
            ref = load(staged / REFERENCE / 'stills' / f"{s['id']}.png")
            row = {'distance_m': round(s['distance_m'], 1), 'primitives': s['primitives'], 'draw_calls': s['draw_calls'],
                   'reference_primitives': r['primitives'], **measure(img, ref)}
            if prev is not None:
                row['excess_step_mad'] = round(float(np.abs(img - prev).mean() - np.abs(ref - prev_ref).mean()), 3)
            rows.append(row)
            prev, prev_ref = img, ref
        rises = sum(1 for x, y in zip(rows, rows[1:]) if y['primitives'] > x['primitives'])
        summary['dolly'][v] = {'steps': rows, 'primitive_rises': rises,
                               'max_mad': max(r['mad'] for r in rows), 'max_silhouette': max(r['silhouette'] for r in rows),
                               'max_excess_step_mad': max(r.get('excess_step_mad', 0) for r in rows)}
    for v in VARIANTS:
        phone = staged / v / 'native-phone.json'
        if phone.exists():
            rec = json.loads(phone.read_text())
            summary.setdefault('phone_primitives', {})[v] = {'size': rec['size'], 'views': {k: x['primitives'] for k, x in rec['views'].items()},
                                                             'dolly': [[round(d['distance_m'], 1), d['primitives']] for d in rec['dolly']]}
    for th in (4, 16):
        rec_path, stills = staged / 'current' / f'native-threshold-{th}.json', staged / 'current' / f'stills-th{th}'
        if rec_path.exists() and stills.exists():
            rec = json.loads(rec_path.read_text())
            summary.setdefault('lod_threshold', {})[f'{th}px'] = {
                'views': {k: {'primitives': x['primitives'], 'frame_ms_median': x['frame_ms_median'], 'frame_ms_p95': x['frame_ms_p95'],
                              **measure(load(stills / f'{k}.png'), load(staged / REFERENCE / 'stills' / f'{k}.png'))}
                          for k, x in rec['views'].items()},
                'dolly': [{'distance_m': round(d['distance_m'], 1), 'primitives': d['primitives'],
                           **measure(load(stills / f"{d['id']}.png"), load(staged / REFERENCE / 'stills' / f"{d['id']}.png"))}
                          for d in rec['dolly']]}
    for view in views:
        sheet(staged, view, out / 'stills')
    groups = {}
    for p in sorted(a.web.glob('*.json')):
        groups.setdefault(p.stem.rsplit('-', 1)[0], []).append(json.loads(p.read_text()))
    for name, runs in groups.items():
        summary['web'][name] = web_medians(runs)
    if a.three_stills:
        summary['three_images'] = {p.stem: measure(load(p), load(a.three_stills / 'plain' / p.name))
                                   for p in sorted((a.three_stills / 'meshopt').glob('*.png'))}
    (out / 'summary.json').write_text(json.dumps(summary, indent=1) + '\n')
    print(json.dumps({v: {view: summary['images'][v][view] for view in views} for v in summary['images']}, indent=1))


if __name__ == '__main__':
    main()
