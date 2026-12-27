# DPA-4: the 0.016 c leg, replayed (issue #49, program #45)

Status: CANDIDATE study, nothing promoted. Every value below comes from `results/dpa4.json` (inputs_hash in the file); the page
engineering/mission/ draws the same rows. Labels: RESEARCH values follow released Science Baseline inputs; anything that depends on the
Fiji drive, the EYE turrets or the Lance is FICTIONAL (Track F) and names its register or delta entry in the sources.

## 1. Answer

In this model one 0.016 c leg closes from rest to rest at the **verified 21.77 MN** structural rating: 43.4 d of acceleration bow
first, a 76.3 d coast, a 300 s engines-off flip (a candidate timing), 37.5 d of braking engine first with the wide plume, 157.2 d in all,
323 AU covered. It burns 6,439 t of propellant (departure 18,811 t, arrival 12,372 t) and peaks at 0.169 g. That is modeled propellant
closure for **one leg**, not a claim that the ship or its crew survive the leg: the dust counts below stay far above the 0.1 rule on
several faces. The released ledger's four-burn profile (accelerate, brake, return, brake) still does not close at 0.016 c, and this
replay neither claims nor implies a return.

The leading faces meet the dust as DPA-1 found, with one correction: at the verified rating braking lasts longer, so the engine fronts
see about 21 expected breaching grains (DPA-1, at the unthrottled flow: 9.5) and the stern disc about 61 (27). The flip turns the ship
broadside for 300 s (0.35 expected; the 300 s is the dust-impacts / DPA-1 assumption, not verified attitude performance), and the
survey windows cost 0.64 expected window hits. The bow-first Brow count stays the existing OPEN gap of the dust-impacts study. The plume's protective effect FD-DPA-P is
drawn on request and counted nowhere.

## 2. Frame and clock

- Frame: the non-rotating departure frame. Speed, distance and "rest" are relative to the departure point; the ship clock is reported
  (19 min behind at 0.016 c, special relativity) but the timeline runs on the departure clock.
- Path: radially outward from 1 AU, the dust-impacts and DPA-1 path. The end point (324.33 AU) is a comparison distance, the
  dust-impacts turn-around, not a destination: there is no destination canon.
- Display: time is compressed per span (3 to 22 display seconds each, `assumptions.display_s`); the page and the film export state the
  factor on every frame. The rows are sampled densely at every event and interpolated only between them.

## 3. Profiles

| Profile | Rule | Why |
| --- | --- | --- |
| CAP (reference) | constant flow 0.92156 kg/s at the Fiji exhaust speed, 21.77 MN narrow, 47.2 % power | #22 SR-22-1 verified the primary structure to 21.77 MN; the structural trip R8-1 enforces it |
| RATING (comparison) | constant 0.25 g by throttling, 46.1 MN at departure | production sizing FT-P3-02; above the verified rating, so labelled "unverified load path" |

Wide braking keeps the same flow and power and gives 0.940 of the narrow thrust (DPA-1, DPA-2). DPA-1 and DPA-3 used the unthrottled
1.952 kg/s; that profile is above the verified rating from its first second and reaches 0.306 g at the braking start, past the 0.25 g
sizing. DPA-4 therefore does not reuse it as the reference; the tests still fly it to reproduce DPA-1's numbers.

## 4. Scenarios

