"""Browser check of the Wayfarer site: headless Chrome over the DevTools pipe (standard library only).

Serves the site under /ignition-wayfarer/ (the GitHub Pages project path) with software WebGL drawn in real time
(Mesa llvmpipe where the system has it, else SwiftShader; --webgl) and the cache off,
and walks it as a visitor does, recording every request:
  start      the start page loads only index.html, site.css, wos.js, release.json, thumbs/*.webp and the ride's poster: no model, engine or library, no canvas
  viewer     Explore Ship from its link: whole-ship framing, orbit, zoom, pan, reset, presets, picking, the four styles, assembly states,
             Hybrid focus, the picking policy, exported colours, Reset appearance, the #cam and appearance bookmarks, no Enter Wayfarer file
  play       Explore Interior and Explore Exterior, each from its start-page choice: the launcher requests no engine before Start; Start
             boots Godot and that experience's own scene (the walk, EXC-001; EVA Operations, EVA-OPS-001) and no other, with no viewer
             file and no error; the player acts (the trainee walks on W; the astronaut undocks, lets go, thrusts, takes the drone) and
             the scene's published state follows; Exit returns to that experience's launcher
  switching  Exit back to the start page, Explore Ship again; page-renderer memory, read after a garbage collection, returns to the start-page
             level (Chrome runs with the back-forward cache off, so this measures what the pages retain)
  equivalence  the walk's own check (both rings round and back to the station), the EVA Operations, worker route and inspection checks,
             drawing off, must pass in the browser as in the native build of the same package (a second browser, alongside the main walk)
  phone      the start page and the viewer at 390 x 844 with one-finger orbit and pinch zoom; the status page renders
  touch walk the walk on an emulated phone (844 x 390, DPR 3 for the welcome, then 1): welcome, the 1-D stick down the boarding line to the shut outer
             hatch, Use opens it, a look drag, Map and View (a side browser; emulation, not a phone's frame rate)
Screenshots, metrics and check.json go to --out; --record writes the summary into the site's release.json. It checks behaviour,
loading isolation and transfer sizes, not frame rates on real hardware. The viewer's camera damping is switched off before input.
--part runs one part (main: start, viewer, play, switching, phone, review; equivalence; walk); CI splits main into main-viewer (start,
viewer, review) and main-play (start, play, switching, phone), and equivalence into equivalence-walk and equivalence-eva; a site
check runs review with equivalence-eva.
Each part runs on its own runner and --merge combines their check.json (a missing part fails), recording into
release.json with --record. On request only (not in CI): --part training plays the SYS-001 systems proof (#interior-systems) and the
DS-1 Deadship tutorial (#interior-deadship) with every action answered by the player's own key, then on an emulated phone by its
touch button, and saves their stills; --part training-scripted runs their scripted checks in the browser. --frame-shell runs the equivalence part in a Chrome headless shell with frames on demand (FramePump):
the same checks on the same 1/60 s frames, about ten times sooner than in real time.

    python3 tools/web_check.py <site dir> --out <dir> [--chrome google-chrome] [--record] [--part main|equivalence|walk ...] [--frame-shell <chrome-headless-shell>]
    python3 tools/web_check.py <site dir> --out <dir> --part training [--training systems|deadship|airflow|shared-air[-purge|-separate|-separate-late|-nocontain]|borrowed-air[-pump|-relocate|-cannibalize]|dark-bus[-dark-b|-economy|-keep-garden|-short]] [--no-touch] [--rotate]
    python3 tools/web_check.py <site dir> --merge <part out dir> ... --out <dir> [--record]
"""
import argparse
import base64
import fcntl
import functools
import http.server
import json
import math
import os
from pathlib import Path

# The coil the engine-inspection checks open: the Vertex closure coil C1, or the Fiji Crown's seed ring S1 (FDA Phase VI).
def _engine_coil():
    import tomllib
    s = tomllib.loads((Path(__file__).resolve().parents[1] / 'data/wayfarer_3d.toml').read_text())
    return 'VTX_S1_Winding' if s.get('propulsion_representation', {}).get('active') == 'DISTRIBUTED_FIJI_CROWN' else 'VTX_C1_Winding'


ENGINE_COIL = _engine_coil()
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

BASE = '/ignition-wayfarer/'



# CTRL-001: the stored line of one action in the controls profile, read straight from Godot's IndexedDB copy of user://.
IDB_LINE = """new Promise(r => { const q = indexedDB.open('/userfs'); q.onerror = () => r('');
  q.onsuccess = () => { try { const g = q.result.transaction('FILE_DATA').objectStore('FILE_DATA').get('/userfs/godot/app_userdata/Wayfarer/wayfarer_controls.cfg');
    g.onsuccess = () => { const v = g.result; const t = v && v.contents ? new TextDecoder().decode(v.contents) : '';
      const m = t.match(/^{key}=[\\s\\S]*?\\]$/m); r(m ? m[0].slice(0, 300) : ''); }; g.onerror = () => r(''); } catch (e) { r(''); } }; })"""

LS_LINE = """Promise.resolve((() => { let t = ''; try { t = localStorage.getItem('wayfarer_controls') || ''; } catch (e) { }
  const m = t.match(/^{key}=[\\s\\S]*?\\]$/m); return m ? m[0].slice(0, 300) : ''; })())"""

class Site(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      '.js': 'text/javascript', '.wasm': 'application/wasm', '.glb': 'model/gltf-binary', '.json': 'application/json'}

    def translate_path(self, path):
        if not path.startswith(BASE):
            return '/nonexistent'          # only the project subpath exists, as on GitHub Pages
        return super().translate_path('/' + path[len(BASE):])

    def log_message(self, *args):
        pass


# Software WebGL backends Chrome can draw with in a headless CI VM. All draw every frame on the CPU in real time. Mesa's multithreaded
# LLVM rasterizer is reached through ANGLE's EGL backend (llvmpipe, needs the system's Mesa EGL) or its Vulkan backend (lavapipe, needs
# Mesa's Vulkan drivers); SwiftShader ships with Chrome. Each names its rasterizer in the WebGL renderer string.
WEBGL_SWITCHES = {
    'llvmpipe': ('--use-gl=angle', '--use-angle=gl-egl'),
    'lavapipe': ('--use-angle=vulkan', '--enable-features=Vulkan'),
    'swiftshader': ('--use-angle=swiftshader', '--enable-unsafe-swiftshader'),
}
WEBGL_RASTERIZER = {'llvmpipe': 'llvmpipe', 'lavapipe': 'llvmpipe', 'swiftshader': 'swiftshader'}
WEBGL_PREFERENCE = ('lavapipe', 'llvmpipe', 'swiftshader')
WEBGL_RENDERER_JS = """(() => { const gl = document.createElement('canvas').getContext('webgl2'); if (!gl) return '';
  const d = gl.getExtension('WEBGL_debug_renderer_info'); return gl.getParameter(d ? d.UNMASKED_RENDERER_WEBGL : gl.RENDERER); })()"""
webgl_backend = {}          # binary -> (backend, renderer string); filled by choose_webgl, empty means SwiftShader
webgl_choice = {}           # 'wanted' and 'sandbox' once check() asks for a choice: each binary is then probed when it first starts
webgl_probe_lock = threading.Lock()


def webgl_switches(binary):
    with webgl_probe_lock:
        if binary not in webgl_backend and webgl_choice:
            print('WebGL', binary, choose_webgl(binary, webgl_choice['sandbox'], webgl_choice['wanted']), flush=True)
    return WEBGL_SWITCHES[webgl_backend.get(binary, ('swiftshader',))[0]]


def webgl_label(binary):
    backend, renderer = webgl_backend.get(binary, ('swiftshader', 'SwiftShader'))
    return f'{renderer} (software WebGL, {backend})'


