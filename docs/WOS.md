# Wayfarer Operating System (WOS)

The website is the interface of G.U. WAYFARER 001, not a site about it: one ship, one operating system, multiple devices.
This is the standard for the shell, the modules, the layout profiles, the data classes and the checks. Colour and components are in
`docs/WEB_IDENTITY.md`, rendering budgets in `docs/WEB_GRAPHICS.md`, the site as built in `web/README.md`. TODO section O tracks the
remaining phases.

## 1. Shell

Every page except the Godot launch page (`play/`, its own check contract until Phase 4) sits under one **ship line**, baked into the
HTML at build time by `tools/wos.py` from a single registry, so it works without JavaScript and never shifts the layout. Since #159
(program #155, owner direction 2026-12-20) the shell has **three destinations**, Discover, Explore and Science. Navigation has four
layers, each in one place:

| Layer | Where | What it holds |
| --- | --- | --- |
| Primary | the destinations bar (`<nav class="wos-nav" aria-label="Destinations">`) | Discover, Explore, Science & engineering (the Science destination, named for both its halves): one icon and a short name each, the current one marked with an amber edge and `aria-current` |
| Secondary | wide screens: the section row under the ship line (`<nav class="wos-sub">`); a phone: the sections sheet (`.wos-secs`) | Explore: First look, Ship 3D, Inside, Outside. Science: its areas (Simulations, Engineering, Ship state), then the current area's sections, in one row, never two |
| Contextual | the compact line on a phone (back arrow, page title); inside the workspace | the parent page and where you are; actions on the current object: viewer toolbars, simulation controls, a card's action |
| Utility | the `?` sheet at the end of the ship line | about the project, a link to Ship state, "Show the guidance again", then Keys and Diagnostics (station label, this screen's profile, System and release, Benchmark) behind their own disclosures |

| Part | What it holds |
| --- | --- |
| Vessel mark | G.U. WAYFARER 001; returns to Discover. On a phone it gives way to the back arrow and title below a destination's root |
| Back arrow, title | phone only: the parent page (a Science page → its area, an area → Science, a section → Explore) and the page's name |
| Sections sheet | phone only: every section of the destination (Science: grouped by area), the current one marked |
| Full screen | `app` pages (First look, Ship 3D): a button in the ship line hides the shell; one visible exit button (and `\`, Esc) returns |
| Station label | OPS Console, Engineering Workstation, Simulation Workstation, Personal Terminal: PROTOTYPE labels, in the `?` sheet's Diagnostics |
| Scenario chip | `SIM · <name>` or `SCENARIO · <name>` while a page runs one; a property of that page only; on a narrow screen it sits below the ship line |
| Breadcrumb | record and simulation pages on a wide screen: `Module › page`; the phone's back arrow and title replace it |

No count or alert sits in the ship line (#155): the ship state, advisories and their numbers live in Science › Ship state, one tap from
the `?` sheet. Pages mark where the shell goes with `<!--wos:bar-->`, and may place `<!--wos:state-->`, `<!--wos:advisories-->`,
`<!--wos:facts-->` (the Discover fact tiles), `<!--wos:sims-->` (the simulation cards), `<!--wos:value <item>-->` (one `wos.json`
value in running text, its class and status in the title; an unknown reads OPEN) and `<!--wos:thumb <name> [band|small]-->` (`small`:
the 480 px picture at any density). `web_export.verify_site` requires exactly one ship line per page and no unreplaced marker, and the
bake refuses a page whose destinations bar does not hold the three destinations with exactly one current.

`web/wos.js` (classic script, deferred) adds behaviour only: `g` then o (Discover), e (Explore), m (Simulations), n (Engineering) or t
(Ship state) opens it (the old letters s, a, r, y still work; the shortcuts are the links in the `?` sheet's Keys), `\` toggles full
screen, Esc closes any open sheet or leaves full screen, and only one ship-line sheet is open at a time. An open sheet is a history
entry: browser Back closes it before it leaves the page, and a link inside it leaves that entry first, so Back from the next page
returns to this one. `data-wos-toggle="<id>"` buttons open and close panels; guidance strips are dismissed per strip. Both are
remembered in one `localStorage` key (`wos.v1`, presentation only). `window.wos.scenario({label, class})` sets the scenario chip.
Every page works without it: the sheets are `<details>`, the back arrow is a link.

## 2. Destinations

Primary navigation follows what a visitor wants to do, not how the files are organized. Every URL of the earlier shells stays where
it is; only the grouping in `tools/wos.py` `MODULES` (and Science's `SCIENCE_AREAS`) changed.

| Destination | Intention | Sections (secondary) | Pages |
| --- | --- | --- | --- |
| Discover | wonder: what is this ship | — | `/` |
| Explore | explore the spacecraft | First look, Ship 3D, Inside, Outside | `explore/` (the entry), `viewer/`, `interior/`, `exterior/`, `play/` |
| Science | evidence: what holds, what breaks, how we know | areas Simulations (`simulations/` and the 15 simulation pages under `engineering/<sim>/`), Engineering (Summary, Baseline, Weakest links, Ship evolution, Vertex drive, Open problems, Lab records) and Ship state (Ship state, Advisories, System, Benchmark) | `simulations/` (the entry: five questions, then all simulations), `engineering/…`, `status/`, `status/benchmark/` |

A new simulation, visualization, subsystem view or experience joins a destination (a Science area) in `tools/wos.py` (a simulation
also `SIMS`); it is never an isolated page with its own navigation. A destination needs existing functionality: no empty ones.

**Ownership (#155).** The shell is one owner's: `tools/wos.py` (registry, ship line, bake), `web/wos.js`, the shell and token parts of
`web/site.css` and `tools/web_identity.py`. Page-local styling and checks stay with each destination: Discover in `web/index.html` and
the marked "Discover page" section at the end of `site.css` (it must stay in the start page's three files; a separate stylesheet would
add a request), Explore in `web/explore/`, `web/viewer/`, `web/interior/`, `web/exterior/` and `web/play/` with `tools/explore_check.py`
and the `web_check` viewer and play parts, Science in `web/simulations/`, `web/status/`, `web/engineering/*` and `tools/story*.py` with
the `web_check` pages part. A destination's page styles never restyle the shell's classes (`.wos-*`); a shell change that a page needs
goes to the shell's owner.

**Science entry (#160).** `simulations/` opens with five questions (propulsion, gravity, dust, heat, what still does not work). Each is a
picture, the question with its evidence marks, one sentence, one experiment (the action) and "Evidence and limits" behind a disclosure:
one row per claim, led by its mark and linked to its record. The marks are glyph and word, never colour alone (#158): ● Physics
(established science), ◐ Model (our calculation or simulation result), ◇ Target (a design target, not a capability), ○ Open
(unresolved), ✦ Fiction (a declared assumption beyond today's engineering); they sit beside the data classes and canon statuses, never
instead of them. Every simulation card stays listed below (`#all`). Ship state (`status/`) reads as rows on a narrow screen with each
record's source and basis one tap away, and the release record and browser probe behind one disclosure (`web/status/status.css`).

**Engineering entry.** `engineering/` opens with the ship in five pictures (`tools/story_how.py`): the whole ship, the push, the heat, the trip and
the turning rings. The push and the heat link to the engine page `engineering/vertex/anatomy/` (`tools/story_engine.py`), where the ten part groups
are labelled on a picture of the model's own engine geometry, drawn at build time (`tools/engine_picture.py`); three.js and the geometry load only
when a visitor asks to turn it. The label points on the whole ship are places in the `ship-side` thumbnail, so a new capture keeps its framing.

**Finding things.** Discover shows what a visitor can enter first (walk inside, go outside, fly the ship, Luna Yard, film sets), then the ride, the
world and the background. The simulations stand in four groups (`wos.SIM_GROUPS`); the section row shows the group of the open page, the sheet all of
them. `tools/story_related.py` links every study with its simulations and its neighbours; a new record joins a subject there.

**Visitor words.** Outside a closed Source fold a page carries plain words and the five marks only. `tools/visitor_words.py` rewrites the built
pages and fails the site build on a code name, record number, canon, owner or working-status word, a capital G for gravity, or an SVG that does not open.
A Source fold is marked *For the team*.

## 3. Layout profiles

Width, height, orientation and pointer choose the profile; never the feature set, never the user agent.

| Profile | Screen | Shell |
| --- | --- | --- |
| Workstation | 1100 px wide or more | ship line on top: vessel mark, the three destinations, scenario chip, `?`; the section row under it |
| Compact | 700 to 1099 px | same, the vessel name dropped under 900 px |
| Personal terminal | under 700 px wide, or under 500 px high | top: back arrow and title (the vessel mark at a destination's root), sections, `?`; the destinations in a 64 px bottom bar (a 76 px left rail on a short landscape screen); sheets rise from the bottom above the bar (dock right, at most 45 % of the width, in landscape) over a dimmed page |

Coarse pointers get 44 px targets in the shell on every profile (48 px on a terminal). The shell takes 14 % of a 390 × 844 portrait
screen and the rail 76 px of a landscape one. `body.wos[data-kind]` names the workspace kind:

- `app` (Ship, First look): the canvas fills the workspace below the ship line; panels overlay it inside the workspace, never `position: fixed`
  to the window. Picking uses the canvas rectangle. Full screen hides the shell.
- `overview` (Discover, Simulations): a band and card grids that use the width; the page scrolls; one column of horizontal cards on a
  terminal.
- `launch` (Interior, Exterior): the picture, one line, a "Try this" strip, the start panel; Controls and About behind disclosures. Go outside
  has two pictures side by side, the spacewalk and the helm, each with its own starts (`web/exterior/ways.css`).
- `sim` (Fusion Ignition, Ignition, Dust, The Burn, Human limits): on a workstation the width limit goes, the stage takes the remaining height and the side panel docks right;
  on a terminal the stage is sticky (about 46 % of the height) and every control scrolls beneath it. No control is hidden at any size.
  Every simulation page has one layout (`tools/story_sim.py`, `web/engineering/sim.css`): a title line, the simulation on the first screen, the
  text and the labels below it. Text that changes while it runs has a box of fixed height, so the picture and the controls stay where they are.
- `record` (Status, Engineering): long reading pages keep a reading width and scroll. The ship-state table reads as rows on a terminal
  (name and value, then class and status).

## 4. Data classes

| Class | Mark | Where it lives |
| --- | --- | --- |
| Specification | `SPEC` | `data/wayfarer_3d.toml` with status and `source_ref` |
| Nominal operating condition | `NOM` | the reference configuration (COAST) of the same data |
| Simulation state | `SIM` | the running module only, never written to the shell or another module |
| Scenario state | `SCENARIO` | the running module only (training, failure scenarios) |
| Illustrative | `EXAMPLE` | labelled where it is shown |

The shell shows only values from `wos.json`, generated by `tools/wos.py` from the parameters through the shared formulas
(`spec.load`, `habitat_ring.floor_gravity_g`) with their canon status and source reference; every `source_ref` must exist in
`data/source_map.toml`. An unknown is shown as OPEN, never as a number. There is no mission clock, bus health or consumables line
until canon gives one (no fabricated telemetry).

## 5. Checks and preview

- Candidate review (EC-6): a branch build is never released; its Explore line says CANDIDATE, and the run summary links one
  self-contained HTML file of that revision's ship (`tools/candidate_review.py`) that names its revision and model identity beside
  main's. It is a review copy outside the shell and outside Pages.

- `python3 tools/wos.py --out runs/wos-preview`: the site without Blender (web files, the Engineering pages, the bake); about 20 s.
- `python3 tools/workflow.py web`: the full site; `web_export` bakes the shell, writes `wos.json`, fails on registry problems and checks
  the start budget (96 kB raw for `index.html`, `site.css` and `wos.js`, accepted by the owner on 2026-11-21; 93.1 kB at the squash,
  65.8 kB after #159 retired the lunar scene and the ship-state sheet from every page).
- `web_export` also counts the Overview's pictures apart from its code (`START_IMAGE_BUDGET`, 160 kB at the widest size each srcset
  can pick) and checks that every `thumbs/*.webp` a page names exists.
- `tools/web_check.py` (main part): start page loads only `index.html`, `site.css`, `wos.js`, `release.json` and `thumbs/*.webp`; the
  vessel mark returns to the Overview; viewer picks use the canvas rectangle.
- The viewport matrix (ultrawide 2560 × 1080, desktop 1920 × 1080, laptop 1366 × 768, tablet 1180 × 820 and 820 × 1180, phone
  390 × 844 and 844 × 390): no horizontal overflow, the ship line in view, all three destinations reachable, the same controls on every
  profile, 44 px shell targets with touch. It and an axe-core WCAG 2.1 A/AA pass ran by hand in Phase 1 (no violations on the
  Overview, System, Records, Dust and Aboard pages at 1366 × 768 and 390 × 844); WOS-2 in TODO O makes both a `web_check` part.

## 6. First visit and visual hierarchy

The guiding principle is **show first, explain progressively, let people explore**. One interface serves a first-time visitor and a
technical user; nothing is gated by experience level.

- **Discover** is the entry (#162), one scroll story: (A) a real model picture under the ship line (the bow half cut to 4:5 on an
  upright phone, the 3:1 side view elsewhere), the ship's name with "IGNITION · fictional spacecraft", one hook, "Explore the ship" as
  the one primary action (opening First look) and "How we know" into Science; under it the 60-second ride (`web/ride/`, `tools/ride_film.py`: along the
  ship outside, through the dock, the trunk, the drum and the tube onto the deck, the garden, the engines at ignition; every frame drawn by
  the walk's own scenes; muted, it starts when it is in view, never with reduced motion or data saving); (B) three chapters, each a picture, one sentence, its
  evidence marks and one way on: the 0.016 c return as a design target (into the fusion simulation), life aboard (two pictures of the game's
  characters, the newcomer and the instructor in their outfits inside ring A and the suited instructor with the companion drone on the
  hull, from `discover_preview.py`; a picture opens its experience at once when the release has the play package and the browser has
  WebGL 2, otherwise its launcher; Walk inside and Go outside keep the launcher with its download note, or "Not in this release" from
  `release.json`) and inside the hull (into Science and the open problems);
  (C) the fact tiles from `wos.json` with the status and source table behind "Status and sources"; (D) a short IGNITION introduction in
  the fiction colour, with no universe link until a verified destination exists; (E) what the project is, the labels, and the release
  line with the Densho credit in the footer. Values in the text come from `<!--wos:value-->`; nothing on the page creates a graphics
  context or loads an engine or model. Evidence marks pair a glyph with a word, never colour alone: ● established physics, ◐ modeled
  result, ◇ design target, ○ unresolved, ✦ fictional. Discover, Explore and Science share one set: the classes `ev ev-phys`, `ev-model`,
  `ev-target`, `ev-open`, `ev-fic` take their colour and border style from `site.css`. Records keep their finer words (SPECULATIVE, CALCULATED
  and so on) in the chips `st`, `cls`, `cl` and `bt`; `tools/marks.py` is the one table that says which public mark each word belongs to
  and generates the stylesheet's part, so the mark stands in front of every such chip. A label opens a short note on a click, and
  `labels/` explains them all; every simulation and record page has the key line in its header.
- **Names**: a simulation has one name, in `SIMS` of `tools/wos.py`; headings, tab titles, cards, tabs and links read it (`SIM_NAME`, or
  `<!--wos:sim <slug>-->` in a page).
- **Narrow screens**: a table wider than its place becomes one card per row, a long one with its first rows and a button for the
  rest; one with several header rows keeps its columns and says "Swipe sideways for more", as a wide diagram does (`web/wos.js`). No text is under 12 px and touch targets are 44 px,
  links inside a sentence excepted.
- **News** (`news/`, `news.json`) is how a visitor follows the project: dated entries and an Atom feed (`feed.xml`), no sign-up. Add an entry
  when a landed change is worth a visitor's return.
- **Hierarchy** on every page, in this order: where am I (module tab, h1), the main action (one `.button`), supporting actions (links,
  secondary buttons), context (one lead line), detail (tables, panels, disclosures), metadata (status chips, release line). Hierarchy
  comes from size, weight, spacing, grouping and pictures, not from smaller text. A card's text is one sentence.
- **Progressive disclosure** has three conceptual levels: discovery (a picture and one sentence), exploration (the model, the
  simulation, the diagram) and engineering (parameters, constraints, open problems, sources). Level 3 is always one click away: the
  Engineering module, "Status and sources", a record link from a result.
- **Guidance** is contextual and optional: one-line `.wos-guide` strips ("New here?", "Try this", what a simulation shows) that close
  with "Got it" and come back from the `?` sheet; the 3D viewer shows its controls ("Drag to turn · right-drag to move · scroll to zoom · click a part", or
  the touch form) until the first touch. No wizard, modal tour or mandatory tutorial. An experience missing from a build says so on its
  card and its launch page.
- **The journey** is the one guided path (`JOURNEY` in `tools/wos.py`): a one-line strip under the section row on each of its pages
  with the step, the step before and after and the visited steps, closed with "Hide" like any guidance and never a second
  navigation. A new step is an existing module page added to that list; the visited marks are kept by page (`data-j`), so a new step
  never shifts them. The Science entry carries no journey strip: its first question leads into the journey's first step.
- **One set of 3D controls** (`web/viewer/view-controls.js`): every 3D page answers the same input: First look, Ship 3D, Build, Compare, Three
  ships, the fusion drive, The Burn's body, the engine view, Dust impacts and What breaks at start-up. A drag turns, a right drag or two fingers move, the wheel or a pinch zooms within limits,
  a double click goes to that spot; arrow keys turn, Shift with an arrow key moves, + and − zoom, Esc lets go of a part, Home shows the
  whole. The Turn and Move buttons choose what a drag does, Reset stands beside them, and `showHelp` writes the help line. A page supplies
  its subject (`bounds`, `whole`, `letGo`) and never handles these keys itself. The turning point stays inside the subject's outline.
- **Section row** (wide screens): when tabs do not fit, the hidden side fades out and an arrow button scrolls the row (mouse users
  have no sideways wheel); the current tab is centred. Anchor jumps land below the sticky ship line and row (`scroll-padding`), and
  nothing in the workspace sits under the bottom bar or side rail on a terminal. On a terminal the row is the sections sheet.
- **One page width**: every scrolling page except Discover, whose picture band uses the full width, (overviews, records, start pages) sets its content on the
  same 1080 px column with the same left edge, header first (breadcrumb, title, one lead line). A breadcrumb never repeats its own page.
- **Start pages** (`interior/`, `exterior/`): the picture, then start buttons of one size with a gap between them; on a phone held
  sideways the picture takes at most half the height beside the buttons.
- **Wayfinding**: the marked destination, the section row or the phone's back arrow and title, the page title and a breadcrumb on
  record and simulation pages on a wide screen say where you are; every launch page offers the other experiences; the vessel mark
  returns to Discover.

## 7. Pictures and icons

- **Thumbnails** are the project's own imagery only: viewer frames, Blender renders from the saved assets, simulation frames and
  existing study figures (`tools/thumbs.py render | sets | capture | pack`). They are committed WebP files in `web/thumbs/` with
  `thumbs.json` recording source, crop and bytes, so the site build needs neither Blender nor a browser. Cards are 16:9 at 480 and
  960 px, the Overview band 3:1 at 960 and 1920 px; every `<img>` has `width`, `height`, `srcset`, alt text and `loading="lazy"`
  except the band, which is preloaded, and the pictures a visitor sees first (`eager` on a card, `launch` on a start page). A tiny
  blurred stand-in from `stand-ins.json` (`thumbs.py pack` writes it) fills the frame until the picture is there. A thumbnail is a
  picture, never a running simulation.
- **Pictures drawn by the Godot scenes** come from a DOCKED export that holds `characters/` (`tools/godot_frames.py`): the ride
  (`ride_film.py`), the ten spacewalk stops on Spacewalk's start page (`stop_cards.py`), the film sets on Explore › Sets (`thumbs.py sets`)
  and, on Ship state, the ship in Blender, Godot and the viewer side by side under the one `[look.hero]` record (`hero_sheet.py`).
- **One picture recipe** (the Fiji Drive picture is the model for it). Every card shows one clear subject that fills 60 to 85 % of the
  width, whole or cut on purpose, a little below the middle so that the class chip at the bottom left covers nothing. The ground is the
  site's near-black `--bg`, without a grid, a horizon line or a light background. The ship has the exterior look: the same materials,
  one warm key light from the upper right, a cool rim, no flat grey. No words, numbers, panels, buttons or caption from the screen: a
  capture hides the interface first. Two cards never open on the same view. A chart is drawn only where the subject is a limit
  (Human limits), as thick lines on the same ground without axis text. The views:

  | Picture | Subject and view | Crop |
  | --- | --- | --- |
  | `first-look` | from low beside the bow, direction (0.95, 0.2, 0.5): the Bow Shield close, the ship running back | whole ship, bow at the right |
  | `ship-3d` | the whole ship from three-quarter view, Standard style | whole ship, 80 % of the width |
  | `exterior` | the two habitat rings from outside with the tank farm behind them | the rings fill the height |
  | `interior` | the garden in ring A, the whole room (the walk's Set view) | the lit shelves, the doorway beside them |
  | `engineering` | the whole ship from three-quarter view, Subsystems style | as `ship-3d`, mirrored by the camera, not the picture |
  | `sim-fusion-ignition`, `sim-fusion` | the burn and the coils; the energy paths leaving one burst | the light source at the centre |
  | `sim-fiji` | the engine cut open with the energy flow | unchanged, the reference |
  | `sim-ignition` | one engine with the failed part glowing | the engine only |
  | `sim-dust`, `sim-protection` | one grain hitting the outer plate; the whole ship behind its shields under dust | the impact; the ship |
  | `sim-mission` | the ship small with the leg's path behind it, burning engine first | the ship at the left third |
  | `sim-burn`, `sim-human-g`, `sim-flight` | the chest at 6 G; the envelope curve; the view from the couch | one body, one curve, one window |
  | `sim-fortress`, `sim-first-ignition` | the three ships side by side; the running engine from behind | the ships; the engine |
  | `sim-build`, `sim-compare`, `sim-lab` | the half-built ship; two engines side by side; one engine concept | ship look, no line drawing |
- Each thumbnail carries a **class chip**: `MODEL` (a frame of the REP_PROXY ship), `SIM` (a simulation frame), `SCHEMATIC` (a diagram)
  or `ILLUSTRATIVE` (anything not a representation of the model). Update the pictures when the ship or a simulation changes visibly.
  A `MODEL` picture records the model identity it was made from (`tools/model_identity.py`: the geometry baseline and its digest);
  a main build fails while one shows another model, unless its `thumbs.json` record names the configuration it shows
  (`model.historical`), which its chip then says.
- **Icons** are one family in `tools/wos.py` `ICONS`: a 24 px grid, 1.75 px stroke, round caps, `currentColor`, no fill. One meaning
  per icon across the site: destinations and pages (overview, explore the compass, look the eye for First look, model3d the cube for
  Ship 3D, interior, eva, sim, engineering, status, records, help), the ship and its facts (ship, length, speed, mission the path to a
  star, crew, habitat, thermal, power, propulsion, navigation, shield), simulations (atom, flame, flight, body, build, compare, lab) and
  controls (alert, settings, info, lock, arrow, close, back, sections, expand). Two pages on one subject may share its icon; two
  subjects never do. An icon always sits next to its word, or carries an accessible
  name where space removes the word (the phone bar keeps both).

## 8. Principles

Owner-approved baseline (2026-11-21), with the three-destination navigation and the near-black, amber and cyan identity of program
#155 (owner direction 2026-12-20): the navigation, visual hierarchy, first visit, mobile presentation and identity described here.
Future work extends it and keeps: complete functional parity across desktop, tablet and phone; visual-first discovery with concise
explanations and meaningful pictures; the most useful workspace for simulations, engineering and exploration; specification, nominal
condition and simulated state kept apart; large assets loaded only when asked for, with loading monitored; consistent navigation,
contextual guidance and progressive disclosure. A budget increase needs a measured investigation and a justification.

- One shell, one registry, one implementation of each simulation and calculation for every profile.
- The viewport is the workstation for `app` and `sim` workspaces: no hero, bezel, casing or max-width; overview pages use the width.
- Function makes the look: colour carries state and hierarchy through the generated tokens; no decorative hardware, glow, scan lines or
  controls without a function.
- Light: vanilla CSS and one script, heavy modules on demand, the budgets of `tools/web_export.py` and `docs/WEB_GRAPHICS.md`.
