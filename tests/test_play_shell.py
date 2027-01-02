"""The play page's shell (web/play/shell.html) alone in a browser, with a stand-in for the Godot engine: what a change of perspective
downloads and when, a visitor who stays, a lost connection at the start and during the visit, a release replaced meanwhile, the packs
fetched ahead, and the keys held when the page loses focus."""
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tests')]
import web_check  # noqa: E402
from launcher_site import PhoneNetworkSite  # noqa: E402
from web_play import PACK_NEEDS, SHELL_PACKS  # noqa: E402

CHROME = next((b for b in (os.environ.get('WF_CHROME'), shutil.which('google-chrome'), shutil.which('chromium')) if b), None)
PACK_BYTES = {'ship': 300_000, 'interior': 200_000, 'eva': 600_000}
FILES = {name: f'{name}-1.pck' for name in PACK_BYTES}
AHEAD_AFTER = 'AHEAD_AFTER_MS = 10000'
SOON_MS, NEVER_MS = 300, 3_600_000
SLOW_LINK_BYTES_S = 300_000
ENGINE = """window.Engine = class {
  static getMissingFeatures() { return []; }
  init(base) {
    return fetch(base + '.wasm').then(r => new Promise(done => {
      WebAssembly.instantiateStreaming(Promise.resolve(new Response(r.body)), {}).then(result => { window.instance = result.instance; done(); });
    }));
  }
  preloadFile(buffer, path) { this.copyToFS(path, buffer); }
  copyToFS(path, buffer) { (window.files ??= {})[path] = buffer.byteLength; }
  start({ args }) { window.startArgs = args; return Promise.resolve(); }
};"""
CORE_BYTES = 100_000
WASM_PADDING = 150_000


def leb128(n):
    return bytes([n & 0x7f | 0x80]) + leb128(n >> 7) if n > 0x7f else bytes([n])


def empty_wasm_module():
    section = b'\x01x' + os.urandom(WASM_PADDING)
    return b'\0asm\x01\0\0\0' + b'\0' + leb128(len(section)) + section


WASM = empty_wasm_module()
RETRY_AFTER = 'RETRY_AFTER_MS = [1000, 2000, 4000, 8000, 15000]'
STALLED_AFTER = 'STALLED_AFTER_MS = 30000'
RUNNING = "window.wayfarerPlay?.state === 'running'"
AHEAD_ASKED = "performance.getEntriesByName(new URL('eva-1.pck', location.href).href).length > 0"
METERED = "Object.defineProperty(navigator, 'connection', { value: { saveData: true } });"
GOING = "!document.getElementById('going').hidden"
LOSE_GRAPHICS = "document.getElementById('canvas').dispatchEvent(new Event('webglcontextlost', { cancelable: true }))"
FAILED = "document.getElementById('status').classList.contains('error')"


def play_page(ahead_after_ms, retry_after_ms=(100, 100, 100, 100, 100)):
    shell = (ROOT / 'web/play/shell.html').read_text()
    config = {'executable': 'engine', 'mainPack': 'core.pck',
              'fileSizes': {'engine.wasm': len(WASM), 'core.pck': CORE_BYTES, **{FILES[name]: size for name, size in PACK_BYTES.items()}}}
    for old, new in ((SHELL_PACKS, 'const WAYFARER_PACKS = ' + json.dumps({'files': FILES, 'needs': PACK_NEEDS}) + ';'),
                     ('$GODOT_CONFIG', json.dumps(config)), ('$GODOT_THREADS_ENABLED', 'false'), ('$GODOT_URL', 'engine.js'),
                     ('$GODOT_HEAD_INCLUDE', ''), (AHEAD_AFTER, f'AHEAD_AFTER_MS = {ahead_after_ms}'),
                     (RETRY_AFTER, f'RETRY_AFTER_MS = {list(retry_after_ms)}'), (STALLED_AFTER, 'STALLED_AFTER_MS = 700')):
        assert shell.count(old) == 1, old
        shell = shell.replace(old, new)
    return shell


