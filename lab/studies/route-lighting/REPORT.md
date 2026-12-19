# Worker route lighting (#148): report

Model base main 42140d1, quick pipeline geometry diff 0, Godot 4.7.2 Compatibility. Before = main, after = this change, both in the
same play project built by `workflow.py web` from one vehicle and character run. Evidence class SW: native Godot on Mesa llvmpipe
under Xvfb, 4 cores, 1280x720, one run per state and setting, no other load; relative only, never a device result. No HW number
exists: the reference phone and desktop rows belong to #145. Data: `references/evidence/gfx_route_lighting_148.json`, `results/`.

## 1. What the route looked like

Six stops of the #90 worker route, reached by the walk's own inputs (`route_views.gd`): the ring A deck at the start, halfway up the
crew tube, the transfer drum at its restraint, the trunk at the port, the trunk handholds between hatch frames 2 and 3, the work
station at the storeroom port. Before, every stop read as one pale grey: light-grey shells and fit-out lit from all sides at once.
Two causes, found by trying one change at a time (`--try=`):

- **The key light reached inside the hull.** The dim inspection key light (a display light for the exterior, no sourced sun) has no
  shadows, so it lit every interior surface facing it through the walls. In the trunk it painted one half of the tube and left the
  other to the fill.
- **16 lamps on, 8 per mesh.** The walk turned on the 16 nearest emitter lamps, but Compatibility lights a mesh with at most 8 omni
  lights and does not choose the nearest. With the key light gone, the near trunk wall fell dark: it was lit by 8 far lamps. Capping
  at the 8 nearest and raising the project's per-mesh limit to 16 gave the same image (variants c and d); the cap halves the lights.

## 2. What changed (rendering only)

- `godot/scripts/excursion/excursion.gd`: the 8 nearest lamps within 14 m are on (was 16); the key light lights only the meshes
  whose manifest zone is EXTERIOR or SHELL (moved to their own visual layer); fill 0.18 to 0.14; the view lamp 0.35 to 0.3.
- `godot/scripts/controls/quality_ladder.gd`, `wf_quality.gd`: the top Graphics rung also turns on Godot's screen-space ambient
  occlusion in the walk. The first step down drops it, so Medium, Low and an Auto device under load keep the #124 cost.
- Unchanged: geometry, colliders, physics, mechanisms, IDs, PMDS materials and `[look]` appearances, the diagnostics, the 2-D
  interface, the Graphics setting and its storage, EVA Operations and the helm.

## 3. Matched views (High, before left, after right)

`results/<stop>_before_after.jpg`. The deck: shelves, overhead and deck separate by light and contact shade instead of one wash.
The crew tube: nearly unchanged (its own lamps already lit it; the key light hardly reached it). The trunk: an evenly lit tube with its lamp bands, the ladder
and rails as dark bars against it, instead of a half-lit, half-dark shell. The work station: the rails and the blue wayfinding band
stand out from the wall. Materials themselves are unchanged: the shells stay proxy grey by the `[look]` rule (physics-locked
surfaces get no hero finish), so material clarity here comes from light only.

## 4. Cost (SW, frame time p50 / p95 in ms, 120 frames held at rest)

| Stop | draw calls | High before | High after | Low before | Low after |
| --- | --- | --- | --- | --- | --- |
| 1 deck | 468 | 354 / 468 | 331 / 412 | 206 / 252 | 195 / 242 |
| 2 crew tube | 424 | 307 / 370 | 300 / 352 | 193 / 218 | 184 / 220 |
| 3 transfer drum | 705 | 401 / 453 | 356 / 420 | 237 / 265 | 250 / 297 |
| 4 trunk port | 1,974 | 823 / 922 | 724 / 841 | 487 / 512 | 474 / 529 |
| 5 trunk handholds | 1,561 | 805 / 893 | 707 / 867 | 497 / 576 | 506 / 593 |
| 6 work station | 493 | 467 / 543 | 435 / 517 | 304 / 356 | 290 / 313 |

- High: 2 to 12 % cheaper per frame at p50 although it adds ambient occlusion: half the lamps cost more than the occlusion pass on this
  renderer. Video memory 104.7 to 113.3 MB (the occlusion buffers). Draw calls and primitives unchanged.
- Low: the same within the run-to-run spread (about ±5 % here); video memory unchanged at 96.4 MB.
- SW frame times rank the lighting cost, not a GPU's: llvmpipe shades on the CPU. Whether ambient occlusion pays on a phone GPU is
  open; the Auto ladder drops it first either way.

## 5. Outstanding gates

- HW (#145): the six stops on the reference phone and a desktop at High and Low, frame time and memory, against these SW records;
  the occlusion's GPU cost is the number to watch. If it costs a phone more than a rung step, move it off Auto's top rung there.
- Owner look review of the six sheets before the same light rule spreads beyond the route (WEB_GRAPHICS section 4, GFX-3).
- Not attempted, by scope: appearance changes (ship-wide `[look]` data), new lights, shadows, probes or lightmaps (GFX-5).
