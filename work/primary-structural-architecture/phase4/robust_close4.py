"""PSA IV.3 follow-up: what robust closure costs. Re-close a closed design to the robust targets lambda >= 2.2 (1.95 / 0.88: low
modulus and 10 % joint compliance, robust4.py) and f1 >= 0.105 Hz (0.095 / 0.90), by the same modal-sensitivity stiffening
(radius first) from its closed sections, on the WSI-1.0 snapshot.   python3 robust_close4.py <closure json> <tag> <mats key> [<snapshot path> [<git ref>]]  (a path without ref is read from disk)"""
import json
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / 'phase3')); sys.path.insert(0, str(H.parent / 'phase2')); sys.path.insert(0, str(H))
import closure3 as c3  # noqa: E402
import mat_wsi4 as mw  # noqa: E402
import wsi_bodies as wb  # noqa: E402

LAM_R, F1_R = 2.2, 0.105

if __name__ == '__main__':
    start, tag, mk = sys.argv[1], sys.argv[2], sys.argv[3]
    snap = sys.argv[4] if len(sys.argv) > 4 else mw.SNAP; ref = (sys.argv[5] if len(sys.argv) > 5 else mw.SNAP_REF) if len(sys.argv) <= 4 or len(sys.argv) > 5 else None
    mats = mw.WSI_D2 if mk == 'WSI_D2' else mw.CAND[mk]
    hs = wb.load_body_snapshot(snap, ref); c3.THRUST_AT = 'noz'
    c3.run(tag, 'H', 'D', 'bypass', ring=True, mats=mats, target=LAM_R, f1_min=F1_R, passes=16, hs=hs, build_kw=mw.BUILD, start=start)
