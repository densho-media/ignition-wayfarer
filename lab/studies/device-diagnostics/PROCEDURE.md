# Physical-device procedure (#118, extended for #145)

Measures the unchanged public experience on a real phone or computer. Opt-in and local: nothing is sent anywhere; you keep the JSON
files and add them to `results/hw/` (or attach them to the issue).

## The #145 session (deployed revision, First Look to helm, Auto against fixed settings, ten minutes)

About 75 minutes per device. Do it on the reference entry phone (#85 D1) and one desktop. Per device:

1. **Confirm the deployed revision.** Open https://github.com/densho-media/ignition-wayfarer/actions/workflows/web-explorer.yml?query=branch%3Amain
   and check that the newest run has the live checks green. Write its short commit in the label. Every record also stores the revision
   it measured (`build.play.git_revision`, `build.first_look.git_revision`; the result table shows it as **Revision**). If the two
   differ, the deploy had not finished: throw the record away and wait.
2. **Cold and warm, all four experiences**, Graphics left at "As saved in the game (default)", 3 min each: First look, Interior,
   Exterior, Helm (Path A steps 2-6 below). First Look is the 3-D ship view on Explore; turn it with one finger and zoom now and then.
3. **Auto against fixed settings**, warm, Interior only, 3 min each: Graphics "Pin Auto", then "Pin High", "Pin Medium", "Pin Low".
   A pinned setting holds for that visit only and is never saved, so your own choice in the game stays as it was.
4. **Ten minutes**, warm, Interior, Graphics "Pin Auto", 10 min. Note in Notes whether the device got warm, dimmed or reloaded the
   tab. A reload is a result: write it down and save what you have.
5. Save every JSON (file names carry the experience, cache and time), put them in `results/hw/<device>/` or attach them to #145.

That is 4 x 2 + 4 + 1 = 13 records per device. On Path B the same session is (`--graphics` pins a setting, `--experience firstlook`
measures First Look; add `--profile desktop` for a desktop's own Chrome only when it is not attached):

```bash
D=lab/studies/device-diagnostics; OUT=$D/results/hw/<device>; B=https://densho-media.github.io/ignition-wayfarer/; L="<model>, <browser>, <rev>"
for x in firstlook interior exterior helm; do NODE_PATH=$(npm root -g) node $D/drive.mjs --cdp http://127.0.0.1:9222 --base $B --experience $x --seconds 180 --runs cold,warm --label "$L" --out $OUT; done
for g in auto high medium low; do NODE_PATH=$(npm root -g) node $D/drive.mjs --cdp http://127.0.0.1:9222 --base $B --experience interior --graphics $g --seconds 180 --runs warm --label "$L" --out $OUT; done
NODE_PATH=$(npm root -g) node $D/drive.mjs --cdp http://127.0.0.1:9222 --base $B --experience interior --graphics auto --seconds 600 --runs warm --label "$L" --out $OUT
python3 $D/summarize.py $OUT
```

Judge against the #85 thresholds (p50 ≤ 33 ms, p95 ≤ 50 ms, ≤ 25 MB gzip before control, ≤ 600 MB tab memory) and the ten-minute
drift (a p95 ratio above 1.2 means the device slows down over time). The rest of this page is the general #118 procedure.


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
