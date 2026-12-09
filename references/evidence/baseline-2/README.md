# Baseline review package (issue #34)

Actual model renders of the accepted ship and its predecessors, as compressed JPEG (1024 px, about 30-75 kB each). Renders made for
#34 use the project's own `src/wayfarer/presentation/preview.py` on freshly built saved assets (Cycles `review` quality, 16 samples,
COAST, rings rotating, software rendering in the cloud container): they show form, layout and colour coding, not final materials or
lighting. Copies from retired branches are their original review renders, re-encoded only. Everything is PROTOTYPE geometry
(`REP_PROXY`); the radiator glow is a thermal-state display, not emissivity.

| File | Configuration | Commit | View | Notes |
| --- | --- | --- | --- | --- |
| `current_side.jpg` | production: WSI-1.1 + Distributed Fiji Crown (FICTIONAL_PRODUCTION) + #22 hardening | 1b79fbf | side | body 355.988 m drawn |
| `current_top.jpg` | same | 1b79fbf | top | |
| `current_threequarter.jpg` | same | 1b79fbf | three-quarter from forward | |
| `current_threequarter_aft.jpg` | same | 1b79fbf | three-quarter from aft | the four Fiji engines, hub and the R3 blade-root chamfer |
| `current_habitat_farm_detail.jpg` | same | 1b79fbf | habitat rings and tank farm, close | radiators cropped by the camera |
| `current_forward_crown_detail.jpg` | same | 1b79fbf | forward shield Crown sector, an EYE well and lances | the forward-defence Crown, not the drive |
| `prefda_c25ba40_side.jpg`, `prefda_c25ba40_threequarter_aft.jpg` | production before the FDA release: WSI-1.1 with the Vertex cluster, pre-#22 hardening | c25ba40 | side, three-quarter aft | same cameras as `current_*` |
| `compare_prefda_vs_current_side.jpg`, `compare_prefda_vs_current_threequarter_aft.jpg` | before / after the FDA release and #22, side by side | c25ba40 vs 1b79fbf | side, three-quarter aft | identical cameras and settings |
| `wsi11_complete_pre_fda.jpg` | WSI-1.1 convergence review render, systems coloured by owner | 6067e91 (WSI branch) | aft three-quarter | WSI review colours, not production materials |
| `wsi11_primary_structure_aft.jpg` | WSI-1.1 primary structure, aft | 6067e91 (WSI branch) | aft close | structure only |
| `issa_c11_aft_threequarter.jpg` | ISSA WF-F1-C1.1 (9,078 t, 315 m), the predecessor of WSI-1.1 | 8b30b71 (ISSA branch) | aft section with systems | Workbench review render |
| `issa_c11_overview.jpg` | same | 8b30b71 | overview | Workbench review render |

Already on main and part of this package (not duplicated here):

| File | Configuration | Commit | View |
| --- | --- | --- | --- |
| `lab/studies/fiji-drive-architecture/phase6/figures/fda6_*.jpg` (side, rear, aft3q, engine, engine cutaway, district, maintenance, R3 root) | Distributed Fiji Crown, FDA Phase VI | f50df07 / 5ec0568, on main since d5869fd | exterior, engine and interior district |
| `lab/studies/fiji-drive-architecture/phase2/page/img/fda2_compare.jpg` | WSI-1.1 body vs the FDA Phase II 0.5 g study ship (61 kt, 764 m; research only) | 24f75c7 | side by side, same scale |
| `lab/studies/hardening-reconcile/figures/hr22_whole.jpg`, `hr22_collar.jpg` | the #22 hardened structure as drawn | 72f6af6 era | whole structure; SH-03 collar |
| `web/engineering/couch_pano.webp` | the berth panorama from the production couch's eye (#24) | 1b79fbf | interior, first person |

Not available as images: the PSA and MAT2 structures (only `.blend` review files in the project files), and a render of MAT2-F (no
geometry exists; it is a candidate in numbers only). The site's own ship thumbnails (`web/thumbs/ship-*`) still show the 01a58ff ship
and are tracked in TODO O.
