<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #85, WF-1 of program #84; nothing promoted, no production edit; REPORT section 10 adds the WF-5 session measurements, #89) |
| Question | Issue #85: on the same pinned ship scene (ring A deck at the walk's spawn, the exterior, the touch path), how do the production Godot Web build and a small browser-native three.js prototype compare in cold bytes, time to control, sustained frame times, memory, visuals and iteration time; what do WebGL 2 / WebGPU availability, GitHub Pages, licences and authoring cost add; which path should the program take, and at which measured thresholds would that change? |
| Model base | main 4a4dc1f; geometry baseline `baseline_hardening_reconcile_22` (diff 0); DOCKED package `wayfarer_docked.glb` sha256 `81a8fb79bfb3e23c`; Godot 4.7.2, three.js 0.170.0 |
| Salvaged from | none |
| Open owner questions | none blocking; D1-D3 in REPORT.md section 9 are decisions for later program pieces |
| Review | REPORT.md; data `results/summary.json`, `results/runs.json`, `results/session/`; stills `results/stills/` |

# Mobile browser runtime: Godot Web against a browser-native prototype (#85, WF-1)

Result: [REPORT.md](REPORT.md). Data: `results/summary.json` (medians, payload bytes, delivery estimate), `results/runs.json` (every
cold run). Code: `prep.py` (stages the prototype beside a built site from the walk's own DOCKED package), `prototype/` (the
browser-native page), `bench.mjs` (one cold Chromium run of either runtime, the same protocol for both), `summarize.py`, `session_bench.mjs` (the WF-5 visitor session, REPORT section 10). Lab code: the
build, CI and the site never read it.

## Function, fixed constraints, freedom

- Function: evidence for program #84's runtime choice before any visitor-path piece builds on it.
- Fixed: the approved geometry and the published walk (nothing production changes); GitHub Pages (static files, no headers, so no
  threads); open-source tools without per-user royalties; Godot remains the production engine unless the owner decides otherwise
  on evidence (#84 constraint).
- Unknown: every real-device number. The container renders WebGL with SwiftShader on four CPU cores, so frame times here are SW
  (relative only); no phone, GPU or real mobile network was available.
- Freedom: the prototype's form (three.js, the engine the site's viewer already ships) and the benchmark protocol.

## Decisions

- The prototype loads the very `wayfarer_docked.glb` the Godot walk imports, recompressed (meshopt and Draco by gltf-transform 4.2.1),
  starts at the walk's ring A spawn from `wf_sim_rig.json` and copies the walk's light and resolution rules (colour ambient 0.18,
  AgX, the nearest 16 emitter lamps within 14 m, touch density 1.25 CSS px with the 0.35 adaptive floor). It has no physics, doors,
  characters, HUD or simulations: it measures the rendering and delivery floor of a browser-native path, not a finished experience.
- Exterior: Godot's EVA Operations has no touch controls yet (its launcher says so), so the exterior comparison runs at desktop size
  with a mouse drag for both runtimes; one phone-size run of each is kept for memory and bytes.
- Delivery times over mobile links are an ESTIMATE from the measured gzip bytes and stated link profiles, kept apart from measurements.
