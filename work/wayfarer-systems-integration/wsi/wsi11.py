"""WSI-1.1 coupled point (owner brief 2026-12-03 sections 4 and 14 CP3): the WSI-1.0 configuration with PSA's byp4 structure (R1 robust +
SC-06R bypass), R3 explicit fittings and every hardening and WSI-1.1 row, re-solved through the same coupled loop as WSI-1.0
(final.configure: propellant -> T-A vessels stretched forward -> cryo -> radiators -> ledger), and the psa-input/1 snapshot for PSA's
re-closure at that point. Thrust stays 21.8 MN; T-A and 0.016 c stay.

    python3 work/wayfarer-systems-integration/wsi/wsi11.py [closure.json] [tag]   # -> results/wsi11/point_<tag>.json, psa_input_WSI-1.1_<tag>.json

closure.json: a PSA closure record (members_t, joints_t, by_family_t, tag); default byp4 (PSA 4b95640). STUDY / PROTOTYPE.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

import final
import pin
from common import R, ROOT

OUT = R/'wsi11'
BYP4 = dict(tag='P4_WSI10_robust_byp4', members_t=1456.6163973779128, joints_t=96.51893810830869, structure_t=1553.1353354862215,
            by_family_t={'ring': 5.11, 'frame': 127.55, 'trans': 22.09, 'modframe': 141.02, 'diag': 215.65, 'rail': 160.48, 'pickup': 14.05,
                         'spine': 125.22, 'tie': 9.72, 'cone': 12.99, 'keel': 34.72, 'collar': 172.50, 'deck': 402.80, 'guide': 12.71},
            source='PSA Phase IV 4b95640 results/p3_handoff/P4_WSI10_robust_byp4@9c94eaf.json')
CONFIG_ID = 'WSI-1.1'


def _hard_t():
    """Added hardening member mass from the production architecture (a clean interpreter: the study path pins an older spec)."""
    code = ("import sys; sys.path.insert(0, 'src/wayfarer'); import architecture, spec; _, rep = architecture.hardened_members(spec.load()[0]); "
            "print(sum(v['added_kg'] for v in rep.values())/1e3)")
    return float(subprocess.check_output([sys.executable, '-c', code], cwd=ROOT, text=True).strip().splitlines()[-1])


HARD_T = _hard_t()


def rows11():
    """Every row beyond the WSI-1.0 D6-D8 / tab rows, each with its placement (WSI frame x span, radius) for the PSA body set."""
    H = json.loads((ROOT/'data/architecture/wsi_1_0.json').read_text())['ledger']['hardening_rows']
    hr = {r['item'].split(' (')[0][:24]: r for r in H}
    get = lambda key: next(r['t'] for r in H if r['item'].startswith(key))
    sep = json.loads((OUT/'separation.json').read_text()); th = json.loads((OUT/'spine_thermal.json').read_text())
    rows = [
        ('PSA R3 explicit fittings over the generic joints', get('PSA R3'), 'PSA', 'STRUCTURE', (-87.25, 109.25), 5.0),
        ('Hardening members SH-01..10 (frames, rings, portal cages, CL-09 K-braces; PSA portal resizes +0.1 t)', HARD_T+0.1, 'WSI hardening', 'STRUCTURE', (85.0, 110.0), 5.0),
        ('Storm-shelter shear path (SH-03): 24 links at X 83.03 + 6 spokes at X 81.43 (PSA P4_WSI11)', 10.4, 'WSI hardening / PSA', 'STRUCTURE', (106.4, 109.2), 2.0),
        ('Casing penetration sleeves (WSI-P23)', get('Casing penetration'), 'WSI hardening', 'STRUCTURE', (-92.0, 92.0), 6.25),
        ('Hub services: risers, manifolds, trays, ECLSS bundles (WSI-P25)', get('Hub services'), 'WSI hardening', 'SERVICES', (85.0, 107.0), 1.5),
        ('H6a section S0 on the aft HOT sheet (WSI-P21)', get('H6a section S0'), 'ISSA thermal / WSI', 'THERMAL', (-133.25, -111.6), 20.0),
        ('Skirt struts re-sized to r 0.135 m (WSI-P18)', get('Skirt struts'), 'ISSA tankage / WSI', 'TANKAGE', (109.25, 195.0), 5.0),
        (sep['ledger_row']['item'], sep['dry_mass_t'], 'WSI separation', 'NEW (WSI)', (93.0, 112.0), 2.0),
        ('Spine thermal owner: MLI, LOW-loop trace lines, heaters and sensors (WSI-1.1)', th['mass_t_total'], 'WSI thermal', 'THERMAL', (-87.25, 118.5), 0.95),
        ('R9-A crushable tie stops, 144 units (PSA R9, provisional)', 2.5, 'PSA', 'STRUCTURE', (-87.25, 93.6), 3.0),
        ('R9-D S-HUB protective sleeve (provisional, owner R9-OD1)', 2.25, 'WSI / PSA', 'STRUCTURE', (93.6, 109.25), 1.5),
    ]
    return [dict(item=a, t=b, owner=c, cat=d, place=(x, r)) for a, b, c, d, x, r in rows]


def patch_bodies():
    """final.extra_bodies places only the first WSI rows; WSI-1.1 rows carry their own placement."""
    orig = final.extra_bodies

    def extra(left, rows):
        base = orig(left, [r for r in rows if 'place' not in r])
        B = final.pc11.body
        for row in rows:
            if 'place' not in row or row['cat'] == 'TANKAGE':     # TANKAGE rows are already inside final's tankage body (vessel skirts)
                continue
            (x0, x1), r = row['place']; m = row['t']*1e3
            base.append(B(row['item'][:40], m, ((x0+x1)/2, 0, 0), final.pc11.cyl_I(m, r, x1-x0), 'line', row['owner'], 'WSI', x=(x0, x1), r=r))
        return base
    final.extra_bodies = extra


def main(closure=None, tag='byp4'):
    clo = json.loads(Path(closure).read_text()) if closure else BYP4
    final.CONFIG_ID = CONFIG_ID
    patch_bodies()
    rows = final.wsi_rows()+rows11()
    cfg, cp, P = final.configure(clo, f'wsi11_{tag}', rows)
    st = clo['structure_t']+sum(final.NONFE.values())
    pt = final.point_summary(P, st, rows)
    pt.update(structure_closure=clo['tag'], rows=[dict(item=r['item'], t=r['t'], owner=r['owner'], cat=r['cat']) for r in rows],
              rows_t=sum(r['t'] for r in rows), thrust_N=final.THRUST_N)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/f'point_{tag}.json').write_text(json.dumps(dict(point=pt, config=cfg, cp=cp), indent=1, default=float))
    # psa-input/1 snapshot at this point (same schema as snapshot.py)
    sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    hs = final.wb.history(5)

    def ser(q):
        return {k: (v.tolist() if isinstance(v, np.ndarray) else list(v) if isinstance(v, tuple) else v) for k, v in q.items()}
    c0 = hs[0]['cfg']
    S = dict(schema='psa-input/1', config_id=CONFIG_ID, point_tag=tag, source_sha=sha, frame='wsi-research', production_spec_sha=pin.SPEC_SHA, production_pin=pin.PIN,
             thrust_N=c0['thrust'], farm_x=list(c0['farm']), brow_x=list(c0['brow']), ship_length_m=pt['ship_length_m'], departure_t=pt['departure_t'],
             structure_line_t=clo['structure_t'], structure_line_note='PSA members + joints only; the casing, both rotating ring structures, R3 and R9-A are PSA-owned bodies in states[].bodies', structure_closure=clo['tag'], deck_shift_m=0.65,
             states=[dict(left=h['left'], bodies=[ser(q) for q in h['cfg']['bodies']]) for h in hs])
    snap = OUT/f'psa_input_{CONFIG_ID}_{tag}.json'; snap.write_text(json.dumps(S, default=float))
    tot = sum(q['m'] for q in c0['bodies'])/1e3
    print(f"{CONFIG_ID} [{tag}]: structure {st:,.1f} t + rows {pt['rows_t']:.1f} t -> departure {pt['departure_t']:,.1f} t, propellant {pt['propellant_t']:,.1f} "
          f"(loaded {pt['loaded_t']:,.1f}), tankage {pt['tankage_t']:,.1f}, end {pt['end_t']:,.1f}, ship {pt['ship_length_m']:.2f} m (farm +{pt['farm_added_m']:.2f}), "
          f"a {pt['a_start_g']:.3f}-{pt['a_end_g']:.3f} g; snapshot {snap.name} bodies {tot:,.1f} t (+ structure)")


if __name__ == '__main__':
    main(*sys.argv[1:3])
