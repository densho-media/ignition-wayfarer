"""WF-10 (#94): one visitor's connected path through a built site, served under the Pages subpath /ignition-wayfarer/ exactly as
tools/web_check.py serves it (nothing outside the subpath exists), in headless Chrome with software WebGL (SwiftShader).

Legs, in the order a visitor meets them:
  links    overview -> Simulations -> Build sequence (construction) -> Follow through every stage -> the last stage's link to
           Explore Interior -> its Start, and Explore Exterior's Start and Fly the ship (helm): every page and every link the path
           uses answers 200 under the subpath, and no request leaves it (phone, 390 x 844 CSS px, DPR 3, touch).
  cold     the play page as the interior Start opens it, on a phone (844 x 390, DPR 3, touch): bytes and seconds to the first touch
           control (EMU+SW: relative only, not device performance).
  logic    the experiences' own Godot checks in the browser, drawing off at a fixed 60 fps (as web_check's equivalence part):
           interior walk (--check-excursion), worker route (--check-worker), suit and drone inspection (--check-inspection), EVA and
           drone (--eva --check-eva-ops), flight (--helm --check-flight); each against the native result recorded in release.json.
           The play page's argument allowlist has no --check-worker or --check-inspection; for those two legs only, the served copy
           of the page gets them appended (in memory, this test only; the engine, package and scenes are the published ones).

Read-only on the site. Writes results/journey.json and screenshots to --out (not committed).

    python3 lab/studies/connected-experience/journey.py _site --out runs/connected-experience [--legs links cold logic]
"""
import argparse
import functools
import http.server
import json
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import web_check as wc  # noqa: E402

BASE = wc.BASE
WIDEN = ("'--await-player', '--helm', '--check-flight']", "'--await-player', '--helm', '--check-flight', '--check-worker', '--check-inspection']")

# (leg, args, console prefix, native_reference key, seconds limit)
LOGIC = [
    ('interior walk', ['--disable-render-loop', '--fixed-fps', '60', '--', '--check-excursion'], 'WF_GODOT_EXCURSION ', None, 1500),
    ('worker route', ['--disable-render-loop', '--fixed-fps', '60', '--', '--check-worker'], 'WF_GODOT_WORKER ', 'worker', 1200),
    ('suit and drone inspection', ['--disable-render-loop', '--fixed-fps', '60', '--', '--check-inspection'], 'WF_GODOT_INSPECTION ', 'inspection', 1500),
    ('EVA and drone', ['--disable-render-loop', '--fixed-fps', '60', '--', '--eva', '--check-eva-ops'], 'WF_GODOT_EVA_OPS ', 'eva_ops', 1500),
    ('flight', ['--disable-render-loop', '--fixed-fps', '60', '--', '--helm', '--check-flight'], 'WF_GODOT_FLIGHT ', 'flight', 1500),
]


class Served(wc.Site):
    """web_check.Site, logging every request, and widening the play page's argument allowlist when asked (?widen=1)."""
    log = []

    def do_GET(self):
        path, _, query = self.path.partition('?')
        if 'widen=1' in query and path.startswith(BASE + 'play/') and path.endswith('.html'):
            body = Path(self.translate_path(path)).read_text()
            if WIDEN[0] not in body:
                self.send_error(500, 'allowlist line not found')
                return
            data = body.replace(WIDEN[0], WIDEN[1]).encode()
            self.send_response(200); self.send_header('Content-Type', 'text/html'); self.send_header('Content-Length', str(len(data)))
            self.end_headers(); self.wfile.write(data)
            Served.log.append((path, 200, len(data)))
            return
        super().do_GET()

    def log_request(self, code='-', size='-'):
        Served.log.append((self.path.partition('?')[0], int(code) if str(code).isdigit() else code, size))


def browser(binary, out, name, frame_shell=False):
    """frame_shell: a Chrome headless shell with frames on demand (web_check.FramePump), as CI's equivalence part runs: the engine steps
    as fast as the CPU allows instead of waiting for real-time frames."""
    profile = tempfile.mkdtemp(prefix=f'wf-wf10-{name}-')
    log = open(out / f'chrome-{name}.log', 'w')
    chrome = wc.Chrome(binary, profile, log, sandbox=False,
                       extra=('--enable-begin-frame-control', '--run-all-compositor-stages-before-draw') if frame_shell else ())
    page, traffic = wc.Page(chrome, begin_frames=frame_shell), wc.Traffic(chrome)
    pump = wc.FramePump(page) if frame_shell else None

    def close():
        if pump:
            pump.close()
        chrome.close(); shutil.rmtree(profile, ignore_errors=True); log.close()
    return chrome, page, traffic, close


