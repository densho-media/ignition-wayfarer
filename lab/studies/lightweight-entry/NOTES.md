<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #128, piece of program #114; a lab prototype, no public route, production loader or engine change) |
| Question | Issue #128: can a phone-first three.js view of the pinned production ship, built from the existing viewer assets, give useful orbit and zoom within 5 MB compressed, with an explicit path into the existing Godot experiences and no Godot or EVA download before the visitor opts in, and what does it cost in frames, memory and handoff? |
| Model base | main 0e4d3e6; geometry baseline `baseline_ech_low_tabs_111` (EC-H #111, quick pipeline diff 0); viewer GLB `wayfarer-3e74248e1efd.glb`; three.js 0.170.0; Godot 4.7.2 |
| Salvaged from | `web/viewer` (lighting, framing, camera bookmarks), `lab/studies/runtime-parity` (#115, meshopt via gltf-transform), `lab/studies/device-diagnostics` (#118, serve.py and probe.js) |
| Open owner questions | adoption of a three.js first view before the Godot start (#85 D3, #120 G4); nothing here adopts it |
| Review | REPORT.md; data `results/summary.json`, `results/bench/`; matched stills `results/stills/` |

# Lightweight first view (#128)

Result: [REPORT.md](REPORT.md). Code: `entry/` (the preview page), `prep.py` (stages it inside a built site from the viewer's own GLB),
`bench.mjs` (cold, repeat and handoff runs of the preview or of Explore Ship), `stills.mjs` (matched canvas stills of both pages),
`summarize.py`. Lab code: the build, CI and the site never read it.

## Function, fixed constraints, freedom

- Function: the cheapest useful first sight of the ship on a phone, and a clear door into the walk and the spacewalk.
- Fixed: the approved geometry and the published experiences (nothing production changes); GitHub Pages (gzip, max-age=600, no
  Brotli, #120); open-source tools only; Godot stays the engine for the full experiences (#114).
- Unknown: every real-device number. The container renders WebGL with SwiftShader on four CPU cores (SW, relative only), and the
  phone is an emulated viewport (EMU). Bytes and the opt-in check do not depend on the renderer.
- Freedom: the preview's page, its asset encoding and its controls.

## Decisions

- The ship is the viewer's own COAST GLB (the Draco file Explore Ship loads), re-encoded by `gltf-transform meshopt` (quantized
  attributes, meshopt compression). Same nodes, materials and node names; no simplification. Meshopt decodes in a 6 kB JS module, so no
  decoder wasm is fetched.
- Lighting, tone mapping, field of view, the three-quarter framing and the `#cam=` bookmark syntax copy the viewer, so the two pages
  can be matched pose for pose.
- Drawing on demand: a frame is drawn only while the camera moves and for 1.5 s after the last change (the viewer's active budget); a
  still preview draws nothing.
- Pixel ratio capped at 2 like the viewer; `?dpr=` overrides it for experiments. Panning is off: one finger turns, two fingers zoom.
- The path into Godot is three links: Walk inside (`../interior/`), Go outside (`../exterior/`), and the full viewer. The launch pages
  are the existing ones; the walk starts there with their Start button, unchanged.
- The page says what each choice costs (`ship.json` carries the gzip bytes of the Godot files the walk fetches).
- Staged at `<site>/lab-entry/` of a locally built site only; never under `web/`, never deployed.
