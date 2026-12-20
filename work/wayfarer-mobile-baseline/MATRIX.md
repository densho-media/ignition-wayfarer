# Mobile regression baseline: acceptance matrix (#157, program #155)

The contract the Discover / Explore / Science migration must keep, as the site stands on main `489608d` (release `20261220-489608d`).
Each row says what must still work, how it is checked today, and what the baseline measured. Evidence classes: **MEASURED** (bytes,
counts, files), **EMU** (Chrome device emulation, software WebGL; never a phone's behaviour or frame rate), **CODE** (read from the
source), **REF** (earlier evidence, linked). No row is a hardware claim. Per-page numbers: [results/PAGES.md](results/PAGES.md);
data: [results/baseline.json](results/baseline.json); how to rerun: [NOTES.md](NOTES.md).

Status column: **kept** = a check already guards it; **gap** = nothing automatic guards it today, so the migration must add or run one.

## 1. Entry points and old URLs

| # | Must keep | Today | Guarded by | Status |
| --- | --- | --- | --- | --- |
| E1 | All 90 pages open at their current paths (static, relative, under any subpath) | 90 `index.html`, 3,914 internal links, 276 targets, 0 missing files, every page linked from another (MEASURED, `links.py`) | `web_export.verify_site` (every local reference resolves, one ship line per page) | kept |
| E2 | `/` Overview: name, ship picture, one primary action "Explore the ship" → `explore/` | primary above the fold in portrait and landscape (EMU) | `web_check` main: start; `explore_check.py` Overview entry (#149) | kept |
| E3 | `explore/` First look, the Explore module's entry | REF #133/#146/#149 | `explore_check.py` 53/53 PASS on this build (EMU) | kept (on demand, not CI) |
| E4 | `viewer/` Ship 3D by direct link and from First look and the Explore tab | — | `web_check` main-viewer (72 checks live, #149) | kept |
| E5 | `interior/`, `exterior/` launchers; Start opens `play/walk-<hash>.html#interior` / `#exterior` | CODE `play/launch.js`, `play/shell.html` | `web_check` main-play, walk, equivalence | kept |
| E6 | `play/` hub; `play/#eva` and `play/#exterior` → `exterior/` (the only redirect in the site) | CODE `web/play/index.html` | none | **gap**: add one check |
| E7 | `simulations/` and 15 simulation pages under `engineering/<sim>/` (paths claimed by the Simulations module in `tools/wos.py MODULES`) | 16 tabs (All + 15) | `web_check` main-viewer "pages": 13 of 15 (not Compare, not Breakthrough Lab) | kept, 2 **gaps** |
| E8 | `engineering/` and its record pages (`baseline/`, `weakest-links/`, `evolution/`, `vertex/`, `studies/*`, `variants/*`, `problems/*`) | 82 pages under `engineering/`, 15 of them simulations | `verify_site` only | **gap**: no browser check of record pages |
| E9 | `status/` (Ship state, Advisories, System) and `status/benchmark/` | — | `web_check` phone ("status page renders release.json"), benchmark page check | kept |
| E10 | Earlier six-module routes (Ship, Records, Aboard, System) | same paths today; their keyboard letters s, r, a, y still work (`alias`) | CODE `wos.js` | **gap** if paths move |
| E11 | Links into the site from outside (README, issues, lab REPORTs, earlier messages) use these exact paths | not enumerable | — | rule: no path is removed; a moved page leaves a forward like `play/index.html` |

## 2. Hashes, queries and storage (state carried in the URL)

Fragments with state are read by page scripts, not by element ids: `links.py` counts 331 such links, all on script-routed pages, and 0
static fragments that miss their id (MEASURED).

| # | Page | Contract | Guarded by | Status |
| --- | --- | --- | --- | --- |
| H1 | `viewer/` | `#view=<side\|top\|three\|bow\|aft>`, `#cam=x,y,z,tx,ty,tz` (m, runtime axes); appearance `style= focus= look= ctx= ghost= outl= ov=` (README "Bookmarks"); engine inspection `part= eng= cat= ov=eng fl=` (`inspect.js`); `?diag` | `web_check` viewer (cam bookmark after reload, appearance bookmark) | kept |
| H2 | `explore/` → `viewer/` | **pose transfer**: Full 3D viewer link carries `#cam=` of the current First look pose; `explore/#cam=` opens at it | `explore_check.py` (on demand) | kept, not in CI |
| H3 | `play/walk-*.html` | `#interior`, `#exterior`, `#helm` (also `eva`); `?arg=` allowlist (`--graphics=*`, `--benchmark`, checks) | `web_check` play, helm legs | kept |
| H4 | `engineering/dust/` | `#mode=grain\|trip\|shield`, `case=`, `lv=a,b,c`, `autostart`; `?noaa` | `web_check` pages (dust) | partly: hash state unchecked |
| H5 | `engineering/ignition/` | `#mode=overload\|meltdown\|design`, `lv=k:v,...`; `?noaa` | `web_check` pages | partly |
| H6 | `engineering/fusion/` | `#reaction\|engine\|budget` or a query-style hash of levers | `web_check` pages | partly |
| H7 | `engineering/fiji-drive/` | `#engine\|crown\|thrust` (tab, rewritten on change) | `web_check` pages | partly |
| H8 | `engineering/fusion-ignition/` | `?autostart` | — | **gap** |
| H9 | `engineering/burn/` | `#<chapter>` | `web_check` pages (chapters) | partly |
| H10 | `engineering/human-g/` | `#stack` | — | **gap** |
| H11 | `engineering/build/` | `#<step id>`, `#trace-<stage>` | `web_check` pages (build) | partly |
| H12 | `engineering/compare/` | `#P01`…`#P11` (problem pair) | — | **gap** |
| H13 | `engineering/breakthrough-lab/` | `#BT-001:L2\|BT-002:L1\|…` (lever key) | — | **gap** |
| H14 | `status/#ship-state`, `#advisories`, `#system`; `engineering/#problems`, `#tried`; Overview `#about` | anchor ids; `wos.js` opens a closed `<details>` that holds the target | `links.py` (ids exist) | kept statically |
| H15 | `status/benchmark/` | runs pages in a frame with `?arg=` and hashes; reads `wayfarer-graphics` | benchmark page check | kept |
| H16 | storage | `localStorage` `wos.v1` (dismissed guidance, focus mode, visited journey steps by page key), `wayfarer_controls`, `wayfarer-graphics`; Godot `IndexedDB /userfs`; `sessionStorage` ship clock | `web_check` controls checks | kept for controls; **gap** for `wos.v1` |
| H17 | keyboard | `g` + o/e/m/n/t (and s, r, a, y), `\` focus mode, Esc closes sheets; viewer 1-5, S/H/E/X, F, Home, Esc | CODE `wos.js`, `viewer.js` | partly |

## 3. Experiences and their lazy-load boundaries

Nothing heavy loads before the visitor chooses it. Wire = gzip as Pages serves it, cache off, first visit (MEASURED on this build
unless REF).

| # | Experience | Loads at open | Loads only on a click | Budget (owner) | Guarded by |
| --- | --- | --- | --- | --- | --- |
| L1 | Overview `/` | 99 kB wire, 9 requests; `index.html` + `site.css` + `wos.js` = **95,442 B raw of the 96,000 B start budget (558 B left)**; pictures 139,978 of 160,000 B | everything else | `START_BUDGET`, `START_IMAGE_BUDGET` (`tools/web_export.py`) | `verify_site`; `web_check` start (loads only these files, no canvas) |
| L2 | First look `explore/` | 4,864 kB wire (`ship-<hash>.glb` meshopt, three.js, decoder); release record 4,977,094 B | the walk, EVA, Ship 3D | 5,000,000 B wire (`explore_preview.WIRE_BUDGET_BYTES`) | build; `explore_check.py` |
| L3 | Ship 3D `viewer/` | 6,958 kB wire (Draco GLB 5.9 MB raw + three.js) | holo styles, engine parts (≤ 600 kB), fuel/drive data | `VIEWER_BUDGET` 12 MB raw, `INSPECT_BUDGET` 600 kB | `web_check` viewer |
| L4 | Interior / Exterior launchers | 29 kB wire, no engine | Start: Godot engine + core + ship + character packs; cold ≈ 39 MB before control (REF device-diagnostics REPORT §7, EMU) | `PLAY_BUDGET` 90 MB raw | `web_check` "launcher loads no engine or pack before Start" |
| L5 | Simulations list | 107 kB portrait / 144 kB landscape / 216 kB desktop (lazy thumbs by width) | each simulation | — | — |
| L6 | 3D simulations (dust, ignition, burn, flight, first-ignition, fortress, build, compare) | three.js modules at open (no model), 100-300 kB wire | build/compare: Explore Ship GLB on a click; ignition: engine parts | — | `web_check` pages |
| L7 | 2-D simulations (fusion, fusion-ignition, fiji, human-g, mission, protection, lab) | page + study data only | fusion-ignition 3D engine about 1.2 MB on request | — | `web_check` pages |
| L8 | Status, Engineering records | 25-460 kB (figures) | — | — | `verify_site` |
| L9 | Leaving an experience | back to the Overview with no canvas or engine left; renderer memory returns to the start level | — | — | `web_check` switching |

## 4. Phone layouts (EMU, 390 × 844 portrait and 844 × 390 landscape, touch)

Sheets: [results/portrait.webp](results/portrait.webp) (Overview, First look, Ship 3D, Simulations, Fusion Engineering, Engineering,
Status) and [results/landscape.webp](results/landscape.webp). Interior and Exterior read "Not in this release" there because this
build has no Godot package (NOTES.md).

| # | Finding on this build | Portrait | Landscape | Owner's view (#155) |
| --- | --- | --- | --- | --- |
| P1 | No page overflows sideways | 0 of 90 | 0 of 90 | — |
| P2 | Shell share of the viewport: ship line 48 px + bottom bar 60 px; landscape ship line + 84 px left rail | 13 % | 21 % | — |
| P3 | Section row has tabs out of view (Simulations: 12 of 16 hidden; Explore and Status: 1 of 4) | 89 pages | 83 pages | stacked simulation tabs |
| P4 | Overview band is a 3:1 strip above the name; the primary action is above the fold | 2.5 screens | 4.1 screens | shallow hero |
| P5 | Ship 3D: two rows of style buttons on top, presets and Assemblies at the bottom; the canvas covers 82 % but the controls sit over it; 19 targets under 44 px | — | 69 % canvas | viewer buried by controls |
| P6 | Simulations: "New here?" journey strip and two guide strips before the cards; every one of the 9 journey pages repeats the strip | 7.5 screens | 9.0 screens | repeated engineering help |
| P7 | Status: the ship-state table keeps three columns on 390 px, so ITEM wraps one word per line | 9.9 screens | 11.2 screens | crushed Status table |
| P8 | Engineering summary is the longest page (18 disclosures, 94 small targets) | 40 screens | 46 screens | — |
| P9 | A permanent advisory counter (`⚠ 12`) sits in the ship line on every page | 90 pages | 90 | persistent alert counts (excluded by #155) |
| P10 | Fusion Engineering has clipped chapter and stage rows (`div.fi-chapters`, `div.fi-stages`) | yes | yes | — |
| P11 | "Begin the burn" (The Burn) starts below the fold | yes | yes | — |

Desktop (1366 × 768) for comparison: 0 overflow, shell 6 %, 16 pages with a section row that does not fit (Simulations).

## 5. Migration ownership

The shell is generated, so most visible changes meet in a few files. Edit each group through one piece at a time (#155: one owner per
shared file).

| Area | Files (owner) | Tests and checks that must move with it |
| --- | --- | --- |
| Navigation, modules, tab rows, journey, ship line, icons, Overview facts, sim cards | `tools/wos.py` (`MODULES`, `SIMS`, `JOURNEY`, `ICONS`, `bar`, `bake`) | `tests/test_wos.py` (values and sources); `web_export.verify_site` (one ship line, no stray marker); `web_check` start, phone |
| Look and layout profiles | `web/site.css` (its generated block from `tools/web_identity.py`), `docs/WEB_IDENTITY.md` | viewport matrix (by hand, WOS §5), this capture |
| Shell behaviour, guidance, storage `wos.v1` | `web/wos.js` | none automatic (gap H16) |
| Overview, Simulations, Status pages | `web/index.html`, `web/simulations/index.html`, `web/status/index.html`, `status.js` | `web_check` start, status; `START_BUDGET` 558 B headroom |
| Pictures | `tools/thumbs.py`, `web/thumbs/thumbs.json`, `tools/model_identity.py` | main build fails on a stale MODEL picture; `START_IMAGE_BUDGET` |
| First look | `web/explore/*`, `tools/explore_preview.py` | `tools/explore_check.py`, 5 MB wire budget |
| Ship 3D | `web/viewer/*` | `web_check` viewer (bookmarks H1) |
| Walk, EVA, helm launch | `web/interior/`, `web/exterior/`, `web/play/launch.js`, `play/shell.html`, `play/index.html` | `web_check` play, walk, equivalence, switching; `tests/test_web_check_exit.py`, `test_play_check_reuse.py` |
| Simulation and record pages | `tools/story*.py`, `web/engineering/*.js|css` | `web_check` pages (study check points) |
| Benchmark | `web/status/benchmark/*` | benchmark check, `lab/studies/device-diagnostics/benchmark_check.mjs` |
| Budgets and site checks | `tools/web_export.py` | itself |
| Browser check orchestration | `tools/web_check.py` (part and check names are recorded in `release.json` and shown on Status) | renaming a check changes the Status record |
| CI | `.github/workflows/web-explorer.yml` | protected path: needs the owner's `authorized` label |
| Standards | `docs/WOS.md` (owner-approved baseline 2026-11-21), `web/README.md` | — |

## 6. Outstanding device checks (not done here)

- Every phone row above is emulation. Real-phone checks still owed: thumb reach of the bottom bar and viewer controls, safe areas
  (notch, home indicator) in both orientations, pinch and one-finger orbit feel, reduced motion, screen reader and focus order.
- Hardware frame and memory numbers stay with Status › Benchmark (`lab/studies/device-diagnostics/PROCEDURE.md` "Hardware
  acceptance", open since #145).
- The Godot experiences were not rebuilt here; their transfer figures are REF.
