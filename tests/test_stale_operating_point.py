"""A study result computed on an older ship operating point is never published (owner 2026-12-04, WSI-1.1 release gate).

The operating point's fingerprint covers the WSI architecture ledger, its bodies and structure, the parameters and the combining code, so a
change to the authoritative mass, propellant or thrust invalidates every cached result that recorded it, and the Engineering build refuses
to publish such a result."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
sys.path.insert(0, str(ROOT/'tools'))
import architecture
import operating_point as op
import story


class StaleOperatingPointTests(unittest.TestCase):
    def test_inputs_cover_the_wsi_ledger(self):
        paths = {p.relative_to(ROOT).as_posix() for p in op.input_paths()}
        for rel in (architecture.CONFIG, architecture.BODIES, architecture.STRUCTURE, 'data/wayfarer_3d.toml'):
            self.assertIn(rel, paths)

    def test_ledger_change_changes_the_fingerprint(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for p in op.input_paths():
                q = tmp/p.relative_to(ROOT); q.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, q)
            before = op.fingerprint(tmp)
            self.assertEqual(before, op.fingerprint())
            cfg = tmp/architecture.CONFIG
            d = json.loads(cfg.read_text()); d['ledger']['departure_t'] += 1.0; cfg.write_text(json.dumps(d))
            self.assertNotEqual(op.fingerprint(tmp), before)

    def test_stale_result_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = Path(tmp)/'results'; res.mkdir()
            (res/'old.json').write_text(json.dumps({'operating_point_fingerprint': 'feedfacefeedface', 'departure_t': 16379.1}))
            (res/'current.json').write_text(json.dumps({'operating_point_fingerprint': 'abc', 'departure_t': 16355.9}))
            (res/'untracked.json').write_text(json.dumps({'value': 1}))
            self.assertEqual(story.stale_operating_points(tmp, current='abc'), ['old.json'])


if __name__ == '__main__':
    unittest.main()
