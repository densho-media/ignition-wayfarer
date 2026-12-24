#!/usr/bin/env python3
"""Explore · First look (#133), checked on its own in headless Chrome against a built site, served as GitHub Pages serves it: under
/ignition-wayfarer/, gzip -6 and `Cache-Control: max-age=600`. On demand, not part of CI's browser check.

    python3 tools/explore_check.py <site dir> --out <dir> [--chrome <binary>] [--profiles phone landscape desktop]

Per profile, cold and repeat: the ship loads with every exported mesh node and triangle of Explore Ship (each batched placement mapped to
its own triangle range), within the 5 MB wire budget,
without any Godot, EVA or Draco file; one finger (or the mouse) turns, two fingers (or the wheel) zoom, the keys turn, zoom and reset;
a still view draws nothing; the ship keeps at least 85 % of the workspace clear at rest (#161); a tap on a part highlights and frames it and
opens its sheet with sourced values, Back closes the sheet and returns the focus, Home resets the view, and the Parts list reaches every
part by keyboard with Escape returning the focus. Then the three ways on (Walk inside, Go outside, Full 3D viewer with the pose carried), the Explore tab from
another page, and the fallback without WebGL. Last the Overview's entry (#149): Explore the ship opens First look by tap and by Enter,
nothing loads before the choice, Back and Forward work, and Ship 3D and the direct viewer/ link still open the full viewer. Writes check.json and a screenshot per profile.
"""
import argparse
import functools
import gzip
import http.server
import json
import math
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import explore_preview
from web_check import BASE, Chrome, Page, Site, Traffic

PROFILES = {
    'phone': {'width': 390, 'height': 844, 'deviceScaleFactor': 3, 'mobile': True, 'touch': True},
    'landscape': {'width': 844, 'height': 390, 'deviceScaleFactor': 3, 'mobile': True, 'touch': True},
    'desktop': {'width': 1280, 'height': 800, 'deviceScaleFactor': 1, 'mobile': False, 'touch': False},
}
GODOT_OR_EVA = ('/play/', '.pck', '.wasm', 'engine-', 'walk-', 'draco', '/viewer/model/wayfarer-', '/viewer/model/nodes-', 'viewer.js')
UNCOMPRESSED = ('.webp', '.png', '.jpg')
READY_SECONDS = 240
REPEAT_WIRE_LIMIT_BYTES = 50_000
STILL_SECONDS = 4
CLEAR_AT_REST_MIN = 0.85
OVERLAYS = "['model', 'parts-open', 'reset-view', 'go-full', 'hint', 'status'].map(id => document.getElementById(id)).concat([document.querySelector('.explore-go')])"
SECTION_TAB = ".wos-sub a[href*='{}']"
CAMERA = 'window.wayfarerExplore.camera()'
NO_WEBGL = ("const getContext = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = "
            "function (kind, ...options) { return /webgl/.test(kind) ? null : getContext.call(this, kind, ...options); };")


class PagesSite(Site):
    """The project subpath with gzip -6 for every compressible file and Pages' ten-minute cache."""

    def send_head(self):
        path = Path(self.translate_path(self.path.split('?')[0].split('#')[0]))
        if path.is_dir():
            if not self.path.split('?')[0].endswith('/'):
                return super().send_head()
            path = path / 'index.html'
        if not path.is_file():
            return super().send_head()
        body = path.read_bytes()
        compress = path.suffix not in UNCOMPRESSED and 'gzip' in self.headers.get('Accept-Encoding', '')
        if compress:
            body = gzip.compress(body, compresslevel=6, mtime=0)
        self.send_response(200)
        self.send_header('Content-Type', self.guess_type(str(path)))
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'max-age=600')
        if compress:
            self.send_header('Content-Encoding', 'gzip')
        self.end_headers()
        return _Body(body)


class _Body:
    def __init__(self, data):
        self.data = data

    def read(self, *_):
        data, self.data = self.data, b''
        return data

    def close(self):
        pass


