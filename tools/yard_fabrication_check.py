#!/usr/bin/env python3
"""Luna Yard fabrication workcell (#175), checked on its own in headless Chrome. On demand, not part of CI's browser check.

    python3 tools/yard_fabrication_check.py --out <dir> [--chrome <binary>] [--shots <progress:view:x,y,z direction or empty:name> ...]

Loads web/engineering/yard-fabrication.js with the site's pinned three.js and no Wayfarer build: tool contact, lift-offs, gantry clearance,
no jumping sample or tool, exact rewind, three intermediate states, fit in three sets of bounds, disposal. Writes check.json and
phone and desktop screenshots of the intermediate states. Frame costs are software-rendered counts, never device performance.
"""
import argparse
import functools
import http.server
import json
import shutil
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from web_check import Chrome, Page
from web_export import vendor_three

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {
    'phone': {'width': 390, 'height': 844, 'deviceScaleFactor': 2, 'mobile': True},
    'landscape': {'width': 844, 'height': 390, 'deviceScaleFactor': 2, 'mobile': True},
    'desktop': {'width': 1280, 'height': 800, 'deviceScaleFactor': 1, 'mobile': False},
}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--chrome', default=shutil.which('google-chrome') or shutil.which('chromium') or '/opt/pw-browsers/chromium')
    ap.add_argument('--shots', nargs='*', help='only these pictures, desktop size, without the checks')
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='yard-fabrication-', ignore_cleanup_errors=True) as work, open(a.out / 'chrome.log', 'w') as log:
        site = Path(work) / 'site'
        shutil.copytree(ROOT / 'tools/yard_fabrication', site)
        shutil.copy2(ROOT / 'web/engineering/yard-fabrication.js', site)
        vendor_three(site)
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(site)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        chrome = Chrome(a.chrome, Path(work) / 'profile', log)
        try:
            page = Page(chrome)
            page.send('Emulation.setDeviceMetricsOverride', PROFILES['desktop'])
            page.send('Page.navigate', {'url': f'http://127.0.0.1:{server.server_address[1]}/index.html'})
            if not page.wait('window.ready === true', 60):
                print('FAIL the module did not start', [e for e in list(chrome.events.queue) if 'exception' in e.get('method', '')][:2])
                return False
            metrics = {}

            def shot(name, progress, view, turn=None):
                metrics[name] = page.js(f'show({progress}, {json.dumps(view)}, {json.dumps(turn)})', 240)
                page.screenshot(a.out / f'{name}.png')

            if a.shots:
                for spec in a.shots:
                    progress, view, turn, name = spec.split(':')
                    shot(name, float(progress), view, [float(v) for v in turn.split(',')] if turn else None)
                print(json.dumps(metrics, indent=1))
                return True
            results = page.js('runChecks()', 600)
            milestones, duration = page.js('milestones'), page.js('duration')
            for profile, screen in PROFILES.items():
                page.send('Emulation.setDeviceMetricsOverride', screen)
                for m in milestones:
                    shot(f'{profile}-{m["id"]}', m['progress'], m['operation'])
                shot(f'{profile}-cell', milestones[1]['progress'], 'cell')
        finally:
            chrome.close()
            server.shutdown()
    for r in results:
        print(('PASS ' if r['ok'] else 'FAIL ') + r['check'] + ('' if r['ok'] else ' ' + json.dumps(r)[:900]))
    result = 'PASS' if results and all(r['ok'] for r in results) else 'FAIL'
    (a.out / 'check.json').write_text(json.dumps({'result': result, 'duration_s': duration, 'checks': results, 'evidence_class': 'SW', 'views': metrics}, indent=2) + '\n')
    print(result, f'{sum(r["ok"] for r in results)}/{len(results)}', 'duration', duration, json.dumps({k: [v['calls'], v['triangles'], v['seek_ms']] for k, v in metrics.items()}))
    return result == 'PASS'


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
