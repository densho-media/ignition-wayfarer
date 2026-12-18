# B4a: browser CI profile and faster verification in isolation (#125)

Program #113. Builds on #86 (`lab/studies/iteration-cost`, which found the browser parts are the critical path) and #94. Nothing here
changes the workflow, `tools/web_check.py`, a gate or the deployment; the schedule change is for #123 (section 7).

Evidence classes (NOTES.md): **CI** measured on the GitHub runners, **LOCAL** this container, **PROJECTION** a local ratio applied to CI
medians. Both CI and LOCAL render with SwiftShader software WebGL, so neither says anything about device performance. No HW.

## 1. Where the time goes (CI)

`ci_profile.py`: 36 Web explorer runs since the #86 pin (2026-12-12 16:00Z), 172 browser jobs, 30 first attempts. Results in
`results/ci_profile.json`.

| Part (site stage) | Job median (p90) | Check time median (p90) | Setup |
| --- | --- | --- | --- |
| main-play | 1128 s (1427) | 1114 s (1413) | 15 s |
| walk | 1010 s (1252) | 976 s (1235) | 15 s |
| main-viewer | 873 s (1194) | 849 s (1180) | 15 s |
| equivalence | 386 s (416) | 360 s (378) | 17 s |

Live stage (main only, after deploy): main-play 1136 s, walk 906 s, main-viewer 843 s.

**Critical path** (first attempts): build 625 s (p90 803), the four parallel parts 1209 s (p90 1436), record 29 s. The slowest part was
main-play 14 times, walk 10, main-viewer 6. Equivalence is never on the path; its runner idles after about 6 min.

**Runner time per run:** site parts 56.6 runner-min (all runs); live parts another 48.1 runner-min on main.

**Costliest checks (CI median):**
- main-play: Controls menu changes Move forward to W 184 s; exterior boots and drone sequence 161 s; reload keeps W 110 s; Jump 83 s;
  setup takes the keys 58 s; walks on ↑ 57 s; old W does not move 53 s (a fixed 30 s negative hold); interior requested no Explore
  Ship file 49 s (includes the 8 s frame-rate sample).
- walk: stick down the boarding line 245 s; Map and View by touch 179 s; Helm Warp 99 s; Welcome tap 79 s; look drag 65 s; Exit 58 s;
  Use hatch 53 s.
- main-viewer: click picks 57 s; per-engine drive 51 s; phone drag 50 s; left drag 44 s; burn chapter 40 s.

## 2. Why: frame cost, not logic

`experiment.py` reran each part on a site built locally from main 0e4d3e6 with CI's commands (toolchain, `pipeline --quick`, characters,
`web --native`: 17.5 min, geometry diff empty). LOCAL, one run each.

| Part | LOCAL baseline | CI median | CI / LOCAL |
| --- | --- | --- | --- |
| main-play | 190 s, 34/34 PASS, 2.3 frames/s | 1114 s | 5.9 |
| walk | 237 s, 22/22 PASS | 976 s | 4.1 |
| main-viewer | 332 s, 76/76 PASS | 849 s | 2.6 |
| equivalence (frames on demand) | 567 s, 2/2 PASS | 360 s | **0.6** |

Walking 0.6 m in the interior took 4.0 s locally and 64.2 s in CI. Yet equivalence, which drives the same Godot experiences with
begin-frame control (`chrome-headless-shell`, no real-time loop), runs 1.6 times *faster* in CI. So CI's CPU is not the problem: the
real-time parts lose 5 to 16 times on how many frames the headless real-time browser produces per second on the runner. The cause is
**UNKNOWN** (candidates: compositor or vsync throttling of real-time headless SwiftShader, raster threads on the runner). Finding it needs
a diagnostic step in the workflow (`lscpu`, `chrome://gpu`, a frame-rate sample), which is out of scope here.

Inside each local check, the wall time splits into (summed over the part):

| Part | Waits | Fixed sleeps | Frames | Screenshots | Input |
| --- | --- | --- | --- | --- | --- |
| main-play | 91 s | 29 s | | 10 s | 26 s |
| walk | | 15 s | 49 s | 15 s | 54 s |
| main-viewer | 55 s | 87 s | 39 s | 36 s | 59 s |

