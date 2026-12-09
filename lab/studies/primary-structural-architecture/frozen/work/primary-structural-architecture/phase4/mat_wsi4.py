"""PSA Phase IV.1: material-by-function candidates re-closed on the current authoritative WSI snapshot (owner 2026-12-03, P3-D3:
"re-evaluate MAT2 against the latest authoritative WSI snapshot before claiming its benefits").

Same structure as WSI-1.0 (H, TD-D deck, bypass rotor interface, farm tie ring, deck_shift 0.65, MRU lanes), same snapshot, same
criteria (lambda >= 1.95 static and follower at every state, f1 >= 0.095 Hz, ultimate strength), full strength sizing from scratch
then modal-sensitivity stiffening, then the end fitting. Candidates:

  MAT2      Phase III allocation: CFRP-HM rails, deck, collar, keel; Al 6061/5083 frames and diagonals; Ti ring, pickups, transitions
  MAT2-AL   WSI-D2 base (Al-Li 2195 frames, module frames, diagonals) with CFRP-HM rails, deck, collar, keel

  python3 mat_wsi4.py <candidate> [--passes 16]
"""
import argparse
import json
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
P3 = H.parent / 'phase3'
sys.path.insert(0, str(P3)); sys.path.insert(0, str(H.parent / 'phase2'))
import closure3 as c3  # noqa: E402
import matlib3  # noqa: E402,F401
import wsi_bodies as wb  # noqa: E402

SNAP = 'work/wayfarer-systems-integration/results/final/psa_input_WSI-1.0.json'
SNAP_REF = '90b3dfd'
BUILD = dict(deck_shift=0.65, mru_lanes=True)
WSI_D2 = {'rail': 'CFRPHM', 'frame': 'ALLI2195', 'modframe': 'ALLI2195', 'diag': 'ALLI2195', 'deck': 'ALLI2195', 'collar': 'ALLI2195',
          'ring': 'TI64', 'pickup': 'TI64', 'trans': 'TI64'}
CAND = {'MAT2': {'rail': 'CFRPHM', 'deck': 'CFRPHM', 'collar': 'CFRPHM', 'keel': 'CFRPHM'},
        'MAT2-AL': dict(WSI_D2, deck='CFRPHM', collar='CFRPHM', keel='CFRPHM')}


def main(a):
    hs = wb.load_body_snapshot(SNAP, SNAP_REF); c3.THRUST_AT = 'noz'
    tag = f'P4_{a.cand}_WSI10' + ('_warm' if a.warm else '')
    start = str(H.parent/'results'/'p3_closure'/'WSI10K_it0@e7871cd_nomat_start.json') if a.warm else None
    c3.run(tag, 'H', 'D', 'bypass', ring=True, mats=CAND[a.cand], f1_min=0.095, passes=a.passes, hs=hs, build_kw=BUILD, start=start)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('cand', choices=list(CAND)); p.add_argument('--passes', type=int, default=16)
    p.add_argument('--warm', action='store_true', help='start from the WSI-1.0 closed sections (materials swapped, radii kept)'); main(p.parse_args())