def probe_webgl(binary, backend, sandbox):
    """The WebGL 2 renderer string Chrome reports with this backend's switches, '' when it draws no WebGL 2 there."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        log_path = Path(profile) / 'chrome.log'
        with open(log_path, 'w') as log:
            chrome = Chrome(binary, profile, log, sandbox, webgl=backend)
            try:
                renderer = Page(chrome).js(WEBGL_RENDERER_JS, timeout=30) or ''
            except (RuntimeError, TimeoutError):
                renderer = ''
            finally:
                chrome.close()
        if not renderer:
            gpu = [line for line in log_path.read_text(errors='replace').splitlines() if re.search(r'gpu|egl|vulkan|angle|gl_', line, re.I)]
            print(*(f'  {line[:240]}' for line in gpu[-6:]), sep='\n', flush=True)
        return renderer


def choose_webgl(binary, sandbox, wanted='auto'):
    """Pick the software WebGL backend for `binary`: the first of WEBGL_PREFERENCE that draws WebGL 2 under its own name, or `wanted`."""
    for backend in (WEBGL_PREFERENCE if wanted == 'auto' else (wanted,)):
        renderer = probe_webgl(binary, backend, sandbox)
        print(f'WebGL probe {backend}: {renderer or "no WebGL 2"}', flush=True)
        if WEBGL_RASTERIZER[backend] in renderer.lower():
            webgl_backend[binary] = (backend, renderer)
            return webgl_backend[binary]
    raise RuntimeError(f'{binary}: no software WebGL 2 backend draws ({wanted})')


class Chrome:
    """One browser over --remote-debugging-pipe: NUL-terminated JSON messages on fds 3 (in) and 4 (out)."""

    def __init__(self, binary, profile, log, sandbox=True, extra=(), webgl=None):
        to_chrome, from_chrome = os.pipe(), os.pipe()
        child_in, child_out = (fcntl.fcntl(fd, fcntl.F_DUPFD, 10) for fd in (to_chrome[0], from_chrome[1]))

        def fds():
            os.dup2(child_in, 3); os.dup2(child_out, 4)
        switches = WEBGL_SWITCHES[webgl] if webgl else webgl_switches(binary)
        args = [binary, '--headless=new', '--remote-debugging-pipe', *switches,
                '--ignore-gpu-blocklist', '--no-first-run', '--no-default-browser-check', '--disable-extensions',
                f'--user-data-dir={profile}', '--window-size=1280,800', *([] if sandbox and os.geteuid() else ['--no-sandbox']), *extra, 'about:blank']
        self.process = subprocess.Popen(args, pass_fds=(3, 4, child_in, child_out), preexec_fn=fds,
                                        stdout=log, stderr=log)
        for fd in (to_chrome[0], from_chrome[1], child_in, child_out):
            os.close(fd)
        self.out, self.inp = to_chrome[1], from_chrome[0]
        self.next_id, self.replies, self.events = 0, {}, queue.Queue()
        self.lock = threading.Condition()
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        buffer = b''
        while chunk := os.read(self.inp, 1 << 16):
            buffer += chunk
            *messages, buffer = buffer.split(b'\0')
            for raw in messages:
                message = json.loads(raw)
                if 'id' in message:
                    with self.lock:
                        self.replies[message['id']] = message
                        self.lock.notify_all()
                else:
                    self.events.put(message)

    def send(self, method, params=None, session=None, timeout=60):
        with self.lock:
            self.next_id += 1
            ident = self.next_id
        os.write(self.out, json.dumps({'id': ident, 'method': method, 'params': params or {},
                                       **({'sessionId': session} if session else {})}).encode() + b'\0')
        with self.lock:
            if not self.lock.wait_for(lambda: ident in self.replies, timeout):
                raise TimeoutError(method)
            reply = self.replies.pop(ident)
        if 'error' in reply:
            raise RuntimeError(f'{method}: {reply["error"]}')
        return reply['result']

    def close(self):
        self.process.kill()
        self.process.wait()


class Page:
    def __init__(self, chrome, begin_frames=False):
        self.chrome = chrome
        target = chrome.send('Target.createTarget', {'url': 'about:blank', **({'enableBeginFrameControl': True} if begin_frames else {})})['targetId']
        self.session = chrome.send('Target.attachToTarget', {'targetId': target, 'flatten': True})['sessionId']
        for domain in ('Page', 'Runtime', 'Network'):
            self.send(f'{domain}.enable')

    def send(self, method, params=None, timeout=60):
        return self.chrome.send(method, params, self.session, timeout)

    def js(self, expression, timeout=60):
        result = self.send('Runtime.evaluate', {'expression': expression, 'returnByValue': True, 'awaitPromise': True}, timeout)
        if 'exceptionDetails' in result:
            raise RuntimeError(f'{expression[:80]}: {result["exceptionDetails"]}')
        return result['result'].get('value')

    def wait(self, expression, timeout):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            try:
                if self.js(expression):
                    return True
            except (RuntimeError, TimeoutError):   # the previous page is still showing, or the next one is mid-navigation
                pass
            time.sleep(0.25)
        return False

    def frames(self, n=2):
        """Let the render loop run (software WebGL on a CI runner can take seconds per frame). The viewer draws on demand
        (viewer.js RENDER_BUDGET), so it is told first that something changed."""
        self.js(f'window.wayfarer?.wake?.(); new Promise(r => {{ let k = {n}; const f = () => --k ? requestAnimationFrame(f) : r(1); requestAnimationFrame(f); }})', timeout=180)

    def at_rest(self):
        """The viewer glides to a view or a part: wait until it has arrived and is drawn."""
        self.wait('!window.wayfarer?.moving?.()', 120)
        self.frames()

    def mouse(self, kind, x, y, button='none', buttons=0, **extra):
        self.send('Input.dispatchMouseEvent', {'type': kind, 'x': x, 'y': y, 'button': button, 'buttons': buttons, **extra})

    def drag(self, start, end, button='left', steps=3):
        mask = {'left': 1, 'right': 2, 'middle': 4}[button]
        self.mouse('mouseMoved', *start)
        self.mouse('mousePressed', *start, button=button, buttons=mask, clickCount=1)
        for i in range(1, steps + 1):
            t = i / steps
            self.mouse('mouseMoved', start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t, button=button, buttons=mask)
        self.mouse('mouseReleased', *end, button=button, buttons=0, clickCount=1)

    def click(self, x, y, hold=0.08):
        # Explicit input timestamps: the release is `hold` seconds after the press, as a person's click, however long the page
        # takes to handle the press (a software-WebGL frame can take seconds and would otherwise read as a long press).
        t = time.time()
        self.mouse('mouseMoved', x, y)
        self.mouse('mousePressed', x, y, button='left', buttons=1, clickCount=1, timestamp=t)
        self.mouse('mouseReleased', x, y, button='left', buttons=0, clickCount=1, timestamp=t + hold)

    def touch(self, kind, points):
        self.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': x, 'y': y, 'id': i} for i, (x, y) in enumerate(points)]})

    def screenshot(self, path, timeout=240):
        # A capture waits for the next compositor frame; a software-rendered Godot frame on a runner that also runs the touch
        # journey's browser can take minutes (main run 66 timed out twice at 60 s). Screenshots are evidence, not checks.
        # The viewer draws on demand (viewer.js RENDER_BUDGET): it draws the current state before the capture.
        self.js('window.wayfarer?.wake ? (window.wayfarer.wake(), new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))) : 0', timeout)
        Path(path).write_bytes(base64.b64decode(self.send('Page.captureScreenshot', {'format': 'png'}, timeout)['data']))

    def centre_of(self, selector):
        # scrolled into view first, as a visitor would, so a choice below the fold is still clicked where it is drawn
        return self.js(f'(() => {{ const e = document.querySelector({json.dumps(selector)}); '
                       f"e.scrollIntoView({{block: 'center', behavior: 'instant'}}); const r = e.getBoundingClientRect(); "
                       f'return [r.x + r.width / 2, r.y + r.height / 2]; }})()')

    def open_fold_around(self, selector):
        summary = self.js(f'(() => {{ const fold = document.querySelector({json.dumps(selector)}).closest("details:not([open])"); if (!fold) return null; '
                          "const summary = fold.querySelector('summary'); summary.scrollIntoView({block: 'center', behavior: 'instant'}); "
                          'const r = summary.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()')
        if summary:
            self.click(*summary)
            self.wait(f'document.querySelector({json.dumps(selector)}).checkVisibility()', 10)


# Cost-Efficient Design: a still viewer draws on demand (viewer.js RENDER_BUDGET). After the active time runs out, a page nobody
# touches draws at most one frame per idle_ms (plus one at the window's edge) and skips the animation frames between; the continuous
# loop it replaced drew on every animation frame and skipped none. Counting skips keeps the check meaningful under software WebGL,
# where one drawn frame can itself take about a second; on a runner whose frames take longer than idle_ms there is nothing to skip,
# so there every drawn frame must be at least idle_ms apart (the renderer, not the page, sets the pace).
STILL_DRAWS = ('new Promise(r => { const w = window.wayfarer, b = w.budget, ms = 6000; '
               'setTimeout(() => { const n0 = w.stats.renders, k0 = w.stats.skipped, t0 = performance.now(); '
               'setTimeout(() => { const drawn = w.stats.renders - n0, skipped = w.stats.skipped - k0, most = Math.ceil(ms / b.idle_ms) + 1; '
               'r({ok: drawn <= most && drawn >= 1 && (skipped > 0 || ms / drawn >= b.idle_ms), drawn, skipped, seconds: +((performance.now() - t0) / 1000).toFixed(2), most, '
               'idle_ms: b.idle_ms, active_ms: b.active_ms}); }, ms); }, b.active_ms + 300); })')

# WEB-004 viewer checks (window.wayfarer exposes the records, the resolved states and the state).
details = lambda result: {k: v for k, v in result.items() if k != 'ok'}
SNAPSHOT = ('(() => { const w = window.wayfarer; let h = 0, mats = 0, vis = 0, n = 0, lines = 0; w.model.traverse(o => { '
            'if (o.isLineSegments) lines++; if (!o.isMesh) return; n++; o.updateMatrixWorld(); '
            'h += o.matrixWorld.elements.reduce((a, x, i) => a + x * (i + 1), 0); if (o.material === o.userData.material) mats++; '
            'if (o.visible === o.userData.visible) vis++; }); return {style: w.style(), meshes: n, transform_sum: +h.toFixed(2), '
            'original_materials: mats, original_visibility: vis, added_lines: lines}; })()')
STYLED = ('(() => { const w = window.wayfarer; let wrong = 0, n = 0; for (const r of w.records) for (const m of r.meshes) { if (!m.visible) continue; n++; '
          "const solid = m.material === m.userData.material; const want = ['standard', 'hybrid'].includes('{style}') ? solid : m.material.isShaderMaterial; "
          'if (!want) wrong++; } return {meshes: n, wrong}; })()')
TINTS = ('(() => { const w = window.wayfarer, h = w.holo(); let checked = 0, wrong = 0; for (const r of w.records) { if (r.res.state !== "HOLOGRAM") continue; '
         'const c = h.nodes[r.id] ?? "CTX"; const sid = Array.isArray(c) ? c[0] : c; const rgb = Array.isArray(c) ? c[1] : h.subsystems.find(s => s.id === sid).color; '
         'const want = w.srgb(rgb), got = r.meshes[0].material.uniforms.tint.value; checked++; '
         'if (Math.abs(want.r - got.r) + Math.abs(want.g - got.g) + Math.abs(want.b - got.b) > 1e-6 || sid !== r.sid) wrong++; } return {checked, wrong}; })()')
HYBRID_FOCUS = ('(() => { const w = window.wayfarer, r = w.selected(), f = w.state.focus; if (!r) return {selected: false, ok: false}; '
                'const ctx = w.records.filter(x => x !== r && x.res.state !== "HIDDEN"); '
                'return {selected: r.id, focus: f, ok: !!f && f.kind === "node" && f.id === r.id && r.res.state === "SOLID" '
                '&& r.meshes.every(m => m.material === m.userData.material) && ctx.every(x => x.res.state === "GHOST")}; })()')
KEEPS_OVERRIDES = ('(async () => { const w = window.wayfarer, other = [...w.groups.keys()].find(a => a !== w.selected().assembly); '
                   'await w.update(s => { s.overrides.set("a:" + other, "HOLOGRAM"); }); '
                   'for (const r of [w.records[10], w.records[200], w.records[1000]]) w.select(r.node || r.id); '
                   'await new Promise(res => setTimeout(res, 300)); '
                   'const ok = w.state.overrides.get("a:" + other) === "HOLOGRAM" && w.records.filter(r => r.assembly === other).every(r => r.res.state === "HOLOGRAM"); '
                   'await w.update(s => { s.overrides.delete("a:" + other); }); return {assembly: other, ok}; })()')
HIDDEN_PICK = ('(async () => { const w = window.wayfarer; await w.update(s => { s.focus = null; }); '
               'const r = w.renderer.domElement.getBoundingClientRect(), spots = []; '
               'for (let i = 2; i < 9; i++) for (let j = 2; j < 9; j++) spots.push([r.left + r.width * i / 10, r.top + r.height * j / 10]); '
               'const spot = spots.find(p => w.pickAt(...p)); if (!spot) return {ok: false}; const before = w.pickAt(...spot); '
               'await w.update(s => { s.overrides.set("a:" + before.assembly, "HIDDEN"); }); const after = w.pickAt(...spot); '
               'await w.update(s => { s.overrides.delete("a:" + before.assembly); }); '
               'return {hidden_assembly: before.assembly, picked_after: after && after.id, ok: !after || after.assembly !== before.assembly}; })()')
# the propulsion assembly the vehicle links: the Vertex cluster or the historical Fiji drive (propulsion_representation)
GHOST_PICK = ('(async () => { const w = window.wayfarer, T = w.THREE; '
              'const prop = [...w.groups.keys()].find(k => k.startsWith("Assembly_PROPULSION")); '
              'await w.update(s => { s.focus = {kind: "assembly", id: prop}; }); w.frameSelection(); '
              'const subject = w.records.filter(r => r.assembly === prop); const box = new T.Box3(); '
              'for (const r of subject) for (const m of r.meshes) box.expandByObject(m); '
              'const R = w.renderer.domElement.getBoundingClientRect(); const sx = [], sy = []; for (let i = 0; i < 8; i++) { const v = new T.Vector3(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, '
              'i & 4 ? box.max.z : box.min.z).project(w.camera); sx.push(R.left + (v.x + 1) / 2 * R.width); sy.push(R.top + (1 - v.y) / 2 * R.height); } '
              'const rc = new T.Raycaster(); let tested = 0, bad = 0; '
              'for (let i = 1; i < 14; i++) for (let j = 1; j < 14; j++) { '
              'const x = Math.min(...sx) + (Math.max(...sx) - Math.min(...sx)) * i / 14, y = Math.min(...sy) + (Math.max(...sy) - Math.min(...sy)) * j / 14; '
              'rc.setFromCamera(new T.Vector2((x - R.left) / R.width * 2 - 1, -((y - R.top) / R.height) * 2 + 1), w.camera); '
              'const hits = rc.intersectObject(w.model, true).filter(h => h.object.isMesh && h.object.visible); const rec = h => w.recordOf(h.object); '
              'if (!hits.length || rec(hits[0])?.res.state !== "GHOST" || !hits.some(h => rec(h)?.res.state !== "GHOST")) continue; '
              'tested++; const p = w.pickAt(x, y); if (!p || p.res.state === "GHOST") bad++; } '
              'await w.update(s => { s.focus = null; }); w.frame("threequarter"); '
              'return {points_with_ghost_in_front: tested, wrong: bad, ok: tested > 0 && bad === 0}; })()')
CAMERA = ('(() => { const w = window.wayfarer, c = w.camera, t = w.controls.target; '
          'return {p: c.position.toArray(), t: t.toArray(), d: c.position.distanceTo(t)}; })()')
# The whole ship's bounding box corners in normalized device coordinates: framed when all are on screen and one axis is mostly filled.
FRAMING = ('(() => { const w = window.wayfarer, b = w.box, v = new w.camera.position.constructor(); let x = 0, y = 0;'
           'for (let i = 0; i < 8; i++) { v.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z)'
           '.project(w.camera); x = Math.max(x, Math.abs(v.x)); y = Math.max(y, Math.abs(v.y)); } return [x, y]; })()')


def moved(a, b, key):
    return math.dist(a[key], b[key]) if key in 'pt' else abs(a[key] - b[key])


def rss(pid, kind=None):
    """Summed resident memory (MB) of a process and all its descendants, from /proc (Linux); kind='renderer' counts only the page
    renderers (not the browser, GPU or utility processes)."""
    children = {}
    for stat in Path('/proc').glob('[0-9]*/stat'):
        try:
            fields = stat.read_text().rsplit(')', 1)[1].split()
            children.setdefault(int(fields[1]), []).append(int(stat.parent.name))
        except (OSError, IndexError, ValueError):
            pass
    total, todo = 0, [pid]
    while todo:
        p = todo.pop()
        todo += children.get(p, [])
        try:
            if kind and f'--type={kind}'.encode() not in Path(f'/proc/{p}/cmdline').read_bytes():
                continue
            total += next(int(l.split()[1]) for l in Path(f'/proc/{p}/status').read_text().splitlines() if l.startswith('VmRSS:'))
        except (OSError, StopIteration):
            pass
    return round(total / 1024)


def unserved(requests):
    """(url, status, failure) of the requests that got no good answer. A page left while its request is still waiting (the launcher's
    prefetch, #184) never reports one: that request counts as served only when a later one for the same URL was."""
    served = lambda status, failure: status is not None and status < 400 and not failure
    return [(url, status, failure) for i, (url, status, _, failure) in enumerate(requests) if not served(status, failure)
            and not (status is None and not failure and any(u == url and served(s, f) for u, s, _, f in requests[i + 1:]))]


class Traffic:
    """Requests, transfer sizes, console lines and crashes from the DevTools events, collected per phase."""

    def __init__(self, chrome):
        self.chrome, self.urls, self.status, self.bytes, self.failed = chrome, {}, {}, {}, {}
        self.console, self.crashed = [], False

    def drain(self):
        while not self.chrome.events.empty():
            event = self.chrome.events.get()
            params, method = event.get('params', {}), event['method']
            rid = params.get('requestId')
            if method == 'Network.requestWillBeSent':
                self.urls[rid] = params['request']['url']
            elif method == 'Network.responseReceived':
                self.status[rid] = params['response']['status']
            elif method == 'Network.loadingFinished':
                self.bytes[rid] = params.get('encodedDataLength', 0)
            elif method == 'Network.loadingFailed':
                self.failed[rid] = params.get('errorText', '')
            elif method == 'Runtime.exceptionThrown':
                self.console.append(('exception', params['exceptionDetails'].get('exception', {}).get('description', 'exception')))
            elif method == 'Runtime.consoleAPICalled':
                self.console.append((params['type'], ' '.join(str(a.get('value', a.get('description', ''))) for a in params['args'])))
            elif method in ('Inspector.targetCrashed', 'Target.targetCrashed'):
                self.crashed = True

    def mark(self):
        self.drain()
        return len(self.urls), len(self.console)

    def since(self, mark):
        """(url, status, encoded bytes, failure) of the requests and the console lines after a mark."""
        self.drain()
        ids = list(self.urls)[mark[0]:]
        return ([(self.urls[i], self.status.get(i), self.bytes.get(i, 0), self.failed.get(i)) for i in ids], self.console[mark[1]:])

    def answered_since(self, mark, timeout=20):
        end = time.monotonic() + timeout
        while any(status is None and failure is None for _, status, failure in unserved(self.since(mark)[0])) and time.monotonic() < end:
            time.sleep(0.2)
        return self.since(mark)

    def wait_console(self, prefix, mark, timeout):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            for kind, text in self.since(mark)[1]:
                if text.startswith(prefix):
                    return text
            if self.crashed:
                return None
            time.sleep(0.5)
        return None


def chrome_changed_its_verifier(requests):
    """Chrome swaps its certificate verifier soon after it starts and then loads the page a second time, which counts every byte twice."""
    return any(failure == 'net::ERR_CERT_VERIFIER_CHANGED' for *_, failure in requests)


# The walk check in the Web build takes about 1,470 s in headless Chromium with drawing off (docs/MODEL.md EXC-001), so the
# equivalence part waits longer than the other play sessions.
EQUIVALENCE_SECONDS = 2700
# Vertex Engine 1.1 part inspection (owner brief 2026-11-14), in the page: the drawer loads the records lazily; every engine's render
# objects are found at the manifest placements; a pick on a part's own surface names that part on that engine; a hidden render object takes
# no pick; filter, search, keyboard and the bookmark work; the highlight never takes a pick. Returns a dict; 'ok' sums it up.
INSPECT = r'''(async () => {
  const w = window.wayfarer, T = w.THREE, out = {};
  const lazy = () => performance.getEntriesByType('resource').filter(e => e.name.includes('/model/engine') || e.name.endsWith('/inspect.js')).length;
  const before = lazy();
  await w.openEngine();
  const ins = w.inspect();
  if (!ins || !ins.data()) return { ok: false, reason: 'no inspector or records (build has no engine_file?)' };
  const data = ins.data();
  out.lazy = before === 0 && lazy() === 3;
  const al = ins.alignment();
  out.render_objects = al.length; out.max_offset_m = Math.max(...al.map(a => a.metres));
  out.engines = [...new Set(al.map(a => a.engine))].sort();
  const objects = new Set(data.parts.map(p => p.render_object)).size;
  out.mapped = al.length === 4 * objects && out.engines.length === 4 && out.max_offset_m < 0.05;
  // a pick on each engine: frame the shield burn face (it faces aft) and scan its projected box for a pick that names it on that engine
  // a pick on each engine: frame a plasma-facing part (it faces aft) and scan its projected box for a pick that names it on that engine;
  // the Vertex shield burn face first; the Fiji lattice stands aft of its shield face, so there its aft end plug
  const CANDS = data.parts.map(p => p.name).filter(n => /_Shield_(Burn|Plasma)_Face$|_Lattice_End_Plug$/.test(n))
    .sort((a, b) => /Shield_(Burn|Plasma)_Face/.test(b) - /Shield_(Burn|Plasma)_Face/.test(a));
  const COIL = (data.parts.find(p => /_(C1|S1)_Winding$/.test(p.name)) || {}).name;
  const scan = (engine, target) => {
    ins.selectPart(engine, target, { frame: true });
    const box = new T.Box3().setFromObject(w.inspect().overlay().children[0]);
    const pts = [];
    for (let i = 0; i < 8; i++) pts.push(new T.Vector3(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).project(w.camera));
    const x0 = Math.max(-0.95, Math.min(...pts.map(q => q.x))), x1 = Math.min(0.95, Math.max(...pts.map(q => q.x)));
    const y0 = Math.max(-0.95, Math.min(...pts.map(q => q.y))), y1 = Math.min(0.95, Math.max(...pts.map(q => q.y)));
    ins.selectPart(engine, null);
    let found = null, tried = 0;
    for (let gy = 1; gy < 8 && !found; gy++) for (let gx = 1; gx < 8 && !found; gx++) {
      const sx = x0 + (x1 - x0) * gx / 8, sy = y0 + (y1 - y0) * gy / 8;
      const R = w.renderer.domElement.getBoundingClientRect();
      const x = R.left + (sx + 1) / 2 * R.width, y = R.top + (1 - sy) / 2 * R.height;
      const hit = w.pickPart(x, y); tried++;
      if (hit && hit.engine === engine && hit.name === target) found = { engine: hit.engine, part: hit.name, x: Math.round(x), y: Math.round(y) };
    }
    return found || { tried };
  };
  const TARGET = CANDS.find(n => scan(data.engines[0].name, n).part === n) || CANDS[0];
  out.pick_target = TARGET;
  const picks = {};
  for (const e of data.engines) picks[e.name] = scan(e.name, TARGET);
  out.picks = picks;
  out.picked_right = Object.entries(picks).every(([e, h]) => h.engine === e && h.part === TARGET);
  // hiding that engine's render object: the same pixel no longer names the hidden part
  const p2 = picks.N2;
  if (p2.engine) {
    const id = ins.renderOf('N2', data.parts.find(p => p.name === TARGET).render_object);
    await w.update(s => { s.overrides.set('n:' + id, 'HIDDEN'); });
    const hit = w.pickPart(p2.x, p2.y);
    out.hidden_pick = hit ? { engine: hit.engine, part: hit.name } : null;
    out.hidden_ok = !hit || !(hit.engine === 'N2' && hit.part === TARGET);
    await w.update(s => { s.overrides.delete('n:' + id); });
  }
  // the highlight takes no pick: the overlay meshes have no raycast
  ins.selectPart('N2', COIL);
  const rc = new T.Raycaster(); rc.setFromCamera(new T.Vector2(0, 0), w.camera);
  out.overlay_pickless = rc.intersectObject(ins.overlay(), true).length === 0;
  // filter and search
  const panel = document.getElementById('engine');
  panel.querySelector('[data-cat="MAGNETIC_COILS"]').click();
  const nCoils = data.parts.filter(p => p.category === 'MAGNETIC_COILS').length;
  out.filter_ok = panel.querySelectorAll('.part-list button').length === nCoils;
  panel.querySelector('[data-cat=""]').click();
  const search = panel.querySelector('input[type=search]');
  search.value = 'lithium'; search.dispatchEvent(new Event('input'));
  const found = [...panel.querySelectorAll('.part-list button')];
  out.search_hits = found.length;
  out.search_ok = found.length > 0 && found.length < data.parts.length;
  // keyboard: arrows walk the list, Enter (a button click) selects and frames
  found[0].focus();
  found[0].dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowDown', bubbles: true }));
  out.keyboard_ok = document.activeElement === found[1];
  document.activeElement.click();
  out.selected = ins.state();
  search.value = ''; search.dispatchEvent(new Event('input'));
  out.hash = location.hash;
  out.hash_ok = location.hash.includes(`part=N2.${out.selected.part}`);
  out.details = panel.querySelector('.part-details').innerText.slice(0, 1200);
  out.no_empty_rows = !/null|undefined/.test(panel.innerText);
  out.details_ok = out.no_empty_rows && /Material/.test(out.details) && /Evidence/.test(out.details) && /Research|Interfaces/.test(out.details);
  // Engine 1.2 engineering fields and overlay: the details name the sizing status and the manifest's utilisation, the overlay colours one
  // engine's parts by status (no picks), a legend status filters the overlay and the list, and the bookmark carries it.
  const E = data.engineering, member = data.parts.find(p => p.name === 'VTX_Cage_Longeron_1' && p.eng && p.eng[2] != null) || data.parts.find(p => p.eng && p.eng[2] != null)
    || data.parts.find(p => p.name === 'VTX_Cage_Longeron_1');   // the Fiji engine carries sizing statuses without Vertex utilisations
  ins.selectPart('N2', member.name);
  const det = panel.querySelector('.part-details').innerText;
  out.eng_details_ok = det.includes(E.statuses.find(s => s.id === member.eng[0]).label) && (member.eng[2] == null || det.includes(member.eng[2].toFixed(2))) && det.includes(E.notes[member.eng[1]].slice(0, 30));
  panel.querySelector('[data-act="eng-overlay"]').click();
  const ov = ins.engineering();
  const covered = o => o ? o.children.reduce((a, c) => a + c.userData.parts.length, 0) : 0;
  out.eng_overlay_parts = covered(ov); out.eng_overlay_meshes = ov ? ov.children.length : 0;
  const rc2 = new T.Raycaster(); rc2.setFromCamera(new T.Vector2(0, 0), w.camera);
  out.eng_overlay_ok = out.eng_overlay_parts === data.parts.length && out.eng_overlay_meshes <= E.statuses.length && ov.parent && ov.parent.name === 'inspect_N2'
                       && rc2.intersectObject(ov, true).length === 0;
  const ST = data.parts.some(p => p.eng[0] === 'BLOCKED') ? 'BLOCKED' : data.parts[0].eng[0];
  const blocked = data.parts.filter(p => p.eng[0] === ST).length;
  panel.querySelector(`.status-legend [data-status="${ST}"]`).click();
  out.eng_filter = { overlay: covered(ins.engineering()), list: panel.querySelectorAll('.part-list button').length, blocked };
  out.eng_filter_ok = blocked > 0 && out.eng_filter.overlay === blocked && out.eng_filter.list === blocked;
  out.eng_hash_ok = location.hash.includes(`ov=eng.${ST}`);
  panel.querySelector('[data-act="eng-overlay"]').click();
  out.eng_off_ok = ins.engineering() === null;
  ins.setEngineeringMode(false, '');
  // Engine 1.3 magnet: a coil's details carry the manifest's numbers; the field overlay file is fetched only when switched on, drawn as one
  // line object on the selected engine, takes no pick, and the bookmark carries it.
  const M = data.magnet;
  if (M) {
    ins.selectPart('N2', COIL);
    const c1 = M.configs[M.active].coils.C1;
    out.coil_details_ok = panel.querySelector('.part-details').innerText.includes(`${c1[0].toFixed(2)} MA-turns`);
    const fields = () => performance.getEntriesByType('resource').filter(e => e.name.includes('/model/field-')).length;
    const f0 = fields();
    await ins.setField(M.compare);
    const fo = ins.field(), rc3 = new T.Raycaster(); rc3.setFromCamera(new T.Vector2(0, 0), w.camera);
    out.field = { lazy: f0 === 0 && fields() === 1, lines: fo ? fo.userData.lines : 0, parent: fo?.parent?.name };
    out.field_ok = out.field.lazy && !!fo && out.field.parent === 'inspect_N2' && out.field.lines > 0 && rc3.intersectObject(fo, true).length === 0
                   && location.hash.includes(`fl=${M.compare}`);
    await ins.setField('');
    out.field_ok = out.field_ok && ins.field() === null;
  }
  ins.selectPart('N2', out.selected.part);
  out.ok = (!M || out.coil_details_ok && out.field_ok) && out.lazy && out.mapped && out.picked_right && out.hidden_ok !== false && out.overlay_pickless && out.filter_ok && out.search_ok
           && out.keyboard_ok && out.hash_ok && out.details_ok && out.eng_details_ok && out.eng_overlay_ok && out.eng_filter_ok && out.eng_hash_ok
           && out.eng_off_ok;
  return out;
})()'''
# Per-engine drive control (owner brief 2026-11-14 section 8): one engine alone, the deterministic sequential start, one engine's shutdown,
# the hot-hardware display temperature ramp and the drive part of the bookmark. The frame clock is held so the timeline runs on driveTick only.
DRIVE = r'''(async () => {
  const w = window.wayfarer, out = {};
  if (!w.inspect || !w.drive().engines.N1) return { ok: false, reason: 'no drive' };
  w.frozenDrive = true;
  w.chooseEngines(['N1', 'N2', 'N3', 'N4']); w.setDrive('OFF'); w.settleDrive();
  w.chooseEngines(['N2']); w.setDrive('SUSTAINED');
  const d0 = w.drive();
  out.single = d0.engines;
  out.single_ok = d0.engines.N2 === 'SUSTAINED' && ['N1', 'N3', 'N4'].every(e => d0.engines[e] === 'OFF');
  const hot0 = d0.hot['N2_FX_HOT_L2'] ?? 0; w.driveTick(4); const hot4 = w.drive().hot['N2_FX_HOT_L2'];
  w.driveTick(60); const hot64 = w.drive().hot['N2_FX_HOT_L2'];
  out.ramp = [hot0, hot4, hot64];
  out.ramp_ok = hot0 < 0.01 && hot4 > 0.5 && hot4 < 0.75 && hot64 > 0.99 && (w.drive().hot['N1_FX_HOT_L2'] ?? 0) === 0;
  out.hash_single = location.hash.match(/drive=[^&]*/)?.[0];
  out.hash_ok = out.hash_single === 'drive=N1.OFF,N2.SUSTAINED,N3.OFF,N4.OFF';
  const run = () => { const log = []; w.sequence('start'); for (let k = 0; k <= 30; k++) { if (k) w.driveTick(0.5); log.push(Object.values(w.drive().engines).join(' ')); } return log; };
  const a = run(); w.chooseEngines(['N1', 'N2', 'N3', 'N4']); w.setDrive('OFF'); w.settleDrive(); const b = run();
  out.sequence = [a[0], a[4], a[6], a[12], a[30]];
  out.sequence_ok = JSON.stringify(a) === JSON.stringify(b) && a[30] === 'SUSTAINED SUSTAINED SUSTAINED SUSTAINED'
                    && a[0].startsWith('PRE_IGNITION OFF') && a[6] === 'SUSTAINED PRE_IGNITION OFF OFF';
  w.chooseEngines(['N3']); w.setDrive('SHUTDOWN');
  const s = w.drive().engines;
  out.shutdown_ok = s.N3 === 'SHUTDOWN' && s.N1 === 'SUSTAINED' && s.N4 === 'SUSTAINED';
  // one engine state: the fuel panel follows the engines, and a fuel state sets the engines
  await w.openFuel(); w.frozenFuel = true;
  const fuelNow = () => w.fuel().state().state;
  out.fuel_with_engines_running = fuelNow();
  w.fuel().setState('IGNITION');
  out.engines_from_fuel = Object.values(w.drive().engines);
  w.setDrive('OFF');
  out.fuel_with_engines_off = fuelNow();
  out.fuel_ok = out.fuel_with_engines_running === 'ACTIVE' && out.engines_from_fuel.every(e => e === 'IGNITION_PULSE') && out.fuel_with_engines_off === 'STANDBY';
  w.frozenFuel = false;
  w.chooseEngines(['N1', 'N2', 'N3', 'N4']); w.setDrive('OFF'); w.settleDrive();
  w.frozenDrive = false;
  out.ok = out.single_ok && out.ramp_ok && out.hash_ok && out.sequence_ok && out.shutdown_ok && out.fuel_ok;
  return out;
})()'''
HEAVY = ('.glb', '.wasm', '.pck', '/vendor/', 'engine-', 'walk-', 'viewer.js', 'draco')
# Frames per second of the page's own animation frames (Godot's main loop runs on them too) over a few seconds.
RAF_FPS = ('new Promise(r => { const t0 = performance.now(); let n = 0; const ts = []; let last = t0; '
           'const f = now => { n++; ts.push(now - last); last = now; if (now - t0 < {ms}) requestAnimationFrame(f); else { ts.sort((a, b) => a - b); '
           'r({fps: +(1000 * n / (now - t0)).toFixed(1), p95_ms: +ts[Math.floor(ts.length * 0.95)].toFixed(1), frames: n}); } }; '
           'requestAnimationFrame(f); })')


# EVA Operations check in the browser: with drawing off the Web build still steps once per animation frame, so --fixed-fps 60 runs
# at most in real time (the walk: 97,770 frames in 1,633 s). The budget follows the native reference's simulated time (1,102 s)
# with half again for a slower runner, and never less than the old 1,200 s.
EVA_SECONDS_MIN = 1200
# The engine quits right after printing its result line; its exit errors (leaked RIDs, ...) follow within a moment. Waiting for
# them before reading the console makes those errors count every time, instead of only when they happen to arrive first.
TEARDOWN_SECONDS = 5
EVA_SLACK = 1.5


class FramePump:
    """Animation frames on demand (Chrome headless shell, --enable-begin-frame-control): each HeadlessExperimental.beginFrame runs
    one frame, 1/60 s of frame time, as soon as the last one is done, instead of at the 60 Hz display cadence. With --fixed-fps 60 the
    engine steps exactly one 1/60 s frame per animation frame either way, so the walk and EVA checks see the same frames, only sooner."""

    def __init__(self, page):
        self.page, self.frames, self.stop = page, 0, threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        tick = 0.0
        while not self.stop.is_set():
            tick += 1000 / 60
            try:
                self.page.send('HeadlessExperimental.beginFrame', {'frameTimeTicks': tick, 'interval': 1000 / 60, 'noDisplayUpdates': True},
                               timeout=120)
                self.frames += 1
            except (RuntimeError, TimeoutError):   # mid-navigation, or the browser is closing
                time.sleep(0.05)

    def close(self):
        self.stop.set()
        self.thread.join(timeout=10)


def run_equivalence(url, play_release, binary, sandbox, out, play_seconds, record_check, metrics, frame_shell=None, legs=None):
    """The walk's own check (excursion check.gd: both rings round and back to the station by the player's actions) in the Web build
    against the native build of the same package (web_play.build), at a fixed 60 fps with drawing off (--disable-render-loop: logic,
    physics and input step exactly as when drawn; the main part covers rendering). Runs in its own browser, alongside the main walk.
    frame_shell: a Chrome headless shell binary; the part then runs there with frames on demand (FramePump), not in real time.
    legs: the paired checks to run (EQUIVALENCE_LEGS, all by default)."""
    legs = legs or EQUIVALENCE_LEGS
    native = play_release.get('native_reference') or {}
    profile = tempfile.mkdtemp(prefix='wf-web-equivalence-')
    log = open(out / 'chrome-equivalence.log', 'w')
    chrome = Chrome(frame_shell or binary, profile, log, sandbox,
                    extra=('--enable-begin-frame-control', '--run-all-compositor-stages-before-draw') if frame_shell else ())
    pump = None
    try:
        page, traffic = Page(chrome, begin_frames=bool(frame_shell)), Traffic(chrome)
        pump = FramePump(page) if frame_shell else None
        if 'walk' in legs:
            page.send('Emulation.setDeviceMetricsOverride', {'width': 640, 'height': 400, 'deviceScaleFactor': 1, 'mobile': False})
            mark = traffic.mark()
            t0 = time.monotonic()
            query = '&'.join(f'arg={a}' for a in ('--disable-render-loop', '--fixed-fps', '60', '--', '--check-excursion', '--tour'))
            page.send('Page.navigate', {'url': url + play_release['page'] + '?' + query})
            line = traffic.wait_console('WF_GODOT_EXCURSION ', mark, max(play_seconds, EQUIVALENCE_SECONDS))
            time.sleep(TEARDOWN_SECONDS if line else 0)
            errors = [text for kind, text in traffic.since(mark)[1] if text.startswith('ERROR')]
            web = json.loads(line.split(' ', 1)[1]) if line else None
            seconds = round(time.monotonic() - t0, 1)
            notes = sorted((web or {}).get('notes', {}))
            same = bool(web) and web.get('result') == native.get('result') and notes == native.get('notes')
            record_check('play: the walk check passes in the browser as natively', same and web.get('result') == 'PASS' and not errors,
                         web={k: (web or {}).get(k) for k in ('result', 'fails', 'physics_frames')}, native={k: native.get(k) for k in ('result', 'fails', 'physics_frames')},
                         notes_differ=sorted(set(notes) ^ set(native.get('notes') or []))[:8], errors=errors[:3], seconds=seconds)
            metrics['equivalence'] = {'web': web and {k: web.get(k) for k in ('result', 'physics_frames', 'wall_s')},
                                      'native': {k: native.get(k) for k in ('result', 'physics_frames', 'seconds')}, 'seconds': seconds,
                                      'frames': 'on demand (headless shell)' if pump else 'real time'}
        if 'eva' in legs:
            # EVA-OPS-001: the EVA Operations check (movement, gas, docking, drone, rescue, scripted First Flight) in the same browser
            nat_eva = native.get('eva_ops') or {}
            mark = traffic.mark()
            t0 = time.monotonic()
            query = '&'.join(f'arg={a}' for a in ('--disable-render-loop', '--fixed-fps', '60', '--', '--eva', '--check-eva-ops'))
            page.send('Page.navigate', {'url': url + play_release['page'] + '?' + query})
            line = traffic.wait_console('WF_GODOT_EVA_OPS ', mark, max(EVA_SECONDS_MIN, EVA_SLACK * float(nat_eva.get('sim_s') or 0) + 120))
            time.sleep(TEARDOWN_SECONDS if line else 0)
            # Errors up to the result line fail the check; engine messages printed after a PASS line (shutdown diagnostics such as
            # 'Pages in use exist at exit in PagedAllocator') are reported but do not fail it (owner decision 2026-11-07).
            texts = [text for kind, text in traffic.since(mark)[1]]
            cut = texts.index(line) if line in texts else len(texts)
            errors = [t for t in texts[:cut] if t.startswith('ERROR')]
            eva = json.loads(line.split(' ', 1)[1]) if line else None
            passed = bool(eva) and eva.get('result') == 'PASS'
            exit_errors = [t for t in texts[cut + 1:] if t.startswith('ERROR')]
            if not passed:
                errors += exit_errors
                exit_errors = []
            record_check('play: the EVA Operations check passes in the browser as natively',
                         passed and nat_eva.get('result') == 'PASS' and len(eva.get('tests', {})) == nat_eva.get('checks')
                         and not errors, web={k: (eva or {}).get(k) for k in ('result', 'fail', 'sim_s', 'wall_s')}, native=nat_eva, errors=errors[:3],
                         exit_messages=exit_errors[:5], seconds=round(time.monotonic() - t0, 1))
            if exit_errors and os.environ.get('GITHUB_ACTIONS'):
                print(f'::warning title=web check::EVA Operations engine exit messages after PASS: {json.dumps(exit_errors[:5])}', flush=True)
        for name, flags, prefix, record, limit_s in (leg for leg in NATIVE_PAIRED_LEGS if leg[0] in legs):
            nat = native.get(record) or {}
            forget_the_ship_session(page, url)
            mark = traffic.mark()
            t0 = time.monotonic()
            query = '&'.join(f'arg={a}' for a in ('--disable-render-loop', '--fixed-fps', '60', '--', *flags))
            page.send('Page.navigate', {'url': url + play_release['page'] + '?' + query})
            line = traffic.wait_console(prefix, mark, limit_s)
            time.sleep(TEARDOWN_SECONDS if line else 0)
            texts = [text for kind, text in traffic.since(mark)[1]]
            errors = [t for t in texts[:texts.index(line) if line in texts else len(texts)] if t.startswith('ERROR')]
            web = json.loads(line.split(' ', 1)[1]) if line else {}
            notes, native_notes = sorted(web.get('notes') or {}), sorted(nat.get('notes') or {})
            record_check(f'play: the {name} check passes in the browser as natively',
                         web.get('result') == nat.get('result') == 'PASS' and notes == native_notes and not errors,
                         web={k: web.get(k) for k in ('result', 'fails')}, native={k: nat.get(k) for k in ('result', 'fails')},
                         notes_differ=sorted(set(notes) ^ set(native_notes))[:8], errors=errors[:3], seconds=round(time.monotonic() - t0, 1))
    except Exception as error:
        log.flush()
        record_check('play: equivalence browser session', False, error=repr(error),
                     chrome_log=(out / 'chrome-equivalence.log').read_text(errors='replace').splitlines()[-8:])
    finally:
        if pump:
            pump.close()          # before the browser goes: a frame in flight then still gets its reply
        chrome.close()
        shutil.rmtree(profile, ignore_errors=True)
        log.close()


# WF-6 and WF-7 (#90, #91; #94 F4): checks the native build runs on the same package, repeated in the browser with frames on demand.
def forget_the_ship_session(page, url):
    page.send('Page.navigate', {'url': url + 'release.json'})
    page.wait("location.pathname.endsWith('/release.json') && document.readyState === 'complete'", 60)
    page.js("sessionStorage.clear(); localStorage.removeItem('wayfarerSession')")


NATIVE_PAIRED_LEGS = (('worker route', ('--check-worker',), 'WF_GODOT_WORKER ', 'worker', 1200),
                      ('suit and drone inspection', ('--check-inspection',), 'WF_GODOT_INSPECTION ', 'inspection', 1500),
                      ('first shift', ('--check-first-shift', '--shift'), 'WF_GODOT_FIRST_SHIFT ', 'first_shift', 1500))
EQUIVALENCE_LEGS = ('walk', 'eva', *(leg[0] for leg in NATIVE_PAIRED_LEGS))
# CI runs the equivalence legs on two runners of about equal length: the walk with the worker route, the inspection and the first shift, and EVA Operations.
EQUIVALENCE_SHARDS = {'equivalence-walk': ('walk', *(leg[0] for leg in NATIVE_PAIRED_LEGS)), 'equivalence-eva': ('eva',)}


class JourneyStop(Exception):
    pass


def session_leg(page, state, until, button, pick_from_menu, tap_at, centre, scene, record_check, need, out, metrics):
    """WF-5 (#89): one ship session across perspectives on the phone. Outside (in the walk's menu) opens EVA Operations,
    Inside brings the walk back; the session clock keeps running through both, the place is an export ID of the same package, the
    ship scene is loaded once and reused, and Exit returns to the launcher under the WOS ship line. Behaviour only."""
    def sess():
        return page.js('window.wayfarerSession || null') or {}

    def wait_sess(pred, limit):
        end = time.monotonic() + limit
        while time.monotonic() < end:
            s_ = sess()
            if s_ and pred(s_):
                return s_
            time.sleep(0.5)
        return None

    s0 = wait_sess(lambda s_: s_.get('perspective') == 'interior' and s_.get('place', {}).get('node', '').startswith('WF_') and s_['place'].get('id'), 30)
    need('session: the walk reports the shared clock and its place as a component ID of the ship', s0, session=s0 or sess())
    t_switch = time.monotonic()
    need('session: Outside stands under Other places in the walk', pick_from_menu(['Other places'], ['Outside']), panel=[x[0] for x in state().get('panel', [])])
    s = until(lambda s: scene(s).get('scene') == 'eva_ops' and button(s, 'touch.menu'), 600)
    out_s = wait_sess(lambda s_: s_.get('perspective') == 'exterior' and s_.get('place', {}).get('node', '').startswith('WF_') and s_['place'].get('id'), 60)
    out_seconds = round(time.monotonic() - t_switch, 1)
    need('session: Outside opens EVA Operations in the same session', s and out_s, session=out_s or sess(), seconds=out_seconds)
    page.screenshot(out / 'touch_walk_4_outside.png')
    record_check('session: the clock runs on across the switch (no reset)', out_s['clock_s'] > s0['clock_s'],
                 clock=[s0['clock_s'], out_s['clock_s']])
    record_check('session: EVA names the part the walk was left from by its component ID',
                 out_s.get('arrived_from', {}).get('node', '').startswith('WF_') and out_s['arrived_from'].get('id') and out_s['arrived_from'].get('perspective') == 'interior',
                 arrived_from=out_s.get('arrived_from'))
    t_back = time.monotonic()
    need('session: Inside stands under Other places outside', pick_from_menu(['Other places'], ['Inside']), panel=[x[0] for x in state().get('panel', [])])
    s = until(lambda s: scene(s).get('scene') == 'excursion' and button(s, 'touch.menu'), 600)
    back = wait_sess(lambda s_: s_.get('perspective') == 'interior' and len(s_.get('switches', [])) >= 2, 60)
    back_seconds = round(time.monotonic() - t_back, 1)
    need('session: Inside brings the walk back in the same session', s and back, session=back or sess(), seconds=back_seconds)
    ship = [x for x in back.get('loads', []) if x.get('what') == 'ship']
    record_check('session: the ship scene is loaded once and reused by every perspective',
                 len([x for x in ship if not x['reused']]) == 1 and len([x for x in ship if x['reused']]) >= 2, loads=back.get('loads'))
    record_check('session: the clock is still the same session clock', back['clock_s'] > out_s['clock_s'],
                 clock=[s0['clock_s'], out_s['clock_s'], back['clock_s']])
    page.screenshot(out / 'touch_walk_5_inside.png')
    metrics['session'] = {'outside_s': out_seconds, 'inside_s': back_seconds, 'switches': back.get('switches'), 'loads': back.get('loads'),
                          'locate_ms': [s0.get('locate_ms'), out_s.get('locate_ms'), back.get('locate_ms')]}
    helm_leg(page, state, until, button, pick_from_menu, tap_at, centre, scene, record_check, need, out, metrics, sess, wait_sess)
    leave_by_exit(page, tap_at, record_check)


LAUNCHER_READY = "location.pathname.endsWith('/interior/') && document.readyState === 'complete' && !!document.querySelector('#wos-bar .wos-nav')"


def leave_by_exit(page, tap_at, record_check, timeout=60):
    """Exit is a link: nothing may wait inside the walk's document after the finger lifts, or the navigation it starts destroys
    that wait mid-flight ('Inspected target navigated or closed', #132). The launcher is then awaited across the navigation."""
    tap_at(page.centre_of('#exit'), navigates=True)
    home = page.wait(LAUNCHER_READY, timeout)
    record_check('session: Exit returns to the launcher under the ship line, navigation intact', home, at=page.js('location.pathname'))


def lost_session(chrome, traffic, last_check):
    """Where a phone session that raised was lost, to tell an application failure (the walk crashed or left its page) from a
    browser or infrastructure one (the browser exited, DevTools stopped answering)."""
    browser_alive = chrome.process.poll() is None
    try:
        pages = [t['url'] for t in chrome.send('Target.getTargets', timeout=10)['targetInfos'] if t['type'] == 'page'] if browser_alive else []
    except (OSError, RuntimeError, TimeoutError) as error:
        pages = [f'unanswered: {error!r}']
    traffic.drain()
    return {'after': last_check, 'browser_alive': browser_alive, 'exit_code': chrome.process.poll(), 'renderer_crashed': traffic.crashed,
            'pages': pages}


def helm_leg(page, state, until, button, pick_from_menu, tap_at, centre, scene, record_check, need, out, metrics, sess, wait_sess):
    """WF-9 (#93): fly while exploring, on the phone. Helm (in the walk's menu) opens the helm; a course is set on the chart, the tow is
    left behind, and the time slider runs the mission clock thousands of times faster, as fast as an orbit can be watched; Inside leaves the controls for the walk while the ship flies on at 1x; Helm again comes back to the same flight,
    its mission time moved on by the time away. Behaviour and the helm's sustained frame rate (EMU+SW: relative only)."""
    need('helm: Helm stands under Other places in the walk', pick_from_menu(['Other places'], ['Helm']), panel=[x[0] for x in state().get('panel', [])])
    s = until(lambda s: scene(s).get('scene') == 'helm' and button(s, 'helm.onward'), 600)
    h0 = wait_sess(lambda s_: s_.get('perspective') == 'helm' and s_.get('flight', {}).get('phase'), 60)
    need('helm: the helm opens in the same session with the flight', s and h0, session=h0 or sess())
    record_check('helm: moored, only the way out and the other places are offered', not button(s, 'helm.warp_up') and not button(s, 'helm.throttle_up'), buttons=[x[0] for x in s.get('buttons', [])])
    tap_at(centre(button(state(), 'helm.onward')[2]))
    chart = until(lambda s: scene(s).get('chart') and scene(s).get('next'), 60)
    need('helm: the chart of destinations opens', chart)
    time.sleep(0.6)
    tap_at(centre(scene(state())['next']))
    need('helm: Set course calls the tugs, and one button leaves the yard', until(lambda s: button(s, 'helm.onward') and scene(s).get('pace'), 60), buttons=[x[0] for x in state().get('buttons', [])])
    tap_at(centre(button(state(), 'helm.onward')[2]))
    moored_s = h0['flight']['met_s']
    h0 = wait_sess(lambda s_: s_.get('flight', {}).get('met_s', 0) > moored_s + 3600, 60)
    need('helm: Leave the yard leaves the tow behind', h0, flight=sess().get('flight', {}))
    x, y, w, h = until(lambda s: scene(s).get('pace'), 60) and scene(state())['pace']
    tap_at((x + w * 0.66, y + h / 2))
    def ran_two_seconds_at_pace(flight):
        return any(entry[1] == 'warp' and entry[2] >= 1000 and flight['met_s'] > entry[0] + 2 * entry[2] for entry in flight.get('log', []))
    turn_at_30x_in_software_s = 200
    h1 = wait_sess(lambda s_: ran_two_seconds_at_pace(s_.get('flight', {})), 2 * turn_at_30x_in_software_s)
    record_check('helm: the time slider runs the mission clock thousands of times faster', h1, flight=(h1 or sess()).get('flight', {}))
    fps = []
    for _ in range(10):                                  # the helm's own frame counter over ~10 s at that pace
        time.sleep(1.0)
        fps.append((scene(state()) or {}).get('fps'))
    page.screenshot(out / 'touch_walk_6_helm.png')
    t_left = time.monotonic()
    left = sess().get('flight', {})
    pick_from_menu(['Other places'], ['Inside'])
    s = until(lambda s: scene(s).get('scene') == 'excursion' and button(s, 'touch.menu'), 600)
    w = wait_sess(lambda s_: s_.get('perspective') == 'interior' and s_.get('flight', {}).get('met_s', 0) > left.get('met_s', 0), 60)
    record_check('helm: the ship flies on while the visitor walks', s and w, flight=(w or sess()).get('flight', {}))
    time.sleep(3)
    need('helm: Helm stands there again', pick_from_menu(['Other places'], ['Helm']))
    s = until(lambda s: scene(s).get('scene') == 'helm' and button(s, 'touch.menu'), 600)
    back = wait_sess(lambda s_: s_.get('perspective') == 'helm', 60)
    away = time.monotonic() - t_left
    f0, f1 = (w or {}).get('flight', {}), (back or {}).get('flight', {})
    moved = (f1.get('met_s', 0) - f0.get('met_s', 0))
    record_check('helm: back at the helm, the same flight has moved on at 1x (no reset, no jump past the wall time)',
                 back and f0.get('warp') == 1 and f1.get('warp') == 1 and 0 < moved <= away + 2,
                 left=f0.get('met_s'), back=f1.get('met_s'), wall_s=round(away, 1), moved_s=moved)
    page.screenshot(out / 'touch_walk_7_helm_back.png')
    metrics['helm'] = {'fps_at_pace': fps, 'step_us': f1.get('step_us'), 'lag_ticks': f1.get('lag_ticks'), 'away_s': round(away, 1),
                       'moved_s': moved, 'class': 'EMU+SW'}
    pick_from_menu(['Other places'], ['Inside'])
    until(lambda s: scene(s).get('scene') == 'excursion' and button(s, 'touch.menu'), 600)


def run_touch_walk(url, play_release, binary, sandbox, out, record_check, metrics, timeout=150):
    """EXC-001 on an emulated phone (844 x 390 CSS px, DPR 3, landscape): the walk starts as the package's main scene, the
    touch welcome is tapped through, the 1-D stick carries the trainee down the boarding line to the shut outer hatch (the push-off
    into the coast across it is refused), Use opens it, a look drag turns the view, Map and View answer. Behaviour only."""
    profile = tempfile.mkdtemp(prefix='wf-web-touch-walk-')
    log = open(out / 'chrome-touch-walk.log', 'w')
    chrome = Chrome(binary, profile, log, sandbox)
    fingers, checked = {}, []
    t_start = time.monotonic()
    report_check = record_check

    def record_check(name, ok, **detail):
        checked.append(name)
        report_check(name, ok, **detail)
    traffic = Traffic(chrome)
    try:
        page = Page(chrome)
        chrome.send('Target.setDiscoverTargets', {'discover': True})

        def touch(kind, fid, at=None):
            if at is not None:
                fingers[fid] = at
            else:
                fingers.pop(fid, None)
            page.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': x, 'y': y, 'id': i} for i, (x, y) in fingers.items()]})

        def state():
            return page.js('window.wayfarerTouch || null') or {}

        def until(pred, limit=timeout):
            end = time.monotonic() + limit
            while time.monotonic() < end:
                s = state()
                try:
                    if s and pred(s):
                        return s
                except (KeyError, TypeError, IndexError):
                    pass
                time.sleep(0.5)
            return None

        def centre(r):
            return (r[0] + r[2] / 2, r[1] + r[3] / 2)

        def button(s, bid):
            return next((b for b in (s or {}).get('buttons', []) if b[0] == bid), None)

        def tap_at(at, fid=7, navigates=False):
            touch('touchStart', fid, at)
            page.frames(2)
            touch('touchEnd', fid)
            if not navigates:
                page.frames(2)

        def pick_from_menu(*way):
            """Whether a tap on Menu and one on each of these lines reached the scene; a line may have more than one name."""
            s = until(lambda s: button(s, 'touch.menu'), 30)
            if not s:
                return False
            tap_at(centre(button(s, 'touch.menu')[2]))
            for names in way:
                s = until(lambda s: any(item[0] in names and item[1][0] + item[1][1] > 0 for item in s['panel']), 30)
                if not s:
                    return False
                tap_at(centre(next(item[1] for item in s['panel'] if item[0] in names)))
            return True

        def need(name, ok, **detail):
            record_check(name, ok, **detail)
            if not ok:
                raise JourneyStop(name)

        def scene(s):
            return (s or {}).get('scene') or {}

        page.send('Emulation.setDeviceMetricsOverride', LANDSCAPE)
        page.send('Emulation.setTouchEmulationEnabled', {'enabled': True, 'maxTouchPoints': 5})
        page.send('Page.navigate', {'url': url + play_release['page'] + '?arg=--&arg=--touch-probe&arg=--excursion'})   # the boarding-line start
        s = until(lambda s: s['mode'] == 'welcome' and s['panel'] and scene(s).get('scene') == 'excursion', 300)
        need('touch walk: the walk starts on a phone with the touch welcome', s, seconds=round(time.monotonic() - t_start, 1))
        until(lambda s: any(t_ == 'Start' and r[0] + r[1] > 0 for t_, r in s['panel']), 30)
        for _ in range(3):
            r = next((r for t_, r in state().get('panel', []) if t_ == 'Start'), None)
            if r:
                time.sleep(1.0)
                tap_at(centre(r))
            s = until(lambda s: s['mode'] == '' and s['intro_done'], 30)
            if s:
                break
        need('touch walk: welcome completed by a tap', s)
        page.frames(2)
        page.screenshot(out / 'touch_walk_1_station.png')
        page.send('Emulation.setDeviceMetricsOverride', {**LANDSCAPE, 'deviceScaleFactor': FRAME_BOUND_PHONE_RATIO})
        ready = until(lambda s: s['move'] == '1d' and s['look'] and button(s, 'touch.menu'), 30)
        s = ready or state() or s
        record_check('touch walk: weightless line: 1-D stick, look and Menu', ready,
                     move=s.get('move'), look=s.get('look'), buttons=[b[0] for b in s.get('buttons', [])])
        s0 = scene(s).get('s', 0.0)
        touch('touchStart', 1, (110, 300))
        page.frames(2)
        touch('touchMove', 1, (110, 236))                   # stick up: along the line toward the view (down the tunnel)
        # the line pace is in game time: a software-rendered runner at 1 fps steps physics 8 ticks a frame, about 1/8 of real time.
        # Passing runners take 3.5 to 4.8 min for this leg (2026-12-04), so a 5 min bound failed a slow runner that arrived seconds late;
        # the bound is a stall guard, not a speed requirement
        s = until(lambda s: button(s, 'exc.use') and 'open outer hatch' in scene(s).get('use', ''), 600)
        touch('touchEnd', 1)
        need('touch walk: the stick carries the body down the boarding line to the shut outer hatch', s and scene(s)['s'] > s0 + 3.0,
             s=[s0, scene(s or state()).get('s')])
        page.screenshot(out / 'touch_walk_2_hatch.png')
        tap_at(centre(button(s, 'exc.use')[2]))
        s = until(lambda s: 'close outer hatch' in scene(s).get('use', ''), 30)
        record_check('touch walk: Use opens the outer hatch', s, use=scene(s).get('use') if s else None)
        yaw0 = scene(state()).get('yaw', 0.0)
        touch('touchStart', 2, (620, 200))
        for x in (650, 690, 730):
            touch('touchMove', 2, (x, 200))
            page.frames(1)
        touch('touchEnd', 2)
        s = until(lambda s: abs(scene(s).get('yaw', yaw0) - yaw0) > 0.05, 20)
        record_check('touch walk: a look drag turns the view', s, yaw=[yaw0, scene(s).get('yaw') if s else None])
        s = state()
        pick_from_menu(['Map'])
        if s := until(lambda s: button(s, 'touch.close'), 30):
            tap_at(centre(button(s, 'touch.close')[2]))
        for _ in range(2):
            pick_from_menu(['Settings'], ['From your eyes', 'From behind'])
            until(lambda s: not s['mode'], 30)
        s = until(lambda s: s['triggered'][-3:] == ['exc.map', 'exc.view', 'exc.view'] and not button(s, 'touch.close'), 20)
        record_check('touch walk: the map and the view in the menu answer by touch', s, triggered=(s or state()).get('triggered', [])[-3:])
        page.screenshot(out / 'touch_walk_3_after.png')
        session_leg(page, state, until, button, pick_from_menu, tap_at, centre, scene, record_check, need, out, metrics)
        errors = [t_ for k, t_ in traffic.since((0, 0))[1] if k in ('error', 'exception') and not t_.startswith('   at:')]
        record_check('touch walk: no engine or script errors', not errors and not traffic.crashed, errors=errors[:5])
        metrics['touch_walk'] = {'seconds': round(time.monotonic() - t_start, 1)}
    except JourneyStop as stop:
        try:
            page.screenshot(out / 'touch_walk_stopped.png')
            print(f'touch walk stopped at: {stop}; state {json.dumps(state())[:600]}', flush=True)
        except (RuntimeError, TimeoutError):
            print(f'touch walk stopped at: {stop}', flush=True)
    except Exception as error:
        log.flush()
        report_check('touch walk: phone session', False, error=repr(error), **lost_session(chrome, traffic, checked[-1] if checked else None),
                     chrome_log=(out / 'chrome-touch-walk.log').read_text(errors='replace').splitlines()[-8:])
    finally:
        chrome.close()
        shutil.rmtree(profile, ignore_errors=True)
        log.close()


# SYS-001 / DS-1 (opt-in part "training", not in the CI parts): the systems proof (#interior-systems) and the Deadship scrubber
# tutorial (#interior-deadship) run their own checks in the browser with --await-player. The check walks the trainee as before, but
# at every player action it stops and asks (WF_AWAIT); this driver answers with the player's own input: the key the page publishes
# for that action (window.wayfarerControls.keys) on a desktop, the on-screen button (window.wayfarerTouch) on an emulated phone.
# The scene's own input handling then performs the action; a still asked for (WF_SHOT) is a DevTools screenshot of the page. The engine
# runs with --disable-render-loop (software WebGL draws the ship at about 1 frame/s) and draws only for each still.
TRAINING = (('systems', '#interior-systems', ('--systems', '--check-systems'), 'WF_GODOT_SYSTEMS '),
            ('deadship', '#interior-deadship', ('--deadship', '--check-deadship'), 'WF_GODOT_DEADSHIP '),
            ('airflow', '#interior-airflow', ('--airflow', '--check-airflow'), 'WF_GODOT_AIRFLOW '),
            ('shared-air', '#interior-shared-air', ('--shared-air', '--check-shared-air'), 'WF_GODOT_SHARED_AIR '),
            # DS-2B's other strategies (the default above isolates sector 1 and ends with a replay)
            ('shared-air-purge', '#interior-shared-air', ('--shared-air', '--check-shared-air', '--strategy=purge'), 'WF_GODOT_SHARED_AIR '),
            ('shared-air-separate', '#interior-shared-air', ('--shared-air', '--check-shared-air', '--strategy=separate'), 'WF_GODOT_SHARED_AIR '),
            ('shared-air-separate-late', '#interior-shared-air', ('--shared-air', '--check-shared-air', '--strategy=separate_late'), 'WF_GODOT_SHARED_AIR '),
            ('shared-air-nocontain', '#interior-shared-air', ('--shared-air', '--check-shared-air', '--strategy=nocontain'), 'WF_GODOT_SHARED_AIR '),
            # Deadship Phases 2C and 3 on the ring services model (SYS-003): each default strategy ends with a replay
            ('borrowed-air', '#interior-borrowed-air', ('--borrowed-air', '--check-ship-ops'), 'WF_GODOT_SHIP_OPS '),
            ('borrowed-air-pump', '#interior-borrowed-air', ('--borrowed-air', '--check-ship-ops', '--strategy=borrow_fan_pump'), 'WF_GODOT_SHIP_OPS '),
            ('borrowed-air-relocate', '#interior-borrowed-air', ('--borrowed-air', '--check-ship-ops', '--strategy=relocate'), 'WF_GODOT_SHIP_OPS '),
            ('borrowed-air-cannibalize', '#interior-borrowed-air', ('--borrowed-air', '--check-ship-ops', '--strategy=cannibalize'), 'WF_GODOT_SHIP_OPS '),
            ('dark-bus', '#interior-dark-bus', ('--dark-bus', '--check-ship-ops'), 'WF_GODOT_SHIP_OPS '),
            ('dark-bus-dark-b', '#interior-dark-bus', ('--dark-bus', '--check-ship-ops', '--strategy=shed_dark_b'), 'WF_GODOT_SHIP_OPS '),
            ('dark-bus-economy', '#interior-dark-bus', ('--dark-bus', '--check-ship-ops', '--strategy=shed_economy'), 'WF_GODOT_SHIP_OPS '),
            ('dark-bus-keep-garden', '#interior-dark-bus', ('--dark-bus', '--check-ship-ops', '--strategy=keep_garden'), 'WF_GODOT_SHIP_OPS '),
            ('dark-bus-short', '#interior-dark-bus', ('--dark-bus', '--check-ship-ops', '--strategy=short_reserve'), 'WF_GODOT_SHIP_OPS '))
TRAINING_SECONDS = 2400


def cdp_key(label):
    """The DevTools key event of a published binding label's first keyboard entry ('E · X button' -> E), or None."""
    named = {'Space': ('Space', 32, ' '), 'Enter': ('Enter', 13, 'Enter'), 'Tab': ('Tab', 9, 'Tab'),
             'Up arrow': ('ArrowUp', 38, 'ArrowUp'), 'Down arrow': ('ArrowDown', 40, 'ArrowDown'),
             'Left arrow': ('ArrowLeft', 37, 'ArrowLeft'), 'Right arrow': ('ArrowRight', 39, 'ArrowRight')}
    for part in str(label or '').split(' · '):
        part = part.strip()
        if len(part) == 1 and part.isalnum():
            u = part.upper()
            return ('Key' + u if u.isalpha() else 'Digit' + u), ord(u), part.lower()
        if part in named:
            return named[part]
    return None


PORTRAIT = {'width': 390, 'height': 844, 'deviceScaleFactor': 3, 'mobile': True, 'screenOrientation': {'type': 'portraitPrimary', 'angle': 0}}
LANDSCAPE = {'width': 844, 'height': 390, 'deviceScaleFactor': 3, 'mobile': True, 'screenOrientation': {'type': 'landscapePrimary', 'angle': 90}}
DESKTOP = {'width': 1280, 'height': 800, 'deviceScaleFactor': 1, 'mobile': False}
# A software-rendered Godot frame costs in proportion to its pixels, and the real-time checks wait on frames. After its first view
# and screenshot at the device's own ratio, each Godot session draws at these ratios: CSS layout, input positions and real-time
# pacing stay (lab/studies/browser-ci-profile, #123).
FRAME_BOUND_DESKTOP_RATIO = 0.5
FRAME_BOUND_PHONE_RATIO = 1
ROTATE_AFTER = 3          # --rotate: the phone turns upright after this many answered actions


def run_training(url, play_release, binary, sandbox, out, record_check, metrics, touch=False, scripted=False, names=None, rotate=False,
                 desktop=(1280, 720)):
    """Each training's own check in the browser. touch: an emulated phone answering by its on-screen buttons; rotate: that phone starts
    in landscape and turns upright mid-run (the buttons then answer at their new places). scripted: no --await-player (the check itself
    calls the handlers: an in-browser engine run, not player input; the Phase 0 site has no other)."""
    how = 'scripted' if scripted else (('rotate' if rotate else 'touch') if touch else 'keys')
    if how == 'keys' and tuple(desktop) != (1280, 720):
        how = f'keys{desktop[0]}x{desktop[1]}'
    profile = tempfile.mkdtemp(prefix=f'wf-web-training-{how}-')
    log = open(out / f'chrome-training-{how}.log', 'w')
    chrome = Chrome(binary, profile, log, sandbox)
    shots_dir = out / 'training'
    shots_dir.mkdir(exist_ok=True)
    runs = metrics.setdefault('training', {})
    try:
        page, traffic = Page(chrome), Traffic(chrome)
        if touch:
            page.send('Emulation.setDeviceMetricsOverride', LANDSCAPE)
            page.send('Emulation.setTouchEmulationEnabled', {'enabled': True, 'maxTouchPoints': 5})
        else:
            page.send('Emulation.setDeviceMetricsOverride', {'width': desktop[0], 'height': desktop[1], 'deviceScaleFactor': 1, 'mobile': False})
        for name, hash_, flags, line_prefix in TRAINING:
            if names and name not in names:
                continue
            mark = traffic.mark()
            t0 = time.monotonic()
            args = ['--disable-render-loop', '--fixed-fps', '60', '--', *flags, *([] if scripted else ['--await-player']), *(['--touch-probe'] if touch else [])]
            if touch:
                page.send('Emulation.setDeviceMetricsOverride', LANDSCAPE)
            page.send('Page.navigate', {'url': url + play_release['page'] + '?' + '&'.join(f'arg={a}' for a in args) + hash_})
            answered, seen, shots, line = [], 0, [], None
            beat = time.monotonic() + 30
            end = time.monotonic() + TRAINING_SECONDS
            while time.monotonic() < end and not traffic.crashed:
                lines = [t for _, t in traffic.since(mark)[1]]
                for text in lines[seen:]:
                    if os.environ.get('WF_TRAINING_TRACE') or text.startswith(('WF_', 'ERROR', 'SCRIPT ERROR', 'Godot Engine', 'check:')):
                        print(f'  [{name} {how} {round(time.monotonic() - t0)} s] {text[:160]}', flush=True)
                    if text.startswith('WF_AWAIT '):
                        rec = json.loads(text.split(' ', 1)[1])
                        if touch:
                            b = None
                            for i in range(120):                 # the button showing the awaited label (the probe publishes every 0.25 s)
                                st = page.js('window.wayfarerTouch || null') or {}
                                b = next((b for b in st.get('buttons', []) + st.get('places', []) if b[0] == rec['action'] and (b[1] == rec.get('label') or i >= 8 and b[0] != 'place')), None)
                                if b:
                                    break
                                time.sleep(0.25)
                            if b:
                                at = (b[2][0] + b[2][2] / 2, b[2][1] + b[2][3] / 2)
                                page.touch('touchStart', [at])
                                time.sleep(0.15)
                                page.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
                            answered.append({**rec, 'input': 'tap ' + (b[1] if b else 'NO BUTTON')})
                            if rotate and len(answered) == ROTATE_AFTER:
                                time.sleep(1.0)                  # the action's own frame first, then the phone turns upright
                                page.send('Emulation.setDeviceMetricsOverride', PORTRAIT)
                                answered.append({'action': 'rotate', 'label': 'portrait', 'input': 'turned upright'})
                        else:
                            label = (page.js('window.wayfarerControls && window.wayfarerControls.keys') or {}).get(rec['action'])
                            k = cdp_key(label)
                            if k:
                                page.js("document.querySelector('canvas') && document.querySelector('canvas').focus()")
                                page.send('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': k[2], 'code': k[0], 'windowsVirtualKeyCode': k[1]})
                                time.sleep(0.15)
                                page.send('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': k[2], 'code': k[0], 'windowsVirtualKeyCode': k[1]})
                            answered.append({**rec, 'input': f'key {label}' if k else f'NO KEY for {label}'})
                    elif text.startswith('WF_SHOT '):
                        shot = text.split(' ', 1)[1].strip()
                        try:
                            page.screenshot(shots_dir / f'{name}_{how}_{shot}.png')
                            shots.append(shot)
                        finally:
                            page.js(f'window.wayfarerShotDone = {json.dumps(shot)}')
                    elif text.startswith(line_prefix):
                        line = text
                seen = len(lines)
                if line:
                    break
                if time.monotonic() > beat:              # a heartbeat: where the trainee is and how fast the page runs
                    beat = time.monotonic() + 60
                    try:
                        w = page.js('window.wayfarerWalk || null') or {}
                        fps = page.js(RAF_FPS.replace('{ms}', '2000'), timeout=30)
                        print(f'  [{name} {how} {round(time.monotonic() - t0)} s] at {[round(w.get(k, 0), 1) for k in "xyz"]} {fps}', flush=True)
                    except (RuntimeError, TimeoutError) as e:
                        print(f'  [{name} {how}] heartbeat: {e!r}'[:200], flush=True)
                time.sleep(0.25)
            time.sleep(TEARDOWN_SECONDS if line else 0)
            texts = [t for _, t in traffic.since(mark)[1]]
            cut = texts.index(line) if line in texts else len(texts)
            errors = [t for t in texts[:cut] if t.startswith(('ERROR', 'SCRIPT ERROR'))]
            res = json.loads(line.split(' ', 1)[1]) if line else {}
            seconds = round(time.monotonic() - t0, 1)
            real = scripted or (answered and all(not a['input'].startswith('NO ') for a in answered))
            what = {'scripted': 'its scripted check passes in the browser (engine run, no player input)',
                    'keys': "every action answered by the player's own key in the browser",
                    'touch': "every action answered by an on-screen button on an emulated phone",
                    'rotate': "every action answered by an on-screen button on an emulated phone turned upright mid-run"}.get(
                        how, f"every action answered by the player's own key in a {desktop[0]}x{desktop[1]} desktop viewport")
            record_check(f'training: {name}: {what}', res.get('result') == 'PASS' and real and not errors and not traffic.crashed,
                         result=res.get('result'), fails=res.get('fails', [])[:5], answered=answered, shots=shots, errors=errors[:3],
                         physics_frames=res.get('physics_frames'), seconds=seconds)
            runs[f'{name}_{how}'] = {'result': res.get('result'), 'answered': len(answered), 'shots': shots, 'seconds': seconds,
                                     'physics_frames': res.get('physics_frames')}
            (shots_dir / f'{name}_{how}.json').write_text(json.dumps({'result': res, 'answered': answered, 'errors': errors}, indent=1) + '\n')
    except Exception as error:
        log.flush()
        record_check(f'training: {how} browser session', False, error=repr(error),
                     chrome_log=(out / f'chrome-training-{how}.log').read_text(errors='replace').splitlines()[-8:])
    finally:
        chrome.close()
        shutil.rmtree(profile, ignore_errors=True)
        log.close()


