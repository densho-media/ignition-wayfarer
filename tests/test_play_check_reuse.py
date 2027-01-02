"""Play package checks (#121): the native checks run side by side without sharing user state, and an earlier verdict is reused only
for the same package input key on the same platform when every check passed there; anything else runs the checks again."""
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest import mock
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools')]
import web_play

MARKERS = {'visit': 'WF_GODOT_VISIT', 'forward_tour': 'WF_GODOT_FORWARD', 'forward_from_a': 'WF_GODOT_FORWARD', 'forward_from_b': 'WF_GODOT_FORWARD', 'lap_a': 'WF_GODOT_LAP', 'lap_b': 'WF_GODOT_LAP', 'return': 'WF_GODOT_RETURN', 'ring_bays': 'WF_GODOT_BAYS', 'helm_lookout': 'WF_GODOT_HELM',
           'shared_ship': 'WF_GODOT_SHARED_SHIP', 'shared_json': 'WF_GODOT_SHARED_JSON', 'service_log': 'WF_GODOT_SERVICE_LOG', 'ring_provisions': 'WF_GODOT_RING_PROVISIONS', 'refuge_life': 'WF_GODOT_REFUGE_LIFE',
           'refuge_machines': 'WF_GODOT_REFUGE_MACHINES', 'refuge_machines_touch': 'WF_GODOT_REFUGE_MACHINES',
           **{f'refuge_store_{by}_{state}': 'WF_GODOT_REFUGE_STORE' for by in ('keys', 'touch') for state in ('weightless', 'thrust')},
           **{f'storm_practice_{start}': 'WF_GODOT_STORM_PRACTICE' for start in ('ring-a', 'ring-b', 'spine', 'helm', 'outside')},
           **{name: 'WF_GODOT_KEPT_VIEWS' for name in ('kept_views', 'kept_views_one_died', 'kept_views_two_died')},
           'machines': 'WF_GODOT_MACHINES', 'machines_b': 'WF_GODOT_MACHINES', 'sense_rooms': 'WF_GODOT_SENSE',
           'atlas': 'WF_GODOT_ATLAS', 'living_rooms': 'WF_GODOT_LIVING_ROOMS',
           'mentor_weight': 'WF_GODOT_MENTOR', 'mentor_life': 'WF_GODOT_MENTOR', 'crew_a': 'WF_GODOT_CREW_ROUNDS', 'crew_b': 'WF_GODOT_CREW_ROUNDS',
           'making': 'WF_GODOT_MAKING', **{f'response_{part}': 'WF_GODOT_RESPONSE' for part in ('walk', 'weightless', 'spacewalk', 'drone', 'helm')},
           'walk': 'WF_GODOT_EXCURSION', 'eva_ops': 'WF_GODOT_EVA_OPS', 'inspection': 'WF_GODOT_INSPECTION', 'worker': 'WF_GODOT_WORKER', 'assignments': 'WF_GODOT_ASSIGNMENTS', 'flight_exercises': 'WF_GODOT_FLIGHT_EXERCISES', 'first_shift': 'WF_GODOT_FIRST_SHIFT', 'first_shift_skipped': 'WF_GODOT_FIRST_SHIFT', 'journey': 'WF_GODOT_JOURNEY', 'airlock': 'WF_GODOT_AIRLOCK', 'suit_room': 'WF_GODOT_SUIT_ROOM', **{f'loop_{part}': 'WF_GODOT_LOOP' for part in ('touch', 'rooms', 'keys')}, 'ring_exit': 'WF_GODOT_RING_EXIT', 'sound': 'WF_GODOT_SOUND',
           'flight': 'WF_GODOT_FLIGHT', 'voyage': 'WF_GODOT_VOYAGE', **{f'voyage_ends_{part}': 'WF_GODOT_VOYAGE' for part in range(4)}, 'voyage_helm': 'WF_GODOT_VOYAGE_HELM', 'cooling_practice': 'WF_GODOT_COOLING_PRACTICE', 'departure': 'WF_GODOT_DEPARTURE', 'locomotion': 'WF_GODOT_LOCOMOTION'}


