<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (DPA-4 candidate replay; nothing promoted) |
| Question | DPA-4 (issue #49, program #45), with the DPA-5 film (issue #50): on one deterministic clock, how do propulsion, observation and dust protection change across a single 0.016 c leg from rest to rest (accelerate bow first, coast, flip, brake engine first, arrive), and what does the ship meet on the way? |
| Model base | main 228b198; `data/architecture/fiji_crown.json` inputs_hash 3940e6e3b638701d (FICTIONAL_PRODUCTION); geometry baseline `references/baseline_hardening_reconcile_22`; DPA-1 1fff304ea7bbaf74, DPA-2 1d355552535d58b4, DPA-3 de25c79a27ecd07e |
| Salvaged from | none |
| Open owner questions | P4 in REPORT.md section 8 (release of the candidate); P1-P3 have candidate directions (verified rating as the demonstration profile, the seven scenarios, the reference export for the film) |
| Review | the page engineering/mission/, REPORT.md, the current cinematic edition `film/renders/ec3_cinema_film.mp4` (EC-3 #107, REPORT section 13); historical: the engineering film `film/renders/dpa5_mission_film.mp4` (REPORT section 11) and the first cinematic edition `film/renders/dpa5_cinema_film.mp4` (#59, REPORT section 12) |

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
- EC-5 (#131): `model_base.baseline` in `results/dpa4.json` is provenance pinned at the 2026-12-11 run (DPA-4 reads no geometry).
  The results check accepts a recorded baseline label and compares everything else; do not re-run `replay.py` only to relabel it
  (REPORT section 14).

## The film (DPA-5)

`film/` turns the reference leg into a captioned film: `shots.py` (shot list, yaw, illustrative dust, all read from
`results/dpa4_film.json`), `make_scene.py` (REVIEW_DPA5.blend: the DPA-3 review ship with the DPA-2 engine ends appended and every
mechanism re-keyed on the DPA-4 display clock; the whole ship turns on one root while the velocity stays on world +X), `render.py`
(Workbench frames) and `make_film.py` (title, HUD, captions and end card with ffmpeg/libass; MP4, VTT sidecar, stills).
Function: show why each mode exists. Fixed: the DPA-4 rows, the DPA-2/DPA-3 geometry and states. Freedom: cameras, shot timing,
caption wording, the dust display scale. Decisions: the flip pivot is drawn at mid-stack (x = -20 m; the mass centre is not modelled
here); dust streaks scale with speed for display only; frames render at 12 fps and play at 24 fps output (each frame shown twice).

## The cinematic edition (#59)

`film/cinema.py` (shot list: each shot plays a stretch of the DPA-4 display clock over its own film time, so the film can hold, play the
flip as one continuous shot and replay a mechanism, labelled REPLAY), `film/make_cinema.py` (REVIEW_DPA5C.blend: the DPA-5 scene with the
selected candidates of #51 and #57 and the cinematic look), `film/render_cinema.py` (Eevee frames; every DPA-4 curve is evaluated by hand
at the shot's display frame so the render engine stays alive across frames) and `film/make_cinema_film.py` (title, phase labels, captions,
telemetry line, attitude inset, original synthesized score, end summary; MP4, VTT, JSON provenance, stills).
Function: explain the leg to a first-time viewer while keeping every state the engineering edition's. Fixed: the DPA-4 rows; the DPA-2/3
mechanisms; the selected candidates as their lab results give them. Freedom: cameras, shot timing, look, captions, music.
Decisions: the selected configuration is the #51 Brow closure (no wells, optics only in the turret heads) and the #57 collar-leg reroute and
Crown girder at the released station; the LOW tab move (conditional on a thermal check), the 2 m shift and ratings above 21.77 MN are not
shown. The candidates change the departure mass by at most about 18 t (0.1 %), far below what moves the timeline, so the DPA-4 leg is not
re-run; the end card says so. Dust fades inside the hull capsule and, while the wide envelope burns, 75 % of the grains entering it fade at
its edge with a faint glint (a SPECULATIVE visualization; zero credit). Narration: none, because the existing no-cost tooling has no
acceptable voice; captions and the VTT carry the text. Eevee renders 1 sample at 2560×1440 and the encoder downsamples to 1280×720
(supersampling costs nothing here: frame time is geometry-bound, not pixel-bound, in the software renderer).

## Reproduce

```
python3 lab/studies/mission-replay/replay.py              # ~2 s: results/dpa4.json, results/dpa4_film.json
python3 lab/studies/mission-replay/tests/test_replay.py   # ~2 s
python3 lab/studies/mission-replay/today.py               # results/leg_today.json: the same leg with today's ship (REPORT section 15)
python3 tools/wos.py --out runs/wos-preview               # the site preview with engineering/mission/
python3 lab/studies/mission-replay/tests/test_film.py     # film timeline checks
# film (needs the built ship, assets/wayfarer/WF_WAYFARER_001.blend):
/snap/bin/blender -b --factory-startup --python lab/variants/fiji-exhaust-modes/make_review.py -- --out runs/dpa5-film/REVIEW_DPA2.blend  # ~2 min
/snap/bin/blender -b --factory-startup --python lab/variants/eye-lance-modes/make_review.py -- --out runs/dpa5-film/REVIEW_DPA3.blend     # ~2 min
/snap/bin/blender -b --factory-startup --python lab/studies/mission-replay/film/make_scene.py -- --dpa2 runs/dpa5-film/REVIEW_DPA2.blend \
    --dpa3 runs/dpa5-film/REVIEW_DPA3.blend --out runs/dpa5-film/REVIEW_DPA5.blend                                                      # ~40 s
R="/snap/bin/blender -b runs/dpa5-film/REVIEW_DPA5.blend --python lab/studies/mission-replay/film/render.py -- --out runs/dpa5-film --step 2 --frames"
$R 1 665 & $R 667 1331 & $R 1333 1993 & wait                                                                                          # ~50 min, 4 cores (SW)
python3 lab/studies/mission-replay/film/make_film.py lab/studies/mission-replay/film/renders/dpa5_mission_film.mp4 runs/dpa5-film/frames \
    --source-commit <commit of the scene code>
```

Cinematic edition on the current production ship (EC-3, #107): build the production assets (`src/wayfarer/build/build.py`), run the
DPA-2 and DPA-3 review builders and `make_scene.py` above into `runs/ec3-film/`, then (no closure or habitat inputs: production carries them):
```
/snap/bin/blender -b --factory-startup --python lab/studies/mission-replay/film/make_cinema.py -- --dpa5 runs/ec3-film/REVIEW_DPA5.blend \
    --out runs/ec3-film/REVIEW_DPA5C.blend                                                                                            # ~1 min
R="/snap/bin/blender -b runs/ec3-film/REVIEW_DPA5C.blend --python lab/studies/mission-replay/film/render_cinema.py -- --out runs/ec3-film/out \
    --samples 1 --shadow-scale 0.5 --size 2560 1440 --step 2 --frames"
$R 1 1248 & $R 1249 2496 & wait; $R 2 1248 & $R 1250 2496 & wait                                                                     # see REPORT 13
python3 lab/studies/mission-replay/film/make_cinema_film.py lab/studies/mission-replay/film/renders/ec3_cinema_film.mp4 runs/ec3-film/out/frames \
    --source-commit <commit of the film code>
```

Cinematic edition (#59, historical; reproduce at its source commit d212a6f), after the steps above and the #51/#57 candidates:
```
/snap/bin/blender -b --factory-startup --python lab/variants/brow-eye-closure/gen_closure.py -- --out runs/brow-closure                   # ~20 s
/snap/bin/blender -b --factory-startup --python lab/variants/habitat-crown-bracing/make_review.py -- --out runs/hcb/REVIEW_HCB.blend     # ~3 min
/snap/bin/blender -b --factory-startup --python lab/studies/mission-replay/film/make_cinema.py -- --dpa5 runs/dpa5-film/REVIEW_DPA5.blend \
    --closure runs/brow-closure/FWD_CANDIDATE.blend --hcb runs/hcb/REVIEW_HCB.blend --out runs/dpa5-film/REVIEW_DPA5C.blend               # ~1 min
R="/snap/bin/blender -b runs/dpa5-film/REVIEW_DPA5C.blend --python lab/studies/mission-replay/film/render_cinema.py -- --out runs/dpa5c \
    --samples 1 --shadow-scale 0.5 --size 2560 1440 --step 2 --frames"
$R 1 1248 & $R 1249 2496 & wait; $R 2 1248 & $R 1250 2496 & wait                                                                     # see REPORT 12
python3 lab/studies/mission-replay/film/make_cinema_film.py lab/studies/mission-replay/film/renders/dpa5_cinema_film.mp4 runs/dpa5c/frames \
    --source-commit <commit of the film code>
python3 lab/studies/mission-replay/tests/test_cinema.py
```

