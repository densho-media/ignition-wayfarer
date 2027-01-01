# Web Graphics Engineering (GFX)

The technical standard for how G.U. WAYFARER 001 looks and performs in the browser. It applies to every change that affects what a
visitor sees or how fast it draws: Blender visual detail and export, Godot scenes and rendering, the three.js viewer, materials,
lighting, textures and shaders, browser delivery and loading, graphics performance, and the CI and runtime checks around them.

- **Authority.** This file is the technical authority. `TODO.md` section **W** is the only execution tracker (task IDs `GFX-…`);
  completed tasks leave it and their result lands here (§2, §12) and in `references/evidence/`. AGENTS.md "Web Graphics Engineering"
  holds the binding principles in short form; `.claude/rules/web-graphics.md` is the Claude Code checklist.
- **Related.** Materials and their physics: [MATERIALS.md](MATERIALS.md) (PMDS). Site colours and UI: [WEB_IDENTITY.md](WEB_IDENTITY.md).
  Site structure, budgets, CI and the WEB-002 measurements: [wayfarer-web-experience-plan.md](wayfarer-web-experience-plan.md) and
  [web/README.md](../web/README.md). Phone rendering and touch: [wayfarer-mobile-controls-plan.md](wayfarer-mobile-controls-plan.md).
  Runtime package, mesh sharing, benchmark protocol: [IMPLEMENTATION.md](IMPLEMENTATION.md) "Godot runtime" and "Runtime benchmark
  protocol". Exterior art direction: [PHASE4_PLAN.md](PHASE4_PLAN.md).
- **Status of this document (2026-11-15, Phase 0, owner-approved).** Sections 2, 3 and 12 describe what is built and what was measured. Everything in
  sections 7, 8 and 13 is a plan until its TODO task is done and its evidence is recorded. No real-hardware frame time exists yet.

## 1. Principles

These restate AGENTS.md "Web Graphics Engineering" with their technical consequences.

| | Principle | Consequence here |
| --- | --- | --- |
| A | Visual fidelity and performance are equally important | Every graphical change states what it adds to the image and what it costs (frame time, memory, download, complexity) against the experience's budget (§9.4). Neither side wins by default. A change does not have to raise FPS to succeed: a meaningful visual improvement may justify extra rendering cost when it is reviewed, documented and stays within the budget. |
| B | Engineering geometry remains authoritative | Drive → parameters → shared formulas → Blender → exported representations → Godot / three.js. Rendering representations are generated from the engineering geometry and never feed back. Dimensions, clearances, routes, colliders, mechanisms, component IDs and metadata never change for a rendering budget. |
| C | Optimize perceived visual quality | Materials, light, shadow, contrast, emission, composition and material hierarchy usually buy more realism per millisecond than polygons. A technique is used only where it works in the browser renderer (§3). |
| D | Browser constraints are first-class | GitHub Pages, static files, no custom headers, Godot Compatibility on WebGL 2, single-threaded web export, three.js 0.170.0. A renderer or engine change needs an explicit, evidence-backed owner decision. |
| E | Optimize by context | Engineering viewer, interior walk and exterior EVA share one ship but have their own runtime assets, profiles and budgets (§4). |
| F | Measure before and after | Comparable scene, camera, resolution and hardware. Real-hardware, emulated and software-rendered numbers are labelled and never mixed (§9). Software-rendering benchmarks give reproducibility and relative comparisons, never real-GPU performance. A visual review accompanies every performance claim. |
| G | Incremental, reversible improvements | One controlled change per task, a working baseline kept, no new frameworks, custom renderers or CI services without need. A failed experiment keeps its findings and leaves production. |

## 2. Architecture as built

```
Drive workbooks → data/wayfarer_3d.toml → shared formulas (src/wayfarer/*.py) → Blender generators → saved assets (assets/*.blend)
   → export/godot.py (one exporter, RT-005 mesh sharing, manifests with IDs, zones, layers, look, lights)
        ├─ COAST GLB + Draco  → web/viewer (three.js 0.170.0)                     Explore Ship, Engineering compare/ and build/ pages
        │    └─ re-encoded with meshopt (tools/explore_preview.py) → web/explore    Ship, the light 3D page
        └─ DOCKED GLB + rig   → Godot 4.7.2 import → web export (single-threaded)   Explore Interior (walk), Explore Exterior (EVA Ops)
```

