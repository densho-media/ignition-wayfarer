# Wayfarer: agent contract

Google Drive workbooks define the spacecraft. Follow **Drive → structured
parameters → shared formulas → Blender geometry**. Blender is a derived
representation, never an independent authority. Godot consumes generated geometry
and shared data. This standalone spacecraft project
does not use the parent Densho application's stack.

The goal is visible, constraint-respecting 3D progress. Don't add process,
tests, tooling or abstractions the next visible result doesn't need.

## Where things go

Each purpose and development stage has one place. Add no top-level folder without the owner.

| Place | Holds |
| --- | --- |
| `data/` | the parameters (`wayfarer_3d.toml`), source map, detail packs, the PMDS material catalogue (`data/materials/`, docs/MATERIALS.md) and `data/simulations/` (imported and generated scenario JSON) |
| `src/wayfarer/` | pure modules, Blender generators (`components/`, `build/`), validation, presentation, shots, export |
| `assets/` | the built `.blend` libraries of the approved ship (generated, not in Git) |
| `tests/`, `tools/` | owner-number and invariant tests; the workflow commands |
| `godot/`, `web/` | the walk and its runtime checks; the website (the WOS destinations Ship, Experience, Equipment and Engineering; Engineering holds the questions, the records and Ship state) |
| `references/` | the Science Baseline / Fiction Delta register (`fiction_deltas.toml`), the geometry baseline, `p1_*.json` reports the code writes, `evidence/` (kept study results); local-only captures and notes |
| `runs/` | every run directory and `runs/renders/`; disposable, pruned per step 6 |
| `lab/` | kept work that is not approved: `variants/` (alternative forms), `studies/` (numbers), `problems/` (engineering-problem maps); index in `lab/README.md` |
| `work/<task>/` | the task in progress, one folder per task, named like its branch; on `main` only `README.md` |

- **Model, variant, study, problem map.** The model is the one approved ship (`data/`, `src/`, the current baseline). A variant
  proposes an alternative form of the ship or a subsystem; a study computes numbers without changing geometry; a problem map shows
  where and how badly the design fails and never proposes a fix. All three live in `lab/<kind>/<name>/` with a `NOTES.md` that
  opens with kind, status (ACTIVE, PARKED, SUPERSEDED, PROMOTED), question, model base and open owner questions. Nothing in `lab/`
  is canon, and nothing in `src/`, `tests/`, `tools/`, `godot/`, `web/` or CI reads it, except `tools/story.py`: it reads (never runs
  inside the build, never writes) the lab index, each entry's `NOTES.md`, `REPORT.md`, committed figures and result JSON, and an
  entry's `site.py --json`, to publish the Engineering pages of the website. Keep an entry's NOTES header table and its
  lab/README.md row current, because both are published.
- **Work in progress** lives only in `work/<task>/`: `NOTES.md` (function, fixed constraints, unknowns, design freedom, decisions),
  study code, `WORK_<TASK>.blend` and `REVIEW_<TASK>.blend`. Nothing in `src/`, `tests/`, `tools/`, `godot/`, `web/` or CI reads
  `work/`. Text and code there are committed on the task branch; `.blend` files are not.
- **Review** means only the owner handoff: `work/<task>/REVIEW_<TASK>.blend`, one packed file that opens showing the change (the
  approved ship appended, the change in `WORK_<task>` collections, a framed camera, nothing to run), copied to the owner's
  checkout, or a GitHub Pages link. Never hand over a script or command as the review path.
- **On approval** the chosen form goes into the generators and `data/`, numbers worth keeping into `references/evidence/<task>.json`,
  `work/<task>/` is deleted, and the branch is squashed onto `main` (step 5). Work the owner wants kept but not adopted moves to
  `lab/<kind>/<name>/` and is squashed the same way; dropped work leaves only its last commit hash in `lab/README.md`. On `main`,
  `work/` holds only `README.md`, and the branch is deleted after the squash, so no branch holds work that `main` lacks.
