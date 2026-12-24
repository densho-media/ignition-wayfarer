"""Isolated check of web/engineering/yard-freight.js (#174), on demand: motion, handoffs, clearance and disposal in Node, and with --shots
pictures of every scene in a browser on phone and desktop frames, with draw calls and triangles.

    python3 tests/verify_yard_freight.py [--shots <dir>]
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'src/wayfarer')]

import web_export

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--shots', type=Path)
    options = parser.parse_args()
    with tempfile.TemporaryDirectory() as site:
        web_export.vendor_three(Path(site))
        command = ['node', str(ROOT / 'tests/verify_yard_freight.mjs'), site]
        if options.shots:
            options.shots.mkdir(parents=True, exist_ok=True)
            command.append(str(options.shots.resolve()))
        sys.exit(subprocess.run(command, cwd=ROOT).returncode)
