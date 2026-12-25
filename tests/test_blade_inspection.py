import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/wayfarer'))

import blade_inspection
import thermal_budget
import thermal_geometry
from spec import load

SPEC = load()[0]
LINKS = r"""
import assert from 'node:assert/strict';
import * as B from './blade-state.mjs';
const data = JSON.parse(process.argv[2]);
for (const blade of [1, 2, 3]) for (const view of B.VIEWS) for (const show of [null, ...B.SHOWS]) for (const shut of [null, 0, 6]) {
  const now = { blade, view, section: 4, show, shut };
  assert.deepEqual(B.readBladeLink('#cam=1,2,3,4,5,6&' + B.bladeLink(now)), now);
}
for (const broken of ['#blade=9.S8.shut7.nothing', '#blade=', '#cam=1']) assert.deepEqual(B.readBladeLink(broken), B.START);
data.sections.forEach(({ x }, k) => assert.equal(B.sectionAt((x[0] + x[1]) / 2, data.sections), k));
assert.equal(B.sectionAt(data.hot_x[1] + 5, data.sections), -1);
for (const section of data.sections) assert.equal(B.shutOutcome(data, section).fits, section.shut.limit_W >= data.heat.drive_W);
"""


class TheSectionsAreTheBlade(unittest.TestCase):
    def test_the_sections_join_without_gaps_and_hold_all_of_the_emitting_area(self):
        spans = [q['x'] for q in blade_inspection.section_spans(SPEC)]
        for behind, ahead in zip(spans, spans[1:]):
            self.assertAlmostEqual(behind[1], ahead[0], places=6)
        self.assertAlmostEqual(sum(blade_inspection.section_areas_m2(SPEC)), thermal_geometry.emitting_planform(SPEC), places=3)

    def test_a_shut_section_leaves_the_heat_balanced(self):
        data = blade_inspection.web(SPEC)
        heat = data['heat']
        for section in data['sections']:
            shut = section['shut']
            self.assertAlmostEqual(shut['limit_W'], heat['limit_W'] * (1 - section['share']), delta=1)
            rise = thermal_budget.ideal_rejection_W(1, 1, shut['sheet_K']) / thermal_budget.ideal_rejection_W(1, 1, heat['sheet_K'])
            self.assertGreaterEqual(shut['limit_W'] * rise, heat['drive_W'] * (1 - 1e-9))
            self.assertLessEqual(shut['drive_share'] * heat['drive_W'], shut['limit_W'] * (1 + 1e-9))

    @unittest.skipUnless(shutil.which('node'), 'needs node')
    def test_a_link_opens_what_it_was_made_from(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / 'blade-state.mjs').write_text((ROOT / 'web/viewer/blade-state.js').read_text())
            (folder / 'check.mjs').write_text(LINKS)
            run = subprocess.run(['node', folder / 'check.mjs', json.dumps(blade_inspection.web(SPEC))], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)


if __name__ == '__main__':
    unittest.main()