- **Inside every `.blend`:** `GEN_<asset>` is generator-owned. In the vehicle file it has numbered groups: `10_SHIP` with one group
  per system (`11_STRUCTURE`, `12_DRIVE`, `13_THERMAL`, `14_HABITAT`, `15_FORWARD`, `16_SERVICE`, `build.py` SYSTEM_GROUPS),
  `20_HUMAN_SCALE` (one `HUMAN_<figure>` each), `30_CAMERAS`, `40_SIM_RIG`. `ART_<asset>` holds hand work; `WORK_<task>` appears only
  in work and review files, and lab files use `VAR_<name>`, `PROB_<name>` and `STUDY_<name>` (pink like `WORK_`; replaced model
  parts are hidden, never deleted). Exported nodes carry a zone (`EXTERIOR`, `SHELL`, `INTERIOR:<area>`, `representation.zone`): one model,
  never an exterior and an interior copy.
  Outliner colours: a colour is a ship system or an unapproved stage, grey is a helper. Structure brown, drive red, thermal orange,
  habitat green, forward blue, service yellow (`build.py` SYSTEM_COLORS); `ART_` violet, `WORK_` pink; GEN, `10_SHIP`, human scale,
  cameras and the sim rig stay uncoloured.

## The loop

1. `python3 tools/workflow.py status` checks the inputs. Read only
   the relevant TODO entry, `docs/MODEL.md` section and modules.
2. Edit the named parameters in `data/wayfarer_3d.toml`, the pure geometry
   module or the Blender generator in `src/wayfarer/components/`. For an
   uncertain form, try it in `work/<task>/` (a study script or a `WORK_<task>`
   collection) with explicit PROTOTYPE choices first; only the chosen form goes
   into the generators.
3. Check only what the change can affect (table below).
   `python3 tools/workflow.py pipeline --quick --expect <prefixes>` validates,
   runs the unit tests the change selects, builds, diffs the geometry against
   the current baseline and renders draft COAST side, top and three-quarter
   previews. A geometry change outside the `--expect` prefixes fails the run.
   Read the diff, open the previews, whole ship first, and repeat.
4. Before a commit that changes geometry, run the full
   `python3 tools/workflow.py pipeline --expect <prefixes>` once. It adds all unit
   tests, whole-ship saved-asset inspection and Cycles COAST and HIGH_POWER previews.
   Explain any unexpected geometry change. For an intended one,
   `python3 tools/workflow.py accept <run_dir> <name>` makes it the new baseline.
   With an empty geometry diff, the quick run is enough.
   The website is the owner's review surface, so a new baseline is a new model identity (`tools/model_identity.py`):
   in the same change, capture the model pictures again (`tools/thumbs.py`) or label one with the configuration it
   shows. A main build fails while a model picture shows another model, and the live check compares the deployed
   identity with `main`. A model-affecting goal is complete only when its handoff links a browser view of the exact
   candidate revision (or names why none exists) and, after landing, the live Ship state page (Engineering › Ship state,
   `status/`) shows its identity. That view is the branch run's candidate review file (`tools/candidate_review.py`,
   linked in the run summary), never a public release.
5. Update `docs/MODEL.md` and TODO in the same change. Commit only when the user
   asks, one change per commit. Git is the undo.
   Branches: `main` is the approved, validated baseline; nobody commits to it
   directly. Work on `local/<task>` (workstation) or `claude/<task>` (Claude Code
   Cloud) and validate as above. Feature branches are the whole Git process: no pull
   requests, GitHub issues or tags (an old state is a commit hash). Once the owner
   approves in chat or by text, squash the branch onto `main` as one commit
   (`git merge --squash`) and push `main`. That push is the deployment: GitHub Actions builds, validates and deploys every
   push to `main` to Pages (owner 2026-11-21); never add `[skip ci]` or otherwise bypass it, and keep its checks. Task branches
   build previews only and never deploy. Then delete the branch, or restart it
   from the new `main` before reusing it. The repository is public: every pushed
   branch and `main` are visible at once, so push nothing that the publication
   rules below keep local.
   Goal Driver exception: work that arrives as a GitHub issue labeled go or
   resume follows the goal-driver skill, which uses a claude/ branch and a
   pull request for larger or sensitive work; for that work the no-pull-
   requests, no-issues rule does not apply, and deploys follow
   `.claude/rules/goal-driver.md`.
6. After a slice or phase is committed, prune `runs/`: delete every run directory
   the commit no longer needs. Keep the newest passing `pipeline` and
   `runtime-export` runs, any run named in TODO, docs, `references/` or an open
   owner question, uncommitted `runs/drive_inbox` captures and deliberate backups
   (`*-pre-*`). `python3 tools/workflow.py prune` lists the candidates with sizes
   and deletes nothing; show the list and ask, then
   `prune --delete <runs>` removes only approved candidates. Never prune while a
   build or export runs (prune takes the write lock).

