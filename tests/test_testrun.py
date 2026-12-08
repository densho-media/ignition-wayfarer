"""tools/testrun.py runs the pipeline's unit tests (BDE #38): it must cover exactly the modules `unittest discover -s tests` finds, so the
parallel gate never silently drops a test module."""
from pathlib import Path
import sys
import unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools')]
import testrun


class TestRunTests(unittest.TestCase):
    def test_runner_covers_every_module_discover_finds(self):
        found = set()

        def walk(suite):
            for t in suite:
                if isinstance(t, unittest.TestSuite):
                    walk(t)
                else:
                    found.add(type(t).__module__.split('.')[-1] if type(t).__module__ != 'unittest.loader' else t.id().split('.')[-1])
        walk(unittest.defaultTestLoader.discover(str(ROOT/'tests'), top_level_dir=str(ROOT/'tests')))
        self.assertLessEqual(found, set(testrun.modules(ROOT)))
        self.assertIn('test_testrun', testrun.modules(ROOT))

    def test_order_is_a_permutation(self):
        names = testrun.modules(ROOT)
        self.assertEqual(sorted(testrun.order(ROOT, names)), sorted(names))


if __name__ == '__main__':
    unittest.main()
