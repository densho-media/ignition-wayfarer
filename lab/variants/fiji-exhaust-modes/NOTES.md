<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Variant |
| Status | ACTIVE (DPA-2 candidate; nothing promoted) |
| Question | DPA-2 (issue #47, program #45): can the aft L4 collimating-loop assembly of every Fiji engine translate between a narrow propulsion pose and a wide braking pose on the real engine geometry, and what do the stroke, mechanism, states and interfaces look like? |
| Model base | main 3cdceec; `data/architecture/fiji_crown.json` inputs_hash 3940e6e3b638701d (FICTIONAL_PRODUCTION); geometry baseline `references/baseline_hardening_reconcile_22`; DPA-1 `results/dpa1.json` 1fff304ea7bbaf74 |
| Salvaged from | none |
| Open owner questions | R1-R4 in REPORT.md section 9 (WIDE stroke 0.99 m vs relocating the lead turret, three-stage struts, mixed-pose rule, release of the candidate) |
| Review | REPORT.md, `figures/`, `renders/dpa2_replay.mp4`; review file `REVIEW_DPA2.blend` in the project files `dpa2/` (opens on its own, nothing to run) |

# Reconfigurable Fiji exhaust assembly (DPA-2)

Result: [REPORT.md](REPORT.md). Data: `results/dpa2.json`. Figures: `figures/`. Replay: `renders/dpa2_replay.mp4`.

## Function, fixed constraints, freedom

- Function: the DPA-1 X1 candidate (owner direction D1, 2026-12-10) on the actual Distributed Fiji Crown engines: the L4 group
  retracts forward toward L3 with the engines off, latches carry thrust, the plume display changes from narrow white to wide cyan.
- Fixed: the released engine, cage, placements and envelope (nothing in `src/`, `data/` or the baseline changes); 0.016 c, 2,400 K,
  21.77 MN, 0.25 g; D2 (FD-DPA-P declared, effectiveness OPEN, zero credit); D6 (10 and 30 degree display half-angles).
- Freedom (all CANDIDATE, listed in `results/dpa2.json` "assumptions"): clearance and margin, the strut and latch concept, the timing
  inside the flip, the replay timeline.

## Decisions

- The moving set and every clearance come from `fiji_crown.parts`, not the screenshot. The stroke check runs every rigid carriage part
  against every fixed part (boxes for rings, sampled centre lines for tubes); DPA-1's 1.456 m was the coil against L3 only.
- Production engines are hidden in the review file, never deleted; the variant redraws the fixed parts with the production family
  grouping and materials (`components/vertex.py`) and adds the moving parts with a WIDE shape key each.
- The film burns its captions in with ffmpeg from `poses.PHASES`, the same table the review file keys its timeline from.
- Renders are Workbench (engineering look, software rendering in the cloud): Eevee took about 5 min a frame here. Stills use shadows and
  cavity at 1280x720; replays use `--fast` at 960x540. Figures are those stills scaled to 960 px with a 192-colour palette.

## Reproduce

```
python3 lab/variants/fiji-exhaust-modes/poses.py                       # ~10 s: results/dpa2.json
python3 lab/variants/fiji-exhaust-modes/tests/test_poses.py            # ~20 s
/snap/bin/blender -b --factory-startup --python lab/variants/fiji-exhaust-modes/make_review.py -- --out runs/dpa2-review/REVIEW_DPA2.blend   # ~2 min, needs the built assets
/snap/bin/blender -b runs/dpa2-review/REVIEW_DPA2.blend --python lab/variants/fiji-exhaust-modes/render_review.py -- --out runs/dpa2-review --stills --engine WORKBENCH --size 1280 720
R="/snap/bin/blender -b runs/dpa2-review/REVIEW_DPA2.blend --python lab/variants/fiji-exhaust-modes/render_review.py -- --out runs/dpa2-review --engine WORKBENCH --fast --size 960 540 --replay --step 2"
$R --replay-camera CAM_DPA2_SHIP --frames 1 240                      # ~6 min each in software rendering
$R --replay-camera CAM_DPA2_STERN
$R --replay-camera CAM_DPA2_ENGINE_END --frames 49 169
python3 lab/variants/fiji-exhaust-modes/make_film.py lab/variants/fiji-exhaust-modes/renders/dpa2_replay.mp4 runs/dpa2-review/replay_ship runs/dpa2-review/replay_stern runs/dpa2-review/replay_engine_end --step 2
```
