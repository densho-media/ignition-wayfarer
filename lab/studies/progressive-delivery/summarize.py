"""#116: summarise the path runs and the payload of both builds into results/summary.json. Lab code.

    python3 lab/studies/progressive-delivery/summarize.py --bench <path_bench out dir> --production-play <site>/play
        --split <split.py out dir> [--variants <split.py out dir> ...] --out lab/studies/progressive-delivery/results

Times and memory are medians over the runs of a group (EMU + SW). Bytes are MEASURED (the files; gzip -6 as an approximation of what
a server's transfer compression gives). Delivery times over mobile links are an ESTIMATE from the gzip bytes with the #85 link profiles
and formula (four round trips plus the payload at the link rate), never a measurement."""
import argparse
import gzip
import json
from pathlib import Path
import statistics

LINKS = [('slow 4G', 4.0, 150), ('typical 4G', 12.0, 70), ('fast 4G / 5G', 40.0, 40), ('home broadband', 100.0, 20)]
FIELDS = ['engine_s', 'ready_s', 'control_s', 'wire_to_control_mb', 'outside_s', 'outside_wire_mb', 'outside_control_s',
          'drone_control_s', 'drone_released_s', 'wire_total_mb']


def sizes(path):
    data = Path(path).read_bytes()
    return {'raw': len(data), 'gzip': len(gzip.compress(data, 6))}


def payload(production_play, split):
    prod_json = json.loads((production_play / 'play.json').read_text())
    entry = prod_json['entry']
    engine = sorted(production_play.glob('engine-*.wasm'))[0]
    prod = {'engine.wasm': sizes(engine), 'engine.js': sizes(engine.with_suffix('.js')),
            'walk.pck': sizes(production_play / entry.replace('.html', '.pck'))}
    rec = json.loads((split / 'split.json').read_text())
    play = split / 'site/play'
    parts = {'engine.wasm': prod['engine.wasm'], 'engine.js': prod['engine.js'], 'core.pck': sizes(play / rec['core']['file'])}
    for name, p in rec['packs'].items():
        parts[f'{name}.pck'] = sizes(play / 'packs' / p['file'])
    return prod, parts, rec


def total(parts, names):
    return {k: sum(parts[n][k] for n in names) for k in ('raw', 'gzip')}


def estimate(gzip_bytes):
    return {name: round((4 * rtt) / 1000 + gzip_bytes * 8 / (mbps * 1e6), 1) for name, mbps, rtt in LINKS}


def medians(runs, visit):
    out = {}
    for f in FIELDS:
        vals = [r[visit][f] for r in runs if r.get(visit) and r[visit].get(f) is not None]
        if vals:
            out[f] = round(statistics.median(vals), 2)
    for m in ('memory_at_control', 'memory_drone'):
        vals = [r[visit][m]['total_mb'] for r in runs if r.get(visit) and r[visit].get(m)]
        if vals:
            out[m + '_total_mb'] = statistics.median(vals)
            out[m + '_renderer_mb'] = statistics.median(r[visit][m]['renderer_mb'] for r in runs if r.get(visit) and r[visit].get(m))
    loads = [l['ms'] for r in runs if r.get(visit) and r[visit].get('session') for l in r[visit]['session']['loads']
             if l['what'] == 'ship' and not l['reused']]
    if loads:
        out['ship_decode_ms'] = statistics.median(loads)
    switches = [s['ms'] for r in runs if r.get(visit) and r[visit].get('session') for s in r[visit]['session'].get('switches', [])]
    if switches:
        out['engine_switch_ms'] = statistics.median(switches)
    packs = {}
    for r in runs:
        for p in (r.get(visit) or {}).get('packs', []):
            if 'pack' in p:
                packs.setdefault(p['pack'], []).append(p)
    out['packs'] = {k: {'fetch_ms': statistics.median(p['fetch_ms'] for p in v), 'mount_ms': statistics.median(p['mount_ms'] for p in v)}
                    for k, v in packs.items()}
    out['runs'] = len([r for r in runs if r.get(visit)])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bench', required=True, type=Path)
    ap.add_argument('--production-play', required=True, type=Path)
    ap.add_argument('--split', required=True, type=Path)
    ap.add_argument('--variants', nargs='*', type=Path, default=[])
    ap.add_argument('--out', required=True, type=Path)
    a = ap.parse_args()
    prod, parts, rec = payload(a.production_play, a.split)
    paths = {'interior': ['ship', 'interior'], 'exterior': ['ship', 'eva']}
    first = {'production, any path': total(prod, ['engine.wasm', 'engine.js', 'walk.pck'])}
    for path, packs in paths.items():
        first[f'split, {path}'] = total(parts, ['engine.wasm', 'engine.js', 'core.pck'] + [f'{p}.pck' for p in packs])
    first['split, interior then outside (drone path)'] = total(parts, list(parts))
    code_fix = {'production': prod['walk.pck'], 'split': parts['core.pck']}
    groups = {}
    for p in sorted(a.bench.glob('*.json')):
        r = json.loads(p.read_text())
        groups.setdefault(r['tag'].rsplit('-', 1)[0], []).append(r)
    runs = {g: {'cold': medians(rs, 'cold'), 'repeat': medians(rs, 'repeat'),
                'errors': [r['error'][:200] for r in rs if r.get('error')],
                'console_errors': sorted({e for r in rs for e in r.get('console_errors', [])})[:5]} for g, rs in groups.items()}
    variants = {}
    for v in a.variants:
        vr = json.loads((v / 'split.json').read_text())
        ship = v / 'site/play/packs' / vr['packs']['ship']['file']
        variants[vr['tag']] = {'ship_pack': sizes(ship), 'reimported': vr.get('reimported')}
    summary = {'class': 'bytes MEASURED; times and memory EMU + SW (phone emulation, SwiftShader, local loopback); delivery ESTIMATE',
               'payload': {'production': prod, 'split': parts}, 'first_control_bytes': first,
               'delivery_estimate_s': {k: estimate(v['gzip']) for k, v in first.items()},
               'code_fix_redownload': code_fix, 'packs': rec['packs'], 'core': rec['core'], 'runs': runs, 'ship_variants': variants}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps({k: summary[k] for k in ('first_control_bytes', 'code_fix_redownload')}, indent=1))


if __name__ == '__main__':
    main()
