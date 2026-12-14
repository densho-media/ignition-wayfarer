# Connected experience against the reconciled ship: report (#94, WF-10)

Status: verification of main 43a2523 (the released ship, geometry diff 0 against `baseline_hardening_reconcile_22`). Nothing in
`data/`, `src/`, `web/`, `godot/`, the baseline or the #79 candidate changes. Evidence classes: **CI** (GitHub-hosted runner, software
WebGL), **DEPLOY** (the main run's checks against the live Pages site), **LOCAL** (this container, 4 vCPU, the site rebuilt with CI's
commands and served under `/ignition-wayfarer/`), **EMU** (phone emulation in headless Chromium), **SW** (SwiftShader software
WebGL: relative only), **HW** (a real phone: none in this study).

## Summary

- **The path works end to end on the released ship, under the subpath.** Overview, Simulations, the build sequence (construction),
  Follow through all nine freight-to-service stages, the last stage's link into Explore Interior, its Start, Explore Exterior's Start
  and Fly the ship: every page and link answers 200 under `/ignition-wayfarer/` and no request leaves it (8/8, LOCAL, EMU). The five
  Godot checks behind the interior, worker, suit-and-drone, EVA-and-drone and flight paths pass in the browser exactly as natively
  (5/5, LOCAL; three of them were never run in a browser before). The deployed site passed its own live checks (DEPLOY).
- **One component, one identity.** The build page follows `Brow_Panel_Fixtures_02`; the browser inspection observes the same
  component by the same export node `WF_a5a1c22dcf381d66`, which the viewer table and the play package both carry. Every other
  component shared by the two exports has the same node; the 206/208 nodes that differ are pose- or preset-bound (section 3).
