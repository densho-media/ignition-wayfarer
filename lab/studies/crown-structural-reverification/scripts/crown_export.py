"""#74 step 1: export the #57 Crown frames (released B, candidate C) as they stand on main, sized per rating, for the whole-ship run.

Pure (standard library + src/wayfarer), runs on today's main code and spec only, in its own process: the whole-ship PSA tools import the
frozen d6c7861 modules of the same names, so the two never share an interpreter. For every design and rating the #57 sizing
(lab/variants/habitat-crown-bracing/variant.py, unchanged: Ti-6Al-4V, FS 1.4, knockdown 0.65, DLF 1.25, LC1-LC5) gives the member
walls; this script writes the frame (nodes in the production frame, elements, rigid links, engine and hub nodes, thrust-ring and pickup
nodes) without the #57 hull stub, which the whole-ship model replaces with the real PSA hull.

    python3 lab/studies/crown-structural-reverification/scripts/crown_export.py      # ~3 min, results/crown_frames.json
"""
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'lab' / 'variants' / 'habitat-crown-bracing'))
import variant as hcb  # noqa: E402

RATINGS = hcb.PARAMS['ratings_MN']


def export(s, design, T):
    walls = hcb.size(s, design, T)
    M = hcb.Model(s, design, walls)
    F = M.F
    hull_nodes = set(F.fixed)
    for e in F.elements:
        if e['name'].startswith('HULL_'):
            for n in (e['n1'], e['n2']):
                hull_nodes.add(n)
    tr = list(M.tr)
    sq = [n for n in hull_nodes if n not in tr and n not in F.fixed]          # the pickup square (r 2.6, x -169.07)
    els = []
    for e in F.elements:
        if e['name'].startswith('HULL_'):
            continue
        sec = e['sec']
        row = dict(n1=e['n1'], n2=e['n2'], name=e['name'], o1=e['o1'], o2=e['o2'])
        if sec.get('rigid'):
            row['kind'] = 'rigid'
        else:
            meta = next((m for m in M.el if m['i'] == F.elements.index(e)), None)
            row.update(kind='beam', r=sec['r_out'], t=sec['t'], sized=meta['sized'] if meta else None, fam=meta['fam'] if meta else 'hull')
        els.append(row)
    used = sorted({n for e in els for n in (e['n1'], e['n2'])})
    touching_hull = sorted(n for n in used if n in hull_nodes)
    ev = hcb.evaluate(s, design, T, walls)
    return dict(design=design, thrust_MN=T, walls=walls, nodes=F.nodes, elements=els, tr_nodes=tr, pickup_nodes=sq,
                engines={str(j): dict(node=e, axes=pl['axes'], origin=pl['origin'], az=pl['azimuth_deg']) for j, (e, pl) in M.eng.items()},
                hub_node=M.hub, crown_nodes_on_hull=touching_hull, crown_mass_t=ev['crown_mass_t'], crown_mass_by_family_t=ev['crown_mass_by_family_t'],
                local=dict(hull_util_max=ev['hull_util_max'], hull_governing=ev['hull_governing'], crown_util_max=ev['crown_util_max'],
                           local_modes_Hz=ev['local_modes_Hz'], cases={k: dict(max_engine_disp_mm=v['max_engine_disp_mm'], ring_moment_max_MNm=v['ring_moment_max_MNm'])
                                                                          for k, v in ev['cases'].items()}))


def main():
    s = hcb.load_spec()
    inputs = hashlib.sha256((ROOT / 'data/wayfarer_3d.toml').read_bytes() + (ROOT / 'data/architecture/fiji_crown.json').read_bytes()).hexdigest()[:16]
    est = hcb.ve.stations(hcb.vc.engine_spec(s))
    out = dict(issue=74, source='lab/variants/habitat-crown-bracing/variant.py (#57, unchanged)', inputs_hash=inputs, params=hcb.PARAMS,
               engine_collar_x=(est['collar_fwd'] + est['collar_aft']) / 2, stations=hcb.vc.stations(s), frames={})
    for design in ('B', 'C'):
        for rk, T in RATINGS.items():
            f = export(s, design, T)
            out['frames'][f'{design}_{rk}'] = f
            print(design, rk, T, 'MN crown', round(f['crown_mass_t'], 1), 't, nodes', len(f['nodes']), 'elements', len(f['elements']),
                  'on hull', f['crown_nodes_on_hull'], flush=True)
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'crown_frames.json').write_text(json.dumps(out, indent=None, default=float))
    print('WF_CSR crown frames written')


if __name__ == '__main__':
    main()
