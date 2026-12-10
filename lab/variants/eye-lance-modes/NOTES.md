<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Variant |
| Status | ACTIVE (DPA-3 candidate; nothing promoted) |
| Question | DPA-3 (issue #48, program #45): can the released EYE telescopes move from the Brow wells onto deployable turrets aft of the Brow (E1) that look forward, aft and off-axis on demand, and can a telescoping stern Dust Lance (L1) stand ahead of the leading engines in braking, coordinated with the EYE and the protective plume without shared single-point failures? |
| Model base | main 7029cb3; `data/architecture/fiji_crown.json` inputs_hash 3940e6e3b638701d (FICTIONAL_PRODUCTION); geometry baseline `references/baseline_hardening_reconcile_22`; DPA-1 `results/dpa1.json` 1fff304ea7bbaf74; DPA-2 `results/dpa2.json` 1d355552535d58b4 |
| Salvaged from | none |
| Open owner questions | Q1-Q5 in REPORT.md section 10 (E1 geometry, Lance length inside or past the envelope, cowl thickness, the Brow wells, release of the candidate) |
| Review | REPORT.md, `figures/`, `renders/dpa3_replay.mp4`; review file `REVIEW_DPA3.blend` in the project files `dpa3/` (opens on its own, nothing to run) |

# Deployable EYE turrets and directional stern Dust Lance (DPA-3)

Result: [REPORT.md](REPORT.md). Data: `results/dpa3.json` (with the built-ship evidence from `results/dpa3_geometry.json` merged in
as `geometry`). Figures: `figures/`. Replay: `renders/dpa3_replay.mp4`.

## Function, fixed constraints, freedom

- Function: owner directions D3 (E1 aft-of-Brow EYE turrets, wells kept until review), D4 (L1 telescoping stern Lance) and D5
  (investigate passive stern protection), accepted 2026-12-10 as candidate directions only. Four turrets swing out past the Brow
  silhouette and point; one mast runs out from the hub aft face toward the leading side in braking.
- Fixed: the released ship, Brow, Crown, forward Lance, EYE optics and envelope (nothing in `src/`, `data/` or the baseline changes);
  DPA-2 L4 poses; D2 (FD-DPA-P declared, effectiveness OPEN, zero credit); D6 (10 and 30 degree display half-angles); the canon
  Lance boundary (acts on charged and ionised matter only); the EYE optical values (canon OPEN stays OPEN).
- Freedom (all CANDIDATE, every one listed in `results/dpa3.json` "assumptions"): hinge position and arm length, head and cowl sizes,
  stage count and radii, timings, areal densities, the replay timeline.

## Decisions

- Turrets hinge 2.5 m aft of the Brow rim at r 43.5 m and swing aft through 180 degrees, so the stowed head sits inside the Brow
  shadow and the deployed head stands 5.1 m outside it. Swinging aft keeps the arm clear of the Crown and the rim at every angle.
- The Lance stays inside the 390 m envelope (tip at x -199.996). The DPA-1 8 m alternative is computed and shown, not adopted (Q2).
- Clearances and line of sight come from the built ship (BVH of every evaluated mesh, 1.77 M triangles), not from proxies; plume cones
  are intersected analytically to 10 km.
- No defense efficacy is credited anywhere: the exposure tables are Science Baseline (no field, plume, Crown or veil credit).
- Coordination is by state only: each subsystem has its own actuator, feed, controller and passive safe state (REPORT section 6).
- Renders are Workbench as in DPA-2. Production plume and L4 glow effects are hidden in the review file; the variant draws the DPA-2
  cones itself.
- Pitfalls: mathutils vectors are float32, so ray-cone hits need a tolerance of 1e-3 (1+|z|); sky-map cells use one-character codes.

## Reproduce

```
python3 lab/variants/eye-lance-modes/poses.py                          # ~1 s: results/dpa3.json
python3 lab/variants/eye-lance-modes/tests/test_poses.py               # ~2 s
/snap/bin/blender -b --factory-startup --python lab/variants/eye-lance-modes/analyze.py   # ~30 s: results/dpa3_geometry.json, needs the built assets
python3 lab/variants/eye-lance-modes/poses.py && python3 lab/variants/eye-lance-modes/figures.py
/snap/bin/blender -b --factory-startup --python lab/variants/eye-lance-modes/make_review.py -- --out runs/dpa3-review/REVIEW_DPA3.blend   # ~4 min
/snap/bin/blender -b runs/dpa3-review/REVIEW_DPA3.blend --python lab/variants/eye-lance-modes/render_review.py -- --out runs/dpa3-review --stills --engine WORKBENCH --size 1280 720
R="/snap/bin/blender -b runs/dpa3-review/REVIEW_DPA3.blend --python lab/variants/eye-lance-modes/render_review.py -- --out runs/dpa3-review --engine WORKBENCH --fast --size 960 540 --replay --step 2"
$R --replay-camera CAM_DPA3_SHIP
$R --replay-camera CAM_DPA3_BROW_WIDE --frames 1 244
$R --replay-camera CAM_DPA3_STERN --frames 101 290
python3 lab/variants/eye-lance-modes/make_film.py lab/variants/eye-lance-modes/renders/dpa3_replay.mp4 runs/dpa3-review/replay_ship runs/dpa3-review/replay_brow_wide runs/dpa3-review/replay_stern --step 2
```
