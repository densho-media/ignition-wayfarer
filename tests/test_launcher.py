"""The click-to-load launcher (web/play/launch.js) alone in a browser, on a stand-in package: what it asks for and when, the deep
links of its start buttons, a press ahead of the network, a release replaced under it, and a lost connection."""
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tests')]
import web_check  # noqa: E402
from launcher_site import PAGES_MAX_AGE_S, PhoneNetworkSite  # noqa: E402

CHROME = next((b for b in (os.environ.get('WF_CHROME'), shutil.which('google-chrome'), shutil.which('chromium')) if b), None)
ROUND_TRIP_S = 0.15
ENGINE_BYTES = 3_000_000
LAUNCHER = """<!doctype html><title>launcher</title><p id=size></p><p id=cap></p>
<button id=start disabled>Tour</button><button data-start-hash="#interior-shift" disabled>Shift</button>
<button data-start-hash="#exterior-walkway" disabled>Boots</button><button data-start-hash="#helm" disabled>Helm</button>
<script>function wosNoPlay(why) { document.title = 'not in this release: ' + why; }</script>
<script src="../play/launch.js"></script><script>wayfarerLaunch({ hash: '#interior', touch: true });</script>"""
DOORS = """<!doctype html><title>doors</title><p class="scene-act"><a href="../interior/" data-door="#exterior">Go outside</a></p>
<script src="../play/launch.js"></script><script>wayfarerDoors(document.querySelectorAll('[data-door]'));</script>"""
GAME = """<!doctype html><title>game</title><script src="engine-%(release)s.js"></script><script>
const files = %(loads)s[/helm/.test(location.hash) ? 'helm' : /exterior/.test(location.hash) ? 'exterior' : 'interior'];
startEngine(files.slice(2));</script>"""
ENGINE = """window.startEngine = files => Promise.all(files.map(f => fetch(f).then(r => r.arrayBuffer())))
  .then(all => { window.gameBytes = all.map(b => b.byteLength); });"""
NO_WEBGL = "HTMLCanvasElement.prototype.getContext = () => null;"