PARTS = ('main', 'equivalence', 'walk')     # the main visitor walk, browser-vs-native, the touch walk
# CI splits the main walk across runners (software WebGL is CPU-bound): the viewer with the review pages, and the experiences with the
# phone viewer. A site check runs the review pages beside the shorter frame-on-demand equivalence session (EVA Operations) instead.
MAIN_SECTIONS = ('viewer', 'play', 'phone', 'pages')
MAIN_SHARDS = {'main-viewer': ('viewer', 'pages'), 'main-play': ('play', 'phone')}
SITE_SHARDS = MAIN_SHARDS | {'main-viewer': ('viewer',), 'equivalence-eva': ('pages',)}
# Once a key the player chose was not taken, the checks that depend on it wait this long instead of their full real-time limits.
FAILED_INPUT_WAIT_S = 5


MOST_FIRST_CONTROLS = 3           # issue 94: the View button counts as one


def open_full_lab(page, address):
    """A simulation page with every control on screen instead of its steps."""
    page.send('Page.navigate', {'url': address})
    page.wait("location.href.startsWith('%s') && !!window.__question" % address, 60)
    page.js('window.__question.setLab(true)')


def check_first_screens(page, record_check, url):
    """Every simulation page opens with one question, at most three controls above the fold and a full lab one press away, whose picture ends on the first screen."""
    seen = {}
    for slug in sorted(path.stem for path in (Path(__file__).resolve().parent.parent / 'web/engineering/questions').glob('*.js')):
        page.send('Page.navigate', {'url': f'{url}engineering/{slug}/'})
        page.wait(f"location.pathname.endsWith('/engineering/{slug}/') && !!window.__question", 60)
        seen[slug] = page.js("""(() => { const fold = Math.min(innerHeight, document.querySelector('.wos-nav, .wos-tabs')?.getBoundingClientRect().top || innerHeight);
          const shown = [...document.querySelectorAll('#wos-work :is(button, a, summary, input, select)')].filter(e => { const r = e.getBoundingClientRect();
            return r.width && r.height && r.bottom <= fold && e.checkVisibility({ visibilityProperty: true }); }).filter(e => !e.matches('.q-line, .q-numbers > summary'));
          const first = { question: document.querySelector('h1').textContent, controls: shown.length, overflow: document.documentElement.scrollWidth > innerWidth };
          document.getElementById('q-lab').click();
          const stage = document.querySelector('#q [data-q="picture"]'), picture = (stage.querySelector(':scope > canvas') ?? stage).getBoundingClientRect();
          return { ...first, pictureFits: picture.top >= 0 && picture.bottom <= fold, lab: document.getElementById('q').dataset.mode === 'lab' && !document.querySelector('.q-guide').offsetParent }; })()""")
    record_check('simulations: every page asks one question with at most three controls on the first screen, and the full lab opens with its whole picture on the screen', bool(seen) and all(
        v and v['question'].endswith('?') and v['controls'] <= MOST_FIRST_CONTROLS and v['lab'] and v['pictureFits'] and not v['overflow'] for v in seen.values()), pages=seen)


