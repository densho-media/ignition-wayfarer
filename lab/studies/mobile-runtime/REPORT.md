# Mobile browser runtime: Godot Web against a browser-native prototype (#85, WF-1 of #84)

Study, ACTIVE. Lab work, not canon; nothing in production changed. Evidence classes as in docs/WEB_GRAPHICS.md section 9.1: **SW**
(SwiftShader software WebGL in a 4-core cloud container: relative only, never device performance), **EMU** (emulated phone viewport,
touch and CPU throttling), **MEASURED** (bytes, counters, memory, build times: renderer independent), **ESTIMATE** (computed from
measured bytes under stated assumptions), **SOURCE** (a cited document). No real phone, GPU or mobile network was available:
every HW row is **PENDING (HW)**.

## 1. Answer

**Keep Godot Web as the production engine for the program's visitor paths, and spend the next performance effort on what the
measurements show is actually large: delivery bytes and memory, not the renderer.** The evidence does not support a migration
(which would need an owner decision anyway):

- **Frame cost is not where the two differ.** On the same ring A scene at the same touch render scale (0.35 of device pixels),
  software WebGL gives Godot 2.8 fps and the prototype 4.1 fps (SW). The prototype draws only the ship: no characters, HUD,
  physics, doors or simulations, which Godot runs on the same thread. A 1.5x gap under SwiftShader with that much less work is not
  evidence that a rewrite would be faster on a phone GPU, and on the desktop-size interior Godot was the faster of the two (4.6
  against 2.9 fps, SW, though behind its controls setup dialog).
- **Delivery and memory are where they differ, by a lot.** A cold Explore Interior visit fetches 82.4 MB (47.0 MB gzip, about 32 s
  on a typical 4G link, ESTIMATE) before the first control; the prototype fetches 16.3 MB (5.0 MB gzip, about 3.6 s). The Godot tab
  holds about 985 MB of resident memory (PSS, all its processes) against about 470 MB. Most of that gap is Godot-side packaging
  that can be reduced without changing engines (section 4): the ship scene is 24.0 MB inside a pack that gzip shrinks by only 14 %,
  the pack carries all three characters and every simulation for either experience, and any script edit re-downloads the whole
  42.6 MB pack.
- **Rewriting is expensive.** The walk, EVA and trainings are 20,614 lines of GDScript in 61 files on Jolt physics, the controls
  system and the simulation checks; the prototype's 203 lines reproduce only the camera, lights and touch walk.

What would change the answer is written as thresholds in section 8: they need the owner's real-device measurements (GFX-1D).

## 2. Pinned inputs