| Scenario | Accel | Coast | Brake | Trip | Distance | Max thrust | Max g | Propellant | End mass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Reference leg (wide braking) | 43.4 d | 76.3 d | 37.5 d | 157.2 d | 323.3 AU | 21.77 MN | 0.169 | 6,439 t | 12,372 t |
| No protective mode (narrow braking) | 43.4 d | 77.4 d | 35.4 d | 156.3 d | 323.3 AU | 21.77 MN | 0.176 | 6,278 t | 12,533 t |
| Engine out in braking (N1+N4 trip at day 3) | 43.4 d | 76.3 d | 37.5 d | 157.2 d | 323.3 AU | 21.77 MN | 0.169 | 6,439 t | 12,372 t |
| Power loss in braking (1 h, day 2) | 43.4 d | 76.3 d | 37.5 d | 157.4 d | 323.9 AU | 21.77 MN | 0.169 | 6,439 t | 12,372 t |
| Shortest leg, no coast | 43.4 d | 0 | 37.5 d | 80.9 d | 111.9 AU | 21.77 MN | 0.168 | 6,439 t | 12,372 t |
| Inbound through the Kuiper belt | 43.4 d | 76.3 d | 37.5 d | 157.2 d | 323.3 AU | 21.77 MN | 0.169 | 6,439 t | 12,372 t |
| Drive rating 0.25 g (unverified load path) | 22.6 d | 94.1 d | 22.6 d | 139.4 d | 323.3 AU | 46.12 MN | 0.250 | 6,439 t | 12,372 t |

- Engine out: under the cap the remaining diagonal pair (N2+N3) runs at 94 % power and carries the full flow, so the thrust and the braking
  time are unchanged; the throttle ramp is not modelled. The pair is balanced (DPA-2 crown rule).
- Power loss: ship-wide power is out for 1 h (an assumed outage). When the buses return, the first diagonal pair recharges its seed
  fields one engine at a time (2 h each), so the drive stays unlit for 5 h in all from the fault; the ship drifts 0.55 AU further and
  arrives 5 h later. The Lance field decays (stored energy OPEN, OD-018).
- Energy: the reference leg's jet carries 1,797 EJ; at the D-3He specific energy that is 6,380 t burned, nearly all of the propellant.
  The thermal ledger (2,400 K ceiling) is unchanged; this replay changes no thermal value.

## 5. Dust (expected breaching grains, NOMINAL population; LOW–HIGH on the page)

| Scenario | Brow | Engine fronts | Stern disc | Flip side | EYE windows |
| --- | --- | --- | --- | --- | --- |
| Reference leg | 6,714 | 21.3 | 61.2 | 0.35 | 0.64 |
| No protective mode | 6,715 | 20.1 | 57.7 | 0.35 | 0.61 |
| Shortest leg | 3,631 | 11,445 | 32,881 | 1,590 | 833 |
| Inbound | 3,723 | 17,239 | 49,529 | 1,639 | 1,209 |
| Drive rating | 8,067 | 12.1 | 34.7 | 0.35 | 0.37 |

- The Brow numbers are the existing bow-first gap of the dust-impacts study (DPA-1 section 4): grains above about 7 µg defeat the
  2 m stand-off at cruise. They stay OPEN. This replay does not change them, and nothing here shows that the Brow stops these grains.
- The engine fronts and stern disc lead only during braking and have no passive protection in this model (D5 not modelled).
- Braking where the dust is (short leg, inbound) is three orders of magnitude worse than braking far out: the leg's geometry, not the
  plume, sets the stern hazard.
- The wide plume costs 6 % thrust and adds about 6 % exposure time; its protective effect FD-DPA-P is PROPOSED, effectiveness OPEN,
  credited zero. A narrow-braking leg is therefore slightly safer by the counted numbers.
- Gaps: the flip (300 s broadside, engines off, no plume; candidate timing), the two survey windows (F1 forward in the coast, F1/F2 off axis in braking)
  and the power-loss fault, when no plume or field is present for 5 h (1 h without power, then the 4 h recharge before the relight).
  Each is shown on the page.

## 6. States and interlocks

The timeline drives the DPA-2 L4 sequence (unlatch 20 s, travel 120 s, latch 20 s, verify 30 s) and the DPA-3 turret, lid, gimbal and
Lance motions; the 300 s flip and the sequence timings inside it are candidate assumptions from those studies, not verified
attitude or mechanism performance. Checked over every scenario (`results/dpa4.json` checks, tests):

- 0 interlock violations: the arm and Lance move only with the engines off, a lid opens only latched and deployed, at most two turrets are
  out, the field is on only with the Lance deployed, no field at rest.
