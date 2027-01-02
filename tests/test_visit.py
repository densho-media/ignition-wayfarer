"""The one visit a browser keeps (web/play/visit.js, #442): node runs tests/visit_check.mjs."""
import shutil
import subprocess
import unittest
from pathlib import Path

NODE = shutil.which('node')


@unittest.skipUnless(NODE, 'Node is not installed')
class KeptVisit(unittest.TestCase):
    def test_behaviour(self):
        run = subprocess.run([NODE, '--test', str(Path(__file__).with_name('visit_check.mjs'))], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
