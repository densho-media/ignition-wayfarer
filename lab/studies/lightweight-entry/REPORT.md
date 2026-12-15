# Lightweight first view: the ship in three.js before any Godot download (#128, program #114)

Study, ACTIVE. A lab prototype, not canon and not on the site: no public route, production loader or engine changed, and nothing is
adopted. Evidence classes as in docs/WEB_GRAPHICS.md section 9.1: **MEASURED** (bytes, request logs, file contents), **EMU + SW**
(emulated phone viewport, SwiftShader on four cloud CPU cores: relative only, never device performance), **ESTIMATE** (computed under
stated assumptions), **UNMEASURED**. No phone was available to this run: **every HW figure is PENDING (HW)**.

## 1. Answer

- **It fits, narrowly.** The preview reaches first interaction after **4.94 MB on the wire** (gzip, headers included; 10 requests),
  against the 5 MB target, cold, on every profile. That is 56 kB (1.1 %) of headroom. A repeat visit within Pages' 10 min cache
  fetches about 1 kB (only `ship.json`, fetched past the cache like the viewer's `build.json`). MEASURED.
- **No Godot or EVA byte before opt-in.** Across 16 preview loads (8 sessions, each cold and repeat; phone, landscape, desktop, 4x CPU) no request went
  to `play/`, a `.pck` or the engine; the page's only references to the Godot experiences are three links. The engine and the shared
  walk-and-EVA pack (47.57 MB) arrive only after Walk inside and the launch page's Start. MEASURED.
- **Same ship, same picture.** The ship is the viewer's own COAST GLB re-encoded with meshopt: the same 5,765 nodes, 3,780 meshes, 308
  materials and 1.44 M indexed triangles, the same node names, and the same draw calls per pose as Explore Ship (5,731 at the
  three-quarter view). At the four matched poses the two pages look alike (section 5). MEASURED.
- **Against Explore Ship** (the current lightest 3-D view): 2.18 MB less to first interaction (4.94 against 7.12 MB, -31 %), phone tab
  memory 658 against 746 MB PSS (-12 %), the same frame cost (orbit p50 800 against 830 ms on the phone, SW), and no draws while still
  (0 against 3 per 5 s). EMU + SW for frames and memory.
- **Handoff cost.** Walking in from the preview downloads the same 47.57 MB as a direct start; the preview saves nothing for the walk,
  and nothing of it is fetched again. Locally the walk gave control 8.4 s after the tap on the phone profile (7.5 s to the first
  frame of the welcome); on typical 4G the 47.57 MB alone take about 32 s (ESTIMATE, 12 Mbit/s). A visitor who goes on to walk pays
  4.94 MB (+10 %) more in total and sees the ship about 28 s sooner (ESTIMATE).
- **Not proven:** frame time and memory on a real phone. The preview draws the whole ship in 5,731 calls; on real GPUs call submission
  is the expected limit (WEB_GRAPHICS 6.2). PENDING (HW), section 7.

## 2. Pinned inputs

| Input | Value | Class |
| --- | --- | --- |
| Revision | main 0e4d3e6 (release `20261215-0e4d3e6-dirty`; dirty only by the character timings of #94 F1) | MEASURED |
| Geometry | `baseline_ech_low_tabs_111` (EC-H #111, the current production ship), quick pipeline diff 0 (changed 0, added 0, removed 0) | MEASURED |
| Viewer GLB | `wayfarer-3e74248e1efd.glb`, Draco, 10.26 MB raw, 6.67 MB gzip | MEASURED |
| Preview GLB | `ship-d8470c116b7a.glb`, `gltf-transform meshopt` 4.2.1 (quantized, meshopt), 14.74 MB raw, **4.72 MB gzip** | MEASURED |
| Page and code | `index.html`, `entry.js`, three.js 0.170.0 core, GLTFLoader, OrbitControls, RoomEnvironment, BufferGeometryUtils, meshopt decoder: 0.22 MB gzip | MEASURED |
| Godot walk | Godot 4.7.2, `walk-401051bd1789` (pack 43.1 MB raw, 37.35 MB gzip), engine wasm 39.5 MB raw, 10.11 MB gzip | MEASURED |
| Server | `lab/studies/device-diagnostics/serve.py`: under `/ignition-wayfarer/`, gzip -6, `Cache-Control: max-age=600`, as Pages serves (#120) | MEASURED |

Built locally with CI's commands (`pipeline --quick`, `play-characters`, `web --native`, 11.7 min); the native walk, locomotion, worker,
inspection, flight and EVA-operations checks passed in that build.

## 3. The prototype

`entry/` is one phone-first page: the ship fills the viewport between a one-line header (name, MODEL chip, model identity) and a
footer with **Walk inside** (primary, `../interior/`), **Go outside** (`../exterior/`) and **Full 3D viewer** (`../viewer/`), plus one
sentence on what each choice costs. One finger turns, two fingers (or the wheel) zoom; panning is off. Lighting, tone mapping, field of
view, the three-quarter framing and the `#cam=` bookmarks copy the viewer. The drive's 52 effect nodes (plume, burn core, hot layers)
are hidden, as the viewer shows them with the drive off; the first stills showed the plume cones until that was fixed. The page draws
only while the camera moves and for 1.5 s after (the viewer's active budget), never while still.

`prep.py` stages it at `<site>/lab-entry/` of a built site from the viewer's own files; it is never under `web/` and never deployed.

## 4. Measurements

Medians; phone = 390 x 844 CSS px at DPR 3 with touch (portrait, phone-first), landscape = 844 x 390, desktop = 1280 x 800 at DPR 1.
Orbit = 70 % one-finger (or mouse) orbit and 30 % pinch (or wheel) zoom over 12 s, frame = interval between draws. Data in
`results/summary.json`, one record per run in `results/bench/`.

| Page, profile | Runs | Wire to first interaction | Ready | Orbit p50 / p95 | PSS total | JS heap | Draws while still (5 s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Preview, phone | 3 | 4.94 MB (10 req.) | 3.6 s | 800 / 850 ms | 658 MB | 23 MB | 0 |
| Preview, phone landscape | 1 | 4.94 MB | 4.7 s | 1,017 / 1,450 ms | 662 MB | 30 MB | 0 |
| Preview, phone, 4x CPU throttle | 1 | 4.94 MB | 7.0 s | 1,000 / 1,333 ms | 659 MB | 50 MB | 0 |
| Preview, desktop | 3 | 4.94 MB | 4.1 s | 1,017 / 1,217 ms | 674 MB | 43 MB | 0 |
| Explore Ship viewer, phone | 2 | 7.12 MB (24 req.) | 4.3 s | 830 / 977 ms | 746 MB | 34 MB | 3 |
| Explore Ship viewer, desktop | 2 | 7.12 MB | 4.4 s | 1,132 / 1,461 ms | 721 MB | 43 MB | 3 |

- **Repeat visits** (navigate away, then back, cache kept): preview 1 kB, viewer 1.7 kB; ready 3.4 s (phone) and 4.3 s (desktop),
  because decoding and the first draw, not the network, dominate a local load. MEASURED / EMU + SW.
- **Typical 4G** (12 Mbit/s, ESTIMATE): preview 3.3 s of transfer, viewer 4.8 s, the Godot walk 31.7 s.
- **Frames** are SW: SwiftShader draws the whole ship at about one frame per second on any page here, so the table ranks nothing between
  the two pages beyond "equal draw work". Wider canvases cost more (desktop and landscape against portrait).
- **Memory** is the Chromium tab's proportional set size (browser, GPU, renderer and utility processes); GPU-process memory in SW is
  CPU RAM, so real-device numbers will differ. EMU + SW.

**Handoff** (one run each, cold Godot cache, from the preview's Walk inside through the launch page's Start):

| Profile | Tap to launch page | Tap to first walk dialog | Tap to control | Wire | Preview files fetched again | PSS preview / at control |
| --- | --- | --- | --- | --- | --- | --- |
| Phone | 0.4 s | 7.5 s | 8.4 s (welcome tapped) | 47.57 MB, 14 requests | 0 | 652 / 1,019 MB |
| Desktop | 0.4 s | 6.8 s | 22.4 s (six setup keys answered by the script, 1.2 s each) | 47.57 MB | 0 | 649 / 1,004 MB |

The local times include no network delay; the 47.57 MB are the full cost of a first walk with or without the preview (#118 measured
47.5 MB and 9.1-10.4 s cold to control for a direct start on the landscape phone profile). At control the tab holds 1,004-1,019 MB, inside
the 712-1,094 MB of #118's direct-start records, so no preview memory is evidently left behind (EMU + SW).

## 5. Matched views and quality gaps

`stills.mjs` opens both pages at the same bookmark and captures the canvas only; `results/stills/` holds one side-by-side picture per
profile and pose (preview left, viewer right): the default three-quarter view and the three bookmarks of the owner's 2026-12-14
screenshots (#104): habitat bay, bow quarter and aft quarter. Cameras match exactly at the bookmarks; the default view differs
by 1-3 % in distance because the preview's canvas is shorter (header and footer) than the viewer's.

| Gap | Seen | Effect | Remedy if adopted |
| --- | --- | --- | --- |
| No picking, part labels, appearance modes, drive, engine or fuel panels | by design | the preview shows; the viewer explains | the Full 3D viewer link |
| Brow ram-face fractal shielding pattern (viewer `shield.js`) not applied | close views of the Brow only | finer surface pattern missing | load the shield GLSL (3 kB) |
| Portrait framing fits the ship's length to the width | phone, default view | the ship uses about half the screen height | a portrait-specific default direction |
| Meshopt quantization | not visible at the four poses | none seen | none |
| Whole ship in 5,731 draw calls | every view | likely real-phone CPU limit (WEB_GRAPHICS 6.2) | batching or a coarser first-view representation (#126, GFX-4) |
| No progressive first frame | load | about 3.5 s (SW) of blank canvas with a percentage line | a thumbnail placeholder from `tools/thumbs.py` |

## 6. Against the targets and #120

- **≤ 5 MB lightweight view (#114): MET, 4.94 MB, 1.1 % headroom.** A larger ship or more page code would cross it; #126's
  compression and LOD comparison is the place to win margin, not a budget increase.
- **#120 G4 / #85 D3** asked whether a three.js first view may precede the Godot start. This prototype gives the owner a measured
  version of that option on the production ship: 4.94 MB to a useful orbit and zoom, the same picture as Explore Ship, no Godot download
  before the tap, and an unchanged walk afterwards. It changes the visitor flow and adds a second runtime to keep in step (the viewer
  already is one), so adoption stays the owner's decision; nothing here adopts it.

## 7. Remaining hardware checks

| ID | Check | Needs |
| --- | --- | --- |
| L1 | Preview orbit frame p50/p95 and draws on the reference entry phone (#85 D1) at DPR 2 and at `?dpr=1.25` | a built site reachable from the phone, or a lab Pages copy |
| L2 | Tab memory on Android (`dumpsys meminfo`) for the preview and the viewer | owner device |
| L3 | Real 4G cold first interaction against the 3.3 s ESTIMATE | owner device on mobile data |
| L4 | Handoff on the phone: preview, Walk inside, Start, control; memory after the page switch | owner device |

## 8. Limitations

- Every frame and memory number is EMU + SW; the bytes, request logs, draw counts and the opt-in check are renderer independent.
- Few runs (3 per preview profile, 2 per viewer profile, 1 per handoff); medians, no confidence intervals.
- Local serving has no latency or bandwidth limit; network seconds are ESTIMATE from wire bytes at 12 Mbit/s.
- The handoff script answers the desktop controls setup at a fixed 1.2 s per key, so desktop tap-to-control measures the script.
- The preview is staged in a locally built site; no public URL serves it.
- `lab/README.md` is not edited (program #114 keeps pieces off shared indexes), so the entry is not on the Engineering pages yet.

## 9. Reproduce

```
# a built site (CI recipe), outside the repository
python3 tools/workflow.py pipeline --quick --previews none --tests none
python3 tools/workflow.py play-characters --out <dir>/_characters
python3 tools/workflow.py web --pipeline-run runs/<quick run> --out <dir>/_site --native --characters <dir>/_characters
python3 lab/studies/lightweight-entry/prep.py --site <dir>/_site --out lab/studies/lightweight-entry/results/prep.json
python3 lab/studies/device-diagnostics/serve.py --site <dir>/_site --port 8765 &
node lab/studies/lightweight-entry/bench.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ --profile phone --out <out> --tag entry_phone_r1 --handoff interior
node lab/studies/lightweight-entry/bench.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ --page viewer --profile phone --out <out> --tag viewer_phone_r1
node lab/studies/lightweight-entry/stills.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ --out <stills>
python3 lab/studies/lightweight-entry/summarize.py --bench <out> --stills <stills> --screens
```

Open `http://127.0.0.1:8765/ignition-wayfarer/lab-entry/` to try it; `#cam=x,y,z,tx,ty,tz` opens a viewer bookmark, `?diag` draws every
frame, `?dpr=` caps the pixel ratio.
