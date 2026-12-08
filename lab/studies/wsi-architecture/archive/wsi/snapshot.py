"""psa-input/1 body snapshot of the converged WSI configuration (PSA handoff 2026-12-02 item 1): the placed rigid bodies per depletion
state, written by WSI so PSA needs no placement rules of its own. Same schema as PSA phase3/wsi_bodies.export_body_snapshot.

    python3 work/wayfarer-systems-integration/wsi/snapshot.py [source_sha]   # -> results/final/psa_input_WSI-1.0.json
"""
import json
import subprocess
import sys

import numpy as np

import final
import pin
from common import R, ROOT

SCHEMA = 'psa-input/1'


def main(sha=None):
    sha = sha or subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    d = json.loads((R/'final/cfg_itfinal.json').read_text()); rows = final.wsi_rows()
    final.inject(d['config'], d['cp'], f'{final.CONFIG_ID} final', rows)
    hs = final.wb.history(5)

    def ser(q):
        return {k: (v.tolist() if isinstance(v, np.ndarray) else list(v) if isinstance(v, tuple) else v) for k, v in q.items()}
    c0 = hs[0]['cfg']; L = json.loads((R/'wsi_closeout.json').read_text())['ledger']
    S = dict(schema=SCHEMA, config_id=final.CONFIG_ID, source_sha=sha, frame='wsi-research', production_spec_sha=pin.SPEC_SHA, production_pin=pin.PIN, thrust_N=c0['thrust'], farm_x=list(c0['farm']), brow_x=list(c0['brow']),
             ship_length_m=L['dimensions']['ship_length_m'], departure_t=L['departure_t'],
             structure_line_t=L['by_category_t']['STRUCTURE (provisional)'], deck_shift_m=0.65,
             states=[dict(left=h['left'], bodies=[ser(q) for q in h['cfg']['bodies']]) for h in hs])
    out = R/'final'/f'psa_input_{final.CONFIG_ID}.json'; out.write_text(json.dumps(S, default=float))
    full = hs[0]['cfg']['bodies']; nonpsa = sum(q['m'] for q in full if q.get('owner') != 'PSA')/1e3
    print(out, 'states', len(hs), 'non-PSA', round(nonpsa, 2), 't vs departure - structure line', round(S['departure_t']-S['structure_line_t'], 2))
    for q in full:
        if 'ring structure' in q['name']:
            print(q['name'], q['c'])


if __name__ == '__main__':
    main(*sys.argv[1:2])