def passing_reference():
    return {'result': 'PASS', 'fails': [], 'notes': ['ring_a'], 'physics_frames': 10, 'errors': 0,
            **{name: {'result': 'PASS', 'fails': []} for name, *_ in web_play.NATIVE_CHECKS_LONGEST_FIRST if name != 'walk'}}


class ChecksRecord(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        patcher = mock.patch.object(web_play, 'CHECKS_CACHE', Path(self.tmp.name))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_an_all_pass_record_is_reused_for_the_same_key_only(self):
        web_play.remember_checks('a' * 64, passing_reference())
        reused = web_play.verified_checks('a' * 64)
        self.assertEqual(reused['result'], 'PASS')
        self.assertEqual(reused['reused']['input_key'], 'a' * 64)
        self.assertIsNone(web_play.verified_checks('b' * 64))

    def test_a_failed_check_is_never_remembered(self):
        for name, *_ in web_play.NATIVE_CHECKS_LONGEST_FIRST:
            native = passing_reference()
            (native if name == 'walk' else native[name])['result'] = 'FAIL'
            web_play.remember_checks('c' * 64, native)
            self.assertIsNone(web_play.verified_checks('c' * 64), name)

    def test_missing_corrupt_incomplete_or_foreign_records_run_the_checks(self):
        key = 'd' * 64
        path = web_play.checks_record_path(key)
        self.assertIsNone(web_play.verified_checks(key))
        web_play.remember_checks(key, passing_reference())
        whole = path.read_text()
        for text in (whole[:len(whole) // 2], '', '[]', json.dumps({'input_key': key}),
                     json.dumps({**json.loads(whole), 'input_key': 'e' * 64}),
                     json.dumps({**json.loads(whole), 'native_reference': {**passing_reference(), 'flight': None}}),
                     json.dumps({**json.loads(whole), 'native_reference': {k: v for k, v in passing_reference().items() if k != 'eva_ops'}})):
            path.write_text(text)
            self.assertIsNone(web_play.verified_checks(key), text[:60])


class ParallelChecks(unittest.TestCase):
    def run_checks(self, failing=(), characters='chars'):
        seen, lock = {}, threading.Lock()

        def fake(command, log, root, timeout=None, env=None):
            name = next(n for n, _, args, *_ in web_play.NATIVE_CHECKS_LONGEST_FIRST if command[-len(args):] == args)
            with lock:
                seen[name] = env['XDG_DATA_HOME']
            result = 'FAIL' if name in failing else 'PASS'
            Path(log).write_text(f'{MARKERS[name]} ' + json.dumps({'result': result, 'fails': [], 'notes': {}}) + '\n')
            return 0
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(web_play, 'run_logged', side_effect=fake):
            try:
                return web_play.native_checks('godot', Path(tmp) / 'project', Path(tmp), Path(tmp), {'version': 'v'}, characters), seen
            except RuntimeError as error:
                return error, seen

    def test_every_check_runs_with_its_own_user_dirs(self):
        native, seen = self.run_checks()
        self.assertEqual(set(seen), {name for name, *_ in web_play.NATIVE_CHECKS_LONGEST_FIRST})
        self.assertEqual(len(set(seen.values())), len(seen))
        self.assertEqual(native['result'], 'PASS')
        self.assertTrue(all(native[name]['result'] == 'PASS' for name in seen if name != 'walk'))

    def test_any_failure_fails_the_build_and_locomotion_only_with_characters(self):
        for name, *_ in web_play.NATIVE_CHECKS_LONGEST_FIRST:
            error, seen = self.run_checks(failing=(name,))
            self.assertIsInstance(error, RuntimeError, name)
            self.assertIn(name, str(error))
            self.assertEqual(len(seen), len(web_play.NATIVE_CHECKS_LONGEST_FIRST))
        native, _ = self.run_checks(failing=('locomotion',), characters=None)
        self.assertEqual(native['locomotion']['result'], 'FAIL')


if __name__ == '__main__':
    unittest.main()
