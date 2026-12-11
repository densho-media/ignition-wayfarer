<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (DPA-4 candidate replay; nothing promoted) |
| Question | DPA-4 (issue #49, program #45), with the DPA-5 film (issue #50): on one deterministic clock, how do propulsion, observation and dust protection change across a single 0.016 c leg from rest to rest (accelerate bow first, coast, flip, brake engine first, arrive), and what does the ship meet on the way? |
| Model base | main 228b198; `data/architecture/fiji_crown.json` inputs_hash 3940e6e3b638701d (FICTIONAL_PRODUCTION); geometry baseline `references/baseline_hardening_reconcile_22`; DPA-1 1fff304ea7bbaf74, DPA-2 1d355552535d58b4, DPA-3 de25c79a27ecd07e |
| Salvaged from | none |
| Open owner questions | P4 in REPORT.md section 8 (release of the candidate); P1-P3 have candidate directions (verified rating as the demonstration profile, the seven scenarios, the reference export for the film) |
| Review | the page engineering/mission/, REPORT.md, the film `film/renders/dpa5_mission_film.mp4` (REPORT section 11) |

# The 0.016 c mission replay (DPA-4)

Result: [REPORT.md](REPORT.md). Data: `results/dpa4.json` (every scenario's rows, columnar, on the mission and display clocks) and
`results/dpa4_film.json` (the reference scenario's protection state for the film). Page: `tools/story_mission.py`, `web/engineering/mission.js`.

## Function, fixed constraints, freedom

- Function: one replayable timeline per scenario that drives speed, distance, mass, thrust, power, attitude, the L4 pose of every Fiji engine
  (DPA-2), the EYE turrets and the stern Lance (DPA-3), the forward Lance field and the Science Baseline dust count; a WOS Simulations page
  replays it with phase selection, pause and scrub.
- Fixed: the released ship and ledger (nothing in `src/`, `data/` or the baseline changes); 0.016 c; the verified 21.77 MN structural rating
  (#22, enforced by the structural trip); 0.25 g sizing; 2,400 K; the unadopted 0.0157 c four-burn compromise; D2 (FD-DPA-P declared,
  effectiveness OPEN, zero credit); the DPA-2 and DPA-3 states, timings and interlocks.
- Freedom (all CANDIDATE, listed in `results/dpa4.json` "assumptions"): the frame and path, the reference end point (a comparison distance),
  the survey window, fault timings, and the display clock.

## Decisions

- The reference scenarios fly at the verified 21.77 MN (constant flow at the Fiji exhaust speed, 47 % power), not at DPA-1's unthrottled
  46.1 MN: DPA-1's profile passes the verified structural rating from the first second and 0.25 g at the braking start. The drive's 0.25 g
  economy rating flies as one labelled comparison scenario.
- Wide braking keeps DPA-1's convention: same flow and power, 0.940 of the thrust.
- Dust counts reuse the DPA-1 faces and the dust-impacts rules unchanged, integrated along this timeline; checked against DPA-1's single
  leg to within 1 % when flown on DPA-1's profile (tests).
- The page interpolates the study's rows and computes nothing physical itself.

## The film (DPA-5)

`film/` turns the reference leg into a captioned film: `shots.py` (shot list, yaw, illustrative dust, all read from
`results/dpa4_film.json`), `make_scene.py` (REVIEW_DPA5.blend: the DPA-3 review ship with the DPA-2 engine ends appended and every
mechanism re-keyed on the DPA-4 display clock; the whole ship turns on one root while the velocity stays on world +X), `render.py`
(Workbench frames) and `make_film.py` (title, HUD, captions and end card with ffmpeg/libass; MP4, VTT sidecar, stills).
Function: show why each mode exists. Fixed: the DPA-4 rows, the DPA-2/DPA-3 geometry and states. Freedom: cameras, shot timing,
caption wording, the dust display scale. Decisions: the flip pivot is drawn at mid-stack (x = -20 m; the mass centre is not modelled
here); dust streaks scale with speed for display only; frames render at 12 fps and play at 24 fps output (each frame shown twice).

## Reproduce

```
python3 lab/studies/mission-replay/replay.py              # ~2 s: results/dpa4.json, results/dpa4_film.json
python3 lab/studies/mission-replay/tests/test_replay.py   # ~2 s
python3 tools/wos.py --out runs/wos-preview               # the site preview with engineering/mission/
python3 lab/studies/mission-replay/tests/test_film.py     # film timeline checks
# film (needs the built ship, assets/wayfarer/WF_WAYFARER_001.blend):
/snap/bin/blender -b --factory-startup --python lab/variants/fiji-exhaust-modes/make_review.py -- --out runs/dpa5-film/REVIEW_DPA2.blend  # ~2 min
/snap/bin/blender -b --factory-startup --python lab/variants/eye-lance-modes/make_review.py -- --out runs/dpa5-film/REVIEW_DPA3.blend     # ~2 min
/snap/bin/blender -b --factory-startup --python lab/studies/mission-replay/film/make_scene.py -- --dpa2 runs/dpa5-film/REVIEW_DPA2.blend \
    --dpa3 runs/dpa5-film/REVIEW_DPA3.blend --out runs/dpa5-film/REVIEW_DPA5.blend                                                      # ~40 s
R="/snap/bin/blender -b runs/dpa5-film/REVIEW_DPA5.blend --python lab/studies/mission-replay/film/render.py -- --out runs/dpa5-film --step 2 --frames"
$R 1 665 & $R 667 1331 & $R 1333 1993 & wait                                                                                          # ~65 min, 4 cores (SW)
python3 lab/studies/mission-replay/film/make_film.py lab/studies/mission-replay/film/renders/dpa5_mission_film.mp4 runs/dpa5-film/frames \
    --source-commit <commit of the scene code>
```
