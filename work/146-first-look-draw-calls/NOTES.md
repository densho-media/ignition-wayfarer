# #146 First look draw calls, portrait framing, Bow Shield pattern

Function: make Explore · First look cheaper to draw on a phone and correct two visual gaps from #128/#133.
Fixed: the GLB (`ship-6f0c7663762d.glb`, model `baseline_ech_low_tabs_111@e43e2da0e673`), node names, triangles, materials, the 5 MB wire budget, no Godot before Start, no homepage or workflow edits.
Decisions: batch in the browser after load (no build or GLB change); per material and 40 m ship-axis cell (40/80 m/one cell compared: 578/502/402 calls, 40 m keeps close views culled); Float32 positions, Int8 normals, arrays freed after upload; reuse the viewer's `shield.js` and GLSL; portrait picks the least-distance direction among 40° elevation bow-quarter candidates.
Unknown: hardware frame time and GPU memory (#145).

Reproduce: build a site (`workflow.py pipeline --quick`, `workflow.py web --no-play`), then
`python3 refresh_site.py <site> <new site>` and `node measure.mjs <site> <out>` / `node gpu_bytes.mjs <site>` / `node viewer_still.mjs <site> <png> <cam>`.
Results: `references/evidence/gfx_explore_draw_calls_146.json`.
