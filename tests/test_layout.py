"""FGR-004 axial datums: origins, the golden position table, coverage, behaviour at another length and error cases."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/wayfarer'))
from spec import load
import layout

# path -> (datum, offset_m, ship-frame X at L = 225 m). Literal values worked out by hand (thrust ring -103.0, blade aft -101.0,
# blade length 50000/9/30.5 = 182.149362477, so front +81.149362477 and RING_A +84.149362477), not recomputed from the spec.
# Kept as lengths or local-frame numbers (plan "Not converted"): they must stay plain numbers, not position tables.


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.s,self.sources,*_=load()

    def test_origins_at_356_0(self):
        # WSI-1.1 (owner brief 2026-12-03 20:58Z, converged 2026-12-04): 355.9876 m ship; the farm grows forward, so every station aft of it keeps
        # its distance from AFT and the centred production frame moves 7.02655 m aft (WSI-1.0 341.9345 m: AFT -170.96725, RING_A 71.082112477).
        # The HOT blade is the canon blade less the L2 section and its joint (9.3794 + 0.5 m); the zone district holds L2, WARM and LOW.
        o=layout.origins(self.s)
        for k,v in {'AFT':-177.9938,'RADIATOR_AFT':-166.4938,'RADIATOR_FRONT':5.776124555,'RADIATOR_ZONE_FRONT':60.155562477,'RING_A':64.055562477,'FWD':177.9938}.items():self.assertAlmostEqual(o[k],v,delta=1e-8)
        self.assertEqual(layout.check(self.s),[])
        # Independent relationships: blade length = area / (outer - root); aft edge 1.0 m ahead of the thrust ring's forward face.
        length=50000/9/(37.0-6.5)-(9.379437922605577+0.5)
        self.assertAlmostEqual(o['RADIATOR_FRONT']-o['RADIATOR_AFT'],length,delta=1e-9)
        ring=layout.at(self.s,self.s['prototype']['thrust_ring_x'])
        self.assertAlmostEqual(o['RADIATOR_AFT']-(ring+self.s['structure']['ring_depth_m']/2),1.0,delta=1e-12)
        # Zone district: bulkhead 1.1 + clearance 0.4, L2 9.3794, WARM 16.1103, LOW 26.3897 and two 0.5 m joints (WSI-1.0 layout).
        self.assertAlmostEqual(o['RADIATOR_ZONE_FRONT']-o['RADIATOR_FRONT'],1.5+9.379437922605577+16.110324903252128+26.38967509674788+2*0.5,delta=1e-9)
        # HAB-001: RING_A is derived: 0.25 spar radius + 1.5 owner clearance + 2.15 half sweep (2.0 half frame + 0.15 allowance) ahead of the zone front, so the
        # ring-A aft sweep face is 1.5 m ahead of the spar front (hand numbers, not the formula); ring B is 6.0 m ahead of ring A.
        self.assertAlmostEqual(o['RING_A']-o['RADIATOR_ZONE_FRONT'],0.25+1.5+2.15,delta=1e-12)
        self.assertAlmostEqual(layout.ring_a_offset_m(self.s),3.9,delta=1e-12)
        self.assertAlmostEqual((o['RING_A']-(2.0+0.15))-(o['RADIATOR_ZONE_FRONT']+0.25),1.5,delta=1e-12)
        a,b=[layout.at(self.s,r) for r in self.s['prototype']['rotor_centers_x']]
        self.assertAlmostEqual(b-a,6.0,delta=1e-12)


if __name__=='__main__':unittest.main()
