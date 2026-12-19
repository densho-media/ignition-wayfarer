<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #148, piece of program #144; the evidence behind the lighting change in `godot/scripts/excursion/excursion.gd` and `godot/scripts/controls/quality_ladder.gd`) |
| Question | Issue #148: can the worker route from ring A to the trunk work station read more clearly (light, materials, handholds) in the Godot walk without geometry, physics or diagnostic changes, at a known frame cost and with the Low fallback intact? |
| Model base | main 42140d1; geometry baseline `baseline_ech_low_tabs_111` (quick pipeline diff 0); Godot 4.7.2 Compatibility |
| Salvaged from | `godot/scripts/excursion/check_worker.gd` (#90: the route and its inputs), `lab/studies/adaptive-quality` (#124: the Graphics rungs and `--graphics=` pinning) |
| Open owner questions | the reference phone (#85 D1) for the HW rows, recorded under #145 |
| Review | REPORT.md; stills and data in `results/` |

# Worker route lighting (#148)

| File | Does |
| --- | --- |
| `route_views.gd` | drives the walk's own inputs along the #90 worker route (deck, crew tube, transfer drum, trunk port, trunk handholds, work station), stops at rest at each, holds the view, takes a still and records frame time p50/p95, draw calls, primitives, video memory, lamps on and the Graphics rung; `--try=` applies exploration variants after the walk is ready |
| `analyze.py` | before and after records into `references/evidence/gfx_route_lighting_148.json` and side-by-side sheets in `results/` |

Run (native Godot under Xvfb and Mesa llvmpipe; deterministic stops with `--fixed-fps 60`; rendering is off between stops):
`xvfb-run -s "-screen 0 1280x720x24" godot-4 --path <play project> --rendering-driver opengl3 --fixed-fps 60 --resolution 1280x720 --script $PWD/lab/studies/route-lighting/route_views.gd -- --capture-route --graphics=high --out=<dir>`.
The play project is `runs/<web run>/play/godot` from `workflow.py web`. About 12 min per run here.

## Function, fixed constraints, freedom

- Function: a worker going on shift sees where to go and what to hold: surfaces separate by light, the rails and ladders read as
  objects, the trunk reads as a tube with lamps along it.
- Fixed: geometry, colliders, physics, mechanisms, IDs, PMDS materials and the `[look]` appearances (a whole-ship data change), the
  diagnostics, the 2-D interface, the Graphics setting and its storage.
- Unknown: every real-device frame time (HW PENDING, #145).
- Freedom: the walk's runtime light (fill, view lamp, which lamps are on, what the key light reaches) and the post effects the
  Compatibility renderer offers.

## Decisions

- Lamps on: the 8 nearest, not 16. Compatibility lights at most 8 omni lights per mesh and does not pick the nearest; with 16 on, a
  near wall of the trunk was lit by far lamps and fell dark once the key light no longer reached it (variants a, c and d: capping at 8
  and raising the project's limit to 16 gave the same image; the cap halves the lights instead of doubling the shader).
- The inspection key light reaches only the exterior and shell meshes (their own visual layer): a light standing for daylight on the
  hull has no business inside the pressure hull, and inside it flattened every surface facing it.
- Fill 0.18 to 0.14 and the view lamp 0.35 to 0.3, so the route's lamps model the space.
- Screen-space ambient occlusion on the top Graphics rung only: the first step down drops it before any pixels, so Medium, Low and an
  Auto device under load keep the #124 cost.
- Not done: no material or appearance change (the physics-locked shells stay proxy grey by the `[look]` rule, and an appearance change
  is ship-wide); no new lights, shadows, probes or lightmaps (GFX-5 needs HW evidence first).