def check_fixture_in_service(page, out, record_check, url):
    """Ship 3D finds the fixture the Yard released, with its record, and names nothing it cannot match (#246)."""
    ready = '!!(window.wayfarer && window.wayfarer.fixture() && document.querySelector("#fixture .fixture-body").children.length > 1)'
    moment = "(() => { const v = window.buildSeq?.visit(); return v && {stop: v.stop, scenario: v.scenario, installed: v.installed}; })()"

    def state():
        return page.js("(() => { const f = window.wayfarer?.fixture()?.state(); return f && {...f, text: document.querySelector('.fixture-body').textContent, "
                       "overflow: document.documentElement.scrollWidth > innerWidth}; })()")

    def click(text):
        page.js(f"[...document.querySelectorAll('.fixture-body :is(button, a)')].find(b => b.textContent === '{text}').click()")

    def press(text):
        click(text)
        page.frames()
        time.sleep(1)

    def opened(address):
        page.send('Page.navigate', {'url': 'about:blank'})
        page.send('Page.navigate', {'url': url + 'viewer/' + address})
        page.wait(ready, 300)
        page.frames()
        return state()

    left_at = page.js(moment)
    page.js("document.querySelector('#vscan a[href*=fixture]').click()")
    page.wait(ready, 300)
    repaired = state()
    press('Close up')
    page.screenshot(out / 'phone_fixture_in_service.png')
    press('Single out its set')
    alone = state()['single']
    press('Single out its set')
    page.send('Page.reload')
    time.sleep(1)
    page.wait(ready, 300)
    reloaded = state()
    click('Back to the Yard')
    time.sleep(1)
    page.wait('!!(window.buildSeq && window.buildSeq.visit() && window.buildSeq.visit().live)', 300)
    back_at = page.js(moment)
    clean, free, missing = opened('#fixture=25&yard=pass'), opened('#fixture=25'), opened('#fixture=99&yard=repair')
    record_check('viewer: the fixture the Yard released is found in service with its record, survives a reload and leads back to the same moment', bool(left_at and repaired and reloaded)
                 and (repaired['number'], repaired['scenario'], repaired['marked']) == (25, left_at['scenario'], 2) and alone == 'set'
                 and (reloaded['number'], reloaded['scenario']) == (25, 'repair') and back_at == left_at and not repaired['overflow'],
                 repaired=repaired, alone=alone, reloaded=reloaded, left_at=left_at, back_at=back_at)
    record_check('viewer: a clean fixture shows its clean record, a free visit claims none and an unknown number names nothing', bool(clean and free and missing)
                 and (clean['scenario'], clean['marked']) == ('pass', 1) and (free['number'], free['scenario']) == (25, None) and 'without a Yard record' in free['text']
                 and (missing['problem'], missing['scenario'], missing['marked']) == ('missing', None, 0), clean=clean, free=free, missing=missing)


PART_ON_SCREEN = ('(() => { const w = window.wayfarer, b = new w.THREE.Box3(); for (const m of w.selected().meshes) b.expandByObject(m); '
                  'const r = w.renderer.domElement.getBoundingClientRect(), v = b.getCenter(new w.THREE.Vector3()).project(w.camera); '
                  'return [r.left + (v.x + 1) / 2 * r.width, r.top + (1 - v.y) / 2 * r.height]; })()')
LOOKING_PAST_THE_BOW = ('(() => { const w = window.wayfarer, t = w.controls.target.set(w.box.max.x, w.box.max.y, w.box.max.z); '
                        'w.camera.position.copy(t).add(new w.THREE.Vector3(-5, -5, -5)); w.controls.update(); })()')
QUARTER_TURN = "for (let i = 0; i < 15; i++) document.getElementById('view').dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', bubbles: true}))"


def choose_in_menu(page, menu, choice):
    if page.js(f"document.getElementById('{menu}-menu').hidden"):
        page.click(*page.centre_of(f'#{menu}-toggle'))
    page.click(*page.centre_of(choice))


def check_view_controls(page, home, record_check):
    """One turning point on the selected part, limits on both ends of the zoom, and a way back to the ship."""
    page.click(640, 400)
    page.at_rest()
    seen = []
    for _ in range(4):
        seen.append(page.js(PART_ON_SCREEN))
        page.js(QUARTER_TURN)
        page.at_rest()
    box = page.js("(() => { const r = document.getElementById('pick').getBoundingClientRect(); return [r.left, r.top]; })()")
    drift = max(math.dist(seen[0], p) for p in seen)
    record_check('viewer: the selected part keeps its place in the free area over a full turn', drift < 3 and all(x < box[0] or y < box[1] for x, y in seen),
                 on_screen=[[round(v) for v in p] for p in seen], drift_px=round(drift, 1))
    press_key(page, 'Escape', 27)
    page.at_rest()
    for _ in range(25):
        page.mouse('mouseWheel', 640, 400, deltaX=0, deltaY=600)
    page.frames()
    far = page.js(CAMERA)
    limit = page.js('window.wayfarer.controls.maxDistance')
    record_check('viewer: zooming out stops with the ship still in the picture', far['d'] <= limit * 1.001 and page.js('window.wayfarer.shipInView()')
                 and max(page.js(FRAMING)) > 0.1, distance_m=round(far['d']), limit_m=round(limit))
    press_key(page, 'Home', 36)
    page.at_rest()
    whole = page.js(CAMERA)
    record_check('viewer: Home shows the whole ship again', moved(home, whole, 'p') < 0.05 and moved(home, whole, 't') < 0.05)
    for _ in range(40):
        page.mouse('mouseWheel', 640, 400, deltaX=0, deltaY=-600)
    page.frames()
    near = page.js("(() => { const w = window.wayfarer, r = w.renderer.domElement.getBoundingClientRect(), c = new w.THREE.Raycaster(); "
                   "c.setFromCamera(new w.THREE.Vector2((640 - r.left) / r.width * 2 - 1, 1 - (400 - r.top) / r.height * 2), w.camera); "
                   "const hit = c.intersectObject(w.model, true).find(h => h.object.isMesh && h.object.visible); "
                   "return {surface_m: hit ? hit.distance : null, turning_point_inside: w.box.clone().expandByScalar(0.01).containsPoint(w.controls.target)}; })()")
    record_check('viewer: zooming in stops outside the surface under the pointer', near['surface_m'] is not None and 0.2 < near['surface_m'] < 30
                 and near['turning_point_inside'], **near)
    page.js(LOOKING_PAST_THE_BOW)
    shown = page.wait("!document.getElementById('back-to-ship').hidden", 60)
    if shown:
        page.click(*page.centre_of('#back-to-ship'))
    page.at_rest()
    back = page.js(CAMERA)
    record_check('viewer: "Back to the ship" appears when no part is in the picture, and brings the ship back', shown and moved(home, back, 'p') < 0.05)


def press_key(page, key, code):
    for kind in ('keyDown', 'keyUp'):
        page.send('Input.dispatchKeyEvent', {'type': kind, 'key': key, 'code': key, 'windowsVirtualKeyCode': code})


def check_working_blade(page, out, record_check, url):
    """Ship 3D shows one radiator blade alone, cut and shut off by touch, and gives everything back (#247)."""
    ready = '!!(window.wayfarer && window.wayfarer.blade() && window.wayfarer.blade().state().active)'

    def state():
        page.frames()
        return page.js("(() => { const w = window.wayfarer, b = w.blade().state(), solid = w.records.filter(r => r.res.state === 'SOLID').length; "
                       "return {blade: b.blade, view: b.view, section: b.section, show: b.show, shut: b.shut, active: b.active, parts: b.parts, dots: b.dots, marked: b.marked, "
                       "outcome: b.outcome, solid, hidden: w.records.filter(r => r.res.state === 'HIDDEN').length, hash: location.hash, "
                       "text: document.querySelector('.blade-body').textContent, overflow: document.documentElement.scrollWidth > innerWidth}; })()")

    def tap(x, y):
        page.touch('touchStart', [(x, y)])
        page.touch('touchEnd', [])

    def press(name):
        page.js(f"document.querySelector('[data-blade={name}]').scrollIntoView({{block: 'center'}})")
        tap(*page.centre_of(f'[data-blade={name}]'))
        time.sleep(1.5)
        return state()

    page.send('Page.navigate', {'url': 'about:blank'})
    page.send('Page.navigate', {'url': url + 'viewer/#blade=3'})
    if not page.wait(ready, 300):
        record_check('viewer: a radiator blade opens from its link', False)
        return
    time.sleep(1.5)
    placed, alone = state(), press('alone')
    on_s5 = page.js("(() => { const w = window.wayfarer, r = document.getElementById('view').getBoundingClientRect(), p = new w.THREE.Vector3(-32, -16, 0).project(w.camera); "
                    "return [r.left + (p.x + 1) / 2 * r.width, r.top + (1 - p.y) / 2 * r.height]; })()")
    tap(*on_s5)
    time.sleep(1.5)
    touched = state()
    shut = press('valve')
    page.screenshot(out / 'phone_blade_shut.png')
    opened, cut = press('valve'), press('cut')
    page.screenshot(out / 'phone_blade_cut.png')
    service = press('service')
    page.send('Page.reload')
    time.sleep(1)
    page.wait(ready, 300)
    reloaded, reset = state(), press('reset')
    page.js("document.getElementById('blade-close').click()")
    time.sleep(1.5)
    closed = state()
    record_check('viewer: a radiator blade shows in place, alone and cut open, and a tap on the sheet chooses its section',
                 placed['parts'] > 100 and placed['hidden'] == 0 and alone['solid'] == alone['parts'] and alone['hidden'] > 1000 and (touched['blade'], touched['section']) == (3, 5)
                 and cut['view'] == 'cut' and not any(s['overflow'] for s in (placed, alone, shut, cut)), placed=placed, alone=alone, touched=touched, cut=cut, tapped=on_s5)
    record_check('viewer: a shut radiator section is explained and opens again, service places survive a reload, and reset and close give the ship back',
                 shut['shut'] == 5 and shut['outcome']['drive_percent'] < 100 and 'is cold' in shut['text'] and 'Open S5 again' in shut['text']
                 and opened['shut'] is None and 'is cold' not in opened['text'] and opened['dots'] > shut['dots'] > 0
                 and service['marked'] > 0 and (reloaded['show'], reloaded['section']) == ('service', 5)
                 and (reset['view'], reset['section'], reset['show'], reset['shut']) == ('ship', 3, None, None)
                 and not closed['active'] and closed['hidden'] == 0 and 'blade=' not in closed['hash'],
                 shut=shut, opened=opened, service=service, reloaded=reloaded, reset=reset, closed=closed)


