# Device diagnostics: an opt-in benchmark harness for phones and desktops (#118, piece of #114)

Study, ACTIVE. Lab work, not canon; the public pages, the Godot project and the play package are unchanged. Evidence classes as in
docs/WEB_GRAPHICS.md 9.1: **HW** real device, **EMU** emulated phone profile, **SW** SwiftShader software WebGL in a 4-core cloud
container (relative only, never device performance), **MEASURED** renderer-independent counts (bytes, heap sizes). No phone or GPU
was available here: **every HW number is PENDING (HW)**; the harness is finished and the procedure is ready for the owner's devices.

## 1. Result

- **Two ways to take the same record on a real device, no page change.** A bookmarklet (`bookmarklet.txt`, 33 kB) runs on any page of
  the public site, opens the chosen experience full screen in a same-origin frame and measures it while the owner plays; the driver
  (`drive.mjs`) takes the same record with scripted input from local Chromium or from a real Chrome attached over remote debugging
  (Android by `adb forward`, desktop Chrome by `--remote-debugging-port`). Procedure: [PROCEDURE.md](PROCEDURE.md).
- **Each record** (`wf-device-diagnostics/1`, one JSON) holds device, browser and GPU, build (package entry, Godot, git revision),
  settings, cold or warm (decided from the transfer sizes), the timeline to control with the first-dialog time split out, bytes by kind
  and before control, frame p50/p95/p99, long frames and hitches over the measured window and per 10 s window with the drift of the
  last window against the first, the WebAssembly and JS heap over time, and the engine's own fps and render scale. Local results only:
  Save, Copy or Share; no telemetry, no server.
- **Validated here on 18 runs** (SW, EMU for the phone profile) across Explore Interior, Explore Exterior and the helm, phone and
  desktop profiles, cold and warm, the bookmarklet path and the driver path, a 5 min sustained run and an A/B of the touch probe. The
  two paths agree (section 3), cold and warm are told apart correctly, the probe's own cost is below what the measurement resolves.

## 2. Pinned inputs

