"""Radiator detail pack: the physical invariants it must keep (no emitting area lost, nothing floating off the blade, slides stay free)."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src/wayfarer'))
from spec import load
import production_detail as pd
import thermal_geometry as tg


def signed_volume(element):
    total = 0.0
    for face in element['fs']:
        a = element['vs'][face[0]]
        for i in range(1, len(face)-1):
            n = pd.cross(element['vs'][face[i]], element['vs'][face[i+1]])
            total += sum(a[k]*n[k] for k in range(3))
    return total


class RadiatorDetailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = load()[0]
        cls.elements = pd.elements(cls.s, 'RAD.FRAME')

    def test_no_fitting_stands_in_the_removed_corner(self):
        cut = tg.chamfer(self.s)
        self.assertIsNotNone(cut)
        off_the_blade = [e['name'] for e in self.elements if e['family'] != 'EdgeGuard'
                         and any(tg.chamfer_keep(cut, p[0], p[1]) < 0 for p in e['vs'])]
        self.assertEqual(off_the_blade, [])

    def test_fittings_leave_the_sheet_free_to_slide_in_its_joints(self):
        half_sheet = self.s['prototype']['radiator_thickness_m']/2
        joints = [j['u'] for j in tg.bay_joints(self.s, tg.blade_of(self.s))]
        half_gap = tg.seam_width(self.s)/2
        for e in self.elements:
            if e['family'] in ('EdgeGuard', 'Travel') or min(abs(p[2]) for p in e['vs']) >= half_sheet:
                continue
            for u in joints:
                reach = max(abs(p[0]-u) for p in e['vs'])
                if min(abs(p[0]-u) for p in e['vs']) < half_gap:
                    self.assertLess(reach, half_gap, e['name'])

    def test_every_part_is_a_closed_solid_facing_outward(self):
        self.assertEqual([e['name'] for e in self.elements if signed_volume(e) <= 0], [])


if __name__ == '__main__':
    unittest.main()
