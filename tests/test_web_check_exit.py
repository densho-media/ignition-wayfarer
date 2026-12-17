import functools
import http.server
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import web_check  # noqa: E402

CHROME = next((b for b in (os.environ.get('WF_CHROME'), shutil.which('google-chrome'), shutil.which('chromium')) if b), None)
NAVIGATION_LATENCY_S = 0.1
FRAGMENT_TERMS = 150

GPU_BOUND_WALK = """<!doctype html><meta name=viewport content="width=device-width"><body style="margin:0">
<canvas id=c style="width:100vw;height:100vh"></canvas>
<a id="exit" href="{exit_href}" style="position:fixed;top:8px;left:8px;min-width:44px;min-height:44px;display:inline-flex">Exit</a>
<script>
const c = document.getElementById('c'); c.width = innerWidth * devicePixelRatio; c.height = innerHeight * devicePixelRatio;
const gl = c.getContext('webgl2'), program = gl.createProgram();
for (const [kind, source] of [[gl.VERTEX_SHADER, `#version 300 es
in vec2 a; void main() {{ gl_Position = vec4(a, 0, 1); }}`], [gl.FRAGMENT_SHADER, `#version 300 es
precision highp float; out vec4 o; uniform float t;
void main() {{ float v = 0.; for (int i = 0; i < {terms}; i++) v += sin(gl_FragCoord.x * 0.01 + float(i) + t); o = vec4(fract(v), 0., 0., 1.); }}`]]) {{
  const shader = gl.createShader(kind); gl.shaderSource(shader, source); gl.compileShader(shader); gl.attachShader(program, shader);
}}
gl.linkProgram(program); gl.useProgram(program);
gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
const t = gl.getUniformLocation(program, 't');
const draw = now => {{ gl.uniform1f(t, now); gl.drawArrays(gl.TRIANGLES, 0, 3); requestAnimationFrame(draw); }};
requestAnimationFrame(draw);
</script>"""
LAUNCHER = '<!doctype html><title>launcher</title><nav id="wos-bar"><div class="wos-nav">ship line</div></nav>'
NOT_THE_LAUNCHER = '<!doctype html><title>elsewhere</title>'


class LatentSite(http.server.SimpleHTTPRequestHandler):
    """Serves the fixture with a network round trip on every page the walk leaves for, as the live Pages site has."""

    def log_message(self, *args):
        pass

    def do_GET(self):
        if not self.path.startswith('/play'):
            time.sleep(NAVIGATION_LATENCY_S)
        super().do_GET()


@unittest.skipUnless(CHROME, 'needs Chrome or Chromium')
class ExitTapTest(unittest.TestCase):
    """#132: the phone walk's Exit tap against a GPU-bound page whose frames take a large fraction of a second, as the software-
    rendered walk's do, and a launcher one network round trip away."""

    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(prefix='wf-exit-tap-'))
        for name, body in (('play', GPU_BOUND_WALK.format(exit_href='../interior/', terms=FRAGMENT_TERMS)),
                           ('play-astray', GPU_BOUND_WALK.format(exit_href='../elsewhere/', terms=FRAGMENT_TERMS)),
                           ('interior', LAUNCHER), ('elsewhere', NOT_THE_LAUNCHER)):
            (cls.root / name).mkdir()
            (cls.root / name / 'index.html').write_text(body)
        (cls.root / 'favicon.ico').write_bytes(b'')
        cls.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(LatentSite, directory=str(cls.root)))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f'http://127.0.0.1:{cls.server.server_port}/'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        shutil.rmtree(cls.root, ignore_errors=True)

    def setUp(self):
        self.profile = tempfile.mkdtemp(prefix='wf-exit-tap-profile-')
        self.log = open(os.devnull, 'w')
        self.chrome = web_check.Chrome(CHROME, self.profile, self.log, sandbox=False)
        self.traffic = web_check.Traffic(self.chrome)
        self.page = web_check.Page(self.chrome)
        self.chrome.send('Target.setDiscoverTargets', {'discover': True})
        self.page.send('Emulation.setDeviceMetricsOverride', {'width': 844, 'height': 390, 'deviceScaleFactor': 3, 'mobile': True})
        self.page.send('Emulation.setTouchEmulationEnabled', {'enabled': True, 'maxTouchPoints': 5})
        self.checks = []

    def tearDown(self):
        self.chrome.close()
        self.log.close()
        shutil.rmtree(self.profile, ignore_errors=True)

    def open(self, page, ready='#exit'):
        self.page.send('Page.navigate', {'url': self.url + page + '/'})
        self.assertTrue(self.page.wait(f"!!document.querySelector('{ready}')", 60))

    def tap_at(self, at, navigates=False):
        self.page.touch('touchStart', [at])
        self.page.frames(2)
        self.page.touch('touchEnd', [])
        if not navigates:
            self.page.frames(2)

    def record_check(self, name, ok, **detail):
        self.checks.append((name, bool(ok), detail))

    def test_repeated_exit_taps_reach_the_launcher(self):
        for _ in range(3):
            self.open('play')
            web_check.leave_by_exit(self.page, self.tap_at, self.record_check)
        self.assertEqual([ok for _, ok, _ in self.checks], [True] * 3, self.checks)

    def test_exit_that_misses_the_launcher_still_fails(self):
        self.open('play-astray')
        web_check.leave_by_exit(self.page, self.tap_at, self.record_check, timeout=10)
        (name, ok, detail), = self.checks
        self.assertFalse(ok, detail)

    def test_lost_session_names_a_crashed_renderer(self):
        self.open('interior', ready='#wos-bar')
        try:
            self.page.send('Page.crash', timeout=2)
        except (RuntimeError, TimeoutError):
            pass
        time.sleep(1)
        lost = web_check.lost_session(self.chrome, self.traffic, 'helm: back at the helm')
        self.assertTrue(lost['browser_alive'], lost)
        self.assertTrue(lost['renderer_crashed'], lost)
        self.assertEqual(lost['after'], 'helm: back at the helm')

    def test_lost_session_names_an_exited_browser(self):
        self.open('interior', ready='#wos-bar')
        self.chrome.process.kill()
        self.chrome.process.wait()
        lost = web_check.lost_session(self.chrome, self.traffic, None)
        self.assertFalse(lost['browser_alive'], lost)
        self.assertEqual(lost['pages'], [])


if __name__ == '__main__':
    unittest.main()
