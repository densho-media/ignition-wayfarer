"""WSI-P13 (owner brief 2026-12-03 section 9): bounded layer temperatures of the flat three-layer thermal bulkhead between the HOT front
(1,800 K) and the L2 section (896 K, zero margin), and the heat it passes forward into L2.

    python3 work/wayfarer-systems-integration/wsi/p13.py      # -> results/wsi11/p13.json

1-D grey-body stack (STUDY / PROTOTYPE): the aft face of layer 1 sees the HOT blades over F_AFT of its hemisphere and space over the rest;
the forward face of layer 3 sees L2 over F_FWD and space over the rest; the gaps between layers are closed (edge losses at the rim ignored,
which bounds the layer temperatures from above). Bounds: F_AFT 0.35-0.65 (a point inside a 120 deg wedge of two radial walls, infinite aft),
F_FWD 0.10-0.30 (the same wedge, but L2 is only 9.38 m long). Each case solves the four radiosity balances by bisection on the heat flux.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT/'work/wayfarer-systems-integration/results/wsi11'
SIG = 5.670374e-8
EPS_LAYERS = (0.12, 0.08, 0.05)     # wayfarer_3d.toml radiators.zones.bulkhead.layers
EPS_SHEET = 0.85
T_HOT, T_L2, T_SPACE = 1800.0, 895.8, 3.0
R0, R1 = 6.1, 37.0
L2_LOAD = 46.15e6


def pair(e1, e2):
    return 1/e1+1/e2-1


def solve(F_aft, F_fwd):
    """Series stack: source (effective aft) -> L1 -> L2 -> L3 -> sink (effective fwd). Effective source / sink are the view-weighted
    blackbody mixes; their surface resistance uses the sheet emissivity where they see a sheet and 1 where they see space."""
    Ta4 = F_aft*T_HOT**4+(1-F_aft)*T_SPACE**4; Tf4 = F_fwd*T_L2**4+(1-F_fwd)*T_SPACE**4
    e1, e2, e3 = EPS_LAYERS
    Rs = [pair(EPS_SHEET if F_aft > .5 else 1.0, e1), pair(e1, e2), pair(e2, e3), pair(e3, EPS_SHEET if F_fwd > .5 else 1.0)]
    q = SIG*(Ta4-Tf4)/sum(Rs)                    # W/m2 through the stack
    T4 = Ta4; temps = []
    for R in Rs[:-1]:
        T4 -= q*R/SIG; temps.append(T4**.25)
    q_L2 = EPS_LAYERS[2]*SIG*(temps[-1]**4-T_L2**4)*F_fwd     # net from layer 3's forward face into L2 per m2 of bulkhead
    return dict(F_aft=F_aft, F_fwd=F_fwd, q_W_m2=q, layers_K=temps, q_into_L2_W_m2=q_L2)


def main():
    import math
    A = math.pi*(R1**2-R0**2)
    cases = [solve(a, f) for a in (0.35, 0.65) for f in (0.10, 0.30)]
    for c in cases:
        c['into_L2_W'] = c['q_into_L2_W_m2']*A; c['L2_load_share'] = c['into_L2_W']/L2_LOAD
    worst = max(cases, key=lambda c: c['into_L2_W'])
    res = dict(status='STUDY / PROTOTYPE (WSI-1.1 CP2, WSI-P13 bounded)', bulkhead_area_m2=A, cases=cases,
               layer_bounds_K=[[min(c['layers_K'][i] for c in cases), max(c['layers_K'][i] for c in cases)] for i in range(3)],
               production_study_K=[[1200, 1220], [800, 870], [490, 570]],
               into_L2_W=[min(c['into_L2_W'] for c in cases), worst['into_L2_W']],
               L2_margin_needed=worst['L2_load_share'],
               answer=None)
    lb = res['layer_bounds_K']
    res['answer'] = (f"Layer temperatures {lb[0][0]:.0f}-{lb[0][1]:.0f} / {lb[1][0]:.0f}-{lb[1][1]:.0f} / {lb[2][0]:.0f}-{lb[2][1]:.0f} K "
                     f"(the production study: 1,200-1,220 / 800-870 / 490-570 K with the V-groove venting). Layer 3 runs "
                     f"{'above' if worst['layers_K'][2] > T_L2 else 'below'} L2's 896 K, so the stack passes "
                     f"{worst['into_L2_W']/1e6:+.2f} MW at worst into L2 ({worst['L2_load_share']:+.1%} of its 46.15 MW load). L2 has no margin: "
                     f"{'it needs that much more area or a fourth layer' if worst['into_L2_W'] > 0 else 'the bulkhead takes heat from L2, so no added load'}. "
                     "Layer materials keep their ratings (Mo/Nb ~1,200 K, Ti/superalloy ~800-900 K, Au on Ti ~600 K) only where the bounds stay below them.")
    OUT.mkdir(parents=True, exist_ok=True); (OUT/'p13.json').write_text(json.dumps(res, indent=1, default=float))
    for c in cases:
        print(f"F_aft {c['F_aft']:.2f} F_fwd {c['F_fwd']:.2f}: q {c['q_W_m2']:7.1f} W/m2, layers {[round(t) for t in c['layers_K']]} K, into L2 {c['into_L2_W']/1e6:+.2f} MW")
    print(res['answer'])


if __name__ == '__main__':
    main()
