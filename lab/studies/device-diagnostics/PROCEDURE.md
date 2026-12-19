# Physical-device procedure (#118, extended for #145)

Measures the unchanged public experience on a real phone or computer. Opt-in and local: nothing is sent anywhere; you keep the JSON
files and add them to `results/hw/` (or attach them to the issue).

## Hardware acceptance: the one open item of program #144

Everything else in #144 is landed and deployed. Acceptance needs two **complete** benchmark files per device (the result heading says
`Result`, not `Result (incomplete)` or `(cancelled)`, and the file name has no `_INCOMPLETE_` or `_CANCELLED_`), taken after the
closeout fix is live, on two devices:

| Device | Run | What it decides |
| --- | --- | --- |
| Reference entry phone (#85 D1), landscape | cold, Compare ticked, ten-minute test ticked | #85 thresholds (p50 ≤ 33 ms, p95 ≤ 50 ms, ≤ 25 MB before ready), drift p95 ≤ 1.2 over ten minutes, the #124 Auto thresholds (GFX-6) |
| same phone | warm, Compare ticked | warm time to ready; Walk · High against Walk · Medium decides whether #148's ambient occlusion stays on Auto's top rung on a phone |
| Desktop (the owner's Chrome on Linux, RTX 3070) | cold with the ten-minute test, then warm | sustained desktop frame times (the 2026-12-19 run was cancelled), First Look on real hardware |

Steps are the five of the next section. A cancelled or incomplete file is not acceptance evidence; run again. If a browser reports
software rendering on a machine with a GPU (the file says `SW`), check its own GPU page (`chrome://gpu`, `brave://gpu`) before
measuring: that is a browser setting, not a Wayfarer result. Then `summarize.py results/hw/<device>` and judge as below; the closing
thread records the verdict on #145 and #144 and tunes GFX-6 only from these HW files.

## The #145 session: the on-site benchmark (about 5 minutes per device, or 15 with the ten-minute test)

Do it on the reference entry phone (#85 D1) and one desktop. No computer, script or bookmarklet is needed.

1. **Confirm the deployed revision.** The newest run of https://github.com/densho-media/ignition-wayfarer/actions/workflows/web-explorer.yml?query=branch%3Amain
   has its live checks green. The result names the revision it measured (`build.git_revision`); if it is not that run's commit, the
   deploy had not finished: wait and run again.
2. **Cold run.** Clear this site's data (Chrome: lock icon › Site settings › Clear and reset; Safari: Settings › Safari › Advanced ›
   Website Data › densho-media.github.io › Delete), charge above 50 %, close other tabs. Open
   https://densho-media.github.io/ignition-wayfarer/status/benchmark/, open **Options**, tick **ten-minute stability test**, write the
   device name, hold a phone in landscape and press **Run benchmark**. Do not touch the screen until it ends: a tap on a link or
   Back inside the frame replaces the page and fails that step. Cancel keeps the steps finished so far; the cancelled step and the
   file are marked as not complete.
3. **Warm run.** Press **Run benchmark** again at once (without the ten-minute test): the files now come from the cache.
4. **Download JSON** after each run (or Share… on a phone) and put both files in `results/hw/<device>/` or attach them to the issue.
   Note in the issue if the device got hot, dimmed or the tab reloaded (a reload is a result).

`python3 lab/studies/device-diagnostics/summarize.py results/hw/<device>` reads the files (each holds one record per step). Judge
against the #85 thresholds (p50 ≤ 33 ms, p95 ≤ 50 ms, ≤ 25 MB gzip before control, ≤ 600 MB tab memory) and the ten-minute drift (a
p95 ratio above 1.2 means the device slows down over time). The rest of this page is the general #118 procedure (bookmarklet and
remote debugging), kept for comparisons with earlier records.

Measures the unchanged public experience on a real phone or computer. Opt-in and local: nothing is sent anywhere; you keep the JSON
files and add them to `results/hw/` (or attach them to the issue). About 25 minutes per device for the three experiences, cold and
warm.

## Before you start

