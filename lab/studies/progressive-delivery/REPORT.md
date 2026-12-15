# Progressive delivery of the Godot package (#116, C1 of program #114)

Study, ACTIVE. Lab work, not canon; no production packaging, script, export or site file changed. Evidence classes as in
docs/WEB_GRAPHICS.md section 9.1 and #85: **MEASURED** (bytes, file contents, check results), **EMU + SW** (Chromium phone emulation,
844 x 390 CSS px at DPR 3, touch, SwiftShader WebGL on 4 CPU cores, local loopback server: relative only), **ESTIMATE** (network time
from measured gzip bytes with the #85 link profiles). No phone, GPU or mobile network was available: every device number is
**PENDING (HW)**.

## 1. Answer

**Splitting the one Godot pack into a core pack and content-hashed packs works with the production scripts and identical content, and
it pays off where content changes at different rates: a code fix costs a returning visitor 1.5 MB gzip instead of 37.4 MB (-96 %).**
First-control bytes fall less than hoped, because the ship itself dominates and does not compress further inside Godot:

| Bytes before first control (gzip) | Production (one pack) | Split | Change | Typical 4G (ESTIMATE) |
| --- | --- | --- | --- | --- |
| Interior (walk) | 47.5 MB | 39.0 MB | -8.5 MB (-18 %) | 32.0 → 26.3 s |
| Exterior (EVA) | 47.5 MB | 43.8 MB | -3.8 MB (-8 %) | 32.0 → 29.4 s |
| Drone path (walk, then Outside) | 47.5 MB at start | 39.0 MB at start + 8.5 MB at the first Outside | same total, moved | 26.3 s, then +5.7 s at the first switch |
| Returning visitor after a code fix | 37.4 MB (the whole pack is renamed) | 1.5 MB (only the core is renamed) | -96 % | 25.2 → 1.3 s |

- **Same speed where nothing is downloaded.** On loopback (EMU + SW) the split reaches touch control in the same time as production
  (interior 4.62 against 4.78 s, exterior 4.79 against 4.78 s, interior repeat visits 3.95 against 4.09 s; exterior repeat 4.96 against 4.28 s; medians of 3), because the page
  downloads the start packs with the engine. Ship decode is unchanged (about 300 ms; the same file), mounting a pack takes 1-2 ms.
- **The first Outside pays for what the start saved.** Production switches walk to EVA in 2.85 s (engine switch 0.31 s); the split
  fetches the 8.7 MB suit-and-drone pack first: 4.15 s (engine switch 2.2 s, of which the fetch 1.9 s on loopback). On a phone network
  that wait is the 8.5 MB gzip (about 5.7 s on typical 4G, ESTIMATE) unless it is prefetched once the walk has control (section 6).
- **Memory does not improve.** Tab PSS at control stays at about 1.02-1.07 GB in both builds (EMU + SW). Pack files sit in the engine's
  in-memory file system exactly as the one pack does; the engine heap and renderer dominate. Memory needs other levers (#114 C3/C5).
- **Compressed geometry has no lossless headroom in Godot.** The importer already stores the ship scene zstd-compressed (`RSCC`); a
  second compression changes 24,394,664 to 24,394,365 bytes and gzip saves 3.5 % of the ship pack. The one large lever, dropping the
  importer's LOD chains (-4.7 MB raw, -5.2 MB gzip), changes the runtime representation and is not adopted here (section 5).

What it would take in production (not done here, #114 forbids it): the packaging change in `tools/web_play.py` and the shell, the
`WfPacks` loader, the switch hook in `session.gd`, and an owner decision on whether the start page may fetch a second perspective's
pack ahead of the visitor (#85 D2).

## 2. Pinned inputs

| | |
| --- | --- |
| Commit | main `9fc1ba8` (EC-H, #111) |
| Geometry | quick pipeline against `baseline_ech_low_tabs_111`: changed 0, added 0, removed 0 |
| Characters | `workflow.py play-characters` PASS (newcomer 5.3 MB, EVA instructor suit 16.7 MB, drone 1.6 MB as glTF) |
| Production play build | `workflow.py web --native` from that run: entry `walk-f0a92d540422`, pack 43,093,552 bytes, engine `engine-d85698ef7ee6` (wasm 39,514,754), all six native checks PASS |
| Split builds | `split.py` on the same imported workspace (`runs/<web run>/play/godot`): core `walk-*.pck` 6.12 MB, `ship-6e05d278be99.pck` 24.40 MB, `interior-8ed11a55b484.pck` 3.91 MB, `eva-7133fddbfeff.pck` 8.68 MB (`results/builds/`) |
| Godot | 4.7.2 stable, `web_nothreads_release` (single-threaded, no GDExtension) |
| Browser | Playwright Chromium headless shell, SwiftShader; `serve.py` serves both sites with `Cache-Control: max-age=600` as Pages does, uncompressed |

## 3. What was built

- **Pack boundaries** follow change rate and need: `core` (scripts, scenes, data JSON, the main pack the engine starts from),
  `ship` (the imported DOCKED scene), `interior` (the newcomer and its textures), `eva` (the suit and the drone). The core is exported
  by the production preset with the packs' resources excluded; each pack by a `resources` preset and then rewritten by `pck.py` to hold
  only its own imported files (Godot adds the autoload scripts and caches to every pack, which made a pack's bytes, and so its
  content-hash name, change with every code edit). With that, a code edit renames the core only: `results/builds/edited.json` has the
  same three pack names as `split.json`.
- **Loading.** The page (`web/packs.js`, injected into the exported shell by `split.py`) passes the start perspective's packs to
  `Engine.preloadFile`, so they download in parallel with the engine; a later perspective's pack is fetched by the page and copied in
  with `Engine.copyToFS`. The autoload `WfPacks` mounts each with `ProjectSettings.load_resource_pack` before the scene that needs it,
  registers the packs' resource UIDs (the core's UID cache lacks them), and the one patched line in the staged `session.gd` makes a
  perspective switch wait for its packs. Natively, `--packs-dir=<dir>` mounts all packs at start (used for the checks).
- **A first version fetched the packs in GDScript (`HTTPRequest`).** In the single-threaded web build it reads the body once per frame:
  under SwiftShader 24 MB took 19 s at the default chunk size and still 1.9-3.4 s with a 16 MB chunk, and the first Outside took 13.2 s
  (engine switch 11.6 s) while the walk rendered. Moving the transfer to the page removed that; the runs are kept in
  `results/runs-engine-fetch/` as the negative result.

## 4. Verification

| Check | Result | Class |
| --- | --- | --- |
| Content identity (`identity.py`, `results/identity.json`) | 185 of the production pack's 192 files byte-identical (43,050,919 of 43,077,200 bytes, every imported mesh, texture and data file); none missing; no large file in two packs. The 7 that differ: `project.binary` (boot scene, `WfPacks` autoload), `session.gdc` (the one switch line), the UID and class caches, and three exported scenes whose only difference is the export's random scene node id (4 bytes each) | MEASURED |
| Production native checks on the split packs (`native.py`, `results/native/split.json`) | walk, locomotion, worker, inspection, flight and EVA operations all PASS with 0 warnings or errors and 3 packs mounted; the inspection reports the same component (`Brow_Panel_Fixtures_02`) and clock as production | MEASURED |
| Control without packs (`results/native/control_no_packs.json`) | walk and locomotion FAIL (no ship, no character): the checks depend on the packs being mounted | MEASURED |
| No missing dependencies or repeat downloads in the browser | 18 path runs without errors or console errors; each pack mounted once per visit; repeat visits download 0 bytes; the code-fix revisit downloads 6.13 MB (the core and page), no pack | EMU + SW |
| Matched views (`results/stills/*_production_vs_split.webp`) | same start, same phone profile, cold visit: mean absolute pixel difference 0.16 (interior), 0.04 (exterior) of 255, under 0.2 % of pixels above 16; the drone view 1.48 (its release timing differs by a frame or two); IDs, place names and HUD identical | EMU + SW |
| IDs, scale, materials of the ship | the ship scene file is byte-identical in both builds, so export node names (WF_...), transforms and materials are the same by construction; the reimport variants are compared node by node by `godot/compare.gd` (section 5) | MEASURED |

## 5. Compressed geometry

| Ship scene variant | Imported file | Ship pack gzip | Node-by-node comparison with production (`compare.gd`: 5,769 nodes, 5,753 meshes) | Verdict |
| --- | --- | --- | --- | --- |
| Production import (already zstd, `RSCC`) | 24,394,664 B | 23.54 MB | identical | baseline |
| Re-saved with `ResourceSaver.FLAG_COMPRESS` | 24,394,365 B | 23.55 MB | identical | no gain: already compressed |
| `meshes/ensure_tangents=false` (the ship has no normal maps or textures) | 24,397,801 B | 23.55 MB | 20 meshes' positions moved up to 2.66 mm (the vertex format changes) | rejected: no gain, not identical |
| `meshes/generate_lods=false` | 19,739,759 B (-19 %) | 18.39 MB (-5.2 MB) | names, transforms, AABBs, vertex and index counts and materials equal; vertex order differs on 1,942 meshes; no LOD chains at run time | not adopted: a representation change whose frame-time cost needs HW evidence |

Meshopt or Draco would need a decoder the single-threaded web template cannot load (no GDExtension); #85 measured the same ship at
4.8 MB gzip with meshopt in three.js. Inside Godot the delivery lever is the split, not compression.

## 6. Timings and memory (EMU + SW, medians; `results/summary.json`)

| Path | Build | Engine ready | Touch control | Wire to control | PSS at control | Switch to Outside / engine switch | Drone under control |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Interior, cold (3) | production | 4.46 s | 4.78 s | 82.9 MB | 1,022 MB | | |
| | split | 4.31 s | 4.62 s | 74.4 MB | 1,029 MB | | |
| Interior, repeat (3) | production | 3.69 s | 4.09 s | 0 | 1,006 MB | | |
| | split | 3.56 s | 3.95 s | 0 | 1,017 MB | | |
| Exterior, cold (3) | production | 4.49 s | 4.78 s | 83.1 MB | 1,029 MB | | |
| | split | 4.21 s | 4.79 s | 79.1 MB | 1,072 MB | | |
| Exterior, repeat (3) | production | 3.87 s | 4.28 s | 0 | 1,075 MB | | |
| | split | 2.70 s | 4.96 s | 0 | 1,084 MB | | |
| Drone, cold (2) | production | 4.44 s | 4.75 s | 83.1 MB | 1,018 MB | 2.85 s / 0.31 s, 0 MB | 4.16 s; 1,107 MB |
| | split | 4.44 s | 4.75 s | 74.4 MB | 1,019 MB | 4.15 s / 2.21 s, +8.68 MB | 5.60 s; 1,149 MB |
| Drone, repeat (2) | production | 4.53 s | 4.91 s | 0 | 1,002 MB | 2.85 s / 0.31 s | 4.12 s; 1,050 MB |
| | split | 4.40 s | 4.78 s | 0 | 1,002 MB | 5.13 s / 2.38 s (from cache) | 5.65 s; 1,111 MB |
| Code fix, revisit (2) | split | 3.61 s | 4.02 s | 6.13 MB | 1,023 MB | | |

Loopback hides the network, which is where the split's bytes count; the ESTIMATE column of section 1 carries that. The split's switch
from cache (2.4 s) is the page copying 8.7 MB into the engine's file system under SwiftShader; prefetching the other perspective's pack
after the first control would hide both that and the network wait, at the cost of the bytes a walk-only visitor never needs: that is
the visitor-flow choice of #85 D2/D3 and left to the owner.

## 7. Limitations

- Every time and memory figure is EMU + SW on loopback; network times are ESTIMATE; HW is pending (#114 C3, GFX-1D).
- gzip -6 stands for the transfer compression; whether GitHub Pages compresses `.pck` and `.wasm` was not observable from this
  container. With no transfer compression the raw bytes apply (interior 82.9 → 74.2 MB, code fix 43.1 → 6.1 MB).
- Packs are held in memory like the one pack; nothing is evicted when a perspective closes.
- The lab index (`lab/README.md`) is not edited: program #114 keeps first-wave pieces off shared indexes, so this entry is not yet
  published on the Engineering pages.

## Run it

```bash
# the site and its imported play workspace (CI recipe)
python3 tools/workflow.py pipeline --quick --previews none --tests none
python3 tools/workflow.py play-characters --out <chars>
python3 tools/workflow.py web --pipeline-run <run> --out <site> --native --characters <chars>
# split builds (seconds each)
python3 lab/studies/progressive-delivery/split.py --project runs/<web run>/play/godot --site <site> --out <split>
python3 lab/studies/progressive-delivery/split.py ... --out <edited> --edit-script
python3 lab/studies/progressive-delivery/split.py ... --out <nolods> --ship-import meshes/generate_lods=false
# checks
python3 lab/studies/progressive-delivery/identity.py <site>/play/walk-*.pck <split>
python3 lab/studies/progressive-delivery/native.py <split> [--packs-dir <empty dir>]
# browser paths (Pages-like cache on loopback)
python3 lab/studies/progressive-delivery/serve.py <site> --port 8765 &
python3 lab/studies/progressive-delivery/serve.py <split>/site --port 8766 &
node lab/studies/progressive-delivery/path_bench.mjs --base http://127.0.0.1:8766/ignition-wayfarer/ --path interior|exterior|drone --out <runs> --tag split-interior-1
# a code fix between the visits: serve a symlink, swap it with --between 'ln -sfn <edited>/site <live>'
python3 lab/studies/progressive-delivery/summarize.py --bench <runs> --production-play <site>/play --split <split> --variants <nolods> <tangents> --out lab/studies/progressive-delivery/results
```
