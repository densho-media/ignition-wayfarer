import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = r"""
import assert from 'node:assert/strict';
import * as F from './fixture-identity.mjs';
const fixtures = JSON.parse(process.argv[2]), places = fixtures.at.map(([x, y, z]) => ({ x, y, z }));
places.forEach(p => { p.distanceTo = q => Math.hypot(p.x - q.x, p.y - q.y, p.z - q.z); });
const jumbled = places.map((p, i) => places[(i * 7 + 5) % places.length]);
fixtures.at.forEach((at, i) => {
  const piece = F.pieceNumbered(fixtures.first + i, jumbled, fixtures);
  assert.deepEqual([jumbled[piece.index].x, jumbled[piece.index].y, jumbled[piece.index].z], at);
});
for (const unknown of [fixtures.first - 1, fixtures.first + places.length, 25.5, NaN, null]) assert.equal(F.pieceNumbered(unknown, jumbled, fixtures), null);
assert.equal(F.pieceNumbered(fixtures.followed, jumbled.slice(1), fixtures), null);
assert.equal(F.pieceNumbered(fixtures.followed, jumbled, undefined), null);
const moved = places.map(p => ({ ...p, x: p.x + 1 }));
moved.forEach(p => { p.distanceTo = q => Math.hypot(p.x - q.x, p.y - q.y, p.z - q.z); });
assert.equal(F.pieceNumbered(fixtures.followed, moved, fixtures), null);
for (const scenario of ['pass', 'repair']) {
  assert.deepEqual(F.readInServiceLink(F.inServiceLink(25, scenario)), { number: 25, scenario });
  assert.ok(F.RELEASED[scenario]);
}
for (const kept of ['hold', 'unchecked', 'made-up', '']) assert.equal(F.readInServiceLink('#fixture=25&yard=' + kept).scenario, null);
assert.equal(F.readInServiceLink('#cam=1,2,3'), null);
assert.equal(F.readInServiceLink('#fixture=abc').number, null);
"""


@unittest.skipUnless(shutil.which('node'), 'needs node')
class TheFixtureKeepsItsNumber(unittest.TestCase):
    def test_a_number_finds_its_own_place_or_nothing(self):
        story = json.loads(subprocess.run([sys.executable, ROOT / 'lab/studies/assembly-sequence/site.py', '--json'], capture_output=True, text=True, check=True).stdout)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / 'fixture-identity.mjs').write_text((ROOT / 'web/engineering/fixture-identity.js').read_text())
            (folder / 'check.mjs').write_text(CHECK)
            run = subprocess.run(['node', folder / 'check.mjs', json.dumps(story['trace']['fixtures'])], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)


if __name__ == '__main__':
    unittest.main()
