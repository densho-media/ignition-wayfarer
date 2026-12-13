"""#74 step 5: what the #57 collar-leg reroute costs in whole-ship stability, and the smallest collar stiffening that restores lambda 2.2.

With the twelve ring-side collar:14 legs landed on the x 55.51 nodes (wsc.py --legs rerouted) the departure-state lambda falls from 3.84 to
1.95: a divergence of the bypass collar girder (collar:16-20 hold 96 % of the critical mode's strain energy). This raises the outer radius of
the collar:15-21 groups by a factor (wall kept, so mass grows with the radius) and recomputes the departure lambda (static and follower),
one factor per process (the archived hardening module keeps state between builds).

    python3 lab/studies/crown-structural-reverification/scripts/collar_fix.py 1.05      # appends to results/collar_fix.json
"""
import json
import sys
from pathlib import Path

f = float(sys.argv[1]); sys.argv = sys.argv[:1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import wsc  # noqa: E402
import closure3 as c3  # noqa: E402

d, b, hs, info = wsc.build('verified', 'C', 'rerouted', True)
gs = [f'collar:{k}' for k in range(15, 22)]
m0 = sum(c3.group_mass(b)[g] for g in gs)
for g in gs:
    b.sec[g]['r'] *= f; b.sec[g]['rmax'] = max(b.sec[g]['rmax'], b.sec[g]['r'])
b.update_sections()
m1 = sum(c3.group_mass(b)[g] for g in gs)
b.attach(hs[0]['cfg']['bodies'])
row = dict(radius_factor=f, groups=gs, added_t=(m1 - m0) / 1e3, lam_static=c3.crit(b, 0.0).get('lam'), lam_follower=c3.crit(b, 1.0).get('lam'),
           state='departure (governing: lambda rises as propellant is used)')
p = wsc.OUT / 'collar_fix.json'
rows = json.loads(p.read_text()) if p.exists() else []
rows = [r for r in rows if r['radius_factor'] != f] + [row]
p.write_text(json.dumps(sorted(rows, key=lambda r: r['radius_factor']), indent=1))
print('WF_CSR collar_fix', row)
