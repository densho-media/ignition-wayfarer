"""The ship's sound maker (web/play/sound.js) alone in a browser: it is told what can be heard, and its own output is measured."""
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from test_play_shell import CHROME, ROOT, web_check
from launcher_site import PhoneNetworkSite

STATE = 'window.wayfarerSound.state()'
CHANNELS = {'ship': True, 'suit': True, 'cue': True}
VENTILATION = {'id': 'ventilation', 'kind': 'air', 'channel': 'ship', 'by': 'air', 'gain': 0.8, 'tone': 1}
ENGINE = {'id': 'engine', 'kind': 'engine', 'channel': 'ship', 'by': 'structure', 'gain': 1, 'tone': 1}
CLAMPS = {'kind': 'clamps', 'channel': 'ship', 'by': 'structure', 'gain': 1, 'tone': 1}
DEPARTURE = {'kind': 'departure', 'channel': 'cue', 'by': 'air', 'gain': 0.8, 'tone': 1}
HEARD = 0.001
KEEP_THE_CONTEXT = """window.AudioContext = class extends AudioContext { constructor(...options) { super(...options); window.soundOutput = this; } };"""
HIDE = "Object.defineProperty(document, 'hidden', { configurable: true, value: %s }); document.dispatchEvent(new Event('visibilitychange'))"


@unittest.skipUnless(CHROME, 'needs Chrome or Chromium')
class SoundMakerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root, cls.profile = Path(tempfile.mkdtemp(prefix='wf-sound-')), tempfile.mkdtemp(prefix='wf-sound-profile-')
        shutil.copy2(ROOT / 'web/play/sound.js', cls.root / 'sound.js')
        (cls.root / 'index.html').write_text('<!doctype html><title>sound</title><script>' + KEEP_THE_CONTEXT + '</script><script src="sound.js"></script><script src="sound.js?again"></script>')
        cls.site = PhoneNetworkSite(cls.root, round_trip_s=0)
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
        self.page = web_check.Page(self.chrome)
        self.page.send('Page.navigate', {'url': self.site.url})
        self.assertTrue(self.page.wait('!!window.wayfarerSound', 20))
        self.page.click(5, 5)

    def tell(self, voices=(), events=(), audible=True, still=False, channels=CHANNELS):
        frame = {'audible': audible, 'still': still, 'volume': 0.5, 'channels': channels, 'voices': list(voices), 'events': list(events)}
        self.page.js(f'window.wayfarerSound.tell({json.dumps(frame)})')

    def keep_telling(self, **frame):
        self.tell(**frame)
        self.assertTrue(self.page.wait(f"{STATE}.context === 'running' && {STATE}.level > {HEARD}", 10), self.page.js(STATE))

    def assert_context(self, state):
        self.assertTrue(self.page.wait(f"{STATE}.context === '{state}'", 10), self.page.js(STATE))

    def test_nothing_is_opened_until_sound_is_asked_for(self):
        self.tell([VENTILATION], [CLAMPS], audible=False)
        state = self.page.js(STATE)
        self.assertEqual((state['context'], state['contextsMade'], state['voices'], state['played']), ('none', 0, [], {}))

    def test_a_voice_named_again_and_again_sounds_once(self):
        for _ in range(20):
            self.keep_telling(voices=[VENTILATION, ENGINE])
        state = self.page.js(STATE)
        self.assertEqual(state['voices'], ['ventilation:air', 'engine:engine'])
        self.assertEqual(state['contextsMade'], 1)

    def test_a_voice_no_longer_named_falls_silent(self):
        self.keep_telling(voices=[ENGINE])
        self.tell()
        self.assertEqual(self.page.js(STATE)['voices'], [])
        self.assertTrue(self.page.wait(f'{STATE}.level < {HEARD}', 10), self.page.js(STATE))

    def test_mute_pause_and_a_hidden_page_stop_the_sound_and_give_it_back(self):
        self.keep_telling(voices=[VENTILATION])
        for stopped in ({'audible': False}, {'still': True}):
            self.tell([VENTILATION], [CLAMPS], **stopped)
            self.assert_context('suspended')
            self.keep_telling(voices=[VENTILATION])
        self.page.js(HIDE % 'true')
        self.assert_context('suspended')
        self.tell([VENTILATION], [CLAMPS])
        self.assert_context('suspended')
        self.page.js(HIDE % 'false')
        self.keep_telling(voices=[VENTILATION])
        state = self.page.js(STATE)
        self.assertEqual((state['played'], state['contextsMade']), ({}, 1))

    def test_sound_taken_by_a_call_or_another_app_comes_back_by_itself(self):
        self.keep_telling(voices=[VENTILATION])
        self.page.js('window.soundOutput.suspend()')
        self.assert_context('suspended')
        self.keep_telling(voices=[VENTILATION])
        self.assertEqual(self.page.js(STATE)['contextsMade'], 1)

    def test_a_channel_switched_off_is_silent_alone(self):
        self.keep_telling(voices=[ENGINE])
        self.tell([ENGINE], channels={**CHANNELS, 'ship': False})
        self.assertTrue(self.page.wait(f'{STATE}.level < {HEARD}', 10), self.page.js(STATE))

    def test_the_departure_music_never_plays_twice_at_once(self):
        self.keep_telling(voices=[VENTILATION])
        self.tell([VENTILATION], [DEPARTURE])
        self.tell([VENTILATION], [DEPARTURE])
        state = self.page.js(STATE)
        self.assertEqual((state['cues'], state['played']), (1, {'departure': 1}))
        self.tell([VENTILATION], channels={**CHANNELS, 'cue': False})
        self.assertEqual(self.page.js(STATE)['cues'], 0)

    def test_every_sound_the_scenes_name_can_be_made(self):
        kinds = {'voices': ['air', 'machine', 'rumble', 'motor', 'vent', 'fan', 'breath', 'jet', 'engine', 'console', 'strain'],
                 'events': ['step', 'land', 'hand', 'latch', 'shut', 'knock', 'grip', 'boot', 'unboot', 'clip', 'radio', 'chime', 'clamps',
                            'ignition', 'departure']}
        self.keep_telling(voices=[VENTILATION])
        self.tell([{**VENTILATION, 'id': kind, 'kind': kind, 'at': [1, 0, -2], 'air': 0.4} for kind in kinds['voices']],
                  [{**CLAMPS, 'kind': kind} for kind in kinds['events']])
        state = self.page.js(STATE)
        self.assertEqual(sorted(state['played']), sorted(kinds['events']))
        self.assertEqual(len(state['voices']), len(kinds['voices']))


if __name__ == '__main__':
    unittest.main()