Every category except fixed sleeps scales with frame cost: waits poll game state that advances per frame, input events are delivered
on frames, screenshots wait for a frame.

## 3. Redundant or fixed waits

- **main-viewer fixed sleeps, 87 s:** mostly the burn pages (blocks of 23 s and 13 s) and settle pauses between steps. Most could wait for
  a state the page already exposes instead of a time.
- **main-play:** 29 s of sleeps, the 30 s negative hold ("old W does not move", needed: it proves absence, but 30 s is a choice) and
  the 8 s frame-rate sample.
- **walk:** 15 s of sleeps; Map and View by touch uses 4 taps times 4 animation frames (about 11 s per frame in CI at DPR 3).
- **Failure cost:** a broken key (section 5) makes main-play run 2108 s locally instead of 190 s, because every dependent check waits out
  its timeout (setup 420 s, Controls menu 856 s with 45 timed-out waits). In CI that would be longer. A fail-fast after the first controls
  failure would return the verdict sooner without losing it.
- **Flake:** the walk's final Exit tap races the navigation it causes (`tap_at` asks for frames after a `touchEnd` that leaves the
  page: "Inspected target navigated or closed"). It failed once in two local baseline runs; the same failure is in the #98 history.

## 4. A faster schedule: fewer pixels, same real time

The variants change only the rendered pixel count. CSS viewport, touch points, layout, check steps, timeouts and real-time pacing are
unchanged.

- `pixels-1x`: the emulated phones render at device pixel ratio 1 instead of 3 (walk) or 2 (viewer phone section).
- `pixels-half`: also the 1280 x 800 desktop window at ratio 0.5.

| Part | Variant | LOCAL | vs baseline | Frame-bound share saved | PROJECTION for CI |
| --- | --- | --- | --- | --- | --- |
| walk | pixels-1x | 148 s, 22/22 | -38 % | 40 % | 591 s (from 976) |
| main-play | pixels-half | 143 s, 34/34, 4.7 frames/s | -25 % | 38 % | 714 s (from 1114) |
| main-viewer | pixels-half | 276 s, 76/76 | -17 % | 24 % | 668 s (from 849) |

Projection = fixed time + (CI median - fixed time) x local frame-bound ratio, with the fixed sleeps and holds (walk 15 s, main-play 67 s,
main-viewer 100 s) held constant. It assumes CI frame cost scales with pixel count as locally; with CI's frame rate ten times lower this
is plausible but not measured. One local run per point.

**Projected effect (PROJECTION):**
- Critical path: the four parts finish in about 730 s instead of 1209 s, so a run ends about 8 min sooner (31 to 23 min, build unchanged).
  main-play stays the slowest part.
- Runner time: site parts about 16 runner-min less per run (56.6 to 40.5); on main the live parts save about another 15.5 runner-min.

