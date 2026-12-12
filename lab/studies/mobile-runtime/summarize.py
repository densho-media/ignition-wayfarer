"""Mobile runtime study (#85): fold the bench.mjs run records into results/runs.json and results/summary.json. Standard library only.

    python3 lab/studies/mobile-runtime/summarize.py --runs <bench out dir> --bench <bench dir> [--prep <bench dir>/prep.json]

Medians over the repeated cold runs; every number carries its evidence class. The delivery model turns the measured gzip sizes into
download times for stated link profiles: an ESTIMATE (no throttled or real-network run), never a measurement.
"""
import argparse
import gzip
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Link profiles for the delivery ESTIMATE: (name, megabits per second, round trip ms). Stated assumptions, not measurements.
LINKS = [('slow 4G', 4.0, 150), ('typical 4G', 12.0, 70), ('fast 4G / 5G', 40.0, 40), ('home broadband', 100.0, 20)]


def gz(path):
    return len(gzip.compress(Path(path).read_bytes(), 6))


def median(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def payloads(bench):
    site = bench / 'ignition-wayfarer'
    play = json.loads((site / 'play/play.json').read_text())
    godot = {f'play/{p.name}': p for p in sorted((site / 'play').iterdir()) if p.name.startswith(('engine-', play['entry'][:-5]))}
    godot[f'play/{play["entry"]}'] = site / 'play' / play['entry']
    proto_code = [bench / 'proto' / f for f in ('index.html', 'proto.js', 'vendor/three/three.module.min.js',
                                                'vendor/three/addons/loaders/GLTFLoader.js', 'vendor/three/addons/loaders/DRACOLoader.js',
                                                'vendor/three/addons/libs/meshopt_decoder.module.js', 'vendor/three/addons/controls/OrbitControls.js',
                                                'assets/path.json', 'assets/lights.json')]
    out = {'godot': {k: {'raw': v.stat().st_size, 'gzip': gz(v)} for k, v in godot.items()},
           'proto_code': {p.relative_to(bench / 'proto').as_posix(): {'raw': p.stat().st_size, 'gzip': gz(p)} for p in proto_code}}
    for name in ('docked-meshopt.glb', 'docked-draco.glb', 'docked-raw.glb'):
        p = bench / 'proto/assets' / name
        out[f'proto_{name}'] = {'raw': p.stat().st_size, 'gzip': gz(p)}
    draco_wasm = [bench / 'proto/vendor/three/addons/libs/draco/gltf' / f for f in ('draco_decoder.wasm', 'draco_wasm_wrapper.js')]
    out['proto_draco_decoder'] = {'raw': sum(p.stat().st_size for p in draco_wasm), 'gzip': sum(gz(p) for p in draco_wasm)}
    return out


def totals(pay):
    godot = {k: sum(v[k] for f, v in pay['godot'].items() if not f.endswith('.png')) for k in ('raw', 'gzip')}
    code = {k: sum(v[k] for v in pay['proto_code'].values()) for k in ('raw', 'gzip')}
    t = {'godot_walk': godot,
         'proto_meshopt': {k: code[k] + pay['proto_docked-meshopt.glb'][k] for k in ('raw', 'gzip')},
         'proto_draco': {k: code[k] + pay['proto_docked-draco.glb'][k] + pay['proto_draco_decoder'][k] for k in ('raw', 'gzip')},
         'proto_code_only': code}
    return t


def delivery(tot):
    rows = {}
    for name, mbps, rtt in LINKS:
        # one HTML round trip, then the payload at the link rate with three further round trips (TLS, script, asset requests)
        rows[name] = {k: round((4 * rtt) / 1000 + v['gzip'] * 8 / (mbps * 1e6), 1) for k, v in tot.items()}
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--runs', required=True)
    ap.add_argument('--bench', required=True)
    a = ap.parse_args()
    runs = sorted(Path(a.runs).glob('*.json'))
    recs = [json.loads(p.read_text()) for p in runs]
    groups = {}
    for r in recs:
        groups.setdefault(r['tag'].rsplit('-', 1)[0], []).append(r)
    summary = {}
    for g, rs in sorted(groups.items()):
        summary[g] = {
            'runs': len(rs), 'class': 'SW (SwiftShader, 4-core cloud container); bytes, counters and memory are renderer independent',
            'control_s': median([r.get('control_s') for r in rs]),
            'engine_ready_s': median([r.get('ready_line_s') for r in rs]),
            'frame_p50_ms': median([(r.get('frames') or {}).get('p50_ms') for r in rs]),
            'frame_p95_ms': median([(r.get('frames') or {}).get('p95_ms') for r in rs]),
            'fps_mean': median([(r.get('frames') or {}).get('fps_mean') for r in rs]),
            'pss_total_mb': median([r.get('pss_total', 0) / 1e6 for r in rs]),
            'pss_renderer_mb': median([(r.get('pss_bytes') or {}).get('renderer', 0) / 1e6 for r in rs]),
            'pss_gpu_mb': median([(r.get('pss_bytes') or {}).get('gpu-process', 0) / 1e6 for r in rs]),
            'js_heap_mb': median([(r.get('js_heap_used') or 0) / 1e6 for r in rs]),
            'bytes_local_mb': median([r.get('bytes_total', 0) / 1e6 for r in rs]),
            'requests': median([r.get('requests') for r in rs]),
            'end_state': rs[-1].get('runtime_state'), 'errors': [r['error'][:200] for r in rs if r.get('error')],
        }
    pay = payloads(Path(a.bench))
    tot = totals(pay)
    prep = json.loads((Path(a.bench) / 'prep.json').read_text())
    res = HERE / 'results'
    res.mkdir(exist_ok=True)
    slim = [{k: v for k, v in r.items() if k not in ('console_tail',)} for r in recs]
    (res / 'runs.json').write_text(json.dumps(slim, indent=1) + '\n')
    (res / 'summary.json').write_text(json.dumps({
        'pinned': {'main': '4a4dc1f980ae306f57b6437201166d8f72def8d9', 'geometry_baseline': 'baseline_hardening_reconcile_22 (diff 0)',
                   'docked_package': prep['inputs'], 'play_entry': json.loads((Path(a.bench) / 'ignition-wayfarer/play/play.json').read_text())['entry']},
        'views': summary, 'payload_bytes': pay, 'payload_totals': tot,
        'delivery_estimate_s': {'class': 'ESTIMATE from measured gzip bytes and stated link profiles', 'links': LINKS, 'rows': delivery(tot)},
        'prep': {'tool': prep['tool'], 'times': prep['times'], 'lamps': prep['lamps']},
    }, indent=1) + '\n')
    for g, s in summary.items():
        print(g, {k: s[k] for k in ('runs', 'control_s', 'engine_ready_s', 'frame_p50_ms', 'fps_mean', 'pss_total_mb', 'bytes_local_mb')})
    print(json.dumps(tot))
    print(json.dumps(delivery(tot)))


if __name__ == '__main__':
    main()