def run_main(url, release, build, binary, sandbox, out, record_check, metrics, sections=MAIN_SECTIONS):
    """The visitor's walk in one browser: start page, Explore Ship, Explore Interior and Explore Exterior, switching and memory, phone, review.
    sections: 'viewer' (Explore Ship's interaction checks), 'play' (the experiences and the switching chain), 'phone' (the start page
    and the viewer on a phone) and 'pages' (the review pages on a phone); each run starts on the start page. CI runs them on separate runners (MAIN_SHARDS, SITE_SHARDS), `main` runs all in one browser."""
    play_release = release['experiences'].get('play')
    profile = tempfile.mkdtemp(prefix='wf-web-check-')
    log = open(out / 'chrome.log', 'w')
    # The back-forward cache stays off so the memory check measures what the pages release, not what Chrome chooses to keep.
    chrome = Chrome(binary, profile, log, sandbox, extra=["--disable-features=BackForwardCache"])
    try:
        page = Page(chrome)
        page.send('Network.setCacheDisabled', {'cacheDisabled': True})        # every phase measures a cold load
        traffic = Traffic(chrome)

        def requests_ok(name, reqs, prefix=url):
            reqs = [r for r in reqs if not r[0].startswith(('blob:', 'data:'))]      # in-memory objects (Draco worker, audio worklet)
            bad = unserved(reqs)
            off = sorted({u for u, *_ in reqs if not u.startswith(prefix) and not u.startswith('data:')})
            record_check(name, not bad and not off, failed=bad[:5], offsite=off[:5], requests=len(reqs))

        def heap(limit=None):
            """Page-renderer memory (MB) once it settles: one full garbage collection in the page's renderer first, then polled for up to
            30 s until it is under `limit`. Every reading, the start page's included, is taken the same way. Without the collection the
            reading measured when V8 happened to collect the previous document (its Godot wasm memory is a few hundred MB of garbage
            once the page is left), not what the pages retain: a release-gate probe (2026-12-04, 3 browsers x 3 cycles) read 342-851 MB
            on the same start page, and 306-328 MB after a collection. A real leak is reachable memory and survives the collection."""
            try:
                page.send('HeapProfiler.collectGarbage')
            except Exception:
                pass
            end = time.monotonic() + 30
            while True:
                time.sleep(2)
                now = rss(chrome.process.pid, 'renderer')
                if limit is None or now <= limit or time.monotonic() > end:
                    return now

        # A: the start page loads alone: no model, engine or library request, no canvas, within its byte budget.
        def load_start_page():
            mark = traffic.mark()
            t0 = time.monotonic()
            page.send('Page.navigate', {'url': url})
            page.wait("document.readyState === 'complete' && (document.documentElement.dataset.release || '').startsWith('2')", 30)
            ready_s = round(time.monotonic() - t0, 2)
            time.sleep(1)
            return ready_s, traffic.since(mark)[0]

        start_s, reqs = load_start_page()
        if chrome_changed_its_verifier(reqs):
            start_s, reqs = load_start_page()
        heavy = [u for u, *_ in reqs if any(h in u for h in HEAVY)]
        names = sorted({u[len(url):] or 'index.html' for u, *_ in reqs if not u.startswith(('data:', 'blob:'))})     # inline images are no request
        pictures = [n for n in names if re.fullmatch(r'thumbs/[a-z0-9-]+\.webp|ride/ride\.webp', n)]
        code = [n for n in names if n not in pictures]
        record_check('start: loads only the page, its stylesheet, the shell script, release.json and its pictures',
                     not heavy and code == ['index.html', 'release.json', 'site.css', 'wos.js'] and bool(pictures),
                     requests=code, pictures=pictures, heavy=heavy)
        canvases = page.js("document.querySelectorAll('canvas').length")
        record_check('start: no canvas or engine initialized', canvases == 0 and not page.js('!!(window.Engine || window.wayfarer)'), canvases=canvases)
        start_bytes = sum(b for _, _, b, _ in reqs)
        timing = page.js("(() => { const n = performance.getEntriesByType('navigation')[0]; return {dcl: Math.round(n.domContentLoadedEventEnd), "
                         "load: Math.round(n.loadEventEnd)}; })()")
        record_check('start: under its transfer budget (code and above-the-fold pictures)', start_bytes < 300_000, transferred=start_bytes, load_ms=timing)
        metrics['start'] = {'transferred_bytes': start_bytes, 'navigation_ms': timing, 'ready_s': start_s, 'requests': len(reqs)}
        requests_ok('start: every request served from the project subpath', reqs)
        page.screenshot(out / 'start.png')
        heaps = [('start', heap())]
        settled = heaps[0][1] + 200          # back on the start page, the renderers return to within 200 MB of the first visit

        def open_viewer():
            page.send('Page.navigate', {'url': url + 'viewer/#view=threequarter&tools=1'})
            return page.wait('!!(window.wayfarer && window.wayfarer.model)', 240)

        # B: the start page's "Ship" opens the light 3D page (#149) and Back returns; then Explore Ship opens from its direct link and
        # loads the viewer only (section 'viewer'). The experiences section alone (CI shard main-play) opens it too, without its interaction
        # checks, so the switching chain viewer -> interior -> exterior -> viewer stays whole.
        if 'viewer' in sections:
            mark = traffic.mark()
            page.click(*page.centre_of('#go-explore'))
            first_look = page.wait(f"location.href.startsWith('{url}explore/') && !!(window.wayfarerExplore && "
                                   "(window.wayfarerExplore.ready || window.wayfarerExplore.error))", 240) and page.js('!!window.wayfarerExplore.ready')
            first_reqs, _ = traffic.since(mark)
            engine = [u for u, *_ in first_reqs if any(h in u for h in ('.wasm', '.pck', 'engine-', 'walk-', 'viewer.js', 'draco'))]
            record_check('start: Ship opens the light 3D page, with no engine or Explore Ship file', first_look and not engine,
                         path=page.js('location.pathname'), engine=engine[:3], error=page.js('window.wayfarerExplore?.error ?? null'))
            page.js('history.back()')
            back = page.wait("document.readyState === 'complete' && !!document.getElementById('go-explore')", 30)
            record_check('start: Back from the ship returns to the start page', back, path=page.js('location.pathname'))

            page.send('Page.navigate', {'url': 'about:blank'})
            page.wait("location.href === 'about:blank'", 30)
            mark = traffic.mark()
            t0 = time.monotonic()
            ready = open_viewer()
            viewer_s = round(time.monotonic() - t0, 1)
            if ready:
                page.js('window.wayfarer.controls.enableDamping = false')
            page.frames()
            record_check('viewer: model loaded from its direct link', ready, seconds=viewer_s,
                         status=page.js("document.getElementById('status').textContent"))
            if not ready:
                raise SystemExit
            counts = page.js('(() => { let n = 0; window.wayfarer.model.traverse(o => { if (o.name.startsWith("WF_")) n++; }); '
                             'return [n, window.wayfarer.groups.size]; })()')
            record_check('viewer: every exported mesh node is in the scene', counts[0] == build['glb']['mesh_nodes'], nodes=counts[0],
                         expected=build['glb']['mesh_nodes'])
            if build.get('insides'):
                page.js('window.wayfarer.lookInside().then(() => { window.insidesAsked = true; })')
                page.wait('window.insidesAsked', 60)
                with_rooms = page.js('(() => { let n = 0; window.wayfarer.model.traverse(o => { if (o.name.startsWith("WF_")) n++; }); return n; })()')
                expected = build['glb']['mesh_nodes'] + build['insides']['mesh_nodes']
                record_check('viewer: the insides of the ring bays move into the ship', with_rooms == expected, nodes=with_rooms, expected=expected)
            record_check('viewer: assembly groups present', counts[1] == 14, groups=counts[1])
            x, y = page.js(FRAMING)
            record_check('viewer: whole ship framed on load', max(x, y) <= 1.0 and max(x, y) >= 0.6, ndc_extent=[round(x, 3), round(y, 3)])
            page.screenshot(out / 'desktop_threequarter.png')
            home = page.js(CAMERA)

            page.drag((640, 400), (900, 330))
            page.frames()
            orbit = page.js(CAMERA)
            record_check('viewer: left drag orbits', moved(home, orbit, 'p') > 1 and moved(home, orbit, 't') < 1e-3
                         and moved(home, orbit, 'd') < 0.01 * home['d'], moved_m=round(moved(home, orbit, 'p'), 2))
            page.mouse('mouseWheel', 640, 400, deltaX=0, deltaY=-600)
            page.frames()
            zoom = page.js(CAMERA)
            record_check('viewer: wheel zooms in', zoom['d'] < 0.9 * orbit['d'], distance=[round(orbit['d'], 1), round(zoom['d'], 1)])
            page.drag((640, 400), (520, 470), button='right')
            page.frames()
            pan = page.js(CAMERA)
            record_check('viewer: right drag pans', moved(zoom, pan, 't') > 0.5, target_moved_m=round(moved(zoom, pan, 't'), 2))
            bookmark = page.js('location.hash')
            choose_in_menu(page, 'camera', '[data-view=threequarter]')
            page.at_rest()
            reset = page.js(CAMERA)
            record_check('viewer: Whole ship restores the first view', moved(home, reset, 'p') < 0.05 and moved(home, reset, 't') < 0.05)
            for view in ('side', 'top', 'front'):
                choose_in_menu(page, 'camera', f'[data-view={view}]')
                page.at_rest()
                x, y = page.js(FRAMING)
                record_check(f'viewer: {view} preset frames the ship', max(x, y) <= 1.0 and max(x, y) >= 0.6, ndc_extent=[round(x, 3), round(y, 3)])
                page.screenshot(out / f'desktop_{view}.png')
            choose_in_menu(page, 'camera', '[data-view=threequarter]')
            page.at_rest()
            picked = None
            for px, py in ((640, 400), (600, 400), (700, 410), (560, 380), (740, 380)):
                page.click(px, py)
                page.at_rest()
                if page.js("!document.getElementById('pick').hidden"):
                    picked = page.js("document.getElementById('pick').innerText")
                    break
            record_check('viewer: click picks a part and names it', picked, label=picked)
            page.screenshot(out / 'desktop_pick.png')
            page.send('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'Escape', 'code': 'Escape', 'windowsVirtualKeyCode': 27})
            page.send('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': 'Escape', 'code': 'Escape', 'windowsVirtualKeyCode': 27})
            page.at_rest()
            check_view_controls(page, home, record_check)
            # WEB-004 appearance: styles, per-assembly states, Hybrid focus, picking policy, colours from the export, reset (web/README.md).
            snap0 = page.js(SNAPSHOT)
            for name in ('subsystem', 'engine', 'hybrid', 'standard'):
                choose_in_menu(page, 'look', f'[data-style={name}]')
                ok = page.wait(f"window.wayfarer.style() === '{name}' && window.wayfarer.records.every(r => r.res)", 120)
                page.frames()
                styled = page.js(STYLED.replace('{style}', name))
                record_check(f'viewer: {name} style draws every mesh in its look', ok and styled['wrong'] == 0, **styled)
                if name in ('subsystem', 'engine'):
                    page.screenshot(out / f'desktop_holo_{name}.png')
                if name == 'subsystem':
                    tints = page.js(TINTS)
                    record_check('viewer: subsystem colours are the exported classification', tints['checked'] > 0 and tints['wrong'] == 0, **tints)
            page.click(*page.centre_of('#panel-toggle'))
            first = page.js("document.querySelector('#assemblies li select').dataset.assembly")
            states = {}
            for st in ('SOLID', 'HOLOGRAM', 'GHOST', 'HIDDEN'):
                page.js(f"(() => {{ const s = document.querySelector('#assemblies li select'); s.value = '{st}'; s.dispatchEvent(new Event('change')); }})()")
                states[st] = page.wait(f"window.wayfarer.records.filter(r => r.assembly === '{first}').every(r => r.res.state === '{st}' "
                                       f"&& r.meshes.every(m => m.visible === ('{st}' !== 'HIDDEN')))", 60)
            page.frames()
            page.screenshot(out / 'desktop_assembly_hidden.png')
            page.click(*page.centre_of('.parts-groups summary'))
            page.click(*page.centre_of('#show-all'))
            shown = page.wait(f"window.wayfarer.records.filter(r => r.assembly === '{first}').every(r => r.res.state !== 'HIDDEN')", 60)
            record_check('viewer: an assembly takes Solid, Hologram, Ghost and Hidden; Show all lifts Hidden', all(states.values()) and shown,
                         assembly=first, states=states)
            page.js("document.querySelector('#assemblies li select').value = ''; document.querySelector('#assemblies li select').dispatchEvent(new Event('change'))")
            page.click(*page.centre_of('#panel-toggle'))
            choose_in_menu(page, 'look', '[data-style=hybrid]')
            page.wait("window.wayfarer.style() === 'hybrid'", 60)
            hybrid = None
            for px, py in ((640, 400), (600, 400), (700, 410), (560, 380), (740, 380)):
                page.click(px, py)
                page.at_rest()
                hybrid = page.js(HYBRID_FOCUS)
                if hybrid['selected']:
                    break
            record_check('viewer: Hybrid click focuses the picked part solid, the rest ghost', hybrid['ok'], **details(hybrid))
            page.screenshot(out / 'desktop_hybrid_focus.png')
            kept = page.js(KEEPS_OVERRIDES)
            record_check('viewer: changing the selection keeps unrelated assembly states', kept['ok'], **details(kept))
            hidden_pick = page.js(HIDDEN_PICK)
            record_check('viewer: hidden parts never take a pick', hidden_pick['ok'], **details(hidden_pick))
            ghost_pick = page.js(GHOST_PICK, timeout=180)
            record_check('viewer: ghosts never take a pick from a visible subject behind them', ghost_pick['ok'], **details(ghost_pick))
            choose_in_menu(page, 'look', '#reset-appearance')
            page.frames()
            snap1 = page.js(SNAPSHOT)
            record_check('viewer: Reset appearance restores materials, visibility and transforms', snap1 == {**snap0, 'style': 'standard'} and
                         snap1['original_materials'] == snap1['meshes'] and not snap1['added_lines'],
                         before=snap0, after=snap1)
            page.js('window.wayfarer.wake(4500)')        # the frame rate of drawing frames, as before the viewer drew on demand
            fps = page.js(RAF_FPS.replace('{ms}', '4000'), timeout=120)
            still = page.js(STILL_DRAWS, timeout=120)
            record_check(f"viewer: a still page draws at most one frame per {still['idle_ms']} ms (RENDER_BUDGET)", still['ok'], **details(still))
            stats = page.js('(() => { const s = window.wayfarer.stats; return {calls: s.calls, triangles: s.triangles, ready_ms: s.ready_ms}; })()')
            reqs, lines = traffic.since(mark)
            engine = [u for u, *_ in reqs if '/play/' in u]
            record_check('viewer: no Enter Wayfarer file requested', not engine, play_requests=engine[:3])
            requests_ok('viewer: every request served from the project subpath', reqs)
            errors = [text for kind, text in lines if kind in ('error', 'assert', 'exception')
                      or (kind == 'warning' and any(w in text for w in ('WebGL', 'THREE', 'shader', 'Shader')))]
            record_check('viewer: no script errors or WebGL warnings', not errors, errors=errors[:5])
            metrics['viewer'] = {'ready_s': viewer_s, 'transferred_bytes': sum(b for _, _, b, _ in reqs), 'requests': len(reqs),
                                 'raf': fps, **stats, 'renderer_rss_mb': rss(chrome.process.pid, 'renderer'),
                                 'renderer': f'{webgl_label(binary)}, 1280x800'}

            # The camera bookmark the drags wrote reopens the same view after a reload.
            page.send('Page.navigate', {'url': url + 'viewer/?reopen' + bookmark})     # a new URL, so the page really reloads
            page.wait('!!(window.wayfarer && window.wayfarer.model)', 240)
            page.frames()
            again = page.js(CAMERA)
            record_check('viewer: #cam bookmark reopens the camera', bookmark.startswith('#cam=') and moved(pan, again, 'p') < 0.05
                         and moved(pan, again, 't') < 0.05, bookmark=bookmark)
            # WEB-004: style, focus, focus look, ghost strength and an assembly state come back from the link; a missing target is dropped.
            mark_state = ('#view=side&style=hybrid&focus=a:{a}&look=cyan&ghost=12&ov=a:{b}.x,n:WF_NO_SUCH_NODE.g'
                          .format(a=first, b=page.js("[...window.wayfarer.groups.keys()].sort().at(-1)")))
            page.send('Page.navigate', {'url': url + 'viewer/?appearance' + mark_state})
            page.wait("!!(window.wayfarer && window.wayfarer.model && window.wayfarer.records.every(r => r.res))", 240)
            restored_state = page.js("(() => { const s = window.wayfarer.state; return {style: s.style, focus: s.focus, look: s.focusLook, ghost: s.ghost, "
                                     "overrides: [...s.overrides]}; })()")
            record_check('viewer: the bookmark restores style, focus and states', restored_state['style'] == 'hybrid' and restored_state['look'] == 'cyan'
                         and restored_state['focus'] == {'kind': 'assembly', 'id': first} and abs(restored_state['ghost'] - 0.12) < 1e-9
                         and len(restored_state['overrides']) == 1 and restored_state['overrides'][0][1] == 'HIDDEN', bookmark=mark_state, state=restored_state)

            # Vertex Engine 1.1: part inspection and per-engine drive control, then a bookmark that names both.
            if build.get('engine_file'):
                page.send('Page.navigate', {'url': url + 'viewer/?inspect#view=aft'})
                page.wait("!!(window.wayfarer && window.wayfarer.model && window.wayfarer.records.every(r => r.res))", 240)
                page.js('window.wayfarer.controls.enableDamping = false')
                mark_i = traffic.mark()
                insp = page.js(INSPECT, timeout=300)
                record_check('viewer: engine part inspection (lazy records, placements, picks per engine, hidden, filter, search, keyboard, link, engineering overlay, coil data, lazy field overlay)',
                             insp.get('ok'), **details(insp))
                page.frames()
                page.screenshot(out / 'desktop_engine_inspect.png')
                drv = page.js(DRIVE, timeout=180)
                record_check('viewer: per-engine drive control (single engine, sequence, shutdown, thermal ramp, bookmark)', drv.get('ok'), **details(drv))
                link = f'#view=aft&drive=N1.SUSTAINED,N2.OFF,N3.OFF,N4.OFF&part=N3.{ENGINE_COIL}'
                page.send('Page.navigate', {'url': url + 'viewer/?partlink' + link})
                page.wait("!!(window.wayfarer && window.wayfarer.inspect() && window.wayfarer.inspect().data() && window.wayfarer.inspect().hasPart())", 240)
                opened = page.js("(() => { const w = window.wayfarer, i = w.inspect(), s = i.state(), o = i.overlay(); const T = w.THREE; "
                                 f"const id = i.renderOf(s.engine, '{ENGINE_COIL}'); const r = w.byId.get(id); const b = new T.Box3(); "
                                 "for (const m of r.meshes) b.expandByObject(m); const c = new T.Box3().setFromObject(o.children[0]); "
                                 "return {engine: s.engine, part: s.part, drive: w.drive().engines, offset_m: b.getCenter(new T.Vector3())"
                                 ".distanceTo(c.getCenter(new T.Vector3())), drawer: !document.getElementById('engine').hidden}; })()")
                record_check('viewer: a part link opens that part on that engine, with the drive states', opened['engine'] == 'N3'
                             and opened['part'] == ENGINE_COIL and opened['offset_m'] < 0.1 and opened['drawer']
                             and opened['drive'] == {'N1': 'SUSTAINED', 'N2': 'OFF', 'N3': 'OFF', 'N4': 'OFF'}, link=link, **opened)
                page.screenshot(out / 'desktop_engine_link.png')
                reqs_i, lines_i = traffic.since(mark_i)
                errors_i = [text for kind, text in lines_i if kind in ('error', 'assert', 'exception')]
                record_check('viewer: inspection and drive run without script errors', not errors_i, errors=errors_i[:5])
                inspected = release['experiences']['viewer'].get('inspection', {})
                metrics['inspection'] = {'download_bytes': inspected.get('download_bytes'), 'loads': inspected.get('loads'),
                                         'transferred_bytes': sum(b for u, _, b, _ in reqs_i if '/model/engine' in u or 'inspect.js' in u)}
        else:
            ready = open_viewer()
            record_check('switching: Explore Ship opens before the experiences', ready)
            if not ready:
                raise SystemExit

        # Back to the start page: the viewer's context is released (pagehide) and nothing of it stays loaded.
        page.click(*page.centre_of('.wos-bar .mark'))
        page.wait("document.readyState === 'complete' && !!document.getElementById('go-explore')", 30)
        heaps.append(('start after viewer', heap(settled)))

        # C: the two experiences, each from its start-page choice: the launcher loads no engine; Start loads the engine and the pack
        # and starts the right scene (the hash picks it; one package holds both); the player can act; Exit returns to that launcher.
        if play_release and 'play' in sections:
            def key(k, code, vk, hold=0.0):
                page.send('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': k, 'code': code, 'windowsVirtualKeyCode': vk})
                time.sleep(hold)
                page.send('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': k, 'code': code, 'windowsVirtualKeyCode': vk})

            # CTRL-001: the controls state the engine publishes (window.wayfarerControls) and a key press the setup can read
            CTL = 'window.wayfarerControls'
            KEYS = {'ArrowUp': ('ArrowUp', 38), 'ArrowDown': ('ArrowDown', 40), 'ArrowLeft': ('ArrowLeft', 37), 'ArrowRight': ('ArrowRight', 39),
                    ' ': ('Space', 32), 'Shift': ('ShiftLeft', 16), ',': ('Comma', 188), '.': ('Period', 190), '9': ('Digit9', 57),
                    'w': ('KeyW', 87), 'a': ('KeyA', 65), 'v': ('KeyV', 86), 'F10': ('F10', 121), 'Enter': ('Enter', 13), 'Escape': ('Escape', 27)}

            def press(k, hold=0.15):
                code, vk = KEYS[k]
                key(k, code, vk, hold)

            def walk_until(k, timeout, metres=0.5):
                code, vk = KEYS[k]
                before = page.js('window.wayfarerWalk')
                page.send('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': k, 'code': code, 'windowsVirtualKeyCode': vk})
                moved = page.wait(f"window.wayfarerWalk && Math.hypot(window.wayfarerWalk.x - {before['x']}, window.wayfarerWalk.y - {before['y']}, "
                                  f"window.wayfarerWalk.z - {before['z']}) > {metres}" if before else 'false', timeout)
                page.send('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': k, 'code': code, 'windowsVirtualKeyCode': vk})
                return bool(moved), before, page.js('window.wayfarerWalk')

            SOUND = 'window.wayfarerSound && window.wayfarerSound.state()'
            HEARD = f'({SOUND} || {{}}).level > 0.0005'

            def sound_asked_for(mark):
                return [u for u, *_ in traffic.since(mark)[0] if '/play/sound.js' in u]

            def switch_all_sound(patience_s):
                press('F10')
                opened = page.wait(f"{CTL} && {CTL}.state === 'codex'", patience_s)
                press('a')
                opened = opened and page.wait(f"{CTL} && {CTL}.state === 'sound'", patience_s)
                press('Enter')
                return bool(opened)

            def launcher(name):
                mark = traffic.mark()
                page.send('Page.navigate', {'url': f'{url}{name}/'})
                page.wait(f"location.pathname.endsWith('/{name}/') && document.readyState === 'complete' && "
                          "!document.getElementById('start').disabled && /MB|on this device/.test(document.getElementById('size').textContent)", 30)
                reqs, _ = traffic.since(mark)
                heavy = [u for u, *_ in reqs if any(h in u for h in HEAVY)]
                record_check(f'play launcher: {name} loads no engine or pack before Start', not heavy and page.js('location.pathname').endswith(f'/{name}/'),
                             requests=sorted({u[len(url):] for u, *_ in reqs}))
                page.screenshot(out / f'{name}_launcher.png')

            def start(name, ready_line, button='#start', variant=''):
                mark = traffic.mark()
                t0 = time.monotonic()
                page.wait(f'!document.querySelector({json.dumps(button)}).disabled', 30)
                page.open_fold_around(button)
                page.click(*page.centre_of(button))
                running = page.wait("window.wayfarerPlay && ['running', 'failed'].includes(window.wayfarerPlay.state)", 300) and \
                    page.js("window.wayfarerPlay.state") == 'running'
                seconds = round(time.monotonic() - t0, 1)
                booted = traffic.wait_console('Godot Engine v', mark, 30)
                ready = traffic.wait_console(ready_line, mark, 300) if running else None
                time.sleep(3)
                lines = traffic.since(mark)[1]
                other = [t for _, t in lines if t.startswith(('WF_EXCURSION ready', 'WF_EVA_OPS ready')) and not t.startswith(ready_line)]
                identity = {'experience': page.js('window.wayfarerPlay && window.wayfarerPlay.experience'), 'hash': page.js('location.hash'),
                            'exit': page.js("document.getElementById('exit').getAttribute('href')"), 'title': page.js("document.getElementById('title').textContent")}
                record_check(f'play: {name}{variant} starts the engine and its own scene', running and booted and ready and not other
                             and identity['experience'] == name and identity['exit'] == f'../{name}/' and identity['hash'] == f'#{name}{variant}',
                             seconds=seconds, engine=booted, ready=ready, other_scene=other, **identity, state=page.js('window.wayfarerPlay'))
                return mark, running, seconds

            def leave(name):
                # the in-game Exit link returns to this experience's launcher, its Back link to the start page
                page.click(*page.centre_of('#exit'))
                back = page.wait("document.readyState === 'complete' && !!document.getElementById('start')", 30)
                record_check(f'play: Exit from {name} returns to its launcher', back and page.js('location.pathname').endswith(f'/{name}/'),
                             path=page.js('location.pathname'))
                page.click(*page.centre_of('.wos-bar .mark'))      # the site mark returns to the start page
                page.wait("document.readyState === 'complete' && !!document.getElementById('go-explore')", 30)
                heaps.append((f'start after {name}', heap(settled)))

            def after(mark, name):
                reqs, lines = traffic.answered_since(mark)
                viewer = [u for u, *_ in reqs if '/viewer/' in u]
                record_check(f'play: {name} requested no Explore Ship file', not viewer, viewer_requests=viewer[:3])
                requests_ok(f'play: {name}: every request served from the project subpath', reqs)
                errors = [text for kind, text in lines if kind in ('error', 'exception') and not text.startswith('   at:')]
                record_check(f'play: {name}: no engine or script errors', not errors and not traffic.crashed, errors=errors[:5], crashed=traffic.crashed)
                return reqs

            # Explore Interior (LOCO-001): the trainee stands on ring A's deck in spin gravity, as the newcomer model. W walks (the state
            # record shows the walk clip), Space jumps once and the trainee lands again.
            launcher('interior')
            mark, running, play_s = start('interior', 'WF_EXCURSION ready')
            if running:
                # CTRL-001 (owner 2026-12-22): this browser profile is new (a fresh Chrome profile per run): the walk starts at once with
                # the suggested keys and names them; nothing is asked and nothing is put into the profile beforehand.
                started = page.wait(f"{CTL} && {CTL}.experience === 'interior' && {CTL}.state === '' && {CTL}.missing.length === 0", 120) and page.js(CTL)
                page.screenshot(out / 'interior_first_launch.png')
                page.send('Emulation.setDeviceMetricsOverride', {**DESKTOP, 'deviceScaleFactor': FRAME_BOUND_DESKTOP_RATIO})
                record_check('controls: a new browser profile starts with the suggested keys and asks nothing',
                             bool(started) and started['keys']['player.move_forward'].startswith('W') and started['keys']['exc.run'].startswith('Shift'),
                             state=started, persistent=(started or {}).get('persistent'))
                keys_taken = bool(started)
                patience = lambda seconds: seconds if keys_taken else min(seconds, FAILED_INPUT_WAIT_S)
                time.sleep(3)
                page.wait('!!window.wayfarerWalk', 60)
                before = page.js('window.wayfarerWalk')
                record_check('play: interior: the trainee stands on ring A at about 0.5 g as the newcomer model', bool(before)
                             and before.get('start') == 'RING' and before.get('zone') == 'RING_A' and before.get('move') == 'WALK'
                             and before.get('model') is True and 0.45 < (before.get('g') or 0) < 0.55, state=before)
                # The suggested Move forward held: a software-rendered runner steps physics at a fraction of real time (as in the touch
                # walk), so the key stays down until the body has moved.
                t_w = time.monotonic()
                dist = lambda a, b: math.dist([a[k] for k in 'xyz'], [b[k] for k in 'xyz']) if a and b else 0.0
                page.send('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'w', 'code': 'KeyW', 'windowsVirtualKeyCode': 87})
                walked = page.wait(f"window.wayfarerWalk && window.wayfarerWalk.clip === 'walk' && Math.hypot(window.wayfarerWalk.x - {before['x']}, "
                                  f"window.wayfarerWalk.y - {before['y']}, window.wayfarerWalk.z - {before['z']}) > 0.5" if before else 'false', patience(180))
                page.send('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': 'w', 'code': 'KeyW', 'windowsVirtualKeyCode': 87})
                now = page.js('window.wayfarerWalk')
                record_check('play: interior: the trainee walks on the suggested Move forward (W) with the walk clip', bool(before) and walked and dist(before, now) > 0.5,
                             metres=round(dist(before, now), 2), seconds=round(time.monotonic() - t_w, 1), before=before, after=now)
                page.wait("window.wayfarerWalk && window.wayfarerWalk.state === 'GROUND' && window.wayfarerWalk.speed < 0.1", 60)
                key(' ', 'Space', 32)
                jumped = page.wait('window.wayfarerWalk && window.wayfarerWalk.jumps >= 1 && window.wayfarerWalk.landings >= 1', patience(120))
                record_check('play: interior: the suggested Jump (Space) jumps once and the trainee lands', jumped, state=page.js('window.wayfarerWalk'))
                # The Controls menu (F10 here; the Controls button is the pointer route): Move forward changes from W to the up arrow at once.
                press('F10')
                opened = page.wait(f"{CTL} && {CTL}.state === 'codex'", patience(60))
                page.screenshot(out / 'interior_controls_menu.png')
                for _ in range(40 if opened else 0):
                    if page.js(f"{CTL}.pick") == 'player.move_forward':
                        break
                    press('ArrowDown', 0.05)
                    page.wait(f"{CTL} && {CTL}.pick !== ''", 10)
                picked = page.js(f"{CTL}.pick") == 'player.move_forward'
                press('Enter')
                listening = page.wait(f"{CTL} && {CTL}.state === 'listen' && {CTL}.mode === 'rebind'", patience(60))
                press('ArrowUp')
                changed = page.wait(f"{CTL} && {CTL}.state === 'codex' && {CTL}.keys['player.move_forward'].startsWith('Up arrow')", patience(60))
                press('Escape')
                closed = page.wait(f"{CTL} && {CTL}.state === ''", patience(60))
                moved_w, *_ = walk_until('ArrowUp', patience(180))
                record_check('controls: the Controls menu changes Move forward to the up arrow and it works at once',
                             bool(opened and picked and listening and changed and closed and moved_w), opened=opened, picked=picked, listening=listening,
                             changed=changed, closed=closed, walked=moved_w, state=page.js(CTL))
                # The same browser profile after a reload: the choices are restored and no setup is asked again.
                # Every save also writes the profile into localStorage in the same call (wf_input.keep_browser_copy), so the change is
                # stored the moment it is made. Godot's own copy of user:// to IndexedDB follows later and asynchronously; it is
                # recorded here (it stalled in two CI runs) but the player's change no longer depends on it.
                stored = page.wait(LS_LINE.replace('{key}', 'player.move_forward') + ".then(l => /\"k\": 4194320,/.test(l.split('}')[0]))", 20)
                record_check('controls: the changed key is in the browser storage at once', bool(stored),
                             line=page.js(LS_LINE.replace('{key}', 'player.move_forward')),
                             indexeddb_line=page.js(IDB_LINE.replace('{key}', 'player.move_forward')))
                mark_r = traffic.mark()
                page.send('Page.reload', {})
                reloaded = traffic.wait_console('WF_EXCURSION ready', mark_r, 300)
                restored = page.wait(f"{CTL} && {CTL}.experience === 'interior'", 60) and (time.sleep(5) or page.js(CTL))
                page.wait('!!window.wayfarerWalk', 60)
                moved_r, *_ = walk_until('ArrowUp', patience(180))
                record_check('controls: after a reload the same profile keeps the up arrow and asks nothing',
                             bool(reloaded and restored) and restored['state'] == '' and restored['missing'] == []
                             and restored['keys']['player.move_forward'].startswith('Up arrow') and restored['profile'] == '' and moved_r,
                             state=restored, walked=moved_r)
                fps = page.js(RAF_FPS.replace('{ms}', '8000'), timeout=120)
                page.screenshot(out / 'interior_running.png')
                unasked = sound_asked_for(mark)
                switched = switch_all_sound(patience(60))
                heard = page.wait(HEARD, patience(60)) and page.js(SOUND)
                page.screenshot(out / 'interior_sound_menu.png')
                press('Enter')
                muted = page.wait(f"{SOUND}.context === 'suspended'", patience(30))
                press('Enter')
                heard_again = page.wait(HEARD, patience(60))
                press('Escape')
                paused = page.wait(f"{CTL}.state === 'codex' && {SOUND}.context === 'suspended'", patience(30))
                press('Escape')
                resumed = page.wait(HEARD, patience(60)) and page.js(SOUND)
                record_check('sound: the walk is silent and downloads no sound until asked; mute and pause stop it, one sound output serves throughout',
                             not unasked and switched and bool(heard and muted and heard_again and paused and resumed)
                             and resumed['contextsMade'] == 1 and 'ventilation:air' in resumed['voices'] and len(sound_asked_for(mark)) == 1,
                             unasked=unasked, switched=switched, heard=heard, muted=muted, heard_again=heard_again, paused=paused, resumed=resumed)
                reqs = after(mark, 'interior')
                metrics['play'] = {'interactive_s': play_s, 'transferred_bytes': sum(b for _, _, b, _ in reqs), 'requests': len(reqs),
                                   'raf': fps, 'start_ms': page.js('window.wayfarerPlay.start_ms'), 'renderer_rss_mb': rss(chrome.process.pid, 'renderer'),
                                   'renderer': f'{webgl_label(binary)}, 1280x800 CSS px at device pixel ratio {FRAME_BOUND_DESKTOP_RATIO}'}
            leave('interior')
            canvases = page.js("document.querySelectorAll('canvas').length")
            record_check('switching: back on the start page with no canvas or engine left', canvases == 0 and not page.js('!!window.Engine'))

            launcher('exterior')
            mark, running, play_s = start('exterior', 'WF_EVA_OPS ready')
            if running:
                flight = page.wait("window.wayfarerEva && window.wayfarerEva.active === 'suit'", 60) and page.js('window.wayfarerEva')
                page.screenshot(out / 'exterior_flight.png')
                record_check('play: exterior starts the flight round the ship: backpack worn, holding on, suit model, drone at the station',
                             bool(flight) and flight.get('start') == 'TOUR' and flight.get('backpack') is True and flight['held']
                             and flight.get('model') is True and not flight['docked'] and not flight['scenario'], state=flight)
                metrics['exterior'] = {'interactive_s': play_s, 'start_ms': page.js('window.wayfarerPlay.start_ms'),
                                       'renderer_rss_mb': rss(chrome.process.pid, 'renderer'), 'renderer': f'{webgl_label(binary)}, 1280x800 CSS px at device pixel ratio {FRAME_BOUND_DESKTOP_RATIO}'}
                press('F10')
                page.wait(f"{CTL} && {CTL}.state === 'codex'", 60)
                press('Escape')
                outside = page.wait(HEARD, 60) and page.js(SOUND)
                record_check('sound: a new visit outside keeps the choice, brings suit sounds only and replays nothing',
                             bool(outside) and 'breath:breath' in outside['voices'] and not outside['played'] and outside['contextsMade'] == 1
                             and all(voice.split(':')[0] in ('breath', 'suit_fan', 'thrusters') for voice in outside['voices']), state=outside)
                after(mark, 'exterior')
            leave('exterior')

            # The walkway start (LOCO-002): standing on the magnetic walkway in drift, both boots attached, the Y155 suit model, drone docked,
            # tether clipped. W (the player's Move forward) walks on the boots, 9 (their boots key) releases them, R thrusts away from
            # the plate, X releases the drone, 2 takes it.
            launcher('exterior')
            mark, running, _ = start('exterior', 'WF_EVA_OPS ready', '[data-start-hash="#exterior-walkway"]', '-walkway')
            if running:
                # CTRL-001: the move chosen in the walk carries over; turning and the magnetic boots take their suggested keys, nothing is asked.
                ext = page.wait(f"{CTL} && {CTL}.experience === 'exterior' && {CTL}.state === '' && {CTL}.missing.length === 0", 120) and page.js(CTL)
                page.screenshot(out / 'exterior_first_launch.png')
                record_check('controls: Explore Exterior keeps the chosen move and suggests turning and boots without asking',
                             bool(ext) and ext['keys']['evaops.fwd'].startswith('Up arrow') and ext['keys']['evaops.boots'].startswith('V'), state=ext)
                time.sleep(2)
                eva0 = page.wait("window.wayfarerEva && window.wayfarerEva.active === 'suit'", 60) and page.js('window.wayfarerEva')
                boots0 = (eva0 or {}).get('boots') or {}
                record_check('play: the walkway start stands on the magnetic walkway: both boots attached, suit model, drone docked, tether clipped',
                             bool(eva0) and eva0.get('start') == 'WALKWAY' and boots0.get('attached') == 2 and eva0.get('model') is True
                             and eva0['docked'] and eva0.get('tether') and not eva0['held'] and not eva0['scenario'], state=eva0)
                # The state record comes once a game second, and a software-rendered runner plays game time at a fraction of real time
                # (CI run 214: 4 game seconds in 80 s), so each step waits long enough and a held key stays down until the state follows.
                page.send('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'ArrowUp', 'code': 'ArrowUp', 'windowsVirtualKeyCode': 38})
                walking = page.wait("window.wayfarerEva && window.wayfarerEva.v_suit > 0.05 && window.wayfarerEva.boots.attached >= 1 "
                                    "&& window.wayfarerEva.clip === 'eva_mag_walk'", 120)
                page.send('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': 'ArrowUp', 'code': 'ArrowUp', 'windowsVirtualKeyCode': 38})
                mag_walk = page.js('window.wayfarerEva')
                page.screenshot(out / 'exterior_mag_walk.png')
                press('v')                                     # the suggested Magnetic boots key
                released = page.wait('window.wayfarerEva && window.wayfarerEva.boots.armed === false && window.wayfarerEva.boots.attached === 0', 90)
                page.send('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'r', 'code': 'KeyR', 'windowsVirtualKeyCode': 82})
                lifted = page.wait('window.wayfarerEva && window.wayfarerEva.v_suit > 0.005 && window.wayfarerEva.standing === false', 90)
                page.send('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': 'r', 'code': 'KeyR', 'windowsVirtualKeyCode': 82})
                key('x', 'KeyX', 88)
                undocked = page.wait('window.wayfarerEva && window.wayfarerEva.docked === false', 90)
                key('2', 'Digit2', 50)
                drone = page.wait("window.wayfarerEva && window.wayfarerEva.active === 'drone'", 90)
                time.sleep(2)
                page.screenshot(out / 'exterior_running.png')
                record_check('play: exterior: the astronaut walks on the boots, releases them, thrusts off, releases the drone and hands it control',
                             walking and released and lifted and undocked and drone, walking=walking, released=released, lifted=lifted,
                             undocked=undocked, drone=drone, mag_walk=mag_walk, state=page.js('window.wayfarerEva'))
                after(mark, 'exterior')
            leave('exterior')
            canvases = page.js("document.querySelectorAll('canvas').length")
            record_check('switching: back on the start page after Explore Exterior with no canvas or engine left', canvases == 0 and not page.js('!!window.Engine'))

            # D: the other experience again after the game: the viewer still starts.
            again = open_viewer()
            record_check('switching: Explore Ship starts again after the experiences', again)
            page.click(*page.centre_of('.wos-bar .mark'))
            page.wait("document.readyState === 'complete' && !!document.getElementById('go-explore')", 30)
            heaps.append(('start after second viewer', heap(settled)))
            record_check('switching: renderer memory returns to the start-page level after each experience',
                         all(h <= settled for _, h in heaps) and not traffic.crashed, renderer_rss_mb=heaps, crashed=traffic.crashed)
            metrics['memory'] = {'renderer_rss_mb': heaps, 'in_viewer_mb': metrics.get('viewer', {}).get('renderer_rss_mb'),
                                 'in_play_mb': metrics.get('play', {}).get('renderer_rss_mb'), 'in_exterior_mb': metrics.get('exterior', {}).get('renderer_rss_mb'),
                                 'note': 'page-renderer RSS on the start page after each experience, after one garbage collection, settled up to 30 s; Chrome runs with '
                                         'the back-forward cache off (with it on, Chrome keeps left pages until it evicts them)'}

        if 'phone' in sections or 'pages' in sections:
            upright = {'width': 390, 'height': 844, 'deviceScaleFactor': 2, 'mobile': True}
            page.send('Emulation.setDeviceMetricsOverride', upright)
            page.send('Emulation.setTouchEmulationEnabled', {'enabled': True, 'maxTouchPoints': 5})
        if 'phone' in sections:
            # Phone: the start page and the viewer at 390 x 844 with touch.
            page.send('Page.navigate', {'url': url})
            page.wait("document.readyState === 'complete'", 30)
            record_check('phone: start page has no horizontal overflow', not page.js('document.documentElement.scrollWidth > window.innerWidth'))
            page.screenshot(out / 'phone_start.png')
            page.send('Page.navigate', {'url': url + 'viewer/'})
            if page.wait('!!(window.wayfarer && window.wayfarer.model)', 240):
                page.js('window.wayfarer.controls.enableDamping = false')
                page.frames()
                x, y = page.js(FRAMING)
                record_check('phone: whole ship framed', max(x, y) <= 1.0 and max(x, y) >= 0.6, ndc_extent=[round(x, 3), round(y, 3)])
                page.screenshot(out / 'phone_threequarter.png')
                start = page.js(CAMERA)
                page.touch('touchStart', [(195, 420)])
                for i in range(1, 4):
                    page.touch('touchMove', [(195 + 40 * i, 420)])
                page.touch('touchEnd', [])
                page.frames()
                spun = page.js(CAMERA)
                record_check('phone: one-finger drag orbits', moved(start, spun, 'p') > 1 and moved(start, spun, 't') < 1e-3,
                             moved_m=round(moved(start, spun, 'p'), 2))
                page.touch('touchStart', [(165, 420), (225, 420)])
                for i in range(1, 4):
                    page.touch('touchMove', [(165 - 27 * i, 420), (225 + 27 * i, 420)])
                page.touch('touchEnd', [])
                page.frames()
                pinch = page.js(CAMERA)
                record_check('phone: pinch zooms in', pinch['d'] < 0.9 * spun['d'], distance=[round(spun['d'], 1), round(pinch['d'], 1)])
                record_check('phone: no horizontal overflow', not page.js('document.documentElement.scrollWidth > window.innerWidth'))
                page.screenshot(out / 'phone_zoomed.png')
                if build.get('engine_file'):
                    choose_in_menu(page, 'works', '#engine-toggle')
                    page.wait("!!(window.wayfarer.inspect().data())", 120)
                    page.js(f"window.wayfarer.inspect().selectPart('N1', '{ENGINE_COIL}', {{frame: true}})")
                    page.frames()
                    fit = page.js("(() => { const r = document.getElementById('engine').getBoundingClientRect(); "
                                  "return {left: r.left, right: r.right, top: r.top, bottom: r.bottom, w: innerWidth, h: innerHeight, "
                                  "overflow: document.documentElement.scrollWidth > innerWidth}; })()")
                    record_check('phone: the Engine drawer fits the screen', fit['left'] >= 0 and fit['right'] <= fit['w'] and fit['bottom'] <= fit['h']
                                 and not fit['overflow'], **fit)
                    page.screenshot(out / 'phone_engine_inspect.png')
                if build.get('blade_file'):
                    check_working_blade(page, out, record_check, url)
            else:
                record_check('phone: model loaded', False)
        if 'pages' in sections:
            page.send('Page.navigate', {'url': url + 'status/'})
            rendered = page.wait("document.querySelectorAll('#out section.panel').length >= 4", 30)
            record_check('status page renders release.json', rendered and release['release'] in page.js('document.body.textContent'))
            page.screenshot(out / 'status.png')
            # Status · Benchmark (#145) on the phone: one Run button, nothing loaded or run before it is pressed, no horizontal overflow
            if 'status/benchmark/index.html' in release.get('files', {}):
                page.send('Page.navigate', {'url': url + 'status/benchmark/'})
                ready = page.wait("!!(window.wayfarerBenchmark && window.wayfarerBenchmark.state === 'idle')", 30)
                st = page.js("({run: !!document.getElementById('run') && !document.getElementById('run').hidden, "
                             "loaded: performance.getEntriesByType('resource').filter(e => /play\\/|explore\\/|\\.glb|\\.wasm|\\.pck/.test(e.name)).length, "
                             "steps: window.wayfarerBenchmark ? window.wayfarerBenchmark.plan({compare: true, extended: true}).length : 0, "
                             "overflow: document.documentElement.scrollWidth > innerWidth})")
                record_check('benchmark page: Run offered, nothing loaded before it, all steps planned, no horizontal overflow',
                             ready and st['run'] and st['loaded'] == 0 and st['steps'] == 9 and not st['overflow'], **st)
                page.screenshot(out / 'phone_benchmark.png')
            if 'engineering/ignition/index.html' in release.get('files', {}):
                check_first_screens(page, record_check, url)
            # Engineering · Ignition: what breaks, on the phone: the 3D view starts from the engine inspection parts, the page's lever model
            # gives the study's own check points (lab/studies/ignition-failures, written into ignition.json), Overload reaches its quench
            if 'engineering/ignition/index.html' in release.get('files', {}):
                page.send('Page.navigate', {'url': url + 'engineering/ignition/#autostart'})
                if page.wait('!!(window.__ign && window.__ign.ready)', 120):
                    mirror = page.js("(() => window.__ign.data.checks.map(c => { const o = window.__ign.evaluate(c.levers); "
                                     "return [c.label, Math.abs(o.ratio / c.ratio - 1) < 1e-9 && o.fails.map(f => f.id).join() === c.fails.join()]; }))()")
                    record_check('ignition: the page model reproduces the study check points', all(ok for _, ok in mirror), points=mirror)
                    page.js('window.__ign.mode("overload"); window.__ign.seek(window.__ign.run.V + 3)')
                    page.frames(4)
                    st = page.js('({stats: window.__ign.stats, run: window.__ign.run, overflow: document.documentElement.scrollWidth > innerWidth})')
                    record_check('ignition: draws both sides with few calls, Overload quenches, no horizontal overflow',
                                 bool(st['stats']) and 0 < st['stats']['calls'] <= 12 and any(e[0] == 'QUENCH' for e in st['run']['events'])
                                 and not st['overflow'], stats=st['stats'], events=st['run']['events'])
                    page.screenshot(out / 'phone_ignition.png')
                else:
                    record_check('ignition: the 3D view starts', False)
            # Engineering · Dust: what hits at speed, on the phone: the page's impact rule reproduces the study's check points
            # (lab/studies/dust-impacts, written into dust.json), a cruise-speed 1 mg grain scorches the skin behind today's front, nothing overflows
            if 'engineering/dust/index.html' in release.get('files', {}):
                page.send('Page.navigate', {'url': url + 'engineering/dust/#autostart'})
                if page.wait('!!(window.__dust && window.__dust.ready)', 120):
                    mirror = page.js("(() => window.__dust.data.checks.map(c => { const o = window.__dust.impact(c.m, c.v); "
                                     "return [c.m + ' kg @ ' + c.v + ' m/s', o.outcome === c.r.outcome && Math.abs(o.E_J / c.r.E_J - 1) < 1e-3]; }))()")
                    record_check('dust: the page impact rule reproduces the study check points', bool(mirror) and all(ok for _, ok in mirror),
                                 points=mirror)
                    page.js("document.querySelectorAll('[data-speed]')[5].click(); document.querySelectorAll('[data-mass]')[4].click()")
                    page.frames(4)
                    st = page.js('({stats: window.__dust.stats, outcome: window.__dust.grain && window.__dust.grain.r.outcome, '
                                 'overflow: document.documentElement.scrollWidth > innerWidth})')
                    record_check('dust: draws the split view with few calls, 1 mg at cruise stops at the front with a scorched skin, no horizontal overflow',
                                 bool(st['stats']) and 0 < st['stats']['calls'] <= 16 and st['outcome'] == 'scorched' and not st['overflow'], **st)
                    page.screenshot(out / 'phone_dust.png')
                else:
                    record_check('dust: the 3D view starts', False)
            # Engineering · Human limits, on the phone: the page model reproduces the study's hold check points
            # (lab/studies/human-acceleration, written into human_g.json), the full stack lives through the 3 G burn, nothing overflows
            if 'engineering/human-g/index.html' in release.get('files', {}):
                open_full_lab(page, url + 'engineering/human-g/')
                if page.wait('!!(window.__humang && window.__humang.ready)', 120):
                    mirror = page.js("(() => { const H = window.__humang; return H.data.checks.holds.map(c => { const r = H.hold(H.params(c.mods), c.g, "
                                     "H.data.postures[c.posture].theta_deg); return [c.mods.length + ' mods ' + c.posture + ' ' + c.g + ' G', "
                                     "r.cause === c.cause && Math.abs((r.conscious ?? 0) - (c.conscious ?? 0)) < 0.02]; }); })()")
                    record_check('human limits: the page model reproduces the study check points', bool(mirror) and all(ok for _, ok in mirror), points=mirror)
                    st = page.js("(() => { const H = window.__humang; H.setMode('live'); return {natural: H.duty([], 3, 10, 7.55).ends_day, "
                                 "stack: H.duty(H.data.mod_order, 3, 10, 7.55).ends_day, overflow: document.documentElement.scrollWidth > innerWidth}; })()")
                    record_check('human limits: a natural human does not live through the 3 G burn, the full Burn Stack does, no horizontal overflow',
                                 st['natural'] is not None and st['stack'] is None and not st['overflow'], **st)
                    # Fly the ship: the emergency profile of lab/studies/fortress-manoeuvre flown by the page model gives the study's crew outcome
                    fl = page.js("(() => { const H = window.__humang, S = H.data.ship, c = S.check, r = c.ramp_s, l = c.lead_s, b = S.base_g; "
                                 "const prof = [[0, b], [l, b], [l + r, c.g], [l + r + c.hold_s, c.g], [l + 2 * r + c.hold_s, b], [l + 2 * r + c.hold_s + 60, b]]; "
                                 "return [['natural_couch', [], 'couch'], ['stack_couch', H.data.mod_order, 'couch'], ['natural_upright', [], 'upright']].map(([k, m, p]) => { "
                                 "const x = H.runProfile(m, p, prof), y = c.profile[k]; return [k, Math.abs(x.min_capability - y.min_capability) < 0.03 && x.stays_conscious === y.stays_conscious]; }); })()")
                    record_check('human limits: the emergency manoeuvre flown on the page gives the ship study\'s crew outcome', bool(fl) and all(ok for _, ok in fl), points=fl)
                    page.screenshot(out / 'phone_human_g.png')
                    # FX-M5 the working week: the page's duty-cycle model gives the study's verdict for every body at 1.5 G and 3 G
                    if page.wait('!!(window.__week && window.__week.ready)', 60):
                        wv = page.js("(() => { const K = window.__week; return K.W.grid.filter(r => r.g === 1.5 || r.g === 3).map(r => { const x = K.run(r.body, r.g); "
                                     "return [r.body + ' ' + r.g, x.verdict === r.verdict]; }); })()")
                        page.js("document.querySelector('#week').scrollIntoView()"); time.sleep(1); page.screenshot(out / 'phone_human_g_week.png')
                        ov = page.js('document.documentElement.scrollWidth > innerWidth')
                        record_check('human limits: the working week on the page gives the study verdicts, no overflow', bool(wv) and all(ok for _, ok in wv) and not ov, points=wv)
                    else:
                        record_check('human limits: the working week starts', False)
                else:
                    record_check('human limits: the page starts', False)
            # Three ships: the page's ship answers match the studies (WSI-1.1 cannot give 0.5 G, Fortress-F spends FDA's 131 t in a 10 G minute and
            # carries it in strength, Fortress-S holds 3 G only as a requirement), and the 3D view frames on the phone without overflow
            if 'engineering/fortress/index.html' in release.get('files', {}):
                open_full_lab(page, url + 'engineering/fortress/')
                if page.wait('!!(window.__fortress && window.__fortress.ready)', 120):
                    fx = page.js("(() => { const F = window.__fortress, w = F.set('wsi', 0.5), b = F.set('wsi', 3, true), f = F.set('fortress_f', 10), s = F.set('fortress_s', 3); "
                                 "return {wsi_impossible: !!w.impossible, big_breaks: b.structure > 1, ff10_t_min: f.reaction.t_per_min, ff10_strength: f.structure, "
                                 "fs_heat: s.heat, overflow: document.documentElement.scrollWidth > innerWidth}; })()")
                    ok = bool(fx) and fx['wsi_impossible'] and fx['big_breaks'] and abs(fx['ff10_t_min'] - 125.55) < 0.5 and fx['ff10_strength'] <= 1.0001 and not fx['overflow']
                    page.screenshot(out / 'phone_fortress.png')
                    record_check('three ships: the page gives the study answers for each ship, no overflow', ok, **(fx or {}))
                else:
                    record_check('three ships: the page starts', False)
            # The Fiji Drive (journey step 3, #42): the plain modes give F = 2P / v from the study's jet power, FD-S1 never makes thrust from
            # more than the jet power, a tripped engine takes its diagonal partner and leaves a balanced half-thrust pair, the strip says step 3
            # of the journey, a Burn Stack built in The Burn survives the visit, and nothing overflows on the phone
            if 'engineering/fiji-drive/index.html' in release.get('files', {}):
                open_full_lab(page, url + 'engineering/fiji-drive/')
                if page.wait('!!(window.__fiji && window.__fiji.ready)', 60):
                    page.js("localStorage.setItem('wf-burnstack', JSON.stringify(['probe']))")
                    page.send('Page.navigate', {'url': url + 'engineering/fusion/'})            # a real page change, then back by its deep link
                    page.wait('document.readyState === "complete" && !window.__fiji', 60)
                    page.send('Page.navigate', {'url': url + 'engineering/fiji-drive/#crown'})
                    page.wait('!!(window.__fiji && window.__fiji.ready && window.__fiji.state().tab === "crown")', 60)
                    fj = page.js("(() => { const F = window.__fiji, m = F.data.modes.filter(x => x.departure); "
                                 "const plain = m.flatMap(x => ['departure', 'end'].map(c => F.thrust(x.id, c))).filter(x => !x.fd_s1); "
                                 "const surge = m.flatMap(x => ['departure', 'end'].map(c => F.thrust(x.id, c))).filter(x => x.fd_s1); "
                                 "F.setEngines(['N1', 'N2', 'N3', 'N4']); F.trip('N1'); "
                                 "return {plain: plain.length > 0 && plain.every(x => Math.abs(x.thrust_MN / x.study_thrust_MN - 1) < 1e-6), "
                                 "surge_eta: surge.length > 0 && surge.every(x => x.eta > 0.5 && x.eta <= 1 + 1e-9), "
                                 "pair: F.crown(['N2', 'N3']).balanced && Math.abs(F.crown(['N2', 'N3']).share - 0.5) < 1e-9 && !F.crown(['N2', 'N3', 'N4']).balanced, "
                                 "tab: F.state().tab === 'crown', strip: (document.querySelector('.wos-journey .jl')?.textContent || '').startsWith(document.querySelector('h1').textContent) "
                                 "&& /stop 3 of/.test(document.querySelector('.wos-journey')?.textContent || ''), "
                                 "stack: localStorage.getItem('wf-burnstack') === JSON.stringify(['probe']), overflow: document.documentElement.scrollWidth > innerWidth}; })()")
                    page.js("localStorage.removeItem('wf-burnstack')")
                    ok = bool(fj) and all(v for k, v in fj.items() if k != 'overflow') and not fj['overflow']
                    page.screenshot(out / 'phone_fiji.png')
                    record_check('fiji drive: thrust follows F = 2P/v, a trip leaves a balanced pair, journey step 3 keeps the Burn Stack, no overflow', ok, **(fj or {}))
                else:
                    record_check('fiji drive: the page starts', False)
            # The 0.016 c leg (DPA-4, #49): the reference brakes engine first (bow 180 deg from the velocity, thrust against it) at no more
            # than the verified 21.77 MN, ends at rest with the Lance stowed, a scenario switch reloads its own timeline, no phone overflow
            if 'engineering/mission/index.html' in release.get('files', {}):
                open_full_lab(page, url + 'engineering/mission/')
                if page.wait('!!(window.__mission && window.__mission.ready)', 60):
                    mr = page.js("(() => { const M = window.__mission, S = M.data.scenarios[0], b = S.spans.findIndex(x => x.phase === 'BRAKING'); "
                                 "M.seekSpan(b); M.seek(M.state().disp + 4); const s = M.state(); M.seek(M.total() + 1); const e = M.state(); "
                                 "document.querySelector('[data-scn=\"narrow\"]').click(); const n = M.scn; "
                                 "return {brake: s.attitude === 'ENGINE_FIRST' && Math.abs(s.body_deg - 180) < 1 && s.F > 0 && s.F <= M.data.drive.cap_MN + 1e-6, "
                                 "rest: e.v === 0 && e.lance === 0, switch: n === 'narrow', "
                                 "cap: S.summary.max_thrust_MN <= M.data.drive.cap_MN + 1e-6, overflow: document.documentElement.scrollWidth > innerWidth}; })()")
                    ok = bool(mr) and all(v for k, v in mr.items() if k != 'overflow') and not mr['overflow']
                    page.screenshot(out / 'phone_mission.png')
                    record_check('mission leg: brakes engine first within its push limit, ends at rest, scenarios switch, no overflow', ok, **(mr or {}))
                else:
                    record_check('mission leg: the page starts', False)
            # Dust Protection System (DUST-6, #67): eight states from the DUST-5 track, braking engine first with the Stern Shield leading,
            # every fiction row at zero credit, the bore residual equal to the DUST-5 combined sizing, the Science Baseline by default,
            # a layer switch explains what it leaves bare, keyboard state change, no phone overflow
            if 'engineering/protection/index.html' in release.get('files', {}):
                page.send('Page.navigate', {'url': url + 'engineering/leading-side/#states'})
                if page.wait('!!(window.__protection && window.__protection.ready)', 60):
                    dp = page.js("(() => { const P = window.__protection, D = P.data, base = P.state().view === 'baseline'; P.select('BRAKING'); const s = P.state(), b = D.states[s.i]; "
                                 "const bore = b.uncovered.find(u => u.zone === 'ENGINE_BORES'); P.layer('stern', false); const note = document.getElementById('layer-note').textContent; "
                                 "P.layer('stern', true); P.view('fiction'); const fic = P.state().view === 'fiction'; P.view('baseline'); "
                                 "document.querySelector('#states [aria-selected=true]').dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', bubbles: true})); "
                                 "return {states: D.states.length === 8, braking: b.attitude === 'ENGINE_FIRST' && /Stern Shield/.test(b.leads), "
                                 "zero: D.states.every(x => x.fiction.every(f => f.credit === 0)), bore: !!bore && bore.events_leg === D.residual.ref_NOMINAL.bores, "
                                 "base, fic, note: note.includes('Stern Shield'), key: P.state().id === 'ENGINE_OUT', stowed: D.states[0].uncovered.length === 0, "
                                 "overflow: document.documentElement.scrollWidth > innerWidth}; })()")
                    ok = bool(dp) and all(v for k, v in dp.items() if k != 'overflow') and not dp['overflow']
                    page.screenshot(out / 'phone_leading_side.png')
                    record_check('leading side: eight states, braking leads with the Stern Shield, zero fiction credit, bores match DUST-5, no overflow', ok, **(dp or {}))
                else:
                    record_check('leading side: the page starts', False)
                page.send('Page.navigate', {'url': url + 'engineering/protection/#watch'})
                page.wait('!!window.__watch', 60)
                front_watch = ("(async () => { const W = window.__watch; if (!W.ready) await W.begin(); const count = () => document.querySelector('#fw-count b').textContent; "
                         "const flip = k => document.querySelector(`[data-switch=${k}]`).click(), answer = (size, warning) => { W.choose('size', size); W.choose('warning', warning); return W.state().answer; }; "
                         "const answers = [answer('gram', 'none'), answer('gram', '30000'), answer('kilogram', '300000')], whole = count(); "
                         "flip('guns'); flip('field'); const same = count() === whole; flip('guns'); flip('field'); flip('layers'); const bare = count() !== whole; flip('layers'); "
                         "const parts = [...document.querySelectorAll('button[data-part]')].map(b => { W.part(b.dataset.part); return W.state().part === b.dataset.part && !document.getElementById('fw-part').hidden; }); W.part(null); "
                         "const stages = [0, 1, 2, 3, 4, 5].every(k => { W.goTo(k, 0.5); return W.state().stage === k && W.words(k).length > 20; }); "
                         "return {answers_differ: new Set(answers).size === 3, fiction_counts_zero: same, layers_count: bare, parts: parts.length >= 6 && parts.every(Boolean), stages, "
                         "overflow: document.documentElement.scrollWidth > innerWidth}; })()")
                watch = page.js(front_watch, 180) if page.wait('!!window.__watch', 30) else None
                page.screenshot(out / 'phone_front_watch.png')
                record_check('dust warning: the answer follows size and warning, fiction leaves the count alone, every part and stage shows, no overflow',
                             bool(watch) and all(v for k, v in watch.items() if k != 'overflow') and not watch['overflow'], **(watch or {}))
            # First Ignition (candidate): the page's plant reproduces lab/studies/first-ignition-d/ship.py (the runaway to 0.016 c, the pair cut on day 4) at the ship's own thrust, the failed
            # shutdown fails, and a crew that diagnoses and pulls both trip lines stops the drive; no overflow on the phone
            if 'engineering/first-ignition/index.html' in release.get('files', {}):
                open_full_lab(page, url + 'engineering/first-ignition/')
                if page.wait('!!(window.__ignite && window.__ignite.ready)', 120):
                    ig = page.js("(() => { const I = window.__ignite, S = I.data.study, c4 = I.data.pair_cut.find(r => r.cut_pair_day === 4); "
                                 "const ex = I.run({exact: true, h: 100, until_day: 30}).ended, cut = I.run({exact: true, h: 100, until_day: 45, force: [[4, 0]]}).ended; "
                                 "const sh = I.run({shutdown_day: 0.1, until_day: 0.2}), go = I.run({shutdown_day: 0.1, trips: [[0.5, 0], [0.7, 1]]}).ended; "
                                 "return {s2_g0: Math.abs(ex.g_start - S.g_start) < 0.005, s2_016: Math.abs(ex.days_to_0016c - S.days_to_0016c) < 0.05, "
                                 "cut4_016: Math.abs(cut.days_to_0016c - c4.days_to_0016c) < 0.05, shutdown_fails: sh.g > 1.5 * I.data.plant.planned_g[0] && !!sh.shutdown, ship_thrust: Math.abs(I.data.plant.thrust_N / 1e6 - 21.8) < 0.1, "
                                 "crew_stops: go.why === 'stopped' && go.can_stop, overflow: document.documentElement.scrollWidth > innerWidth}; })()")
                    ok = bool(ig) and all(v for k, v in ig.items() if k != 'overflow') and not ig['overflow']
                    page.screenshot(out / 'phone_first_ignition.png')
                    record_check('first ignition: the page reproduces the study, the shutdown fails and the trip lines stop the drive, no overflow', ok, **(ig or {}))
                else:
                    record_check('first ignition: the page starts', False)
            # Engineering · How Wayfarer is built, on the phone (WF-8, #92): the overview reads without WebGL, plays and scrubs by touch, and
            # the followed part goes from lunar freight to service on the same exported geometry: alone while it is freight, on the
            # ship built to its step at installation, on the finished ship in service
            if 'engineering/build/index.html' in release.get('files', {}):
                open_full_lab(page, url + 'engineering/build/')
                def tap(sel):
                    x, y = page.centre_of(sel)
                    page.touch('touchStart', [(x, y)]); page.touch('touchEnd', [])
                    time.sleep(0.3)
                ready = page.wait("!!(window.buildSeq && document.querySelectorAll('#tstages .tstage').length && document.querySelector('#caption h3'))", 60)
                text = page.js("(() => ({stages: document.querySelectorAll('#tstages .tstage').length, origins: document.querySelectorAll('#steps .og').length, "
                               "steps: document.querySelectorAll('#steps .step').length, caption: document.querySelector('#caption h3')?.textContent || ''}))()") if ready else None
                record_check('build: steps, origins and the followed part read before the 3D view loads', bool(text) and text['stages'] >= 5
                             and text['origins'] == text['steps'] > 0 and bool(text['caption']), **(text or {}))
                if ready:
                    tap('#load')
                    if page.wait('!!(window.buildSeq && window.buildSeq.ready)', 300):
                        page.js("(() => { const r = document.querySelector('#scrub'); r.value = '5'; r.dispatchEvent(new Event('input')); })()")
                        scrub = page.js('window.buildSeq.step()')
                        placed = page.js("(() => ({unplaced: window.buildSeq.unplaced, shield: window.buildSeq.counts.shield || 0}))()")
                        record_check('build: every exported part lands in a step', placed['unplaced'] == 0 and placed['shield'] > 0, **placed)
                        tap('#play'); time.sleep(3.6); played = page.js('window.buildSeq.step()'); tap('#play')
                        record_check('build: the overview scrubs and plays by touch', scrub != 'spine' and played not in (None, scrub), scrubbed=scrub, played=played)
                        seen = {}
                        tap('#tnext')
                        for sid in ('surface', 'install', 'service'):
                            if sid != 'surface':
                                page.js(f"window.buildSeq.trace('{sid}')")
                            page.frames()
                            seen[sid] = page.js("(() => ({stage: window.buildSeq.stage(), step: window.buildSeq.step(), parts: window.buildSeq.traceParts(), "
                                                "shown: window.buildSeq.visibleParts(), overflow: document.documentElement.scrollWidth > innerWidth}))()")
                            page.screenshot(out / f'phone_build_trace_{sid}.png')
                        ok = all(v and v['parts'] > 0 and v['shown'] == v['parts'] and not v['overflow'] for v in seen.values()) \
                            and seen['surface']['stage'] == 'surface' and seen['install']['step'] == 'shield' and seen['service']['stage'] == 'service'
                        record_check('build: the followed part is shown alone as freight, at its installation step and on the finished ship, no overflow', ok, **seen)
                        # The visit to Luna Yard (#180) on the same loaded ship: a refused set never reaches it, a repaired one does; dragging
                        # leaves the route and one button returns; leaving gives the sequence back with nothing of the yard kept in memory
                        # A gliding camera counts whichever parts its frames happen to pass; the page leaves the visit with a cut, so the count
                        # before it is taken without a glide too
                        motion = lambda value: page.send('Emulation.setEmulatedMedia', {'features': [{'name': 'prefers-reduced-motion', 'value': value}]})
                        motion('reduce'); page.js("window.buildSeq.trace('service')"); page.frames()
                        before = page.js('window.buildSeq.stats().geometries'); motion('')
                        tap('[data-mode=visit]')
                        if page.wait('!!(window.buildSeq.visit() && window.buildSeq.visit().live)', 120):
                            visit = lambda: page.js("(() => { const v = window.buildSeq.visit(); return {stop: v.stop, installed: v.installed, looking: v.looking, playing: v.playing}; })()")
                            scrub_to = lambda at: page.js(f"(() => {{ const r = document.querySelector('#vscrub'); r.value = '{at}'; r.dispatchEvent(new Event('input')); }})()")
                            tap('#vnext'); second = visit()['stop']
                            page.frames(); page.screenshot(out / 'phone_build_visit.png')
                            suited = page.wait('window.buildSeq.visit().suited', 60)
                            page.js("document.querySelectorAll('#vstops button')[11].click()")
                            page.frames(); page.screenshot(out / 'phone_build_visit_worker.png')
                            record_check("build: the workers of the visit wear the ship's own suit", bool(suited))
                            page.js("document.querySelectorAll('#vstops button')[10].click()")
                            page.js("document.querySelector('[data-scan=hold]').click()")
                            scrub_to(1000); refused = visit()
                            page.js("document.querySelector('[data-repair=repair]').click()"); repaired = visit()
                            scrub_to(1000); done = visit()
                            page.frames(); page.screenshot(out / 'phone_build_visit_end.png')
                            links = page.js("[...document.querySelectorAll('#vscan a')].map(a => a.getAttribute('href'))")
                            record_check('build: the visit steps by touch, and only a set that passes the scan is installed', second == 'lift' and not refused['installed']
                                         and repaired['stop'] == 'inspection' and done['installed'], second=second, refused=refused, repaired=repaired, done=done)
                            # Seeking about inside the repair (#181) shows the same moment whichever way the visitor came, and the last stop
                            # leads on to the ship in service
                            phase = lambda at: (scrub_to(at), page.js("window.buildSeq.visit().inspection.phase"))[1]
                            there, back = [phase(at) for at in (690, 705, 720, 745)], [phase(at) for at in (745, 720, 705, 690)]
                            record_check('build: seeking in a repair gives the same moment both ways, and the end leads to the ship in service', there == back[::-1]
                                         and len(set(there)) == 4 and links == ['../../interior/', '../../viewer/#fixture=25&yard=repair'], there=there, back=back, links=links)
                            page.js("document.querySelector('#stage').scrollIntoView({block: 'center'})")
                            x, y = page.centre_of('#build-view')
                            page.touch('touchStart', [(x, y)])
                            for dx in (15, 30, 45):
                                page.touch('touchMove', [(x + dx, y)])
                            page.touch('touchEnd', []); page.frames(); turned = visit()
                            tap('#vback'); returned = visit()
                            overflow = page.js('document.documentElement.scrollWidth > innerWidth')
                            page.js("document.querySelector('[data-mode=steps]').click()"); time.sleep(1); page.frames()
                            left = page.js("(() => ({visit: window.buildSeq.visit(), geometries: window.buildSeq.stats().geometries, steps: !document.querySelector('#seqview').hidden}))()")
                            record_check('build: dragging leaves the route and one tap returns, and leaving the visit frees the yard, no overflow', turned['looking'] and not returned['looking']
                                         and not overflow and left['visit'] is None and left['steps'] and left['geometries'] <= before, turned=turned, returned=returned, left=left, before=before)
                            # A second visit, on a phone held sideways, reloaded in the middle of a repair: the same place, the 3D view back, and
                            # picture and controls together on the screen (#181)
                            page.send('Emulation.setDeviceMetricsOverride', {'width': 844, 'height': 390, 'deviceScaleFactor': 1, 'mobile': True})
                            tap('[data-mode=visit]')
                            again = page.wait('!!(window.buildSeq.visit() && window.buildSeq.visit().live)', 120)
                            page.js("document.querySelectorAll('#vstops button')[10].click()")
                            page.js("document.querySelector('[data-scan=hold]').click()")
                            scrub_to(1000)
                            page.js("document.querySelector('[data-repair=repair]').click()"); scrub_to(720)
                            place = "(() => { const v = window.buildSeq.visit(); return {stop: v.stop, scenario: v.scenario, phase: v.inspection.phase, progress: v.progress}; })()"
                            left_at = page.js(place)
                            page.send('Page.reload')
                            time.sleep(1)
                            resumed = page.wait('!!(window.buildSeq && window.buildSeq.visit() && window.buildSeq.visit().live)', 300)
                            back_at = page.js(place) if resumed else None
                            page.frames(); page.screenshot(out / 'phone_build_visit_landscape.png')
                            fits = page.js("(() => { const top = document.querySelector('#stage').getBoundingClientRect().top, tools = document.querySelector('.vway').getBoundingClientRect().bottom; "
                                           "return {together_px: Math.round(tools - top), screen_px: innerHeight, overflow: document.documentElement.scrollWidth > innerWidth}; })()")
                            record_check('build: a second visit held sideways resumes the same moment of a repair after a reload, picture and controls on one screen', bool(again)
                                         and back_at == left_at and left_at['scenario'] == 'repair' and fits['together_px'] <= fits['screen_px'] and not fits['overflow'],
                                         left_at=left_at, back_at=back_at, **fits)
                            page.send('Emulation.setDeviceMetricsOverride', upright)
                            # The trainee's way on from there (#201): joining keeps the place, the airlock ends the lunar parts, and the way aboard
                            # opens the walk's start page with the first shift put forward and no game file requested
                            route = "JSON.parse(localStorage.getItem('wayfarer-trainee') || 'null')"
                            unasked = page.js(route)
                            page.js("document.querySelector('#vroute [data-route=join]').click()"); joined = page.js(route)
                            page.js("document.querySelectorAll('#vstops button')[12].click()"); aboard = page.js(route)
                            page.js("document.querySelector('#vscan a.button').click()")
                            opened = page.wait("location.pathname.endsWith('/interior/') && !!document.querySelector('#route .route-at')", 60)
                            start = page.js("(() => ({forward: document.querySelector('#start')?.dataset.goOn ?? '', overflow: document.documentElement.scrollWidth > innerWidth, "
                                            "game: performance.getEntriesByType('resource').filter(r => /[.](wasm|pck)$/.test(r.name)).length}))()") if opened else None
                            page.screenshot(out / 'phone_trainee_aboard.png')
                            page.js("localStorage.removeItem('wayfarer-trainee')")
                            record_check('build: a trainee joins at Luna Yard, keeps the place and is led aboard to the first shift, no game file yet', unasked is None and bool(joined) and joined['at'] == 'yard'
                                         and aboard['at'] == 'inspection' and bool(start) and start == {'forward': '#interior-shift', 'overflow': False, 'game': 0},
                                         unasked=unasked, joined=joined, aboard=aboard, start=start)
                            page.js('history.back()')
                            if page.wait('!!(window.buildSeq && window.buildSeq.visit() && window.buildSeq.visit().live)', 300):
                                check_fixture_in_service(page, out, record_check, url)
                            else:
                                record_check('build: going back from the walk returns to the visit', False)
                        else:
                            record_check('build: the visit to Luna Yard opens on the loaded ship', False)
                    else:
                        record_check('build: the 3D build sequence loads on the phone', False)
            # Experience · High-G flight: the page's coupled model reproduces the study's scripted runs (lab/studies/fortress-flight), and a
            # visitor flight on the phone ends as the study says: a natural pilot cannot extend the burn at 10 G, the full Burn Stack can
            if 'engineering/flight/index.html' in release.get('files', {}):
                open_full_lab(page, url + 'engineering/flight/')
                if page.wait('!!(window.__flight && window.__flight.ready)', 120):
                    fm = page.js("(() => { const M = window.__flight; return M.data.runs.map(x => { const j = M.runCase(x.config, x.mods, x.posture, x.plan); "
                                 "return [x.config + ' ' + x.mods.length + ' ' + x.posture + ' ' + x.plan, Math.abs(j.y_cross_km - x.y_cross_km) < 0.05 && j.extended === x.pilot_extended && j.guardian === x.guardian]; }); })()")
                    record_check('high-g flight: the page model reproduces the study runs', bool(fm) and all(ok for _, ok in fm), points=fm)
                    res = {}
                    for body in ('natural', 'stack'):
                        page.js(f"document.querySelector('#f-body').value = '{body}'; document.querySelector('#f-go').click(); window.__flight.decide('emergency');")
                        page.js("(() => { const F = window.__flight; while (F.ui.run.sh.t < 106) F.advance(0.1); const b = document.querySelector('#f-extend'); if (b && !b.disabled) b.click(); "
                                "while (!F.ui.run.done) F.advance(0.1); })()")
                        time.sleep(1); page.screenshot(out / f'flight_{body}.png')
                        res[body] = page.js("(() => { const R = window.__flight.ui.run; return {extended: R.extended, guardian: R.guardian, y_km: R.yCross / 1e3, "
                                            "overflow: document.documentElement.scrollWidth > innerWidth}; })()")
                    ok = bool(res.get('natural')) and bool(res.get('stack')) and not res['natural']['extended'] and res['natural']['guardian'] and res['stack']['extended'] \
                        and res['stack']['y_km'] > res['natural']['y_km'] and not res['natural']['overflow']
                    record_check('high-g flight: a natural pilot cannot extend the 10 G burn and the flight computer holds the plan, the Burn Stack pilot extends it, no overflow', ok, **res)
                else:
                    record_check('high-g flight: the page starts', False)
            # Experience · The Burn: the chapter runs end to end on the phone (station, limit, anatomy, Breath Mod, second run), the
            # Breath Mod moves the limit from breathing to another system, nothing overflows; screenshots are kept as visual evidence
            if 'engineering/burn/index.html' in release.get('files', {}):
                open_full_lab(page, url + 'engineering/burn/')
                if page.wait('!!(window.__burn && window.__burn.ready)', 120) and not page.js('window.__burn.failed || null'):
                    page.wait('!!(window.__burn.station && window.__burn.station.pano)', 30)
                    record_check('the burn: the station room is the berth sector rendered from the saved ship', bool(page.js('!!(window.__burn.station && window.__burn.station.pano)')))
                    page.js("window.__burn.startRun(false)"); time.sleep(6); page.screenshot(out / 'burn_1_station.png')
                    page.js("window.__burn.skip()"); time.sleep(1); page.screenshot(out / 'burn_2_limit.png')
                    page.js("window.__burn.toAnatomy(); window.__burn.ui.anat.goal = 6"); time.sleep(5); page.screenshot(out / 'burn_3_anatomy.png')
                    page.js("document.querySelector('#a-views button[value=slice]').click()"); time.sleep(3); page.screenshot(out / 'burn_3b_slice.png')
                    page.js("document.querySelector('#a-views button[value=side]').click()"); time.sleep(2)
                    page.js("window.__burn.toDiscovery(); window.__burn.fit()"); time.sleep(3); page.screenshot(out / 'burn_4_breath_mod.png')
                    page.js("window.__burn.startRun(true)"); time.sleep(2); page.js("window.__burn.skip()"); time.sleep(1); page.screenshot(out / 'burn_5_compare.png')
                    st = page.js("(() => { const r = window.__burn.ui.results; return {natural_s: r.first && r.first.t, natural_why: r.first && r.first.why, "
                                 "breath_s: r.second && r.second.t, breath_why: r.second && r.second.why, overflow: document.documentElement.scrollWidth > innerWidth}; })()")
                    record_check('the burn: a natural human stops on breathing, the Breath Mod moves the limit to another system, no horizontal overflow',
                                 bool(st) and st['natural_why'] == 'breath' and st['breath_why'] != 'breath' and st['breath_s'] > 3 * st['natural_s'] and not st['overflow'], **(st or {}))
                    # chapter 2: sitting up at 4.5 G sight closes within seconds while the crew member stays conscious; the Burn Heart keeps it
                    page.js("window.__burn.chapter('heart'); window.__burn.startRun(false)"); time.sleep(1); page.js("window.__burn.skip()"); time.sleep(1)
                    page.js("window.__burn.toAnatomy(); window.__burn.ui.anat.goal = 4.5"); time.sleep(5); page.screenshot(out / 'burn_6_heart_column.png')
                    page.js("window.__burn.toDiscovery(); window.__burn.fit()"); time.sleep(3); page.screenshot(out / 'burn_7_burn_heart.png')
                    page.js("window.__burn.startRun(true)"); time.sleep(2); page.js("window.__burn.skip()"); time.sleep(1); page.screenshot(out / 'burn_8_heart_compare.png')
                    h2 = page.js("(() => { const r = window.__burn.ui.results; return {first_s: r.first && r.first.t, first_vision: r.first && r.first.vision, second_s: r.second && r.second.t, "
                                 "second_vision: r.second && r.second.vision, second_why: r.second && r.second.why, overflow: document.documentElement.scrollWidth > innerWidth}; })()")
                    # vision is what stops the first run: it falls to the 0.5 working threshold (since the FX-M4 refit the slower, stronger reflex starts
                    # to bring sight back in the run's last step, so the value at the stop sits on the threshold, not below it)
                    record_check('the burn, chapter 2: sitting up at 4.5 G sight closes within seconds, the Burn Heart keeps it, no horizontal overflow',
                                 bool(h2) and h2['first_s'] < 30 and h2['first_vision'] < 0.52 and h2['second_vision'] > 0.9 and h2['second_s'] > 5 * h2['first_s'] and not h2['overflow'], **(h2 or {}))
                    # chapters 3 to 7: the run before each Burnmod stops on the limit that Burnmod then moves (3 to 5 by their own body system)
                    for ch, shot, own, gain in (('vascular', 'burn_9_vascular.png', True, 1.3), ('web', 'burn_10_web.png', True, 1.3), ('bone', 'burn_11_bone.png', True, 1.3),
                                                ('metabolic', 'burn_12_deep_blood.png', False, 2.5), ('neural', 'burn_13_cradle.png', False, 5)):
                        page.js(f"window.__burn.chapter('{ch}'); window.__burn.startRun(false)"); time.sleep(1); page.js("window.__burn.skip()"); time.sleep(1)
                        page.js("window.__burn.toAnatomy(); window.__burn.toDiscovery(); window.__burn.fit()"); time.sleep(3); page.screenshot(out / shot)
                        page.js("window.__burn.startRun(true)"); time.sleep(1); page.js("window.__burn.skip()"); time.sleep(1)
                        hc = page.js("(() => { const r = window.__burn.ui.results; return {first_s: r.first && r.first.t, first_why: r.first && r.first.why, second_s: r.second && r.second.t, "
                                     "second_why: r.second && r.second.why, overflow: document.documentElement.scrollWidth > innerWidth}; })()")
                        record_check(f'the burn, chapter {ch}: the Burnmod moves the limit of the run before it, no horizontal overflow',
                                     bool(hc) and (not own or (hc['first_why'] == ch and hc['second_why'] != ch)) and hc['second_s'] > gain * hc['first_s'] and not hc['overflow'], **(hc or {}))
                    # the closing page: all seven on one body, one row per chapter, the stack above the natural body
                    page.js("document.querySelector('#b-stack').click()"); time.sleep(4); page.screenshot(out / 'burn_14_stack.png')
                    sk = page.js("(() => ({stage: window.__burn.ui.stage, rows: document.querySelectorAll('#b-compare tbody tr').length, mods: window.__burn.ui.mods.length, "
                                 "overflow: document.documentElement.scrollWidth > innerWidth}))()")
                    record_check('the burn, closing page: all seven Burnmods on one body, one row per chapter, no horizontal overflow',
                                 bool(sk) and sk['stage'] == 'stack' and sk['rows'] == 7 and sk['mods'] == 7 and not sk['overflow'], **(sk or {}))
                else:
                    record_check('the burn: the 3D chapter starts', False)
            # Engineering · Fusion engine, on the phone: the page ledger reproduces the study's check points
            # (lab/studies/selective-fusion, written into fusion.json), nothing overflows in the narrow budget view
            if 'engineering/fusion/index.html' in release.get('files', {}):
                page.send('Page.navigate', {'url': url + 'engineering/fusion/#budget'})
                if page.wait('!!(window.__fusion && window.__fusion.ready)', 120):
                    mirror = page.js("(() => window.__fusion.data.checks.map(c => { const o = window.__fusion.evaluate(c.key, c.exposure); "
                                     "return [c.key, o.sustains === c.ledger.sustains && Math.abs(o.thrust - c.ledger.thrust) < 1e-4 "
                                     "&& Math.abs(o.heat - c.ledger.heat) < 1e-4]; }))()")
                    record_check('fusion: the page ledger reproduces the study check points', bool(mirror) and all(ok for _, ok in mirror),
                                 points=mirror)
                    st = page.js("({ready: window.__fusion.ready, overflow: document.documentElement.scrollWidth > innerWidth, "
                                 "verdict: document.getElementById('verdict').textContent})")
                    record_check('fusion: the budget view reports a verdict, no horizontal overflow', bool(st['verdict']) and not st['overflow'], **st)
                    page.screenshot(out / 'phone_fusion.png')
                else:
                    record_check('fusion: the page starts', False)
            # Simulations · Fusion Ignition, on the phone: every chapter and stage opens without horizontal overflow, the 3D engine loads, and the
            # Experiment readout computes the same coupled pulse as the study's ledger (lab/studies/fusion-ignition/ledger.py): thrust and heat
            # ratio agree, and the heat stays above the radiator share (no hidden closure)
            if 'engineering/fusion-ignition/index.html' in release.get('files', {}):
                page.send('Page.navigate', {'url': url + 'engineering/fusion-ignition/?autostart'})
                if page.wait('!!(window.__fi && window.__fi.ready)', 180):
                    stages = page.js("(() => [...document.querySelectorAll('.fi-stages [role=tab]')].map(t => { t.click(); "
                                     "return [window.__fi.stage, document.documentElement.scrollWidth > innerWidth]; }))()")
                    page.frames(4)
                    st = page.js("({over: window.__fi.lab && window.__fi.lab.heat_over, want: window.__fi.data.heat_over, "
                                 "thrust: window.__fi.lab && window.__fi.lab.thrust_N, thrust_want: window.__fi.data.thrust_N})")
                    chapters = page.js("document.querySelectorAll('.fi-chapters [role=tab]').length")
                    record_check('fusion ignition: six chapters and twenty-four stages open on the phone without horizontal overflow',
                                 chapters == 6 and len(stages or []) == 24 and len({s for s, _ in stages}) == 24 and not any(o for _, o in stages),
                                 chapters=chapters, stages=stages)
                    record_check('fusion ignition: the Experiment readout matches the study and stays above the radiator share',
                                 bool(st['over']) and st['over'] > 1 and abs(st['over'] / st['want'] - 1) < 1e-6
                                 and bool(st['thrust']) and abs(st['thrust'] / st['thrust_want'] - 1) < 1e-6, **st)
                    page.screenshot(out / 'phone_fusion_ignition.png')
                else:
                    record_check('fusion ignition: the page starts', False)
    except SystemExit:
        pass
    except Exception as error:      # a browser session failure is a failed check with Chrome's own last words
        log.flush()
        record_check('browser session', False, error=repr(error), chrome_log=(out / 'chrome.log').read_text(errors='replace').splitlines()[-8:])
    finally:
        chrome.close()
        shutil.rmtree(profile, ignore_errors=True)
        log.close()