**Frames on demand** (option C of #86), checked through equivalence, which already uses it: it is CPU-bound and in CI 1.6 times faster
than locally, so moving the game-time legs of main-play and walk to begin-frame control would probably cut them further than fewer
pixels. But it changes what the checks prove: wall-clock bounds, the render budget, IndexedDB timing and real input pacing no longer hold
(section 6). `--fixed-fps 60` also makes game time follow frames, so frame-bound waits do not shrink on their own. Not run for main-play or
walk here; it is #123's decision with the list in section 6.

## 5. Regression detection is preserved

Two representative regressions, each injected in a hard-linked copy of the built site:

| Regression | Part | Baseline | Fewer pixels |
| --- | --- | --- | --- |
| Touch blocked on the game canvas (`pointer-events: none`) | walk | FAIL "welcome completed by a tap", 117 s | FAIL, same check, 107 s |
| Arrow Up swallowed before the game (capture `keydown` listener) | main-play | FAIL 8 checks, first "the setup takes the chosen keys and closes", 2108 s | FAIL the same 8 checks, same first, 2064 s |

Both variants fail on the same first check, so the schedule keeps detection for these input regressions.

## 6. Real-time coverage to retain

Whatever #123 adopts, these only hold in real time and need at least one real-time run:

- viewer render budget: a still page draws at most one frame per 2000 ms;
- Godot rendering under live input in main-play and walk, including physics catch-up (8 ticks per frame);
- helm Warp moves the ship "with no jump past the wall time" (wall-clock bound);
- the session clock across switches between experiences;
- controls persistence in IndexedDB (asynchronous and timing-sensitive; it failed once as a flake on main in November);
- renderer memory returning to the start-page level after each experience.

Fewer pixels keeps all of these. It loses rendering coverage at device pixel ratio 3 and 1: keep one full-ratio smoke check (for example
one walk tap and one viewer frame at the original ratio) so a ratio-specific canvas or layout fault is still seen.

## 7. Hand-off to #123

1. Diagnose the CI real-time frame rate first (section 2): one workflow step with `lscpu`, `chrome://gpu` and a frame-rate sample. If a
   flag or runner setting restores the local rate, it beats every schedule change here.
2. Fewer pixels (section 4) with a full-ratio smoke check: about 8 min off the critical path and 16 runner-min per run, PROJECTION.
3. Replace fixed sleeps that wait for a known state (main-viewer 87 s first) and shorten the 30 s negative hold where the proof allows.
4. Fail fast in main-play after the first controls failure.
5. Fix the Exit tap race in `tap_at`.
6. Balance shards: equivalence idles after about 6 min; the cheap DOM review and simulation pages at the end of main-viewer can move
   there. main-play cannot be split: the exterior check proves the controls carried over from the interior.
7. Frames on demand only with the section 6 list kept in a real-time run.

## 8. Limitations

- No physical hardware; both CI and LOCAL are software rendered.
- One local run per variant; the projection is not a CI measurement and assumes CI frame cost scales with pixels as locally.
- The cause of CI's low real-time frame rate is unknown.
- The CI frame-rate metric lives in the report artifact, which a cloud thread cannot download; the 0.6 m walk timing stands in.
- Local builds come from main 0e4d3e6; later main changes may shift individual checks.

## 9. Reproduce

```
python3 lab/studies/browser-ci-profile/ci_profile.py                       # CI profile -> results/ci_profile.json
# build a site as CI does (tools/cloud_toolchain.sh, pipeline --quick, play-characters, web --native), then per part and variant:
python3 lab/studies/browser-ci-profile/experiment.py <site> --part walk --variant pixels-1x --out <dir>/walk-pixels-1x
python3 lab/studies/browser-ci-profile/experiment.py <site> --part equivalence --variant baseline --out <dir>/equivalence-baseline \
    --frame-shell <chrome-headless-shell>
python3 lab/studies/browser-ci-profile/summarize.py <dir>                   # -> results/local.json with the projection
```

Name output folders `<part>-<variant>`, with a prefix for repeats (`r2-`) or regression probes (`touchbreak-`, `keybreak-`).

## 10. B4 result (#123)

#123 applied sections 7.1 to 7.6 in `tools/web_check.py` and `web/play/shell.html` (the workflow is unchanged). Numbers in
`results/b4.json`. Classes: CI (GitHub runners, minutes), LOCAL-CI (this container running Chrome for Testing 158 directly with CI's
switches and Chrome's own SwiftShader, one run each), LOCAL-FAST (the #125 LOCAL class, see below).

**Why CI is slow (section 2 answered).** A fixed WebGL load in each configuration (a temporary probe at the start of every CI part, run
50260116633) costs 76 ms a frame on the runner (Xeon Platinum 8573C, 4 vCPU) and 31 ms here with the same browser and switches. No
switch helps: without `--use-angle=swiftshader` WebGL stops drawing on the runner, `--disable-gpu-vsync` only queues frames, more raster
threads change nothing. The #125 LOCAL times were not CI's browser: this container's Chrome wrapper points Vulkan at an LLVM build of
SwiftShader. Run as CI runs it, main-play takes 586 s here, not 190 s (171 s through the wrapper). So frames cost about 2 to 2.5 times
more on the runner than LOCAL-CI, and every real-time wait scales with them. Fewer pixels is the lever that stays.

**Changes.**
- Each Godot session draws its first view and screenshot at the device's own ratio, then at 0.5 (desktop) or 1 (phone): CSS layout,
  input positions, timeouts and real-time pacing are unchanged. The viewer keeps its full ratio (desktop 1, phone 2).
- The phone viewer follows the experiences on the main-play runner; a site check runs the review pages beside the frame-on-demand
  equivalence session (a live check keeps them after the viewer, since it has no equivalence part).
- After a key the player chose is not taken, the checks that depend on it wait 5 s instead of their full limits.
- #94 F4: the play page allows `--check-worker` and `--check-inspection`; the equivalence part runs both with frames on demand and
  compares them with the native records of the same package (result, failures, note keys).
- The run notice prints the viewer and interior frame rates, so the CI frame rate is readable from the job log.

**CI (minutes).** Before: the last 10 successful main runs (browser checks unchanged since); after: the three branch runs of #123.

| | main-play | main-viewer | walk | equivalence | Browser stage (slowest part) |
| --- | --- | --- | --- | --- | --- |
| Before, median of 10 | 14.6 | 14.5 | 16.6 | 6.0 | 19.8 |
| After 84d5094 | 7.0 | 9.2 | 7.7 | 11.7 | 11.7 |
| After 876edb5 | 14.7 | 10.4 | 10.9 | 10.7 | 14.7 |
| After e3f578b | 9.3 | 9.4 | 8.0 | 9.1 | 9.4 |

Full branch run to a recorded site: before 24.9 to 37.6 min (six branch runs, median 35.0, build 7.5 to 13.9 min); after 21.5, 24.5
and 19.2 min (build 9.2 to 9.3 min). The second run's runner was slow throughout: its experiences alone took 10.5 min against 7.0 in the
run before. Runner time of the four parts: before about 52 runner-min (sum of the main medians), after 35.6, 46.7 and 35.8. Live checks (on main, after
deploy) are measured once this lands.

**Incremental (LOCAL-CI, seconds, one run each).** The time a single part takes when rerun on a built site:

| Part | Before | After | Checks |
| --- | --- | --- | --- |
| main-play | 586 | 330 | 34/34 both; interior 0.5 → 1.1 frames/s |
| walk | 743 | 474 | 22/22 both |
| main-viewer | 686 (with phone and pages) | 417 (viewer only) | 76/76 → 37/37, the rest moved |
| equivalence | 409 | 426 (with phone and pages beside it) | 2/2 → 46/46 |

**Regression detection (LOCAL-CI, after).** Touch blocked on the game canvas fails "touch walk: welcome completed by a tap" (139 s), the
same first check as in section 5; Arrow Up swallowed fails the same 8 checks, same first, in 749 s (the old schedule needed 2108 s on
the faster LOCAL-FAST browser). Both regressions act before the ratio drops, at the full ratio.

**Real-time coverage kept (section 6).** Every item still runs in real time: viewer render budget, Godot under live input with physics
catch-up, helm Warp wall-clock bound, session clock, IndexedDB persistence and renderer memory return. Full-ratio coverage: the first
view of the interior (desktop 1) and the walk's welcome tap (phone 3), the viewer at desktop 1 and phone 2. Frames on demand stays limited
to the equivalence part; no substitution was made.

**Gaps.**
- Godot after its first view is no longer drawn at full ratio in a real-time check: a fault that appears only at ratio 3 after the
  welcome, or only at 1 on the desktop, would be missed.
- Three CI samples after against medians before; runner speed varies by about 1.5 times between runs.
- The 5 min incremental and 15 min complete targets of #113: a branch run now takes 19 to 25 min, of which the build is 9 min; the
  browser stage is about 9 to 15 min. The rest needs the build (B3) or frames on demand for the real-time parts (owner decision).
- A faster CI renderer (an LLVM SwiftShader build or Mesa lavapipe, as this container uses) would cut every real-time part, but needs a
  workflow change (protected) and changes the renderer the checks name; not done.

## 11. B6 result (#147): a faster software renderer, five parts

#147 (program #144) changed `tools/web_check.py` and the browser jobs of `.github/workflows/web-explorer.yml`. Numbers in
`results/b6.json`. Classes: CI (GitHub `ubuntu-24.04` runners, Google Chrome 158), LOCAL-CI (section 10).

**Lever.** Section 10 left the real-time parts bound by SwiftShader's frame cost on the runner. Mesa's llvmpipe rasterizer, reached
through ANGLE's Vulkan backend (lavapipe, `--use-angle=vulkan --enable-features=Vulkan`, Ubuntu's `mesa-vulkan-drivers`), is also
software WebGL on the CPU and still draws in real time, about 2 to 3 times faster. ANGLE's EGL route to llvmpipe works in this container
but not on the runner (no `libEGL.so.1`). `web_check.py --webgl auto` (the default) probes each Chrome binary when it first starts,
uses the first of lavapipe, llvmpipe and SwiftShader that draws WebGL 2 under its own name, and reports the renderer string in
check.json and the run notice. Without Mesa it falls back to SwiftShader and still runs every check.

**Rebalance.** With the real-time parts 2 to 3 times shorter, the frame-on-demand equivalence part (not render-bound: Godot logic at a
fixed 60 fps, drawing off) became the slowest at 9.8 min. It now runs on two runners: equivalence-walk (the walk, worker route and
inspection checks) and equivalence-eva (EVA Operations), with the review pages beside the EVA session. Every check is kept; a live
check keeps the review pages after the viewer.

**CI (minutes).** Before: the five Web explorer runs after #123 (ci_profile.py since 2026-12-18 09:30Z). After: this branch.

| Run | Build | Browser stage (slowest part) | Push to recorded site | Browser runner-min |
| --- | --- | --- | --- | --- |
| Before, median of 5 | 9.3 | 12.4 | 24.5 | 44.4 |
| af5d8ab, ee1ede5 (no Mesa on the runner: SwiftShader fallback) | 10.9, 12.6 | 10.6, 12.0 | 22.0, 25.9 | 39.4, 37.7 |
| cf9a2f6, d9a97f5 (lavapipe, four parts) | 7.8, 10.1 | 10.2, 9.8 (equivalence) | 18.6, 20.6 | 23.6, 25.3 |
| b557982 (lavapipe, five parts) | 7.4 | 6.8 (main-viewer with pages) | 14.9 | 24.0 |
| 2e87b60 (final) | 9.3 | 6.0 (walk) | 15.9 | 24.5 |

Final parts (s): main-viewer 221, main-play 287, equivalence-eva 287, equivalence-walk 317, walk 359. Real-time parts on lavapipe
before the split: main-viewer 3.3 min, main-play 4.5, walk 5.7 (SwiftShader medians 10.4, 9.7, 10.9). Live checks on main are
measured once this lands; they use the same lavapipe step.

**Incremental (LOCAL-CI, seconds, one run each).** main-play 207 (SwiftShader 508), walk 238 (609), main-viewer 152 (516), all checks
passing on both renderers; equivalence-eva 239 and equivalence-walk 369 with frames on demand.

**Regression detection (LOCAL-CI, llvmpipe).** The section 5 regressions fail on the same first checks as on SwiftShader: touch
blocked on the game canvas fails "touch walk: welcome completed by a tap" in 118 s; Arrow Up swallowed fails the same 8 checks of
main-play, first "controls: the setup takes the chosen keys and closes", in 593 s.

**Real-time coverage kept (section 6).** Nothing moved to frames on demand. Every real-time item still runs in real time; the renderer
is still software on the runner's CPU, so frame rates remain relative only (never device performance).

**Gaps.**
- The 15 min complete target is met only when the build is fast: push to recorded site is 14.9 to 15.9 min, and the build alone
  varies 7.4 to 12.6 min between runners. The build is now the larger half of the critical path.
- The 5 min incremental target is not met: a single real-time part takes 3.7 to 6 min on CI, and a fresh runner rebuilds the site.
- Runner time of the browser stage fell from about 44 to about 24 runner-min despite the fifth part.
- The checks now render with llvmpipe, not SwiftShader. A fault that appears only under SwiftShader would no longer be seen in CI;
  neither renderer is a phone or desktop GPU.
