<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #115, C2 of program #114; nothing promoted, no production edit, no engine switch) |
| Question | Issue #115: on one representative interactive slice with the same pinned ship, lamps, character, HUD, collisions, door and touch route, matched in resolution, camera and quality, how do Godot Web and three.js compare in frame p50/p95, startup, memory, licensing and migration effort, and where is parity still missing? |
| Model base | main 9fc1ba8; geometry baseline `baseline_ech_low_tabs_111` (quick pipeline diff 0); DOCKED `wayfarer_docked.glb` sha256 `0176ade6a77e49b0`; `newcomer.glb` `186c37a23de1dbbe`; Godot 4.7.2, three.js 0.170.0 |
| Salvaged from | `lab/studies/mobile-runtime` (#85): lamp rules, light calibration, bench protocol and process memory reading |
| Open owner questions | none for this study; any engine switch stays a separate owner decision (#114) |
| Review | REPORT.md; data `results/summary.json`, `results/route/`; side-by-side stills `results/stills/` |

# Runtime parity: Godot Web and three.js on the same visitor slice (#115, C2)

Result: [REPORT.md](REPORT.md). Code: `prep.py` (stages the slice beside a built site from the very files the Godot walk imports),
`slice/` (the three.js parity slice), `bench.mjs` (one cold Chromium run of either engine along the shared route), `summarize.py`.
Lab code: the build, CI and the site never read it.

## Function, fixed constraints, freedom

- Function: the like-for-like evidence #85 could not give, because its prototype had no character, HUD, collisions or doors.
- Fixed: the approved geometry and the published walk (nothing production changes); GitHub Pages; open-source tools only; Godot stays
  the production engine (#114: no engine migration or production export replacement).
- Unknown: every real-device number. The container renders WebGL with SwiftShader on four CPU cores (SW, relative only), the phone is
  an emulated viewport (EMU).
- Freedom: the slice's code and the route protocol.

## Decisions

- The slice is a second implementation of the walk's rules for this one route, read from the walk's own inputs: the DOCKED GLB
  (meshopt), the manifest emitters with the walk's nearest-16-within-14 m lamp rule and camera lamp, the newcomer GLB with its idle,
  walk and run clips and the `locomotion` parameters from `characters.json`, the RING_A circuit stage of `wf_sim_rig.json` for the
  colliders (its boxes, its corridor segments and its door slabs, as `build.gd` builds them), the door leaves found through the manifest
  as `excursion.gd` finds them, the follow camera (2.4 m behind, 0.55 m up, FOV 75 vertical, near 0.03 m) and the touch adaptive
  resolution rule (1.25 CSS px, floor 0.35, 24-45 fps band, 6 s warm-up).
- Collisions are kinematic (two body spheres pushed out of oriented boxes, corridor width clamped to the segment), not a physics
  engine: enough to stop at the same closed door (2.59 m against Godot's 2.61-2.62 m) and to pass the same opening.
- The HUD copies the touch layout at the same CSS positions (stick, Use, View, Jump, top row, goal and hint panels, ring map), so
  the same taps drive both engines; only the stick and Use act.
- The route: 24 s pre-roll so both engines sit at the 0.35 resolution floor, 7 s stick forward to door A1P, tap Use, 2.5 s, 8 s
  stick forward through the door. Frames are logged over the whole route.