- Charge the device above 50 %, unplug it for the run (note it if you cannot), switch off power saving, close other tabs and apps,
  and let it cool for a few minutes if it is warm. Note the room (warm or cool) in the Notes field.
- Use Wi-Fi or a known mobile link; write which in Notes. Bytes are exact either way; times depend on the link.
- Hold the phone in landscape. The game offers full screen; the harness asks for it at Start.

## Path A: any phone or browser (bookmarklet)

1. Install once: create a bookmark of any page, edit it, and paste the whole content of `bookmarklet.txt` as its address
   (about 37 kB; one line starting `javascript:`). Name it `WF diag`. On an iPhone, create it in Safari on a Mac and let iCloud sync
   it, or edit a bookmark on the phone; on Android, sync it from desktop Chrome or edit a bookmark on the phone.
2. Cold start: clear this site's data (Chrome: lock icon › Site settings › Clear and reset; Safari: Settings › Safari › Advanced ›
   Website Data › densho-media.github.io › Delete).
3. Open https://densho-media.github.io/ignition-wayfarer/ and select the `WF diag` bookmark (Chrome Android: type `WF diag` in the
   address bar and pick the bookmark; Safari: Bookmarks).
4. Choose the experience, 3 min, the Graphics setting, Real device (HW), write a label (`model, browser version`) and press **Start measurement**.
5. Play as the game asks (the first visit asks for keys on a computer or shows the touch welcome on a phone; answer it as usual: its
   time is recorded separately). After control, a 6 s countdown, then follow the line at the top: Interior walk with the left stick;
   Exterior look around with the right stick and thrust a little; Helm tap Warp + once and watch.
6. At the end, **Save JSON** (or Share… to mail it to yourself). Then press Start again at once for the warm (cached) run.
7. Repeat steps 2-6 for the other experiences (First look, Exterior, Helm).

## Path B: Android phone or desktop Chrome over USB / remote debugging (automated input, same record)

Needs Node.js and Playwright on a computer (`npm i -g playwright`; no browser download needed for an attached phone).

```bash
# Android: Developer options › USB debugging on, phone connected, Chrome open on the phone
adb forward tcp:9222 localabstract:chrome_devtools_remote
# desktop Chrome instead: start it with --remote-debugging-port=9222 --user-data-dir=<empty folder>
NODE_PATH=$(npm root -g) node lab/studies/device-diagnostics/drive.mjs --cdp http://127.0.0.1:9222 \
    --base https://densho-media.github.io/ignition-wayfarer/ --experience interior --seconds 180 --runs cold,warm \
    --label "Pixel 7, Chrome 131" --class HW --out lab/studies/device-diagnostics/results/hw
```

The driver clears the site's cache and storage before a cold run, answers the first dialog, holds the stick (or drags the view) for
the measured window and writes one JSON per run. Memory on Android: optionally run `adb shell dumpsys meminfo com.android.chrome`
before and after and paste the TOTAL PSS lines into the label or Notes.

## What each record holds

Device (user agent, client hints, DPR, screen, cores, device memory, WebGL renderer), build (play package entry, Godot version,
viewer commit), settings (experience, window, touch probe, full screen), cache (cold, warm, mixed, decided from the transfer sizes),
timeline (engine running, scene ready, first dialog, control, measured window), bytes by kind and before control, frame-time
percentiles over the window and per 10 s window with the drift of the last against the first, the WebAssembly heap and JS heap
over time, the engine's own fps and render scale (touch probe). `python3 lab/studies/device-diagnostics/summarize.py results/hw`
prints them as one table.

## Rules for the numbers

- A record is **HW** only when you ran it on the real device and its WebGL renderer is a GPU; the probe labels a software renderer
  SW and an emulated profile EMU whatever you choose.
- Frame numbers from Path A are taken with the game in a same-page frame (an iframe); Path B runs it as the top page. Compare a
  device with itself across builds on the same path.
- Not available in a browser page: total process memory on iPhone, GPU memory, temperature and throttling state. Note visible
  heat or a reload by the browser (a tab kill) in Notes; a kill is itself a result.
