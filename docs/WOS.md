# Wayfarer Operating System (WOS)

The website is the interface of G.U. WAYFARER 001, not a site about it: one ship, one operating system, multiple devices.
This is the standard for the shell, the modules, the layout profiles, the data classes and the checks. Colour and components are in
`docs/WEB_IDENTITY.md`, rendering budgets in `docs/WEB_GRAPHICS.md`, the site as built in `web/README.md`. TODO section O tracks the
remaining phases.

## 1. Shell

Every page except the Godot launch page (`play/`, its own check contract until Phase 4) sits under one **ship line**, baked into the
HTML at build time by `tools/wos.py` from a single registry, so it works without JavaScript and never shifts the layout. Issue 84
(2026-12-27) gave it one row of destinations; since Equipment joined them (owner 2026-12-31) there are **four**: Ship, Experience, Equipment and Engineering:

| Layer | Where | What it holds |
| --- | --- | --- |
| Primary | the destinations bar (`<nav class="wos-nav" aria-label="Destinations">`), on every page but the home page, whose four buttons are the same choice | Ship, Experience, Equipment, Engineering: one icon and a short name each, the current one marked with an amber edge and `aria-current` |
| Pages of a destination | one button, "More in …" (`.wos-secs`), the same on every screen; there is no second row | Experience: Inside, Outside, Sets. Engineering: its areas (questions and experiments, Engineering, Ship state) with their sections, the current page marked |
| Contextual | the ship line (back arrow, on a phone the page title); inside the workspace | the parent page and where you are; actions on the current object |
| Utility | the `?` sheet at the end of the ship line | About, News, How sure is this?, About this site, "Show the guidance again", then Keys behind a disclosure |