OPTIONAL_PARTS = ('training', 'training-scripted')   # on request only (not in CI): the SYS-001 / DS-1 trainings, see run_training


def record_release(site, release, results, metrics, version):
    """Writes the summary and metrics into the site's release.json (tests)."""
    group = lambda prefix: [r for r in results if r['check'].split(':')[0] in prefix]
    summary = lambda rs: rs and {'result': 'PASS' if all(r['ok'] for r in rs) else 'FAIL', 'passed': sum(r['ok'] for r in rs),
                                 'total': len(rs), 'failed': [r['check'] for r in rs if not r['ok']], 'browser': version}
    release['tests'] = {'viewer': summary(group(('viewer', 'phone'))), 'isolation': summary(group(('start', 'play launcher', 'switching'))),
                        'play': summary(group(('play',))), 'touch': summary(group(('touch',))), 'all': summary(results), 'metrics': metrics}
    equivalence = [r for r in results if r['check'].startswith('play: the walk check')]
    if equivalence:
        eq = metrics.get('equivalence') or {}
        release['tests']['equivalence'] = {
            'result': 'PASS' if all(r['ok'] for r in equivalence) else 'FAIL',
            'note': f"browser vs native on the same package: the walk check at a fixed 60 fps, {(eq.get('web') or {}).get('physics_frames', '-')} "
                    f"physics frames in the browser vs {(eq.get('native') or {}).get('physics_frames', '-')} natively, same result and milestones"}
    (site / 'release.json').write_text(json.dumps(release, separators=(',', ':')) + '\n')