def phone(page, portrait=True):
    w, h = (390, 844) if portrait else (844, 390)
    page.send('Emulation.setDeviceMetricsOverride', {'width': w, 'height': h, 'deviceScaleFactor': 3, 'mobile': True,
              'screenOrientation': {'type': 'portraitPrimary' if portrait else 'landscapePrimary', 'angle': 0 if portrait else 90}})
    page.send('Emulation.setTouchEmulationEnabled', {'enabled': True, 'maxTouchPoints': 5})


def goto(page, url, ready="document.readyState === 'complete'", timeout=120):
    t = time.monotonic()
    page.send('Page.navigate', {'url': url})
    time.sleep(0.3)
    ok = page.wait(ready, timeout)
    return ok, round(time.monotonic() - t, 2)


RESOURCES = ("(() => { const e = performance.getEntriesByType('resource'), n = performance.getEntriesByType('navigation')[0]; "
             "return {requests: e.length + 1, transfer: e.reduce((a, r) => a + r.transferSize, n ? n.transferSize : 0), "
             "decoded: e.reduce((a, r) => a + r.decodedBodySize, n ? n.decodedBodySize : 0)}; })()")
LINKS = ("[...document.querySelectorAll('a[href]')].map(a => [a.textContent.trim().slice(0, 60), a.href])"
         ".filter(([t, h]) => h.startsWith(location.origin))")


def leg_links(url, binary, out, check):
    chrome, page, traffic, close = browser(binary, out, 'links')
    res = {}
    try:
        phone(page)
        steps = []

        def visit(name, path):
            ok, s = goto(page, url + path)
            r = page.js(RESOURCES) or {}
            steps.append(dict(page=name, path=page.js('location.pathname'), ok=bool(ok), seconds=s, **r))
            return ok

        visit('overview', '')
        links = page.js(LINKS)
        res['overview_links'] = links
        sim = next((h for t, h in links if h.rstrip('/').endswith('/simulations')), None)
        check('links: the overview links to Simulations under the subpath', sim and sim.startswith(url), href=sim)
        visit('simulations', sim[len(url):] if sim else 'simulations/')
        build = next((h for t, h in page.js(LINKS) if '/engineering/build' in h), None)
        check('links: Simulations links to the build sequence (construction)', build and build.startswith(url), href=build)
        visit('build sequence', build[len(url):].split('#')[0] if build else 'engineering/build/')
        trace = page.js("(() => { const t = document.getElementById('trace'); if (!t) return null; "
                        "return {component: t.querySelector('code')?.textContent, stages: [...t.querySelectorAll('.tstage')].map(s => s.dataset.stage), "
                        "last: [...t.querySelectorAll('.tstage:last-child a')].map(a => a.href)}; })()")
        res['trace'] = trace
        check('construction: the freight-to-service trace names one exported component and nine stages',
              trace and trace['component'] and len(trace['stages']) == 9, trace=trace)
        # Follow through every stage, as a visitor taps Follow; the 3D view loads the Explore Ship model on the way.
        t0 = time.monotonic()
        page.js("document.getElementById('load')?.click()")
        loaded = page.wait('!!(window.buildSeq && window.buildSeq.ready)', 300)
        t_load = round(time.monotonic() - t0, 1)
        seen = []
        for _ in range(len((trace or {}).get('stages', [])) + 1):
            page.js("document.getElementById('tnext')?.click()")
            time.sleep(1.0)
            seen.append(page.js("(() => ({stage: window.buildSeq.stage(), step: window.buildSeq.step(), parts: window.buildSeq.traceParts(), "
                                "shown: window.buildSeq.visibleParts(), overflow: document.documentElement.scrollWidth > innerWidth}))()"))
        stages = [s and s['stage'] for s in seen]
        res['follow'] = dict(model_ready_s=t_load if loaded else None, stages=seen)
        check('construction: Follow walks every stage on the Explore Ship geometry with the traced part shown',
              bool(loaded) and all((trace or {}).get('stages', [None])[i] in stages for i in range(9)) and all(s['parts'] > 0 and s['shown'] == s['parts']
              and not s['overflow'] for s in seen if s), model_ready_s=t_load, stages=stages, parts=[s and s['parts'] for s in seen])
        page.screenshot(out / 'journey_1_build_follow.png')
        nxt = next((h for h in (trace or {}).get('last', []) if '/interior' in h), None)
        check('construction: the last stage links to the inspection in Explore Interior under the subpath', nxt and nxt.startswith(url), href=nxt)
        visit('interior launcher', nxt[len(url):] if nxt else 'interior/')
        page.wait("!document.querySelector('#start')?.disabled", 60)
        page.js("document.querySelector('#start')?.click()")
        time.sleep(2)
        interior = page.js('location.href')
        check('interior: Start opens the play page under the subpath with #interior', interior.startswith(url + 'play/') and interior.endswith('#interior'),
              href=interior)
        page.send('Page.navigate', {'url': 'about:blank'}); time.sleep(0.5)
        visit('exterior launcher', 'exterior/')
        page.wait("!document.querySelector('[data-start-hash=\"#helm\"]')?.disabled", 60)
        starts = page.js("[...document.querySelectorAll('#start, [data-start-hash]')].map(b => [b.textContent.trim(), b.dataset.startHash || '#exterior', b.disabled])")
        res['exterior_starts'] = starts
        page.js("document.querySelector('[data-start-hash=\"#helm\"]')?.click()")
        time.sleep(2)
        helm = page.js('location.href')
        check('flight: Fly the ship opens the play page under the subpath with #helm', helm.startswith(url + 'play/') and helm.endswith('#helm'), href=helm)
        page.send('Page.navigate', {'url': 'about:blank'}); time.sleep(0.5)
        visit('viewer (Explore Ship)', 'viewer/')
        page.wait('!!(window.wayfarer && window.wayfarer.model)', 300)
        hits = page.js(f"(() => {{ const w = window.wayfarer; if (!w || !w.records) return null; "
                       f"return w.records.filter(r => (r.component || r.name || r.id || '').toString().includes({json.dumps((trace or {}).get('component', '-'))})).length; }})()")
        res['viewer_records_for_component'] = hits
        res['steps'] = steps
        all_req = list(Served.log)
        outside = sorted({p for p, c, _ in all_req if not p.startswith(BASE)})
        bad = sorted({(p, c) for p, c, _ in all_req if isinstance(c, int) and c >= 400})
        res['requests'] = dict(count=len(all_req), outside_subpath=outside, errors=bad)
        check('links: every request of the path stays under the subpath and answers', not outside and not bad, outside=outside[:5], errors=bad[:8])
    finally:
        close()
    return res