| | Explore Ship (engineering viewer) | Explore Interior (walk, EXC-001) | Explore Exterior (EVA Operations) |
| --- | --- | --- | --- |
| Code | `web/viewer/viewer.js`, `batch.js`, `depth.js`, `cards.js`, `appearance.js`, `inspect.js`, `shield.js` | `godot/scenes/excursion.tscn`, `scripts/excursion/` | `godot/scenes/eva_ops.tscn`, `scripts/eva/` |
| Asset | `model/wayfarer-<hash>.glb`, Draco, COAST | core `walk-<hash>.pck` (scripts, scenes, data) and the resource packs `ship-<key>.pck` (DOCKED scene) and `interior-<key>.pck` (the walk's character), downloaded with the engine (#122); `engineer-<key>.pck` (the mobile engineer, 1.1 MB, 6,688 triangles) is fetched after the walk has opened, and the walk goes on without it when it doesn't arrive; in view it adds about 35 draw calls (#200, `references/evidence/gfx_engineer_200.json`); `crew-<key>.pck` (the second crew figure, 1.1 MB) follows it for the crew's rounds (#244) | the same core and ship pack and `eva-<key>.pck` (suit and drone); a switch from the other experience downloads only its missing pack |
| Renderer | WebGL 2, `antialias`, `logarithmicDepthBuffer` close up and an ordinary depth range fitted around the ship from about 55 m (`depth.js`, §7), `stencil`; pixel ratio `min(devicePixelRatio, 2)`; the hero look (section 5); no shadows; render on demand (`RENDER_BUDGET`, §7) | `gl_compatibility`, MSAA 3D ×4 (the project's value 2 is Godot's name for four samples); AgX tonemap; colour ambient 0.14; one OmniLight per manifest emitter, the 8 nearest within 14 m on (checked every 0.25 s; Compatibility lights 8 per mesh, #148); a dim inspection key light on the exterior and shell meshes only (their own visual layer); screen-space ambient occlusion on the top Graphics rung | same project settings; colour ambient 0.6; a key and a fill DirectionalLight; no shadows set |
| Materials | the exported glTF PBR factors (no image textures in the ship exports); presentation overrides: ghost, hologram, engine holo, outlines (stencil-limited layers); the exhaust as a volume lit along the view ray (`plume.js`, 4 closed hulls, 32 steps per covered pixel, 18 on touch devices, additive, drawn only while an engine runs); clipping planes on the ring skins in the cut-away | the exported factors, the Phase 4 runtime grammar (`look.exterior.grammar`), the fractal-shield shader | same |
| Existing optimizations | Draco; content-named files; click-to-load isolation; context release on `pagehide`; render on demand (a still page draws one frame per 2 s, a hovering pointer wakes nothing); parts of one look drawn in one submission, each still culled, hidden and picked alone (`batch.js`, #193); one ghost layer and ≤ 2 hologram layers per pixel by stencil; engine edges made once per geometry and disposed; always-on `stats` and `?diag` | RT-005 shared meshes (2,740 meshes for 3,989 nodes, Phase 4 S11); production-layer visibility ranges (28 m interior, per-tier exterior, `production_layer.gd`); nearest-8 lamp culling; Graphics quality High/Medium/Low/Auto (#124, `wf_quality.gd`, `quality_ladder.gd`): Auto by default on every device; ambient occlusion on the top rung only (#148); rungs of 3-D render scale (1.25 down to 0.75 rendered px per CSS px, never under 0.35) and mesh LOD threshold (1 → 4 px), moved by 10 s frame-time p95 windows; S3TC/BPTC desktop texture compression in the web export | same pack and graphics quality |

Delivery (WEB-002): GitHub Pages from Actions, every file content-named, gzip by Pages, `Cache-Control: max-age=600`, no custom
headers. Budgets in `tools/web_export.py` (raw bytes): start page 76 kB (`index.html`, `site.css`, `wos.js`; docs/WOS.md), viewer 12 MB, play 90 MB, engine inspection 600 kB. CI
(`web-explorer.yml`) builds every branch, checks it in headless Chrome under SwiftShader (begin-frame control for the equivalence run)
and deploys only `main`.

Ship, the light 3D page (`web/explore/explore.js`, #133 from the #128 study): the viewer's own COAST GLB re-encoded at build time by the
pinned gltf-transform 4.2.1 `meshopt` (positions on a grid of 0.5 mm or, on meshes longer than 8 m, 16,383 steps; node places in the fewest digits of the same single-precision number; reorder, quantize, `EXT_meshopt_compression`; `tools/meshopt/`, installed by `npm ci` from its
lockfile) into a file with the same nodes, meshes, materials and triangles (the build compares them, and stops when a surface's box lies more than 20 mm from the source's), decoded by three.js's 6 kB meshopt
module (no wasm fetch). Same lights, tone mapping, field of view, framing and `#cam=` bookmarks as the viewer; drive effect nodes hidden as
with the drive off; the shared 3D controls of every page (`web/viewer/view-controls.js`, docs/WOS.md); render on
demand (1.5 s after a change, nothing while still); the viewer's thumbnail underneath until the first frame and as the no-WebGL fallback.
After load the opaque meshes are merged in the browser per tappable part, material and 40 m ship-axis cell (`web/explore/batch.js`, #146,
#161): 606 draw calls (578 before the part split, +4.8 %, SW) instead of 5,731 at the whole-ship view, the same triangles, each batch keeping its placements' node names and triangle ranges; the merged
arrays are freed after upload (JS heap 81 → 33 MB), GPU buffers grow 34 → 65 MB (one copy per placement, Float32 positions). The viewer's
`shield.js` and GLSL draw the Brow ram-face pattern; a portrait canvas opens at the steeper bow quarter that needs the least distance.
Parts (#161): the twenty M5 subsystems are the tappable parts (`explore/parts-<hash>.json`, `tools/explore_parts.py`: node runs of the
GLB and the side sheet's SVG drawings, 21 kB gzip); a tap renders the scene once at one pixel with a flat colour per part into a 1 × 1 target (the merged geometry keeps no
CPU copy to raycast), and the selected part is drawn a second time through a translucent cyan, depth-tested overlay of its own batches
(extra draw calls only while a part is selected). The camera frames the part above the sheet with a view offset, flies 0.45 s or cuts
under reduced motion. The build fails above 5 MB of gzip on the wire for the page, the shell, the three.js modules, the picture, the
shield pattern, the parts file and the GLB (4.98 MB on 2026-12-20 with the parts, 0.33 % headroom); SW and EMU numbers in `references/evidence/gfx_explore_first_look.json` and
`gfx_explore_draw_calls_146.json`, HW PENDING.

Engineering · Ignition: what breaks (`web/engineering/ignition.js`, the ignition-failures study): the four engines as one `InstancedMesh`
of the 264 inspection parts (no ship GLB), per-part temperature, melt, vapour and fragment motion in two float `DataTexture`s read in the
vertex and fragment shaders (black-body emission, dithered vapour, no transparency sorting), additive plume cones, one particle cloud and
shock shells; both halves of the split view with one camera through scissor viewports; render on demand while paused; pixel ratio 1.5 on
touch, 2 on desktop, with a 0.25-step adaptive drop after a slow second. 5–9 draw calls and about 107 k triangles per half; SW frame times
in `references/evidence/gfx_ignition.json`, HW PENDING.

Simulations · Fusion Ignition (`web/engineering/fusion-ignition.js`, the fusion-ignition study, on the research branch): the
engine inspection parts as one `InstancedMesh` per category, the cluster's field lines in one `LineSegments` and the particle paths in
two, ordered by their fraction along the line so one draw range reveals them together, path heads in one `InstancedMesh`; the nuclear and
plasma scales as 2-D scenes (graphs on request) that work before three.js loads; Thrust and Losses disclose one mechanism at a time. 41-54 draw calls and about 210 k triangles on the 3D stages (527-760
before the merge); SW numbers in `references/evidence/gfx_fusion_ignition.json`, HW PENDING.

Engineering · Dust: what hits at speed (`web/engineering/dust.js`, the dust-impacts study): fully procedural, no model download.
One grain: section-cut bumper and skin plates whose shader (`onBeforeCompile`) draws the hit spot, heat, scorch, cracks and a
discarded hole; the debris cloud is an additive point cloud computed from the timeline uniform, so scrubbing runs both ways; sprite
flashes and a shock shell; the two speeds side by side through scissor viewports. The trip: the ship from lathe, cylinder and box
primitives, dust streaks as shader-driven `LineSegments`, one CPU-written spark pool. Same render-on-demand and pixel-ratio policy as
the ignition page. 10 draw calls for the split view, 24–30 for the trip; SW and EMU frame times in
`references/evidence/gfx_dust.json`, HW PENDING.

Spacewalk and helm light (issues 48 to 51, 2026-12-24): `build/common.py` `shade_round_surfaces` gives every surface whose neighbouring faces
turn less than 40° smooth normals (no vertex moves), so hull and tanks read round and the raw DOCKED GLB shrinks from 72.6 to 49.4 MB because
shared normals share vertices. The exterior's sun casts one orthogonal shadow map to 45 m from the camera, so the astronaut has a shadow on the
hull; the ship is drawn once more into it (cost on hardware PENDING). The 78 tank names are one mesh and one draw call. Earth and Mars add 0.73 MB of JPEG.

Diagnostics that exist: the viewer's `stats` / `renderer.info` and `?diag` overlay (frame time mean and p95 over 120 frames, draw calls,
triangles, geometries, textures, programs, JS heap, transfer); `web_check.py` metrics in `release.json` (`tests.metrics`: ready times,
transfer, requests, renderer memory); `godot/scripts/profile_views.gd` (native Godot: frame time, draw calls, primitives, objects, video
memory; walk only); the touch provider's `fps`. **Missing:** an in-page frame-time readout for the Godot web build, and any EVA view in
`profile_views.gd`.

## 3. Renderer capabilities and limits

### 3.1 Godot 4.7.2 Compatibility (OpenGL ES 3 / WebGL 2)

From the Godot 4.7 renderer comparison (`godot-docs` branch 4.7, `tutorials/rendering/renderers.rst`, read 2026-11-15). "Doc" means the
documentation says so; each row still needs a check in our actual web export before a task relies on it.

| Feature | Compatibility | Use for Wayfarer |
| --- | --- | --- |
| Lighting | forward single-pass; **8 omni and 8 spot lights per mesh** (adjustable); lights with shadows are multi-pass | the walk turns on up to 16 lamps: on a mesh near more than 8 the extra ones do not light it. Budget lights per mesh, not per scene (GFX-5B). |
| Shadows | supported; no PCSS, no contact shadows, no projector textures | few, deliberate shadow casters; every shadowed light is another pass |
| LightmapGI | **rendering baked lightmaps supported; baking needs a RenderingDevice (Vulkan/D3D12/Metal) machine** | the strongest realism tool for static interiors; bake on a GPU workstation (or a cloud lavapipe run, to be tested), ship the lightmaps in the pack |
| ReflectionProbe | supported, **2 per mesh** | interior metal and glass; probe placement per compartment |
| VoxelGI, SDFGI, SSIL, SSR, volumetric fog, DOF, TAA, FSR2, FXAA, SMAA | **not supported** | never assume them from native Forward+ or Blender |
| SSAO | supported (doc); cost on WebGL unmeasured | candidate for ambient contrast; measure first |
| Glow, tonemapping, adjustments, depth/height fog, fullscreen-quad post | supported | glow for real emitters only; AgX stays the tonemapper unless a review changes it |
| MSAA 3D | supported, no alpha-to-coverage; SSAA supported | today MSAA ×4 (`msaa_3d=2`) |
| 3-D resolution scaling | bilinear only (FSR modes need RenderingDevice) | what the touch scale already uses |
| Colour buffer | **RGBA8, low dynamic range**; no debanding, no HDR output | bright emitters and glow clip; gradients can band; exposure must be set for LDR |
| Depth buffer | **24-bit, no reverse Z** | camera near/far ranges matter: a 300 m ship seen from 1 m and from 1 km needs bounded clip distances per view |
| Decals | 8 per surface, 64 per view | restrained wear and markings without geometry |
| MultiMesh, visibility ranges, mesh LOD, occlusion culling | engine features available in all renderers; web cost to be measured | §7.4; mesh LOD and occluders change import or scene setup and must keep IDs and colliders |
| Compute shaders, RenderingDevice, particle trails / SDF collision | not supported | plume and field effects stay mesh/shader based |

Web specifics: single-threaded build (Jolt on the main thread, so physics and rendering share one CPU thread); the 4.7 templates need
wasm SIMD (Safari 16.4+); Godot documents WebGL 2 issues on Safari; the export compresses textures for desktop (S3TC/BPTC) only and not
for mobile (ETC2/ASTC off), which matters once the pack carries image textures (GFX-7C).

### 3.2 three.js 0.170.0 (WebGL 2)

- Available and already used: PBR `MeshStandardMaterial` from glTF, PMREM environment, AgX tone mapping, stencil, logarithmic depth,
  Draco, `renderer.info`.
- Used by the viewer and the Build page: `BatchedMesh` with vertices already in place (`batch.js`, #193; it relies on fields of this exact version).
- Shaders drawn through these batches carry no `flat` varying. On a Mac (ANGLE on Metal) `flat` rewrites the shared index list again for
  every part, so memory grew with the ship's 6,653 parts until an 8 GB laptop froze (measured on an M1, 2026-12-25; SwiftShader and
  lavapipe do not show it). A value constant over a part needs no `flat`: the interpolation returns it unchanged.
- Available, not used yet: `InstancedMesh`, `reverseDepthBuffer`
  (r170: only when the browser exposes `EXT_clip_control`; otherwise it silently stays off), shadow maps, `KHR_mesh_quantization` / meshopt decoding.
- Cost to know: logarithmic depth writes `gl_FragDepth` in every fragment shader, which disables early depth rejection, so overdraw costs
  full shading. `depth.js` leaves it out while the fitted range is in use, at the price of a second set of shader programs. The ghost, hologram and outline shaders carry the log-depth chunks (web/README.md); any depth change touches them.
- WebGPU (`WebGPURenderer`) is research only (GFX-8D), not a production path.

### 3.3 Browsers and hosting

GitHub Pages cannot set headers, so no COOP/COEP (no threads, no `SharedArrayBuffer`), no custom compression and no long cache lifetimes
beyond what content naming already gives. Pages caps files at 100 MB and sites at 1 GB. Tested so far: Chromium/Chrome headless with
SwiftShader only. Firefox, Safari, real GPUs, Android and iOS are **untested** (wayfarer-web-experience-plan.md §6).

## 4. Visual quality objectives and review

All three experiences are REP_PROXY, SIMULATION_ONLY representations of one ship. Each has its own profile and budget.

| | Objective | Reviewed by |
| --- | --- | --- |
| **Engineering viewer** | complete visibility of the model, faithful geometry, stable selection and picking, readable materials and annotations, consistent hologram and ghost states, responsive camera, efficient repeated geometry | whole ship (side, top, three-quarter), the aft cluster, an engine drawer; each style (Standard, Subsystems, Engine holo, Hybrid); a pick, a hide, a focus |
| **Interior walk** | convincing human-scale materials, atmospheric but readable lighting, plausible construction, spatial orientation, smooth movement and gravity transitions | station boarding line, spine corridor, a hub transfer, a ring A sector at eye height, a ring B sector |
| **Exterior EVA** | strong silhouette, realistic light response on metal, coatings and radiators, detail that holds at each viewing distance, clear component identity, convincing scale, smooth flight around the whole ship | the hatch at suit distance, the Bow Shield and ram faces, a radiator blade root, the propulsion cluster, a whole-ship view from the drone |

Rules for every review:
- Screenshots or an interactive session at the named views (§9.2), before and after, at the same resolution. Automated checks prove
  behaviour, not looks.
- Hard-science-fiction punk (AGENTS.md, Art Style Bible): no glow, bloom, lens flare, fog or decoration that the physics or the culture
  does not explain. Emission only on real emitters (lamps, displays, plasma, hot surfaces at their temperature).
- Overlay colours (function, subsystem, hologram) explain function and are never materials (WEB-005). PMDS appearances are the only
  source of material looks.
- Owner acceptance is needed before a look is extended across the ship (GFX-3).

## 5. Material and lighting workflow

- **Physical versus graphical.** PMDS (MATERIALS.md) owns what a part is made of and its physics; its `appearances.toml` owns how that
  material looks (base colour, metallic, roughness, surface cue). Graphics work changes appearances and runtime presentation, never a
  material selection, property, evidence level or binding. A new appearance for an unselected material stays a PROTOTYPE look.
- **Path to the browser.** The runtime receives glTF PBR factors and the manifest `look` (S004 surface classes, the Phase 4 exterior
  grammar, wear, fractal shield). New appearance detail travels the same way: from the generator or the appearance record, through the
  exporter, into both runtimes. Godot and three.js never hold their own material catalogue.
- **Surface detail.** Today there are no image textures in the ship exports; detail is geometry or procedural shader (fractal shield).
  Normal and roughness maps, trim sheets and decals are candidates (GFX-3), baked in Blender from the same appearance, at a stated texture
  budget (§6.3), shared across parts, and only where a review shows they read.
- **Light.** Lights come from the manifest emitters (class, colour, energy, range) or are labelled display lights ("inspection key
  light", no sourced sun). Baked light is a derived, regenerable product of the saved assets, never hand-edited, and kept separate from
  material baking so moving lights stay correct (AGENTS.md "Incremental optimization").
- **Rotating and moving structures.** The rings and rotors turn. Light from lamps fixed to a ring can be baked in the ring's local
  space and moves with it; sunlight, the station, the drone lamp and suit lamps must stay dynamic. Reflection probes inside a ring move
  with the ring. Never bake world-space light onto a moving part.
- **The hero look.** One record, `[look.hero]` in `data/wayfarer_3d.toml` (PROTOTYPE), decides how the ship looks from outside in every
  program. The export writes the finishes of `[production.exterior.families]` into the exterior materials (`common.apply_hero_finish`) and
  carries the sun, fill, sky and exposure as `look.hero` in the manifest and `hero` in `build.json`. `godot/scripts/hero_look.gd` (spacewalk,
  helm), `web/viewer/hero-look.js` (Ship 3D, Explore) and `presentation/hero_look.py` (Blender stills) read it; the sky is one shader text,
  `godot/shaders/hero_sky.gdshaderinc`. False colours belong only to the viewer's Subsystems, Engine and Hybrid styles.
  The surface over those finishes (quilts, creases, joints, brushing, heat colours) is the ship skin, manifest `look.skin` and `skin` in
  `build.json`: one shader text, `godot/shaders/ship_skin.gdshaderinc`, one shader program for every family and one 256 px tile
  (`godot/textures/ship_grain.png`, 113 kB), drawn by `web/viewer/skin.js`, `godot/scripts/ship_skin.gd` and `presentation/skin_cycles.py`
  (docs/MATERIALS.md "The ship's outside"). Lines fade by their share of a pixel and the tile by its smaller copies, so nothing flickers far away.
  Cost in Ship 3D (SW, llvmpipe or SwiftShader, relative only, 960 x 540, median of 9 frames against main): whole ship +20 %, close views +10 to +40 %,
  most of it the two tile samples per pixel; +9 shader programs, one texture. HW PENDING.
  `python3 tools/hero_sheet.py <site> --generated <package>` photographs the same views in all three programs side by side.
- **Colour management.** Blender works in linear with AgX/Filmic view transforms; three.js outputs sRGB with AgX; Godot uses AgX on an
  LDR RGBA8 buffer. Exposure and tonemap choices are reviewed per experience against the Blender review stills, not matched number by
  number.

## 6. Geometry and texture optimization

### 6.1 Representations

The exporter produces representations for each consumer; the engineering geometry and its fingerprint stay as they are.

- **Allowed** after a benchmark: shared meshes and materials, instancing and batching with a per-instance identity map, visibility
  ranges, generated render LODs and impostors for distant views, merged static detail that is never picked, hidden or animated alone.
- **Required for any derived representation:** generated by code from the saved assets (deterministic, content-named), labelled as a
  representation in the manifest, the full-detail geometry still used for inspection, picking (or an exact pick map), colliders, routes,
  mechanisms and the geometry baseline.
- **Never:** editing or decimating the engineering source, shrinking radiator area, moving a clearance or collider, merging parts that
  move, are picked or carry their own source/status record.

This refines the WEB-002 record ("decimating or LOD-reducing the engineering geometry: forbidden"): the engineering geometry stays
untouched; a generated rendering LOD beside it is allowed when a measurement justifies it.

### 6.2 Draw calls and repetition

The viewer draws the whole ship in 229 submissions since #193 (6,419 before, one per mesh node); the processor's share of a frame fell
from 30 to 6 ms in the cloud container (SW, `references/evidence/gfx_viewer_193.json`, `lab/studies/viewer-performance`). The cost is 21 MB
of GPU buffers, because each placement has its own vertices. What a real GPU gains is a hypothesis until GFX-1 measures it.
The Build page's step-by-step view uses the same batches: its heaviest step went from 13,071 submissions to 5 (EMU+SW,
`references/evidence/gfx_build_page_batches.json`).
Godot already shares meshes (RT-005), but each placement is still its own instance.

### 6.3 Textures

Budgets apply when textures arrive (none in the ship exports today): power-of-two sizes, mipmaps, a stated per-experience texture
memory budget, desktop S3TC/BPTC and, for phones, ETC2/ASTC or a KTX2/Basis path in three.js; shared trim sheets over unique maps.

### 6.4 Adding hardware detail: the recipe

Detail is drawn at export and never changes the ship model, a baseline, a node or an ID. Pick the way by where a visitor meets the part.

| | A part looked at closely in Ship 3D | Many small fittings on a wall of the game | A figure or tool with its own textures |
| --- | --- | --- | --- |
| Example | the aft Brow's bolts, rims and letters (#349) | ring A's corridor plates (#350) | the spacewalk suit (#348) |
| Shapes come from | `src/wayfarer/export/ship3d_surface.py`, from the production elements that are there | `src/wayfarer/corridor_fittings.py`, a pure module: kinds, plates, and `RULES` with a reason for every place | the exported figure |
| Prepared by | `tools/meshopt/ship3d.mjs`: replaces the surface inside its existing nodes, one Draco grid per mesh (16-bit positions, no finer than 0.25 mm, 9-bit normals), no picture coordinates on surfaces without a picture | one JSON file; three detail levels per shared plate, state in one small texture | `tools/suit_surface.py`: drops unused colours, crops the sheets, compresses them (UASTC) |
| Refused when | a node is lost, a shared point comes apart, or the position error passes its limit | a plate lies on a door, sign, rib, lookout or another plate, or stands further out than the handrail | the figure uses something the converter doesn't know |
| Without it | the plain export, same nodes | the wall as it was | a browser without compressed textures unpacks them itself (`godot/scripts/eva/suit_surface.gd`) |

1. State the function, the place and the reason. Without all three it is filler. Mark it PROTOTYPE, L4_VISUAL_CANDIDATE.
2. Write the generator in pure Python where possible. Same input, same bytes: run it twice and compare.
3. Share one mesh per kind. No scene node and no material per small fitting: Godot Compatibility holds 4,096 objects with their own shader value.
4. Let the generator check the walking width, the hand's room at the rail and overlaps, and stop with an error.
5. Give Ship 3D detail only to Ship 3D. The game has its own limit, 90 MB for every file, uncompressed.
6. Do not merge ship parts across places. A joined mesh is drawn whole as soon as one of its places is in view (#310).
7. Stage a new file for the browser only when the game has its reader, and only in one form (`tools/web_play.py`).
8. Compare IDs, sizes and pictures before and after, then draw the lists of visible parts again (6.5) if the ship in the game changed.

`tools/shared_json.py` (#352) writes the ship manifest, the rig and the spacewalk data with each distinct value stored once. The JSON stays
the source; a compact file that does not unpack to exactly its JSON stops the build. The browser gets the compact form once the game has
`godot/scripts/shared_json.gd`, and the JSON until then.

### 6.5 Lists of visible parts

`tools/visibility.py` (#351) draws the real walk scene with every part in its own colour and keeps, for each place in the rings and for the
helm's outside view, the parts that can be seen from there. `godot/scripts/visibility/seen_parts.gd` reads them and `seen_ship.gd` (#317) chooses
one for the camera in every frame. No list, or a doubt, means that everything is drawn: the trunk, the airlock, the helm room and the spacewalk have
none, and a remote picture, the film sets and lists that do not fit the ship's files switch them off. `--without-lists` draws everything.

- **Kept file:** `data/visibility/wf_seen_parts.json`. Drawing it completely takes about four hours on four cores, so the build only checks it.
- **Check:** the build starts the walk scene and compares the ship's meshes, every part's place, cuts and visibility, and where doors and rings
  move, with what the lists were drawn from. **A difference stops the build.** Changing a script without moving a part does not.
- **When it stops:** bring the lists up to date (`update`, minutes), or delete the file, which is always safe: the game then draws every part.
- **Again:** always last, on the commit that holds every other change of the ship or the walk.

**After a change of the ship: `update`.** It compares the ship the lists fit with the changed one, triangle by triangle, and looks again only
toward the spots where a surface came, went or moved.

```
python3 tools/visibility.py update --before <staged project of the ship the lists fit> --project runs/<web run>/play/godot --out <folder>
python3 tools/visibility.py test   --project <same> --out <folder> --leave-out --seed <one not used before>
cp <folder>/wf_seen_parts.json data/visibility/ && python3 tools/visibility.py check --project <same>
```

- Both staged projects come from `workflow.py web --no-native-check`: `--before` in a worktree of the last commit whose lists fit, the changed
  one where the build stopped at the lists. It leaves its project in `runs/<web run>/play/godot`.
- For the first open bays (#379), which changed something in every bay of both rings, it took 23 minutes on four cores, after about 7 for the ship
  before (`references/evidence/gfx_411_list_update.json`).
- `tools/ship_change.py` finds the spots. A wall cut into other triangles, or carried by another part, is no change; a part whose name changed
  hands its place on the lists to its successor. The spine and the trunk are cut open by the walk itself: both cut shapes are compared too.
- It only ever adds parts to a list, so a part the lists missed before stays missed unless the test finds it. A place that loses more than specks (4 pixels) in the closing test, and every place that had no list before,
  draws everything.
- Eye positions that did not exist before, such as an opened bay, look all round; every other place looks toward the spots, near ones more often.
- It refuses, and asks for the complete drawing, when the kept lists do not fit `--before` or the rings and drums stand or turn differently.
- Lists only grow. Draw them completely now and then, when nobody waits for it.

**The complete drawing: `bake`,** for the first lists and to shorten grown ones.

```
python3 tools/visibility.py bake --project runs/<web run>/play/godot --out <folder> --rounds 3 --settled 0 --test-eyes 8 --test-outside 400
python3 tools/visibility.py bake --project <same> --out <folder> --resume --rounds 5 --settled 2
python3 tools/visibility.py test --project <same> --out <folder> --leave-out --seed 9000      # again with new seeds until nothing larger than specks is lost
cp <folder>/wf_seen_parts.json data/visibility/ && python3 tools/visibility.py check --project <same>
```

## 7. Browser performance strategies

Candidates, in the order the evidence suggests; each becomes a TODO task with its own baseline.

1. **Pixel cost.** Viewer pixel ratio policy (today `min(dpr, 2)`: a DPR 3 phone shades 4× the CSS pixels with log depth on every
   fragment). Godot already scales the 3-D view on touch devices.
2. **Idle cost. Done (GFX-2B, #37).** The viewer draws on demand: while input, camera damping, the drive warm-up, flowing fuel dots,
   a resize, a finished fetch or a call into `window.wayfarer` changes something, and for `RENDER_BUDGET.active_ms` (1.5 s) after;
   a still page draws one frame `idle_ms` (2 s) after the last one. `?diag` draws every frame. `web_check.py` gates it ("viewer: a
   still page draws at most one frame per 2000 ms"); evidence in `references/evidence/gfx_render_on_demand.json`. Saves battery, heat
   and a busy GPU on a page left open; does not change the frame rate during interaction. Other pages: compare, build, dust, ignition
   and fusion-ignition already draw on demand; the Build page asks for no animation frame at all while a step rests (#319); fortress and the Human Systems simulations (first-ignition, flight, burn) still draw
   every frame when idle (TODO W GFX-2B).
3. **Depth. Done for whole-ship views (GFX-2C, #347, #319).** With the nearest part at least 55 m away and the farthest at most 6 times as
   far, Ship 3D and the steps of the Build page draw with an ordinary depth range fitted around the ship (`web/viewer/depth.js`): whole
   frames take 12 to 55 % less time in Ship 3D and 9 to 46 % less on seven Build steps (SW), and fewer pixels blink in a slow turn in all
   58 Build pictures compared on lavapipe (29 steps, ghosts on and off). Closer views, tools that open or add to the ship, a running drive and Luna Yard keep the
   logarithmic depth; `viewer/?depth=log` keeps it everywhere. Evidence: `references/evidence/gfx_build_viewer_319.json`, issue #347.
   Open: reverse-Z where `EXT_clip_control` exists, for close views.
4. **Draw calls.** Done in the viewer (#193, §6.2); MultiMesh or merged static detail in
   Godot where nodes are not individually picked or animated.
5. **Lights and shadows in Godot.** Respect 8 lights per mesh; prefer baked light for static interiors; few shadowed lights.
6. **Download.** The viewer is at 10.49 MB of its 12 MB budget with both rings open and the insides of the bays in a file of their own (#403, §12), 10.22 MB since #316 (one Draco grid per mesh, 6.4). It was 11.76 MB (WSI-1.1, 2026-12-04: 12.89 MB before a lossless glTF JSON slimming, a packed
   `nodes.json` and 9-bit Draco normals, `references/evidence/gfx_viewer_wsi11.json`). Meshopt, Draco position quantization and selective
   loading of inspection detail come before any budget increase (budgets are never raised silently). The 39.5 MB engine wasm is 63 % of
   the play download; a custom engine build stays out of scope unless measurements show download is the visitor problem.

## 8. Adaptive graphics quality

- **Profiles.** High, Medium, Low, each a fixed set: render scale or pixel ratio cap, MSAA, shadow quality, visibility distances,
  texture resolution, optional effects. Defaults from measured capability (a short first-frame probe and the WebGL renderer string)
  rather than device labels alone, with a manual override.
- **Stability.** At most one automatic change per several seconds, hysteresis between thresholds, no oscillation; never change quality
  during a measured run.
- **Storage.** Graphics preferences live apart from the control profile (`user://wayfarer_controls.cfg` in Godot) and from viewer
  bookmarks; a new key never overwrites control mappings.
- **As built (#124).** One mechanism for both Godot experiences: `godot/scripts/controls/wf_quality.gd` applies a rung of
  `quality_ladder.gd` (render scale, `mesh_lod_threshold` and, on the top rung only, the walk's screen-space ambient occlusion, #148) and
  replaces the MOB-001 touch scale. High is the top rung,
  Low the floor, Medium the reduced LOD threshold halfway between the top scale and the floor; Auto steps down one rung after two 10 s
  windows with a frame-time p95 over 50 ms and up after two under 28 ms, and bars a rung that failed right after a step up for 60 s,
  doubling to 480 s. Paused and modal time, the first 6 s and the first 6 s after a scene change do not count. The setting is in the
  Controls menu and the touch help panel, saved in `user://wayfarer_graphics.cfg` and the browser key `wayfarer-graphics`;
  `-- --graphics=<setting>` pins it for a measured run. Thresholds are the #120 proposal and stay PROTOTYPE until HW records (the
  on-site benchmark, §9.5) tune them; MSAA, lights, shadows and visibility ranges are not part of a rung yet. The first step down from the top
  rung drops ambient occlusion before any pixels.

## 9. Benchmark methodology

Extends IMPLEMENTATION.md "Runtime benchmark protocol" (inputs, browser settings, median of three runs, viewer measures) to all three
experiences and real devices.

### 9.1 Evidence classes

| Class | Meaning | May support |
| --- | --- | --- |
| **HW** | a real device and GPU, named (model, OS, browser version, WebGL renderer string, power state) | frame-rate conclusions and budgets |
| **EMU** | device emulation (viewport, DPR, touch) on another machine | layout, input and pixel-count scaling only |
| **SW** | SwiftShader or llvmpipe software rendering (the cloud and CI) | reproducibility and relative before/after changes on the same machine; draw calls, triangles, bytes, memory (renderer independent); never representative of real-GPU performance |

Never present SW or EMU numbers as device performance. Never invent a measurement; a missing one is written **PENDING (HW)**.

### 9.2 Views

| ID | Experience | View | How to reach it |
| --- | --- | --- | --- |
| B1 | Explore Ship | whole ship, default three-quarter, Standard | `viewer/?diag` |
| B2 | Explore Ship | subsystem and engine holograms | `viewer/?diag#view=threequarter&style=subsystem`, then `style=engine` |
| B3 | Explore Ship | aft cluster, engine drawer with overlay | `viewer/?diag#view=aft&eng=N1&ov=eng` |
| B4 | Explore Interior | spine corridor at walking pace | the walk from the start to the first hub (to be fixed as a scripted path in GFX-1) |
| B5 | Explore Interior | ring A traversal at eye height | a ring A sector, one full sector walk |
| B6 | Explore Exterior | whole ship from the drone; hatch; radiator root and propulsion close-ups | EVA Ops free exploration (camera marks fixed in GFX-1) |

Resolutions: desktop 1920 × 1080 and 1280 × 800 at DPR 1; phone at its native DPR, portrait and landscape. Warm-up 3 s (viewer) or 6 s
(Godot) after ready, then 120 frames still and one scripted movement.

### 9.3 Record

Each run records: date, commit, site build (`release.json` id), device, OS, browser and version, WebGL renderer string, resolution and
DPR, power and thermal state, view ID, frame time p50/p95 and FPS, draw calls, triangles, geometries/textures/programs, JS heap and
(where measurable) GPU memory, load time to ready and bytes transferred, image-quality notes with screenshots, interaction notes.
Kept results go to `references/evidence/gfx_<task>.json` with the evidence class on every number.

### 9.4 Budgets (targets, not verified guarantees)

| | Desktop (suitable discrete or recent integrated GPU) | Supported phone (reference device to be agreed, TODO P05) |
| --- | --- | --- |
| Frame rate | 60 fps (16.7 ms p50, p95 ≤ 25 ms) | 30 fps (33.3 ms p50, p95 ≤ 50 ms) |
| Download | the `web_export.py` budgets | same |
| Interaction | orbit, pick and walk respond within one frame of the budget | touch response within two frames |

### 9.5 The on-site benchmark (#145)

`status/benchmark/` (Status › Benchmark) collects HW records without a computer, a script or a bookmarklet: one Run button, a run of
about four minutes (First Look 20 s, the walk, EVA and the helm 30 s each at Auto, the walk at High, Medium and Low 20 s each, First
Look again 10 s) and an optional ten-minute walk at Auto, with progress, Cancel and one downloadable JSON per device
(`wf-browser-benchmark/1`: build identity, the cache state of every step, bytes and time to ready, frame percentiles while moving, drift,
memory where the browser reports it, and the values it does not report). The page loads nothing until Run and sends nothing. Each step
runs in a same-origin frame under the recorder `web/status/benchmark/probe.js` (shared with `lab/studies/device-diagnostics`); the Godot
steps add `-- --benchmark`, which moves the visitor through the touch layer's channels (`wf_benchmark.gd`), skips the first-visit
prompts and uses its own controls profile. The graphics setting is pinned and the `wayfarer*` storage keys are put back after the run,
so a benchmark never changes a visitor's settings or session. The class follows §9.1: SW from the renderer string, EMU for an automated
browser; only HW records may tune §8 or §9.4. A step counts as a measurement only when its page reached control, stayed the same page,
stayed visible, was not cancelled and was measured for at least 90 % of its time; any other step keeps its record but no frame
numbers in the summary, and a run with such a step is saved as `incomplete` or `cancelled` (never `complete`), with the evidence
class taken from its valid steps only (`NONE` when there are none).

## 10. Compatibility constraints

- GitHub Pages: static files, relative paths, no headers, ≤ 100 MB per file, ≤ 1 GB site, content-named assets.
- Godot: 4.7.2 standard build, Compatibility renderer, single-threaded web export, official templates (no custom engine build).
- three.js 0.170.0 pinned in `web_export.py`; an upgrade is its own task with the browser check.
- Every experience loads only its own files (the start page loads four: page, stylesheet, `wos.js`, release record); the Godot experiences share one engine, one core pack and the ship pack, and each downloads only its own character pack (#122); the others' follow into the browser's cache once the visitor has settled (#204).
- Deterministic, reproducible exports; `godot/generated/` and `.godot/` are never edited; CI gates unchanged.

## 11. Proven, experimental, incompatible

| Proven here (built and checked) | Experimental (needs a task and evidence) | Incompatible with the current renderer or hosting |
| --- | --- | --- |
| Draco GLB; content naming; click-to-load isolation; split Godot packs (core, ship and per-experience character packs named by input, a later experience's pack fetched ahead into the cache or on its first switch, #122, #204, `references/evidence/gfx_pack_split_122.json`, `gfx_journey_streaming_204.json`); viewer render on demand; a Cycles equirectangular panorama of the saved interior as a three.js background (The Burn station: 24 kB WebP, one cube conversion at load, no per-frame cost); instanced engine parts with per-part state textures and scissor split views (ignition page); one multi-draw per look with per-part culling, hiding and picking (viewer, #193, `references/evidence/gfx_viewer_193.json`); static batching per material and ship-axis cell with a placement map (First look, #146, `references/evidence/gfx_explore_draw_calls_146.json`); procedural shader impact plates and timeline-driven particle clouds (dust page); context release; RT-005 mesh sharing; production-layer visibility ranges; nearest-lamp culling; adaptive graphics quality (render scale and LOD threshold rungs, #124, `references/evidence/gfx_adaptive_quality_124.json`); stencil-limited ghost/hologram layers; S3TC desktop textures | viewer DPR policy, reverse-Z; instancing; LightmapGI bake and web rendering; reflection probes; SSAO on WebGL; normal/roughness maps and trim sheets; decals for wear; render LODs; MSAA, light and visibility-range rungs; meshopt/KTX2 | in Godot Compatibility: VoxelGI, SDFGI, SSIL, SSR, volumetric fog, TAA, FSR2, FXAA, SMAA, DOF, HDR output, compute; on Pages: threaded Godot (COOP/COEP), custom headers; any WebGPU-only path as production |

## 12. Known bottlenecks and open evidence

- **No real-hardware frame time** for any experience (TODO P05, P4 S11, FSH, WEB-003/004). Every bottleneck below is a hypothesis.
- **First look:** 578 draw calls at the whole-ship view since #146 (5,731 before); the CPU gain and the 65 MB of GPU buffers are unmeasured on hardware (#145). 4.10 of 5 MB on the wire since #316 (#349), 4.91 MB with all of ring A open (#401), 4.04 MB with both rings open since the insides of the ring bays travel apart (#403, below).
- **Insides of the ring bays (#403):** the export writes the parts that stand inside an open bay of either ring into a second file beside the ship (`tools/web_export.py bay_insides`): 434 parts, 1.65 MB in Ship 3D and 1.07 MB on the wire for the first look. `web/viewer/bay-insides.js` loads it once, when the camera comes within 45 m of a ring, the ship is cut open, a see-through look is chosen or a saved place names one of the parts, and moves each part to its parent in the ship, so picking, cuts, styles and saved places know it like any other. Nothing is left out: the ship and the insides together hold every part of the export, and the build page loads both at once.
- **Viewer:** 229 draw submissions for the whole ship since #193 (6,419 before), 77 MB of GPU buffers (56 before), unmeasured on hardware; a running engine in a ghost or hologram style still draws part by part; log depth on every fragment in close views; DPR up to 2; download 10.49 MB of 12 MB (87 %) with both rings open (#403), 10.22 MB since #316, which also draws the aft Brow's bolts, rims and letters.
- **Godot:** lights beyond 8 per mesh are dropped; LDR buffer; no baked light or probes yet; single-threaded physics plus rendering;
  `profile_views.gd` covers the walk only; no frame-time readout in the web build.
- **Delivery:** engine wasm 39.5 MB (10 MB gzip); since #122 a core pack (6.1 MB) and the ship (24.4 MB), walk (3.9 MB) and suit-and-drone
  (8.7 MB) packs: 39.0 MB gzip before the walk's first control, 43.7 MB before EVA's (47.5 MB as one pack), a code fix 6.1 MB for a
  returning visitor; the first Outside from the walk waits for its pack only within the first seconds or on a metered link (#204). Current sizes in each `release.json`.
- **Changes of view (SW, emulated phone, #317, `references/evidence/gfx_transitions_317.json`):** the first spacewalk stops the picture for 2.5 s
  (4.2 before) and answers the first touch after 4.1 s (9.0), and shows its own picture only after that; a view that stayed open comes back in
  1.7 to 1.9 s (2.7 to 3.9) with no new shader. The first frame of a new view still compiles about 27 programs at once, because Godot starts
  them when the scene's materials are first drawn, not when parts are drawn one after another. Views that stay open cost about 30 MB of game memory
  and up to 50 MB of graphics memory; whether a phone has room for them is #144.
- **First start (SW, emulated phone, #320, `references/evidence/gfx_acceptance_320.json`):** fewer bytes than the program's pinned start (29.6 instead of 42.2 MB on
  the wire), but the first touch in the walk comes later (9.3 instead of 6.7 s without a slow link), because the looks accepted since need 89 shader programs instead
  of 50. Solids made in scripts take their paint from `WfShipPaint`: one-sided paint beside the ship's two-sided parts makes Godot build a second set of programs.
- **Coverage:** Firefox, Safari, Android and iOS untested.

## 13. Roadmap and acceptance

The phases and their tasks are in TODO.md section W. Dependencies:

```
GFX-0 rules (approved 2026-11-15) → GFX-1 baseline ─┬→ GFX-2 viewer improvements (2A pixels, 2B on demand, 2C depth) ──┐
                                                    ├→ GFX-3 visual prototype (owner review) → GFX-5 Godot optimization ├→ GFX-6 profiles → GFX-8 cross-browser
                                                    ├→ GFX-4 draw calls and geometry ──────────────────────────────────┘
                                                    └→ GFX-7 assets and loading (7A early: the viewer budget)
```

GFX-1 can proceed in the cloud for SW evidence and the procedure; its HW rows wait for the owner's devices and do not block GFX-2 work
that is judged on SW relative numbers plus a later HW confirmation.

**Acceptance for any GFX task.** Classify the task first: a **performance improvement** succeeds by measured gain at
unchanged visual quality; a **visual-quality improvement** succeeds by a reviewed visual gain at a documented cost that stays
within the budget (it need not raise FPS). A task that does both reports the two results separately.
1. A baseline and an after measurement on the same view, machine and resolution, each with its evidence class.
2. Before/after screenshots of the affected views; no visual regression in the other styles or states.
3. Behaviour checks pass: `web_check.py` parts the change touches, `runtime-check` for Godot, picking/selection/hide/focus, input
   coordinates, touch controls, the equivalence check where Godot logic is involved.
4. Engineering geometry fingerprint unchanged (or the full pipeline gate when geometry changes for its own engineering reason).
5. The result recorded here (§2, §12) and in `references/evidence/gfx_<task>.json`; the TODO entry removed or narrowed.
6. A change that measures no benefit is reverted or moved to `lab/` with its findings.