- Continuity with the DPA-3 keyframes (pose and timing) holds; mass falls monotonically; the speed at the end is 0; every leg reaches
  0.016 c.
- Body orientation, thrust direction and dust direction are three separate fields in the rows.

## 7. Comparison with DPA-1

Flown on DPA-1's own unthrottled profile, this integration reproduces DPA-1: engine fronts 9.48 vs 9.48, stern 27.25 vs 27.25, Brow
8,193 vs 8,156, inbound engine fronts 6,271 vs 6,269 (all within 1 %). The differences in section 5 come from the verified-rating
profile, not from the integration.

## 8. Owner questions

Candidate directions recorded on PR #56 (2026-12-11; directions only, not a release): P1 yes, P2 yes (no extra fault cases), P3 yes,
with the flip timing labelled as assumed and zero protective credit. P4 stays open.

- **P1.** Adopt the verified 21.77 MN profile as the demonstration profile for the leg (and for DPA-5), with the 0.25 g drive rating shown
  only as a labelled comparison until Fortress-F or a re-sized structure verifies it?
- **P2.** Is the scenario set right (reference, narrow, engine out, power loss, shortest, inbound, rating), or should another fault join?
- **P3.** Should the film (DPA-5) use the reference scenario as exported in `results/dpa4_film.json`?
- **P4.** Release: the page and study stay CANDIDATE until the owner authorizes the pull request.

## 9. Open

- FD-DPA-P effectiveness (OPEN, zero credit); Lance field strength and stored energy (OD-018); passive stern protection (D5).
- The engine-out throttle ramp, the 1 h power outage, the 4 h recharge before the relight and the 300 s flip are timed by assumption,
  not modelled; no attitude-control performance is verified.
- A return leg is not shown: the four-burn compromise at 0.0157 c (margin −215 t) remains unadopted.

## 10. Web graphics cost

One 2-D canvas, no new runtime or asset. Data: `mission.json` about 0.33 MB, loaded only on the page. Draw cost in the cloud container
about 1.5 ms per frame on desktop and phone (SW, relative only); device pixel ratio capped (2 desktop, 1.5 touch); dust particles capped
(220 desktop, 110 touch); reduced motion stops autoplay and particle drift. Visual: plumes narrow white and wide cyan per the program brief.

## 11. The film (DPA-5, issue #50)

`film/renders/dpa5_mission_film.mp4` (captions also as `dpa5_mission_film.vtt`; stills in `film/renders/stills/`) shows the reference leg
of this study on its own display clock: no number in it is new. Every HUD value (phase, mission clock, speed, acceleration, thrust,
distance, mass, time compression, L4, plume, turret and Lance states, running dust counts) is a row of `results/dpa4_film.json`; the end
card's totals are `results/dpa4.json` headline values (checked in `tests/test_film.py`).

| Part | Display s | What it explains |
| --- | --- | --- |
| Title | 5 | what is shown and its standing: candidate, not production; time compressed; dust and plumes illustrative |
| Departure, acceleration | 0-19 | bow first: thrust and velocity agree; narrow white plumes aft; the Brow meets the dust; turrets stowed |
| Coast, survey | 19-36 | engines off at 0.016 c; turret F1 swings out and opens its lid for a budgeted forward window, then stows |
| Flip | 36-58 | seen from above, the ship turns end over end while the velocity arrow does not move; close-up of the L4 end assembly retracting forward (toward L3) from NARROW to WIDE; broadside moment; stern Lance out; F1 and F2 swing out aft of the Brow |
| Braking, arrival | 58-83 | engine first: thrust against velocity, wide cyan plumes and Lance field lead into the dust; at rest everything returns to the safe state |
| End card | 11 | what the leg does not solve: the Brow bow-first count (OPEN gap), engine fronts and stern disc, flip and window exposure, FD-DPA-P counted nowhere, no four-burn return, assumed flip and outage timings |