@unittest.skipUnless(CHROME, 'needs Chrome or Chromium')
class PlayShellTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root, cls.profile = Path(tempfile.mkdtemp(prefix='wf-shell-')), tempfile.mkdtemp(prefix='wf-shell-profile-')
        for folder in ('play', 'interior', 'exterior'):
            (cls.root / folder).mkdir()
            (cls.root / folder / 'index.html').write_text(f'<!doctype html><title>{folder}</title>')
        (cls.root / 'play/engine.js').write_text(ENGINE)
        shutil.copy2(ROOT / 'web/play/visit.js', cls.root / 'play')
        (cls.root / 'play/engine.wasm').write_bytes(WASM)
        (cls.root / 'play/core.pck').write_bytes(os.urandom(CORE_BYTES))
        cls.site = PhoneNetworkSite(cls.root, round_trip_s=0.05)
        cls.log = open(os.devnull, 'w')
        cls.chrome = web_check.Chrome(CHROME, cls.profile, cls.log, sandbox=False)

    @classmethod
    def tearDownClass(cls):
        cls.chrome.close()
        cls.log.close()
        cls.site.close()
        shutil.rmtree(cls.root, ignore_errors=True)
        shutil.rmtree(cls.profile, ignore_errors=True)

    def setUp(self):
        self.site.offline, self.site.downlink_bytes_s = False, None
        self.site.breaks_half_way = self.site.stops_half_way = ()
        for name, size in PACK_BYTES.items():
            (self.root / 'play' / FILES[name]).write_bytes(os.urandom(size))
        self.page = web_check.Page(self.chrome)
        self.page.send('Network.clearBrowserCache')

    def press_start(self, ahead_after_ms=NEVER_MS, **waits):
        (self.root / 'play/walk.html').write_text(play_page(ahead_after_ms, **waits))
        self.mark = len(self.site.requests)
        self.page.send('Page.navigate', {'url': self.site.url + 'play/walk.html#interior'})

    def open_walk(self, ahead_after_ms=NEVER_MS):
        self.press_start(ahead_after_ms)
        self.assert_walk_started()

    def assert_walk_started(self):
        self.assertTrue(self.page.wait(RUNNING, 20), self.page.js("document.getElementById('detail').textContent"))
        self.assertTrue(self.page.js('window.instance instanceof WebAssembly.Instance'))
        for path, size in (('core.pck', CORE_BYTES), (f"/tmp/wf_packs/{FILES['ship']}", PACK_BYTES['ship'])):
            self.assertEqual(self.page.js(f"window.files['{path}']"), size)
        self.assertFalse(self.page.js(FAILED))

    def wait_until_asked_twice(self, file):
        for _ in range(100):
            if self.site.names_since(self.mark).count('play/' + file) >= 2:
                return
            time.sleep(0.05)
        self.fail(f'{file} was not asked for again')

    def go_outside(self):
        return self.page.js(f"window.wayfarerLeavingFor('exterior'); window.wayfarerPacks.get('eva'); {GOING}")

    def state(self):
        return str(self.page.js('window.wayfarerPacks.state.eva'))

    def assert_eva_ready(self):
        self.assertTrue(self.page.wait("String(window.wayfarerPacks.state.eva).startsWith('ready')", 20), self.state())
        self.assertEqual(self.page.js(f"window.files['/tmp/wf_packs/{FILES['eva']}']"), PACK_BYTES['eva'])

    def eva_requests(self):
        return self.site.names_since(self.mark).count('play/' + FILES['eva'])

    def wait_for_eva_request(self):
        for _ in range(100):
            if self.eva_requests() or self.page.js(AHEAD_ASKED):
                return
            time.sleep(0.05)
        self.fail('nothing was fetched ahead')

    def test_a_start_download_that_breaks_part_way_is_repeated(self):
        for file in ('engine.wasm', 'core.pck', FILES['ship']):
            with self.subTest(file):
                self.page.send('Page.navigate', {'url': 'about:blank'})
                self.page.send('Network.clearBrowserCache')
                self.site.breaks_half_way = (file,)
                self.press_start()
                self.wait_until_asked_twice(file)
                self.site.breaks_half_way = ()
                self.assert_walk_started()

    def test_a_start_download_that_stops_arriving_is_repeated(self):
        self.site.stops_half_way = (FILES['ship'],)
        self.press_start()
        self.wait_until_asked_twice(FILES['ship'])
        self.site.stops_half_way = ()
        self.assert_walk_started()

    def test_a_lasting_failure_at_the_start_ends_in_a_message_and_retry_goes_on(self):
        self.site.breaks_half_way = ('engine.wasm', FILES['ship'])
        self.press_start()
        self.assertTrue(self.page.wait(FAILED, 20))
        self.assertIn('did not download', self.page.js("document.getElementById('detail').textContent"))
        self.site.breaks_half_way = ()
        self.page.click(*self.page.centre_of('#retry'))
        self.assert_walk_started()

    def test_a_release_replaced_before_the_start_leads_to_the_new_one(self):
        (self.root / 'play' / FILES['ship']).unlink()
        self.press_start()
        self.assertTrue(self.page.wait(FAILED, 20))
        self.assertIn('newer version', self.page.js("document.getElementById('detail').textContent"))
        self.page.click(*self.page.centre_of('#retry'))
        self.assertTrue(self.page.wait("document.title === 'interior'", 10))

    def test_held_keys_are_let_go_when_the_page_loses_focus_or_is_hidden(self):
        self.open_walk()
        self.page.js("window.up = []; document.getElementById('canvas').addEventListener('keyup', e => window.up.push(e.code + ' ' + e.key))")
        press = "document.getElementById('canvas').dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyW', key: 'w', bubbles: true }));"
        leave = "dispatchEvent(new Event('blur'));"
        hide = "Object.defineProperty(document, 'hidden', { value: true, configurable: true }); document.dispatchEvent(new Event('visibilitychange'));"
        for go in (leave, hide):
            with self.subTest(go):
                self.assertEqual(self.page.js(f'window.up.length = 0; {press} {go} {go} window.up'), ['KeyW w'])

    def test_lost_graphics_offer_a_way_on_instead_of_the_engines_alert(self):
        self.open_walk()
        self.page.js(f"document.getElementById('canvas').addEventListener('webglcontextlost', () => window.engineAlerted = true); {LOSE_GRAPHICS}")
        self.assertTrue(self.page.js(FAILED))
        self.assertFalse(self.page.js('!!window.engineAlerted'))
        self.page.js("window.beforeReload = true; document.getElementById('retry').click()")
        self.assertTrue(self.page.wait("!window.beforeReload && window.wayfarerPlay?.state === 'running'", 20))
        self.assertFalse(self.page.js(FAILED))

    def test_a_visitor_who_leaves_sees_no_message_about_lost_graphics(self):
        self.open_walk()
        self.page.js(f"dispatchEvent(new PageTransitionEvent('pagehide')); {LOSE_GRAPHICS}")
        self.assertFalse(self.page.js(FAILED))

    def test_the_press_is_answered_at_once_and_the_answer_goes_when_the_scene_is_there(self):
        self.open_walk()
        self.assertTrue(self.go_outside())
        self.assert_eva_ready()
        self.assertTrue(self.page.js(GOING))
        self.page.js('window.wayfarerArrived()')
        self.assertTrue(self.page.wait('!(' + GOING + ')', 10))

    def test_the_other_perspectives_packs_come_ahead_once_and_are_not_put_into_the_game(self):
        self.open_walk(SOON_MS)
        self.wait_for_eva_request()
        time.sleep(1.0)
        self.assertEqual(self.state(), 'None')
        self.assertNotIn(f"/tmp/wf_packs/{FILES['eva']}", self.page.js('Object.keys(window.files)'))
        self.go_outside()
        self.assert_eva_ready()
        self.assertEqual(self.eva_requests(), 1)

    def test_a_press_during_the_fetch_ahead_joins_it(self):
        self.open_walk(SOON_MS)
        self.site.downlink_bytes_s = SLOW_LINK_BYTES_S
        self.wait_for_eva_request()
        self.go_outside()
        self.assert_eva_ready()
        self.assertEqual(self.eva_requests(), 1)

    def test_a_metered_link_fetches_nothing_ahead(self):
        self.page.send('Page.addScriptToEvaluateOnNewDocument', {'source': METERED})
        self.open_walk(SOON_MS)
        time.sleep(1.5)
        self.assertEqual(self.eva_requests(), 0)

    def test_the_sound_maker_comes_once_and_only_when_asked_for(self):
        (self.root / 'play/sound.js').write_text('window.soundMakers = (window.soundMakers || 0) + 1;')
        self.open_walk()
        self.assertNotIn('play/sound.js', self.site.names_since(self.mark))
        self.page.js('window.wayfarerLoadSound(); window.wayfarerLoadSound()')
        self.assertTrue(self.page.wait('window.soundMakers === 1', 20))
        self.page.js('window.wayfarerLoadSound()')
        self.assertEqual(self.site.names_since(self.mark).count('play/sound.js'), 1)

    def test_the_visitor_can_stay_and_go_later(self):
        self.open_walk()
        self.site.downlink_bytes_s = SLOW_LINK_BYTES_S
        self.go_outside()
        self.assertTrue(self.page.wait("/ of 0.6 MB/.test(document.getElementById('going').textContent)", 10))
        self.page.click(*self.page.centre_of('#stay'))
        self.assertEqual(self.state(), 'cancelled')
        self.assertFalse(self.page.js(GOING))
        time.sleep(2.5)
        self.assertEqual(self.state(), 'cancelled')
        self.site.downlink_bytes_s = None
        self.go_outside()
        self.assert_eva_ready()

    def test_a_lost_connection_keeps_the_visit_and_retry_goes_on(self):
        self.open_walk()
        self.site.offline = True
        self.go_outside()
        self.assertTrue(self.page.wait(FAILED, 20))
        self.site.offline = False
        self.page.click(*self.page.centre_of('#retry'))
        self.assert_eva_ready()
        self.assertFalse(self.page.js(FAILED))

    def test_staying_after_a_lost_connection_returns_to_the_scene(self):
        self.open_walk()
        self.site.offline = True
        self.go_outside()
        self.assertTrue(self.page.wait(FAILED, 20))
        time.sleep(0.5)
        self.page.click(*self.page.centre_of('#stay'))
        self.assertEqual(self.state(), 'cancelled')
        self.assertFalse(self.page.js(f"{FAILED} || {GOING} || !document.getElementById('status').hidden"))

    def test_a_release_replaced_during_the_visit_leads_to_the_new_one(self):
        self.open_walk()
        (self.root / 'play' / FILES['eva']).unlink()
        self.go_outside()
        self.assertTrue(self.page.wait(FAILED, 20))
        self.assertIn('newer version', self.page.js("document.getElementById('detail').textContent"))
        self.page.click(*self.page.centre_of('#retry'))
        self.assertTrue(self.page.wait("document.title === 'exterior'", 10))

    def keep_a_copy_from_the_release_before(self, file, size):
        now = (self.root / 'play' / file).read_bytes()
        (self.root / 'play' / file).write_bytes(os.urandom(size))
        self.page.send('Page.navigate', {'url': self.site.url + 'play/'})
        self.assertTrue(self.page.wait("document.title === 'play'", 10))
        self.assertEqual(self.page.js(f"fetch('{file}').then(r => r.arrayBuffer()).then(b => b.byteLength)"), size)
        (self.root / 'play' / file).write_bytes(now)

    def test_a_kept_copy_of_another_size_is_fetched_anew_at_the_start(self):
        for difference in (-2, 2):
            with self.subTest(difference):
                self.page.send('Network.clearBrowserCache')
                self.keep_a_copy_from_the_release_before(FILES['ship'], PACK_BYTES['ship'] + difference)
                self.press_start(retry_after_ms=(NEVER_MS,))
                self.assert_walk_started()
                self.assertEqual(self.site.names_since(self.mark).count('play/' + FILES['ship']), 1)

    def test_a_kept_copy_of_another_size_is_fetched_anew_during_the_visit(self):
        for ahead_after_ms in (NEVER_MS, SOON_MS):
            with self.subTest(ahead_after_ms):
                self.page.send('Network.clearBrowserCache')
                self.keep_a_copy_from_the_release_before(FILES['eva'], PACK_BYTES['eva'] - 2)
                self.open_walk(ahead_after_ms)
                if ahead_after_ms == SOON_MS:
                    self.wait_for_eva_request()
                self.go_outside()
                self.assert_eva_ready()
                self.assertFalse(self.page.js(FAILED))
                self.assertEqual(self.eva_requests(), 1)

    def test_a_pack_replaced_under_its_name_during_the_visit_leads_to_the_new_release(self):
        self.open_walk()
        (self.root / 'play' / FILES['eva']).write_bytes(os.urandom(PACK_BYTES['eva'] + 2))
        self.go_outside()
        self.assertTrue(self.page.wait(FAILED, 20))
        self.assertIn('newer version', self.page.js("document.getElementById('detail').textContent"))

    def test_a_damaged_download_is_not_put_into_the_game(self):
        self.open_walk()
        (self.root / 'play' / FILES['eva']).write_bytes(os.urandom(PACK_BYTES['eva'] // 2))
        self.go_outside()
        self.assertTrue(self.page.wait(FAILED, 20))
        self.assertNotIn(f"/tmp/wf_packs/{FILES['eva']}", self.page.js('Object.keys(window.files)'))


if __name__ == '__main__':
    unittest.main()
