# Runtime parity: Godot Web and three.js on the same visitor slice (#115, C2 of #114)

Study, ACTIVE. Lab work, not canon; nothing in production changed and no engine switch is proposed. Evidence classes as in
docs/WEB_GRAPHICS.md section 9.1: **SW** (SwiftShader software WebGL, 4-core cloud container: relative only, never device
performance), **EMU** (emulated phone viewport, touch, CPU throttling), **MEASURED** (bytes, counters, process memory),
**ESTIMATE** (computed under stated assumptions), **SOURCE** (cited). No real phone or GPU was available: every HW row is
**PENDING (HW)**.

## 1. Answer

On a slice that both engines now perform the same way (same ship, lamps, character, HUD layout, collisions, door and touch route, at
the same resolution floor and camera), **frame cost is close and delivery and memory are far apart**, which is what #85 found with a
much thinner prototype:

- **Frames (SW+EMU):** route p50 / p95 350 / 483 ms in Godot against 317 / 467 ms in three.js (2.7 against 3.1 fps), both at
  render scale 0.35, medians of 3 cold runs. With 4x CPU throttling 467 / 617 against 400 / 500 ms. The three.js slice is about 10 %
  faster at the median while Godot also runs Jolt physics, the controls system, learning and worker logic on the same thread. This is
  no evidence that a switch would make the walk smoother on a phone GPU.
- **Startup and bytes (MEASURED, ESTIMATE):** first control 5.1 s against 2.4 s on loopback (14.8 against 5.1 s at 4x CPU);
  82.9 MB (47.5 MB gzip, about 32 s on typical 4G) against 21.8 MB (7.2 MB gzip, about 5 s).
- **Memory (MEASURED, SW GPU process):** 943 against 480 MB PSS for the tab (renderer 434 against 206, GPU process 394 against 174).