- Frames: the whole ship turns on one root in the non-rotating departure frame (velocity fixed on world +X, from `velocity_body` of each
  row); the flip pivot is drawn at mid-stack (x = -20 m), not at a modelled mass centre. World cameras (quarter, side, top) keep the
  velocity fixed on screen; the bow, stern, Brow and engine-end cameras ride on the ship.
- Legacy geometry: the Brow EYE wells of the production ship are still drawn. They are not the intended telescope architecture; the
  author wants the deployable turrets to replace them, assigned to #51 with the shield closure. Title and end card say so.
- Revision 2 (author review on PR #58): the engine close-up caption said the end assembly slides aft; DPA-2 moves the L4 carriage
  forward along engine +X, toward L3 (0.99 m, REPORT of fiji-exhaust-modes), and so does the rendered shape key. Only the captions,
  title and end card were re-encoded from the same frames; no frame was re-rendered.
- Display only: dust streaks flow along -X at a speed and length proportional to the ship speed; grain size, density and flux are not
  to scale. The plume cones are the DPA-2 display envelopes. Neither is evidence of protection.
- Render: Blender 5.2.2 Workbench, 1280×720, 997 frames (every second frame of 1,993) shown at 24 fps output, on 4 software
  cores (SW, relative only: 3 processes, 2,669-2,933 s each, 49 min wall); ffmpeg/libass for the HUD and captions, H.264 CRF 26. Result: 99.1 s (5 s title, 83.1 s leg, 11 s end card), 1280×720 H.264, 5.5 MB; ten stills 26-70 kB each.
- Reproduce: NOTES.md "The film". The scene is rebuilt from the released ship, the DPA-2 and DPA-3 review builders and `film/`; no .blend
  is committed.

## 12. The cinematic edition (issue #59)

`film/renders/dpa5_cinema_film.mp4` (captions `dpa5_cinema_film.vtt`, provenance `dpa5_cinema_film.json`, stills `film/renders/stills_cinema/`)
plays the same reference leg as section 11 for a first-time viewer. It keeps the engineering edition beside it and adds no number: every
state (L4 pose, plume, turrets, Lance, attitude, telemetry line) is a `results/dpa4_film.json` row at the shot's display second.

| Shot | Film s | Display s | What it shows |
| --- | --- | --- | --- |
| Title | 7 | | standing: Track F ship, candidate mechanisms, DPA-4 timeline, time compressed, illustrative dust and plumes, unverified protection, music only |
| Establish, ignition, climb | 25 | 0-15 | at rest, then bow-first ignition: white core streams with a fading halo |
| Brow, coast, survey | 17 | 15-31 | the Brow meets the dust; engines off; one EYE turret swings out past the Brow rim and returns |
| Pre-flip, flip | 25 | 31-58 | one continuous shot of the whole turn; the flight arrow in the inset never moves |
| L4, turrets (REPLAY) | 11 | 36.6-58 | close replays: each engine end slides forward toward L3 (NARROW to WIDE); two turrets swing out aft of the Brow |
| Brake, pass, arrival | 26 | 58-83 | engine first: white streams inside the broad cyan proposed envelope; some grains still pass; at rest everything stows |
| End summary | 18 | | the unresolved requirements (below) and the sources |

- Geometry: the #51 Brow closure (wells, Brow telescopes and outer-Eye truss hidden, 63 closure parts added; optics only in the turret
  heads) and the #57 selected direction (collar legs on the x 55.51 nodes, Crown girder, A-frames and flank struts at the released
  station). Not shown, per the #57 approval: the LOW radiator-tab move (conditional on a thermal check), the 2 m shift and any rating above
  21.77 MN. Lab candidates only; nothing adopted in production, the register or Drive.
- Mass mismatch, disclosed: the closure nets -0.83 to +15.58 t against production and the Crown girder adds 2.64 t dry, at most about
  18 t or 0.10 % of the 18,811 t departure mass. The DPA-4 leg is not re-run for it; the title, end card and JSON say so.
