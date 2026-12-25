"""The play page's shell (web/play/shell.html) alone in a browser, with a stand-in for the Godot engine: what a change of perspective
downloads and when, a visitor who stays, a lost connection, a release replaced during the visit, and the packs fetched ahead."""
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
  preloadFile(url, path) { return fetch(url).then(r => r.arrayBuffer()).then(b => this.copyToFS(path, b)); }
  copyToFS(path, buffer) { (window.files ??= {})[path] = buffer.byteLength; }
  start() { return Promise.resolve(); }
  startGame() { return this.start(); }
};"""
AHEAD_ASKED = "performance.getEntriesByName(new URL('eva-1.pck', location.href).href).length > 0"
METERED = "Object.defineProperty(navigator, 'connection', { value: { saveData: true } });"
GOING = "!document.getElementById('going').hidden"
LOSE_GRAPHICS = "document.getElementById('canvas').dispatchEvent(new Event('webglcontextlost', { cancelable: true }))"
FAILED = "document.getElementById('status').classList.contains('error')"


def play_page(ahead_after_ms):
    shell = (ROOT / 'web/play/shell.html').read_text()
    config = {'fileSizes': {FILES[name]: size for name, size in PACK_BYTES.items()}}
    for old, new in ((SHELL_PACKS, 'const WAYFARER_PACKS = ' + json.dumps({'files': FILES, 'needs': PACK_NEEDS}) + ';'),
                     ('$GODOT_CONFIG', json.dumps(config)), ('$GODOT_THREADS_ENABLED', 'false'), ('$GODOT_URL', 'engine.js'),
                     ('$GODOT_HEAD_INCLUDE', ''), (AHEAD_AFTER, f'AHEAD_AFTER_MS = {ahead_after_ms}')):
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
        for name, size in PACK_BYTES.items():
            (self.root / 'play' / FILES[name]).write_bytes(os.urandom(size))
        self.page = web_check.Page(self.chrome)
        self.page.send('Network.clearBrowserCache')

    def open_walk(self, ahead_after_ms=NEVER_MS):
        (self.root / 'play/walk.html').write_text(play_page(ahead_after_ms))
        self.mark = len(self.site.requests)
        self.page.send('Page.navigate', {'url': self.site.url + 'play/walk.html#interior'})
        self.assertTrue(self.page.wait("window.wayfarerPlay?.state === 'running'", 20))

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

    def test_a_damaged_download_is_not_put_into_the_game(self):
        self.open_walk()
        (self.root / 'play' / FILES['eva']).write_bytes(os.urandom(PACK_BYTES['eva'] // 2))
        self.go_outside()
        self.assertTrue(self.page.wait(FAILED, 20))
        self.assertNotIn(f"/tmp/wf_packs/{FILES['eva']}", self.page.js('Object.keys(window.files)'))


if __name__ == '__main__':
    unittest.main()
