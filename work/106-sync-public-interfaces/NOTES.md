# EC-2: the public pages show the EC-1 ship (#106)

Program #104, piece EC-2, after EC-1 (#105, main f8e0f71). Web only: no geometry, parameter, canon or ledger change.

## Function, fixed constraints, freedom

- Function: every current-facing picture and statement of the site shows the ship production builds since EC-1: the closed Bow Shield
  with the four EYE turrets, the Crown girder, the Stern Shield, Shield Skirt, Engine Armour, Strike Net and stern Lance.
- Fixed: the approved WOS shell, navigation and Overview layout (owner 2026-11-21); stable routes and IDs; the 96 kB start budget;
  CANDIDATE status of every EC-1 switch; zero protection credit; no booked mass; the LOW tabs over the rings (H-TAB is the owner's).
- Freedom: camera views of the stills (the existing `tools/thumbs.py` views kept), wording.

## What changed

| Surface | Change | Source |
| --- | --- | --- |
| Overview band, Ship 3D card, Engineering card | recaptured from the viewer built from the EC-1 assets | `tools/thumbs.py capture` |
| Go outside card | Blender bow still re-rendered from the EC-1 assets | `hero_preview.py brow` |
| Build sequence still and card | step 11 (hot radiator blades), now with the Crown girder | build page, `build_shot.js` |
| Compare still and card | P08 recaptured on the current ship | compare page, `compare_shot.js` |
| Dust protection card and page | page reads the #79 reconciled turret table, Engine Armour from r 5.0 m, refractory Strike Net class, E1 curtain loss, unbooked heat, observation gaps, 90.46 t; says production carries it as a candidate | `whole-ship-dust-protection/site.py` (same `WF_DUST_PROTECTION_SYSTEM` contract) |
| 0.016 c leg page and films | labelled as the earlier DPA candidate, without the stern protection; films historical | `tools/story_mission.py` |
| Ship state (every page) | new row: Model geometry, EC-1 reconciled ship, CANDIDATE | `tools/wos.py` |
| Overview simulations card | count generated (15), was a stale literal 5 | `<!--wos:sims-count-->` |
| Explore Ship pick box | names Stern Shield, Shield Skirt, Engine Armour, Strike Net, stern Lance, EYE turret parts | `web/viewer/viewer.js` |
| `web/thumbs/thumbs.json` | each repacked picture carries its revision; model pictures carry the configuration, switches and baseline | `tools/thumbs.py` |

## Still legacy (named, not changed here)

- The DPA-5 films and their stills (mission page): EC-3 media piece (#107), F1/F2 of #79 section 12.
- The mission replay itself draws the DPA candidate (turrets stowed in acceleration and coast, no stern protection): needs a DPA-4
  rerun on the reconciled ship, a study, not a page edit.
- The rings read with the LOW tabs overhead in every view: owner decision H-TAB (#105 REPORT section 4).
- Interior and walk thumbnails: unchanged interior; the Godot package is rebuilt by CI from main.

## Review

Figures in `figures/`: `home_desktop_before_after.jpg`, `thumbs_before_after.jpg`, the owner's three viewer poses (`cam-*.jpg`) and the
phone Overview. Checks: unit tests 546 PASS; `web_check.py --part main` 76/76 PASS; site build with `--no-play` (the play package is CI's).
