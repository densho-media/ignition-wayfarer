"""Startup waterfall of a launcher page on a built site: the first visit, the return within the cache lifetime and the return after it,
each from the launcher to the running experience, over a shaped loopback (launcher_site.py). Times are EMU (phone network) and SW
(software WebGL): comparable between two launch.js files on one machine, never a device's.

    python3 tests/launcher_bench.py --site _site --launcher web/play/launch.js --out runs/launcher.json [--runs 3] [--until downloads]
"""
import argparse
import json
import os
import shutil
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'tools'), str(Path(__file__).resolve().parent)]
import web_check  # noqa: E402
from launcher_site import PAGES_MAX_AGE_S, PhoneNetworkSite  # noqa: E402

PRESS_HOLD_S = 0.09
READ_THE_PAGE_S = 1.5
NETWORKS = {'4g': (0.15, 9e6 / 8), 'far': (0.15, 60e6 / 8), 'wifi': (0.03, 60e6 / 8)}
VISITS = ('cold', 'warm', 'expired')
RECORD_LAUNCH = """(() => {
  const now = () => performance.timeOrigin + performance.now();
  if (!/\\/play\\//.test(location.pathname)) {
    const seen = setInterval(() => { const s = document.getElementById('start');
      if (s && !s.disabled) { clearInterval(seen); window.startUsableMs = now() - performance.timeOrigin; } }, 4);
    sessionStorage.removeItem('answeredAt');
    addEventListener('click', e => { if (!e.target.closest?.('#start')) return;
      sessionStorage.setItem('pressedAt', now());
      new MutationObserver(() => requestAnimationFrame(() => sessionStorage.setItem('answeredAt', now())))
        .observe(document.getElementById('size'), { childList: true, characterData: true, subtree: true }); }, true);
  }
})()"""

AGE_LAST_START = """(() => { const last = JSON.parse(localStorage.getItem('wayfarerLastStart'));
  if (last) localStorage.setItem('wayfarerLastStart', JSON.stringify({ ...last, at: last.at - %d })); })()"""


def staged(site, launcher):
    root = Path(tempfile.mkdtemp(prefix='wf-launcher-site-'))
    shutil.copytree(site, root / 'site', symlinks=True, copy_function=os.link)
    script = root / 'site/play/launch.js'
    script.unlink()
    shutil.copy2(launcher, script)
    return root


def visit(server, page, heavy, until, last_start_age_s=0):
    page.send('Page.navigate', {'url': 'about:blank'})
    page.wait("location.href === 'about:blank'", 10)
    opened = len(server.requests)
    page.send('Page.navigate', {'url': server.url + 'interior/'})
    page.wait("document.readyState === 'complete' && window.startUsableMs", 60)
    usable_ms = page.js('window.startUsableMs')
    time.sleep(READ_THE_PAGE_S)
    page.js(AGE_LAST_START % (1000 * last_start_age_s))
    before_start = server.requests[opened:]
    pressed = len(server.requests)
    x, y = page.centre_of('#start')
    page.mouse('mouseMoved', x, y)
    page.mouse('mousePressed', x, y, button='left', buttons=1, clickCount=1)
    time.sleep(PRESS_HOLD_S)
    page.mouse('mouseReleased', x, y, button='left', buttons=0, clickCount=1)
    reached = "['running', 'failed'].includes(window.wayfarerPlay?.state)" if until == 'running' else \
        "window.wayfarerPlay && performance.getEntriesByType('resource').filter(e => /\\.(wasm|pck)$/.test(e.name) && e.responseEnd).length >= " + str(len(heavy))
    if not page.wait(reached, 300):
        raise RuntimeError('the experience did not start')
    timing = page.js("""(() => { const at = +sessionStorage.getItem('pressedAt'), o = performance.timeOrigin - at;
      const files = performance.getEntriesByType('resource').filter(e => /\\.(wasm|pck)$/.test(e.name));
      return { answer_ms: +sessionStorage.getItem('answeredAt') - at, page_ms: o + performance.getEntriesByType('navigation')[0].responseStart, last_file_ms: o + Math.max(...files.map(e => e.responseEnd)),
               running_ms: window.wayfarerPlay.start_ms ? o + files[0].startTime + window.wayfarerPlay.start_ms : null, at,
               state: window.wayfarerPlay.state }; })()""")
    requests = server.requests[pressed:]
    asked = [r.at * 1000 - timing['at'] for r in requests if r.name.endswith(('.wasm', '.pck'))]
    return {'start_usable_ms': usable_ms, 'answer_drawn_ms': timing['answer_ms'] if timing['answer_ms'] > 0 else None,
            'page_response_ms': timing['page_ms'], 'first_heavy_request_ms': min(asked, default=None),
            'last_heavy_request_ms': max(asked, default=None), 'downloads_done_ms': timing['last_file_ms'], 'running_ms': timing['running_ms'],
            'requests_before_start': len(before_start), 'wire_bytes_before_start': sum(r.wire_bytes for r in before_start),
            'requests_after_press': len(requests), 'wire_bytes_after_press': sum(r.wire_bytes for r in requests),
            'state': timing['state'], 'waterfall': [[round(r.at * 1000 - timing['at']), r.name, r.status, r.wire_bytes] for r in requests]}