**Conclusions withheld where parity is missing.** The byte and memory gaps compare the whole production pack (every experience,
three characters, all simulations, the full controls system) with a slice that loads one ship and one character, so they do not show
what a complete three.js product would weigh. They do show how much of the Godot cost is content the walk's first minute does not
need, which is the subject of C1 (#116) and C4/C5, not of an engine choice. Nothing here supports an engine switch; the #85
decision thresholds (its REPORT section 8) stand, and a switch stays a separate owner decision.

## 2. Pinned inputs

| | |
| --- | --- |
| Commit | main `9fc1ba8` (branch `claude/115-runtime-parity` from it) |
| Geometry | `baseline_ech_low_tabs_111`, quick pipeline diff 0 (changed 0, added 0, removed 0) |
| DOCKED package | `wayfarer_docked.glb` sha256 `0176ade6a77e49b0…` (72.6 MB, 1,856,870 triangles), `manifest_docked.json` `08d56694…`, `wf_sim_rig.json` `b261db17…` |
| Character | `newcomer.glb` `186c37a2…` (5.3 MB, clips idle, walk, run, …), `characters.json` locomotion parameters |
| Godot build | 4.7.2 stable, `walk-b5bd6db97911.html`, engine wasm 39.5 MB, pack 43.1 MB, built locally with CI's commands |
| three.js | 0.170.0 (the site's pinned copy), DOCKED recompressed by gltf-transform 4.2.1 meshopt (15.5 MB) |
| Browser | Playwright Chromium headless shell, ANGLE on SwiftShader; phone profile 844 x 390 CSS px, DPR 3, touch (EMU) |

Record: `results/prep.json` (hashes, staged file sizes), `results/route/*.json` (every run, with its position track).

## 3. The slice and what is matched

| Element | Godot Web (production walk) | three.js parity slice | Parity |
| --- | --- | --- | --- |
| Ship | DOCKED GLB imported into the pack | the same GLB, meshopt | same geometry; different importers and shading pipelines |
| Lamps | manifest emitters, nearest 16 within 14 m every 0.25 s, camera lamp 9 m | the same rule and camera lamp; Godot energy x0.65 x4 (PROTOTYPE calibration from #85) | rule matched, energy by eye |
| Character | newcomer, speed-indexed idle/walk/run blend tree | the same GLB, idle/walk/run weights by the same walk/run band | matched; no lean, step or turn clips |
| HUD | touch layout: stick, Use, View, Jump, Map/Outside/Helm/?, goal, hint, ring map | the same buttons at the same CSS positions; only stick and Use act | layout matched, function partial |
| Collisions | Jolt capsule against the rig's RING_A boxes, segment trimesh and door slabs | kinematic body spheres against the same boxes and door slabs, corridor width from the same segments | same stop: 2.59 against 2.61-2.62 m |
| Door | A1P: Use within 1.4 m, 1.5 s slide along -X by travel, collider off when open | the same | matched |
| Camera | follow 2.4 m behind, 0.55 m up, FOV 75, near 0.03, ray-clipped | the same, clipped against boxes and doors only | matched on this route |
| Resolution | touch rule: 1.25 CSS px, adaptive to the 0.35 floor | the same rule; both at 0.35 for the whole measured route | matched |
| Route | spawn at the landing well mouth, 7 s stick, Use, 2.5 s, 8 s stick | the same taps | matched; both reached, opened and passed the door 4/4 |

Stills, top Godot, bottom three.js, same moments of run 1: `results/stills/1_spawn.jpg`, `2_door.jpg`, `3_through.jpg`.
Look: corridor, door frame, signage, guide lines and character read the same; the slice's ceiling lamps are brighter and its walls
flatter, Godot's goal text is the worker shift, the slice shows a fixed sentence, and the ring map is not rotated or labelled.

## 4. Results (phone, EMU + SW, medians of 3 cold runs unless noted)

| | Godot Web | three.js slice | Class |
| --- | --- | --- | --- |
| Transferred before control | 82.9 MB in 4 requests (pack 43.1, wasm 39.5) | 21.8 MB in 13 requests (ship 15.5, newcomer 5.3, code 0.9) | MEASURED |
| Same, gzip | 47.5 MB | 7.2 MB (ship 4.8, newcomer 2.2) | MEASURED |
| Delivery estimate slow / typical / fast 4G | 96 / 32 / 9.7 s | 15 / 5.2 / 1.7 s | ESTIMATE |
| First control (loopback) | 5.1 s (engine ready line 2.9 s; then the touch welcome) | 2.4 s | SW+EMU |
| Same, 4x CPU (1 run) | 14.8 s | 5.1 s | SW+EMU |
| Route frames p50 / p95 / max | 350 / 483 / 533 ms (2.73 fps) | 317 / 467 / 500 ms (3.12 fps) | SW+EMU |
| approach / door / through p50 | 350 / 350 / 350 ms | 317 / 333 / 300 ms | SW+EMU |
| Route frames, 4x CPU (1 run) | 467 / 617 ms (2.06 fps) | 400 / 500 ms (2.48 fps) | SW+EMU |
| Render scale over the route | 0.35 / 0.35 | 0.354 / 0.35 | SW |
| Stop at closed door A1P (z) | 2.61-2.62 m | 2.59 m | MEASURED |
| Draw calls / triangles | not exposed by the web build (GFX-1C) | 301-444 / 589-684 k | MEASURED |
| Tab memory PSS | 943 MB (renderer 434, GPU process 394) | 480 MB (renderer 206, GPU process 174) | MEASURED (SW GPU process) |
| JS heap | 15 MB (wasm heap is in the renderer PSS) | 28 MB | MEASURED |
| Console errors | none | none | MEASURED |

Against #85 (same container class, older main 4a4dc1f): Godot is unchanged within noise (82.4 MB, 350 / 433 ms, 985 MB). The
three.js side gained the character, colliders, doors, HUD and follow camera and still fits in 7.2 MB gzip and 480 MB; its median frame
went from 233 to 317 ms, mostly because the follow camera puts more of the corridor and the lit character on screen.

## 5. Parity gaps

| Gap | Effect on the comparison |
| --- | --- |
| Godot's pack carries every experience, three characters, simulations and the controls system; the slice carries one route | bytes, start and memory are product against slice: conclusion withheld |
| No physics engine in the slice (no gravity, Coriolis, jumping, acceleration, ladder) | Godot does more CPU work per frame; frame gap is an upper bound on what three.js would save |
| HUD buttons other than stick and Use are inert; no welcome, tips, controls setup, map labels or learning text | DOM HUD cost is small; Godot draws its HUD in the canvas |
| The slice's ring frame does not turn (the walk rotates ring frames at 4 rpm) | only the view through windows differs; nothing on this route |
| Lamp energy and the shading pipelines differ (Compatibility renderer against three.js physical) | visual parity close, not exact; see stills |
| Camera clipping uses boxes and doors, not the corridor trimesh | no difference on this straight route |
| Desktop profile not measured (Godot opens the controls setup first, as in #85) | phone only |
| No real phone, GPU or network | every frame, network and device memory number is PENDING (HW) |

## 6. Licensing

Unchanged from #85 section 6 (SOURCE, 2026-12-13): Godot 4.7.2 MIT (the play pages ship GODOT_LICENSE and GODOT_COPYRIGHT, Jolt is
MIT), three.js MIT (the viewer ships its LICENSE), meshoptimizer decoder MIT, gltf-transform MIT (build tool only). Either engine meets
#114's open-source, no-royalty constraint; a switch would change no licence obligation.

## 7. Migration effort

| | Measured | Class |
| --- | --- | --- |
| This slice | 399 lines of JavaScript and 42 of HTML, about half a day, reusing every exported input | MEASURED |
| Godot code behind the same route | excursion, locomotion, collider build, crew body, character rig, ring map and the touch and input controls: about 6,600 lines | MEASURED |
| Godot runtime in total | 18,904 lines in 55 non-check GDScript files (23,711 with the runtime checks), plus Jolt physics, the editor's scene tools and the CI runtime checks | MEASURED |
| A full three.js walk, EVA, trainings and checks | several months, with a second physics, controls and check stack to validate | ESTIMATE |

The slice shows that the exported data (GLB, manifest, rig stages, character clips and locomotion parameters) is engine-neutral
enough that a second runtime can reproduce a route faithfully in hours. That is useful for C1's lightweight first view and for future
comparisons; it does not make a migration cheap, because the cost lives in the behaviour the slice leaves out (section 5).

## 8. What this means for program #114

- Keep Godot as the production engine (no switch proposed; that would be a separate owner decision).
- The measured levers are packaging and first view, not the renderer: the walk's first minute needs the ship and one character
  (7.2 MB gzip in three.js form) but Godot fetches 47.5 MB first. C1 (#116, progressive delivery) and C4/C5 should start there.
- The slice and `bench.mjs` give C3 (#118) and C4 (#120) a like-for-like route to repeat on a real phone.
- Revisit an engine comparison only on HW numbers against #85 section 8, and only with the gaps of section 5 closed for the
  compared features.

## 9. Run it

```bash
# a built site (CI recipe): pipeline --quick --previews none --tests none; play-characters --out _characters; web --pipeline-run <run> --out _site --native --characters _characters
python3 lab/studies/runtime-parity/prep.py --site _site --generated runs/<web run>/play/godot/generated --three <three-0.170.0 package> --out <bench>
ln -s "$PWD/_site" <bench>/ignition-wayfarer; (cd <bench> && python3 -m http.server 8765 --bind 127.0.0.1) &
NODE_PATH=<global node_modules with playwright> node lab/studies/runtime-parity/bench.mjs --base http://127.0.0.1:8765 \
    --entry ignition-wayfarer/play/<walk entry> --engine godot|three --preroll 24 [--cpu 4] --out <runs> --tag <engine>-phone-<n>
python3 lab/studies/runtime-parity/summarize.py --runs <runs> --bench <bench> --out lab/studies/runtime-parity/results/summary.json
```
