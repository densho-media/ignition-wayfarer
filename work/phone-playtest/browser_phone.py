"""browser_phone.py WxH [#hash] [seconds of stick]: the browser build on an emulated phone: load, start, push the left stick, pictures and times."""
import os, functools, http.server, json, shutil, sys, tempfile, threading, time
from pathlib import Path
P = Path(os.environ.get('PLAY', '/home/claude/playtest')); REPO = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(REPO / 'tools'))
import web_check as wc
w, h = map(int, sys.argv[1].split('x')); hash_ = sys.argv[2] if len(sys.argv) > 2 else '#exterior'; push_s = float(sys.argv[3]) if len(sys.argv) > 3 else 20
SITE = max((P / 'web').glob('build_*'), key=lambda d: d.name)
out = P / 'out' / f'browser_{sys.argv[1]}_{time.strftime("%H%M%S")}'; out.mkdir(parents=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.wasm': 'application/wasm', '.js': 'text/javascript', '.pck': 'application/octet-stream'}
    def log_message(self, *a): pass
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=server.serve_forever, daemon=True).start()
html = next((SITE / 'play').glob('walk-*.html')).name
profile = tempfile.mkdtemp(prefix='wf-play-'); t0 = time.monotonic(); say = lambda *a: print(f'{time.monotonic() - t0:6.1f}', *a, flush=True)
chrome = wc.Chrome('/usr/bin/google-chrome', profile, open(out / 'chrome.log', 'w'), False)
try:
    page = wc.Page(chrome)
    page.send('Emulation.setDeviceMetricsOverride', {'width': w, 'height': h, 'deviceScaleFactor': 1, 'mobile': True, 'screenOrientation': {'type': 'portraitPrimary' if h > w else 'landscapePrimary', 'angle': 0 if h > w else 90}})
    page.send('Emulation.setTouchEmulationEnabled', {'enabled': True, 'maxTouchPoints': 5})
    page.send('Page.navigate', {'url': f'http://127.0.0.1:{server.server_port}/play/{html}?arg=--&arg=--touch-probe&arg=--touch{hash_}'})
    traffic = wc.Traffic(chrome) if False else None
    state = lambda: page.js('window.wayfarerTouch || null', 120) or {}
    def until(pred, limit):
        end = time.monotonic() + limit
        while time.monotonic() < end:
            s = state()
            if s and pred(s): return s
            time.sleep(0.5)
        return None
    s = until(lambda s: s['mode'] == 'welcome' or s.get('buttons'), 120); print(json.dumps(state())[:600]); say('first state', s and (s['mode'], [p[0] for p in s['panel']]), page.js('JSON.stringify(window.wayfarerPlay || null)'), page.js('document.body.innerText').strip()[:300])
    page.screenshot(out / '1_welcome.png'); say('picture')
    start = next((r for n, r in (s or {}).get('panel', []) if n == 'Start'), None)
    tap = lambda x, y: (page.touch('touchStart', [(x, y)]), time.sleep(0.3), page.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}))
    if start: tap(start[0] + start[2] / 2, start[1] + start[3] / 2)
    s = until(lambda s: s['mode'] == '' and s.get('buttons'), 60); say('playing', s and [b[1] for b in s['buttons']], 'fps', s and s['fps'], s and s.get('scene'))
    page.screenshot(out / '2_playing.png'); say('picture')
    x, y = 93, h - 93
    page.touch('touchStart', [(x, y)]); time.sleep(0.2); page.touch('touchMove', [(x, y - 58)])
    time.sleep(push_s); s = state(); say(f'after {push_s} real s of stick', s.get('stick'), s.get('scene'), 'fps', s.get('fps'))
    page.screenshot(out / '3_stick.png'); page.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); say('end')
finally:
    chrome.close(); shutil.rmtree(profile, ignore_errors=True); server.shutdown()
print(out)
