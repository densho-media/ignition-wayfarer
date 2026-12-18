# Adaptive graphics quality (#124): report

Model base main acc819e (#122), geometry diff 0, Godot 4.7.2. Before = main, after = this change, both sites built from the same
vehicle and character run and served the Pages way (`device-diagnostics/serve.py`). Evidence classes: browser numbers EMU+SW
(Chromium SwiftShader, 4 cores, relative only), the fixture MODEL. No HW number exists (no phone here). Data:
`references/evidence/gfx_adaptive_quality_124.json`, `results/`.

## 1. What changed (rendering only)

- `godot/scripts/controls/quality_ladder.gd`: the rungs (full detail; the 4 px LOD threshold at the top scale; the render scale in
  0.85 steps down to the floor) and the #120 rule: 10 s windows of frame times; two windows with p95 over 50 ms step down one rung,
  two under 28 ms step up one; a rung that fails right after a step up is barred for 60 s, doubling to 480 s.
- `godot/scripts/controls/wf_quality.gd` replaces the MOB-001 touch scale (`wf_touch.gd`): Graphics Auto, High, Medium or Low in the
  Controls menu and the touch help panel; device default Auto on touch-first devices, High elsewhere. Scale bounded in CSS pixels
  (1.25 down to 0.75 rendered px per CSS px, never under 0.35); paused, modal and the first 6 s of a scene do not count. Stored apart
  from the controls; `-- --graphics=<setting>` pins it for a measured run (added to the play page's argument allowlist).
- Unchanged: geometry, IDs, materials, lights, MSAA, the 2-D interface (text and touch targets never scale with a rung), input.

## 2. Stability (MODEL, `ladder_fixture.gd`, 30 min per device, seed 124)

| Device model (DPR 2) | old rule steps | new rule steps | settled old | settled new (scale, LOD) | last 5 min p95 old / new |
| --- | --- | --- | --- | --- | --- |
| fast phone | 0 | 0 | 0.625 | 0.625, 1 px | 17.1 / 17.1 ms |
| fast phone, 2.5 s stall every 30 s (transitions) | **141** | **0** | 0.625 | 0.625, 1 px | 17.0 / 17.1 ms |
| mid phone | 2 | 2 | 0.452 | 0.531, 4 px | 35.2 / 41.4 ms |
| edge phone | 2 | 2 | 0.452 | 0.531, 4 px | 39.8 / 46.8 ms |
| slow phone | 4 | 5 | 0.375 | 0.375, 4 px | 77.7 / 73.0 ms |
| CPU-bound phone | 4 | 5 | 0.375 | 0.375, 4 px | 65.8 / 65.5 ms |
| mid phone, 2x throttled after 5 min | 3 | 3 | 0.384 | 0.452, 4 px | 40.5 / 46.4 ms |

At DPR 3 the bounds leave little room (0.417 to 0.35) and both rules end alike; the stall case is again 141 against 0 steps.

- The old rule's 2 s mean FPS swings on every loading hitch: 141 resolution changes in 30 min on a phone that is never slow. The
  p95 window ignores them.
- The new rule spends the cheap LOD step first and keeps more pixels (0.531 against 0.452 on the mid phone) at the price of a higher
  p95 (41 against 35 ms), because it only steps at a p95 over 50 ms. That trade is the #120 proposal; the thresholds are PROTOTYPE
  until HW records tune them.

## 3. Settings (`settings_check.gd`, on the built play project)

Every setting on a desktop and a DPR 3 phone reached the root viewport as expected (desktop High 1.0 / 1 px, Medium 0.875 / 4 px,
Low 0.75 / 4 px, Auto four rungs from 1.0; phone High 0.417, Medium 0.383, Low 0.35, Auto four rungs from 0.417). PASS unpinned (the
setting is saved in `wayfarer_graphics.cfg`, nothing in the control profile) and pinned (`--graphics=low`: never saved).

## 4. Browser before / after (EMU+SW, one run each; transitions twice)

| Route | bytes before control (main / after) | control cold, warm | frame p50 / p95 | wasm heap | Chromium PSS |
| --- | --- | --- | --- | --- | --- |
| interior phone | 39.03 / 39.04 MB | 11.5, 5.6 s / 10.2, 4.5 s | 400-417 / 467-500 ms both | 194 MB both | 943-955 / 945-974 MB |
| exterior phone | 43.75 / 43.76 MB | 12.6, 4.8 s / 12.0, 5.4 s | 417-467 / 667-700 ms both | 194 MB both | 1048-1092 / 1039-1052 MB |
| helm phone | 35.25 / 35.25 MB | 9.7, 4.4 s / 10.4, 4.9 s | 433-467 / 500-550 ms both | 162 MB both | 930 / 934-966 MB |
| interior desktop | 39.03 / 39.04 MB | 18.9, 5.0 s / 18.9, 4.9 s | 1183-1217 / 1450-1550 ms both | 194 MB both | 1362-1559 / 1492-1519 MB |

Cold bytes grow by 10 kB (the core pack's two scripts); every other difference is inside the run-to-run spread. Software rendering
draws an emulated DPR 3 phone at about 2 fps, so both builds sit on the floor scale within the first minute: these runs show that
nothing regressed, not that the ladder helps a real phone.

**Repeated transitions** (walk, then Outside and Inside three times, 25 s each; two runs per build): no console errors; Outside
8.8-10.1 s first, then 3.5-4.6 s (main 9.4-11.1, then 3.4-4.3 s); Inside 3.2-4.2 s (main 2.7-3.8 s); PSS from about 965 MB to
1,030 MB over the cycles in both builds. The quality state carries across the switches (the rung is kept, the first 6 s of each
scene not counted). Both builds were still at the top scale after the walk's 25 s and on the floor during the first Outside; the
new one passes through the 4 px LOD rung on the way.

**Stills** (`results/stills_compare.json`, `results/*/`): the transition stills match main within 0.01-0.12 of 255 mean; the route
stills differ only where the scene moved between captures (the walk's camera bob, the rings turning into the EVA view at a different
second); HUD text is identical at every rung.

## 5. Limits and what is left

- Every frame time here is SW. Thresholds, the desktop default and the DPR 3 floor need HW records: PROCEDURE.md of
  `lab/studies/device-diagnostics` on the reference phone and one desktop, Auto against each pinned setting, a 10 min run (TODO W GFX-6).
- Not done for lack of evidence: an MSAA or lamp-count rung, a 30 fps cap for thermals (#120 section 6). Cold bytes and memory are
  #122's; this change does not move them.
- The bar against swinging is shown on models only; a real device with a bimodal scene (interior against EVA) is the open case.
