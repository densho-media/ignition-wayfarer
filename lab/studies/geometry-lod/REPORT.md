# Geometry compression and LOD tradeoffs (#126, program #114)

Study, ACTIVE. Lab work, not canon; no production model, importer, quality setting, export or site file changed. Evidence classes as
in docs/WEB_GRAPHICS.md section 9.1: **MEASURED** (bytes, file contents, identity checks, primitive and draw-call counts, image
differences: renderer-independent or reproducible), **SW** (frame times and decode under llvmpipe natively and SwiftShader in Chromium
on the container's 4 CPU cores: relative only, never device performance), **ESTIMATE** (network time from measured gzip bytes at #116's
typical 4G rate, 47.5 MB in 32.0 s). No phone, GPU or mobile network was available: every device number is **PENDING (HW)**.

## 1. Answer

**Keep the LOD chains (the current import). They cost 5.15 MB gzip (about 3.5 s on typical 4G, ESTIMATE) and buy 46-49 % fewer
primitives in the far exterior and habitat views, at every resolution tested, with no visible transition and identical IDs, normals
and positions. Removing them (#120 D3) is a download win paid for in the views where the ship is seen whole; it waits for the hardware
gates of section 6. The selective chain is dominated and is not recommended. The compressed alternative, meshopt, is the right format
for a three.js first view (4.81 MB gzip, a quarter of Godot's ship), not for Godot, whose web template cannot decode it.**

| Ship geometry (DOCKED, 5,753 mesh nodes, 1.86 M triangles at LOD0) | Bytes, raw | Bytes, gzip | vs current | Typical 4G (ESTIMATE) |
| --- | --- | --- | --- | --- |
| current: Godot import with LOD chains (production) | 24.39 MB | 23.54 MB | | 15.9 s |
| selective: chains only on EXTERIOR meshes of 256+ triangles (537 of 3,788 meshes) | 23.06 MB | 22.11 MB | -1.43 MB | 14.9 s |
| nolod: no chains | 19.74 MB | 18.39 MB | -5.15 MB | 12.4 s |
| meshopt GLB (three.js only; EXT_meshopt_compression, quantized) | 15.52 MB | 4.81 MB | -18.73 MB | 3.3 s |
| plain GLB (the exporter's output, for reference) | 72.63 MB | 16.60 MB | | |

Primitives drawn (MEASURED, Godot 4.7.2 Compatibility, the same counts natively and in Chromium at 1280 x 800):

| View | current | selective | nolod | current at 2532 x 1170 (phone landscape, DPR 3) | nolod at 2532 x 1170 |
| --- | --- | --- | --- | --- | --- |
| exterior near (68 m) | 0.64 M | 0.74 M | 0.93 M | 0.90 M | 1.27 M |
| exterior far (420 m) | 0.94 M | 1.29 M | 1.84 M | 0.98 M | 1.84 M |
| habitat near (about 65 m) | 0.82 M | 1.08 M | 1.30 M | 1.03 M | 1.57 M |
| habitat far (about 250 m) | 0.99 M | 1.33 M | 1.84 M | 1.07 M | 1.84 M |
| interior near (ring A deck) | 0.23 M | 0.27 M | 0.28 M | 0.26 M | 0.32 M |
| interior far (trunk, 40 m) | 0.60 M | 0.68 M | 0.86 M | 0.64 M | 0.86 M |

## 2. Pinned inputs

| | |
| --- | --- |
| Commit | main `0e4d3e6`; `pipeline --quick --previews none --tests none`: geometry diff 0 against the current baseline |
| Ship | `export/godot.py --preset DOCKED` of that commit, as `tools/web_play.py` runs it: `wayfarer_docked.glb` 72,633,508 B |
| Godot | 4.7.2 stable editor and `web_nothreads_release`; the production project's renderer, MSAA and importer defaults; imports byte-identical to #116 (current 24,394,664 B, nolod 19,739,759 B) |
| Compressed alternative | gltf-transform 4.2.1 `meshopt` (the #115 recipe), three.js 0.170.0 with its MeshoptDecoder |
| Native renderer | llvmpipe (LLVM 20.1.2) under Xvfb, 1280 x 800; stills, dolly and phone-size primitives |
| Browser | Playwright Chromium, SwiftShader, 1280 x 800 at DPR 1, local loopback server; 3 cold runs per page, medians |

## 3. Method

`stage.py` builds one Godot project per variant from the same GLB; only the ship's import options differ (section 1). `bench.gd`
loads the ship (timed), sets up one sun, ambient light and, inside, a camera lamp, then holds six fixed views (`views.json`), warming
up and recording wall-clock frame times, draw calls, objects and primitives; then a dolly along the far exterior bearing from 60 m to
1,500 m in 24 steps. `survey.gd` lists each mesh's LOD levels and bytes; `compare.gd` compares two imports node by node. The three.js
page (`three/`) loads the plain or the meshopt GLB and holds the same views with the same camera. `analyze.py` writes
`results/summary.json` and the matched-view sheets. The reference for every image measure is nolod (every mesh at full detail).

## 4. Results

### 4.1 Frame time (SW, relative only; Chromium SwiftShader, medians of 3 runs' per-view medians, ms; p95 in brackets)

| View | current | selective | nolod | nolod vs current |
| --- | --- | --- | --- | --- |
| exterior near | 502 (535) | 528 (540) | 563 (581) | +12 % |
| exterior far | 356 (422) | 399 (422) | 515 (536) | +45 % |
| habitat near | 593 (631) | 652 (760) | 695 (732) | +17 % |
| habitat far | 426 (478) | 476 (499) | 577 (642) | +35 % |
| interior near | 284 (316) | 301 (324) | 296 (316) | +4 % |
| interior far | 626 (670) | 634 (658) | 674 (703) | +8 % |

Native llvmpipe (one run, 40 frames per view) agrees in the far views (exterior far 540 / 616 / 763 ms, habitat far 494 / 643 / 665 ms)
and is noisier near (exterior near 718 / 640 / 608 ms): there the cost under software rendering is the draw calls (3,038 in every
variant) and fill, not the triangles. Which term dominates on a phone GPU is exactly what SW cannot say: **PENDING (HW)**.

### 4.2 Decode and memory (SW)

| | current | selective | nolod |
| --- | --- | --- | --- |
| Ship load in the browser (parse + instantiate), median | 369 ms | 356 ms | 338 ms |
| Godot GPU buffer memory (RENDER_BUFFER_MEM_USED) | 52.7 MB | 51.2 MB | 47.1 MB |
| Chromium PSS after the views (all processes), median | 789 MB | 776 MB | 757 MB |
| LOD index data in memory (survey) | 7.02 MB | 5.05 MB | 0 |

Removing the chains saves about 30 ms of decode and 5.6 MB of GPU buffers; the PSS difference (32 MB) is within run-to-run spread
(734-766 MB for nolod, 755-789 MB for current). Memory is not the lever (#116, #120 found the same). The bench scene holds only the ship, so these are not the
walk's 1.0 GB.

### 4.3 Identity, normals, silhouettes, transitions (MEASURED)

| Check | selective vs current | nolod vs current | meshopt geometry vs nolod |
| --- | --- | --- | --- |
| Export IDs (node names), surfaces, LOD0 vertex and index counts, materials (5,753 nodes) | equal | equal | equal |
| Global transforms, mesh AABBs | equal | equal | transforms differ (quantization moves offset and scale into 5,681 nodes); world AABBs within 10.4 mm |
| Positions (3,052,479 vertices) | all matched at 0.1 mm | all matched at 0.1 mm | 1.57 M moved by more than 1 mm, at most 14.1 mm |
| Normals | identical | identical | 0.48 % differ by more than 1 degree (an upper bound: matching moved vertices across hard edges inflates it) |
| Vertex order | 1,406 meshes reordered | 1,942 meshes reordered | all reordered |

Picking: the walk and EVA name a part by its export ID and its AABB (`WfSession.part_at`); both are unchanged by any LOD variant, so
picking is identical. Under meshopt a part's box moves by up to 10 mm, below any picking tolerance the inspection uses.

Silhouettes and shading against full detail (mean absolute difference in 0-255 steps / share of pixels off by more than 16 / share of
pixels whose coverage changes):

| View | current (LODs at 1 px) | selective | meshopt geometry | current at 4 px threshold | current at 16 px |
| --- | --- | --- | --- | --- | --- |
| exterior near | 0.34 / 0.27 % / 0.008 % | 0.33 / 0.25 % / 0.007 % | 0.31 / 0.82 % / 0.006 % | 0.46 / 0.52 % / 0.04 % | 0.68 / 0.84 % / 0.09 % |
| exterior far | 0.09 / 0.18 % / 0.008 % | 0.08 / 0.15 % / 0.007 % | 0.05 / 0.12 % / 0.001 % | 0.14 / 0.31 % / 0.02 % | 0.30 / 0.57 % / 0.06 % |
| habitat near | 0.07 / 0.11 % / 0 | 0.06 / 0.10 % / 0 | 0.23 / 0.35 % / 0.003 % | 1.47 / 1.01 % / 0.003 % | 1.78 / 1.47 % / 0.05 % |
| habitat far | 0.19 / 0.24 % / 0.007 % | 0.18 / 0.21 % / 0.004 % | 0.07 / 0.16 % / 0.001 % | 0.31 / 0.53 % / 0.03 % | 0.56 / 0.96 % / 0.09 % |
| interior near | 0.00 / 0 / 0 | 0 | 0.14 / 0.07 % / 0 | 0.00 / 0 / 0 | 0.00 / 0 / 0 |
| interior far | 0.07 / 0.16 % / 0 | 0 | 0.61 / 0.74 % / 0 | 0.37 / 0.74 % / 0 | 1.75 / 2.98 % / 0 |

The three.js page shows the same for meshopt against the plain GLB in its own renderer (largest: interior far 0.40 / 0.57 %, coverage
change at most 0.01 %). Sheets in `results/stills/<view>.webp`: full detail, current, selective, meshopt geometry, |current - full| x 8.

Transitions: along the dolly the current chain switches without a visible pop. The step-to-step change beyond what full detail changes
between the same two poses is at most 0.003 of 255 (selective 0.002); the largest difference to full detail at any step is 0.64 of 255
at 193 m, and the coverage change at most 0.015 % of pixels. At 4 px the largest difference is 0.79, at 16 px 1.19. The dolly cuts
primitives most between 150 and 500 m (0.89-1.00 M against 1.50-1.84 M); at 1,500 m 0.78 M remain, because 3,792 small meshes have no
chain at all and every mesh is still one draw call (5,701 at the far views in every variant).

### 4.4 The LOD threshold as the runtime knob (for #124)

The chains also give #124 a free adaptive-quality control: `Viewport.mesh_lod_threshold`. Primitives (MEASURED) and native SW frame
time at the far exterior view: 1 px 0.94 M (540 ms), 4 px 0.74 M (369 ms), 16 px 0.67 M (336 ms); habitat far 0.99 / 0.82 / 0.69 M.
4 px keeps every view within 1.5 of 255 of full detail (the largest is habitat near, the radiator panel edges); 16 px costs up to 3 % of
pixels in the trunk. The floor of about 0.65 M is the meshes without chains: past 4 px the next lever is draw calls (GFX-4/5), not LODs.

### 4.5 The compressed alternative in three.js (SW, medians of 3)

| | plain GLB | meshopt GLB |
| --- | --- | --- |
| Bytes on the wire (uncompressed loopback) | 73.5 MB | 16.4 MB (4.81 MB with gzip) |
| Fetch + decode + shader compile | 230 + 261 + 66 ms | 117 + 237 + 65 ms |
| Chromium PSS after the views | 750 MB | 599 MB (renderer process 356 → 203 MB) |
| Frame time, exterior far / habitat far / interior far | 235 / 285 / 401 ms | 228 / 272 / 400 ms |
| Primitives, exterior far (no LODs in this page) | 1.87 M | 1.87 M |

Decoding meshopt costs no more than parsing the plain file; the frame cost is the same geometry. The three.js page draws 1.87 M
triangles at the far views where Godot with its chains draws 0.94 M: a three.js first view (#128, #85 D3) would want its own far
representation (meshopt's simplifier or `gltfpack -si`), which this study does not build. The two renderers' frame times are not
compared here (different lighting and pipelines; #115 did that on matched content).

## 5. Recommendation for #124

1. **Keep the current import (LOD chains at Godot's defaults).** It is the production state; nothing changes.
2. **Use `mesh_lod_threshold` as #124's geometry quality step**: 1 px on High, 4 px on Medium and Low. Measured here: -21 % far
   primitives, at most 1.5 of 255 against full detail in any view and 0.79 along the dolly; it costs no bytes. Change it only through #124's
   profile mechanism, with its stability rules.
3. **Do not adopt nolod yet** (#120 D3, -5.15 MB gzip): it adds 35-45 % frame time in the far exterior and habitat views under SW and
   doubles their primitives at phone resolution. Adopt only if the gates below pass.
4. **Drop the selective rule.** It saves 28 % of nolod's bytes and keeps about 60 % of the chains' far-view primitive saving; neither end is worth a
   per-mesh import rule to maintain.
5. **Meshopt belongs to the three.js first view (#128).** No Godot change: the importer already stores compressed vertex attributes
   (5,733 of 5,753 meshes) inside a zstd scene, and the web template cannot load meshopt or Draco.

## 6. Hardware gates (all PENDING (HW); #118's PROCEDURE.md and reference phone)

| Gate | Measure on the reference phone (native DPR, landscape) and a desktop GPU | Adopt nolod only if |
| --- | --- | --- |
| H-LOD-1 | frame p50 and p95 at the six views of `views.json`, current and nolod | every far view keeps p95 within the 30 fps budget (33.3 ms) on the phone and 60 fps (16.7 ms) on desktop, and nolod adds less than 10 % to p50 |
| H-LOD-2 | the dolly (60-1,500 m) recorded on screen with current | no visible pop at native DPR (confirms 4.3 on a real GPU) |
| H-LOD-3 | GPU memory and tab memory after the views, current and nolod | a measured saving, or none: memory does not decide alone |
| H-LOD-4 | bytes and time to first control on a real 4G link | the 5.15 MB saving is about 3.5 s, as estimated, and the program's first-control target needs it |
| H-LOD-5 | `mesh_lod_threshold` 4 px on the phone | frame time falls at the far views and a person sees no difference at arm's length |
| H-MO-1 (for #128) | meshopt decode on the phone | decode under 1 s on the phone, against 237 ms here under SW |

## 7. Limitations

- Every frame time is SW on 4 CPU cores. Software rasterizers charge triangles and fill differently from a phone GPU; the direction
  (fewer primitives, fewer ms) is plausible, the size is not transferable.
- The bench scene holds only the ship, a sun, ambient light and one lamp: the walk's lamps, character, HUD and physics are absent.
  Frame times are for this scene only; the walk itself was profiled by #115 and #118.
- Godot's LOD selection depends on the viewport's pixel size; 1280 x 800 and 2532 x 1170 were measured, portrait was not.
- The meshopt normal comparison is an upper bound (vertex matching after quantization); the stills carry the visible effect.
- The lab index (`lab/README.md`), TODO W and docs/WEB_GRAPHICS.md are not edited: program #114 keeps first-wave pieces off shared
  indexes, so this entry is not yet on the Engineering pages.

## Run it

```bash
python3 tools/workflow.py pipeline --quick --previews none --tests none
# the DOCKED export as tools/web_play.py runs it, into <docked>
blender --background --factory-startup --python src/wayfarer/export/godot.py -- --root . --preset DOCKED --out <docked> --identity <identity.json>
python3 lab/studies/geometry-lod/stage.py --docked <docked> --out <v> --three <three-0.170.0 npm package>
# identity (run from a variant project; compare.gd is staged into each)
godot-4 --headless --path <v>/current/project --script res://compare.gd -- res://generated/wayfarer_docked.glb <v>/nolod/project/.godot/imported/wayfarer_docked.glb-*.scn <v>/compare-current-nolod.json
# native views, dolly and stills; phone size; threshold
xvfb-run -a -s "-screen 0 1280x800x24" godot-4 --path <v>/<variant>/project --rendering-driver opengl3 -- --stills=<v>/<variant>/stills --frames=40 --warm=10
#   (keep the WF_BENCH line as <v>/<variant>/native.json; --size=2532x1170 for native-phone.json; --lod-threshold=4 for native-threshold-4.json)
# browser runs: serve <v> on loopback, then per page (3 runs each)
node lab/studies/geometry-lod/bench.mjs --url http://127.0.0.1:8770/current/web/index.html --args '--frames=20 --warm=5 --no-dolly' --out <web>/godot-current-1.json
node lab/studies/geometry-lod/bench.mjs --url 'http://127.0.0.1:8770/three/index.html?glb=docked-meshopt.glb&frames=20&warm=5' --out <web>/three-meshopt-1.json --stills <three-stills>/meshopt
python3 lab/studies/geometry-lod/analyze.py --staged <v> --web <web> --three-stills <three-stills> --out lab/studies/geometry-lod/results
```