| Part | What it holds |
| --- | --- |
| Vessel mark | G.U. WAYFARER 001; returns home. On a phone it gives way to the back arrow and title below a destination's root |
| Full screen | `app` pages (Ship, Ship 3D): a button in the ship line hides the shell; one visible exit button (and `\`, Esc) returns |
| Scenario chip | `SIM · <name>` or `SCENARIO · <name>` while a page runs one; a property of that page only; on a narrow screen it sits below the ship line |

No count or alert sits in the ship line (#155): the ship state, advisories and their numbers are a section of Engineering and the page
`status/`. Pages mark where the shell goes with `<!--wos:bar-->`, and may place `<!--wos:scene <name> [eager]-->` (a picture that fills
one screen), `<!--wos:state-->`, `<!--wos:advisories-->`, `<!--wos:facts-->` (the ship in numbers, on About), `<!--wos:sims-->` (the
simulation cards), `<!--wos:key-->` (the one link "How sure is this?"), `<!--wos:value <item>-->` (one `wos.json`
value in running text, its class and status in the title; an unknown reads "not decided yet") and `<!--wos:thumb <name> [band|small]-->` (`small`:
the 480 px picture at any density) and `<!--wos:icon <name>-->` (one icon of the family). `web_export.verify_site` requires exactly one ship line per page and no unreplaced marker, and the
bake refuses a destinations bar that does not hold every destination of the registry with the page's own marked.

`web/wos.js` (classic script, deferred) adds behaviour only: `g` and a letter opens a destination or an Engineering area (the old letters still work; the shortcuts are the links in the `?` sheet's Keys), `\` toggles full
screen, Esc closes any open sheet or leaves full screen, and only one ship-line sheet is open at a time. An open sheet is a history
entry: browser Back closes it before it leaves the page, and a link inside it leaves that entry first, so Back from the next page
returns to this one. `data-wos-toggle="<id>"` buttons open and close panels; guidance strips are dismissed per strip. Both are
remembered in one `localStorage` key (`wos.v1`, presentation only). `window.wos.scenario({label, class})` sets the scenario chip.
Every page works without it: the sheets are `<details>`, the back arrow is a link.

**Controls over a picture that moves** carry `data-wos-fade` (Ship, Ship 3D): once the view has been used they fade after 3.5 s without a
movement, touch or key, and any of these brings them back; never while the keyboard focus or the pointer is on one, or while a panel is
open. The game does the same (`godot/scripts/controls/resting_controls.gd`, and Exit in `web/play/shell.html`): its Controls, Sound and
Set view buttons fade out, its touch buttons to a trace after 8 s, so that a thumb still finds them.

**What can be used** in the walk and the spacewalk carries one kind of mark (`godot/scripts/guide/`, owner 2026-12-31): a blue dot on up to
six things in sight, the icon and name of the one the visitor looks at, a yellow ring round the thing Use works now, and an empty dot
once it was tried. `WfThingsAboard` and `WfThingsOutside` are the one list of such things; it is gathered from what the scenes already
offer, so a new machine, room, learning point, crew member or stop gets its mark by being there. The marks rest while the visitor reads,
talks, looks at a map or has turned the guide off. Doors, the rings' openings and the next stop keep their own signs; the helm has none, because everything there is a button.

## 2. Destinations

Primary navigation follows what a visitor wants to do, not how the files are organized. Every URL of the earlier shells stays where
it is; only the grouping in `tools/wos.py` `MODULES` (and Engineering's `ENGINEERING_AREAS`) changed.

| Destination | Intention | Pages |
| --- | --- | --- |
| Home | the ship in one picture, its name, one sentence, four buttons | `/`; the world, the route and the numbers are on `about/` |
| Ship | look at the spacecraft | `explore/` (the entry: the light 3D ship, Parts and Tools), `viewer/` (every engineering tool, reached through Tools at the same view) |
| Experience | be aboard | `experience/` (the entry; its buttons start the three games at once, after a word on the download the first time), `interior/`, `exterior/`, `helm/` (one start page a game: the other starts, the missions, the help), `sets/` (the rooms), `play/` |
| Equipment | meet the machines | `equipment/`: every drone and robot of the ship as a card, a filter by task, and one window a machine (its address is `#<name>`) with its jobs, facts and a 3D model that plays each job on request; the cards share the first screen's height, so every machine shows without scrolling |
| Engineering | what holds, what breaks, how we know | `engineering/` (the entry: the ship with five named parts), `simulations/` (five questions with a picture, then all of them) and the simulation pages under `engineering/<sim>/`, `engineering/research/` (the way to the records, `status/`, `status/benchmark/`) |

A new simulation, visualization, subsystem view or experience joins a destination (an Engineering area) in `tools/wos.py` (a simulation
also `SIMS`); it is never an isolated page with its own navigation. A destination needs existing functionality: no empty ones.

**Ownership (#155).** The shell is one owner's: `tools/wos.py` (registry, ship line, bake), `web/wos.js`, the shell and token parts of
`web/site.css` and `tools/web_identity.py`. Page-local styling and checks stay with each destination: Home and the scenes in `site.css`
(the start page may load no other stylesheet), Ship in `web/explore/` and `web/viewer/` with `tools/explore_check.py`, Experience in
`web/experience/`, `web/interior/`, `web/exterior/`, `web/helm/`, `web/sets/` and `web/play/` with the `web_check` play parts, Engineering in
`web/simulations/`, `web/status/`, `web/engineering/*` and `tools/story*.py` with the `web_check` pages part. A destination's page styles never restyle the shell's classes (`.wos-*`); a shell change that a page needs
goes to the shell's owner.

**Drawings of parts.** Every part of the ship has one small drawing that shows what it is and does (`tools/part_drawings.py`; the side sheet of
the Ship page, and `engineering/parts/` for the parts no experiment explains). One idea per drawing, two to four numbered steps with a few words
each, side view with the bow to the right. Shapes, places and counts of the ship come from the geometry modules; people, grains, light and heat
are signs, and the page says that it is not to scale. One colour means one thing in all of them (`COLOURS`: orange heat, light blue front
layers, green push). Movement plays once when the drawing opens and rests as the complete still picture; "Play again" repeats it, and reduced
motion shows the still at once. A drawing that shows fiction says so inside the picture (`FICTION`). The first link of a part leads to the deeper
explanation of the same part. On a phone the drawing, its steps and the main button are visible without scrolling.

**Questions.** `simulations/` holds five questions (propulsion, gravity, dust, heat, what still does not work), one per screen: a
picture, the question, one sentence, one experiment (the action). "What we know, and how sure it is" lies closed under each:
one row per claim, led by its mark and linked to its record. The marks are glyph and word, never colour alone (#158): ● Physics
(established science), ◐ Model (our calculation or simulation result), ◇ Target (a design target, not a capability), ○ Open
(unresolved), ✦ Fiction (a declared assumption beyond today's engineering); they sit beside the data classes and canon statuses, never
instead of them. Every simulation card stays listed in a closed fold (`#all`). Ship state (`status/`) reads as rows on a narrow screen with each
record's source and basis one tap away, and the release record and browser probe behind one disclosure (`web/status/status.css`).

**Engineering entry.** `engineering/` opens with the whole ship and five named parts (`tools/story_how.py`): engines, radiators, turning rings, tanks
and shield. A click on a name opens that part's picture, words and values in its place (`:target`, so it works without a script and has an address);
nothing else shows until then. The ship today, Ship state, the open problems and the records lie in closed folds below. The push and the heat link to the engine page `engineering/vertex/anatomy/` (`tools/story_engine.py`), where the ten part groups
are labelled on a picture of the model's own engine geometry, drawn at build time (`tools/engine_picture.py`); three.js and the geometry load only
when a visitor asks to turn it. The label points on the whole ship are places in the `ship-side` thumbnail, so a new capture keeps its framing.

**Finding things.** The simulations stand in four groups (`wos.SIM_GROUPS`); the sheet of Engineering names the groups, not every page. `tools/story_related.py` links every study with its simulations and its neighbours; a new record joins a subject there.

**Visitor words.** Outside a closed Source fold a page carries plain words and the five marks only. `tools/visitor_words.py` rewrites the built
pages and fails the site build on a code name, record number, canon, owner or working-status word, a capital G for gravity, or an SVG that does not open.
A Source fold is marked *For the team*.

## 3. Layout profiles

Width, height, orientation and pointer choose the profile; never the feature set, never the user agent.

| Profile | Screen | Shell |
| --- | --- | --- |
| Workstation | 1100 px wide or more | one ship line on top: vessel mark, the four destinations, scenario chip, the pages of the destination, `?` |
| Compact | 700 to 1099 px | same, the vessel name dropped under 900 px |
| Personal terminal | under 700 px wide, or under 500 px high | top: back arrow and title (the vessel mark at a destination's root), the pages of the destination, `?`; the destinations in a 64 px bottom bar (a 76 px left rail on a short landscape screen); sheets rise from the bottom above the bar (dock right, at most 45 % of the width, in landscape) over a dimmed page |

Coarse pointers get 44 px targets in the shell on every profile (48 px on a terminal). The shell takes 14 % of a 390 × 844 portrait
screen and the rail 76 px of a landscape one. `body.wos[data-kind]` names the workspace kind:

- `app` (Ship, Ship 3D): the canvas fills the workspace below the ship line; panels overlay it inside the workspace, never `position: fixed`
  to the window. Picking uses the canvas rectangle. Full screen hides the shell.
- `home`: the picture fills the screen, nothing scrolls.
- `scenes` (Experience, Inside, Outside, Sets): one picture per screen (`.scene`), with a heading, one sentence and one
  button. Experience is a wall instead (`.wall`, owner 2026-12-31): its six experiences stand on the first screen as picture cards, three
  by two on a wide or a short screen, two by three on an upright one (All questions uses the same wall), and the whole card is the link; a phone card leaves out the sentence and grows to the
  full workspace while it asks about the download. On every scenes page what the page knows more about lies in closed folds (`.more`) below. A picture there carries no class chip, since the visitor has not chosen anything yet.
- Equipment (`web/equipment/`) is baked from `MACHINES` in `tools/equipment_cards.py` through `<!--wos:equipment-->`: a machine joins with one entry, its
  picture (`presentation/drone_preview.py --views cards`, packed by `tools/equipment_cards.py <dir>`) and its model (`export/equipment_gltf.py`, 40 to 320 kB,
  loaded only when someone turns the machine or plays a job). The transport drone is drawn by the game, so
  `godot/scripts/review/equipment_models.gd` writes it first and both tools take that file with `--transport`. Counts and sizes come from `[drones]`, the robots' geometry, `data/eva_drone.toml` and `data/eva_ops.toml`; the page is written in plain words.
- `sim` (Fusion Ignition, Ignition, Dust, The Burn, Human limits): on a workstation the width limit goes and the side panel docks right; the stage gives up height
  for the controls that run it (section 10). No control is hidden at any size.
  A simulation page opens with its question and steps (section 9); this layout is its full lab.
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
- `web_export` also counts the home page's pictures apart from its code (`START_IMAGE_BUDGET`, 160 kB at the widest size each srcset
  can pick) and checks that every `thumbs/*.webp` a page names exists.
- `tools/web_check.py` (main part): start page loads only `index.html`, `site.css`, `wos.js`, `release.json` and `thumbs/*.webp`; the
  vessel mark returns home; viewer picks use the canvas rectangle.
- The viewport matrix (ultrawide 2560 × 1080, desktop 1920 × 1080, laptop 1366 × 768, tablet 1180 × 820 and 820 × 1180, phone
  390 × 844 and 844 × 390): no horizontal overflow, the ship line in view, all four destinations reachable, the same controls on every
  profile, 44 px shell targets with touch. It and an axe-core WCAG 2.1 A/AA pass ran by hand in Phase 1 (no violations on the
  Overview, System, Records, Dust and Aboard pages at 1366 × 768 and 390 × 844); WOS-2 in TODO O makes both a `web_check` part.

## 6. First visit and visual hierarchy

The guiding principle is **show first, explain progressively, let people explore**. One interface serves a first-time visitor and a
technical user; nothing is gated by experience level.

- **Three levels** (issue 84): *see* (one large picture, one short sentence, one main button), *choose* (a name, two or three
  sentences, one thing to try), *go deeper* (numbers, evidence, limits, labels, records). A main page shows the first level; no label,
  table or evidence stands before the visitor has chosen something. Nothing is dropped: it opens on demand.
- **Home** is one still picture of the whole ship (`src/wayfarer/presentation/home_picture.py`; a wide and an upright one), the name, one
  sentence, the buttons Ship, Experience and Engineering, and About. It creates no graphics context and loads no model. **Ignite** (owner
  2026-12-30) loads and plays a film of the same view on request only: the engines start, the hot radiator panels light up from the engine
  end and hold their glow until **Shut down**, then cool back to the still picture (`web/ignition/`, one wide and one upright film from
  `tools/home_ignition_film.sh`). Colours are grey bodies at the model's temperatures; the times are compressed (OPEN). With reduced motion
  the button shows the glowing picture without the film's movement. Old anchors of the
  earlier scroll story lead to the page that holds the subject now (`MOVED_TO` in `web/index.html`).
- **About** holds the world, the route and the ship in numbers; the last card of **Experience** opens the one-minute ride film (`web/ride/`) over the page, on request only.
- **Marks.** Evidence marks pair a glyph with a word, never colour alone: ● established physics, ◐ modeled
  result, ◇ design target, ○ unresolved, ✦ fictional. Every page shares one set: the classes `ev ev-phys`, `ev-model`,
  `ev-target`, `ev-open`, `ev-fic` take their colour and border style from `site.css`. Records keep their finer words (SPECULATIVE, CALCULATED
  and so on) in the chips `st`, `cls`, `cl` and `bt`; `tools/marks.py` is the one table that says which public mark each word belongs to
  and generates the stylesheet's part, so the mark stands in front of every such chip. A label opens a short note on a click, and
  `labels/` explains them all; simulation and record pages have the one link "How sure is this?" in their header, which opens the five marks.
  A fictional assumption stays marked ✦ where it is stated.
- **Names**: a simulation has one name, the question it asks, in `SIMS` of `tools/wos.py`; headings, tab titles, cards, tabs and links read it (`SIM_NAME`, or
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
- **The journey** is the one guided path (`JOURNEY` in `tools/wos.py`): a one-line strip under the ship line on each of its pages
  with the step, the step before and after and the visited steps, closed with "Hide" like any guidance and never a second
  navigation. A new step is an existing module page added to that list; the visited marks are kept by page (`data-j`), so a new step
  never shifts them. The five questions carry no journey strip: the first of them leads into the journey's first step.
- **One set of 3D controls** (`web/viewer/view-controls.js`): every 3D page answers the same input: Ship, Ship 3D, Build, Compare, Three
  ships, the fusion drive, The Burn's body, the engine view, Dust impacts and What breaks at start-up. A drag turns, a right drag or two fingers move, the wheel or a pinch zooms within limits,
  a double click goes to that spot; arrow keys turn, Shift with an arrow key moves, + and − zoom, Esc lets go of a part, Home shows the
  whole. The Turn and Move buttons choose what a drag does, Reset stands beside them, and `showHelp` writes the help line. A page supplies
  its subject (`bounds`, `whole`, `letGo`) and never handles these keys itself. The turning point stays inside the subject's outline.
- **Jumps** to a section land below the sticky ship line (`scroll-padding`) and open the fold that holds the section; nothing in the
  workspace sits under the bottom bar or side rail on a terminal.
- **One page width**: every scrolling page except the scenes sets its content on the same 1080 px column with the same left edge, header
  first (title, one lead line), with about twice the earlier space between sections (`--space`).
- **Wayfinding**: the marked destination, the back arrow and the page title say where you are; the vessel mark returns home.

## 7. Pictures and icons

- **Thumbnails** are the project's own imagery only: viewer frames, Blender renders from the saved assets, simulation frames and
  existing study figures (`tools/thumbs.py render | sets | capture | pack`). They are committed WebP files in `web/thumbs/` with
  `thumbs.json` recording source, crop and bytes, so the site build needs neither Blender nor a browser. Cards are 16:9 at 480 and
  960 px, a scene picture also at 1920 px, the band 3:1 at 960 and 1920 px; every `<img>` has `width`, `height`, `srcset`, alt text and `loading="lazy"`
  except the band, which is preloaded, and the pictures a visitor sees first (`eager`). A tiny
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
  | `sim-dust`, `sim-dust-watch`, `sim-protection` | one grain hitting the outer plate; the telescopes looking ahead; the whole ship behind its shields under dust | the impact; the front; the ship |
  | `sim-mission` | the ship small with the leg's path behind it, burning engine first | the ship at the left third |
  | `sim-burn`, `sim-human-g`, `sim-flight` | the chest at 6 G; the envelope curve; the view from the couch | one body, one curve, one window |
  | `sim-fortress`, `sim-first-ignition` | the three ships side by side; the running engine from behind | the ships; the engine |
  | `sim-build`, `sim-compare`, `sim-lab` | the half-built ship; two engines side by side; one engine concept | ship look, no line drawing |
- Each thumbnail on a detail page carries a **class chip**: `MODEL` (a frame of the REP_PROXY ship), `SIM` (a simulation frame), `SCHEMATIC` (a diagram)
  or `ILLUSTRATIVE` (anything not a representation of the model). Update the pictures when the ship or a simulation changes visibly.
  A `MODEL` picture records the model identity it was made from (`tools/model_identity.py`: the geometry baseline and its digest);
  a main build fails while one shows another model, unless its `thumbs.json` record names the configuration it shows
  (`model.historical`), which its chip then says.
- **Icons** are one family in `tools/wos.py` `ICONS`: a 24 px grid, 1.75 px stroke, round caps, `currentColor`, no fill. One meaning
  per icon across the site: destinations and pages (overview, explore the compass, look the eye for the light 3D ship, model3d the cube for
  Ship 3D, interior, eva, sim, engineering, status, records, help), the ship and its facts (ship, length, speed, mission the path to a
  star, crew, habitat, thermal, power, propulsion, navigation, shield), simulations (atom, flame, flight, body, build, compare, lab) and
  controls (alert, settings, info, lock, arrow, close, back, sections, expand; on the Ship page's view buttons parts the layers, turn, move, whole). Two pages on one subject may share its icon; two
  subjects never do. An icon always sits next to its word, or carries an accessible
  name where space removes the word (the phone bar keeps both).

## 8. Principles

Owner-approved baseline (2026-11-21), with the near-black, amber and cyan identity of program #155 (owner direction 2026-12-20) and the
calmer pages of issue 84 (owner review 2026-12-27): the navigation, visual hierarchy, first visit, mobile presentation and identity described here.
Future work extends it and keeps: complete functional parity across desktop, tablet and phone; visual-first discovery with concise
explanations and meaningful pictures; the most useful workspace for simulations, engineering and exploration; specification, nominal
condition and simulated state kept apart; large assets loaded only when asked for, with loading monitored; consistent navigation,
contextual guidance and progressive disclosure. A budget increase needs a measured investigation and a justification.

- One shell, one registry, one implementation of each simulation and calculation for every profile.
- The viewport is the workstation for `app` and `sim` workspaces: no hero, bezel, casing or max-width; overview pages use the width.
- Function makes the look: colour carries state and hierarchy through the generated tokens; no decorative hardware, glow, scan lines or
  controls without a function.
- Light: vanilla CSS and one script, heavy modules on demand, the budgets of `tools/web_export.py` and `docs/WEB_GRAPHICS.md`.

## 9. One question per simulation

Every simulation page answers one question in three levels (issue 94). `tools/story_question.py` lays the page out,
`web/engineering/question.js` runs it, and `web/engineering/questions/<page>.js` holds the steps as one plain list. A new simulation needs that
file and its question in `SIMS` (`tools/wos.py`).

- **Watch and try** fill the first screen: the question as heading (never the name of the simulation), one large picture, one or two sentences,
  and the button to the next step, always in the same place. The first press needs no setting. A step brings one new idea and changes the picture.
  A "What if" follows from the last answer. The last step says in one sentence what was learned and leads to the next question.
- **The first picture is the whole ship** with the part in question marked and named (`where` in a step, a key of `PLACES`). The next press moves in on
  that part and uncovers the simulation, so every page starts from the same ship.
- **At most three controls** stand on the first screen, the View button included.
- **One View button** in the picture's corner holds everything that changes only the view, with the same words and order everywhere: Whole, Close,
  Turn and Move, Names, Reset. A page leaves out what its picture cannot do.
- **Go deeper** is two closed lines: *Go deeper: the full lab* (the whole earlier page with every setting) and *The numbers and the studies*.
  An address `#step-N` opens a step; an address that names a setting opens the full lab, so older links keep working.
- **Answers come from the simulation**: a number in a step is read from the running model or its data, never typed. A picture that shows something nobody
  can build carries "✦ Fiction".
- **Nothing moves on by itself.** A step may play a short scene and then rests; with reduced motion it shows the end of the scene.

## 10. The first screen

A visitor may never scroll (owner 2026-12-31), so every page is judged by what stands on its first screen, at 1905 × 959, 1366 × 657 and 390 × 700:

- **The picture and the controls that run it stand together.** The picture gives up height for them, never the other way round. In a full lab
  `web/engineering/first-screen.js` measures this; a question file names the last control that has to be on the first screen (`controls`) when it is
  not the row under the picture (`.itools`).
- **What lies further down is announced.** Either the next line shows at the lower edge (scene pages, question pages, reading pages) or a button says
  what is there: "More below: numbers and layers" (`below` in a question file). It names things, never only "more", scrolls there when pressed and
  goes away once the visitor scrolls. No button appears where nothing follows.
- **A page for choosing shows its choices**: cards for all of them on the first screen, no choice that is only found by scrolling.
- **Nothing is said twice above the picture**: the question in a lab's head line replaces the page heading; on a phone the bar's title does.
- Choice strips keep to one row on a phone and scroll sideways, with the next choice cut at the edge.