| | |
| --- | --- |
| Commit | main `9fc1ba8` (EC-H, #111) |
| Geometry | `baseline_ech_low_tabs_111`, quick pipeline diff 0 (changed 0, added 0, removed 0) |
| Site | built locally with CI's commands (`pipeline --quick`, `play-characters`, `web --native`); play entry `walk-92f8fc86fcf6.html`, wasm 39.5 MB, pack 43.1 MB, Godot 4.7.2 |
| Served by | `serve.py`: `/ignition-wayfarer/` prefix, `Cache-Control: max-age=600`, gzip, as Pages serves it (the Pages host is outside this container's network allowance) |
| Browser | Playwright Chromium headless, ANGLE on SwiftShader (Vulkan); phone profile 844 x 390 CSS px at DPR 3, touch; desktop 1280 x 800 |

## 3. Validation results (EMU + SW, relative only)

60 s measured windows after a 6 s warm-up unless stated; phone input holds the left stick forward (interior) or drags the right side
(exterior, helm); desktop drags the view. Data `results/sw/`, `results/probe_ab/`, tables `results/*_summary.json`, stills
`results/stills/`.

| Run | Control cold / warm | Of which first dialog (cold) | Before control (gzip) | Frame p50 / p95 | Drift p50 (last / first window) | Wasm heap | Tab PSS |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Interior, phone, driver | 9.3 / 4.7 s | 4.7 s | 47.5 MB / 0 | 333-350 / 400-417 ms | 0.84-0.87 | 194 MB | 0.92-1.00 GB |
| Interior, phone, bookmarklet path | 9.9 / 3.9 s | 4.6 s | 47.5 MB / 0 | 350 / 417-450 ms | 0.83-0.91 | 194 MB | 0.71-0.91 GB |
| Exterior (EVA), phone | 10.4 / 4.8 s | 6.2 s | 47.5 MB / 0 | 367 / 550-583 ms | 0.75 / 1.46 | 194 MB | 1.05-1.09 GB |
| Helm, phone | 9.6 / 4.0 s | 4.9 s | 47.5 MB / 0 | 383 / 417-467 ms | 0.92-1.00 | 162 MB | 0.95-0.99 GB |
| Interior, desktop | 20.0 / 4.0 s | 14.6 s (key setup) | 47.5 MB / 0 | 983-1017 / 1367-1600 ms | 1.08-1.29 | 194 MB | 1.46-1.80 GB |
| Interior, phone, 5 min sustained | 9.1 s | 4.3 s | 47.5 MB | 350 / 417 ms (847 frames, 31 windows) | 0.84 | 194 MB | 0.94 GB |

What the validation shows about the harness (not about devices):

- **The two paths measure the same thing.** Interior on the phone profile gives the same p50 (350 ms) and the same bytes through the
  bookmarklet's frame as through the driver's top page; the frame adds no visible frame cost under SW. Records still name the path
  (`settings.frame`), and the procedure says to compare a device with itself on one path.
- **Cold and warm are recognised from the bytes.** Every cold run transferred 47.5 MB gzip before control (the #85 figure was 47.0 MB
  for the earlier ship), every warm run 0 bytes for the engine and pack, and the warm runs skip the first dialog because the choices
  are stored: control at 3.7-4.8 s against 9.1-10.4 s on the phone profile. The first dialog's time (the touch welcome or the key
  setup) is split out, so a human answering slowly does not count as loading.
- **The touch probe costs nothing measurable.** Same profile, alternating on/off over five runs of one browser: p50 350 ms with and
  without, p95 400-417 ms in both. Tab PSS was 40-60 MB higher with it (the per-0.25 s JSON record), which is noted in every record
  (`settings.touch_probe`) and can be switched off; without it a touch device's control time falls back to "scene ready".
- **Drift is visible and the first window dominates.** p50 ratios of 0.83-0.96 on the interior mean the first 10 s after control are
  the slowest (shader and streaming warm-up), not that the walk degrades: the 5 min run stays flat (0.84 over 31 windows) and the
  WebAssembly heap does not grow (194 MB from the first to the last window). The exterior warm run's 1.46 is the orbit drag swinging
  the whole ship into view under SwiftShader; on a GPU it is the number to watch.
- **Engine and page agree.** The engine's own fps from the probe (2-4) matches the requestAnimationFrame rate (2.4-2.9 fps), so the
  page-side timing is the engine's frame on this single-threaded build.

## 4. Coverage and limits

| Measure | Chrome / Edge (Android, desktop) | Safari (iPhone, Mac) | Firefox |
| --- | --- | --- | --- |
| Frame percentiles, drift, timeline, cold/warm | yes | yes | yes |
| Bytes (transfer, encoded, decoded) | yes | expected (untested here; a browser that reports 0 sizes is recorded as `sizes_reported: false`) | yes |
| WebAssembly heap | yes (wrapped `instantiate*`) | yes | yes |
| JS heap | yes (`performance.memory`) | no | no |
| Process memory (PSS) | driver on Linux only; Android by `dumpsys meminfo` by hand | no | no |
| GPU memory, temperature, throttling | no | no | no |

- The bookmarklet installs its probe a few milliseconds after the frame's document starts; it caught the WebAssembly heap in every
  validation run (`memory.wasm_heap_hooked`). If a slower device ever misses it, the record says so instead of reporting zero.
- `drive.mjs --cdp` against an Android phone and the bookmarklet on iPhone Safari are untested here (no device): **PENDING (HW)**.
- Exterior and helm inputs are a camera drag; nothing flies a route. The numbers compare devices and builds, not gameplay.
- Frame rates of 1-3 fps under SwiftShader say nothing about a phone GPU. Use the HW records against the #85 thresholds (REPORT
  section 8 there): p50 ≤ 33 ms, p95 ≤ 50 ms at the 0.35 scale floor, ≤ 25 MB gzip before control, ≤ 600 MB tab memory.

## 5. For the next pieces