def merge(site, part_dirs, out, record=False):
    """One report from the parts' check.json (CI runs each part on its own runner against the same site); a part without a report,
    or with one for another release, fails. record: write it into the site's release.json, as a single run would."""
    release = json.loads((site / 'release.json').read_text())
    results, metrics, browsers, renderers, seconds, parts = [], {}, [], [], {}, []
    for d in part_dirs:
        try:
            rep = json.loads((d / 'check.json').read_text())
        except (OSError, ValueError):
            rep = {'checks': [{'check': f'browser check part {d.name}: reported', 'ok': False}]}
        if rep.get('git_revision', release['git_revision']) != release['git_revision']:
            rep['checks'] = [{'check': f'browser check part {d.name}: same release', 'ok': False, 'git_revision': rep.get('git_revision')}]
        results += rep['checks']
        metrics.update(rep.get('metrics') or {})
        browsers += [rep['browser']] if rep.get('browser') and rep['browser'] not in browsers else []
        renderers += [r for r in rep.get('renderer', '').split('; ') if r and r not in renderers]
        seconds[d.name] = rep.get('seconds')
        parts += rep.get('parts', [])
    version = ', '.join(browsers)
    report = {'result': 'PASS' if results and all(r['ok'] for r in results) else 'FAIL', 'browser': version,
              'renderer': '; '.join(renderers), 'url': BASE, 'git_revision': release['git_revision'],
              'release': release['release'], 'parts': parts, 'part_seconds': seconds, 'metrics': metrics, 'checks': results}
    out.mkdir(parents=True, exist_ok=True)
    (out / 'check.json').write_text(json.dumps(report, indent=2) + '\n')
    if record:
        record_release(site, release, results, metrics, version)
    return report


