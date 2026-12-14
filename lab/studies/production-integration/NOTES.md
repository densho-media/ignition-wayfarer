<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #105, EC-1; the production change it records waits for revision-specific owner approval) |
| Question | Issue #105 (program #104): can the reconciled #79 candidate (closed Bow Shield with four deployable EYE turrets, stern Lance, Stern Shield, Shield Skirt, Engine Armour, Strike Net, Crown thrust girder, rerouted collar legs) be built by the production generators without moving the 21.77 MN rating, the 390 m envelope, component identity or routes, and can the habitat rings read as free-standing districts? |
| Model base | main f89ff92; #79 merge 43a2523 (`lab/variants/reconciled-wayfarer`); parameters `[reconciled]` in `data/wayfarer_3d.toml`, pure layout `src/wayfarer/reconciled.py` |
| Salvaged from | none |
| Open owner questions | REPORT.md section 7: U1-U9 (#79), B2, T4, T6, K9, G1-G4, E1-E7 and H-TAB (the LOW radiator tabs over the rings) |
| Review | REPORT.md, `figures/` (before and after at the owner's three viewer poses and four representative views); review file `REVIEW_EC1.blend` in the project files `ec1_105/` |

# Production integration of the reconciled ship (#105, EC-1)

Result: [REPORT.md](REPORT.md). Data: `results/tab_view.json` (LOW tab view ray cast, released against the farm station),
`results/integration.json` (geometry diff by family, switches, collar report, pinned identity).

## Function, fixed constraints, freedom

- **Function.** One switchable production configuration: `[reconciled]` names each adopted direction; the released form stays one
  switch away (`eye_mount = "WELL"`, `crown_frame = "STRUTS"`, `collar_legs = "RELEASED"`, `dust_protection = false`).
- **Fixed.** 21.77 MN rating, the 390 m envelope, ring stations and authoritative dimensions, radiator area and heat rejection,
  component IDs (`WF.EYE.FACET.0j` moves with its telescope), rig anchors, routes and interior/EVA/flight bindings. No canon,
  Drive, register or ledger write; masses stay CANDIDATE and unbooked; zero protection credit.
- **Freedom.** Drawing forms only where #79 left a drawn form (turret pylon, arm, head, lid; panel and frame shapes). Nothing new
  was invented for the ship: every size is #79's.

## Scripts

- `owner_views.py` (Blender): renders the owner's three viewer poses and four representative views from the saved assets, and with
  `--survey` lists the objects in the habitat ring bay by component ID and function.
- `tab_view.py` (Blender): cosine-weighted ray cast from every LOW tab emitting face against the built ship, released and moved.