- Unresolved requirements on the end card: dust is not solved (Brow 6,714 breaching grains bow first, an OPEN gap; engine fronts 21;
  stern disc 61); the cyan spread and the Lance field are proposed protection (FD-DPA-P, OD-018) with zero credit; single leg only, the
  four-burn return does not close at 0.016 c; the flip and outage timings are assumed.
- Illustrative: dust grain size, density and flux; plume core and halo; the cyan envelope; the grain fade at its boundary (SPECULATIVE,
  25 % drawn passing); the Lance zone. The rings are not shown spinning under thrust (STOPPED_LOCKED above 0.1 g).
- Audio: original score synthesized by `make_cinema_film.py` (sine partials, no samples), mean -26.8 dB, peak -15.6 dB; no sound is given
  to the exterior. No narration: the no-cost local tooling has no acceptable voice, so captions and the VTT carry the text (disclosed).
- Render (SW, relative only): Blender 5.2.2 Eevee, 1 sample at 2560x1440, lanczos to 1280x720; 2,496 frames in four passes of 624 frames,
  two processes at a time, 2 h 34 min to 2 h 41 min each (about 15 s a frame per process, 5 h 20 min wall). Frame time is geometry and
  shadow bound in the software renderer, so the 4x supersampling cost almost nothing. A 12 fps draft was checked before the fill.
- Result: 129.0 s (7 s title, 104 s leg, 18 s end), 1280x720 H.264 CRF 26 at 24 fps, AAC 96 kbit/s, 23.2 MB (the dust streaks cost
  bits); eleven stills, 476 kB. Full decode clean (ffmpeg); 15 captions.
- Reproduce: NOTES.md "Reproduce" (cinematic block). No .blend is committed.

## 13. The cinematic edition on the current ship (EC-3, issue #107)

`film/renders/ec3_cinema_film.mp4` (captions `ec3_cinema_film.vtt`, provenance `ec3_cinema_film.json`, stills
`film/renders/stills_ec3_cinema_film/`) is the current film on the mission page. It flies the same 13 shots, timings and DPA-4 rows as
section 12, on the production ship instead of the lab candidates. Both section 11 and 12 films stay published, under "Earlier films
(historical)".

- Geometry: the production build of `main` (EC-1 `[reconciled]`, EC-H CANOPY tabs; baseline `ech_low_tabs_111`): turreted Bow Shield,
  Crown girder, rerouted collar legs, Stern Shield, Shield Skirt, Engine Armour, stern Lance, the LOW tabs outside the ring bay. The
  production turrets and Lance at rest coincide with the DPA-3 review parts; those 25 production twins are hidden (not deleted) so only
  the DPA-3 copies move on the timeline (`make_cinema.py` production mode, no `--closure`/`--hcb`).
- Timeline: pinned. The leg is the DPA-4 reference (157 d, 6,439 t, 0.17 g at 21.77 MN) of the 18,811 t ship. The reconciled ship is
  302.87 t (1.61 %) heavier; one leg still closes on propellant (6,542.9 of 10,541.5 t, ESTIMATE, `reconciled-wayfarer`
  `results/reconciled.json`), but it is not re-flown. The title, the status line, the end card and the JSON say so.
- Mechanisms: turret, lid, Lance and L4 poses follow the DPA-4 rows; the reconciled turret table (A9) is owner decision U3 and is not
  chosen here. No thrust above 21.77 MN.
- Terminology: captions name the Bow Shield, Stern Shield and Engine Armour (no Brow, wells or eyelids); 15 captions.
- Unresolved on the end card, unchanged from section 12: dust is not solved (Bow Shield 6,714 bow first, engine bores 1.0, stern 0.015
  per leg), zero protection credit for the cyan spread and the Lance field, the four-burn return does not close (about 0.0153 c).