def publish(play_dir, release):
    for old in (*play_dir.glob('walk-*'), *play_dir.glob('engine-*'), play_dir / 'play.json'):
        old.unlink(missing_ok=True)
    start = [f'walk-{release}.html', f'engine-{release}.js', f'engine-{release}.wasm', f'walk-{release}.pck']
    loads = {'interior': [*start, 'ship-1.pck', 'interior-1.pck'], 'exterior': [*start, 'ship-1.pck', 'eva-1.pck'], 'helm': [*start, 'ship-1.pck']}
    (play_dir / start[0]).write_text(GAME % {'release': release, 'loads': json.dumps(loads)})
    (play_dir / start[1]).write_text(ENGINE)
    for file in {f for files in loads.values() for f in files if f.endswith(('.wasm', '.pck'))}:
        (play_dir / file).write_bytes(os.urandom(ENGINE_BYTES if file.endswith('.wasm') else ENGINE_BYTES // 10))
    (play_dir / 'play.json').write_text(json.dumps({'entry': start[0], 'loads': loads, 'bytes': {f: (play_dir / f).stat().st_size for f in start}}))
    return loads


class UnservedRequestsTest(unittest.TestCase):
    LEFT_WAITING, SERVED = ('a.wasm', None, 0, None), ('a.wasm', 200, 9, None)

    def test_a_request_left_waiting_counts_only_when_the_file_is_served_later(self):
        self.assertEqual(web_check.unserved([self.LEFT_WAITING, self.SERVED]), [])
        for requests in ([self.LEFT_WAITING], [self.SERVED, self.LEFT_WAITING], [self.LEFT_WAITING, ('b.wasm', 200, 9, None)],
                         [self.LEFT_WAITING, ('a.wasm', 200, 9, 'net::ERR_ABORTED')]):
            with self.subTest(requests):
                self.assertIn(('a.wasm', None, None), web_check.unserved(requests))

    def test_a_failed_request_counts_even_when_the_file_is_served_later(self):
        for failed in (('a.wasm', 404, 0, None), ('a.wasm', None, 0, 'net::ERR_CACHE_MISS')):
            with self.subTest(failed):
                self.assertEqual(web_check.unserved([failed, self.SERVED]), [(failed[0], failed[1], failed[3])])


@unittest.skipUnless(CHROME, 'needs Chrome or Chromium')
class LauncherTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(prefix='wf-launcher-'))
        cls.profile = tempfile.mkdtemp(prefix='wf-launcher-profile-')
        for folder in ('play', 'interior', 'experience'):
            (cls.root / folder).mkdir()
        (cls.root / 'interior/index.html').write_text(LAUNCHER)
        (cls.root / 'experience/index.html').write_text(DOORS)
        shutil.copy2(ROOT / 'web/play/launch.js', cls.root / 'play/launch.js')
        cls.site = PhoneNetworkSite(cls.root, round_trip_s=ROUND_TRIP_S)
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
        self.site.offline, self.site.max_age_s = False, PAGES_MAX_AGE_S
        self.loads = publish(self.root / 'play', 'a')
        self.page = web_check.Page(self.chrome)
        self.page.send('Network.clearBrowserCache')
        self.page.send('Storage.clearDataForOrigin', {'origin': self.site.url.rstrip('/'), 'storageTypes': 'local_storage'})
        self.mark = len(self.site.requests)

    def open_launcher(self, until="document.getElementById('size').textContent.match(/MB|on this device/)"):
        self.page.send('Page.navigate', {'url': self.site.url + 'interior/'})
        self.assertTrue(self.page.wait(until, 20), self.size())

    def size(self):
        return self.page.js("document.getElementById('size')?.textContent")

    def press(self, selector='#start'):
        self.page.click(*self.page.centre_of(selector))

    def play_requests(self):
        return [r for r in self.site.requests[self.mark:] if r.name.startswith('play/') and r.name != 'play/launch.js']

    def assert_game(self, entry, start_hash):
        self.assertTrue(self.page.wait('!!window.gameBytes', 20), self.page.js('location.href'))
        self.assertEqual(self.page.js("location.pathname.split('/').pop() + location.hash"), entry + start_hash)

    def test_nothing_but_the_release_record_loads_before_a_press(self):
        self.open_launcher()
        time.sleep(0.5)
        self.assertEqual([r.name for r in self.play_requests()], ['play/play.json'])

    def test_each_button_opens_its_own_start_and_downloads_each_file_once(self):
        for selector, start_hash, experience in (('#start', '#interior', 'interior'), ('[data-start-hash="#interior-shift"]', '#interior-shift', 'interior'),
                                                 ('[data-start-hash="#exterior-walkway"]', '#exterior-walkway', 'exterior'),
                                                 ('[data-start-hash="#helm"]', '#helm', 'helm')):
            with self.subTest(start_hash):
                self.page.send('Network.clearBrowserCache')
                self.open_launcher()
                self.mark = len(self.site.requests)
                self.press(selector)
                self.assert_game('walk-a.html', start_hash)
                self.assertEqual(Counter(r.name for r in self.play_requests()), Counter('play/' + f for f in self.loads[experience]))

    def test_engine_and_packs_download_beside_the_page_not_after_it(self):
        self.open_launcher()
        self.mark = len(self.site.requests)
        self.press()
        self.assert_game('walk-a.html', '#interior')
        asked = {r.name.rsplit('.', 1)[1]: r.at for r in self.play_requests()}
        page_then_engine_script_s = 2 * ROUND_TRIP_S
        self.assertLess(asked['wasm'] - asked['html'], page_then_engine_script_s)
        self.assertLess(asked['pck'] - asked['html'], page_then_engine_script_s)

    def test_early_requests_survive_leaving_the_page_on_a_slow_link(self):
        self.site.round_trip_s = 4 * ROUND_TRIP_S
        self.addCleanup(setattr, self.site, 'round_trip_s', ROUND_TRIP_S)
        self.open_launcher()
        self.mark, traffic = len(self.site.requests), web_check.Traffic(self.chrome)
        before = traffic.mark()
        self.press()
        self.assert_game('walk-a.html', '#interior')
        requests, _ = traffic.since(before)
        self.assertIn(None, [status for _, status, *_ in requests])
        self.assertEqual(web_check.unserved(requests), [])
        self.assertEqual(Counter(r.name for r in self.play_requests()), Counter('play/' + f for f in self.loads['interior']))

    def start_and_return(self):
        self.open_launcher()
        self.press()
        self.assert_game('walk-a.html', '#interior')
        self.open_launcher()
        self.mark = len(self.site.requests)

    def test_a_return_within_the_cache_lifetime_asks_for_no_file_again(self):
        self.start_and_return()
        self.press()
        self.assert_game('walk-a.html', '#interior')
        self.assertEqual(self.play_requests(), [])

    def test_a_later_return_revalidates_every_file_at_once_and_downloads_none(self):
        self.site.max_age_s = 1
        self.start_and_return()
        self.site.max_age_s = PAGES_MAX_AGE_S
        self.page.js("localStorage.setItem('wayfarerLastStart', JSON.stringify({ ...JSON.parse(localStorage.getItem('wayfarerLastStart')), at: 0 }))")
        time.sleep(1.5)
        self.press()
        self.assert_game('walk-a.html', '#interior')
        asked = self.play_requests()
        self.assertEqual(Counter((r.name, r.status) for r in asked), Counter(('play/' + f, 304) for f in self.loads['interior']))
        self.assertLess(max(r.at for r in asked) - min(r.at for r in asked), 2 * ROUND_TRIP_S)

    def test_a_press_ahead_of_the_release_record_is_kept(self):
        self.open_launcher(until="document.readyState === 'complete'")
        self.page.js("document.getElementById('start').click()")
        self.assert_game('walk-a.html', '#interior')

    def test_a_release_replaced_since_the_page_opened_starts_the_new_one(self):
        self.open_launcher()
        publish(self.root / 'play', 'b')
        self.press()
        self.assert_game('walk-b.html', '#interior')

    def test_a_press_without_a_connection_keeps_the_page_and_the_next_press_starts(self):
        self.open_launcher()
        self.site.offline = True
        self.press()
        self.assertTrue(self.page.wait("document.getElementById('size')?.textContent.includes('Check your connection')", 20), self.size())
        self.site.offline = False
        self.press()
        self.assert_game('walk-a.html', '#interior')

    def test_a_launcher_opened_without_its_release_record_recovers_on_a_press(self):
        record = self.root / 'play/play.json'
        kept = record.read_text()
        self.page.send('Network.setBlockedURLs', {'urls': ['*play.json']})
        self.open_launcher(until="document.getElementById('size').textContent.includes('Check your connection')")
        self.assertEqual(self.page.js('document.title'), 'launcher')
        self.page.send('Network.setBlockedURLs', {'urls': []})
        self.assertEqual(record.read_text(), kept)
        self.press()
        self.assert_game('walk-a.html', '#interior')

    def test_a_release_without_the_package_says_so(self):
        (self.root / 'play/play.json').unlink()
        self.open_launcher(until="document.title.startsWith('not in this release')")

    def test_a_browser_without_webgl_cannot_start(self):
        self.page.send('Page.addScriptToEvaluateOnNewDocument', {'source': NO_WEBGL})
        self.open_launcher()
        self.assertEqual(self.page.js("[...document.querySelectorAll('button')].filter(b => !b.disabled).length"), 0)
        self.assertIn('WebGL 2', self.page.js("document.getElementById('cap').textContent"))

    def test_going_back_finds_a_usable_launcher(self):
        self.open_launcher()
        self.press()
        self.assert_game('walk-a.html', '#interior')
        self.page.js('history.back()')
        self.assertTrue(self.page.wait("document.getElementById('size')?.textContent.match(/MB|on this device/)", 20), self.size())
        self.press('[data-start-hash="#helm"]')
        self.assert_game('walk-a.html', '#helm')

    def open_doors(self):
        self.page.send('Page.navigate', {'url': self.site.url + 'experience/'})
        self.assertTrue(self.page.wait("document.title === 'doors' && document.readyState === 'complete'", 20))
        self.press('[data-door]')

    def test_a_door_asks_once_before_the_first_download_and_then_opens_the_game_directly(self):
        self.open_doors()
        self.assertTrue(self.page.wait("document.querySelector('[role=status]')?.textContent.includes('MB')", 20))
        self.assertEqual([r.name for r in self.play_requests()], ['play/play.json'])
        self.press('[role=status] button')
        self.assert_game('walk-a.html', '#exterior')
        self.open_doors()
        self.assert_game('walk-a.html', '#exterior')

    def test_a_door_without_the_game_leads_to_its_start_page(self):
        (self.root / 'play/play.json').unlink()
        self.open_doors()
        self.assertTrue(self.page.wait("location.pathname.endsWith('/interior/')", 20))


if __name__ == '__main__':
    unittest.main()