`python3 tools/workflow.py checks` shows what the working-tree change selects
(tests, build target, inspection groups, Godot checks) and why; `--run` runs
the selected tests. The quick pipeline uses the same selection.

| What changed | Check while working |
| --- | --- |
| Docs, TODO, `docs/MODEL.md` | nothing |
| A detail pack (`data/detail/<pack>.toml`, its committed `.glb` meshes, `src/wayfarer/detail/pack_<pack>.py`) | `module validate <pack>`, `module build <pack>` (`--integrate` for a new pack), `pipeline --quick --target auto --expect Prod_ Detail_ WF_DETAIL`; `module publish <pack>` when done (docs/MODULES.md) |
| A generator in `src/wayfarer/components/` | `pipeline --quick --target auto --expect <prefixes>`; no unit tests (none import Blender code); add `--inspect auto` when it moves a clearance, pressure boundary, mechanism or interface |
| A pure module `src/wayfarer/<m>.py` | `pipeline --quick` (selects its tests and its consumers' tests), or `checks --run` and its fit screen first |
| Values in `data/wayfarer_3d.toml` | `pipeline --quick` (tests of the modules naming the changed keys, plus spec and owner targets; a full build); `--inspect auto` for interfaces |
| `spec.py` or a formula many modules share | `pipeline --quick` (the selection widens to all tests) |
| `tools/` | `checks --run` (the tools tests) or a dry run of the changed command |
| Godot scripts or scenes | `runtime-check auto` against the published package; `runtime-export` when it reports STALE |
| Web pages, `web/wos.js`, `tools/wos.py` | `python3 tools/wos.py --out runs/wos-preview` (no Blender), then `web_check.py --part main` on a built site |
| Cameras or preview code only | `preview.py` on the saved assets; no build |

Don't rerun a check that already passed on unchanged files, and don't run the
full pipeline to "be safe" after small edits.

Tests protect owner numbers and physical invariants only, not wording,
provenance bookkeeping, display machinery or PROTOTYPE positions. A review
finding doesn't become a test. Fit screens of PROTOTYPE parts run on demand
(`python3 src/wayfarer/<module>.py` for `crew_transfer`, `drive_manifold`,
`power_storage`, `rotor_interface`, `habitat_interior`, `human_entry`, `sector_whitebox`, `storeroom`, `survival_fit`, `drone_fleet`, `drone_demo`, `drone_routes`, `drone_bodies`); `inspect` checks the
built geometry. Passing checks and previews are not engineering proof.

## Modular detail

Production detail is added in detail packs, one writable owner per pack (docs/MODULES.md); approved hand-authored meshes travel as committed `.glb` data (`module export-authored`), editable `.blend` sources stay local. `module show <pack>` names the owned files,
the read-only dependencies and the anchor; a session edits only its owned files. `data/modules.toml`, the detail core
`production_detail.py`, the anchors and the generators are integration changes. A published pack is eligible for integration, not
owner-accepted; new detail stays `L4_VISUAL_CANDIDATE` until review.

## Development-flow controls

- Check selection (`tools/checks.py`) follows the import graph from the changed
  files, cuts at the spec loader (a shared-formula change selects the spec and
  owner-target tests rather than every test that loads data), maps TOML changes
  to the modules naming the changed keys, and adds neighbouring interfaces from
  an explicit table: shared clearances, pressure boundaries and mechanisms pull
  in the hull-contact, rotation and route inspection groups. Shared modules,
  unplaced files and unnamed TOML keys widen to everything. Do not add unrelated
  EVA, crew-dynamics or study suites by hand.
- The full pipeline in step 4 stays the pre-commit gate: all tests, whole-ship
  inspection and the whole-asset fingerprint. A quick or scoped run prints
  `verification: SCOPED ...` and is never a whole-ship PASS; `accept` refuses it.
  Inspection groups (`inspect.py --scope`, `pipeline --quick --inspect`): drive,
  rotation, hull, thermal, forward, timeline, route; the core checks (file set,
  hashes, IDs, links, interfaces, rig contract, envelope) always run.
- Previews: `--quality draft` (Workbench, form and fit; the quick default),
  `material` (Eevee 16 samples, GPU, quick material preview without baked indirect lighting),
  `review` (Cycles 16 samples, material, emission and display review; the full
  default) and `look` (Cycles 64 samples, explicit look reviews only). Section
  views stay Workbench. Standalone `preview.py` defaults to draft and renders side, top, three-quarter
  and body_detail unless `--views` names others (`--views all` for every view).
  Keep the three whole-ship views and add only relevant close-ups. Camera-only
  work renders the saved assets without a build.
- Runtime: `runtime-check [names|auto]` runs Godot checks in `godot/` against the
  published package only when every package input (non-study code, data, route,
  character assets, project settings, Blender and Godot versions) matches its
  `build_identity.json`; otherwise it reports STALE. `runtime-export` remains the
  rebuild, full check and publication.
- `eva --only <stages>` and `characters --stages <stages>` rerun part of those
  loops; a skipped stage must be current (its inputs unchanged since it last ran
  through the loop), and the summary marks a partial run.
- Keep Python. Profile before optimizing; the access search, rig contract and
  hull contacts were sped up without changing their results. No Mojo migration or
  new build framework. Do not add benchmarks to every modeling edit.
- With concurrent sessions, re-read shared files before patching and preserve
  others' changes. Reuse checks only when their relevant code, inputs and
  dependencies remain unchanged; input TOML hashes alone do not prove that.
  Preserve the single-writer build lock and ART backups.

## Pipeline workflow optimization: calculate constraints, model form

Calculate what constrains the design; use engineering judgment and visual intuition
to shape what fits inside those constraints. Physical consequences, not vertex
count or mesh detail, determine when calculation is needed.

- Source or calculate architecture-driving quantities: propellant volume and mass,
  thermal balance and radiator area, spin gravity, shielding requirements and major
  loads. Keep missing answers OPEN; reversible visual work elsewhere can continue.
- Check local function with dimensions, simple geometry and the affected interfaces:
  movement envelopes, pressure boundaries, crew passages, maintenance access and
  thermal expansion. A credible-looking load path is not proof of strength.
- Design plausible construction by judgment: service covers, assembly divisions,
  equipment housings and local bracket forms. Use intuition for bevels, panel rhythm,
  material and colour hierarchy, lettering, restrained wear and interior atmosphere,
  within the applicable culture and art direction. Details need a functional or
  cultural reason, not a formula for each vertex. Revisit calculations if a detail
  changes a physical budget or interface (for example, a real non-emitting radiator
  seam changes area; a surface marking does not).
- Explore one bounded area in `work/<task>/` first, preserving the
  generated engineering reference and ART backups. Briefly state its function,
  fixed constraints, unknowns and design freedom in its `NOTES.md`;
  do not add a mandatory template or tool. Unsourced physical choices remain
  PROTOTYPE. Review whole-ship silhouette, assembly form and human scale before
  repeating details. Integrate selected repeatable construction into generators;
  keep artistic fit-out separate where appropriate.
- Judge visual choices through previews; add no unit tests for appearance or
  prototype positions. Check affected interfaces for functional edits and shared
  invariants for physical edits, using the existing selection and pipeline controls.
  This does not waive the full pre-commit geometry gate in step 4. A calculation
  should answer a consequential design decision; defer analysis that the next
  visible result does not need.

## Dual development: Track R and Track F

Wayfarer has two permanent, separate tracks (owner 2026-11-27/28).

- **Track R (research)** investigates real physics, today's engineering and unresolved problems, and publishes the results on the
  engineering website, including negative findings and architectures that do not close. Its calculations are never softened to suit
  the fiction.
- **Track F (fiction)** is the idealized hard-SF G.U. WAYFARER 001 of IGNITION's civilization. It may go beyond today's engineering,
  never beyond established physics: conservation laws, radiation, thermodynamics and internal consistency hold in both tracks.
  Research informs Track F but does not dictate its geometry, mass or architecture, and an open research problem does not block
  Track F modelling.
- Every Track F extrapolation is an entry in `data/technology_register.toml` (principle, precedent, today's limit, required advance,
  adopted properties, dependents, consequence if unmet) before a value uses it; a Track F value names its entry. A non-closing research
  result becomes a named technology requirement, never a silent pass, and a fictional assumption is never presented as demonstrated
  engineering. No new technology to hide an accounting error.
- Keep both baselines machine-readable and traceable to each other (configuration id, hash, register refs); label every published
  value RESEARCH or FICTIONAL. Canon, Drive and production-geometry changes still need the owner.

## Drive canon

- The IGNITION Table of Contents routes each fact to its owner workbook, then
  S&E `15_MODEL_INTERFACES` and the owner rows. Current Drive workbooks supersede
  older uploads and copies; the request Doc and the status sheet are
  correspondence, not canon. Report conflicting owner data with its ranges
  instead of choosing a winner.
- Owner questions live in the request Doc "IGNITION — Wayfarer Claude Request",
  as the TOC routes them (`98_CHANGE_PROTOCOL` Storage B–E): a live queue, flow
  POST → RESOLVE → CANONICALIZE → CONSUME/APPLY → VERIFY → DELETE. New questions
  get an ID `YYYY-MM-DDTHH:MM±HH:MM — short topic`, never a new Q number. Once
  an answer is in its owner workbook, built and checked, Claude deletes the item
  (only the unresolved remainder stays). The short model status per area lives
  in the Implementation tab of the sheet "IGNITION — Wayfarer Claude Model
  Status"; update the row of any area whose state changes.
- New canon: `workflow.py drift` lists changed workbooks; export them as xlsx;
  `workflow.py capture references/drive_capture_<date>` (with `--file key=path`
  when the Drive-inbox hook isn't active); `workflow.py delta <capture>` maps the
  changed cells to parameters. Update the spec and source map together, run the
  loop, then `workflow.py sync commit <capture> --note "<what was done>"`.
- Draft owner questions locally. Write to Drive only with the user's authorization.
- Publication: the GitHub repository is public. Drive captures
  (`references/drive_capture_*`), owner correspondence and internal review notes
  (`references/*.md`) stay local and are ignored by Git; the published production
  inputs are `data/*.toml`, `data/simulations/*.json` and the current baseline. Tests
  carry their own fixtures and never read a capture.

## Data rules

- `data/wayfarer_3d.toml` holds the parameters; `data/source_map.toml` records
  the workbook, sheet, range and status behind each `source_ref`. Workbook
  statuses keep their source meaning; a BASELINE range doesn't canonize a value
  selected inside it.
- Keep source values, derived values (shared pure formulas) and Blender settings
  distinct. An unsourced physical choice is **PROTOTYPE**. Unresolved physics
  stays `known = false`, never zero. Don't copy mesh measurements back into canon.
  Physical radiator area is independent of view factor; never shrink it to fit.
- **Hard Science Fiction Punk (HSFP)** is the design philosophy: research →
  physics → constraint → engineering → adaptation → culture → identity → style.
  Major shapes should be explainable by what they do (shielding, radiators,
  thrust structure, crew protection, service access); no fins, greebles or glow
  just to look futuristic. Neither HSFP nor the Ignition art style overrides
  engineering canon.
- Interiors and people also take Culture `31_ARCHITECTURE` (meaning), the Fashion
  Bible (clothing) and the Art Style Bible (depiction) as inputs (request Doc §13):
  once a zone's whitebox passes its human-scale review, it gets a cultural
  architecture pass, then character and clothing passes, silhouette explorations
  and a selected greybox. Keep these layers apart from the engineering geometry;
  fit-out and characters never change a pressure boundary, an interface or the
  route clearance.

## Blender

- Use the Blender CLI (`/snap/bin/blender`) and its bundled Python for `bpy`.
  The pure modules are standard-library only. Metres, +X bow, +Z dorsal.
- Scripts own only `wf_owner = wayfarer.p0` content in `GEN_*` collections.
  Manual work goes in `ART_*` or untagged collections. Never hand-edit generated
  meshes; every save is backed up to `milestones/` (newest three per asset).
- Shared input or formula changes need a full build; `--target` is for isolated
  component code. Geometry stays `REP_PROXY`.
- One session builds at a time: the pipeline holds a lock and reports BUSY.
  Wait for it; a worktree only for a genuine experiment (a full build regenerates the assets there).

## Godot

- `godot/` owns runtime scenes, input and presentation, never spacecraft facts.
- `python3 tools/workflow.py runtime-export` builds in a disposable workspace,
  exports the static COAST model and checks it in Godot before publishing.
  Use it for exporter, contract, geometry and publication changes; for Godot
  scripts and scenes alone, `runtime-check` against a current package is enough.
  Leave the production Blender loop unchanged. Inspect the three runtime views
  after visual changes.
- Never edit `godot/generated/` or `.godot/`; keep authored wrapper scenes separate
  from imported geometry. Rig JSON retains canonical Blender axes and unknowns.
- Current export IDs identify static placements. Add semantic mechanism bindings
  before interaction. Do not derive physics from visual meshes or proxy cages.

## Web Graphics Engineering

Visual fidelity and rendering performance in the browser are one permanent discipline. `docs/WEB_GRAPHICS.md` is the
technical standard (renderer limits, budgets, benchmark method); TODO section W is its only task tracker. Read the
standard's relevant section before changing Blender visual detail or export, Godot scenes or rendering, the three.js
viewer, materials, lighting, textures or shaders, browser delivery, or graphics CI.

- **Fidelity and performance are equally important.** State what a graphical change adds to the image and what it costs
  (frame time, memory, download, complexity) against the experience's budget. A change need not raise FPS to succeed: a
  meaningful visual improvement may justify extra rendering cost when it is reviewed, documented and stays within the
  budget. Evaluate and report performance improvements and visual-quality improvements separately. Prefer measured,
  meaningful gains over speculative optimization.
- **Engineering geometry stays authoritative.** Drive → parameters → shared formulas → Blender → exported representations
  → Godot / three.js. Rendering representations (shared meshes, instances, LODs, batches, baked light) are generated from
  it and never change dimensions, constraints, component relationships, clearances, routes, colliders, mechanisms, IDs or
  metadata.
- **Perceived quality first.** Materials (PMDS appearances only), light, shadow, contrast and composition before polygon
  count. Physical material properties stay in PMDS; graphics changes only their appearance. No effect the physics or
  culture does not explain (HSFP).
- **Browser constraints are first-class.** GitHub Pages, Godot Compatibility on WebGL 2 (single-threaded export),
  three.js for the viewer. A technique that works in Blender or native Forward+ is not assumed in the browser. No renderer
  or engine migration without an evidence-backed owner decision.
- **Optimize by context.** The engineering viewer, the interior walk and the exterior EVA share one ship and have their own
  runtime assets, profiles and budgets.
- **Measure before and after** on a comparable view, resolution and machine. Label real-hardware, emulated and
  software-rendered numbers and never present the last two as device performance (software benchmarks are for
  reproducibility and relative comparison only); never invent a number. A visual review
  accompanies every performance claim.
- **Incremental and reversible.** One controlled change per task with a working baseline; no new frameworks, custom
  renderers or CI services without need. A change without measured benefit is reverted or moved to `lab/` with its findings.
  An ordinary modeling or gameplay task applies these rules only to what it touches and adds no graphics work of its own.

## Wayfarer Operating System

The website is the ship's interface, not a site about the ship: one ship, one operating system, multiple devices.
`docs/WOS.md` is the standard (modules, profiles, workspace patterns, data classes, checks); TODO section O is its tracker.

- **One shell.** Every page is a workspace of a destination under the generated ship line (`tools/wos.py`). A new simulation,
  visualization, subsystem view or experience joins a destination (an Engineering area) in the registry (`MODULES`, `ENGINEERING_AREAS`);
  it is never an isolated page with its own navigation. Destinations are the navigation; the earlier routes (`simulations/`,
  `engineering/…`, `status/`) keep their URLs as pages inside Engineering, never as destinations of their own.
- **Functional parity.** Width, height, orientation and pointer choose the layout profile (workstation, compact, terminal), never the
  feature set and never by user agent. A control hidden at one size is reachable through a visible toggle at that size. One
  implementation of each simulation and calculation serves every profile.
- **The viewport is the workstation.** `app` workspaces fill it: no hero, bezel, casing or max-width; the canvas, stage or diagram
  takes the space and panels dock, collapse or become drawers. Long records keep a reading width and scroll.
- **Five data classes stay apart**: specification, nominal operating condition, simulation state, scenario state, illustrative. Shell
  values come only from `wos.json` (generated from `data/wayfarer_3d.toml` with status and source); a simulation or scenario never
  writes to it or to another module; an example is labelled where it is shown; an unknown is shown as OPEN, never as a number.
- **Function makes the look.** Colour carries state and hierarchy through the generated tokens (`docs/WEB_IDENTITY.md`); no decorative
  hardware, glow, scan lines or controls without a function. Fictional devices are profile labels on the web and HUD configurations in
  Godot, PROTOTYPE until canon names them.
- **Show first, explain progressively, let people explore.** One interface for first-time and technical visitors: primary navigation by
  intention (Ship, Experience, Equipment, Engineering); an area's other pages behind one "More in …" button on every screen, never a second menu
  row; no label, table or evidence before the visitor chooses; on a phone a back arrow and title give the parent page; actions in the workspace,
  utilities in the `?` sheet. Real project pictures with their class chip (MODEL, SIM, SCHEMATIC, ILLUSTRATIVE), one icon family, one
  sentence per card, one primary action per page; detail and sources behind disclosures but always one click away; optional dismissible
  guidance, never a wizard or modal tour (`docs/WOS.md` sections 6 and 7).
- **Light and accessible.** Vanilla CSS and JavaScript, no framework without a measured need; large assets (models, engines,
  simulation data) load only when asked for; the budgets of `tools/web_export.py` and `docs/WEB_GRAPHICS.md`, the viewport matrix
  and a WCAG 2.1 AA axe-core pass hold (`docs/WOS.md` section 5). Keep monitoring real loading; raising a budget (the start page is
  96 kB raw, owner 2026-11-21) needs a measured investigation and a justification first.
- **Owner-approved baseline.** The home page (one still picture, one button a destination), the four destinations (Ship, Experience, Equipment, Engineering), the three levels (see, choose,
  go deeper; issue 84), mobile presentation and identity are approved: extend them, never redesign them. Remaining WOS work is tracked in TODO O.

## Science Baseline and Fiction Delta

Permanent method for every significant engineering question (owner mandate 2026-12-02, Project FORTRESS). IGNITION is hard science
fiction: Wayfarer need not be buildable today, but it stays physically grounded and internally coherent.

- **Two linked models.** The Science Baseline is what contemporary science and technology give (laws, experiments, materials,
  physiology, justified extrapolation) and must stand without IGNITION lore. The Fiction Delta is the declared advance beyond it:
  a mechanism, an operating envelope, what it needs, how it fails and what it costs.
- **A negative result is a finding, not a stop.** When today's technology falls short: state the baseline, name the limiting
  mechanism, quantify the gap, look for solutions, introduce the smallest scientifically motivated delta that closes it (calculated
  where physics allows, never an arbitrary performance number), recalculate what depends on it, check consistency, continue.
- **Physics stays.** No delta suspends conservation of energy, momentum or mass-energy, thermodynamics, relativity, inertia,
  reaction mass, heat rejection, radiation, biological and material limits or light-speed communication. No inertial dampers,
  reactionless drives or free artificial gravity. An approach that needs one is redesigned or rejected, not relabelled.
- **Traceable.** `references/fiction_deltas.toml` links requirement, baseline, gap, delta, model, check and page, with an evidence
  class (MEASURED, THEORY, FITTED, ESTIMATE, EXTRAPOLATION, SPECULATIVE, CANON) and a maturity (M0 to M4). It holds no numbers: each
  row names the one place its values live. Public pages show the same classes; conditional fictional feasibility is never presented
  as experimental validation, and a passing simulation is not evidence that a fictional technology can be built.
- **Four verdicts, kept apart:** contemporary feasibility, conditional IGNITION feasibility, implementation validity (the model and
  code do what they claim) and experiential validity (a visitor can understand the problem, the solution and the improvement).
- Inside Project FORTRESS (TODO section X) ordinary scientific, engineering, creative and implementation decisions are made, recorded
  and executed without an owner gate; reports are informational. Outside it the earlier approval rules stand.

## Incremental optimization

Apply these guidelines when the current task touches the relevant geometry, export or runtime code; they are the
working defaults of Web Graphics Engineering above (docs/WEB_GRAPHICS.md section 7).
Keep the next visible result as the priority; these are defaults for ongoing work, not a separate refactor backlog.

- Make the smallest useful improvement in the area already being changed. Defer unrelated cleanup, framework
  work and renderer migrations. Reuse the existing build/check loop; add no mandatory benchmark to ordinary edits.
- Keep authoritative dimensions and constraints in shared pure formulas. Generate static geometry during authoring
  or export; Godot consumes it and drives presentation and semantic mechanisms. Use Geometry Nodes only where
  an artistic layer benefits and the project's geometry/inspection contract permits it.
- Reuse linked components, mesh data and materials. Keep instances until unique geometry is actually needed.
  Use stable seeds per component or zone for procedural variation; local edits should not reshuffle the whole model.
  Review selected forms at whole-model and human scale before multiplying them.
- Choose runtime boundaries by visibility, material and independent movement. Batch nearby static repetitions
  only when useful; preserve moving parts, picking, source/status metadata and a distinct identity per placement.
  Avoid both one object per tiny detail and one mesh spanning every space.
- Keep authored Godot scenes separate from generated imports; organize new behavior by feature and extract shared
  components when a real second use appears. Keep Blender working views focused on the current area and expensive
  artistic detail separate from constraint review.
- Before a performance-motivated change, confirm the export matches the intended source snapshot and measure the
  suspected cost in a representative view on the target renderer/hardware. Compare the same view afterward:
  frame time/draw calls for rendering, memory/load time for sharing, or build time for iteration. File triangle
  counts and headless checks alone do not establish runtime speed. Inspect visual quality and behavior as well.
- Check existing import settings before adding optimizations: LOD and surface deduplication may already be enabled.
  Verify actual imported sharing. MultiMesh needs local visibility groups; Forward+ automatic instancing must not
  be assumed in Compatibility. Choose renderer changes from measured needs.
- Preserve silhouette, clearances, interfaces and intended material/light behavior. Spend geometry on visible form;
  use reusable textures or baked procedural surface detail where appropriate. Keep material baking distinct from
  static lighting so moving lights remain correct. Report measured gains separately from hypotheses.
- Preserve irreplaceable ART work and authored assets through deliberate versioned backups. Ignored blend files
  and local milestones are not recoverable through Git alone.

When extending Wayfarer's export, preserve equivalent evaluated meshes across placements; equivalence includes
materials, attributes and object-dependent evaluation, not just a source name. Keep rotor, hatch, Crown and
display-driven bindings intact. Consider local static batching or exterior/interior detail visibility only where
the current feature and measurements justify it; never reduce physical radiator area or alter engineering geometry
to meet a rendering budget.

## Self-expressive code

Every change leaves the code it touches at least as self-expressive as it found it (owner 2026-12-14). The procedure is
Velociraptor's [Self-Expressive Refactoring](https://www.v10r.dev/docs/foundation/self-expressive-refactoring) (seven
stages: Discover, Name, Express, Encode, Prune, Verify, Cultivate); the comment rule and its exception tables are its
[Comment discipline](https://github.com/ApeDevil/v10r/blob/main/docs/foundation/self-expressive-project.md#comment-discipline).
Apply them proportionately; this section only fixes how they meet Wayfarer's own rules.

- **Three cases.** New code is written self-expressive. Code already touched by authorized work gets small, safe,
  behaviour-preserving improvements in that area: one concept, one revertible step. Anything larger (a rename across
  modules, a pruning pass, a restructure) is its own refactoring goal: report it as a candidate, never fold it into
  the current task. No repository-wide rewrite, standalone comment purge, quota or recurring automation.
- **Comment-free by default.** Before a comment, exhaust in order: a canonical name, a smaller function or clearer
  structure, a type or declaration, a parameter or constraint in `data/`, an owner-number or invariant test where
  "The loop" already allows one, and the document that owns the decision (`docs/MODEL.md`, `docs/IMPLEMENTATION.md`,
  a lab `NOTES.md`). A comment stays only for what survives that, or where a tool, licence or external constraint
  requires it.
- **Engineering meaning in names.** Quantities carry their unit and frame in the name or declaration (`radius_m`,
  `mass_kg`, `angle_deg`; +X bow, +Z dorsal); a number comes from its owner in `data/wayfarer_3d.toml` or a shared
  pure formula, never a second literal. Geometry and simulation intent read from module, function and collection names.
- **Preserve, don't conceal.** Refactoring keeps what the code does: canon, parameters, numerical baselines, geometry,
  exported IDs, source records and public assets are unchanged. A comment, name or document that disagrees with the
  code is a finding to report, never deleted to make them agree; in doubt, the comment stays. Comments that a test or
  script reads are contracts.
- **Self-review.** Before handing off a diff, check each comment against the exception tables, each new name against
  the existing vocabulary, and each moved fact for one owner. Verification is the existing loop; Cultivate here means
  review, not a new gate, test or tool, since tests protect owner numbers and physical invariants only.

## Documents

README describes the project and stays stable. `docs/MODEL.md` describes the
current model, without history. TODO holds only unfinished work: delete an
entry once it's done. History lives in Git and `references/`. Commands and
architecture are in `docs/IMPLEMENTATION.md`.
