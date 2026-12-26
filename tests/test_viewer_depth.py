"""Ship 3D's fitted depth range holds every drawn part, changes over without flapping and leaves the page's camera as it was."""
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ViewerDepth(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'needs node')
    def test_range_and_change_over(self):
        run = subprocess.run(['node', ROOT / 'tests/viewer_depth_check.mjs', ROOT / 'web/viewer/depth.js'], capture_output=True, text=True, timeout=60)
        self.assertEqual((run.returncode, run.stdout.strip()), (0, 'ok'), run.stderr)


if __name__ == '__main__':
    unittest.main()
