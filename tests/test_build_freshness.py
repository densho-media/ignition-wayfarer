"""Build freshness (#119, after #94 F1, #108, #117, #127): a repeated build is reproducible and a stale output is detected.

Each recorded build identity must change when one of its inputs changes and stay put when nothing it reads changes; a missing,
corrupt or incomplete record must refuse reuse instead of crashing or passing; a partial character build must keep the tracked
reports whole; and a release build must refuse a tree whose tracked files differ from its commit."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'src/wayfarer')]
import checks
import human_system
import runtime_export
import web_export
import web_play


def git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True, text=True).stdout


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def touch_one_byte(path):
    path.write_bytes(path.read_bytes() + b' ')


class PartialCharacterReport(unittest.TestCase):
    order = ['test_a', 'test_b', 'test_c']

    def test_rebuilt_subset_keeps_the_other_recorded_characters_in_data_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = write(Path(tmp)/'r.json', json.dumps({'characters': {'test_c': 'c0', 'test_a': 'a0', 'retired': 'x'}}))
            merged = human_system.with_recorded_characters({'test_b': 'b1', 'test_a': 'a1'}, report, self.order)
        self.assertEqual(list(merged.items()), [('test_a', 'a1'), ('test_b', 'b1'), ('test_c', 'c0')])

    def test_unreadable_report_keeps_only_the_rebuilt_characters(self):
        with tempfile.TemporaryDirectory() as tmp:
            for text in ('{not json', '[]', '{"characters": 3}'):
                report = write(Path(tmp)/'r.json', text)
                self.assertEqual(human_system.with_recorded_characters({'test_b': 'b1'}, report, self.order), {'test_b': 'b1'})
            self.assertEqual(human_system.with_recorded_characters({'test_b': 'b1'}, Path(tmp)/'missing.json', self.order), {'test_b': 'b1'})


class StageReuse(unittest.TestCase):
    scripts = {'build': ['tools/stage.py']}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        write(self.root/'tools/stage.py', 'print(1)\n'); write(self.root/'data/parts.toml', 'a = 1\n')
        write(self.root/'references/p1_human_system.json', '{}\n')
        checks.save_stage_state(self.root, 'characters', {'build': checks.stage_inputs(self.root, self.scripts['build'], {})})

    def tearDown(self):
        self.tmp.cleanup()

    def stale(self):
        return checks.stale_stages(self.root, 'characters', self.scripts, ['build'], {})

    def test_unchanged_inputs_reuse_and_each_input_change_invalidates(self):
        self.assertEqual(self.stale(), [])
        for rel in ('tools/stage.py', 'data/parts.toml', 'references/p1_human_system.json'):
            with self.subTest(rel=rel):
                before = (self.root/rel).read_bytes()
                touch_one_byte(self.root/rel)
                self.assertEqual(self.stale(), ['build'])
                (self.root/rel).write_bytes(before)
                self.assertEqual(self.stale(), [])

    def test_missing_or_corrupt_stage_state_reuses_nothing(self):
        for text in (None, '{truncated', '[]', '{"characters": [1]}'):
            with self.subTest(state=text):
                path = self.root/checks.STAGE_STATE
                path.unlink(missing_ok=True)
                if text is not None:
                    path.write_text(text)
                self.assertEqual(self.stale(), ['build'])
                checks.save_stage_state(self.root, 'eva', {})
                self.assertEqual(json.loads(path.read_text()), {'eva': {}})


class RuntimePackageIdentity(unittest.TestCase):
    inputs = ('src/wayfarer/formula.py', 'tools/runtime_export.py', 'data/parts.toml', 'data/materials/steel.toml', 'data/detail/pack.toml',
              'godot/project.godot', 'data/simulations/wf_route_v1.json', 'assets/characters/WF_CHAR_HUMAN_TEST_A.blend')
    tools = {'blender': 'Blender 5.2.2', 'godot': '4.7.2.stable'}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        for rel in self.inputs:
            write(self.root/rel, f'{rel}\n')
        self.versions = mock.patch.object(runtime_export, 'versions', side_effect=lambda: dict(self.tools)); self.versions.start()
        self.publish()

    def tearDown(self):
        self.versions.stop(); self.tmp.cleanup()

    def publish(self, **changes):
        package = {'package_inputs': runtime_export.package_inputs(self.root), 'versions': dict(self.tools), 'git_revision': 'abc',
                   'built_utc': '2026-12-17T00:00:00Z', 'run_dir': 'r', 'checks': ['walk'], **changes}
        write(self.root/'godot/generated'/runtime_export.IDENTITY, json.dumps(package))

    def state(self):
        return runtime_export.package_state(self.root)

    def test_unchanged_inputs_stay_current_and_each_input_change_is_stale(self):
        self.assertEqual(self.state()['state'], 'CURRENT')
        for rel in self.inputs:
            with self.subTest(rel=rel):
                before = (self.root/rel).read_bytes()
                touch_one_byte(self.root/rel)
                state = self.state()
                self.assertEqual((state['state'], state['changed_inputs']), ('STALE', [rel]))
                (self.root/rel).write_bytes(before)
        write(self.root/'data/added.toml', 'b = 2\n')
        self.assertEqual(self.state()['changed_inputs'], ['data/added.toml'])

    def test_tool_version_change_is_stale(self):
        self.tools['godot'] = '4.7.3.stable'
        self.assertEqual((self.state()['state'], self.state()['changed_tools']), ('STALE', ['godot']))

    def test_missing_corrupt_or_incomplete_identity_is_refused(self):
        path = self.root/'godot/generated'/runtime_export.IDENTITY
        for text in (None, '{"package_inputs": {', '[]', json.dumps({'package_inputs': {}, 'versions': {}})):
            with self.subTest(identity=text):
                path.unlink(missing_ok=True)
                if text is not None:
                    path.write_text(text)
                self.assertEqual(self.state()['state'], 'UNIDENTIFIED')
                self.assertEqual(runtime_export.check(self.root)['result'], 'FAIL')


class PlayPackageKey(unittest.TestCase):
    tools = {'version': '4.7.2.stable.official.ed1daf0bf', 'templates': {'web_nothreads_release.zip': 'aa'}}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); root = Path(self.tmp.name)
        self.project, self.shell = root/'project', write(root/'shell.html', '<html></html>\n')
        write(self.project/'project.godot', '[application]\n'); write(self.project/'scripts/walk.gd', 'extends Node\n')
        write(self.project/'generated/rig.json', json.dumps({'identity': {'git_revision': 'abc', 'git_dirty': False, 'inputs': 'x'}}))

    def tearDown(self):
        self.tmp.cleanup()

    def key(self, tools=None):
        return web_play.input_key(self.project, tools or self.tools, self.shell)

    def test_each_input_changes_the_key(self):
        base = self.key()
        for path in (self.project/'project.godot', self.project/'scripts/walk.gd', self.shell):
            with self.subTest(path=path.name):
                before = path.read_bytes(); touch_one_byte(path)
                self.assertNotEqual(self.key(), base)
                path.write_bytes(before)
        write(self.project/'generated/rig.json', json.dumps({'identity': {'git_revision': 'abc', 'git_dirty': False, 'inputs': 'y'}}))
        self.assertNotEqual(self.key(), base)
        self.assertNotEqual(self.key({**self.tools, 'version': '4.7.3'}), base)
        self.assertNotEqual(self.key({**self.tools, 'templates': {'web_nothreads_release.zip': 'bb'}}), base)

    def test_commit_fields_and_editor_state_leave_the_key(self):
        base = self.key()
        write(self.project/'generated/rig.json', json.dumps({'identity': {'git_revision': 'def', 'git_dirty': True, 'inputs': 'x'}}))
        write(self.project/'.godot/imported/cache.bin', 'state'); write(self.project/'scripts/walk.gd.import', 'uid')
        write(self.project/'export_presets.cfg', 'path="/home/someone"')
        self.assertEqual(self.key(), base)


class GodotTemplateCache(unittest.TestCase):
    def test_corrupt_template_stamp_extracts_the_templates_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp)
            archive_bytes = Path(tmp, 'archive.tpz')
            with zipfile.ZipFile(archive_bytes, 'w') as z:
                for t in web_play.TEMPLATES:
                    z.writestr(f'templates/{t}', f'fresh {t}')
            digest = hashlib.sha512(archive_bytes.read_bytes()).hexdigest()
            write(cache/'Godot_v4.7.2-stable_linux.x86_64', 'editor')
            write(cache/'web_nothreads_release.zip', 'truncated')
            write(cache/'templates.json', '{"web_nothreads_release.zip": ')
            licences = {name: (f'https://licence/{name}', hashlib.sha256(name.encode()).hexdigest()) for name in web_play.LICENSES}
            for name in licences:
                write(cache/name, name)
            fetched = []
            def fetch(url, path):
                fetched.append(url); path.write_bytes(archive_bytes.read_bytes())
            version = subprocess.CompletedProcess([], 0, stdout=web_play.GODOT['version_line'] + '\n')
            with mock.patch.object(web_play, 'CACHE', cache), mock.patch.object(web_play, 'fetch', side_effect=fetch), \
                 mock.patch.object(web_play, 'LICENSES', licences), \
                 mock.patch.dict(web_play.GODOT, templates=(web_play.GODOT['templates'][0], digest)), \
                 mock.patch.object(web_play.subprocess, 'run', return_value=version):
                tools = web_play.toolchain()
            self.assertEqual(len(fetched), 1)
            self.assertEqual((cache/'web_nothreads_release.zip').read_text(), 'fresh web_nothreads_release.zip')
            fresh = web_play.sha(cache/'web_nothreads_release.zip')
            self.assertEqual(tools['templates'], {'web_nothreads_release.zip': fresh})
            self.assertEqual(json.loads((cache/'templates.json').read_text())['web_nothreads_release.zip'], fresh)


class ReleaseTree(unittest.TestCase):
    def test_release_build_refuses_changed_tracked_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root/'assets/wayfarer/WF_WAYFARER_001.blend', 'vehicle'); write(root/'.gitignore', 'assets/\nruns/\n.wayfarer-write.lock\n')
            report = write(root/'references/p1_human_system.json', '{}\n')
            git(root, 'init', '-q'); git(root, 'add', '-A'); git(root, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'base')
            report.write_text('{"generate_s": 4.8}\n')
            result = web_export.run(root, out=root/'runs/site', with_play=False, release_build=True)
        self.assertEqual((result['result'], result['step']), ('FAIL', 'clean-tree'))
        self.assertEqual(result['changed'], ['references/p1_human_system.json'])


if __name__ == '__main__':
    unittest.main()
