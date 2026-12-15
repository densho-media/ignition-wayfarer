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

## Run it

```bash
# a built site (CI recipe) served like Pages
python3 lab/studies/device-diagnostics/serve.py --site <site> --port 8765 &
NODE_PATH=$(npm root -g) node lab/studies/device-diagnostics/drive.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ \
    --experience interior|exterior|helm [--profile phone|desktop] [--via direct|harness] [--seconds 60] [--runs cold,warm] \
    [--touch-probe on|off|on,off] --out <dir>
python3 lab/studies/device-diagnostics/summarize.py <dir> [--json <file>]
python3 lab/studies/device-diagnostics/build_bookmarklet.py [--check]     # after editing probe.js or harness.js
```