- #120 selects the next optimisation from comparable evidence: the owner's HW records from PROCEDURE.md, cold and warm, for the three
  experiences on the reference entry phone (#85 D1) and one desktop, are that evidence. Without them the selection can only use the SW
  ranking above.
- The cold start is still the largest cost the harness sees: 47.5 MB gzip, and 4.2-5.4 s to a running engine even on local loopback (SW), on every
  first visit and after every package change. #116 (progressive delivery) changes exactly these rows; rerun the same procedure on the
  same device before and after.

## 6. #145: the capture path for the deployed revision (piece of #144)

**Result: the capture path is ready for the deployed build; every device number is still PENDING (HW).** No phone or GPU is
available in this container and the Pages host is outside its network allowance, so nothing here is a device result.

What #145 added to the #118 harness (lab files only; no page, script or package change):

- **First Look** (`--experience firstlook`, harness option "First look"): the 3-D ship view on Explore, measured through the state its
  page already publishes. Control is the first drawn ship; the record adds draw calls, triangles and redraws in the measured window
  (`runtime.first_look`).
- **Auto against fixed settings** (`--graphics auto|high|medium|low`, harness option "Graphics"): pins the #124 setting for the visit
  through the argument the play page already accepts; never saved. The record stores the applied setting and the engine's rung and
  steps (`settings.graphics`, `runtime.quality`).
- **Deployed revision in every record** (`build.play.git_revision`, `build.first_look.git_revision`, model identity) and in the result
  table, so a capture taken before a deploy finished is visible as such.
- **The #145 session** in [PROCEDURE.md](PROCEDURE.md): 13 records per device (four experiences cold and warm, the walk under Auto,
  High, Medium and Low, one ten-minute Auto run), about 75 minutes.

Verification on a local build of main `9ae6ccd` (CI's commands; quick pipeline PASS, geometry diff 0 against
`baseline_ech_low_tabs_111`), served by `serve.py`. EMU+SW, relative only; data `results/sw145/`, table `results/sw145_summary.json`.

| Run | Control | Before control (gzip) | Frame p50 / p95 | Other |
| --- | --- | --- | --- | --- |
| First look, phone, driver, cold / warm (30 s) | 2.7 / 2.2 s | 5.0 / 0 MB | 433 / 683, 417 / 567 ms | 5,731 draw calls, 1.83 M triangles; 66-67 redraws |
| First look, desktop, driver, cold (30 s) | 2.9 s | 5.0 MB | 633 / 867 ms | same scene counts |
| First look, phone, bookmarklet path, cold (60 s) | 2.3 s | 5.0 MB | 433 / 583 ms | 130 redraws; the harness frame works for First Look |
| Interior, phone, pinned Low, cold / warm (30 s) | 12.1 / 5.9 s | 39.0 / 0 MB | 383 / 483, 383 / 500 ms | rung 0, scale 0.35 as pinned |
| Interior, phone, pinned Auto, cold (30 s) | 12.7 s | 39.0 MB | 433 / 517 ms | rung 2, scale 0.354 |
| Interior, phone, pinned Auto, cold, **10 min** | 11.9 s | 39.0 MB | 383 / 500 ms (1,514 frames, 61 windows) | drift p50 0.89, p95 0.73; wasm heap flat at 194 MB; tab PSS 0.97 GB; Auto stepped 0 → 3 in the first 62 s, then held |

What this shows about the harness, not about devices:

- Pinned settings reach the engine (the rung and scale match the setting in every record) and are labelled in the table.
- Cold and warm are told apart for First Look from its GLB, as for the walk from its engine and pack.
- The ten-minute path completes, keeps 10 s windows to the end and shows no heap growth under SW.
- First Look redraws only while the camera moves, so its frame percentiles mix idle and drawn frames and its first-window drift (up to
  45x here) is the idle start of the drag, not a slowdown. Judge First Look by p95 and the redraw count, never by its drift.
- The 5,731 draw calls of the First Look scene are what #146 reduces; rerun the First Look rows after #146 lands.

