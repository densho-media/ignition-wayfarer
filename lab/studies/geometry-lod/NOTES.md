<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #126 of program #114; measurements only, no production model, importer or quality change; recommendation in REPORT section 5) |
| Question | Issue #126: for the DOCKED ship as the Godot walk and EVA load it, what do the current LOD chains, a selective chain, no chains and one viable compressed mesh format cost in compressed bytes, decode, memory and frame time over fixed near and far habitat, interior and exterior views, and what do they change in silhouettes, picking IDs, normals and visible transitions? |
| Model base | main 0e4d3e6 (quick pipeline: geometry diff 0 against the current baseline); DOCKED export of that commit; Godot 4.7.2 web_nothreads_release; three.js 0.170.0; gltf-transform 4.2.1 |
| Salvaged from | lab/studies/progressive-delivery (#116: its nolod import variant and node comparison), lab/studies/runtime-decision (#120: D3), lab/studies/runtime-parity (#115: the meshopt GLB recipe and three.js copy) |
| Open owner questions | none for this study; any LOD removal waits for the hardware gates of REPORT section 6 (#124) |
| Review | REPORT.md; data `results/summary.json`; matched views `results/stills/` |

# Geometry compression and LOD tradeoffs (#126, program #114)

Result: [REPORT.md](REPORT.md). Code: `stage.py` (one bench project per variant from the same DOCKED GLB: import, mesh survey, web
export; the meshopt GLB and the three.js page), `godot/bench.gd` (fixed views and a dolly; frame times, draw calls, primitives, stills),
`godot/survey.gd` (per-mesh LOD levels and bytes), `godot/compare.gd` (export IDs, transforms, AABBs, counts, materials, normals),
`three/` (the compressed alternative in its renderer), `bench.mjs` (one Chromium SwiftShader run of either page), `analyze.py`
(`results/summary.json` and the sheets). Lab code: the build, CI and the site never read it.

## Function, fixed constraints, freedom

- Function: evidence for #124 (adaptive quality) and #120's D3 (ship without LOD chains) before any production import change.
- Fixed: the approved geometry and its export IDs; the production import options of `tools/web_play.py` as the baseline; Godot 4.7.2
  single-threaded web template (no GDExtension, so no meshopt or Draco decoder inside Godot); free tools only.
- Unknown: every real-GPU number. The container renders with llvmpipe (native) and SwiftShader (Chromium): SW, relative only.
- Freedom: the selective rule, the views, the compressed format.

## Decisions

- The variants differ only in the ship's import options; project settings, lights, camera and views are identical. The bench
  stage has one sun, ambient light and a camera lamp for interior views, not the walk's lamps: it compares geometry, not looks.
- Selective rule: LOD chains only for EXTERIOR meshes (manifest zone) of at least 256 triangles. Interior meshes are seen from metres
  away in the walk, and small meshes carry little LOD data; per mesh through the importer's `_subresources` (`generate/lods`).
- Compressed alternative: EXT_meshopt_compression with quantized attributes (gltf-transform `meshopt`, the #115 recipe). It is the
  one compressed mesh format a Pages-hosted page can decode (three.js MeshoptDecoder). Godot already stores its imported meshes with
  compressed vertex attributes inside a zstd scene (5,733 of 5,753 meshes), and its web template cannot load meshopt or Draco. So the
  alternative is measured in three.js, and its decoded geometry is imported into the Godot bench (variant `meshopt`) to show what the
  quantization changes in the same renderer.
- Reference for images: `nolod`, every mesh at full detail.
- Views (Godot frame, +X bow, +Y dorsal): exterior near (68 m) and far (420 m, profile_views.gd's ship pose), habitat near (about
  65 m from ring A) and far (about 250 m), interior near (ring A deck at eye height along the circuit) and far (the trunk looking 40 m
  along the axis). The dolly runs along the far exterior bearing from 60 m to 1,500 m in 24 steps.