def serve(site):
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(PagesSite, directory=str(site)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f'http://127.0.0.1:{server.server_address[1]}{BASE}'


def emulate(page, profile):
    metrics = {k: profile[k] for k in ('width', 'height', 'deviceScaleFactor', 'mobile')}
    page.send('Emulation.setDeviceMetricsOverride', metrics)
    page.send('Emulation.setTouchEmulationEnabled', {'enabled': profile['touch'], 'maxTouchPoints': 5})


def canvas_centre(page):
    return page.js("(() => { const r = document.getElementById('view').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()")


def camera_distance(camera):
    return math.dist(camera[:3], camera[3:])


def settle(page, timeout_s=60):
    """The camera once damping has stopped it: two reads a second apart that agree (software frames can take a second each)."""
    end, last = time.monotonic() + timeout_s, None
    while time.monotonic() < end:
        page.js('new Promise(r => setTimeout(r, 1000))', timeout=120)
        now = page.js(CAMERA)
        if last and math.dist(now[:3], last[:3]) < 0.01:
            return now
        last = now
    return last


def touch_drag(page, start, end, steps=4):
    page.touch('touchStart', [start])
    for i in range(1, steps + 1):
        t = i / steps
        page.touch('touchMove', [(start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t)])
    page.touch('touchEnd', [])


def pinch(page, centre, spread_from, spread_to, steps=4):
    x, y = centre
    page.touch('touchStart', [(x - spread_from, y), (x + spread_from, y)])
    for i in range(1, steps + 1):
        s = spread_from + (spread_to - spread_from) * i / steps
        page.touch('touchMove', [(x - s, y), (x + s, y)])
    page.touch('touchEnd', [])


def key(page, name, code, key_code):
    for kind in ('rawKeyDown', 'keyUp'):
        page.send('Input.dispatchKeyEvent', {'type': kind, 'key': name, 'code': code, 'windowsVirtualKeyCode': key_code})


def open_first_look(page, traffic, url):
    mark = traffic.mark()
    started = time.monotonic()
    page.send('Page.navigate', {'url': url + 'explore/'})
    ready = page.wait('!!(window.wayfarerExplore && (window.wayfarerExplore.ready || window.wayfarerExplore.error))', READY_SECONDS)
    seconds = round(time.monotonic() - started, 1)
    requests, console = traffic.since(mark)
    return ready and page.js('window.wayfarerExplore.ready'), seconds, requests, console


def run_profile(name, profile, url, site, chrome, traffic, out, record):
    viewer = json.loads((site / 'viewer/build.json').read_text())
    page = Page(chrome)
    page.send('Network.setCacheDisabled', {'cacheDisabled': False})
    emulate(page, profile)
    page.send('Network.clearBrowserCache')
    ready, seconds, requests, console = open_first_look(page, traffic, url)
    wire = sum(b for _, _, b, _ in requests)
    record(f'{name}: the ship loads cold', ready, seconds=seconds, error=page.js('window.wayfarerExplore?.error'))
    if not ready:
        return
    heavy = [u for u, _, _, _ in requests if any(h in u for h in GODOT_OR_EVA)]
    outside = [u for u, _, _, _ in requests if BASE not in u and not u.startswith('data:')]
    failed = [(u, s, f) for u, s, _, f in requests if f or (s and s >= 400)]
    record(f'{name}: cold first look within {explore_preview.WIRE_BUDGET_BYTES} bytes on the wire', wire <= explore_preview.WIRE_BUDGET_BYTES,
           wire_bytes=wire, requests=len(requests))
    record(f'{name}: no Godot, EVA, Draco or Explore Ship file before a choice', not heavy, heavy=heavy[:5])
    record(f'{name}: every request served from the project subpath and found', not outside and not failed, outside=outside[:3], failed=failed[:3])
    errors = [text for kind, text in console if kind in ('error', 'assert', 'exception')]
    record(f'{name}: no script errors', not errors, errors=errors[:3])
    parity = page.js('(() => { let nodes = 0, triangles = 0; window.wayfarerExplore.model.traverse(o => { if (o.name.startsWith("WF_")) nodes++; '
                     'if (o.isMesh) triangles += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position?.count ?? 0) / 3; }); '
                     'return [nodes, triangles]; })()')
    record(f'{name}: every exported mesh node and triangle of Explore Ship', parity == [viewer['glb']['mesh_nodes'], viewer['triangles']],
           first_look=parity, viewer=[viewer['glb']['mesh_nodes'], viewer['triangles']])
    components = page.js('(() => { const batched = new Map(); let mapped = 0, merged = 0; window.wayfarerExplore.model.traverse(o => { '
                         'if (o.userData.batchedTriangles) batched.set(o.name, o.userData.batchedTriangles); }); '
                         'for (const b of window.wayfarerExplore.batches) { const { nodes, firstTriangle } = b.userData.components; merged += b.geometry.index.count / 3; '
                         'nodes.forEach((n, i) => { const end = i + 1 < nodes.length ? firstTriangle[i + 1] : b.geometry.index.count / 3; '
                         'if (batched.get(n) === end - firstTriangle[i]) mapped++; }); } '
                         'return { placements: batched.size, mapped, batches: window.wayfarerExplore.batches.length, merged_triangles: merged }; })()')
    record(f'{name}: every batched placement maps to its own triangle range', components['placements'] > 0 and components['mapped'] == components['placements'],
           **components)
    calls = page.js('window.wayfarerExplore.renderer.calls')

    centre = canvas_centre(page)
    before = settle(page)
    if profile['touch']:
        touch_drag(page, centre, (centre[0] + 120, centre[1] + 30))
        turned = settle(page)
        pinch(page, centre, 40, 130)
        zoomed = settle(page)
    else:
        page.drag(centre, (centre[0] + 160, centre[1] + 40))
        turned = settle(page)
        page.mouse('mouseWheel', *centre, deltaX=0, deltaY=-600)
        zoomed = settle(page)
    record(f'{name}: {"one finger" if profile["touch"] else "the mouse"} turns the ship', math.dist(before[:3], turned[:3]) > 1, camera=turned)
    record(f'{name}: {"two fingers" if profile["touch"] else "the wheel"} zoom', camera_distance(zoomed) < camera_distance(turned) * 0.98,
           distance_m=[round(camera_distance(turned), 1), round(camera_distance(zoomed), 1)])
    page.js("document.getElementById('view').focus()")
    key(page, 'ArrowLeft', 'ArrowLeft', 37)
    keyed = settle(page)
    key(page, '-', 'Minus', 189)
    farther = settle(page)
    key(page, 'Home', 'Home', 36)
    reset = settle(page)
    record(f'{name}: arrow keys turn, minus zooms out, Home resets', math.dist(zoomed[:3], keyed[:3]) > 1
           and camera_distance(farther) > camera_distance(keyed) * 1.05 and math.dist(reset[:3], before[:3]) < 0.5,
           keyed=keyed, reset=reset, start=before)
    page.js(f'new Promise(r => setTimeout(r, {STILL_SECONDS * 1000}))', timeout=120)
    draws = page.js('window.wayfarerExplore.draws')
    page.js(f'new Promise(r => setTimeout(r, {STILL_SECONDS * 1000}))', timeout=120)
    record(f'{name}: a still view draws nothing', page.js('window.wayfarerExplore.draws') == draws, draws=[draws, page.js('window.wayfarerExplore.draws')])
    record(f'{name}: the ways on are in view', page.js("['interior/', 'exterior/', 'viewer/'].every(way => [...document.querySelectorAll("
                                                       "`.explore-go a[href*='${way}'], .wos-sub a[href*='${way}']`)].filter(a => { const r = a.getBoundingClientRect(); "
                                                       "return r.width > 0 && r.bottom <= innerHeight && r.right <= innerWidth; }).length === 1)"))
    record(f'{name}: no horizontal overflow', not page.js('document.documentElement.scrollWidth > innerWidth'))
    page.screenshot(out / f'{name}.png')
    check_parts(page, name, profile, before, record, out)

    mark = traffic.mark()
    page.send('Page.reload')
    repeat_ready = page.wait('!!(window.wayfarerExplore && window.wayfarerExplore.ready)', READY_SECONDS)
    repeat = sum(b for _, _, b, _ in traffic.since(mark)[0])
    record(f'{name}: a repeat visit fetches under {REPEAT_WIRE_LIMIT_BYTES} bytes', repeat_ready and repeat < REPEAT_WIRE_LIMIT_BYTES, wire_bytes=repeat)
    metrics = {'cold_wire_bytes': wire, 'requests': len(requests), 'cold_loads': [[u.split(BASE, 1)[-1], b] for u, _, b, _ in requests if not u.startswith('data:')], 'ready_s_sw': seconds, 'repeat_wire_bytes': repeat, 'draw_calls': calls,
               'renderer': 'SwiftShader software WebGL (relative only)'}
    return page, metrics


def press_enter(page):
    for kind in ('keyDown', 'keyUp'):
        page.send('Input.dispatchKeyEvent', {'type': kind, 'key': 'Enter', 'code': 'Enter', 'windowsVirtualKeyCode': 13, 'text': '\r'})


def clear_share(page):
    """The share of the workspace (the stage) that no overlay covers: the view tools, the ways on, the model chip, the hint and status."""
    return page.js(f"(() => {{ const s = document.getElementById('stage').getBoundingClientRect(); const covered = {OVERLAYS}"
                   ".filter(e => e && !e.hidden && e.offsetParent).map(e => e.getBoundingClientRect()).reduce((a, r) => a + r.width * r.height, 0); "
                   "return 1 - covered / (s.width * s.height); })()")


def part_point(page, wanted='S03'):
    """A canvas point that shows the wanted part (or any part), found with the page's own one-pixel pick."""
    return page.js(f"(() => {{ const r = document.getElementById('view').getBoundingClientRect(); let any = null; "
                   f"for (let y = r.top + 24; y < r.bottom - 24; y += 24) for (let x = r.left + 12; x < r.right - 12; x += 24) {{ "
                   f"const id = window.wayfarerExplore.partAt(x, y); if (id === '{wanted}') return [x, y, id]; if (id && !any) any = [x, y, id]; }} return any; }})()", timeout=240)


def tap(page, profile, point):
    if profile['touch']:
        page.touch('touchStart', [point])
        page.touch('touchEnd', [])
    else:
        page.click(*point)


def check_parts(page, name, profile, start, record, out):
    clear = clear_share(page)
    record(f'{name}: the ship keeps at least {CLEAR_AT_REST_MIN:.0%} of the workspace clear at rest', clear >= CLEAR_AT_REST_MIN, clear=round(clear, 3))
    point = part_point(page)
    if not point:
        record(f'{name}: a tap finds a part', False)
        return
    x, y, wanted = point
    tap(page, profile, (x, y))
    opened = page.wait(f"window.wayfarerExplore.selected === '{wanted}' && !document.getElementById('sheet').hidden && location.hash === '#part={wanted}'", 60)
    framed = settle(page)
    sheet = page.js("({ title: document.getElementById('sheet-title').textContent, facts: document.querySelectorAll('#part-facts > div').length, "
                    "marks: [...document.querySelectorAll('#part-facts .explore-mark')].map(m => m.textContent), "
                    "sources: [...document.querySelectorAll('#part-facts .explore-mark')].every(m => m.title.length > 0), "
                    "actions: [...document.querySelectorAll('#part-actions a')].map(a => a.textContent), focus: document.activeElement.id })")
    record(f'{name}: a tap on a part highlights and frames it and opens one sheet with its sourced values and ways on',
           opened and math.dist(framed[3:], start[3:]) > 1 and sheet['actions'] and sheet['sources'] and sheet['focus'] == 'sheet-title',
           part=wanted, **sheet)
    page.screenshot(out / f'{name}_part.png')
    page.js('history.back()')
    closed = page.wait("document.getElementById('sheet').hidden && location.hash === '' && !window.wayfarerExplore.sheet", 30)
    record(f'{name}: Back closes the sheet, keeps the page and returns the focus to the ship', closed
           and page.js("location.pathname.endsWith('/explore/') && document.activeElement.id === 'view'"), focus=page.js('document.activeElement.id'))
    page.js("document.getElementById('view').focus()")
    key(page, 'Home', 'Home', 36)
    reset = settle(page)
    record(f'{name}: Home resets the view after a part was framed', math.dist(reset[:3], start[:3]) < 0.5, reset=reset, start=start)
    page.js("document.getElementById('parts-open').focus()")
    press_enter(page)
    listed = page.wait("location.hash === '#parts' && document.querySelectorAll('.explore-part').length === window.wayfarerExplore.parts.length", 30)
    page.js("document.querySelectorAll('.explore-part')[0].focus()")
    press_enter(page)
    first = page.js('window.wayfarerExplore.parts[0]')
    chosen = page.wait(f"window.wayfarerExplore.selected === '{first}' && location.hash === '#part={first}'", 30)
    key(page, 'Escape', 'Escape', 27)
    escaped = page.wait("document.getElementById('sheet').hidden && location.hash === ''", 30)
    record(f'{name}: the Parts list reaches every part by keyboard, and Escape closes the sheet with the focus back on Parts',
           listed and chosen and escaped and page.js("document.activeElement.id === 'parts-open'"), part=first, focus=page.js('document.activeElement.id'))
    key(page, 'Home', 'Home', 36)
    settle(page)


def check_ways_on(page, traffic, url, record):
    camera = page.js(CAMERA)
    for path, ready in (('interior/', "!!document.getElementById('start')"), ('exterior/', "!!document.getElementById('start')")):
        page.send('Page.navigate', {'url': url + 'explore/'})
        page.wait('!!(window.wayfarerExplore && window.wayfarerExplore.ready)', READY_SECONDS)
        mark = traffic.mark()
        page.click(*page.centre_of(SECTION_TAB.format(path)))
        arrived = page.wait(f"location.pathname === '{BASE}{path}' && document.readyState === 'complete' && {ready}", 60)
        heavy = [u for u, _, _, _ in traffic.since(mark)[0] if any(h in u for h in ('.pck', '.wasm', 'engine-', 'walk-'))]
        record(f'ways on: the {path} tab opens under the project subpath with no engine or pack before Start', arrived and not heavy, heavy=heavy[:3])
    page.send('Page.navigate', {'url': url + 'explore/'})
    page.wait('!!(window.wayfarerExplore && window.wayfarerExplore.ready)', READY_SECONDS)
    page.drag(canvas_centre(page), (canvas_centre(page)[0] + 120, canvas_centre(page)[1]))
    carried = settle(page)
    page.click(*page.centre_of(SECTION_TAB.format('viewer/')))
    opened = page.wait(f"location.pathname === '{BASE}viewer/' && !!(window.wayfarer && window.wayfarer.model)", READY_SECONDS)
    hash_pose = page.js("(/cam=([-\\d.,e]+)/.exec(location.hash) || [])[1] || ''")
    pose = [float(v) for v in hash_pose.split(',')] if hash_pose else []
    record('ways on: the Ship 3D tab opens Explore Ship at the same pose', opened and len(pose) == 6 and math.dist(pose[:3], carried[:3]) < 0.5,
           pose=pose, first_look=[round(v, 2) for v in carried], camera_before_turn=camera)
    page.send('Page.navigate', {'url': url + 'explore/#part=S01'})
    page.wait("!!(window.wayfarerExplore && window.wayfarerExplore.ready && window.wayfarerExplore.selected === 'S01')", READY_SECONDS)
    framed = settle(page)
    page.js("[...document.querySelectorAll('#part-actions a')].find(a => a.textContent === 'Show in Ship 3D').dispatchEvent(new PointerEvent('pointerdown'))")
    page.click(*page.centre_of('#part-actions a:last-child'))
    focused = page.wait(f"location.pathname === '{BASE}viewer/' && !!(window.wayfarer && window.wayfarer.model) && /focus=s:S01/.test(location.hash)", READY_SECONDS)
    hash_pose = page.js("(/cam=([-\\d.,e]+)/.exec(location.hash) || [])[1] || ''")
    pose = [float(v) for v in hash_pose.split(',')] if hash_pose else []
    record('ways on: a part link opens Explore Ship focused on that subsystem at the same pose', focused and len(pose) == 6
           and math.dist(pose[:3], framed[:3]) < 0.5, hash=page.js('location.hash'))
    page.send('Page.navigate', {'url': url + 'status/'})
    page.wait("document.readyState === 'complete'", 30)
    explore_tab = page.js("[...document.querySelectorAll('.wos-bar a')].filter(a => a.textContent.trim() === 'Explore').map(a => a.href)")
    record('shell: the Explore module opens the first look', bool(explore_tab) and all(h.endswith(f'{BASE}explore/') for h in explore_tab),
           hrefs=explore_tab)


def check_without_webgl(chrome, traffic, url, record, out):
    page = Page(chrome)
    emulate(page, PROFILES['phone'])
    page.send('Page.addScriptToEvaluateOnNewDocument', {'source': NO_WEBGL})
    page.send('Page.navigate', {'url': url + 'explore/'})
    page.wait('!!(window.wayfarerExplore && window.wayfarerExplore.error)', 60)
    state = page.js("({ status: document.getElementById('status').textContent, still: getComputedStyle(document.querySelector('.explore-still')).visibility, "
                    "img: document.querySelector('.explore-still img').complete, links: ['go-walk', 'go-outside', 'go-full']"
                    ".map(id => document.getElementById(id).getAttribute('href')) })")
    record('fallback: without WebGL the picture, a plain message and every link stay', state['still'] == 'visible'
           and 'cannot show 3D' in state['status'] and state['links'] == ['../interior/', '../exterior/', '../viewer/'], **state)
    page.screenshot(out / 'phone_no_webgl.png')


def check_overview_entry(chrome, traffic, url, record, out):
    page = Page(chrome)
    emulate(page, PROFILES['phone'])
    mark = traffic.mark()
    page.send('Page.navigate', {'url': url})
    page.wait("document.readyState === 'complete' && !!document.getElementById('go-explore')", 60)
    early = [u for u, _, _, _ in traffic.since(mark)[0] if '/explore/' in u or any(h in u for h in GODOT_OR_EVA)]
    record('overview: nothing of First look or an engine loads before the choice', not early, early=early[:3])
    page.screenshot(out / 'phone_overview.png')
    x, y = page.centre_of('#go-explore')
    mark = traffic.mark()
    page.touch('touchStart', [(x, y)])
    page.touch('touchEnd', [])
    first_look = f"location.href.startsWith('{url}explore/') && !!(window.wayfarerExplore && window.wayfarerExplore.ready)"
    tapped = page.wait(first_look, READY_SECONDS)
    heavy = [u for u, _, _, _ in traffic.since(mark)[0] if any(h in u for h in GODOT_OR_EVA)]
    record('overview: a tap on Explore the ship opens First look, with no engine or Explore Ship file', tapped and not heavy,
           path=page.js('location.pathname'), heavy=heavy[:3])
    page.js('history.back()')
    back = page.wait(f"location.href === '{url}' && !!document.getElementById('go-explore')", 60)
    page.js('history.forward()')
    forward = page.wait(first_look, READY_SECONDS)
    record('overview: Back returns to the Overview and Forward to First look', back and forward, path=page.js('location.pathname'))
    ship_3d = page.js("[...document.querySelectorAll('.wos-sub a')].filter(a => a.textContent.trim() === 'Ship 3D').map(a => a.getAttribute('href'))")
    record('overview: the Ship 3D tab still opens the full viewer', bool(ship_3d) and all(h.endswith('viewer/') for h in ship_3d), hrefs=ship_3d)

    emulate(page, PROFILES['desktop'])
    page.send('Page.navigate', {'url': url})
    page.wait("document.readyState === 'complete' && !!document.getElementById('go-explore')", 60)
    page.js("document.getElementById('go-explore').focus()")
    focused = page.js("document.activeElement.id")
    for kind in ('keyDown', 'keyUp'):
        page.send('Input.dispatchKeyEvent', {'type': kind, 'key': 'Enter', 'code': 'Enter', 'windowsVirtualKeyCode': 13, 'text': '\r'})
    entered = page.wait(first_look, READY_SECONDS)
    record('overview: Enter on the focused Explore the ship opens First look', focused == 'go-explore' and entered, focused=focused)
    page.send('Page.navigate', {'url': url + 'viewer/'})
    direct = page.wait("!!(window.wayfarer && window.wayfarer.model)", READY_SECONDS)
    record('overview: the direct viewer/ link still opens Explore Ship', direct)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('site', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--chrome', default=shutil.which('google-chrome') or shutil.which('chromium') or '/opt/pw-browsers/chromium')
    ap.add_argument('--profiles', nargs='+', choices=list(PROFILES), default=list(PROFILES))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    site = a.site.resolve()
    results, metrics = [], {}

    def record(check, ok, **detail):
        results.append({'check': check, 'ok': bool(ok), **detail})
        print(('PASS ' if ok else 'FAIL ') + check + ('' if ok else f' {json.dumps(detail)[:600]}'), flush=True)

    server, url = serve(site)
    profile_dir = Path(tempfile.mkdtemp(prefix='explore-check-'))
    with open(a.out / 'chrome.log', 'w') as log:
        chrome = Chrome(a.chrome, profile_dir, log, extra=('--disable-features=BackForwardCache',))
        traffic = Traffic(chrome)
        try:
            last = None
            for name in a.profiles:
                outcome = run_profile(name, PROFILES[name], url, site, chrome, traffic, a.out, record)
                if outcome:
                    last, metrics[name] = outcome
            if last:
                emulate(last, PROFILES['desktop'])
                check_ways_on(last, traffic, url, record)
            check_without_webgl(chrome, traffic, url, record, a.out)
            check_overview_entry(chrome, traffic, url, record, a.out)
        finally:
            chrome.close()
            server.shutdown()
            shutil.rmtree(profile_dir, ignore_errors=True)
    report = {'result': 'PASS' if results and all(r['ok'] for r in results) else 'FAIL', 'url': BASE, 'metrics': metrics, 'checks': results,
              'release': json.loads((site / 'release.json').read_text()).get('release')}
    (a.out / 'check.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'result': report['result'], 'metrics': metrics}, indent=1))
    return report['result'] == 'PASS'


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