Deployed revision: main run 50303984227 deployed `19a412e` (the following commit `9ae6ccd` only deletes a landed `work/` folder and
builds the same site) with the deploy, live verification and the live browser checks green. Outstanding gates, all **PENDING (HW)**:
the #145 session on the reference entry phone (#85 D1) and one desktop; the bookmarklet on iPhone Safari (now 37 kB); `drive.mjs
--cdp` against Android Chrome; the Auto thresholds (50/28 ms), desktop default and DPR 3 floor of #124 (TODO W GFX-6) tuned from those
records.

## 7. #145 revision: the on-site benchmark (owner-approved 2026-12-19)

The 75-minute session of section 6 is replaced by **Status › Benchmark** (`status/benchmark/`, WEB_GRAPHICS §9.5): one Run button on
the public site, about four minutes, an optional ten-minute walk, progress, Cancel and one JSON per device. The owner's procedure is
now five minutes per device (PROCEDURE.md); the bookmarklet and `drive.mjs` stay for comparisons with earlier records.

- **Same recorder.** `probe.js` moved to `web/status/benchmark/probe.js` (one owner; the bookmarklet and the driver read it from
  there). Each step runs in a same-origin frame, as the bookmarklet did; a file holds one `wf-device-diagnostics/1` record per step
  inside a `wf-browser-benchmark/1` envelope (build identity from `release.json`, options, summary rows, the values not available).
  `summarize.py` reads both.
- **No person needed during a run.** First Look turns by the page's own arrow-key handler; the Godot steps add `-- --benchmark`
  (`godot/scripts/controls/wf_benchmark.gd`): the walk walks and turns about every 10 s, EVA looks around and pulses thrust, the helm
  steps warp once, all through the touch layer's channels, so they move the same on a phone and a desktop.
- **Nothing of the visitor's changes.** The benchmark argument switches the first-visit prompts off and uses its own controls profile
  (no write to `wayfarer_controls`); graphics are pinned (never saved); the page puts every `wayfarer*` local and session key back
  after the run, cancelled or failed. Ordinary visits load only the page (no probe, engine or model until Run).
- **Honest classes.** SW from the renderer string, EMU when the browser is automated (`navigator.webdriver`); the result line says
  when a file is not a real-device result. Values a browser does not give are listed under `unavailable`, never filled in.

Checks (`benchmark_check.mjs`, local build of `42140d1` + this change, served like Pages, EMU+SW, functional only): a full run with
the Auto/High/Medium/Low comparison on a desktop (8 steps measured, 283 s wall), Cancel during the walk on a landscape phone (two
records, the second marked cancelled), a release without the play package (the Godot steps fail with a plain reason, First Look still
runs), and the ten-minute walk (600 s, 60 ten-second windows to the end, 795 s wall; its p95 drift of 0.63 only shows the container was busier at the start, since the unit tests ran beside it). Every case: the downloaded file equals the shown report, the seeded `wayfarer*` keys and
the session come back unchanged, no horizontal overflow idle, running or with results, no page errors. Results in `results/benchmark/`.

Finding: in these automated runs every Godot reload counted as cold (33.7 MB again) because Playwright's fresh context keeps an
in-memory cache too small for the 30 MB packs; a real browser profile is expected to cache them, and the first HW files will show it.

Outstanding gates, all **PENDING (HW)**: the benchmark on the reference entry phone (#85 D1) and one desktop after this change is
deployed, cold and warm, one with the ten-minute test; then the #124 thresholds (TODO W GFX-6) and the #148 lighting checks use them.

## 8. Closeout of program #144: the First Look benchmark failure and invalid runs (2026-12-19)

**Owner's first desktop run (HW, Chrome on Linux, NVIDIA GeForce RTX 3070, reported in conversation, no JSON kept):** hardware
WebGL 2 works and the WebGPU API is present; the walk was ready 2.45 s after opening with a warm cache; the engine showed an
instantaneous 45 fps at full render scale. Sustained frame times are **unverified**: the run was cancelled. First Look failed with
`Cannot read properties of undefined (reading 'mark')`. Brave on the same machine reported hardware acceleration off although its
setting was on; nothing points to Wayfarer there (the page only reads the renderer the browser gives it), so it stays a browser or
environment matter.

**Cause.** The benchmark kept `ui.frame.contentWindow`, a proxy that follows whatever document the frame shows, and called
`child.wfDiag.mark` on it after the warm-up. When the document in the frame is replaced during a step (a link or the Back button in
the frame, a reload, a navigation the frame starts itself), the proxy points at a new page without the recorder and the call throws.
The exact error is reproduced on the deployed code by navigating the frame while First Look is measured
(`benchmark_check.mjs --case replaced` against main dcf99a1: step 1 `failed: Cannot read properties of undefined (reading 'mark')`,
`results/benchmark/replaced_desktop_check_before_fix.json`). What replaced the page on the owner's machine is not known from the
report; the fix does not depend on it. The frame was also reused across steps through `about:blank`, which left room for a pending
navigation of the previous step to land on the next.

**Fix (`web/status/benchmark/benchmark.js`).** Each step opens in a new frame element and keeps the recorder and its state from the
moment of installation; every poll, mark and snapshot first checks that the frame still shows that page. A replaced page ends the
step as `failed: the measured page was replaced during the step (the frame now shows …); nothing from it is kept`, and the run goes on
with the next step.

**Invalid results can no longer pass as evidence.** A step is valid only when its page reached control, stayed the same page, stayed
visible, was not cancelled and was measured for at least 90 % of its time. Other steps keep their record (with `settings.valid =
false` and `invalid_reason`) but no frame percentiles or drift in the summary, and the row reads `not valid: <reason>`. The report is
`complete` only when every planned step is valid, otherwise `incomplete`, `cancelled` or `failed`; it carries `planned_steps` and
`valid_steps`, its evidence class comes from valid steps only (`NONE` when there are none), and the file name carries the status
(`…_INCOMPLETE_…`, `…_CANCELLED_…`). `summarize.py` leaves invalid steps out (older files: failed, cancelled, hidden or never ready).

**Checks** (`benchmark_check.mjs`, local CI-recipe build of main dcf99a1 plus this change, served like Pages, EMU+SW, functional only):
the full sequence with the Auto/High/Medium/Low comparison on a desktop (8 of 8 steps valid, status `complete`, 276 s wall), Cancel
during the walk on a landscape phone (First Look valid, the walk `not valid: cancelled` with no frame numbers, status `cancelled`), a
release without the play package (status `incomplete`, 2 of 5 valid), and the new replaced-page case (First Look `not valid: failed:
the measured page was replaced…`, the run continues, status `cancelled`, class `NONE`). Every case: export equals the shown report,
storage and session restored, no overflow, no page errors. Results in `results/benchmark/`.

Outstanding, **PENDING (HW)**: the procedure in PROCEDURE.md "Hardware acceptance" (the one open item of #144).

## Run it

```bash
# a built site (CI recipe) served like Pages
python3 lab/studies/device-diagnostics/serve.py --site <site> --port 8765 &
NODE_PATH=$(npm root -g) node lab/studies/device-diagnostics/drive.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ \
    --experience firstlook|interior|exterior|helm [--graphics auto|high|medium|low] [--profile phone|desktop] [--via direct|harness] [--seconds 60] [--runs cold,warm] \
    [--touch-probe on|off|on,off] --out <dir>
python3 lab/studies/device-diagnostics/summarize.py <dir> [--json <file>]
python3 lab/studies/device-diagnostics/build_bookmarklet.py [--check]     # after editing web/status/benchmark/probe.js or harness.js
NODE_PATH=$(npm root -g) node lab/studies/device-diagnostics/benchmark_check.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ \
    --out <dir> [--case full|cancel|no-play|replaced] [--profile desktop|phone] [--compare on|off] [--extended on|off]
```
