#!/usr/bin/env python3
"""Reduce a capture (pages.json from capture.mjs, links.json from links.py) to the committed baseline: results/baseline.json and the
per-page table of results/PAGES.md (#157).

    python3 work/wayfarer-mobile-baseline/summarize.py <capture dir> [--out work/wayfarer-mobile-baseline/results]
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHONE = ('phone-portrait', 'phone-landscape')
KEPT = ('kind', 'wire_bytes', 'requests', 'heavy_without_click', 'not_found', 'errors', 'overflow_x', 'screens', 'bar_at_bottom',
        'chrome_px', 'journey', 'guides', 'shell_counts', 'small_targets', 'small_shell_targets', 'first_canvas_share', 'details')


def reduce(record):
    out = {k: record.get(k) for k in KEPT}
    tabs = record.get('tab_row')
    out['tabs'] = None if not tabs else {'count': tabs['tabs'], 'out_of_view': tabs['out_of_view']}
    primary = record.get('primary')
    out['primary'] = None if not primary else {'text': primary['text'], 'above_fold': primary['above_fold']}
    out['clipped'] = [c['sel'] for c in record.get('clipped') or [] if not c['sel'].startswith('nav.wos-sub')]
    out['canvases'] = len(record.get('canvases') or [])
    return out


def section(rel):
    return 'Overview' if rel == 'index.html' else rel.split('/')[0] if not rel.startswith('engineering/') else 'engineering'


def table(pages):
    rows = ['| Page | Kind | Wire kB | Screens P/L | Tabs hidden P | Shell share P/L | Primary above fold P | Small targets P | Canvas share P | Flags |',
            '| --- | --- | ---: | --- | ---: | --- | --- | ---: | ---: | --- |']
    for rel, prof in sorted(pages.items()):
        p, l = prof.get('phone-portrait', {}), prof.get('phone-landscape', {})
        flags = []
        for name, r in (('P', p), ('L', l)):
            if r.get('overflow_x'):
                flags.append(f'overflow {name}')
            if r.get('clipped'):
                flags.append(f'clipped {name}: ' + ', '.join(sorted(set(r['clipped'])))[:60])
        heavy = p.get('heavy_without_click') or []
        if any(h.endswith(('.glb', '.bin', '.wasm', '.pck')) for h in heavy):
            flags.append('model/engine at open')
        elif heavy:
            flags.append('three.js modules at open')
        if p.get('errors'):
            flags.append('script/console errors')
        if p.get('not_found'):
            flags.append('404: ' + ', '.join(p['not_found'])[:60])
        if p.get('journey'):
            flags.append('journey strip')
        if p.get('guides'):
            flags.append(f'{p["guides"]} guide strip(s)')
        tabs = p.get('tabs')
        prim = p.get('primary')
        rows.append(f'| `{rel.removesuffix("index.html") or "/"}` | {p.get("kind") or "-"} | {p.get("wire_bytes", 0) / 1024:.0f} | '
                    f'{p.get("screens")}/{l.get("screens")} | {f"{tabs["out_of_view"]}/{tabs["count"]}" if tabs else "-"} | '
                    f'{(p.get("chrome_px") or {}).get("share")}/{(l.get("chrome_px") or {}).get("share")} | '
                    f'{("yes" if prim["above_fold"] else "no") + " (" + prim["text"] + ")" if prim else "-"} | {p.get("small_targets")} | '
                    f'{p.get("first_canvas_share")} | {"; ".join(flags)} |')
    return '\n'.join(rows) + '\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('capture', type=Path)
    ap.add_argument('--out', type=Path, default=HERE / 'results')
    args = ap.parse_args()
    raw = json.loads((args.capture / 'pages.json').read_text())
    links = json.loads((args.capture / 'links.json').read_text())['summary']
    pages = {rel: {name: reduce(r) for name, r in prof.items()} for rel, prof in raw['pages'].items()}
    totals = {}
    for name in raw['profiles']:
        rs = [prof[name] for prof in pages.values() if name in prof]
        totals[name] = {
            'pages': len(rs), 'overflow_x': sum(1 for r in rs if r['overflow_x']),
            'tab_rows_with_hidden_tabs': sum(1 for r in rs if r['tabs'] and r['tabs']['out_of_view']),
            'pages_with_clipped_content': sum(1 for r in rs if r['clipped']),
            'pages_loading_heavy_at_open': sum(1 for r in rs if r['heavy_without_click']),
            'pages_with_errors': sum(1 for r in rs if r['errors']),
            'pages_with_journey': sum(1 for r in rs if r['journey']),
            'pages_with_guides': sum(1 for r in rs if r['guides']),
            'shell_counter_values': sorted({c for r in rs for c in (r['shell_counts'] or [])}),
            'median_screens': sorted(r['screens'] or 0 for r in rs)[len(rs) // 2],
            'max_shell_share': max((r['chrome_px'] or {}).get('share', 0) for r in rs),
        }
    links_kept = {k: v for k, v in links.items() if k not in ('fragments',)}
    links_kept['fragment_targets'] = len(links['fragments'])
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'baseline.json').write_text(json.dumps({
        'evidence_class': raw['evidence_class'], 'browser': raw.get('browser'), 'settle_ms': raw['settle_ms'],
        'profiles': {k: {'viewport': v['viewport'], 'touch': v['hasTouch']} for k, v in raw['profiles'].items()},
        'totals': totals, 'links': links_kept, 'pages': pages}, indent=1, sort_keys=True) + '\n')
    (args.out / 'PAGES.md').write_text('# Per-page phone baseline (#157)\n\nGenerated by `summarize.py` from `baseline.json`. P = phone portrait 390 x 844, '
                                       'L = phone landscape 844 x 390, touch, DPR 1; evidence class EMU (Chrome emulation, software WebGL). '
                                       'Wire kB is the gzip transfer at open, cache off, served like Pages. Shell share is the part of the '
                                       'viewport the fixed ship line, tab row, bottom bar or side rail cover.\n\n' + table(pages))
    print(json.dumps(totals, indent=1))


if __name__ == '__main__':
    main()
