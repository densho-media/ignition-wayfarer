"""Generated output trees (#94 F2, #117): the web job's untracked `_site/` and `_characters/` leave the check selection and the test-run
tree identity as they were, while tracked edits and unknown untracked inputs still select and widen."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'src/wayfarer')]
import checks

MODULE = 'VALUE = 1\n'
TEST = 'import unittest\nimport a\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.assertEqual(a.VALUE, 1)\n'


def git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True, text=True).stdout


def repo(tmp):
    root = Path(tmp)
    (root/'src/wayfarer').mkdir(parents=True); (root/'tests').mkdir()
    (root/'src/wayfarer/a.py').write_text(MODULE); (root/'tests/test_a.py').write_text(TEST)
    (root/'.gitignore').write_text('runs/\n__pycache__/\n')
    git(root, 'init', '-q'); git(root, 'add', '-A'); git(root, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'fixture')
    return root


def write(root, rel, text='x'):
    (root/rel).parent.mkdir(parents=True, exist_ok=True); (root/rel).write_text(text)


def web_job_outputs(root):
    write(root, '_site/viewer/build.json', '{}'); write(root, '_site/index.html'); write(root, '_site/viewer/viewer.js')
    write(root, '_site/play/runtime.py')
    write(root, '_characters/characters.json', '{}'); write(root, '_characters/player.glb')


class TestCheckOutputs(unittest.TestCase):
    def test_generated_trees_leave_the_selection_as_it_was(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = repo(tmp)
            write(root, 'src/wayfarer/a.py', 'VALUE = 1\nOTHER = 2\n')
            without = checks.plan(root)
            web_job_outputs(root)
            with_trees = checks.plan(root)
            self.assertEqual(checks.generated_outputs(root), ['_characters', '_site'])
            self.assertEqual(with_trees['generated_outputs_skipped'], ['_characters', '_site'])
            for key in ('changed', 'widened_by', 'tests', 'build_target', 'inspect_groups'):
                self.assertEqual(with_trees[key], without[key], key)
            self.assertEqual(with_trees['changed'], ['src/wayfarer/a.py'])
            self.assertEqual(with_trees['tests'], ['test_a'])

    def test_tracked_edits_and_unknown_inputs_still_count_beside_the_trees(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = repo(tmp); web_job_outputs(root)
            write(root, 'tests/test_a.py', TEST + '\n'); write(root, 'notes.bin'); write(root, 'web/_site/page.html')
            write(root, '_site_draft/index.html')
            self.assertEqual(checks.changed_paths(root), ['_site_draft/index.html', 'notes.bin', 'tests/test_a.py', 'web/_site/page.html'])
            self.assertTrue(checks.plan(root)['widened_by'])

    def test_a_tree_without_its_manifest_stays_an_unplaced_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = repo(tmp)
            write(root, '_site/index.html'); write(root, '_characters/player.glb')
            self.assertEqual(checks.generated_outputs(root), [])
            self.assertEqual(checks.plan(root)['widened_by'], ['unplaced change _characters/player.glb', 'unplaced change _site/index.html'])

    def test_a_tree_with_a_tracked_file_is_not_generated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = repo(tmp)
            write(root, '_site/README.md', 'kept\n'); git(root, 'add', '_site/README.md')
            git(root, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'tracked output folder')
            web_job_outputs(root); write(root, '_site/README.md', 'edited\n')
            self.assertEqual(checks.generated_outputs(root), ['_characters'])
            self.assertIn('_site/README.md', checks.changed_paths(root))
            self.assertIn('_site/play/runtime.py', checks.changed_paths(root))

    def test_tree_identity_ignores_generated_output_and_follows_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = repo(tmp); web_job_outputs(root)
            before = checks.tree_identity(root)
            write(root, '_site/viewer/viewer.js', 'rebuilt'); write(root, '_characters/player.glb', 'rebuilt')
            self.assertEqual(checks.tree_identity(root), before)
            write(root, 'notes.txt')
            self.assertNotEqual(checks.tree_identity(root), before)
            (root/'notes.txt').unlink(); write(root, 'src/wayfarer/a.py', 'VALUE = 2\n')
            self.assertNotEqual(checks.tree_identity(root), before)


if __name__ == '__main__':
    unittest.main()
