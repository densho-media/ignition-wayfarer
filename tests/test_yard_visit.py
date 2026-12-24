"""The trainee's camera route to Luna Yard (web/engineering/yard-visit.js) keeps its subjects framed and stays out of the work volumes."""
from pathlib import Path
import shutil
import subprocess
import unittest

CHECK = Path(__file__).resolve().parent / 'yard_visit/check.mjs'


@unittest.skipUnless(shutil.which('node'), 'needs node')
class YardVisit(unittest.TestCase):
    def test_route_framing_clearance_and_return(self):
        done = subprocess.run(['node', str(CHECK)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])


if __name__ == '__main__':
    unittest.main()