- **Candidate discrepancies (#79), none blocking, none applied.** (1) With the Bow Shield closure the inspection would pick another
  fixture: `BROW_FIX_024` instead of `BROW_FIX_018`, 2.3 m away in the same component, because the outer-Eye truss no longer blocks the
  shorter drone leg; the visit labels the fixture by its list position, which is not a stable identity. (2) 248 exported nodes of what
  the visitor sees (288 closure names, 248 exported) would go and 3 would be reshaped, in the viewer and the walk alike. (3) The
  flight's mass is the production 18,811 t; at the candidate's +302.9 t each burn is 0.35 h longer and 2.3 t more exhaust is used,
  all 15 flight checks still pass. (4) No path shows the Stern Shield, Shield Skirt, Engine Armour, Strike Net, EYE turrets, stern Lance
  or the rerouted collar legs; the EVA stern and the build page's shield step are the released ones.
- **Against #85 and #86.** Cold interior download is unchanged (82.52 MB, #85 82.4); first touch control 5.4 s (EMU+SW, #89 4.8-5.75 s);
  frame interval at the welcome 300 ms (SW). A component edit now reaches draft previews in 83 s locally (#86 had no local Blender), a
  site build from a clean tree in 12.7 min, main push to live 31.7 min (#86: 29.2). Reusing one component across all paths took no
  geometry and one identity line per path; the cost of a path is its presentation (section 5).
- **Two findings for later pieces.** The character build rewrites wall-clock timings into the tracked `references/p1_human_system.json`,
  which is why every build calls itself `-dirty` (#86's open stale-output gap). Untracked build output in the working tree (`_site/`,
  `_characters/`) widens `checks` to every test: the same component edit took 231 s instead of 83 s.

## 1. What was run

| Leg | What | Where | Result |
| --- | --- | --- | --- |
| Build | `pipeline --quick` (130 s) with the characters (198 s) in parallel, then `workflow.py web --native` (563 s): 12.7 min | LOCAL | PASS, geometry diff 0, native walk, locomotion, worker, inspection, flight and EVA checks PASS |
| Links | `journey.py --legs links`, phone 390 x 844, DPR 3, touch | LOCAL, EMU | 8/8 |
| Cold | the play page as Start opens it, phone 844 x 390, DPR 3, touch, cache off | LOCAL, EMU+SW | first touch control 5.4 s |
| Logic | the five path checks in the Web build, frames on demand, drawing off | LOCAL (browser runtime) | 5/5 as natively |
| Identity | `identity.py`: inspection target, traced component, export tables, closure exposure | LOCAL (pure formulas, export manifests) | section 3 |
| Flight | `flight_delta.py`: the #88 flight with the candidate's mass | LOCAL (pure) | section 4 |
| CI | Web explorer run 49231663431 on 43a2523: unit tests, build, browser main-viewer 76/76, main-play 34/34, walk 22/22, equivalence 2/2 | CI | PASS |
| Deployment | same run: deploy 07:32:36Z, live verify, live browser main-viewer 76/76, main-play 34/34, walk 22/22 | DEPLOY | PASS |

The live site and the CI artifacts cannot be fetched from this container (the proxy refuses both hosts), so the local legs run on a
site rebuilt from the same commit with CI's commands; the live checks above are the deployment evidence.

## 2. The visitor path

| Path | Evidence | Result |
| --- | --- | --- |
| Overview | 9 requests, 281 kB transferred, links to Simulations, Explore and the experiences under the subpath | PASS (LOCAL, EMU); start page 94.8 kB raw under the 96 kB budget |
| Construction | Simulations links the build sequence; the trace names `Brow_Panel_Fixtures_02` and 9 stages; the model loads in 1.9 s (SW) after Load; Follow walks surface, lift, freight, harbor, yard, qa, install, proving, service with the part shown at each; no overflow | PASS |
| Interior | the last stage links `interior/`; Start opens `play/walk-22a3ccdd5d1b.html#interior`; the walk check (97,770 physics frames) as natively | PASS |
| Worker (microgravity) | `--check-worker` in the browser: climb, drum, trunk, float, catch, recover, station (9,636 frames, 27 s) | PASS as natively |
| Drone and inspection | `--check-inspection` in the browser: select 0.5 s, suit 52.2 s, exit, hand-off, observe 91.0 s, return, recover 138.6 s, re-enter; observes `Brow_Panel_Fixtures_02` / `WF_a5a1c22dcf381d66` (FORWARD_SHIELD) at 1.54 m | PASS as natively |
| EVA and drone | `--eva --check-eva-ops` in the browser: 44 checks, 1,144.9 s simulated | PASS as natively |
| Flight | Explore Exterior's Fly the ship opens `#helm`; `--helm --check-flight` in the browser (2,121 frames) | PASS as natively |

The play page accepts only listed engine arguments, and `--check-worker` and `--check-inspection` are not listed; for those two legs
the served copy of the page had them appended in memory (`allowlist_widened` in `results/journey.json`). Engine, pack and scenes are the
published ones. CI's touch walk (walk part, 22/22 on this commit and live) covers the touch-driven session and helm on the phone; the
worker and inspection are not touch-driven in any browser check yet.

## 3. Component identity

| Item | Viewer / build page (COAST export) | Play package (DOCKED export) |
| --- | --- | --- |
| Nodes | 5,807 | 5,809 |
| `Brow_Panel_Fixtures_02` | `WF_a5a1c22dcf381d66` | `WF_a5a1c22dcf381d66` (and the inspection's observation) |
| Shared nodes with a different component | 0 | 0 |
| Nodes only in this export | 206: EYE lance poses, Shield damage cells (29), field zone, thermal glow and health cells (60) | 208: EYE lance poses, Instructor and Newcomer figures (92 parts) |
| Nodes the #79 closure removes / reshapes | 248 / 3 | 248 / 3 |

Posed mechanisms take a new node per preset; displays exist only in COAST and the figures only in the walk. A path that names a
mechanism by node would not find it in the other export; every path today names components by `component_id` through the manifest,
so this holds.

**Inspection target under the candidate** (Python port of `inspection.gd pick_target`, same constants, the #79 A1 patch):

| | Production | #79 candidate |
| --- | --- | --- |
| Fixtures / truss segments checked | 216 / 412 | 216 / 36 |
| Target | `BROW_FIX_018`, (177.24, 8.61, -10.27), 75.05 m from the hatch | `BROW_FIX_024`, (177.24, 10.27, -8.61), 75.03 m |
| Component | `Brow_Panel_Fixtures_02` | `Brow_Panel_Fixtures_02` (fixture meshes unchanged) |

The build page would still follow the right part; the inspection would land on a different fixture of it. If the candidate is adopted,
the inspection should keep its target by component and position (or a stored fixture ID), not by list index.

## 4. The flight with the candidate mass

| | Production | Reconciled nominal (+302.9 t) |
| --- | --- | --- |
| Departure mass | 18,810.8 t | 19,113.7 t |
| Burns | 19.42 h + 19.48 h | 19.76 h + 19.83 h |
| Coast | 177.1 h | 176.4 h |
| Exhaust used | 129.0 t | 131.4 t |
| Checks | 15/15 | 15/15 |

Same 9-day transfer, thrust cap, exhaust velocity, epoch and orbits (CANDIDATE, #88). The helm flies `wf_flight_v1.json`, the
production numbers; adopting the candidate would regenerate it.

## 5. Against #85 and #86

| Measure | #85 / #86 | This study | Class |
| --- | --- | --- | --- |
| Cold download before the first interior control | 82.4 MB (47.0 MB gzip) | 82.52 MB in 4 requests | LOCAL, EMU |
| Engine running / first touch control | 2.2 / 4.0 s (#85); 2.92 / 5.75 s by taps (#89) | 5.1 / 5.4 s | EMU+SW, loopback |
| Frame interval at the welcome | 350 ms p50 moving (#85) | 300 ms p50, 300 ms p95 (welcome, still) | SW |
| JS heap at first control | 13 MB (#85) | 99.9 MB | EMU+SW; the walk now loads the session, worker, inspection and flight scripts |
| Helm at 10,000x | 7.4-7.6 fps (#93) | not re-measured | EMU+SW |
| Formula edit to first verdict | 50 s (#86); 5.0 s after #87 | not re-measured | LOCAL |
| Component edit (`components/forward.py`) to draft previews | MISSING (#86) | 83 s: spec 4 s, FORWARD_SHIELD build 46 s, fingerprint 8 s, three draft views 25 s | LOCAL |
| Same with untracked `_site/` and `_characters/` in the tree | | 231 s: `checks` widens to 66 test modules (72 s) and a whole-ship build (122 s) | LOCAL |
| Whole site from a clean tree | 9.7 min (#85) | 12.7 min (vehicle 2.2 min with characters 3.3 min in parallel, web 9.4 min) | LOCAL |
| Main push to live / to all live checks | 29.2 / 45.6 min (#86) | 31.7 / 51.1 min | CI, DEPLOY |
| Reuse of one component across paths | | geometry 0 lines; identity 1 line per path (`sequence.toml` `component`, `inspection.gd` `COMPONENT_PREFIX`); the session's place lookup is generic | LOCAL (code) |
| Cost of the path that reused it | | #92 build trace 448 lines (156 data, 207 page code), #91 inspection 745 lines (502 in its own scripts and check) | LOCAL (diffs) |

Device performance is **PENDING (HW)** for every row: no real phone was available, and #85's thresholds (section 8 there) still wait for
the reference phone (#85 D1). Software and emulated numbers rank work only.

## 6. Limits

- No real-device measurement, no network-shaped download, no measurement on the live host from this container.
- The local site is `-dirty` for the reason below and carries the study's untracked files; its geometry, package input key and checks
  are those of 43a2523.
- The worker and inspection run in the browser only with the argument allowlist widened in the test copy; adding the two checks to the
  allowlist (and to a CI part) is a small later change, not made here.
- The candidate's effects are computed in memory from its pinned results; no reconciled geometry was exported or walked.

## 7. Findings for later pieces

| ID | Finding | Evidence | Suggested owner |
| --- | --- | --- | --- |
| F1 | `tools/character_loop.py` writes `generate_s` timings into the tracked `references/p1_human_system.json` on every character build, so `web_export` (`git status --porcelain --untracked-files=no`) always finds the tree dirty | `git diff` after a build: 4 timing lines | #86 stale-output gap |
| F2 | Untracked build output in the working tree widens `checks` selection to everything | 231 s against 83 s for one component edit | iteration cost (#87 follow-up) |
| F3 | `BROW_FIX_NNN` is a list position | candidate target 024 against 018 | adoption of #79 |
| F4 | Worker and inspection checks have no browser part | section 2 | play page / CI |