def run(site, binary, network, until):
    round_trip_s, downlink = NETWORKS[network]
    server = PhoneNetworkSite(site, round_trip_s, downlink)
    play = json.loads((site / 'play/play.json').read_text())
    heavy = [f for f in play['loads']['interior'] if f.endswith(('.wasm', '.pck'))]
    profile = tempfile.mkdtemp(prefix='wf-launcher-profile-')
    with open(os.devnull, 'w') as log:
        chrome = web_check.Chrome(binary, profile, log, sandbox=False)
        try:
            page = web_check.Page(chrome)
            page.send('Emulation.setDeviceMetricsOverride', {'width': 390, 'height': 844, 'deviceScaleFactor': 1, 'mobile': False})
            page.send('Page.addScriptToEvaluateOnNewDocument', {'source': RECORD_LAUNCH})
            out = {}
            for name in VISITS:
                if name == 'expired':
                    page.send('Network.clearBrowserCache')
                    server.max_age_s = 1
                    visit(server, page, heavy, 'downloads')
                    server.max_age_s = PAGES_MAX_AGE_S
                out[name] = visit(server, page, heavy, until, PAGES_MAX_AGE_S + 60 if name == 'expired' else 0)
            return out
        finally:
            chrome.close()
            server.close()
            shutil.rmtree(profile, ignore_errors=True)


def medians(runs):
    measured = lambda v, k: [r[v][k] for r in runs if isinstance(r[v][k], (int, float))]
    return {v: {k: round(statistics.median(measured(v, k)), 1) for k in runs[0][v] if measured(v, k)} for v in VISITS}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--launcher', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--network', choices=NETWORKS, default='4g')
    parser.add_argument('--runs', type=int, default=3)
    parser.add_argument('--until', choices=('downloads', 'running'), default='running')
    parser.add_argument('--chrome', default=shutil.which('google-chrome') or shutil.which('chromium'))
    args = parser.parse_args()
    root = staged(args.site.resolve(), args.launcher)
    try:
        runs = [run(root / 'site', args.chrome, args.network, args.until) for _ in range(args.runs)]
    finally:
        shutil.rmtree(root, ignore_errors=True)
    result = {'launcher': str(args.launcher), 'network': dict(zip(('round_trip_s', 'downlink_bytes_s'), NETWORKS[args.network])),
              'class': 'EMU+SW', 'median': medians(runs), 'runs': runs}
    args.out.write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result['median'], indent=1))


if __name__ == '__main__':
    main()
