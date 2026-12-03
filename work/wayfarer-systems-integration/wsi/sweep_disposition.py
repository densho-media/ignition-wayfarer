"""WSI-P26: disposition of the full-revolution sweep conflicts (rotor_sweep.py output) by the designed interfaces they belong to.
A conflict is only DESIGNED when the zero-allowance sweep is clear for the same part (the parts do not touch over the whole revolution)
and the gap is a named running gap of the rotor interface; everything else stays a CONFLICT.

    python3 work/wayfarer-systems-integration/wsi/sweep_disposition.py <sweep_0.10.json> <sweep_0.json> <out.json>
"""
import json, sys
from fnmatch import fnmatch
a, z, out = (json.loads(open(sys.argv[1]).read()), json.loads(open(sys.argv[2]).read()), sys.argv[3])
zero = {(r['stationary'], r['ring']) for r in z['conflicts']}
RULES = [
    (['Hub?_*_S?', 'Hub?_*_Stator'], ['Hub?_*', 'Prod_R?_EXT_TRAY*'],
     'rotor interface stator against its own rotor and drum: designed bearing, touchdown and coupling running gaps (15-30 mm, '
     'rotor_interface PROTOTYPE), below the 0.10 m deflection/play/assembly allowance by design'),
    (['Crew_Vestibule_?', 'Crew_Vestibule_?_*'], ['Crew_Tube_*'],
     'despun transfer drum (doors, guards, hatch frames) against the rotating crew-tube collars across the drum running gap '
     '(30 mm, Q46 PROTOTYPE): OPEN REQUIREMENT, the drum bearings must hold the gap under spin and thrust, or the gap grows'),
]
rows = []
for r in a['conflicts']:
    d = next((t for s, o, t in RULES if any(fnmatch(r['stationary'], p) for p in s) and all(any(fnmatch(x, p) for p in o) for x in r['rotating'])), None)
    ok = (r['stationary'], r['ring']) not in zero
    rows.append(dict(r, disposition=('DESIGNED: '+d) if d and ok else 'CONFLICT (clearance below the 0.10 m allowance)', zero_allowance_clear=ok))
res = dict(allowance_m=a['allowance_m'], zero_allowance_conflicts=len(z['conflicts']), conflicts_at_allowance=len(a['conflicts']),
           designed=sum(r['disposition'].startswith('DESIGNED') for r in rows), undesigned=[r['stationary'] for r in rows if not r['disposition'].startswith('DESIGNED')],
           rows=rows)
open(out, 'w').write(json.dumps(res, indent=1)); print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))
