"""WSI MAT2 coupled convergence (owner brief 2026-12-05 07:08Z, via PSA): the WSI-1.1 configuration carried onto PSA's hardened MAT2
structure, re-solved through the same coupled loop (final.configure: propellant -> T-A vessels -> cryo -> radiators -> ledger), with
every item booked once, and a psa-input/1 snapshot for PSA's re-closure. Research only: WSI-1.1 (main d4fbf6e) stays the reference and
fallback; nothing here touches production, canon, deployment or Drive.

    python3 work/wayfarer-systems-integration/wsi/mat2.py <handoff.json> <tag>   # -> results/mat2/point_<tag>.json, psa_input_WSI-1.2m_<tag>.json

Counted once (PSA 2026-12-05): the PSA line (members + fittings) already holds SH-01..10 and the collar:18-20 fix, so the separate
hardening-member row is dropped; SH-03 shelter path, R3 fittings, R9-A stops and the R9-D sleeve stay separate PSA/WSI bodies.
T1-B (FT-11, owner-approved) is applied inside the loop: farm ingress factors on the cryo stages (cooler heads follow the input) and the
blanket / inner-blanket / intercept mass as a placed row. Thrust stays 21.8 MN; 0.016 c and T-A stay. STUDY / PROTOTYPE.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

import final
import pin
import wsi11
from common import R, ROOT, cs

OUT = R/'mat2'
CONFIG_ID = 'WSI-1.2m'
T1B = json.loads((R/'wsi11/t1b.json').read_text())
F20, F3 = T1B['factors']['leak_20K'], T1B['factors']['leak_3K']


def t1b_cryo():
    """Scale the cold-stage leaks by the T1-B factors; inputs, lifts and cooler mass follow (the nuclear terms do not shrink)."""
    orig = cs.cryo

    def cryo(s, area_m2):
        C = orig(s, area_m2)
        for st in C['stages']:
            f = F3 if st['T_cold'] < 10 else F20
            st['leak_W'] *= f; st['lift_W'] = st['leak_W']+st['nuclear_W']; st['input_W'] = st['lift_W']*st['W_per_W']
        inp = sum(st['input_W'] for st in C['stages']); lift = sum(st['lift_W'] for st in C['stages'])
        C.update(operating_input_W=inp, installed_input_W=inp*1.25, reject_operating_W=inp+lift, reject_installed_W=(inp+lift)*1.25,
                 mass_new_t=inp*1.25/1e3*0.012, t1b=dict(leak_20K=F20, leak_3K=F3))
        C['mass_increment_t'] = C['mass_new_t']-C['mass_existing_t']
        return C
    cs.cryo = cryo


def closure(path):
    h = json.loads(Path(path).read_text()); s = h['structure']; v = h['provenance']['variant']
    return dict(tag=v, members_t=s['members_t'], joints_t=s['fittings_t'], structure_t=s['total_t'], by_family_t=s['by_family_t'],
                mats=h['provenance'].get('mats'), source=f"PSA handoff {Path(path).name}")


def rows_mat2():
    rows = [r for r in wsi11.rows11() if not r['item'].startswith('Hardening members SH-01')]
    m = T1B['mass']
    rows.append(dict(item='T1-B farm insulation: IMLI 20 K blanket, 3 K inner blankets and intercepts (FT-11)',
                     t=m['blanket_20K_t']+m['inner_3K_t']+m['intercepts_3K_t'], owner='ISSA cryo / WSI', cat='THERMAL', place=((109.25, 195.0), 9.0)))
    return rows


def main(handoff, tag):
    clo = closure(handoff)
    final.CONFIG_ID = CONFIG_ID; wsi11.CONFIG_ID = CONFIG_ID
    t1b_cryo(); wsi11.patch_bodies()
    rows = final.wsi_rows()+rows_mat2()
    cfg, cp, P = final.configure(clo, f'mat2_{tag}', rows)
    st = clo['structure_t']+sum(final.NONFE.values())
    pt = final.point_summary(P, st, rows)
    pt.update(structure_closure=clo['tag'], structure_source=clo['source'], rows=[dict(item=r['item'], t=r['t'], owner=r['owner'], cat=r['cat']) for r in rows],
              rows_t=sum(r['t'] for r in rows), thrust_N=final.THRUST_N, mats=clo['mats'])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/f'point_{tag}.json').write_text(json.dumps(dict(point=pt, config=cfg, cp=cp), indent=1, default=float))
    sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    hs = final.wb.history(5)

    def ser(q):
        return {k: (v.tolist() if isinstance(v, np.ndarray) else list(v) if isinstance(v, tuple) else v) for k, v in q.items()}
    c0 = hs[0]['cfg']
    S = dict(schema='psa-input/1', config_id=CONFIG_ID, point_tag=tag, source_sha=sha, frame='wsi-research', production_spec_sha=pin.SPEC_SHA, production_pin=pin.PIN,
             thrust_N=c0['thrust'], farm_x=list(c0['farm']), brow_x=list(c0['brow']), ship_length_m=pt['ship_length_m'], departure_t=pt['departure_t'],
             structure_line_t=clo['structure_t'], structure_line_note='PSA members + fittings (SH-01..10 and collar fix inside); casing, rotating ring structures, R3, SH-03, R9-A and R9-D are separate bodies in states[].bodies',
             structure_closure=clo['tag'], deck_shift_m=0.65, states=[dict(left=h['left'], bodies=[ser(q) for q in h['cfg']['bodies']]) for h in hs])
    snap = OUT/f'psa_input_{CONFIG_ID}_{tag}.json'; snap.write_text(json.dumps(S, default=float))
    print(f"{CONFIG_ID} [{tag}]: structure {st:,.1f} t + rows {pt['rows_t']:.1f} t -> departure {pt['departure_t']:,.1f} t, propellant {pt['propellant_t']:,.1f} "
          f"(loaded {pt['loaded_t']:,.1f}), tankage {pt['tankage_t']:,.1f}, end {pt['end_t']:,.1f}, ship {pt['ship_length_m']:.2f} m (farm +{pt['farm_added_m']:.2f}), "
          f"a {pt['a_start_g']:.3f}-{pt['a_end_g']:.3f} g, cryo {pt['cryo_input_W']/1e3:,.0f} kW; snapshot {snap.name}")


if __name__ == '__main__':
    main(*sys.argv[1:3])
