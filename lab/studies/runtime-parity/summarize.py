"""Runtime parity study (#115): medians of the bench runs, gzip sizes of what each engine fetched, and a delivery estimate.

    python3 lab/studies/runtime-parity/summarize.py --runs <dir of bench JSON> --bench <served bench dir> --out results/summary.json
"""
import argparse
import gzip
import json
import statistics
from pathlib import Path
from urllib.parse import urlparse

LINKS_MBIT_S = {'slow_4g': (4, 0.15), 'typical_4g': (12, 0.07), 'fast_4g': (40, 0.04), 'broadband': (100, 0.02)}
ROUND_TRIPS = 6


def median(values):
    values = [v for v in values if v is not None]
    return round(statistics.median(values), 3) if values else None


def gzip_bytes(bench, url):
    local = bench / urlparse(url).path.lstrip('/')
    return len(gzip.compress(local.read_bytes(), 6)) if local.is_file() else None


def engine_summary(runs, bench):
    first = runs[0]
    wire = {r['url']: r['body'] for r in first['requests']}
    gz = {u: gzip_bytes(bench, u) for u in wire}
    route = [r['frames']['route'] for r in runs if r.get('frames')]
    phase = lambda name, key: median([r['frames'][name][key] for r in runs if r.get('frames') and r['frames'].get(name)])
    return {
        'runs': [r['tag'] for r in runs],
        'control_s': median([r['control_s'] for r in runs]),
        'engine_ready_s': median([r.get('ready_line_s') if r['engine'] == 'godot' else (r['slice'] or {}).get('ready_ms', 0) / 1000 for r in runs]),
        'bytes_total': first['bytes_total'],
        'bytes_gzip': sum(v for v in gz.values() if v),
        'largest': sorted(({'url': u, 'bytes': b, 'gzip': gz[u]} for u, b in wire.items()), key=lambda x: -x['bytes'])[:5],
        'frames_route': {k: median([f[k] for f in route]) for k in ('p50_ms', 'p95_ms', 'max_ms', 'fps_mean')},
        'frames_by_phase': {name: {'p50_ms': phase(name, 'p50_ms'), 'p95_ms': phase(name, 'p95_ms')} for name in ('approach', 'door', 'through')},
        'scale': [r.get('scale') for r in runs],
        'stopped_at_door_z_m': [r.get('stopped_at_door_z_m') for r in runs],
        'through_door': [r.get('through_door') for r in runs],
        'pss_total_mb': median([r.get('pss_total', 0) / 1e6 for r in runs]),
        'pss_by_type_mb': {k: median([r['pss_bytes'].get(k, 0) / 1e6 for r in runs]) for k in first.get('pss_bytes', {})},
        'js_heap_mb': median([r.get('js_heap_used', 0) / 1e6 for r in runs]),
        'errors': sorted({e for r in runs for e in r.get('errors', [])})[:6],
    }


def delivery_estimate(gzip_total):
    return {name: round(gzip_total * 8 / (mbit * 1e6) + ROUND_TRIPS * rtt, 1) for name, (mbit, rtt) in LINKS_MBIT_S.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--runs', required=True)
    ap.add_argument('--bench', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    runs = [json.loads(p.read_text()) for p in sorted(Path(a.runs).glob('*.json'))]
    out = {'class': 'SW+EMU frame times and times (relative only); bytes, PSS and counters MEASURED; delivery ESTIMATE', 'groups': {}}
    for key in sorted({(r['engine'], r['profile'], r['cpu_throttle']) for r in runs}):
        group = [r for r in runs if (r['engine'], r['profile'], r['cpu_throttle']) == key]
        summary = engine_summary(group, Path(a.bench))
        summary['delivery_estimate_s'] = delivery_estimate(summary['bytes_gzip'])
        out['groups']['%s-%s-cpu%d' % key] = summary
    out['link_profiles'] = {k: {'mbit_s': m, 'rtt_s': r, 'round_trips': ROUND_TRIPS} for k, (m, r) in LINKS_MBIT_S.items()}
    Path(a.out).write_text(json.dumps(out, indent=1) + '\n')
    for name, g in out['groups'].items():
        print(name, g['control_s'], g['frames_route'], round(g['bytes_gzip'] / 1e6, 1), g['pss_total_mb'])


if __name__ == '__main__':
    main()
