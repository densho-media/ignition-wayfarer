"""Two-tier `checks --run` (#87): the changed modules' own tests run first, the verdict and the set of modules run stay those of one run,
a file changed during the run voids the result, and an unplaced change keeps one tier."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools')]
import checks

PASS = 'import unittest\nclass T(unittest.TestCase):\n    def test_ok(self):\n        pass\n'
FAIL = 'import unittest\nclass T(unittest.TestCase):\n    def test_bad(self):\n        self.fail("x")\n'
# Edits a tracked file the first time it runs, as an editor saving during the test run would.
EDIT = ('import unittest\nfrom pathlib import Path\nclass T(unittest.TestCase):\n    def test_edit(self):\n'
        '        f = Path(__file__).resolve().parents[1]/"tracked.txt"\n'
        '        if f.read_text() == "a":\n            f.write_text("b")\n')


def repo(tmp, tests):
    root = Path(tmp)
    (root/'tests').mkdir()
    for name, text in tests.items():
        (root/'tests'/f'{name}.py').write_text(text)
    (root/'tracked.txt').write_text('a'); (root/'.gitignore').write_text('runs/\n__pycache__/\n')
    git = lambda *a: subprocess.run(['git', '-C', str(root), *a], check=True, capture_output=True)
    git('init', '-q'); git('add', '-A'); git('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'fixture')
    return root


def testrun(root, *args):
    out = root/'runs'/'r.json'; out.parent.mkdir(exist_ok=True)
    p = subprocess.run([sys.executable, str(ROOT/'tools/testrun.py'), '--root', str(root), '--json', str(out), *args],
                       capture_output=True, text=True)
    r = json.loads(out.read_text())
    return p.returncode, sorted(m['module'] for m in r['modules']), {k: r[k] for k in ('ran', 'failures', 'errors')}, p.stderr


def run_tests(root, names, first):
    code = ('import sys; sys.path.insert(0, %r); import checks; sys.exit(checks.run_tests(%r, %r, %r))'
            % (str(ROOT/'tools'), str(root), names, first))
    p = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
    return p.returncode, p.stderr


class TestCheckTiers(unittest.TestCase):
    def test_own_tests_are_the_changed_modules_tests_within_the_selection(self):
        plan = lambda changed, tests: {'changed': changed, 'tests': tests}
        self.assertEqual(checks.own_tests(plan(['src/wayfarer/heat_rejection.py'], ['test_heat_rejection', 'test_spec'])), ['test_heat_rejection'])
        self.assertEqual(checks.own_tests(plan(['tests/test_spec.py'], ['test_spec'])), ['test_spec'])
        self.assertEqual(checks.own_tests(plan(['src/wayfarer/power_loads.py'], ['test_spec'])), [])        # no own test: one tier
        self.assertEqual(checks.own_tests(plan(['web/wos.js', 'data/wayfarer_3d.toml'], ['test_spec', 'test_wos'])), [])   # unplaced, data
        self.assertEqual(checks.own_tests(plan(['src/wayfarer/heat_rejection.py'], [])), [])                 # never outside the selection

    def test_first_tier_runs_the_same_modules_with_the_same_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = repo(tmp, {'test_a': PASS, 'test_b': PASS, 'test_c': FAIL})
            for names in (['test_a', 'test_b'], ['test_a', 'test_b', 'test_c']):
                plain = testrun(root, *names)
                for first in (['test_a'], ['test_c'] if 'test_c' in names else ['test_b']):
                    tiered = testrun(root, *[x for n in first for x in ('--first', n)], *names)
                    self.assertEqual(tiered[:3], plain[:3])
                    self.assertIn(f'tier 1 (own tests {first[0]}): {"FAIL" if first == ["test_c"] else "PASS"}', tiered[3])

    def test_tree_identity_follows_tracked_and_untracked_files_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = repo(tmp, {'test_a': PASS})
            base = checks.tree_identity(root)
            (root/'runs').mkdir(); (root/'runs'/'x').write_text('ignored')
            self.assertEqual(checks.tree_identity(root), base)
            (root/'tracked.txt').write_text('b'); edited = checks.tree_identity(root)
            self.assertNotEqual(edited, base)
            (root/'new.txt').write_text('n')
            self.assertNotEqual(checks.tree_identity(root), edited)

    def test_a_file_changed_during_the_run_voids_the_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = repo(tmp, {'test_a': PASS, 'test_edit': EDIT})
            code, err = run_tests(root, ['test_a', 'test_edit'], ['test_edit'])
            self.assertEqual(code, 0)
            self.assertIn('not reused', err)
            self.assertEqual(err.count('Ran 2 tests'), 2)                  # the whole selection ran again, as one tier
            code, err = run_tests(root, ['test_a', 'test_edit'], ['test_edit'])
            self.assertNotIn('not reused', err)                            # unchanged tree: one run


if __name__ == '__main__':
    unittest.main()
