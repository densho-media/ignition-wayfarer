"""Lightweight first view (#128): reduce the bench records and stills to results/summary.json and small committed pictures.
Lab code: nothing in the build, CI or the site reads it.

    python3 lab/studies/lightweight-entry/summarize.py [--bench results/bench] [--stills <stills dir>] [--screens]

Medians over the runs of each page and profile; the opt-in check is the union of every run (it must stay empty). Stills become one
side-by-side picture per profile and pose (preview left, Explore Ship right); --screens also keeps downscaled bench screenshots.
"""
import argparse
import json
import statistics
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
RESULTS = HERE / 'results'
PICTURE_WIDTH_PX = 900
TYPICAL_4G_BITS_PER_S = 12e6


def median(values):
    values = [v for v in values if v is not None]
    return round(statistics.median(values), 3) if values else None


def group_name(record):
    return record['tag'].rsplit('_r', 1)[0]


def reduce_group(records):
    def runs(kind):
        return [r[kind] for r in records if r.get(kind)]
    out = {'runs': len(records), 'class': records[0]['class'], 'webgl': records[0].get('webgl'), 'viewport': records[0]['viewport'],
           'cpu_throttle': records[0]['cpu_throttle'], 'console_errors': sorted({e for r in records for e in r['console_errors']})}
    for kind in ('cold', 'repeat'):
        rs = runs(kind)
        if not rs:
            continue
        wire = [r['network_to_first_interaction']['wire_bytes'] for r in rs]
        out[kind] = {
            'wire_bytes_to_first_interaction': median(wire),
            'requests': median([r['network_to_first_interaction']['requests'] for r in rs]),
            'ready_s': median([r['ready_wall_s'] for r in rs]),
            'first_interaction_ms': median([r['first_interaction_ms'] for r in rs]),
            'typical_4g_transfer_s': round(median(wire) * 8 / TYPICAL_4G_BITS_PER_S, 2),
            'orbit_frame_p50_ms': median([(r['orbit']['frames'] or {}).get('p50_ms') for r in rs]),
            'orbit_frame_p95_ms': median([(r['orbit']['frames'] or {}).get('p95_ms') for r in rs]),
            'orbit_draws': median([r['orbit']['draws'] for r in rs]),
            'idle_draws_5s': median([r['idle_draws_5s'] for r in rs]),
            'pss_total_mb': median([r['pss']['total'] / 1e6 for r in rs]),
            'pss_renderer_mb': median([r['pss']['by_type'].get('renderer', 0) / 1e6 for r in rs]),
            'pss_gpu_mb': median([r['pss']['by_type'].get('gpu-process', 0) / 1e6 for r in rs]),
            'js_heap_mb': median([(r['js_heap_used'] or 0) / 1e6 for r in rs]),
            'godot_or_eva_before_opt_in': sorted({u for r in rs for u in r['godot_or_eva_before_opt_in']}),
            'ship': rs[0].get('ship'), 'renderer_at_ready': rs[0].get('renderer') if records[0]['tag'].startswith('entry') else 'see results/stills/stills.json per pose',
        }
    handoffs = [r['handoff'] for r in records if r.get('handoff')]
    if handoffs:
        h = handoffs[0]
        out['handoff'] = {k: h.get(k) for k in ('reached', 'control', 'to_launch_page_s', 'tap_to_first_dialog_s', 'dialog_answers', 'tap_to_control_s', 'wire_bytes', 'requests', 'preview_files_refetched')}
        out['handoff']['typical_4g_transfer_s'] = round(h['wire_bytes'] * 8 / TYPICAL_4G_BITS_PER_S, 1)
        out['handoff']['pss_preview_mb'] = round(h['pss_preview']['total'] / 1e6, 1)
        out['handoff']['pss_at_control_mb'] = round(h['pss_at_control']['total'] / 1e6, 1)
        out['handoff']['largest'] = h['largest'][:3]
    return out


def labelled(path, label):
    image = Image.open(path).convert('RGB')
    scale = (PICTURE_WIDTH_PX / 2) / image.width
    image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    ImageDraw.Draw(image).text((8, 6), label, fill=(230, 236, 242))
    return image


def pair_pictures(stills_dir, out_dir):
    index = json.loads((stills_dir / 'stills.json').read_text())
    out_dir.mkdir(parents=True, exist_ok=True)
    made = []
    for profile, pose in sorted({(s['profile'], s['pose']) for s in index}):
        left = labelled(stills_dir / f'{profile}_{pose}_entry.png', 'lightweight first view (lab)')
        right = labelled(stills_dir / f'{profile}_{pose}_viewer.png', 'Explore Ship viewer (site)')
        height = max(left.height, right.height)
        pair = Image.new('RGB', (left.width + right.width + 6, height), (40, 48, 58))
        pair.paste(left, (0, 0))
        pair.paste(right, (left.width + 6, 0))
        name = f'{profile}_{pose}.webp'
        pair.save(out_dir / name, quality=82)
        made.append(name)
    (out_dir / 'stills.json').write_text(json.dumps(index, indent=1) + '\n')
    return made


def keep_screens(bench_dir, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    kept = []
    for png in sorted(bench_dir.glob('*_r1_*.png')):
        image = Image.open(png).convert('RGB')
        scale = min(1.0, 600 / image.width)
        image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS).save(out_dir / (png.stem + '.webp'), quality=80)
        kept.append(png.stem + '.webp')
    return kept


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bench', type=Path, default=RESULTS / 'bench')
    ap.add_argument('--stills', type=Path)
    ap.add_argument('--screens', action='store_true')
    a = ap.parse_args()
    records = [json.loads(p.read_text()) for p in sorted(a.bench.glob('*.json'))]
    groups = {}
    for r in records:
        groups.setdefault(group_name(r), []).append(r)
    summary = {'prep': json.loads((RESULTS / 'prep.json').read_text()), 'groups': {k: reduce_group(v) for k, v in sorted(groups.items())},
               'typical_4g_bits_per_s': TYPICAL_4G_BITS_PER_S}
    before_tap = {u for name, g in summary['groups'].items() if name.startswith('entry')
                  for kind in ('cold', 'repeat') for u in g.get(kind, {}).get('godot_or_eva_before_opt_in', [])}
    summary['opt_in_check'] = {'preview_runs': sum(1 for r in records if r['tag'].startswith('entry')), 'godot_or_eva_requests_before_tap': sorted(before_tap)}
    if a.stills:
        summary['stills'] = pair_pictures(a.stills, RESULTS / 'stills')
    if a.screens:
        summary['screens'] = keep_screens(a.bench, RESULTS / 'screens')
    (RESULTS / 'summary.json').write_text(json.dumps(summary, indent=1) + '\n')
    for name, g in summary['groups'].items():
        c, r = g.get('cold', {}), g.get('repeat', {})
        print(f"{name:28s} cold {c.get('wire_bytes_to_first_interaction', 0) / 1e6:6.2f} MB {c.get('ready_s')} s  repeat {r.get('wire_bytes_to_first_interaction', 0) / 1e6:5.3f} MB {r.get('ready_s')} s"
              f"  orbit p50/p95 {c.get('orbit_frame_p50_ms')}/{c.get('orbit_frame_p95_ms')} ms  PSS {c.get('pss_total_mb')} MB  handoff {g.get('handoff', {}).get('wire_bytes')}")


if __name__ == '__main__':
    main()
