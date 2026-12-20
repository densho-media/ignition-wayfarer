# Discover imagery (#156, program #155)

| | |
| --- | --- |
| Kind | study (pictures only, no geometry) |
| Status | ACTIVE |
| Question | Which current pictures carry the Discover journey (ship, drive, habitat, technical) on a phone and a desktop, within the start page image budget? |
| Model base | `baseline_ech_low_tabs_111@e43e2da0e673` (all four sources record it, `tools/model_identity.py` reports CURRENT) |
| Owner questions | none |

## Function and constraints

- Ship first, details on demand: one eager hero, three lazy chapter pictures.
- Fixed: the project's own pictures only, class chip on each, `alt` on each, the start page image budget
  (`tools/web_export.py` `START_IMAGE_BUDGET`, 160,000 B counted as the largest file of every picture the page references).
- No model rebuild, no new design variant, no edit to `web/`: wide pictures reuse `web/thumbs/` unchanged, portrait crops are cut
  from the committed WebP files at native resolution, never upscaled.

## The set

| Subject | Wide (reused, `web/thumbs/`) | Portrait 4:5 (new, `out/`) | Class | Source |
| --- | --- | --- | --- | --- |
| Ship (hero) | `ship-side` 960 / 1920, 3:1 | `discover-ship-portrait-432`, crop of `ship-3d-960` | MODEL | viewer side and three-quarter views |
| Drive | `sim-build` 480 / 960 | `discover-drive-portrait-432`, crop of `sim-build-960` | MODEL | Build sequence step 11, the four engines |
| Habitat | `interior` 480 / 960 | `discover-habitat-portrait-432`, crop of `interior-960` | MODEL | Blender `entry_preview.py landing_aisle --look` |
| Technical | `engineering` 480 | `discover-technical-portrait-432`, crop of `engineering-960` | MODEL | viewer, Subsystems style |

Crop boxes, quality, bytes and alt text are in `media.json`, written by `crops.py`. All four are MODEL pictures of the current model;
the SIM and SCHEMATIC thumbnails (`sim-fusion-ignition`, `sim-fiji`) were rejected for Discover because they show studies, not the
current ship, and would need their class explained on the first screen.

**Text space.** Phone hero: the copy sits below the 4:5 picture on plain background; the picture's upper third is empty space if a
title overlay is wanted later. Chapters: copy overlays the bottom of each picture on a bottom scrim (to 94 % background); the habitat
walls are light grey, so text never sits on them without the scrim. Desktop and landscape: copy in a 38 % column beside the 3:1 band.

**Readable scale.** Drive and ship read at phone width (engines, tanks, bow shield). The habitat crop has no clear human figure: scale
comes from the ladder rungs and the door only. The technical picture shows subsystem colours, not a sectioned cutaway: no committed
picture of the current model is a true cutaway, and making one needs a render from the built assets (out of scope here).

## Load order and bytes (`demo.html`, `shots.js`, headless Chromium, software rendering)

| Viewport | Pictures fetched | Bytes |
| --- | --- | --- |
| phone portrait 390×844 @3x | four portrait crops | 41,134 |
| phone landscape 844×390 @3x | `ship-side-1920`, `sim-build-960`, `interior-960`, `engineering-480` | 109,518 |
| tablet portrait 768×1024 @2x | as phone landscape | 109,518 |
| desktop 1440×900 @1x | `ship-side-960`, three 480 cards | 46,076 |

Order: the hero first (preloaded per media query, `fetchpriority="high"`), then drive, habitat, technical (`loading="lazy"`).
The short demo page sits inside Chromium's lazy-load distance, so the chapters load at once here; on the full Discover page they
load on approach. Budget rule for the whole set (hero wide + portrait, each chapter's largest wide + portrait): **150,652 of
160,000 B**; offering `engineering-960` as well would make it 168,972 and fail. Today's Overview uses 139,978 B.
Emulated viewports only; no device or frame-time claim.

## Findings for the integration piece

- The budget rule counts every file a page references, so art direction (portrait and wide alternatives of one subject) is counted
  twice although a device fetches one. Either keep the set as above or count a `<picture>` as its largest alternative (a
  `tools/web_export.py` change, out of scope here).
- The portrait crops are second-generation WebP at 432 px: soft on a 3x phone. For production, add a 4:5 size to `tools/thumbs.py`
  `PACK` and cut from the original captures (`ship-3d`, `engineering` 1600×900: boxes ×1.667 give 720×900), which also records the
  model identity per file. That needs a site build for `thumbs.py capture`, not a model rebuild.
- `interior` in `thumbs.json` says "a person for scale"; the figure is not recognizable in either crop, so the Discover alt text
  above does not claim one.

## Reproduce

```
python3 work/wayfarer-discover-media/crops.py      # out/*.webp and media.json from web/thumbs/
node work/wayfarer-discover-media/shots.js         # shots/*.jpg and transfers.json from demo.html
```
