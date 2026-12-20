# Mobile visitor journey: integration and verification (#163, program #155)

| | |
| --- | --- |
| Kind | Study (integration check of the merged pieces #159-#162; the fixes it found are in the same change) |
| Status | ACTIVE until program #155 closes |
| Question | Do Discover, Explore and Science work as one site on phones and desktop, and did the program keep its loads and budgets? |
| Model base | main `c661112` plus this change, release `20261220-c661112-dirty`, geometry diff 0 (`pipeline --quick`); full site with the Godot package (`web --native`) |
| Open owner questions | none new (#155 keeps O2 and the AGENTS.md update) |

Evidence classes as in [../wayfarer-mobile-baseline/MATRIX.md](../wayfarer-mobile-baseline/MATRIX.md): **MEASURED** (bytes, counts), **EMU**
(Chromium device emulation, SwiftShader software WebGL; never a phone's behaviour or frame rate). Nothing here is a hardware or
deployment claim.

## What the integration changed

| Found on the combined build | Fix | Owner file |
| --- | --- | --- |
| Three evidence-mark vocabularies: Discover `ev-known`, Science `ev-phys` with its own colours, Explore `ev-established` with others | one set `ev ev-phys/model/target/open/fic`, colour and border style in `site.css`, pages keep only their chip shape; Explore's parts file uses the same keys | `web/site.css`, `web/index.html`, `web/simulations/science.css`, `web/explore/*`, `tools/explore_parts.py` |
| The phone title of the Science entry read "Simulations" | a destination page with areas is titled by the destination | `tools/wos.py place` |
| Science opened with the "New here?" journey strip above its five questions (repeated help, #157 P6) | strip removed from the entry; question 1 leads into journey step 1, which carries the strip | `tools/wos.py journey` |
| The earlier name "Explore Ship" in the play hub, launch notes, error text, Status experiences and the viewer's landmark | "Ship 3D", "Ship state" | `web/play/*`, `web/status/status.js`, `web/viewer/index.html` |
| At 320 px, Weakest links (29 px) and Breakthrough Lab (65 px) scrolled sideways: a filter select and one-line status chips | filters keep to the width; chips and code wrap below 360 px | `web/engineering/lab.css` |

## Verification (EMU)

`journey.mjs` on the served build: **47/47 PASS** ([results/journey.json](results/journey.json)).

- Journey Discover → Explore the ship (First look) → Inside (habitat launcher) → Science → Evidence and limits → a record → Back ×5 to
  Discover, at 320 × 568, 390 × 844, 844 × 390 (touch) and 1366 × 768: every step lands, no sideways scroll, no script error, no Godot
  file before Start. Sheets: [results/journey-phone-portrait.webp](results/journey-phone-portrait.webp),
  [narrow](results/journey-narrow-portrait.webp), [landscape](results/journey-phone-landscape.webp), [desktop](results/journey-desktop.webp).
- Direct entry to 17 pages (each destination, launchers, Ship state, Benchmark, simulations, records) at 320 px and in landscape: 200,
  fits, no engine.
- Legacy: `play/`, `play/#eva` and `play/#exterior` → `exterior/`, anchors and viewer hashes; shortcut letters g + s, r, a, y, m, o.
- Static fallback: without JavaScript every checked page keeps three destinations and its text; without WebGL First look shows its
  picture and all three ways on.
- Keyboard: Tab reaches Explore the ship 7th with a focus ring; Enter opens and Escape closes the sections sheet. Touch: the sheet opens
  by tap and Back closes it on the same page; shell and primary targets ≥ 44 px. Reduced motion: no running animation or smooth scroll.

`tools/explore_check.py`: **69/69 PASS** (pose transfer, parts sheet, Back, no-WebGL, 5 MB budget). `links.py`: 91 pages, 6,182 internal
links, 0 missing files or static fragments (`play/` is new in the count because this build has the Godot package; it stays reachable
only from old links). `capture.mjs` over 91 pages × 3 profiles: [results/PAGES.md](results/PAGES.md), [results/matrix.json](results/matrix.json),
sheets [results/portrait.webp](results/portrait.webp) and [results/landscape.webp](results/landscape.webp) (before:
[../wayfarer-mobile-baseline/results/portrait.webp](../wayfarer-mobile-baseline/results/portrait.webp)). Unit tests: 582 OK.

## Before (#157, main `489608d`) and after (MEASURED, wire = gzip as Pages serves it, cache off)

| | Before | After | Budget |
| --- | --- | --- | --- |
| Start code `index.html` + `site.css` + `wos.js` (raw) | 95,442 B | 70,014 B | 96,000 B |
| Start pictures (widest) | 139,978 B | 155,280 B | 160,000 B |
| Discover wire, phone portrait | 101 kB, 9 req | 142 kB, 8 req (the story's pictures) | — |
| First look wire, whole page (capture) | 4,981,222 B | 4,988,399 B (`explore_check` cold model path 4,987,571 B) | 5,000,000 B |
| Ship 3D wire | 7,125 kB | 7,120 kB | 12 MB raw |
| Interior / Exterior launcher wire | 29.6 / 29.2 kB | 27.7 / 27.3 kB, no engine before Start | — |
| Play package (Start) | REF ≈ 39 MB cold | 74.2 MB raw download record | 90 MB raw |
| Science entry, phone portrait | 110 kB, 7.5 screens | 96 kB, 9.7 screens (five questions, then 15 cards) | — |
| Ship state, phone portrait | 9.9 screens | 4.2 screens | — |
| Pages with tab rows out of view (portrait / landscape) | 89 / 83 | 0 / 0 | — |
| Advisory counter in the ship line | 90 pages | 0 | excluded by #155 |
| Shell share (portrait / landscape) | 13 % / 21 % | 14 % / 21 % | — |
| Pages scrolling sideways (390, 844, 1366 px) | 0 | 0 | 0 |
| Pages with script errors | 2 | 0 | — |
| Rendering, First look whole ship (SW) | 578 draw calls | 606 (the #161 part ID pass) | — |

## Not done here

- Physical phones: thumb reach, safe areas with a notch and home indicator, pinch and orbit feel, screen reader order (#145 procedure).
- Hardware frame and memory numbers: Status › Benchmark on a device (#145).
- Fusion Engineering's chapter and stage rows still scroll inside their strip on a phone (#157 P10, unchanged).
- The Godot experiences' own browser checks (walk, EVA, equivalence) run in CI on this change; deployment is the main push.

Rerun: build as `../wayfarer-mobile-baseline/NOTES.md` (add `--native --characters` for the play package), serve with
`lab/studies/device-diagnostics/serve.py`, then `node work/wayfarer-mobile-integration/journey.mjs --base <url> --out <dir>`.
