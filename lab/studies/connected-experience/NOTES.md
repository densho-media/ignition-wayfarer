<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #94, WF-10 of program #84; verification only, nothing promoted) |
| Question | Issue #94: does one visitor's path (overview, construction, interior, drone, EVA, flight) work under the Pages subpath on the released ship, do all of its parts name the same exported components, and what would the #79 reconciled candidate change in it? How do runtime, change-to-preview time and reuse effort now compare with #85 and #86? |
| Model base | main 43a2523; geometry baseline `references/baseline_hardening_reconcile_22` (diff 0); #79 candidate `lab/variants/reconciled-wayfarer` inputs d5a5a3ed182ab0e8 |
| Salvaged from | none |
| Open owner questions | none new; the HW rows wait for the reference phone (#85 D1); candidate adoption stays with #79 U1-U9 |
| Review | REPORT.md; data `results/identity.json`, `results/flight_delta.json`, `results/journey.json` |

# Connected experience against the reconciled ship (#94, WF-10)

Result: [REPORT.md](REPORT.md).

## Function, fixed constraints, freedom

- Function: verify, not build. The released site is built from main exactly as CI builds it and served under `/ignition-wayfarer/`;
  one visitor's path is followed through it; the component IDs each path names are compared across the exports and against the #79
  candidate.
- Fixed: production geometry, data, the web pages, the Godot package and every gate (issue #94 out of scope: no baseline adoption,
  release action or paid infrastructure). The #79 candidate is read, never applied: its effect is computed in memory with the same
  patch its own generators use.
- Freedom: which checks to add on top of CI's. Chosen: the cross-page link path, the five Godot checks of the path in the browser
  (CI runs two of them there), the inspection target and flight under the candidate, and the export-to-export node identity.

## Decisions

- The live site and the CI artifacts are not reachable from the cloud container (proxy refuses `densho-media.github.io` and the
  artifact storage host), so the site is rebuilt locally with CI's commands; the deployment itself is evidenced by the main run's own
  live checks, which this study reads and does not repeat.
- `journey.py` reuses `tools/web_check.py`'s server and Chrome driver (same subpath rule, same software WebGL), so its results are
  comparable with CI's.
- The play page allows only listed engine arguments; `--check-worker` and `--check-inspection` are not listed. For those two legs the
  served copy of the page gets them appended in memory (`?widen=1`); the engine, pack and scenes are the published ones. Recorded in
  every affected result as `allowlist_widened`.
- The candidate's inspection target is computed by a Python port of `inspection.gd pick_target` (same constants) on the shared pure
  formulas, released and with the #79 A1 closure patch (`gen_closure.py`'s two lambdas).

## Reproduce

```
bash tools/cloud_toolchain.sh                                                         # Blender, Godot, MPFB (cached)
python3 tools/workflow.py pipeline --quick --previews none --tests none               # ~2 min, then in parallel the characters (CI's step)
python3 tools/workflow.py web --pipeline-run <run> --out _site --native --characters _characters      # ~9.5 min
python3 lab/studies/connected-experience/identity.py --site _site --play-manifest runs/<web run>/play/godot/generated/manifest_docked.json   # ~7 s
python3 lab/studies/connected-experience/flight_delta.py                              # ~10 s
python3 lab/studies/connected-experience/journey.py _site --out runs/connected-experience   # links ~0.5 min, cold ~2 min, logic ~30-60 min (SW)
```