| | |
| --- | --- |
| Commit | main `4a4dc1f` (DUST-6, #80) |
| Geometry | `baseline_hardening_reconcile_22`, quick pipeline fingerprint diff 0 (changed 0, added 0, removed 0) |
| DOCKED package | `wayfarer_docked.glb` sha256 `81a8fb79bfb3e23c…` (71.5 MB, 1,828,214 triangles), `manifest_docked.json` `a65320e8…`, `wf_sim_rig.json` `2d2df602…` |
| Godot build | 4.7.2 stable, play entry `walk-69b93f900451.html`, engine wasm 39.5 MB, pack 42.6 MB (`results/summary.json` `payload_bytes`) |
| Prototype | three.js 0.170.0 (the site's pinned copy), the same DOCKED GLB recompressed by gltf-transform 4.2.1 (meshopt 15.3 MB, Draco 8.0 MB) |
| Browser | Playwright Chromium headless shell, ANGLE on SwiftShader (Vulkan, Subzero); `navigator.gpu` present, **no WebGPU adapter** |

The whole site was built locally the way CI builds it (`workflow.py pipeline --quick`, characters, `workflow.py web`), not taken
from the deployed site: the Pages artifact host is outside this container's network allowance.

## 3. What was compared

- **Same scene.** The prototype loads the very GLB the walk imports and starts at the walk's own ring A spawn
  (`excursion.gd _ring_start`: the landing well's mouth, facing along the circuit from `wf_sim_rig.json`). It copies the walk's
  lighting rules (colour ambient 0.18, AgX, a point light per manifest emitter with the nearest 16 within 14 m on, 235 emitters)
  and its touch resolution rule (1.25 CSS px per pixel, adaptive down to 0.35 of device pixels in a 24-45 fps band).
- **Same path.** Phone profile: 844 x 390 CSS px at DPR 3, touch, landscape (the CI touch walk's profile, EMU). The left thumb holds
  the stick forward for 20 s after a 6 s warm-up. Exterior: Godot's EVA Operations has no touch controls yet, so the exterior runs
  at 1280 x 800 with a slow mouse orbit for both; one phone-size run each is kept for bytes and memory.
- **Same measurement.** One fresh browser profile per run (cold cache), `bench.mjs` for both runtimes: bytes from the network log,
  time to first control (Godot: its touch welcome or the `WF_EVA_OPS ready` line; prototype: its ready flag), frame intervals by
  `requestAnimationFrame` (Godot's web main loop runs on it), proportional set size of every browser process of the run, JS heap.
  Three runs for the main views (medians), one for the variants.
- **Not the same.** The prototype has no physics, collisions, doors, characters, HUD, learning points, trainings or simulations, a
  first-person camera where the walk shows the newcomer from behind, and a simplified visibility range (meshes under 2 m hidden
  beyond 28 m) instead of the production layer. It measures the floor of a browser-native path, not a finished experience.

## 4. Results

### 4.1 Interior, phone (ring A deck, stick held forward)

| | Godot Web (production) | Prototype (three.js, meshopt) | Class |
| --- | --- | --- | --- |
| Transferred before control | 82.4 MB in 4 requests (wasm 39.5, pack 42.6, js 0.28) | 16.3 MB in 11 requests (GLB 15.3, code 0.91) | MEASURED |
| Same, gzip as Pages serves it | 47.0 MB (wasm 10.1, pack 36.8) | 5.0 MB (Draco variant 4.1 MB) | MEASURED |
| Engine ready / first control, local server | 2.2 s / 4.0 s (touch welcome on screen) | 1.1 s | SW, local loopback |
| Same with 4x CPU throttling | 8.3 s / 10.7 s | 2.6 s | EMU |
| Frame time p50 / p95 | 350 / 433 ms (2.8 fps) | 233 / 283 ms (4.1 fps) | SW |
| Same with 4x CPU throttling | 433 / 483 ms (2.3 fps) | 267 / 317 ms (3.7 fps) | SW + EMU |
| Render scale reached | 0.35 (floor) | 0.35 (floor) | SW |
| Draw calls / triangles | not exposed by the web build (GFX-1C) | 269 / 534 k | MEASURED |
| Resident memory, all processes (PSS) | 985 MB (renderer 470, GPU process 399) | 468 MB (renderer 239, GPU process 128) | MEASURED (SW GPU process) |
| JS heap | 13 MB (the wasm heap sits in the renderer PSS) | 26 MB | MEASURED |

Variants (one run each, SW): the Draco GLB transfers 9.2 MB (4.1 MB gzip) but starts no faster locally (1.4 s) and holds 594 MB
PSS (the decoder's wasm heap); the uncompressed GLB (72.4 MB) starts in 1.2 s locally but would be 16.3 MB gzip over a network.
Meshopt is the better default for a browser-native path: smaller after gzip than its raw size suggests, decoded without a worker
heap.

### 4.2 Exterior and desktop

| | Godot Web | Prototype | Class |
| --- | --- | --- | --- |
| Exterior, desktop: engine ready | 2.3 s, then a first-visit controls setup of 7 questions (the benchmark's 12 key presses in 23 s left 2 actions open, some answers being refused) | 1.5 s, orbit at once | SW |
| Exterior, desktop: frame p50 | 250 ms (4.0 fps; view near the hatch, behind the setup dialog) | 417 ms (2.3 fps; whole ship, 5,337 calls, 1.81 M triangles) | SW |
| Exterior, desktop: PSS | 809 MB | 561 MB | MEASURED |
| Interior, desktop: first control / p50 | 3.9 s / 217 ms (behind the 6-question setup dialog) | 1.5 s / 300 ms | SW |

The exterior frames are not like for like: EVA Operations starts at the hatch with a small part of the ship on screen, the prototype
frames the whole ship with every mesh drawn (no exterior tiers, no instancing). They show that 5,300 draw calls cost more than the
hatch view under software rendering, which is the viewer's known GFX-4/GFX-9 problem, not an engine verdict.

### 4.3 Visual comparison

Stills in `results/stills/` (phone and desktop, start and end of each window). Godot shows the newcomer from behind, the berth
compartment with signage, doors and the HUD (map, Use, View, Jump, stick). The prototype shows the corridor at eye height with the
same lamps and palette, flatter shading and none of the fit-out cues the runtime grammar and production layer add. Visual parity was
not attempted and is not claimed; the prototype's look would need the walk's material grammar, the production layer and characters
before any HW frame comparison could be called equal.

### 4.4 Iteration time (MEASURED, this container, 4 cores)

| Change | Godot path | Browser-native path |
| --- | --- | --- |
| Geometry or parameters | Blender build 116 s + DOCKED export 108.5 s, then Godot import 10.4 s and web export 4.7 s | the same Blender build and DOCKED export, then gltf-transform 3.1 s (meshopt) |
| A runtime script | re-import 3.7-4.2 s + web export 3.4-3.7 s, and every returning visitor re-downloads the 42.6 MB pack (its name is its hash) | edit and reload; only the edited file changes name |
| Whole site from a clean checkout | 9.7 min (pipeline 2.1 min with characters 3.3 min in parallel, web export and Godot 6.4 min) | not built; same Blender share |

The shared Blender and export share dominates both paths. The difference that matters to visitors is the script-edit row: with one
pack, a code fix costs every returning visitor the whole pack again.

## 5. Platform facts

| Topic | Finding | Class |
| --- | --- | --- |
| WebGL 2 | Both runtimes need it; the play launcher already probes for it. It is the only API Godot's web export uses. | SOURCE (docs/WEB_GRAPHICS.md 3.1) |
| WebGPU, browsers | Chrome/Edge desktop since 113, Chrome Android since 121 (Android 12+, Qualcomm/ARM GPUs); Safari 26 on macOS, iOS and iPadOS; Firefox 141 on Windows, 145 on Apple-silicon macOS; Firefox Android and Linux still in progress. | SOURCE ([web.dev](https://web.dev/blog/webgpu-supported-major-browsers), [gpuweb status](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status)) |
| WebGPU, this container | `navigator.gpu` exists but no adapter: nothing WebGPU could be measured here. | MEASURED |
| WebGPU, Godot | Godot 4.7 web export is WebGL 2 (Compatibility) only; WebGPU exists only as an unofficial fork with desktop-only self-reported benchmarks. | SOURCE ([Godot web export docs](https://docs.godotengine.org/de/4.4/_sources/tutorials/export/exporting_for_web.rst.txt), [fork](https://github.com/dwalter/godotwebgpu)) |
| WebGPU, three.js | `WebGPURenderer` falls back to WebGL 2; TSL compiles to both; the project describes it as still evolving. Minified r187: `three.webgpu.js` 450 kB + `three.core.js` 396 kB (227 kB gzip) against 370 + 396 kB (195 kB gzip) for the WebGL build. | SOURCE ([three.js manual](https://threejs.org/manual/en/webgpurenderer)); MEASURED (bundle sizes) |
| GitHub Pages | Static files, no custom headers: no COOP/COEP, so no threads or `SharedArrayBuffer` (single-threaded Godot, physics and rendering on one thread), gzip by Pages, 100 MB per file, 1 GB per site, `max-age=600`. Both paths fit; the Godot pack is the file closest to the limits. | SOURCE (docs/WEB_GRAPHICS.md 3.3) |

## 6. Licences, engines and TS against Wasm

| Engine | Licence | Runtime size (min / gzip) | Notes | Class |
| --- | --- | --- | --- | --- |
| Godot 4.7.2 web | MIT | wasm 39.5 MB / 10.1 MB + js 0.28 MB | the production engine; editor, physics, UI, animation, controls already built | MEASURED |
| three.js 0.170.0 | MIT | 692 kB / 171 kB (+ GLTFLoader 24 kB gzip) | already on the site (viewer, Engineering pages) | MEASURED |
| PlayCanvas 2.24.4 | MIT | 2.90 MB / 750 kB (full build) | engine and physics wrapper; editor is a hosted service | MEASURED |
| Babylon.js 9.39.0 | Apache-2.0 | 9.08 MB / 1.97 MB (full UMD; tree-shaken ES modules are smaller, not measured) | most built-in features of the browser-native engines | MEASURED |
| Bevy (Rust to Wasm) | MIT / Apache-2.0 | not built here | WebGL 2 is still its web default; Wasm size and start-up are its known costs | SOURCE ([Bevy](https://bevy.org/news/bevy-webgpu/)) |
| Unity Web | proprietary, per-seat | not considered | royalties and licensing break the #84 constraint | SOURCE |

All open candidates meet "open source, no per-user royalties". Each needs its own notices checked for redistribution (the Godot
pages already ship GODOT_LICENSE and GODOT_COPYRIGHT; three.js ships its LICENSE in the vendor folder).

**TS against Wasm.** The measurements point the same way the sizes do: a Wasm engine brings a fixed floor (Godot: 10.1 MB gzip and a
renderer heap of about 470 MB in this scene) in exchange for an editor, physics and a toolchain the project already uses; a JS/TS
engine starts from about 0.2 MB gzip and pays per feature in code the project would have to write and test. Wasm is not slower at
the frame here (SW numbers are within 1.5x with Godot doing more work); its cost is start-up bytes and memory. Rust/Wasm engines
(Bevy) carry the same floor without the existing investment and are not recommended.

**Authoring cost (ESTIMATE).** The prototype took about 200 lines and a few hours for camera, lamps, resolution and a touch walk,
all reusing the existing GLB and rig. The production runtime is 20,614 lines of GDScript in 61 files, plus Jolt physics, the
controls overlay, the Godot editor's scene tools and the runtime checks the CI runs. Reproducing it browser-native would be a
multi-month rewrite with a second set of physics and controls to validate; that is the "engine migration" #84 rules out without an
owner decision.

## 7. Godot-side levers the numbers point to (for later pieces, not done here)

1. **Pack size.** The ship scene is 24.0 MB of the 42.6 MB pack and gzips poorly (the pack is 36.8 MB gzipped). Godot's import
   options (vertex compression, mesh LOD import off for never-near parts, splitting the ship into a separately loaded resource) are
   untested here. The browser-native prototype shows the same mesh content fits in 4.8 MB gzip with meshopt.
2. **Split the pack per experience.** Interior needs the newcomer (2.2 MB gzip as glTF); the EVA instructor (5.1 MB) and drone
   (0.4 MB) and the Deadship scenario JSON serve only other starts. Godot supports loading extra packs at run time
   (`ProjectSettings.load_resource_pack`), which also keeps a script fix from invalidating the ship's bytes.
3. **Memory.** About 985 MB PSS for the walk tab is a risk on 3-4 GB phones (tab kills), independent of frame rate. Track it in
   GFX-1D as a first-class number.
4. **A light first view.** The site already has a three.js viewer; a browser-native "look first" view of the same GLB could show
   the ring within about 4 s on 4G while the Godot experience loads only when the visitor chooses to inhabit it. That is an
   integration choice for the program's visitor pieces, not an engine migration.

## 8. Recommendation and decision thresholds

**Path.** Godot Web stays the production engine (the #84 default). Browser-native three.js stays the engine of the viewer and the
Engineering pages and is the candidate for a lightweight first view. WebGPU is research only (GFX-8D). No migration.

**Thresholds** (to be checked on the reference entry phone and one stronger phone, HW, with the procedure of TODO W GFX-1D and this
study's `bench.mjs` views):

| Measure (HW, reference entry phone, ring A start) | Keep Godot as is | Godot-side work first (section 7) | Bring a browser-native visitor path to the owner |
| --- | --- | --- | --- |
| Interior frame time, scale at or above the 0.35 floor | p50 ≤ 33 ms, p95 ≤ 50 ms | p50 33-50 ms | p50 > 50 ms after section 7 work **and** the prototype, given the same lamps, characters and production layer, beats it by ≥ 25 % on the same device |
| Cold download before first control (gzip) | ≤ 25 MB (about 17 s on typical 4G, ESTIMATE) | 25-50 MB (today 47.0 MB) | > 25 MB still after the pack is split and the ship mesh compressed |
| Tab memory (PSS) | ≤ 600 MB | 600-1,000 MB (today about 985 MB, SW) | a tab kill or reload on a 4 GB phone after section 7 work |
| WebGPU | — | — | revisit only when Godot ships official WebGPU web export, or a three.js WebGPU path measures ≥ 30 % faster than its WebGL path on the same phone |

**Owner decisions for later pieces (none needed for this study):**

- D1: which phone is the reference entry device for the HW rows (TODO P05 / GFX-1D).
- D2: whether the program may split the Godot pack per experience and load the ship separately (a packaging change, not an engine
  change).
- D3: whether a three.js first view may precede the Godot start on Explore Interior (a visitor-flow change).

## 9. Limitations

- All frame times are SW (SwiftShader on CPU). They rank work, not devices; on a phone GPU both runtimes would be several times
  faster and their order could change. **PENDING (HW)** for every frame, time-to-control-over-network and memory-on-device number.
- Time to control was measured over local loopback; network times are an ESTIMATE from gzip bytes (`results/summary.json`
  `delivery_estimate_s`: slow 4G 4 Mbit/s, typical 4G 12, fast 40, broadband 100, round trips 150-20 ms).
- The prototype does far less than the walk (section 3). Its frame and memory numbers are a floor, not a like-for-like product.
- The desktop and exterior Godot frames were taken behind the first-visit controls dialog; the phone interior was taken on the
  ring, moving, after the touch welcome.
- Babylon.js was sized from its full UMD bundle only; Bevy and PlayCanvas were not built against the ship.

## 10. Follow-up: one ship session on the phone (WF-5, #89)

#89 made the walk and EVA Operations one ship session in the production Godot build (no engine or packaging change, so section 8
stands): `WfSession` (godot/scripts/session.gd) keeps one clock, names the visitor's place by its manifest component ID and loads the
ship scene once for both perspectives; the walk has a touch **Outside** button and EVA an **Inside** button. `session_bench.mjs`
follows one visitor on the emulated phone (844 x 390, DPR 3, touch, SwiftShader; **EMU + SW**, local uncompressed server): Overview,
the Interior card, Start, three round trips walk -> spacewalk -> walk, Exit, then a second Start in the same browser profile. Results
in `results/session/` (`session-touch`, `session-keys`: this build by taps and by F9/F8; `main-keys`: main 07838d0 by F9/F8, the
only way the earlier build changes perspective; its walk has no touch control for it).

| Run (phone, EMU + SW) | Cold wire | Engine ready | First control | Switch out / in, median of 3 (ready line) | Renderer PSS over 3 round trips | Repeat visit wire / control |
| --- | --- | --- | --- | --- | --- | --- |
| #85 interior phone (3 runs) | 82.4 MB (47.0 gzip) | 2.2 s | 4.0 s | not measured | 470 MB (one view) | not measured |
| main 07838d0, keys | 82.41 MB | 2.49 s | 5.04 s | 0.82 / 0.88 s | 511-546 MB | 0 MB / 5.6 s |
| session build, keys | 82.41 MB (47.05 gzip) | 2.33 s | 4.80 s | 0.71 / 0.56 s | 486-514 MB | 0 MB / 5.1 s |
| session build, taps | 82.41 MB | 2.92 s | 5.75 s | 3.29 / 3.04 s (tap, then the scene's 2 s touch cycle) | 539-572 MB | 0 MB / 3.9 s |

- **Cold start is unchanged** (the pack grows by 448 bytes): the session adds no download, and the other perspective costs nothing on
  the wire because both scenes are in the one pack. The repeat visit takes nothing from the network (cache) and reaches control in
  3.9-5.6 s; the difference to cold here is only parsing, because loopback hides the download. On a phone network the cold 47 MB
  gzip still dominates (section 8 thresholds; D2 remains the lever).
- **Switching is faster and quiet.** Reusing the ship scene cuts the key-driven switch by about a quarter (0.71/0.56 against
  0.82/0.88 s, SW). The engine's own switch time (request to the new scene ready) is 284-664 ms. The earlier build also logs an
  engine error (`set_input_as_handled` outside the tree) on every switch; the session defers the scene change, and its runs log none.
- **Memory stays in one band.** Over three round trips renderer PSS stays within about 30 MB per build and total PSS within
  1.05-1.13 GB (the Emscripten heap keeps its high-water mark, so nothing shrinks mid-session); Exit releases the engine (renderer
  114-435 MB two seconds later). Longer sessions and real phones are **PENDING (HW)**.
- **The shared state holds.** The session clock ran through every switch and continued after Exit and the repeat Start
  (`restored: true`); EVA named the walk's last part (`Ring_1_Circ_Light_3_16`, HABITAT, INTERIOR:RING_A) and the walk named EVA's.
  The place lookup over 5,668 parts costs 6-7 ms of CPU every 2 s (SW); spread it or index it if a phone shows the hitch.

## Run it

```bash
# a built site (CI recipe): python3 tools/workflow.py pipeline --quick --previews none --tests none; workflow.py web --pipeline-run <run> --out <site> --native --characters <dir>
python3 lab/studies/mobile-runtime/prep.py --site <site> --docked runs/<web run>/play/godot/generated --three <three-0.170.0/package> --out <bench>
ln -s <site> <bench>/ignition-wayfarer; (cd <bench> && python3 -m http.server 8765 --bind 127.0.0.1) &
NODE_PATH=<playwright node_modules> node lab/studies/mobile-runtime/bench.mjs --base http://127.0.0.1:8765 --entry ignition-wayfarer/play/<walk entry> \
    --runtime godot|proto --view interior|exterior --profile phone|desktop [--cpu 4] --seconds 20 --out <runs> --tag <name>-<n>
python3 lab/studies/mobile-runtime/summarize.py --runs <runs> --bench <bench>
# section 10: a built site served under <base>, one visitor session on the emulated phone
node lab/studies/mobile-runtime/session_bench.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ --out <dir> --tag <name> --switch touch|keys [--rounds 3]
```