def check(site, out, binary, sandbox=True, record=False, play_seconds=900, live=None, recording=True, touch=True, parts=PARTS,
          frame_shell=None, training_names=None, rotate=False, desktop=(1280, 720), webgl='auto'):
    """site: the local site directory, or None with live=<deployed URL ending in />, which reads release.json from there.
    parts: the sessions to run (PARTS); each part's check.json can be merged later (merge)."""
    out.mkdir(parents=True, exist_ok=True)
    webgl_choice.update(wanted=webgl, sandbox=sandbox)
    if live:
        fetch = lambda path: json.loads(urllib.request.urlopen(urllib.request.Request(live + path, headers={'Cache-Control': 'no-cache'}),
                                                               timeout=60).read())
        release, build, server, url = fetch('release.json'), fetch('viewer/build.json'), None, live
    else:
        release = json.loads((site / 'release.json').read_text())
        build = json.loads((site / 'viewer/build.json').read_text())
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Site, directory=str(site)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}' + BASE
    play_release = release['experiences'].get('play')
    results, metrics = [], {}

    def record_check(name, ok, **detail):
        results.append({'check': name, 'ok': bool(ok), **detail})
        print(('PASS ' if ok else 'FAIL ') + name, json.dumps(detail) if detail else '', flush=True)
        if os.environ.get('GITHUB_ACTIONS') and not ok:
            print(f'::error title=web check::{name} {json.dumps(detail)}'.replace('\n', ' '), flush=True)     # public run annotation

    legs = tuple(dict.fromkeys(leg for k in parts for leg in ({'equivalence': EQUIVALENCE_LEGS} | EQUIVALENCE_SHARDS).get(k, ())))
    equivalence = bool(legs) and recording
    side_parts = [k for k in ('walk',) if touch and k in parts]
    # The side browser runs the equivalence session and then the touch journey and the touch walk (at most two browsers share a
    # runner with the main walk; CI runs each part on its own runner and merges them, --part and --merge).
    def side_work():
        if equivalence:
            run_equivalence(url, play_release, binary, sandbox, out, play_seconds, record_check, metrics, frame_shell, legs)
        if 'walk' in side_parts:
            run_touch_walk(url, play_release, binary, sandbox, out, record_check, metrics)
    side = threading.Thread(target=side_work) if play_release and (equivalence or side_parts) else None
    t0 = time.monotonic()
    if side:
        side.start()
    try:
        shards = {'main': MAIN_SECTIONS} | (MAIN_SHARDS if live else SITE_SHARDS)
        sections = tuple(dict.fromkeys(x for k in parts for x in shards.get(k, ())))
        if sections:
            run_main(url, release, build, binary, sandbox, out, record_check, metrics, sections)
        if 'training' in parts and play_release:
            run_training(url, play_release, binary, sandbox, out, record_check, metrics, names=training_names, desktop=desktop)
            if touch:
                run_training(url, play_release, binary, sandbox, out, record_check, metrics, touch=True, names=training_names)
            if rotate:
                run_training(url, play_release, binary, sandbox, out, record_check, metrics, touch=True, rotate=True, names=training_names)
        if 'training-scripted' in parts and play_release:
            run_training(url, play_release, binary, sandbox, out, record_check, metrics, scripted=True, names=training_names)
    finally:
        if side:
            side.join()
        if server:
            server.shutdown()
    version = subprocess.run([binary, '--version'], capture_output=True, text=True).stdout.strip()
    report = {'result': 'PASS' if results and all(r['ok'] for r in results) else 'FAIL', 'browser': version,
              'renderer': '; '.join(f'{webgl_label(b)}, headless' for b in webgl_backend),
              'url': live or BASE, 'git_revision': release['git_revision'],
              'release': release['release'], 'parts': list(parts), 'seconds': round(time.monotonic() - t0), 'metrics': metrics, 'checks': results}
    (out / 'check.json').write_text(json.dumps(report, indent=2) + '\n')
    if record and not live:
        record_release(site, release, results, metrics, version)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('site', type=Path, nargs='?', help='local site directory (omit with --live)')
    parser.add_argument('--live', help='check the deployed site at this URL (ending in /) instead of a local directory')
    parser.add_argument('--no-recording', action='store_true', help='skip the browser-vs-native walk check')
    parser.add_argument('--no-touch', action='store_true', help='skip the emulated-phone touch journey')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--chrome', default=os.environ.get('CHROME', 'google-chrome'))
    parser.add_argument('--no-sandbox', action='store_true', help="disposable CI VMs whose AppArmor blocks Chrome's namespace sandbox")
    parser.add_argument('--record', action='store_true', help="write the results into the site's release.json (tests)")
    parser.add_argument('--play-seconds', type=int, default=900, help='time allowed for the browser walk check')
    parser.add_argument('--part', action='append', choices=PARTS + tuple(MAIN_SHARDS) + tuple(EQUIVALENCE_SHARDS) + OPTIONAL_PARTS,
                        help='run only this part (repeatable; default main, equivalence, walk; CI splits main into main-viewer and main-play); training: the systems proof and the '
                             'Deadship tutorial answered by real keys and touch; training-scripted: their scripted checks in the browser')
    parser.add_argument('--rotate', action='store_true', help='with training: also a phone that turns from landscape to portrait mid-run')
    parser.add_argument('--desktop', default='1280x720', help='with training: the desktop viewport of the keyboard run, WxH (default 1280x720)')
    parser.add_argument('--training', action='append', choices=[t[0] for t in TRAINING], help='with training or training-scripted: only these trainings')
    parser.add_argument('--frame-shell', type=Path, help='Chrome headless shell binary: run the equivalence part there with frames on demand '
                        '(begin-frame control) instead of in real time; same checks, same frames')
    parser.add_argument('--webgl', choices=('auto', *WEBGL_SWITCHES), default=os.environ.get('WAYFARER_WEBGL', 'auto'),
                        help='software WebGL backend (auto: the first of %s that draws WebGL 2)' % ', '.join(WEBGL_PREFERENCE))
    parser.add_argument('--merge', type=Path, nargs='+', metavar='DIR', help="merge these parts' check.json into --out (with --record, into the site)")
    args = parser.parse_args()
    if args.merge:
        report = merge(args.site.resolve(), [d.resolve() for d in args.merge], args.out.resolve(), record=args.record)
    else:
        report = check(args.site and args.site.resolve(), args.out.resolve(), args.chrome, sandbox=not args.no_sandbox, record=args.record,
                       play_seconds=args.play_seconds, live=args.live, recording=not args.no_recording, touch=not args.no_touch,
                       parts=tuple(args.part or PARTS), frame_shell=args.frame_shell and str(args.frame_shell.resolve()),
                       training_names=args.training, rotate=args.rotate, desktop=tuple(int(v) for v in args.desktop.split('x')), webgl=args.webgl)
    print(report['result'], f"{sum(r['ok'] for r in report['checks'])}/{len(report['checks'])} checks")
    if os.environ.get('GITHUB_ACTIONS'):
        loads = {r['check']: r.get('seconds') for r in report['checks'] if 'seconds' in r}
        frame_rates = {k: (report['metrics'].get(k) or {}).get('raf') for k in ('viewer', 'play') if (report['metrics'].get(k) or {}).get('raf')}
        print(f"::notice title=web check::{report['result']} {sum(r['ok'] for r in report['checks'])}/{len(report['checks'])}; {report['browser']}; {report['renderer']}; "
              f"load s {loads}; frames/s {frame_rates}")
    sys.exit(report['result'] != 'PASS')