def leg_cold(url, play_page, binary, out, check):
    chrome, page, traffic, close = browser(binary, out, 'cold')
    try:
        phone(page, portrait=False)
        page.send('Network.setCacheDisabled', {'cacheDisabled': True})
        t0 = time.monotonic()
        page.send('Page.navigate', {'url': url + play_page + '?arg=--&arg=--touch-probe#interior'})   # the probe only publishes the touch state
        running = page.wait("window.wayfarerPlay && window.wayfarerPlay.state === 'running'", 600)
        t_run = round(time.monotonic() - t0, 1)
        ctl = page.wait("!!(window.wayfarerTouch && window.wayfarerTouch.mode === 'welcome' && window.wayfarerTouch.panel)", 900)
        t_ctl = round(time.monotonic() - t0, 1)
        r = page.js(RESOURCES) or {}
        # the page's animation frames over 8 s at the welcome (Godot draws on each): frame interval p50 / p95, as the browser sees it
        fps = page.js("new Promise(r => { const t = []; let last = performance.now(); const end = last + 8000; "
                      "function f(now) { t.push(now - last); last = now; if (now < end) requestAnimationFrame(f); else { t.sort((a, b) => a - b); "
                      "r({frames: t.length, p50_ms: +t[Math.floor(t.length / 2)].toFixed(1), p95_ms: +t[Math.floor(t.length * 0.95)].toFixed(1)}); } } "
                      "requestAnimationFrame(f); })", 60)
        page.screenshot(out / 'journey_2_interior_cold.png')
        res = dict(engine_running_s=t_run if running else None, first_touch_control_s=t_ctl if ctl else None, fps=fps,
                   transfer_mb=round(r.get('transfer', 0) / 1e6, 2), decoded_mb=round(r.get('decoded', 0) / 1e6, 2), requests=r.get('requests'),
                   heap_mb=round((page.js('performance.memory ? performance.memory.usedJSHeapSize : 0') or 0) / 1e6, 1), cls='EMU+SW')
        check('cold: the interior reaches its first touch control on an emulated phone (EMU+SW)', bool(ctl), **res)
        return res
    finally:
        close()


