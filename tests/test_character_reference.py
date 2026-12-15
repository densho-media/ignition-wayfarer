"""Character reference (#94 F1, #127): elapsed generation times stay out of the tracked `references/p1_human_system.json`, so an
unchanged character build leaves the tree clean, while a changed character input still changes the tracked report."""
from datetime import datetime, timedelta, timezone
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'src/wayfarer')]
import character_loop

REPORT = 'references/p1_human_system.json'
ELAPSED_KEY_SUFFIXES = ('_s', 'seconds', 'elapsed')


def elapsed_keys(node, path=''):
    if isinstance(node, dict):
        for k, v in node.items():
            if k.endswith(ELAPSED_KEY_SUFFIXES):
                yield f'{path}/{k}'
            yield from elapsed_keys(v, f'{path}/{k}')
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from elapsed_keys(v, f'{path}[{i}]')


def git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True, text=True).stdout


class FakeCharacterBuild:
    """Stands in for Blender with build/human.py's output contract: the report from the character inputs, the elapsed time to --timings."""

    def __init__(self, root):
        self.root, self.calls = root, 0

    def __call__(self, argv, cwd, env, stdout, stderr, timeout):
        if '--python' not in argv:
            return subprocess.CompletedProcess(argv, 0)
        script = Path(argv[argv.index('--python')+1]).name
        args = argv[argv.index('--')+1:]
        if script == 'human.py':
            self.calls += 1
            recipe = (self.root/'data/characters.toml').read_text()
            report = dict(characters=dict(test_a=dict(fingerprint=hashlib.sha256(recipe.encode()).hexdigest()[:16],
                                                      contract=dict(bones=53, max_influences=4), stature_m=1.8, actions={})))
            Path(args[args.index('--report')+1]).write_text(json.dumps(report, indent=1)+'\n')
            timings = dict(report=args[args.index('--report')+1], characters=dict(test_a=dict(generate_s=3.0+self.calls)))
            Path(args[args.index('--timings')+1]).write_text(json.dumps(timings, indent=1)+'\n')
        elif script == 'human_rig.py':
            (self.root/'references/p1_human_rig.json').write_text(json.dumps(dict(characters={}))+'\n')
        return subprocess.CompletedProcess(argv, 0)


class CharacterReference(unittest.TestCase):
    ticks = itertools.count()

    def test_tracked_report_holds_no_elapsed_time(self):
        found = list(elapsed_keys(json.loads((ROOT/REPORT).read_text())))
        self.assertEqual(found, [], f'{REPORT} carries elapsed timings, which dirty every rebuild: {found}')

    def run_loop(self, root, build):
        clock = mock.Mock(wraps=datetime); clock.now.return_value = datetime(2026, 1, 1, tzinfo=timezone.utc)+timedelta(seconds=next(self.ticks))
        with mock.patch.object(character_loop, 'datetime', clock), \
             mock.patch.object(character_loop.external, 'status', return_value=dict(ready=True)), \
             mock.patch.object(character_loop.external, 'blender_env', return_value={}), \
             mock.patch.object(character_loop.checks, 'graph', return_value=None), \
             mock.patch.object(character_loop.checks, 'stale_stages', return_value=[]), \
             mock.patch.object(character_loop.checks, 'stage_state', return_value={}), \
             mock.patch.object(character_loop.checks, 'stage_inputs', return_value={}), \
             mock.patch.object(character_loop.checks, 'save_stage_state'), \
             mock.patch.object(character_loop.subprocess, 'run', side_effect=build):
            return character_loop.run(root, fit=False)

    def test_unchanged_rebuild_stays_clean_and_input_change_shows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); (root/'references').mkdir(); (root/'data').mkdir()
            (root/'data/characters.toml').write_text('[human.test_a]\nstature_m = 1.8\n')
            (root/'.gitignore').write_text('runs/\n')
            build = FakeCharacterBuild(root)
            first = self.run_loop(root, build)
            git(root, 'init', '-q'); git(root, 'add', '-A'); git(root, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'built')
            second = self.run_loop(root, build)
            self.assertEqual(git(root, 'status', '--porcelain'), '', 'an unchanged rebuild dirtied the tracked tree')
            self.assertNotEqual(first['generate_s'], second['generate_s'])
            self.assertTrue((root/second['run_dir']/'timings.json').exists())

            (root/'data/characters.toml').write_text('[human.test_a]\nstature_m = 1.81\n')
            self.run_loop(root, build)
            self.assertIn(REPORT, git(root, 'status', '--porcelain'))


if __name__ == '__main__':
    unittest.main()