- Render (SW, relative only): Blender 5.2.2 Eevee, 1 sample at 2560x1440, lanczos to 1280x720; 2,496 frames in two interleaved passes,
  two processes each, 08:27-10:53 and 10:53-13:17 UTC (about 14 s a frame per process, 4 h 50 min wall). Only this film was rendered;
  nothing earlier was re-rendered. A 12 fps draft was checked before the fill and its end-card sources line shortened.
- Result: 129.0 s, 1280x720 H.264 at 24 fps with AAC, 23.2 MB; eleven stills, 480 kB. Full decode clean (ffmpeg).
- Known at the time: `tests/test_replay.py test_results_current` failed since #111 only because `results/dpa4.json` names the earlier
  baseline (`hardening_reconcile_22`); its inputs hash was current. Resolved in section 14.
- Reproduce: NOTES.md "Reproduce" (EC-3 block). No .blend is committed.

## 14. Replay verification restored (EC-5, issue #131)

- Cause: `replay.py` writes the geometry baseline that was current on the run into `model_base.baseline` as provenance. DPA-4 reads
  no geometry: its inputs are `replay.py`, the DPA-1 model and results, the DPA-2 and DPA-3 results, `data/architecture/fiji_crown.json`
  and the dust-impacts imports, all inside `inputs_hash` `d9f05f0d9d3053e4`. When #105 and #111 moved the production baseline to
  `ech_low_tabs_111`, the check compared the committed label with the live one and failed, though every input and result was unchanged.
- Reconciliation: the committed `results/dpa4.json` is unchanged (results, inputs hash and the 2026-12-11 run of #49/#56, label
  `references/baseline_hardening_reconcile_22`). `test_results_current` now accepts the label pinned in the file when it names a
  recorded baseline (`references/baselines.json`, current or history), and otherwise compares the rebuilt replay byte for byte.
  `replay.py` is untouched, so its hash, and the pins on it in #59, #66, #74, #78/#79 and the EC-3 film, stay valid.
- Verified: the pinned case passes (18 tests, about 1 s). `test_results_check_rejects_changes` confirms that a changed inputs hash,
  an unrecorded baseline label, a changed source hash (DPA-3) and a changed result (trip days) each fail.
- Distinction from #111: the #111 geometry (LOW tabs over the farm, the reconciled production ship in `baseline_ech_low_tabs_111`)
  is what the EC-3 film renders; the 2-D replay and its numbers stay the DPA-4 timeline computed beside `hardening_reconcile_22`.
  It is not re-flown for the reconciled mass (+303 t, section 13), and no trajectory, mass or film value changes here.
- Re-running `replay.py` would rewrite the label to the current baseline with otherwise identical numbers; keep the committed
  historical label unless the replay itself is re-flown.

## 15. The leg with today's ship

- `today.py` flies the same scenarios with the ship shown today (`ship_today.py`: length, masses, radiators and engine places from
  `data/wayfarer_3d.toml`) and writes `results/leg_today.json`, which the website reads. `replay.py` and `results/dpa4.json` are unchanged.
- Reference leg: 16,356 t at departure, 150.4 days (36.9 d speeding up, 83.2 d coasting, 30.3 d braking), 6,588 t of propellant, at most
  0.21 g and 21.77 MN. The interlock checks are clean in all seven scenarios.
- The films still show the earlier flight.
- Since the review of 2026-12-27 the bow counts use today's front, two layers on lances and the steep shield
  (`lab/studies/front-protection`), and the stern counts use the Rim Back Cover: 0.107 harmful grains in expected dust, 0.0026 in thin and
  about 12,800 in the worst dust. The earlier front let 7,203 through on this leg.

## Sources

`lab/studies/directional-protection` (DPA-1), `lab/variants/fiji-exhaust-modes` (DPA-2), `lab/variants/eye-lance-modes` (DPA-3),
`lab/studies/dust-impacts`, `data/architecture/fiji_crown.json`, `lab/studies/hardening-reconcile` REPORT SR-22-1, `docs/BASELINE.md`;
the full list with values is in `results/dpa4.json` "sources" and "assumptions".