def leg_logic(url, play_page, native, binary, out, check, only=None, shell=None):
    res = {}
    for name, args, prefix, key, limit in LOGIC:
        if only and name not in only:
            continue
        chrome, page, traffic, close = browser(shell or binary, out, 'logic-' + name.split()[0], frame_shell=bool(shell))
        try:
            page.send('Emulation.setDeviceMetricsOverride', {'width': 640, 'height': 400, 'deviceScaleFactor': 1, 'mobile': False})
            widen = key in ('worker', 'inspection')
            q = '&'.join(f'arg={a}' for a in args) + ('&widen=1' if widen else '')
            mark = traffic.mark()
            t0 = time.monotonic()
            page.send('Page.navigate', {'url': url + play_page + '?' + q})
            line = traffic.wait_console(prefix, mark, limit)
            seconds = round(time.monotonic() - t0, 1)
            texts = [t for k, t in traffic.since(mark)[1]]
            cut = texts.index(line) if line in texts else len(texts)
            errors = [t for t in texts[:cut] if t.startswith('ERROR')]
            web = json.loads(line.split(' ', 1)[1]) if line else {}
            nat = native if key is None else (native.get(key) or {})
            same = web.get('result') == nat.get('result')
            res[name] = dict(web={k: web.get(k) for k in ('result', 'fails', 'fail', 'physics_frames', 'sim_s', 'wall_s') if k in web},
                             native={k: nat.get(k) for k in ('result', 'fails', 'fail', 'physics_frames', 'sim_s', 'seconds', 'checks') if k in nat},
                             seconds=seconds, errors=errors[:3], allowlist_widened=widen, steps=web.get('steps') and list(web['steps'])[:12],
                             detail={k: web[k] for k in ('target', 'inspection', 'result_component', 'flight') if k in web})
            check(f'logic: the {name} check passes in the browser under the subpath as natively', web.get('result') == 'PASS' and same and not errors,
                  **res[name])
        finally:
            close()
    return res


def main():
    a = argparse.ArgumentParser()
    a.add_argument('site', type=Path)
    a.add_argument('--out', type=Path, default=ROOT / 'runs' / 'connected-experience')
    a.add_argument('--chrome', default='/opt/pw-browsers/chromium/chrome-linux/chrome')
    a.add_argument('--legs', nargs='*', default=['links', 'cold', 'logic'])
    a.add_argument('--only', nargs='*', help='logic legs by name')
    a.add_argument('--frame-shell', help='chrome-headless-shell binary: run the logic legs with frames on demand (as CI equivalence)')
    a = a.parse_args()
    if not Path(a.chrome).exists():
        a.chrome = next(str(p) for p in Path('/opt/pw-browsers').glob('chromium-*/chrome-linux*/chrome'))
    a.out.mkdir(parents=True, exist_ok=True)
    release = json.loads((a.site / 'release.json').read_text())
    play = release['experiences']['play']
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Served, directory=str(a.site)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}' + BASE
    checks = []

    def check(name, ok, **detail):
        checks.append(dict(check=name, ok=bool(ok), **detail))
        print(('PASS ' if ok else 'FAIL ') + name, json.dumps(detail, default=str)[:400], flush=True)

    res = dict(release=release.get('release'), git_revision=release.get('git_revision'), served=BASE,
               browser='headless Chromium, SwiftShader software WebGL', classes='links: CI-equivalent local; cold, fps: EMU+SW (relative only); logic: browser runtime, drawing off')
    t0 = time.monotonic()
    try:
        if 'links' in a.legs:
            res['links'] = leg_links(url, a.chrome, a.out, check)
        if 'cold' in a.legs:
            res['cold'] = leg_cold(url, play['page'], a.chrome, a.out, check)
        if 'logic' in a.legs:
            res['logic'] = leg_logic(url, play['page'], play.get('native_reference') or {}, a.chrome, a.out, check, a.only, a.frame_shell)
            res['logic_frames'] = 'on demand (headless shell)' if a.frame_shell else 'real time'
    finally:
        server.shutdown()
    res['seconds'] = round(time.monotonic() - t0)
    res['result'] = 'PASS' if checks and all(c['ok'] for c in checks) else 'FAIL'
    res['checks'] = checks
    name = 'journey.json' if set(a.legs) == {'links', 'cold', 'logic'} and not a.only else f"journey_{'_'.join(a.legs)}.json"
    (a.out / name).write_text(json.dumps(res, indent=1, default=str) + '\n')
    print(res['result'], res['seconds'], 's')


if __name__ == '__main__':
    main()
