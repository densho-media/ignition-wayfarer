"""Issue #23: collect the archived PSA damaged-shutdown transients (phase4/transient4.py) run on the FDA S2 closures. STUDY.

Cases (the four governing pair-loss events of #20, departure state, ζ 0.01):
  tr_fda  detection 0.2 s + FDA burn-down 0.10 s, then the FDA 1.4 s thrust ramp (fiji_crown.json controlled shutdown): 1.0 full-thrust s
  tr_r8   the R8-1 bound of #20: 0.5 s to ramp start + 2.0 s ramp: 1.5 full-thrust s
Full-thrust seconds = t_d + t_s / 2. Writes results/r8_fda.json.

    python3 lab/studies/mat2-integration/scripts/r8_summary.py        # PSA_ROOT overrides the archive
"""
import json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; REPO = HERE.parents[2]
sys.path.insert(0, str(REPO/'lab'/'studies'/'primary-structural-architecture'))
import psa_env  # noqa: E402
PSA = psa_env.install()
out = dict(schema='mat2-integration/r8/1', cases={})
for d in ('CUR', 'MAT2'):
    for lab in ('tr_fda', 'tr_r8'):
        p = PSA/'results/p4_transient'/f'P23_{d}_S2_{lab}.json'
        if not p.exists():
            continue
        r = json.loads(p.read_text()); s = r['settings']
        ev = [dict(event=e['event'], u_static_damaged=e['u_static_damaged_max'], u_dyn=e['u_dyn_max'],
                   newly_over=[n['group'] for n in e.get('newly', e.get('newly_over', []))] if isinstance(e.get('newly', e.get('newly_over', [])), list) else e.get('newly'))
              for e in r['events']]
        out['cases'][f'{d}_{lab}'] = dict(design=d, td=s['td'], ts=s['ts'], full_thrust_s=s['td']+s['ts']/2, events=ev,
                                          u_dyn_max=max(e['u_dyn'] for e in ev), newly_over=sorted({g for e in ev for g in (e['newly_over'] or [])}))
(HERE/'results/r8_fda.json').write_text(json.dumps(out, indent=1))
for k, c in out['cases'].items():
    print(k, 'FTS', c['full_thrust_s'], 'u_dyn', [round(e['u_dyn'], 2) for e in c['events']], 'newly', c['newly_over'])
