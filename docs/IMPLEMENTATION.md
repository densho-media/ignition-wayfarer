# Wayfarer implementation reference

Read only the sections relevant to the task. The rules and the working loop
live in [AGENTS.md](../AGENTS.md). Paths and commands in this reference are
relative to the project root. Runtime versions below record the prior
implementation environment; check the installed runtime when troubleshooting.

## Commands

Run everything from the project root. System `python3` (3.14) runs the pure-Python layer. Blender 5.2.2 at `/snap/bin/blender`, with its bundled Python 3.13, runs everything that imports `bpy`. There is no venv, package install or build tool.

Cloud sessions (Claude Code on the web) install the toolchain themselves: the SessionStart hook `.claude/hooks/session-start.sh` runs `tools/cloud_toolchain.sh`, which downloads the CI-pinned Blender (`.github/workflows/web-explorer.yml`), the Godot editor pinned in `tools/web_play.py` and the required MPFB dependencies, checks their SHA sums, caches them under `~/.cache/wayfarer` and links `/snap/bin/blender` and `/snap/bin/godot-4`. A cached run takes about a second; the first takes about two minutes. On a workstation the script can be run by hand (`WAYFARER_BIN_DIR` picks another link folder, `WAYFARER_SKIP_CHARACTERS=1` leaves out MPFB).

```bash
python3 src/wayfarer/spec.py                      # validate inputs + print derived quantities; run before any build
python3 -m unittest discover -s tests              # owner-number and invariant tests (536 tests, ~272 s on one core, measured 2026-12-08)
python3 tools/testrun.py [test_<module> ...]       # the same modules and pass/fail on every core, spec validated once (~77 s on 4 cores);
                                                   # the pipeline and `checks --run` use it; runs/.test-seconds.json only orders the queue
python3 -m unittest discover -s tests -k view_factor   # single test by name substring

# Full build: components → subsystems → the vehicle (then retires listed files, see RETIRED in build.py)
/snap/bin/blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/build/build.py
# Targeted: --target NOZZLE|RADIATOR|RING_SECTOR|INTERIOR_HABITATION|INTERIOR_WORK|INTERIOR_GARDEN (rebuilds dependents + the vehicle), a subsystem name (e.g. HULL), or vehicle
#   --target HABITAT_A|HABITAT_B rebuilds one ring asset and its detail only (not the other ring, the assembly or the vehicle); HABITAT rebuilds both rings, the assembly and the vehicle
#   --target CHARACTERS rebuilds only assets/characters/WF_CHAR_INDUCTION.blend (IND-001; also rebuilt by all and SERVICE)
/snap/bin/blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/build/build.py -- --target RADIATOR

# Saved-asset inspection, rig contract, previews, visibility screen
/snap/bin/blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/validation/inspect.py -- --output references/p1_validation.json
#   --scope <groups> (drive rotation hull thermal forward timeline route, or core) limits the posed checks; the core checks always run and the report's `scope` lists what ran
python3 src/wayfarer/sim_rig.py --check           # data/simulations/wf_sim_rig.json matches current inputs
python3 src/wayfarer/flight_timeline.py [--check] # data/simulations/wf_first_ignition_timeline.json (FUT-004); the build rewrites it too
# Accessories beside the ship (EVA suit look, drone bodies, compact PLSS study): docs/ACCESSORIES.md "Run"
/snap/bin/blender --background --factory-startup --threads 8 --python-exit-code 1 --python src/wayfarer/presentation/preview.py -- --state COAST --size 1024 --views side top bow aft threequarter body_detail habitat_detail ring_detail root_detail hull_detail
#   --quality draft (default: Workbench, form and fit, no emission) | material (Eevee, 16 samples, GPU) | review (Cycles 16 samples) | look (Cycles 64 samples, explicit look reviews); section views are always Workbench
#   Eevee uses the graphics GPU automatically; the Cycles compute-device preference does not control it. Material mode uses direct lights without baked indirect lighting; use review/look for lighting and emission review.
#   without --views it renders side top threequarter body_detail; --views all renders every view (35)
#   --state takes any buildable configuration (COAST, LOW_THRUST, EVA, HIGH_POWER, FIRST_IGNITION, DOCKED on the one vehicle file) or a display pose (DEFENSE_ENGAGED, SHIELD_DAMAGED, RADIATOR_DAMAGED: the base preset plus the pose's control values, in memory) or a timeline mark (TL_*: the configuration its phase shows, posed with the timeline's control values by `common.pose_timeline`, captioned by `flight_timeline.caption`)
#   extra views: service_detail bay_detail power_detail hub_detail hub_section_detail (the section clips in front of the XZ plane; since P1-001 it spans the vestibule) crew_detail (coast crew route at the hubs); --hull hide also hides the rotor-bay doors; --sim-proxies show renders the hidden WF_SIMPROXY_* cages; output runs/renders/p1/<config>
/snap/bin/blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/validation/visibility.py   # writes references/p1_visibility.json

# On-demand reports (PROTOTYPE fit screens and studies; not part of spec validation)
python3 tests/verify_rebuild.py                   # in a disposable copy: ART_* preservation, regeneration, relocation, targeted isolation -> references/p1_regression.json
python3 src/wayfarer/habitat_interior.py          # rough interior fit report -> references/p1_interior.json
/snap/bin/blender --background --factory-startup --threads 8 --python-exit-code 1 --python src/wayfarer/presentation/interior_preview.py -- --size 768   # plan/section/cutaway per pod function -> runs/renders/p1/interior
python3 src/wayfarer/vertex_engine.py             # Vertex engine fit screen and scalings; python3 src/wayfarer/vertex_cluster.py: cluster screens
python3 tests/verify_vertex_propagation.py --report references/evidence/vertex_cluster.json   # single-source regression in a disposable copy (~10 min)
python3 src/wayfarer/drive_manifold.py            # drive-manifold geometry/clearance screen -> references/p1_drive_manifold.json
python3 src/wayfarer/power_storage.py             # storage/black-start checks -> references/p1_power_storage.json
python3 src/wayfarer/power_loads.py               # EPS-A load ledger per state, storage, audit -> references/p1_power_loads.json
python3 src/wayfarer/systems.py                   # systems registry (data/systems.toml) roll-up and consistency
python3 src/wayfarer/rotor_interface.py           # hub mechanism, service-path and state checks -> references/p1_rotor_interface.json
python3 src/wayfarer/crew_transfer.py             # crew route clearances, hatches, refuge reachability -> references/p1_crew_transfer.json
python3 src/wayfarer/refuge_store.py              # #452 the walk's ways into the refuge and the storeroom: room round the body; writes data/simulations/wf_refuge_store.json
python3 src/wayfarer/storeroom.py                 # HUM-002 SP-45 storeroom fit screen: clearances, port branches, ladder reach, program volume and aisle
python3 src/wayfarer/burn_care.py                # Issue #18 burn care: litter routes to the refuge with aft down, loads, medical HOLD procedure, thrust hygiene station, burn day -> references/p1_burn_care.json
python3 src/wayfarer/human_entry.py               # HUM-001 route fit screen: passage to the trunk, hull gap, both leaf swings, fixtures, trunk fixtures, neighbours, both rings' vestibules and crew tubes, sector landing, refuge leg, mannequins -> references/p1_human_entry.json
/snap/bin/blender --background --factory-startup --threads 8 --python-exit-code 1 --python src/wayfarer/presentation/entry_preview.py -- --size 640   # exterior, twenty first-person cameras, the five induction stop views (stop_*) and the eight induction stills (ind_*), port/junction, trunk, both rings' vestibule and spoke cutaways, landing cross-section, refuge cutaway (hatches opened in memory; --views to pick; --look renders with the FUT-003 S004 look applied in memory) -> runs/renders/p1/human_entry
/snap/bin/blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/presentation/discover_preview.py -- --size 720   # About's life-aboard pair: the MPFB newcomer and instructor in ring A (crew_inside), the suited instructor and the drone on the hull (eva_outside); needs `workflow.py play-characters` (or characters + eva) -> runs/wos-thumbs/discover
python3 tools/ride_film.py <package> --frames <dir>   # Experience's 60-second ride from the walk's scenes; <package> is a DOCKED export with characters/ -> web/ride (about 15 min on four cores)
python3 tools/stop_cards.py <package>             # the ten spacewalk stops -> web/exterior/stops; python3 tools/thumbs.py sets <package>: the film sets; python3 tools/hero_sheet.py --help: one look in Blender, Godot and the viewer
python3 src/wayfarer/spine_way_checks.py         # SPINE-WAYS: hand checks of the refuge's doors, second exit and wide airlock opening (switched off)
python3 src/wayfarer/ring_bays.py                # RING-BAYS: all 48 places, clear volumes, latch load, finished mass and the fit check
python3 src/wayfarer/ring_circulation.py         # CIRC-001 fit screen: section, doors, compartments, budget, conflicts, the walked circuit's clearance -> references/p1_ring_circulation.json + RING_CIRCULATION_PLAN.svg
python3 src/wayfarer/station.py                  # STN-001 fit screen: the station boarding area and the boarding line into the trunk -> references/p1_station.json
$WAYFARER_BLENDER -b --factory-startup --python-exit-code 1 --python src/wayfarer/presentation/circulation_preview.py -- --out runs/<stamp>-circulation   # CIRC-001: each ring from aft with the fill cut away, eye level in a corridor and in the through-passages (in memory, saves nothing)
godot --path godot res://scenes/excursion.tscn [-- --check-excursion [--shots=<dir>]]   # EXC-001: the station-to-ring excursion; the check drives both rings through the player's actions (WF_GODOT_EXCURSION; --shots with a display)
/snap/bin/blender --background --factory-startup --threads 8 --python-exit-code 1 --python src/wayfarer/presentation/hero_preview.py -- --size 1600   # FUT-003 First Ignition exterior stills ([look.exterior]; --views, --samples, --out-dir) -> runs/renders/p1/hero_first_ignition
/snap/bin/blender --background --factory-startup --threads 8 --python-exit-code 1 --python src/wayfarer/presentation/m4_look.py -- --size 1600   # M4 (WF-006): crew-end exterior and ring A aisle with the MPFB pair, each physical and labelled fill, plus the pair's point of view with its fit (--views, --samples, --out-dir) -> runs/renders/p1/m4_look
/snap/bin/blender --background --factory-startup --threads 8 --python-exit-code 1 --python src/wayfarer/presentation/drive_preview.py -- --size 1024   # 14 drive review targets x cinematic/engineering -> runs/renders/p1/drive
#   --targets <names> renders a subset; --state picks the configuration (default HIGH_POWER); --modes cinematic|engineering
/snap/bin/blender --background --factory-startup --threads 8 --python-exit-code 1 --python src/wayfarer/shots/build_shots.py -- --render   # FUT-002 shots from shots/shots.toml -> shots/SH_*.blend + runs/renders/shots/
/snap/bin/blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/shots/build_flight.py -- --render   # FUT-006 shots/SH_FIRST_IGNITION_FLIGHT.blend from the flight timeline + mark renders
/snap/bin/blender --background --factory-startup --python-exit-code 1 shots/SH_FIRST_IGNITION_FLIGHT.blend --python tests/verify_flight_shot.py   # mark frames against the timeline
/snap/bin/blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/shots/build_nav_stage.py -- --render   # NAV-001 shots/SH_NAV_STAGE.blend (ANALYTICAL + PRESENTATION) from data/simulations/wf_route_v1.json
/snap/bin/blender --background --factory-startup --python-exit-code 1 shots/SH_NAV_STAGE.blend --python tests/verify_nav_stage.py   # every frame against its route row
#   --shots <names>; --render-only; --frames <n...>; --size; --root <dir>
python3 -m unittest discover -s tests -k crew_dynamics   # PHYS-001 frames, ring field, modes, push/tether, nav gating (docs/PHYSICS.md)
timeout -s KILL 120 /snap/bin/godot-4 --headless --path godot --script res://scripts/check_route.gd   # WF_GODOT_ROUTE (route playback against all rows)
/snap/bin/blender -b --python src/wayfarer/shots/physics_traces.py -- --out runs/<stamp>-physics-shots runs/physics/<scenario>.json ...   # bake Godot traces onto proxies (+ --character <glb> ARTISTIC layer)
#   always run headless Godot under `timeout -s KILL`: a script parse error hangs it and the snap process can't be killed otherwise
```

### Claude Drive workers

`CLAUDE.md` routes substantial retrieval to `.claude/agents/wayfarer-drive-reader.md`
and exact user-authorized edits to `wayfarer-drive-writer.md`. Both use Sonnet;
Haiku is deferred until representative retrievals pass an evidence/usage comparison.
The main agent retains canon interpretation, local parameter/source-map changes,
capture/delta processing and the model build/check loop. Tiny reads can remain local
to the main conversation to avoid delegation overhead.

The workers allowlist the Drive, Sheets and Docs tool IDs observed in this user's
Claude sessions. The reader has only remote read/export tools; the writer adds
bounded Sheets value updates and Docs updates, not file creation, sharing or
spreadsheet structure changes. Neither has shell, local write or delegation tools.
Docs update scope is constrained by the worker's exact-patch instructions; its
connector tool itself can perform broader edits. Permission mode stays `default`.
If a connector is reconnected under a different ID, verify its live tool names
before updating these allowlists; do not grant an entire server as a workaround.
Synced Claude connectors may not appear in `claude mcp list`.
In Claude Code Cloud sessions the same connectors appear as `mcp__Google_Drive__*`,
`mcp__Google_Sheets__*` and `mcp__Google_Docs__*`, so a worker allowlisted by
instance ID has no Drive tool there and returns BLOCKED; until the allowlists
cover the cloud names, the parent session does the bounded reads itself.

Start a new Claude session to load the new agent directory. For a read check, ask
for the reader to retrieve a known bounded range with its units, status and source
metadata, and compare it to direct evidence. Test owner discovery and a range with
formulas/notes as well before trying Haiku. Compare elapsed time and actual usage,
including retries and main-agent review. No cost or speed improvement is assumed.
Exercise the writer only during a real authorized edit: supply the exact patch and
expected old contents, then review its before/after and read-back receipt. Missing
tools or changed preconditions must return to the main agent without mutation.

First real runs (2026-10-09, Sonnet, no Haiku comparison yet):
- **Reader.** Drift check over the IGNITION and Wayfarer workbooks, the request Doc sections and a status range: 190 s, 14 tool calls,
  about 61k tokens, no retries. Its drift verdict and Doc excerpts matched direct reads. `read_doc` output for the 80k-character Doc
  came back as one JSON line too long for Read/Grep; the reader fell back to the Drive text export, which drops comments and authors.
- **Writer.** Six Doc questions and three status cells: it stopped at its 16-turn limit mid-task (24 tool calls, 110 s) and finished
  when resumed (37 tool calls, 193 s, about 65k tokens in all). It used `requiredRevisionId` on every Doc write, kept the new paragraphs
  off the next heading's style, and found and repaired one dropped sentence itself. It replaced a long cell's first sentence by
  rewriting the whole cell, so the main agent compared the rest against its own earlier read.
- The writer stopped at its 16-turn limit twice (a long Doc read overflows to a file it can only Grep), so its limit is 30.
  Give it one file per hand-off, or a long edit list in parts. The main agent still reviews each receipt.

### Workflow commands

Each command prints short JSON:

```bash
python3 tools/workflow.py checks [paths] [--base REV] [--run]
                                                     # what a change selects: tests, build target, inspection groups, Godot checks, with reasons; --run runs the tests,
                                                     # the changed modules' own tests (tests/test_<module>.py) dispatched first with their verdict printed as
                                                     # soon as they end, then the rest in the same run; a file edited during the run voids it and reruns once.
                                                     # The web job's untracked output trees (_site/ with viewer/build.json, _characters/ with characters.json)
                                                     # are generated, not inputs: they neither widen the selection nor void a run (generated_outputs_skipped);
                                                     # such a folder without its manifest or with a tracked file still counts as an unplaced change
python3 tools/workflow.py pipeline --quick [--target T|auto] [--tests auto|all|none] [--inspect auto|all|none|<groups>] [--quality draft|material|review|look] [--rebuild] [--expect PREFIX...]
                                                     # the modeling loop: spec -> selected tests -> build (only assets whose recorded inputs changed; --rebuild: all of them) -> [scoped inspection] -> fingerprint diff -> draft COAST previews
python3 tools/workflow.py pipeline [--target T] [--previews auto|none|<preset>...] [--quality Q] [--expect PREFIX...]
                                                     # spec -> all tests -> build -> whole-ship inspect -> fingerprint diff -> scene report -> Cycles previews, once before a geometry commit
python3 tools/workflow.py accept runs/<pipeline run> <name>   # intended geometry change: new baseline references/baseline_<name>
python3 tools/workflow.py report                     # compact scene report of references/p1_validation.json (no Blender)
python3 tools/workflow.py readback [--install]       # owner measurement readback of the saved vehicle (~10 s): runs/<stamp>-readback/{readback,station_map}.csv + readback.md; --install copies to references/p1_*
python3 tools/workflow.py route-import [--check]       # NAV-001: 23_ROUTE_FRAMES of the route_frames capture -> data/simulations/wf_route_v1.json, refused unless 25_ROUTE_VALIDATION rows 2:13 PASS
python3 tools/workflow.py frames-import [--check]      # FRM-002-2026-10-10 (15!A125, C-017/C-018): time-tagged channels and phase/event streams -> data/simulations/wf_flight_frames_v1.json; UNKNOWN (null) until Sheets releases a table, refused on import-fidelity failures
python3 tools/workflow.py sources <term>             # source records and the parameters that cite them
python3 tools/workflow.py drift --since <UTC>        # hook-saved Drive metadata vs data/source_sync.json
python3 tools/workflow.py capture references/drive_capture_<date> [--file <key>=<xlsx>]   # exports -> evidence
python3 tools/workflow.py delta references/drive_capture_<date>   # cell delta -> delta.json + delta.md
python3 tools/workflow.py sync commit references/drive_capture_<date> --note "<what was done>"
python3 tools/workflow.py deps [status|fetch|install] [--optional]   # character dependencies: assets/external/manifest.toml, cache outside the repo
python3 tools/workflow.py characters [--only <ids>] [--no-fit] [--stages build rig export fit]   # MPFB humans: build, rig review, glTF + Godot check, in-ship fit (docs/CHARACTERS.md, ~2 min); `--only` replaces just those characters' entries in the tracked reports
python3 tools/workflow.py runtime-check [names|auto]  # Godot checks in godot/ against the published package, refused (STALE) unless its inputs and tool versions match build_identity.json
python3 tools/workflow.py web [--pipeline-run runs/<quick run>] [--out DIR] [--native] [--no-play] [--release]   # --release (main CI) refuses a tree whose tracked files differ from HEAD and always runs the native Godot checks; without it a play package whose input key and platform match an earlier all-PASS run reuses that verdict (~/.cache/wayfarer/play-checks, a missing, corrupt or partial record runs them); the six native checks run side by side (WAYFARER_PLAY_JOBS, default min(6, cores)), each Godot with its own XDG user dirs; WEB-001/002 website from the saved assets: start page, Explore Ship (Draco COAST GLB, three.js), Explore Interior and Explore Exterior (one Godot Web build of the walk and EVA Operations, tools/web_play.py; a core pack plus ship, walk and suit-and-drone packs, each experience downloading only its own, #122), review, release.json (web/README.md, ~4 min)
python3 tools/story.py --out DIR      # the website's Engineering pages alone (story, lab entries, problem register, 3D compare, build sequence); no Blender
python3 tools/web_check.py <site> --out DIR --chrome <binary> [--record] [--live URL] [--part main|main-viewer|main-play|equivalence|walk] [--frame-shell <chrome-headless-shell>]   # headless-Chrome walk: loading isolation, the home page's Ship button into the light 3D ship and Back (main-viewer), viewer from its direct link, play, switching, browser-vs-native recording (walk, EVA, worker, inspection), phone, touch; --frame-shell runs equivalence with frames on demand (~5 min instead of ~46); CI parts: main-viewer, main-play (+ phone viewer), walk, equivalence (+ review pages; on a live check they follow the viewer); Godot sessions draw at device pixel ratio 0.5 (desktop) or 1 (phone) after their first view
python3 tools/web_check.py <site> --merge DIR... --out DIR [--record]   # one report (and release.json tests) from the parts' check.json; CI runs each part on its own runner
python3 tools/explore_check.py <site> --out DIR [--chrome <binary>] [--profiles phone landscape desktop]   # Ship (the light 3D page) on its own, served like Pages (gzip, max-age=600): cold and repeat wire, no Godot file, parity with the viewer, touch/mouse/keys, still draws, the ways on, no-WebGL fallback, the home page's Ship button by tap and Enter with Back/Forward and the direct viewer link (on demand, not in CI)
python3 tools/candidate_review.py bundle <site> --out DIR --against origin/main   # EC-6: one self-contained HTML of an unreleased revision (first-look model, gzip-embedded with its SHA-256; candidate vs released model identity; Bow, Stern, Habitat rings views); refuses a site whose parts disagree. CI builds it on every branch and links it unzipped in the run summary
python3 tools/candidate_review.py check <file.html>... --out DIR [--chrome <binary>]   # each file as desktop and phone: integrity, CANDIDATE header with its revision and model, the three views, turn/zoom, a tampered copy refused; two files must name different revisions (on demand)
python3 src/wayfarer/representation.py holo-style --manifest <manifest.json> --out <wf_holo.json>   # WEB-003 hologram colours per node (runtime-export, web play build; the viewer's holo-<hash>.json)
python3 tools/web_check.py <site> --out <dir>      # headless Chrome check of that site under /ignition-wayfarer/: framing, orbit, zoom, pan, reset, presets, picking, phone touch
python3 tools/workflow.py prune [--delete RUN...]     # AGENTS.md step 6 candidates in runs/ with sizes; deletes only named, approved candidates
python3 tools/workflow.py module list|show|contracts|build|validate|preview|publish|rebind <module|pack|assembly> [--integrate]
                                                     # modular detail (docs/MODULES.md): a pack's own detail assets, screens, readback and publication
python3 tools/workflow.py module export-authored <assembly> --id <ID> --objects <names>
                                                     # ART meshes of a detail asset -> data/detail/<pack>/<id>.glb + its manifest entry
python3 tools/workflow.py assembly validate           # every detail pack's saved assets and contract against its publication record
python3 tools/workflow.py eva [--no-renders] [--no-route] [--only <stages>]   # EVA suit: build on the saved pair, coverage/envelope/hold checks, access-pose hulls, SP-11/12/13 study (eva_access.py, then measured and rendered in the vehicle), EVA-003 comparison (eva_sp11.py + validation/eva_sp11_study.py, rigs posed in the chambers), renders, glTF, route (docs/EVA.md, ~9 min; --only <stages> reruns part of it)
python3 src/wayfarer/eva_ops.py [--check]                     # EVA-OPS-001 package data/simulations/wf_eva_ops.json (nozzles, NNLS duty tables, N2 inventories, RC-1, hazards; the eva loop's `ops` stage); --check: CURRENT/STALE
/snap/bin/godot-4 --headless --fixed-fps 60 --path godot res://scenes/eva_ops.tscn -- --check-eva-ops   # EVA Operations: 34 checks incl. a scripted First Flight (~50 s; runtime-export check eva-ops); `-- --eva` opens the scene from the walk, `-- --shots=<dir>` writes camera stills (display needed)
```

On the public pages records sit behind folds (`tools/story_fold.py`), internal words are replaced as the page is written (`tools/plain_words.py`;
folds marked as basis keep theirs) and lab entries take their public title from `tools/story_records.py`. The engine studies that docs/MODEL.md
cites as sections 4 to 13 of engineering/vertex/ are sub-pages (`VERTEX_PARTS` in `tools/story.py`); old section links redirect to them.

Measured on 2026-10-14 on production (before → after the DEV-FLOW changes, same
assets and inputs): full pipeline 475–498 s → 252 s (tests 123–135 → 58 s,
build 73–78 → 41 s, inspect 248–253 → 145 s, fingerprint 4 s); the quick loop
98 s → about 59 s for a generator-only change (no tests; the sum of the
measured spec 3 s, build 41 s, fingerprint 4 s and draft previews 10 s); standalone `preview.py` 78 s (35 Cycles views) → 13 s (default 4 views),
10 s in draft; scoped inspection 48 s (core), 81 s (core + hull), 103 s (core +
hull, rotation, route); `runtime-export` 290 s against `runtime-check` 113 s for all
14 Godot checks or about 2 s for two; the EVA loop 537 s, `eva --only route` 8 s.
The savings came from exact speed-ups (the access pose search 29 → 4.5 s, the
rig contract about 40 → 11 s, the hull BVH contacts 100 → 35 s, with identical
outputs) and from tests that evaluate only what they assert. Which check a
change needs is in the table in AGENTS.md. The
pipeline holds `.wayfarer-write.lock`, so a second session gets BUSY (exit 75)
instead of building the same assets. The geometry diff compares against the
baseline named in `references/baselines.json`.

#### Incremental builds

`pipeline --quick` skips every asset whose recorded inputs are unchanged (`src/wayfarer/build/reuse.py`, `build.py --reuse`). The full pipeline,
CI, `runtime-export` and `pipeline --quick --rebuild` build everything. `.wayfarer-build.json` beside `assets/` records, per asset, the sha256
of the saved file and of its inputs:

| Input edited | Rebuilt |
| --- | --- |
| any file in `data/`, a pure module a generator reaches, `build.py`, `common.py`, `reuse.py`, the Blender version | everything: each asset embeds the parameter hash |
| the body of a function in `components/` or `detail/pack_*.py` | the assets that ran a function of that file, seen by a trace while they were built |
| a constant, class or cached function there | those, and the assets that ran a file which takes one from it |
| a module-level statement of a detail pack | everything: a pack registers itself when it loads |
| nothing, but an asset is missing, altered or without a record | that asset |

A linked library's contents are no input of the asset that links it, because a generator links only its root collection by name; one that starts
reading a library's contents has to list it. An asset saved while an input was being edited gets no record. `--target auto` selects `all` for
every generator the build reaches, and the records pick the assets.

Measured on 2026-12-24 (#183, cloud container, 4 vCPU, build step alone, relative only):

| Build of all assets | Before | After |
| --- | --- | --- |
| clean | 160 s | 154–184 s |
| nothing changed | 183 s | 6–9 s |
| one generator body (`drones.py`, `storage.py`) | 183 s; 52 s with a hand-picked target | 7–11 s |
| one detail pack | 183 s | 32 s |
| a constant that `recipes.py` takes (30 assets) | 183 s | 123 s |
| parameters or a shared formula | 183 s | as clean |

The whole quick loop without tests went from 207–213 s to 56–58 s, for no edit and for one generator edit; the fingerprint (12–14 s) and the draft
previews (about 30 s) are now its largest steps. After four edits built one by one, all 72 files held the same data as a full rebuild of the edited
tree. A file rebuilt over itself, with or without records, may differ from one built from nothing in camera datablock names (`.001`), unused
materials and the face order of the station figures' end caps (`WF_STATION`).

Blender and the per-step timeout can be overridden with `WAYFARER_BLENDER` and `WAYFARER_STEP_TIMEOUT`.


Blender script arguments go after `--`. Every Blender entrypoint accepts `--root <dir>` so that it can run against a disposable copy of `data/` + `assets/`.

A geometry-neutral change shows 0 changed/added/removed objects in the pipeline's geometry diff. For an intended change, pass the affected object or file prefixes with `--expect`; any other changed, added or removed object, file or link is listed as unexpected and fails the run (the previews still render so the change can be looked at).

## Architecture

**Data layer (pure Python, no bpy).** `data/wayfarer_3d.toml` holds the offline spec, at schema version 5 (the source map must carry the same version). `data/source_map.toml` records the provenance of each value (workbook, sheet, range, status, revision, inspection date).

`src/wayfarer/spec.py` loads both files and runs `validate()` (about 1 s; `load()` validates identical file contents once per process and returns copies), which enforces the following:
- Every `source_ref` resolves, and its `canon_status` matches the source map.
- A `known = false` entry carries no `value`.
- An entry with `min`/`max` bounds stays within them and has `selection_status = "PROTOTYPE"`. A sourced range that is *not* a local selection therefore uses `lower_kg`/`upper_kg`.
- `evidence_ref` must resolve but is not status-compared. Use it for an OPEN sub-value that lives inside a WORKING/BASELINE row.
- LOCKED counts hold: 6 crew, 1 core, 4 channels/nozzles, 4 EYE facets, 3 radiators at 120°.
- Captured DERIVED values (rotor dynamics incl. 08!C39, DIAGNOSTIC ring comparisons 08!C37/C41:C45, cabin O2 partial pressure from `cabin_atmosphere.py`, design thrust) must be reproducible from current inputs (`validate_derived_sources`).
- The captured mass budget, EYE power rows and drive-heat calibration must reproduce the workbook formulas that tie them together (`validate_sourced_budgets`). These checks cover the burnout total, the 350 t rotating allowance, EYE/Bow Shield mass rows, the laser and electrical derivations, and 16 GW = 160 TW × 1e-4. Operating drive waste heat must stay `known = false`.
- The configuration table is consistent (`validate_configurations`, including the 0.1 g low-thrust envelope and EYE modes).
- The radiator blade envelope passes the shadow/casing/ring/exclusion screen (`thermal_geometry.screen`), and the rotor sweeps, cage, forward mount and EYE support keep their clearances.
- The PROTOTYPE fit screens are not part of `validate()`: `habitat_interior.check`, `hull_geometry.check`, `drive_manifold.check` (including the owner's accepted nozzle-placement figures, Q26), `power_storage.check`, `rotor_interface.check` and `crew_transfer.check` run on demand through each module's `__main__`, and `inspect.py` checks the built geometry.
- The owner-answer data agrees: habitat layout (240 m³ inside the usable envelope, 2/2/2 functions), facet map (each quadrant once), mass regions (match the budget's rotating allowances), flight thrust and the ~10.6° low-thrust tilt.

`derived()` computes the quantities that the geometry uses. The other pure modules:
- `thermal_geometry.py`: radiator-blade geometry, the clearance/plume screen, and `supports()`, the radiator root booms, aft stays and coolant feeds (with their expansion-loop legs, `legs()`) shared by the thermal recipe, the hull openings and the rig. It also holds the AFT-001 compliance geometry: `root_band()`, `bay_joints()`, `mounts()` (one fixed datum per blade, sliding mounts elsewhere), `coolant_feed_path()` and the `compliance()` screen.
- `radiator_health.py`: the AFT-005 radiator health display (pure, standard library): the operating-sequence steps and breakpoints, the 480-cell grid and fault order, blade-local overlay geometry, the simple driver expressions and `display()`, spec validation and the `radiator_health` rig section. `validation/radiator_inspect.py` checks the saved overlays and drivers and every posed state against it, and compares a snapshot of the fixed blade objects with the saved one.
- `thermal_budget.py`: Stefan–Boltzmann ideal rejection and area, and the DIAGNOSTIC root-calibration margin that `spec.validate` compares with the captured 40_THERMAL value.
- `habitat_interior.py`: rough pod interiors in the pod frame (+X pod axis, +Y toward the floor): the deck/overhead section solved for 40 m³ (the overhead panel under the sector skin), zone blocks, plates, the overhead hatch and its panel opening (`hatch_opening()`, HUM-001 zone 5) and the fit report (including the coast deck radius against the owner's 30 m floor radius). Shared by spec, `components/interior.py`, inspect, the shot test and the interior preview.
- `vertex_inspect.py`: the Explore Ship part inspection of the Compact Vertex Engine (records, categories with anatomy, engine placements,
  the parts' raw mesh buffer; `manifest()`); `tools/web_export.py` writes it lazily beside the GLB (`INSPECT_BUDGET`, counted apart from
  the first view), `web/viewer/inspect.js` reads it, `tools/story.py` shows its categories on engineering/vertex/.
- `vertex_structure.py` (with `fe_frame.py`): Vertex Engine 1.2 structural screen. Exact loop fields and coil forces, the inter-engine
  forces, load cases LC-01..06, member sizing against PMDS values, the reaction-ring and cluster-frame FE screens, statuses per part,
  the mass rollup, a clearance screen and the inspection block `vertex_inspect.manifest` carries. `python3 src/wayfarer/vertex_structure.py`
  prints the tables (about 9 s). `iterate_sizes` is the design loop used to choose the 1.2 radii; the build reads only the TOML.
- `vertex_magnet.py`: Vertex Engine 1.3 magnetic design closure. Field solver (thin and finite windings, conductor peak field, cluster
  sources), forces (Lorentz and energy gradient), capture screen, field lines and nulls, Boris test particles, detachment and
  flux-compression screens, degraded modes, magnet engineering, candidates M0–M4 (`[vertex_engine.magnet]`) and their structural
  consequences through `vertex_structure` (`scaled_spec`, `explicit_currents`). `python3 src/wayfarer/vertex_magnet.py` prints the
  comparison (`--particles`, `--structure`), `--optimise` re-runs the stored candidates' optimisation (about 30 min), `--evidence` writes
  `references/evidence/vertex_magnet.json` with the Pareto sweep (`--no-pareto` keeps the stored one), which `tools/story.py` reads.
- `vertex_plasma.py`: Vertex Engine 1.4 coupled plasma (`[vertex_engine.plasma]`). The 1.3 particle audit (directions, timestep, origin,
  speed, D-³He species, count- and energy-weighted shares, the adiabatic loss cone), the regime and model selection with the hybrid-PIC cost
  estimate, the coupled sharp-boundary cavity (Lagrangian thin-shell markers, a diamagnetic sheet solved against flux-conserving coils, energy
  and Newton-3 ledgers, three closures for the stagnated plasma), detachment with domain extension, thermal and T-REG screens, alternatives
  A1–A4 and gates D21-0..5. Standard library only (fork pool for the audit). `python3 src/wayfarer/vertex_plasma.py` prints the summary,
  `--quick` a reduced run, `--evidence` writes `references/evidence/vertex_plasma.json` (about 8 min), which `tools/story.py` reads for
  engineering/vertex/ section 7; the tests fail when its input hash (data and code) is stale. It never changes the engine.
- `vertex_radiation.py`: Vertex Engine 1.5 radiation and thermal feasibility (`[vertex_radiation]`). Source physics (Bosch-Hale
  reactivities, relativistic bremsstrahlung, the R2-B expanding-burn model, the energy ledger), a BVH ray tracer over the real
  `vertex_engine.mesh_of` meshes (engine and four-engine cluster with radiator blades), Klein-Nishina transport brackets, the component map,
  PMDS material screen, thermal closure against the radiators, T-REG, candidates A0–A5, alternatives, the speculative gap and gates
  R15-0..6. Standard library only (fork pool for the trace). `python3 src/wayfarer/vertex_radiation.py` prints the summary, `--quick` a
  reduced run, `--evidence` writes `references/evidence/vertex_radiation.json` (about 30 s), which `tools/story.py` reads for
  engineering/vertex/ section 8; the tests fail when its input hash is stale. It never changes the engine.
- `vertex_fiji.py`: Vertex Engine 1.6 Fiji-assisted advanced fusion and nanomaterials (`[vertex_fiji]`). The Fiji constitutive model
  M(T, H, S), the dipole-kernel field of magnetized liners (optimal and axial orientation, shell bound), liner forces and energies, the
  lattice assembly (isolation, struts, hysteresis, survival), REBCO Jc and neutron fluence, fusion levers run inside the 1.5 burn models
  (`levers()` context), the hot-ion electron-balance floor, PMDS qualification, F0–F6 closure on the 1.5 component map, canon
  reconciliation, workbook proposals and gates R16-0..7. Standard library only. `python3 src/wayfarer/vertex_fiji.py` prints the summary;
  `--evidence` writes `references/evidence/vertex_fiji.json` (about 10 s), which `tools/story.py` reads for engineering/vertex/ section 9.
  The tests fail when its input hash is stale. It never changes the engine.
- `vertex_fiji_a.py`: Vertex Engine 1.6A Fiji material limits and magnetic architecture (`[vertex_fiji_a]`). An axisymmetric bound-current
  magnetostatic solver (`cell`, `cell_field`, `magnet_field`, `solve` in SEEDED or ORIENTED mode with recoil and demagnetization) and its
  closed-form validation, geometries FG-0..FG-5 (`geometries`), unit-M influence matrices (`influence`), the FG x FM x mode matrix (fields,
  topology, energies, Kelvin forces, stresses, collapse coil response), the ray-screen exposure on the 1.5 hardware, thermal feedback, the
  REBCO neutron audit, the canon-law reconciliation, gates, Pareto set and the prepared REC workbook changes. Reads `vertex_fiji` and its
  evidence without changing them. `--evidence` writes `references/evidence/vertex_fiji_a.json` (about 15 s) for engineering/vertex/ section 10.
- `vertex_source.py`: Vertex Engine 1.6B fusion radiation source and plasma-hardware interface (`[vertex_source]`). Reactivity beyond the
  Bosch-Hale fit limits (`sv`, `sv_xs`, `t_eff`), the two-temperature power balance with every channel separate (`powers`, `solve`, `useful`),
  cases S0-S6 in three brackets (`cases`), the 1.6 floor audit, non-equilibrium and Compton trapping, the magnet sky and allowable leakage
  (`geometry`, `interface`), the combined budget and SR-1 per case (`combined`), the seven-axis feasibility map, neutrons, mission check,
  sensitivity, a limited fuel comparison, gates R16B-0..9 and the verdict. Reads the 1.4-1.6A evidence without changing it; quotes EXT-01
  (src never reads lab/). `--evidence` writes `references/evidence/vertex_source.json` (about 1 s) for engineering/vertex/ section 11.
- `vertex_dynamic.py`: Vertex Engine 1.7 dynamic lattice drive mechanism (`[vertex_dynamic]`). Audit of the engine, loads, field, pulse
  timing, radiators, ratio ledger, Fiji and animation hooks (`audit`), plasma/mechanical/electronic timescales, the four candidates (`crown`,
  `dynamo`, `petals`, `tread`), the radiation approaches, the mission-point ledger on the unchanged `vertex_source.budget` with explicit
  mechanism factors (`heat`, `budget`), mission and mass check, comparison, operating sequence, failure modes, Phase E integration plan and
  the verdict. Reads the 1.2-1.6B evidence without changing it. `--evidence` writes `references/evidence/vertex_dynamic.json` (about 1 s)
  for engineering/vertex/ section 12.
- `vertex_adaptive.py`: Vertex Engine 1.8 adaptive architecture and 3D integration study (`[vertex_adaptive]`). Audit of the built engine
  (parts, families, triangles, linked instances, effect drivers, controller and states, which families must split), the L4 carriage
  (`carriages`, re-solved to the canon stop field with `vertex_magnet`), alignment error fields (`alignment`), petals and their
  superconducting joints (`petals`), Fiji from the 1.6A evidence, four concepts with scores, the nine-state sequence and proposed controller
  properties, traced field lines (`field_lines`), browser estimates, the per-mechanism consistency table and the roadmap. Reads the 1.6A and
  1.7 evidence without changing it. `--evidence` writes `references/evidence/vertex_adaptive.json` (about 1 s).
- `vertex_engine.py` / `vertex_cluster.py`: the Vertex assets (docs/MODEL.md "Vertex propulsion cluster"). `vertex_engine` holds the Compact Vertex Engine stations, parts (category, material, evidence), interfaces, effects, mass estimate and the C-01..C-10 scalings; `vertex_cluster` the placements in the owner nozzle order, the frame and distribution routed clear of the comms sweeps, the cluster interfaces, the shared effect drivers and states, and the gap, magnetic, radiation and layout screens (`check()`). `components/vertex.py` builds VERTEX_ENGINE, VERTEX_RESEARCH and PROPULSION_CLUSTER from them; `propulsion_representation.active` chooses what the vehicle links. `tools/checks.py` maps a change inside `[vertex_engine*]`, `[vertex_research]` or `[propulsion_cluster]` to its own build target (`TABLE_TARGETS`).
- `drive_manifold.py`: the optically gated drive manifold. It holds the `[drive_manifold]` PROTOTYPE geometry (throat, smooth branch paths, lattice, seed coils, lasers, shield-plug chicane, optics, gate beams, separatrices), the normalized control properties and the single source of driver expressions (`drivers()`), `configuration_state()`, the 12 action key tables (`actions()`, `action_state()`), `couple_arm()` and the clearance screen `check()` with its findings. Shared by spec, `components/drive.py`, inspect, the rig contract and the previews.
- `drive_hot_section.py` (AFT-002): the PROTOTYPE `[drive_hot_section]` geometry around the plasma: replaceable core and throat liner tiles and the Q40 nozzle strike modules at the throat-side coils (`liner_tiles()`), the four cryogenic feed lines with their stepped shadow-shield sleeves (`cryo_feed()`), and the screen `check()`, called from `drive_manifold.check()`. The screen covers liner-to-plasma, coil, lattice and gate-beam gaps, feed clearances over the whole polyline, and `sleeve_sight_lines()`, a 3D check that no straight line passes a sleeve bore. Every OD-024/025/026 quantity stays `known = false`.
- `layout.py` (FGR-004): axial datums. AFT = −L/2 and FWD = +L/2 follow `ship.length`; RADIATOR_FRONT and RING_A are PROTOTYPE offsets in `[layout.datums]`. Every ship-frame X in the spec is `{datum, offset_m}`, resolved with `layout.x(s, ref)`; items take the datum of the zone they occupy (drive, reactor, engineering, tanks, power and thrust ring → AFT; radiator roots → RADIATOR_FRONT; rings, hubs, crew transfer, refuge, airlock, docks and service → RING_A; EYE, Bow Shield and forward mount → FWD), so a length change moves zones rather than individual numbers. `spec.validate` rejects the old fraction and `*_x_m` keys.
- `hull_geometry.py`: the station-lofted hull (spans, openings, shell quads, enclosure margins), the service fittings and refuge, and their clearance checks (including sampled primary-cage members).
- `power_loads.py` (EPS-A, PROTOTYPE): `[power.loads]` items, states and faults; `ledger()` per state (continuous, peak, time-averaged, by supply, heat per loop, exported, stored) with exact energy balance, `storage()` with the protected black-start reserve, `engagement()` for triggered defense (efficiencies, discharge limit, storage-loss heat), `audit()` of borrowed numbers, `check()`. `systems.py`: `data/systems.toml` registry, `check()` (single ownership, budget owners, OPEN masses) and `rollup()`.
- `power_storage.py` (P1-007): the sourced storage layers and nine-step black start. It holds exact energy/time/ratio quantities and a DIAGNOSTIC extrapolated pack mass, the PROTOTYPE `[power_storage]` pack boxes and OPEN interfaces, and the ride-through markers (reusing load interface positions). It runs the member/cage/hull clearance and survival-isolation screens, the CONSTANT `WF_BLACK_START` key table (`step_state()`, `action()`) and `drive_alignment()`, which requires `WF_DRIVE_STARTUP` to show steps 3–9 at the black-start frames. The survival reserve may never charge the pulse bank, and every sizing value stays `known = false`.
- `rotor_interface.py` (P1-008): the sourced hub architecture (`[habitat.transfer.*]`, S&E `16_SPACE_MECHANISMS` MEC-001…015, I5/S6, OD-002/OD-013) and the PROTOTYPE `[rotor_interface]` stack. `stationary()`, `spokes()`, `rotating()` (rotor-local frame) and `ring_stop_locks()` give exact meshes/endpoints; `interfaces()` lists the OPEN stationary and rotating interfaces, including `IF_HUBn_POWER_FEED` on the rotor-transfer point. `running()` screens radial bands, the touchdown-inside-magnetic-gap rule, lock/arm/drum/pod gaps and axial neighbours; `withdrawal()` traces every cartridge's axial exit in COAST and BURN, lists removal prerequisites and requires touchdown and fluid cartridges to come out first. `actions()`/`state_rules()` define the stow and touchdown display states (spin LINEAR, flags CONSTANT; matched spin-down). `contract()` feeds the rig.
- `crew_transfer.py` (P1-001, partial): the PROTOTYPE `[crew_transfer]` route and the OPEN `habitat.transfer.crew_path`. `stationary()` (trunk in the spine bore, spine ports, fitting and refuge connectors; HUM-001: the trunk, the human-entry connectors, the human-entry spine ports and the refuge port (`human_entry.refuge_port_clear_m`) carry `hollow`, their clear radius) and `rotating(s)` (rotor-local vestibule, struts crew tubes and their spoke brackets) give exact curve points and the vestibule ring; `pod_hatches()` holds the overhead (coast) and end-wall (burn) hatches in the pod frame. `clearances()` samples every crew part against every obstacle (hub parts and P1-008 withdrawal paths, locks, spokes, refuge, fittings, packs, mount, cage, hull, radiator envelope, drums, arms, pod envelopes with torus shield bands and rails): exact at the burn index angle, swept (x, r) profiles in coast, open-ended tubes. `fit()` holds hatch/port/vestibule placement rules, `routes()` the reachability graph and route lengths, `alignment()` the hatch coincidence, `placement()` the Art Style crew screen, `derived_constraints()` the retracted-lock radius. `vestibule(s, j)` gives each rotor's vestibule stations: the P1-001 proxy, or for a rotor in `human_entry.vestibule_rotors` (HUM-001 zone 3) a hollow chamber derived from its single spine port and the suited envelope, grown aft from the lock-pin bound. The port is the 1.6 m passage unless another rotor's withdrawal paths (`rotor_interface.withdrawal_extent()`) end aft of the rotor; then it is the largest on a 0.05 m grid whose vestibule stays one clearance forward of them (`window`; ring B: 0.90 m), and the outer hatches take its size. The clearance screen allows 1e-9 m of float noise so this derived placement passes; `rotating()` marks it `hollow`, and `crew.hub()` builds it as a shell open toward the spine. `tube_path(s, j, la)` is a crew tube's axis (root, radial collar, 45° side leg, forward elbow inside the body, radial run beside the crew spoke to the sector-centre hatch); `tube_radii()` gives the 1.6 m tubes of the rotors in `human_entry.tube_rotors` (HUM-001 zone 4, marked `hollow`) or the 0.80 m proxy; `tube_neck()` gives a tube whose vestibule hatch is smaller (ring B) a neck of the hatch's size from the chamber to a bulkhead, the tube's root, placed to leave room above the hatch frame for a seated leaf, and `tube_floor()` the radius where the full bore begins (the vestibule wall or the bulkhead), one tube radius below the collar; `crew.tube_mesh()` builds the neck and bulkhead into the tube's shell; `tube_frames()`/`tube_point()` give mitered sweep frames (normals transported along the axis, rings projected on each joint's bisecting plane) shared by the mesh, the ladder and the mannequin, and `tube_radius_at()` the exact radius of a point inside a mitered segment; `hoop_cuts()` gives the inner-hoop openings for the hollow tubes (zone 5) and `trims()` the cylinder each hollow spine port is intersected with, so it ends on its vestibule chamber's inner radius (eye-level review), and the refuge port on the refuge cavity's inner face. `bores()` lists the HUM-001 openings as cylinders for the generators' boolean cuts (connector bore through the trunk, trunk and connector envelopes through the spine, trunk bore through the connector; the hollow spine ports are among the connectors). The trunk's required gap to every non-mated part is the residual spine shell, because the spine wall separates them (`trunk_inside_spine`). `contract()` feeds the rig.
- `sector_whitebox.py` (IND-001 phase 2, HUM-001 zones 6–8): the human-scale whitebox of the sectors. `[interior.layouts]` blocks are envelopes (`habitat_interior.zones()` takes an optional `z` = [inner] or [inner, outer] and an `open` (service) face: aisle, inner, outer, fore or aft). `shapes()` draws a berth as platform, lid and panels, a couch as back, foot plate, headrest, bolsters, harness and armrest consoles, a Garden rack as reservoir, trays with their crop, lid and panels, a mess as a booth (benches with backs and a table), a treatment couch as a pedestal table with mattress and foot plate, a work bench as top, cabinet, tool wall and shelf, and an operations row as standing desks or a seated console with chairs, within the block's bounds; `components/interior.py` joins them into one mesh per block for the functions in `[sector_whitebox].functions` (rack frames, consoles and displays, and harness straps take their own materials). `figures()` places the review mannequins (aisle, berth, couch, garden, seated, operator, patient, medic). `check()` screens berths (size, clear height, the access strip at the open face, steps, the axis against the spin, aft down), couches (size, the free strip in front, reach to the burn-go console), hygiene, headroom, racks and benches served from one face (depth, the strip in front, reach to the top tray, which way the worker faces against the spin axis), mess seats, operations stations, the treatment couch, the mannequins, the 12A program (`[sector_whitebox.program]`) and the Garden's rack volume against the owner's per-ring share (Q50). It runs on demand; `studies/induction_sectors.py` renders variants (plan, section, aft-down section, eye level) with cameras per function.
- `route_fitout.py` and `characters.py` (IND-001): the cultural fit-out of the entry (`[route_fitout]`, built into WF_SERVICE by `components/fitout.py`; 3.1 adds `trunk_elements()`, `landing_elements()` and `sector_sign()`, which `fitout.build()` builds with WF_CREW_TRANSFER, WF_RING_SECTOR and each interior; 3.2 adds `sector_elements()`, `seraph_elements()` and `service_recess()`, built with each furnished interior, and the screen `sector_check()`; `python3 src/wayfarer/route_fitout.py` prints the checks) and the induction figures with their staging and cameras (`[characters]`, built into `assets/characters/` by `components/figures.py`; 3.3 adds `couch()`, the newcomer on the treatment couch, built by `figures.couch()` in the vehicle frame; 4.2 adds `STAGE_VIEWS` and `stop_views()`, each induction stop's eye-level view (`[induction].stops` `view`) for the stills, the shot and the runtime). Both are PROTOTYPE layers that never change engineering geometry; `studies/induction_*.py` render the unpicked variants.
- `human_entry.py` (HUM-001 zones 1–5, the refuge leg and the thrust review): the primary boarding port, the trunk, the rotary vestibules and crew spokes of both rings, the sector landing and the storm refuge's entry as a hollow, human-scale route (`[human_entry]`, PROTOTYPE; 15!A86, 14!A32). `stations()` derives the chamber and node radius from the hatch hinge and leaf, places the chamber inside the collar by the shared clearance and the node floor one swing clearance below the open inner leaf; `shells()` (revolved pressure shells down to the trunk node and the inboard neck, kind `service_fitting`), `fixtures()` (hatch frames, handrails and brackets, lights, panels, valves of chamber and node; kind `entry_fixture`), `trunk_fixtures()` (trunk handrails, brackets and lights, clipped by `clear_spans()` around every branch in `openings()`, a short rail on each side of the refuge port at its angle, and the thrust ladder: stiles, brackets and rungs as `rods`, the fall-arrest rail and its end brackets), `trunk_ladder()` (the thrust review's ladder at `trunk_ladder_deg`: stile radius and half-angle, floor to top, where `clear_spans(margin=0)` first stops either stile line, rung stations and the rail), `hinge()`/`leaf_local()`/`leaf_points()` (outer leaf into the chamber, inner leaf inboard into the node), `vestibule_station(s, j)` (rotor j, default ring A), `vestibule_fixtures(s, j)` (rotor-local rails, light strips trimmed to the chamber, outer-hatch frames of the port's size as `tube` fixtures and the transfer panel, parented to the rotor), `ring_fixtures(s, j)` (everything that rides on rotor j), `mannequin()`, `trunk_mannequin()`, `vestibule_mannequin(s, j)` (rotor-local, placed at the index pose by `at_index()`; ring B's guides carry `ring_tag()` `_B`), `spoke_fixtures(s, j)` (each tube rotor's crew-tube ladders on the wall away from the spoke, from one end gap above the vestibule wall or bulkhead: polyline stiles through the elbows, rungs on the deck-referenced `rung_heights()` grid and brackets as `rods` segment lists, the fall-arrest rail on the ladder's centre line resting on the rungs (`arrest_rail()`) with its wall brackets where no rung carries it, light strips, the tube-side hatch panel), `spoke_mannequin(s, j)` (on the ladder of rotor j's spine-port sector, `vestibule_port_sectors`: ring A's at about 0.2 g, ring B's near the top of the run, each clipped to the rail by an arrester and link), `ladder_push(s, j)` (the spin lean and the Coriolis push across a tube ladder: which direction pulls the climber off the rungs, the neutral speed, the apparent overhang at `climb_review_speed_m_s` and the unobstructed fall speed), `landing()` (zone 5 stations in the sector frame: hatch frame and seat, closed and slid leaf, stile line and ends, landing well, chase), `landing_fixtures()` (built into the shared `WF_RING_SECTOR`; a `tube` with r0 0 is the leaf disc), `landing_mannequin()`, `landing_aisle_view()`, `refuge_station()` (the refuge leg: the port off the trunk, the inner pressure wall, the hoop-rail stations, one occupant station per rated occupant inboard of its anchor rail and the circulation radius between them and the inner-wall fixtures), `refuge_fixtures()` (hoop and anchor rails with brackets, light strips, the refuge panel; built in `WF_CREW_TRANSFER`; `hull.service()` builds the inner wall, kind `refuge_wall`), `refuge_mannequin()`, `trunk_climber()` (on the trunk ladder with aft down, its eye level with the refuge port, clipped to the rail), `cameras()` (the non-canon guides in the vehicle file), `route()` (the boarding route keyed `A1`…`B3`: to each sector of both rings as a zone-tagged world polyline at the docked pose, through ring B's necks, plus the upright walk to the aisle; `R`, zone `R`, from the trunk up the refuge port and half way round the refuge at the circulation radius; and `E`, the emergency approach, forward along the trunk from the nearest spine port aft of the refuge, up the same port and round the other half; IND-001 adds the induction ring's legs between sectors, `A1-A3` and `A3-A2`, and on the route ending in each induction sector the upright aisle walks to its stops), `induction_stations()` (each sector stop's station: its `pose` figure from `sector_whitebox.figures()`, where it stands on the aisle and its review camera), `induction()` (the `[induction]` stops with a point each and the legs in order, the way back as `-A2`), `induction_graph()` (IND-001 5.1: the rig's `induction_route`, with the rail, stops, sequence, legs, ladders and openings under semantic IDs; a waypoint's zone is that of the segment ending there), `induction_sequence()` (IND-001 4.1: `[induction].sequence` checked against the configurations and the stop order, each stop's operating state, ring rate and spin gravity; stops off the ring need the rings stopped), `induction_figures()` (the induction sectors' review figures in the vehicle frame) and `route_bodies()` (the suited body sampled along it: two chords of the route while floating, upright on the deck; a stop walk's zone is the stop's key). `check()` screens the clear passage to the trunk, the hull gap, both leaf swings, fixture intrusions, neighbours (crew-transfer obstacles, keels, ties), the trunk fixtures against the branch openings, each vestibule chamber and its fixtures against its spine port's passage, the suited envelope through each port and around each annulus, each crew tube's fixtures against its bore, its hatch panel's reach and the suited envelope swept along its axis (ring B: and through its neck), the landing's leaf sweep, well, fixtures and every function's blocks, the suited envelope down the hatch axis and across to the aisle, the refuge port against the suited envelope, the refuge fixtures inside the cavity's walls and out of the port, the occupant stations (inside the cavity, clear of each other and of every fixture but their own anchor rail) and the circulation annulus, the emergency route (the refuge port rails within reach of crew beside the rim, the distance, rungs and time at the review pace from each sector's aisle to the refuge, and the spin-transfer speeds at each spine port), the thrust review (`trunk.thrust`: the ladder from the floor, the rung at each branch sill it passes, the near stile's gap to each mouth and the rail's distance from it, falls from each step-off at the LOW_THRUST limit and the First Ignition peak, and per sector the drop to the spine port, the trunk climb and the legs steeper than `steep_leg_deg` with aft down), the induction legs' lengths and rungs and each sector stop's station and way to the refuge (`induction`), and all nine mannequins' fit and reach; each spoke row carries its `ladder_push` and `arrest_rail` (length, clip-on gravity, the drop to the deck where crew unclip). The climber's fixture gap also measures body samples against each fixture's exact solid, since a long rod's surface samples are metres apart.
- `layout.spine_core()` / `spine_radius_at()` (HUM-001 zones 2–3): the forward spine core (`prototype.spine_core_*`, r 0.95 m from just aft of the ring-A vestibule to the forward end, a cone to the aft `spine_radius_m`). The hubs, vestibules, trunk, refuge and storage obstacle use the core radius; the drive end keeps `spine_radius_m`.
- `common.cut()` applies EXACT boolean differences (or, with `operation='INTERSECT'`, intersections) of closed cylinders (`cylinder_mesh()`) to a generated mesh and deletes the temporary cutters; `revolve_mesh()` revolves a closed (t, rho) profile about any axis. Only the HUM-001 openings and trims use them.
- `sim_rig.py`: the rig anchor frames, the massless simulation proxies (`proxies()`: shapes posed in anchor frames, with realizations and motion) and the `data/simulations/wf_sim_rig.json` contract.
- `flight_timeline.py` (FUT-004): the First Ignition timeline. `phases()` expands `[flight_timeline.phases]` (induction entries from `[induction].sequence`) into frame spans; `rotor_segment()` and `drive_segment()` re-time the rotor and drive key tables; `track()` plays them phase by phase and checks each hold ends at its configuration's state; `channels()` adds the forward-defense, radiator, EYE, configuration and kinematics channels; `sample()` evaluates every channel at a frame or mark; `bind_frames()` gives every channel its authority (presentation / sheet-import), adds the `frames.*` channels of `tools/frames_import.py` (no keys while UNKNOWN) and marks the presentation channels that stand for them; `validate()` (called by `spec.validate`) checks the structure and, at every frame, the rotor rules, locked rings under thrust and the 07!A39 radiator order; `control_values()` maps a sample onto the controls and `caption()` writes a mark's preview header. FUT-005: `sim_rig.flight_timeline_contract()` (rig section, contract 19) and `inspect.timeline_checks()` (every mark on the saved vehicle).

- `materials.py` and `material_physics.py` (PMDS, docs/MATERIALS.md): load and validate `data/materials/*.toml` (purposes, catalogue,
  applications, appearances; `load()` validates identical contents once per process), look up records, give each asset its display-material
  bindings (`asset_bindings()`) and the hash of the records they use (`asset_hash()`, `affected_assets()` for the change selection);
  `material_physics.get_property()` evaluates a property at a temperature with its unit and provenance and never extrapolates,
  `require()` refuses unknowns, `conduction_drop()` solves 1-D conduction, `screen_application()` gives EXCEEDS_LIMIT /
  NOT_EVALUABLE / WITHIN_CHECKED_LIMITS with structured reasons, `INTEGRATION` is the spec-to-catalogue dependency table that
  `spec_crosscheck()` evaluates, and `reference_value()` / `compare_to_reference()` are the read-only adapters for engineering modules;
  `materials.evidence_counts()` counts the verification states. `common.bind_materials()` (on every save) writes the IDs into the assets; `common.material_views()`
  builds the two view layers in memory.

All of these are imported by both system Python and Blender's Python 3.13, so they must stay standard-library only.

**One vehicle, configuration presets.**
- `[vehicle]` names the one saved vehicle file (`WF_WAYFARER_001`) and its `saved_preset` (COAST). The geometry is the same in every operating state: rings never retract, radiators are fixed (R1/R8), and there are no rotor-bay doors (H3).
- `[configuration.*]` entries are the owner's operating tuples (`11_OPERATING_CONFIGS`), used as presets on that file. Each carries:
  - drive OFF/ACTIVE with `max_accel_g`;
  - habitat state ROTATING or STOPPED_LOCKED;
  - radiators `FIXED`;
  - `controls` (`ring_spin`, `ring_lock`) for the rotor controls;
  - `thermal_load` and `eye_mode`.
- An unbuildable configuration names its `known = false` inputs (DAMAGED).
- A rotating habitat with an active drive must stay at or below `habitat.low_thrust_limit` (0.1 g); above it the rings are STOPPED_LOCKED (`08!A47`, MEC-011).
- Never add a vehicle file per state. Scripts pose a preset in memory with `common.pose_configuration(s, name)` (rotor controls, then the drive display); never save a posed vehicle.
- Retired generated files are listed in `RETIRED` in `build/build.py`. A full build moves each one to its folder's `milestones/<stem>_RETIRED_<UTC>.blend` after checking that it holds no `ART_*` or unowned content; nothing is deleted.
- The drive is a state control the same way: `DRIVE_MANIFOLD_CTRL` in `WF_PROPULSION` holds normalized 0–1 properties (drive, seed field, lattice, lasers A/B, gates L1–L4, flux shares 1–4, nozzle field, plasma visibility). 60 simple-expression drivers read it, and it is saved NEUTRAL (drive off) with no animation data. Four of them (P1-006) set the end of each exhaust's display run from `thrust_level`, a configuration setting that the actions never key: the configuration's sourced `max_accel_g` ÷ the highest drive-ACTIVE limit (LOW_THRUST 0.067, the 1.5 g configurations 1.0), shown as a run of `exhaust_length_m × thrust_level^0.5`. It is saved at 1.0, so the saved geometry holds the full run; exhaust velocity and mass flow stay `known = false`. Six drivers hide the `DRIVE_DEBUG_*` instances unless `magnetic_field_debug`, `separatrix_debug` or `optical_debug` is ≥ 0.5. These drivers live inside WF_PROPULSION on purpose: an override of the propulsion assembly remaps them, but it would not remap a driver in the vehicle file. The flux shares are the commanded input; gates and lattice are display-only, with no invented coupling. Pose with `common.pose_drive_state(drive_manifold.configuration_state(s, name))`. The 12 `WF_*` actions are stored unassigned. Optical power, wavelength, response time, coupling and the throat field profile stay `known = false`. N1–N4 = `Nozzle_01–04` follow the owner map (+Y+Z, −Y+Z, +Y−Z, −Y−Z); `WF_FLUX_CHANNEL_FAIL` isolates one channel and derates its opposite, and the vector limits are rig data and preview cones only.

**Build layer (Blender).** `build/build.py` orchestrates the dependency chain:
0. Detail assets (`assets/wayfarer/detail/WF_DETAIL_<assembly>.blend`, one per detail-pack assembly, docs/MODULES.md), each linked into its
   host by `components/detail.attach()` at its anchor before the host is saved. A `DETAIL_<assembly>` target rebuilds only that file
   (several joined with `+`); a host target also rebuilds the details anchored on it. Committed authored meshes (`data/detail/<pack>/*.glb`)
   are imported into their detail asset here (`components/detail.import_authored`).
1. Components (`assets/wayfarer/components/WF_{NOZZLE,RADIATOR,RING_SECTOR,INTERIOR_HABITATION,INTERIOR_WORK,INTERIOR_GARDEN}.blend`). The interior components map to the pod functions through `interior.components`; the habitat recipe parents the matching one to each pod as `Interior_r_j` with an identity local transform.
2. Subsystems (`subsystems/WF_{STRUCTURE,HABITAT_A,HABITAT_B,HABITAT,STORAGE,SHIELDING,SERVICE,POWER_STORAGE,ROTOR_INTERFACE,CREW_TRANSFER,EYE,DEBUG_MAGNETICS,DEBUG_SEPARATRICES,DEBUG_OPTICS,PROPULSION,THERMAL,HULL}.blend`). The ring assets `HABITAT_A`/`HABITAT_B` are built first and linked by the habitat assembly `HABITAT`, not by the vehicle (as the `DEBUG_*` overlays are by `PROPULSION`).
   - The three DEBUG libraries are built before PROPULSION, which links them as `DRIVE_DEBUG_*` instances. Their hide flags are driven by the drive control's toggles, saved off. Vehicles never link them directly. `--target PROPULSION` rebuilds all three first, and a `DEBUG_*` target also rebuilds PROPULSION.
   - SERVICE holds the airlock, docking ports and refuge.
   - POWER_STORAGE (P1-007) holds the storage packs, their OPEN interfaces, the ride-through markers, `POWER_STORAGE_CTRL` and `WF_BLACK_START`.
   - ROTOR_INTERFACE (P1-008) holds the stationary hub segments, fluid cartridges, spokes and stationary `IF_HUBn_*` interfaces. The rotating drum/rings (parented to `Rotor_n`), the ring-stop locks, `ROTOR_n_MECH_CTRL` (saved at the COAST preset; `spin_fraction` drives the rotor rotation, or, with `spin_integrated` 1, the integrated `spin_turned` from `rotor_interface.spin_turned()`, FUT-007) and the `WF_RING_STOP_LOCK`/`WF_ROTOR_TOUCHDOWN` actions (one slot per rotor control) are built by the habitat recipe via `components/rotor.py`.
   - CREW_TRANSFER (P1-001) holds the stationary crew trunk, spine ports, connectors and their `IF_CREW_*` interfaces. The vestibules, struts and crew tubes with their `IF_VESTIBULE_*`/`IF_CREW_TUBE_*` interfaces are built by the habitat recipe via `components/crew.py`, parented to `Rotor_n`. The interior components carry `IF_POD_OVERHEAD_HATCH` (pod x −1.3).
   - HULL is linked last and only when `hull.enabled`.
3. The vehicle assembly `WF_WAYFARER_001.blend`: rotors animated at ±4 rpm over frames 1–361, saved at the COAST preset; other presets are posed in memory. It also gets the `WF_SIM_*` rig empties (`build/rig.py`), and the build rewrites `data/simulations/wf_sim_rig.json` and `data/simulations/wf_first_ignition_timeline.json`.

Higher levels reference lower ones as **linked collection instances with relative paths**. `components/recipes.py` builds NOZZLE, STORAGE, EYE and PROPULSION inline and delegates the pod, radiator, structure, habitat, shielding and thermal recipes to `components/revision.py` and the hull to `components/hull.py`. Recipe dimensions come from the TOML; only cosmetic member radii and small offsets remain literals. Scripts make modules importable by prepending `src/wayfarer`, `build/` and `components/` to `sys.path`. There is no installed package.

**Ownership contract (`build/common.py`), which is load-bearing:**
- `begin()` reopens an existing asset. It refuses when `scene['wf_asset']` doesn't match. It deletes only objects tagged `wf_owner = "wayfarer.p0"` that sit solely in `GEN_<asset>`. Any other object in `GEN_<asset>` moves to `ART_<asset>`. Generator-owned groups inside GEN (`group()`, tagged `wf_owner`) are cleared and rebuilt; any other collection nested in GEN aborts the build. `move()` puts an object into exactly one collection; the vehicle file uses both for its outliner groups (`build.py organize()`).
- `tag()` stamps each generated object with `component_id`, `canon_status`, `geometry_status`, `source_ref` and `representation = REP_PROXY`.
- `save()` makes a timestamped backup to `milestones/` and keeps the newest three per asset (`*_RETIRED_*` files stay). It embeds `WF_SOURCE_SNAPSHOT` and `WF_PROVENANCE_SNAPSHOT` texts plus their SHA-256 hashes, and it rewrites direct library paths to relative.
- Because of these hashes, **any edit to either TOML makes every saved asset stale until a full rebuild**, and `inspect.py` asserts hash equality.

**Validation, presentation and studies:**
- `validation/inspect.py` reopens the production assets (never `work/`). It checks hashes, unique IDs and relative links, and that subsystem interfaces pair (`IF_RAD_*_HULL*` meets `IF_SECTOR_*`). It also checks:
- the configuration metadata on `WF_ROOT`, the rig contract and anchor/interface coincidence;
- EYE facet quadrants against `eye.facet_map`, and pod floor direction (outward in coast, aft in burn);
- rough interiors: component blocks match `habitat_interior`, each pod carries exactly the interior of its function in its own frame, and at every sampled frame each deck follows its pod with "up" toward the spin axis in coast and +X when stowed;
- fixed radiators: the thermal file has no hinge, action or radiator articulation control: its only control is the display-only `RADIATOR_HEALTH_CTRL` and its only drivers are the overlay hide drivers; blade matrices are identical in every preset and control state; cells are checked against rotor-sweep and hull contacts;
- the hull envelope, and the BVH intersection test of hull, service fittings, refuge, P1-007 storage packs and P1-008 rotor mechanisms (spokes may touch their cartridge) and P1-001 crew parts (designed contacts listed below) against all geometry;
- P1-007 power storage: pack vertices and interfaces match `power_storage`, OPEN flags on tie/charge/feed/isolator/ride-through interfaces, ride-through markers coincide with their load interfaces, the control is saved at step 0 and `WF_BLACK_START` matches the key table (CONSTANT);
- P1-008 rotor interface: stationary vertices and spoke/lock endpoints match `rotor_interface`, rotating parts sit in the rotor frame with identity local transforms, OPEN flags on `IF_HUB*`/`IF_RING_STOP_LOCK_*`, `IF_HUBn_POWER_FEED` meets the ride-through and rotor-transfer interfaces, controls are saved at the COAST preset, and both actions match the per-slot key tables;
- P1-001 crew transfer: stationary curves and interfaces match `crew_transfer` (HUM-001 hollow parts are meshes inside their outer radius with no vertex left inside their `bores()` cutters or outside their `trims()`; the trunk and refuge fixtures match `human_entry.trunk_fixtures` and `refuge_fixtures`), rotating parts sit in the rotor frame with identity transforms (each hollow vestibule stays inside its ring envelope with an empty transit cavity, the hollow crew tubes are mitered shells with every vertex between bore and outer wall (on ring B, below the bulkhead, between the neck's bore and wall), each ring's inner hoop is open along each tube (ray casts), and the vestibule and spoke fixtures match `human_entry.ring_fixtures` and ride on their rotors; zone 5: the sector skin keeps the envelope's extent, its volume is the envelope less the cavity and the hatch opening, rays pass the opening and the overhead panel's hole, and `WF_RING_SECTOR` holds exactly the landing fixtures), tubes (coast) and collars (burn) end on their pod's hatch at frame 1, OPEN flags on `IF_CREW_*`/`IF_VESTIBULE_*`/`IF_POD_END_HATCH`, and stationary crew interfaces pair by name. Crew trunk, passages and vestibules join the BVH set; designed contacts (passages into the trunk, vestibule, fittings, refuge and pod hatches, trunk in the spine, struts on the vestibule, spoke brackets on the tubes, HUM-001 fixtures on their shells, the trunk, the vestibule, the tubes and the refuge, the refuge's inner wall on its shell and around its port) are skipped symmetrically;
- the rotor animation;
- the HUM-001 route sweep (`route_sweep()`): the suited body of `human_entry.route_bodies` every 0.1 m along the boarding route to each sector of both rings and into the refuge from the dock and from the spine ports (route `E`), against every evaluated surface (mannequins and the standing deck left out), DOCKED with the entry leaves opened in memory; the least margin per sector and zone goes to `human_entry.route_sweep` in the report;
- the drive manifold: hierarchy, the neutral saved control, every driver expression and target against `drive_manifold.drivers()`, every action fcurve against the key tables, debug layers hidden when saved (each toggle shows exactly its own layer), and each configuration and action key posed through the linked drivers (mismatch < 1e-5), with a hull-contact check at the widest pose.
- `presentation/preview.py` defaults to Workbench previews in memory and never saves cameras or lights into the assets. It poses each preset in memory with `common.pose_configuration`.
- `presentation/drive_preview.py` renders the drive review targets from the vehicle file at the HIGH_POWER preset (`--state`). In memory it hides the hull, habitat, thermal and EYE, and replaces the envelopes and the `WF_STRUCTURE` cage with translucent copies. It uses no section cut, because a cut opens tubes into black interiors. The engineering mode switches the debug toggles on. It saves nothing.
- `presentation/hero_preview.py` poses the vehicle at FIRST_IGNITION and applies `[look.exterior]` in memory. Display layers are hidden, and the materials on hidden kinds go transparent, because the glow steps are shown by hide drivers. Every material copy turns proxy grey, the hot-face cells emit at `look.exterior`'s strength and the drive plasma casts no light. One sun and AgX render it. It saves nothing.
- `presentation/interior_preview.py` links one pod shell and one interior component into an empty scene, hides the pressure envelope and overhead in memory, and renders plan, section and cutaway views. It saves nothing.
- **Shots (FUT-002)** follow the rule that a shot references Wayfarer and never becomes it:
  - `representation.py` (pure, stdlib) holds the representation registry, identity keys, selectors, explode vectors and operation key tables, plus `shots/shots.toml` validation. Identity is the instance path plus `component_id`, because components are reused.
  - M5 options: `subsystems = "m5_subsystems.toml"` classifies every item (overlay colour, `subsystem` property) and enables `subsystem:Sxx` selectors in ops and labels; `camera.fit = [selectors]` fits the camera to those items only (the isolated `SH_M5_HOLO_Sxx` holograms).
  - `shots/shot_tools.py` links sources relatively and builds shot-local representation objects (`STD_`/`HOLO_`/`CUT_`) whose data is the linked source mesh or curve. Materials are object-level slots reading per-object `wf_alpha`/`wf_highlight`/`wf_color`/`wf_cut`/`wf_cap`, and explode goes through driven group empties and `SHOT_CTRL['explode']`.
  - `shots/build_shots.py` regenerates `shots/SH_*.blend` wholesale and refuses a non-generated file. Never put shot data in the assets or in `data/`.
  - IND-001 4.2 options (`SH_INDUCTION`): a source `library` (`characters` links `assets/characters/`); `cuts` instead of a fitted `camera` (shot-local copies of saved source cameras, or an induction stop's view with `camera = "stop"` (`characters.stop_views`), bound to timeline markers, each captioned from `[induction]` while it is live); `materials = "source"` (the linked materials, so lit fixtures glow, and no bevel; conceal and reveal then only hide); `controls` (display control values posed in memory with the drivers that read only them, e.g. the entry hatches open; `world()` composes the driven basis).
  - `shots/build_flight.py` (FUT-006) is not in `shots.toml`: it overrides the linked vehicle instead of rebuilding representation objects, because the timeline animates the vehicle's own controls and drivers. Create the override from the linked collection (`override_hierarchy_create(..., reference=instance, do_fully_editable=True)`), then override each `Assembly_*` instance's collection the same way and set the overridden instance's `instance_collection` to it, or the nested overrides are lost on reload. Blender 5 geometry-nodes modifier inputs are `modifiers["X"].properties.inputs.<Socket>.value`, keyable at that path.
  - Blender gotchas found there:
    - Linked objects outside a scene are not evaluated, so compose world matrices from `matrix_basis` and parents and read extents from the data; stored `matrix_world` and `bound_box` can be stale.
    - `hide_viewport` objects are not evaluated either.
    - Blender 5 ignores the new-key interpolation preference, so set `keyframe_points[].interpolation`.
    - Simple driver expressions accept `pow()` but not `**`.
- Studies live in `work/<task>/` while in progress and in `lab/` once kept but not adopted (AGENTS.md "Where things go"); the retired `src/wayfarer/studies/` scripts are at commit 038ae90, their kept results in `references/evidence/`.
- The generated JSON reports live in `references/` (current evidence files are `p1_*.json`), alongside the review markdown, the current geometry baseline (`references/baselines.json` names it) and, on a maintainer's machine only, the Drive captures. Captures and review notes are ignored by Git and never published; tests carry their own synthetic fixtures. `drive_capture_*/` hold full Drive workbook exports (`.xlsx` plus greppable `.txt` dumps and a manifest) or bounded range reads (`ranges.json`), which the source records cite as `capture`.

**Conventions:**
- Units are metres, with +X bow, −X aft, +Z dorsal and +Y left looking forward (owner axis contract, BASELINE). `WF_ROOT` sits at the origin.
- EYE facets `EYE_Facet_01–04` are owner facets F1–F4: +Y+Z, −Y+Z, +Y−Z, −Y−Z (`eye.facet_map`, BASELINE). Nozzles, tanks and ring pickups keep their own order.
- Ring node 0 lies on +Y and increases toward +Z around +X. Nozzle pickups are nodes 0/3/6/9, and sector pickups are 1/5/9.
- Interfaces are empties named `IF_*`. Anything whose mechanism is undesigned carries `engineering_status = "OPEN ..."`; inspect enforces this for rotor-transfer, hull-opening, rotor-bay (including doors), airlock, docking-port, refuge, radiator-hinge, coolant-joint, pod overhead-hatch, convergence-throat, optical-entry, optical-window and laser interfaces.
- Rig anchors are `WF_SIM_*` empties whose local +X is the axis and +Z is up. They carry an `interface_refs` string and a `sim` IDProperty dict; never store `None` in it. The centre of mass is unknown, so no COM object may exist. The mass budget has masses and qualitative regions but no positions. Contract version 5 (v4 plus the `propulsion.drive_manifold` section):
- has 27 anchors (contract version 6 added the four P1-007 storage anchors and the `power` section; version 7 adds the P1-008 `rotor_interface` section and version 8 the P1-001 `crew_transfer` section, both without new anchors); version 9 (FGR-001) replaced the radiator hinge anchors with fixed `WF_SIM_RADIATOR_0n_ROOT` anchors at the blade roots, and version 10 (FGR-002) replaced realizations with the one vehicle and its configuration presets;
- has massless proxies `WF_SIMPROXY_*` (`build/rig.py`) parented to their anchors, saved with `hide_viewport` and `hide_render` so no preview, visibility or geometry check sees them. Radiator proxies are static (motion FIXED). Inspect checks their shapes and that all rotating geometry lies inside the body and sweep proxies. Never give a proxy mass, density or a COM;
- keeps `flight_thrust` (16.18 MN) separate from `structural_design_load` (29.42 MN); never use the latter as flight thrust;
- exposes the budget, EYE loads, drive-heat calibration and low-thrust tilt without deriving a COM.


## Runtime benchmark protocol

Profile before optimizing, and compare like with like (Vertex Engine 1.2 brief, section 9). docs/WEB_GRAPHICS.md section 9 extends this protocol to the
Godot experiences, real devices and the HW / EMU / SW evidence classes.

- **Inputs.** Two sites built by `workflow.py web --pipeline-run <run>` from the two states being compared, served locally the same way,
  on the same machine. Download sizes come from the built release (`release.json`) and, for the deployed site, from the "Verify the live
  site" job log; never from estimates.
- **Browser.** Chromium (Playwright), 1280 × 800 at deviceScaleFactor 1, a fresh context per run, three runs per view, the median kept.
  Record the WebGL renderer string (`WEBGL_debug_renderer_info`). In the cloud container it is SwiftShader: those frame times are
  **software WebGL** and say nothing about GPU performance; only relative changes between the two states on the same renderer count, and
  a real-GPU measurement needs a workstation run.
- **Views.** Explore Ship default exterior; `#view=aft` (the cluster); `#view=aft&eng=N1&ov=eng` (engine drawer with the engineering overlay); `#view=aft&eng=N1&fl=M2` (computed field lines of a configuration).
- **Measures** (from the viewer's always-on `stats` and `renderer.info`): time to ready, frame time p50 and p95 over 120 frames after a
  3 s settle, draw calls, triangles, geometries, textures, JS heap, bytes transferred and decoded, request count. The play package is
  measured by its bytes and the play checks' interactive time in CI.
- **Budgets** stay as set in `tools/web_export.py` (start, viewer, play, inspection); a change that needs more is reported to the owner,
  never absorbed by raising a limit.

## Production layer (M7)

The asset standard for L4 production detail (S&E 48!A23). The owner accepted it on 2026-10-20 (M7, `L4_VISUAL_ACCEPTED`) as the
standard for later sections. A new section follows the same steps, and its elements start as `L4_VISUAL_CANDIDATE`:
- an off-switch with an empty geometry diff;
- value steps from `[production.materials]`;
- clearance screens, before/after stills (`m7_section.py` modes), a measured Godot view and an owner review.

- **Geometry:** every assembly is a detail pack (docs/MODULES.md): its manifest `data/detail/<pack>.toml` with `[params]`, its builders
  and screen in `src/wayfarer/detail/pack_<pack>.py` (`@pd.builder('<ID>')`, `pd.CHECKS`) building closed meshes from the engineering
  pure modules, and its own linked asset. `src/wayfarer/production_detail.py` is the shared core (registration, helpers, scopes,
  `standard()`); the shared tables stay in `[production]`, `[production.entry]` (the M7 panel grammar) and `[production.m8]`.
- **Objects:** `components/production.py` joins one family per assembly into one object (`Prod_<assembly>_<family>`), so
  the runtime gets a few batched meshes. A family with a bevel width gets an angle-limited chamfer, which the export
  evaluates.
- **Materials:** `[production.materials]` holds glTF-safe Principled values (`WF_MAT_Prod_<key>`). The saved asset and the
  runtime get the same finish.
- **Metadata:** objects carry `kind = production_detail`, `layer = PRODUCTION`, `representation = REP_HERO`,
  `m7_assembly`, `maturity`, `surface_class` and `source_ref = l4_production_gate`. The runtime manifest (contract v2) repeats
  them per node and adds a `production` block.
- **Colliders:** colliders stay the rig's slabs from engineering data. No physics comes from production meshes.
- **Gate:** with `[production].enabled = false`, `pipeline --quick --expect Prod_` must give an empty geometry diff. With it
  enabled, only `Prod_` objects may appear. `python3 src/wayfarer/production_detail.py` prints element counts and the
  clearance screens. `tests/test_production.py` keeps every assembly outside the route clearances.
- **Performance:** run `profile_views.gd --view=demo_entry|demo_spine|demo_ring|exterior`, three runs per view, on the same
  machine before and after. The baseline is `references/M7_PERF_2026-10-19.md`.
- **Scopes (M8):** `production_detail.scope()` returns the table that switches and labels an assembly, as its pack's `scope` names it:
  `[production]` (M7), `[production.m8]` (M8), each with its own `enabled` and `maturity`, or the pack's own `[pack]`. The manifest's `production.assemblies`
  gives every built assembly its scope and maturity, and `check_export.gd` fails a node whose maturity differs from its assembly's.
  Exterior families carry `detail_range_m` (Godot `visibility_range_end`).
- **Exterior gates (M8):** an off-diff; `pipeline --quick --expect Prod_ --inspect forward hull`; the pure screens; then
  `/snap/bin/blender -b --python src/wayfarer/validation/m8_readback.py -- --out <run>/m8_readback.json` (tags, BVH clashes against
  every forward engineering mesh, largest radius, nothing ahead of the skin's aft face; it reads the forward assets and the detail assets
  linked into them). A repeated module (the Crown sector) is gated
  on one instance first (`[production.m8].crown_sectors`). Stills: `presentation/m8_exterior.py -- [--mode xray]`.

## Godot runtime

`godot/` holds one experience, the walk (`scenes/excursion.tscn`, `scripts/excursion/`, EXC-001; docs/MODEL.md "Station-to-ring
excursion"; `learning.gd`, the UJ-013 learning stations from `wf_learning.json`), the controls (`scripts/controls/`: `WfInput` autoload, the Codex overlay, `wf_touch.gd` for MOB-001), the crew physics
it uses (`scripts/physics/`), the production-detail layer (`production_layer.gd`), the export checks and `profile_views.gd`. The
scenes and scripts of the review menu, inspector, guided walk, Demonstrator 01, navigators, timeline, life support, physics lab,
EVA drift and M5/M6 holograms are retired (commit 038ae90).

```bash
python3 tools/workflow.py runtime-export                  # build in a disposable workspace, export, check, publish godot/generated/
python3 tools/workflow.py runtime-check [names|auto]      # the checks below against the published package (STALE if inputs changed)
godot --path godot                                         # the walk (main scene)
timeout -s KILL 900 godot --headless --fixed-fps 60 --path godot res://scenes/excursion.tscn --quit-after 300000 -- --check-excursion   # WF_GODOT_EXCURSION
timeout -s KILL 120 godot --headless --path godot --script res://scripts/check_export.gd [-- --docked]   # package integrity
timeout -s KILL 900 godot --headless --fixed-fps 60 --path godot res://scenes/excursion.tscn --quit-after 120000 -- --systems --check-systems   # WF_GODOT_SYSTEMS (SYS-001)
timeout -s KILL 900 godot --headless --fixed-fps 60 --path godot res://scenes/excursion.tscn --quit-after 120000 -- --deadship --check-deadship   # WF_GODOT_DEADSHIP (DS-1)
timeout -s KILL 900 godot --headless --fixed-fps 60 --path godot res://scenes/excursion.tscn --quit-after 120000 -- --airflow --check-airflow   # WF_GODOT_AIRFLOW (SYS-002)
timeout -s KILL 1800 godot --headless --fixed-fps 60 --path godot res://scenes/excursion.tscn --quit-after 300000 -- --shared-air --check-shared-air [--strategy=purge|separate|separate_late|nocontain]   # WF_GODOT_SHARED_AIR (DS-2B: 21-case parity, a strategy played by Use and Ops)
timeout -s KILL 1800 godot --headless --fixed-fps 60 --path godot res://scenes/excursion.tscn --quit-after 400000 -- --borrowed-air --check-ship-ops [--strategy=borrow_fan_shed|borrow_fan_pump|relocate|cannibalize]   # WF_GODOT_SHIP_OPS (DS-2C on SYS-003: 11-case parity, a strategy by Use and Ops, watch, debrief, replay)
timeout -s KILL 1800 godot --headless --fixed-fps 60 --path godot res://scenes/excursion.tscn --quit-after 400000 -- --dark-bus --check-ship-ops [--strategy=shed_garden|shed_dark_b|shed_economy|keep_garden|short_reserve]   # WF_GODOT_SHIP_OPS (DS-3 on SYS-003: 9-case parity)
python3 src/wayfarer/ring_services.py; python3 src/wayfarer/ship_ops.py [ds2c|ds3]   # SYS-003's normal state and proof; every reference case's outcome
python3 src/wayfarer/ring_provisions.py [<out.json>]   # SYS-004: water, waste and food for twelve, area per person, what the cooler carries; or the package
timeout -s KILL 120 godot --headless --path godot --script res://scripts/systems/verify_ring_provisions.gd [-- <folder>]   # WF_GODOT_RING_PROVISIONS (both proofs)
python3 src/wayfarer/rings_under_way.py <folder>   # #443: the rings' months on a voyage for the game's package (about 13 s); docs/SHIP_STATE.md
timeout -s KILL 120 godot --headless --path godot --script res://scripts/systems/verify_rings_under_way.gd [-- <folder>]   # WF_GODOT_RINGS_UNDER_WAY
timeout -s KILL 120 godot --headless --path godot --script res://scripts/flight/check_ring_voyage.gd -- --with-living-rings   # WF_GODOT_RING_VOYAGE
python3 src/wayfarer/refuge_life.py [<out.json>]   # SYS-005: twelve people in the sealed refuge: stores, what runs out first, failures, ranges (about 25 s); or the package
timeout -s KILL 120 godot --headless --path godot --script res://scripts/systems/verify_refuge_life.gd [-- <folder>]   # WF_GODOT_REFUGE_LIFE (the proof and every case)
python3 lab/studies/deadship/ds3_sensitivity.py   # lab study (not the build): PROTOTYPE power values and a what-if hull path, one at a time (about 5 min)
python3 tools/web_check.py <site> --out <dir> --part training [--training systems|deadship|airflow|shared-air[-purge|-separate|-separate-late|-nocontain]|borrowed-air[-pump|-relocate|-cannibalize]|dark-bus[-dark-b|-economy|-keep-garden|-short]] [--no-touch] [--rotate] [--desktop WxH]   # in Chrome, every action by the player's key or touch button; --rotate turns the phone upright mid-run
timeout -s KILL 120 godot --headless --path godot --script res://scripts/check_route.gd    # WF_GODOT_ROUTE (route playback against all rows)
godot --path godot --script res://scripts/profile_views.gd -- --view=station|ship [--hide-assemblies=RA.EXT,..] [--hide-zone=INTERIOR]
```

`runtime-export` runs `check`, `check-docked`, `route`, `excursion`, `systems`, `deadship`, `airflow`, `shared_air`, `borrowed_air`, `dark_bus` and `characters` (CHECKS in `tools/runtime_export.py`); the
characters check needs the MPFB humans (`workflow.py deps`). Always run headless Godot under `timeout -s KILL`: a script parse error
hangs it otherwise. Godot's version comes from `WAYFARER_GODOT` (default `/snap/bin/godot-4`).

**Package.** `runtime-export` exports `wayfarer.glb` + `manifest.json` (COAST) and `wayfarer_docked.glb` + `manifest_docked.json`
(DOCKED, with the characters asset appended in memory: the `Characters` group, records with `layer` and `scene`), the rig
`wf_sim_rig.json`, the learning stations `wf_learning.json` (`learning_stations.py`), the engineer's places `wf_habitat_mentor.json` (`habitat_mentor.py`), the crew's rounds `wf_crew_routines.json` (`crew_routines.py`), the service log's cases `wf_service_log_cases.json` (`service_log.py`), the rings' water, waste and food `wf_ring_provisions.json` and its cases `wf_ring_provisions_cases.json` (`ring_provisions.py`), the limits of the rings on a voyage `wf_rings_under_way.json` and its cases `wf_rings_under_way_cases.json` (`rings_under_way.py`), the route and `wf_first_ignition_timeline.json`. The manifests record source-code and input hashes, Git
revision/dirty state, Blender version, node provenance, exclusions, triangle count, measured bounds, package checksums, `look` (changed
materials, light count) and per emitter `light` (class, colour, energy, range, emitter centre). Geometry uses metres and Blender's glTF
basis `(x,y,z) -> (x,z,-y)`: bow +X, dorsal +Y. The rig keeps its canonical Blender coordinates and declares them; unknown physics stays
`known = false`.

**Mechanisms (RT-004).** `mechanism_frames()` turns each `Rotor_n` (its control's `spin_turned`) and each `Drum_n` (`drum_sync` 1) in
memory and records the instances that move; each must match a turn about the mover's pivot and axis, and node records get `frame`. In
DOCKED, `bind()` records each closure's travel from the staged open pose as a slide or a turn about its own pivot and checks it on
every placement; the sector leaves slide from `landing()`'s open pose to their seats. The results go to `manifest_docked.json`
`induction.mechanisms`; `check_export.gd --docked` requires the route, its ring and drum bindings and a binding for every closure.

**Mesh sharing (RT-005).** `export/godot.py` shares one mesh between placements whose evaluated meshes are equal (`mesh_signature`:
positions, faces, corner normals, UV and colour layers, face materials and runtime materials); each placement keeps its node,
transform and record. `WF_EXPORT_SHARE_MESHES=0` turns sharing off, for A/B measurement only.

**Publication.** Godot imports the staged package and `check_export.gd` checks package hashes, rig/input agreement, mesh identities
and vertex bounds against the Blender measurements (2 cm tolerance). The source hashes are rechecked before publishing. A failed
build, import or check keeps the previous package; a successful one moves it to the run's `previous-generated` folder and installs
the new one, then imports it into the local Godot cache (rolled back on failure). Git tracks the project, scripts, scenes and UID
sidecars; `godot/generated/` and `godot/.godot/` are ignored and never edited by hand.

**Controls (ACI, CTRL-001).** `WfInput` holds the action registry (`BASE_ACTIONS`, per-scene `SCENE_ACTIONS`; an optional seventh
row field adds `setup`, `ask` and `share`), the profile `user://wayfarer_controls.cfg` and the overlay (`control_overlay.gd`: setup,
capture, conflicts, Controls menu, the Controls button). A playable scene sets `WfInput.context` and calls `WfInput.begin("interior"
| "exterior")` in `_ready`, dispatches presses on `WfInput.action_of(e, [its contexts])` (an action id), reads holds with
`WfInput.strength(id)` / `held(id)` and writes help text with `WfInput.keys("{exc.use}: …")`. A new action is a new row in
`SCENE_ACTIONS`; mark it `setup` only if the experience cannot start without it. `key_of` remains only for the retired review guide.
`--controls-profile=<path>` points a run at another profile; the `controls` check (`scripts/check_controls.gd`) needs no package.

**Ship session (WF-5, #89).** The `WfSession` autoload (`scripts/session.gd`) is what the walk and EVA Operations share: the session
clock (ship time since boarding; it survives a perspective change and, in the browser, a reload or a closed browser), the
visitor's place as the manifest `component_id` (and `WF_` node) of the nearest exported part, and the ship scene and manifest, loaded
once by the first perspective (`WfSession.ship_scene()`, `manifest()`) and reused by the other. A scene calls
`WfSession.enter(name, ship, locator)` in `_ready` and changes perspective only with `WfSession.switch("interior" | "exterior")`
(the walk's Outside behind More on touch or `exc.eva`, EVA's Inside or `evaops.exit`). It publishes `window.wayfarerSession` every 2 s (clock,
perspective, place, the place left from, switch times, loads); the `walk` part of `web_check.py` checks the round trip on a phone.

**Kept visit (#442).** The same record is the one visit a browser keeps (`web/play/visit.js`, `localStorage`; the tab's `sessionStorage` only where
the device has no room, and for pages opened with `?arg=`). `WfVisitRecord` (`scripts/visit_record.gd`) measures each part against the shape its owner
reads: **a change of what `WfSession.visit()` holds needs the same change in its tables**, else that part is left out and named to the visitor. The game
opened last holds the visit; an older tab stops writing. Checks: `--check-visit` (native, in CI), `tests/test_visit.py`, and on demand
`node tests/verify_visit_browser.cjs <site> <pictures>` (closed browser, two tabs, older, damaged and full store on three screens).

**Streaming (#122, #204).** `web/play/shell.html` downloads the resource packs and `WfPacks` (`scripts/packs.gd`) mounts them. Ten seconds after the
start the page fetches the other perspectives' packs into the browser's cache only (one at a time, 16 MB at most, two tries, not on a metered,
cellular or slow link nor while the page is hidden); a press joins such a fetch. A press shows its answer (`wayfarerLeavingFor`) one frame before the
scene changes; while a pack still downloads the present scene goes on and *Stay here* cancels. A failed download offers Retry, a file that the site
no longer has (a newer release) the way to the new version. The ship pack's file leaves the page's memory once its scene is loaded and held. Check:
`tests/test_play_shell.py` (the shell with a stand-in engine); measurement: `lab/studies/journey-streaming`.

**Start, idle and memory (#339).** The page downloads the start files itself. One that breaks part way, or brings nothing for 30 s, is asked for
again five times over 30 s and at once when the device is back online; then a message offers Retry, which goes on with the files that are missing.
A pack is named by its inputs, and two builds of the same inputs can differ by a few bytes, so a copy the browser kept from the release before can
have another size than the page expects; the page then fetches it once more past the browser's cache by itself.
The engine is compiled from its own download, because no browser keeps compiled code for the rewrapped answer Godot passes on. Held keys are let
go when the page is hidden or loses focus. The engine starts with `--audio-driver Dummy`
(`SOUND_COMES_FROM_THE_PAGE` in the shell), because Godot's sound output keeps a hidden tab awake; the ship's sound comes from the page, which
suspends it while hidden (Sound, below). `web_play.reuse_deleted_graphics_names` changes the exported engine JavaScript so that a deleted graphics object's number is used
again, without which the page's memory grows with every frame; it stops the build when Godot's text differs, and taking out its one call takes
out the repair. Checks: `tests/test_play_shell.py`, `tests/test_play_engine_js.py`.

**Continuity (#203).** A scene writes its part into the session on `WfSession.keeping` (before the record is written and before a change of
perspective): `walk` (`WfWalkPlace`), `habitat` (tour and engineer), `spacewalk`, `on_shift`, beside `inspection`, `worker` and `flight`. The page
reads that record and never writes progress into it: `web/play/trainee-route.js` moves the visitor's own route (`wayfarer-trainee`) on from it, puts the
button forward that goes on where they left, and shows the way back aboard on a simulation (the button `wos.place_link` in the ship line). Check:
`scenes/excursion.tscn -- --check-journey --tour` (`check_journey.gd`), and `tests/verify_trainee_route_browser.cjs` for the pages.

**Air and heat of the lesson (#355, #318).** `service_log.gd` (`WfServiceLog`, the copy of `src/wayfarer/service_log.py`) plays a log of switches, faults and
moves on `WfRingServices`, each step ending exactly where something happens, so live play, any frame rate, a reload and a replay end in the same
bits. An entry is ship time and order number; trips and limits are worked out again and never logged. Callers use `advance_to(t, max_steps)` and
show `now_s`, the moment really reached; `next_event_s()` lets a clock stop at a limit. `WfLifeLesson` runs on it and keeps its log in
`habitat.engineer.life`. The Deadship trainings stay on `WfRingServices.step`: their published reference cases are compared step by step with
Python. Check `service_log` (`--script res://scripts/systems/verify_service_log.gd`) replays `wf_service_log_cases.json`, which the browser does not get.

**Views that stay open (#317).** `WfKeptViews` (`scripts/kept_views.gd`) puts the view a visitor leaves aside instead of closing it, and all three
views share one ship under `WfSession`. A view has `park()`, which gives the ship back as every view expects it (materials, visibility, render
layers), and `resume()`; whatever `_ready` sets up for an arrival has to stand in `resume()` too. An assignment closes everything and opens a new
ship. `WfMemoryLimit` decides what may stay: phones keep nothing extra until the phone session (#144), and a tab whose last visit ended without
`pagehide` (`wayfarerVisitsDied` in the shell) keeps no spacewalk the first time and no other view from the second. While the visitor walks the
game already takes over the spacewalk's file, `WfViewCarry` starts a view's first picture where the last one ended, and `WfBehindTheHatch` leaves
out what the shut airlock hides and gets its shaders ready. A view that opens for the first time any other way shows the old picture under its own
readings (`WfHeldPicture`) while it draws one part of each kind at a time.

**Switches and the phone test (#317, #144).** `WfTrial` (`scripts/trial.gd`) lists the parts that can be turned off or on for a comparison:
`--parts=none`, `--with-<part>`, `--without-<part>`, on the page as `?arg=--&arg=--without-kept-views`. On by themselves: `lists`, `kept-views`
(computers), `carried-view`, `early-file`, `small-shadow`, `shut-hatch`, `held-picture`. Off: `kept-picture` (the helm draws the resting ship once),
`sharp-walk` (at least one rendered pixel per CSS pixel indoors), `short-windows` (2 s quality windows), `dense-corridor` (the wall plates of #350:
drawing only, no use or prompt), `refuge-store`, `start-at-refuge`, `start-under-thrust` (docs/MODEL.md, Visits to the refuge and the storeroom).
`play/<page>.html?phone-test` loads `phone-probe.js` and `phone-test.js`, plays the visit by itself with and without
the parts, and ends with one text to copy or photograph; without the switch neither file is loaded.
After a change of perspective the touch buttons answer once the new scene has drawn a few frames and half a second has passed
(`wf_touch.gd arrive()`), so a second tap cannot press what then lies under the finger. A lost WebGL context shows the shell's own
message with a way back to the kept place. The whole route on an emulated phone, with pictures, and the faults a visitor can meet:
`lab/studies/apprenticeship-acceptance` (#205).

**First shift (#251).** `WfFirstShift` (`scripts/first_shift.gd`) joins the parts aboard: the session's `first_shift` holds when it began and
ended, `side_line()` names the trunk's side line the shift leads into next (airlock, then helm), and the helm (`voyage_helm.gd`) ends it when the
voyage reaches a phase of `WfVoyage.UNDER_WAY`. The page's own record (`trainee-state.js`: `SHIFT`, the asides, `yard` = fixture and scan) stays
the page's to write; the game only reads `yard`. A new visit after an ended shift begins afresh. Checks: `-- --check-first-shift --shift`
with `--yard-scan=25:repair` (guided, by the visitor's own inputs, with a reload) or `--straight-through` (every lesson skipped)
(`check_first_shift.gd`, WF_GODOT_FIRST_SHIFT), `tests/trainee_state_check.mjs` and `tests/verify_trainee_route_browser.cjs` for the pages. The whole
shift by touch in one visit, from the Moon to free flight: `lab/studies/first-shift-acceptance` (#254).

**Short assignments (#252).** `WfAssignments` (`scripts/assignments.gd`) lists them and holds their state in the session's `assignments`: the one
under way, what it brought about, how often each was done, and `free`, the visitor's own visit as `WfSession.visit()` returns it. Beginning,
starting again and ending all open the scene anew (`WfSession.leave_for`) after `take_up_visit()` has put the practice visit or the own one in
place, so nothing of either can reach the other. The address names the assignment while it runs (`#exterior-assignment-drone`), so a reload goes
on with it and any other start ends it. Actions that lead away open the panel (`wf_touch.gd`) first. `web/play/trainee-route.js` and `launch.js`
read `free` meanwhile. Natively `-- --assignment=<id>` with the scene. Check: `-- --check-assignments --tour` (`check_assignments.gd`,
WF_GODOT_ASSIGNMENTS): all five twice in two orders, with a new start, a reload and an early end between them.

**Flight and helm (WF-9, #93).** `WfSession.flight` (`scripts/flight/flight_model.gd`, `WfFlightModel`) is the ship's flight: it reads
`generated/wf_flight_v1.json` (copied from `data/simulations/` by `runtime-export` and the web package; written by
`python3 lab/studies/flight-state/runtime_scenario.py` from the #88 study), integrates in float64 with a Runge-Kutta-Nyström step on the
scenario's fixed 60 s grid, or on `STRIDE_S` (600 s) where the plan or a coast flies through slowly varying gravity (#185, lab REPORT section 10),
and is advanced by `WfSession` every tick (`tick(dt)`: mission time += dt x warp, at most 48 steps a tick). Helm commands
(`command_helm`) cut the step under way at the next whole second of mission time, act from there and are logged at that time, so a flight depends only on its
commands, never on the warp or the perspective. `sample()` interpolates for presentation; `rel_body()` gives a body relative to the
ship in float64 (the floating origin); `save()`/`restore()` keep it in the session store at full precision. `scenes/helm.tscn`
(`scripts/flight/helm.gd`, input context `helm`) is the third perspective (`WfSession.switch("helm")`, `exc.helm`, `evaops.helm`);
`WfSession.eva_hold()` refuses the spacewalk while the engine thrusts; a start page or a mission that goes outside then does so from a ship at rest and
puts the voyage back afterwards (`WfAssignments.goes_out_from_a_ship_at_rest`). `solar_view.gd` draws the bodies (Earth and Mars from `godot/textures/planets/`,
`tools/planet_textures.py`, with `planet.gdshader` and `planet_air.gdshader`), `engine_glow.gd` the four plumes and the hot engine armour with the
model's thrust (`plume.gdshader`; places from `wf_eva_ops.json` `engines`), `key_symbols.gd` the key signs, `flight_map.gd` the map,
`helm_thumbs.gd` the helm on a phone: the buttons of the phase, the bow under the left thumb (the ship's own turn rate, its clock at 10x or 30x while
pushed), two fingers for the distance, the flight in two short lines whose tap opens the readings and the map,
`distance_test.gd` the far-coordinate test. Check `flight` (`scripts/flight/check_flight.gd`, `res://scenes/helm.tscn -- --training --check-flight`,
WF_GODOT_FLIGHT) in `runtime-export` and the web package; the `walk` part of `web_check.py` flies the helm leg on a phone.

**Drawn menus.** A menu shows what its entries have to do with each other: a place on a picture and a line to it, never a list of words
(`scripts/menus/`). `WfMenuSheet` is the whole-screen sheet, `WfMenuMap` holds the places (`WfMenuPlace`, buttons with an icon and a name) and
one `WfMenuPicture`, which says where they stand and draws what is behind them. A wide screen gets the picture lying down with its places above
and below, a tall one gets it upright with its places beside it. The ship in them is `WfShipDrawing`, the package's own solids from the side.

| Menu | What its entries share | Picture |
| --- | --- | --- |
| Where do you want to go? (helm) | direction, distance, whether the way is free | `solar_chart.gd`: true directions and orbit order on the day, distances squeezed; the way, the Sun in the way, the tanks |
| Chart table (helm, More > Chart table; H) | years, fuel, heat and the way of a message for each place, the view ahead | `chart_table.gd` in `scripts/flight/`: people round the same Solar System, `eye_window.gd` the sky ahead as a still, `course_gauges.gd` the four costs, `course_plan.gd` their numbers from the voyage's own estimate; the course waits in `WfVoyage.planned` until the helm flies it |
| Menu (a phone, in every game) | nothing: the same five lines everywhere (Map, Missions, Other places, Help, Settings) | `list_picture.gd`; `game_menu.gd` sorts whatever a scene offers beside its buttons into a line or a group of the settings, and an action it does not know lands in Missions |
| Help on a phone | where the control is on the screen | `screen_picture.gd`: the real screen, small; settings on lines |
| Touch welcome | which thumb and button does what | `welcome_picture.gd` |
| Sound (touch and keyboard) | how each source reaches the ear | `sound_picture.gd` |
| Short assignments, Distance and speed | where on the ship, how far out | `ship_picture.gd`, `distance_picture.gd` |
| Controls (F10) | what a player can do, moving first, and what each action does | `actions_picture.gd`, a card an action with its input as a chip; `controls/action_groups.gd` the groups of each experience; `settings_picture.gd` what applies to all of them. Never a keyboard or a controller drawn: nobody's is known |
| A space suit taken apart (suit-up point; any suit stand) | what each layer lies on, and what it keeps out or in | `scripts/suit/suit_picture.gd` round the suit itself (`suit_stage.gd`), with a moving cut through the layer (`suit_section.gd`) |
| Out of a turning ring | how far out on the ring, and the weight there | `eva/ring_exit/ring_exit_picture.gd`: rim, roof, spoke, still hub, main airlock |
| Trainings: the air unit, the ECLSS bay | the air and the coolant that pass through the machines | `machines_picture.gd`: the pipes' strokes travel while something flows |
| The making rooms of ring B | all the metal as one bar; warmth against field; the drone, its way and its job; the room and the way down | `scripts/making/pictures/`, one file a room |
| Trainings: ring A's air | the bulkhead, the fans or the sector a switch acts on | `ring_picture.gd` with `ring_scene.gd`: nine compartments evenly round the ring, in the colour of the gas |
| Trainings: the ops console | the line that feeds a load, the tie between the two | `power_picture.gd` |
| Trainings: the intercom | who goes where | `errand_picture.gd`: a row for every goal, a letter for every pair that can be sent |
| A machine of the rings: Touch, Open, a part's reason | the loop between the people and the machine, the way through its parts, the same scene with and without the part | `scripts/machines/pictures/`: `machine_loop.gd` (cooling: `heat_loops.gd`, power: `ring_lines.gd`), `machine_opened.gd`, `reason_picture.gd` |

The trainings' consoles (`WfTrainingConsole`, one subclass beside each training in `scripts/deadship/`) read the training and press its own
choices (`_items()`, Use for the next one, Ops to do it), so keys, fingers and checks take the same path. A finger or the mouse presses a switch
itself; arrows or the walking keys go from switch to switch, Enter does it, Esc leaves. While one is open the walk's own buttons and texts step
aside (`whole_screen` in the touch state) and the body stands still. The touch probe lists the switches as `places`, which
`web_check.py --part training` presses on an emulated phone.

**Machine panels.** A machine a visitor can see, touch and open is one file in `scripts/machines/bays/`; the walk finds it there
(`WfMachinePoints`), no other file changes. `air_unit.gd` is the example, `heat_pump.gd` and `power_lines.gd` have more than one lever. The file
extends `WfMachine` and gives:

| | What to fill in |
| --- | --- |
| Where | `bay` (the exported part, by its Blender name), `ring`, `reach_m`, `name`, `icon` |
| See | `runs()`, `in_ink()`, `out_ink()`: the lit sign over the bay (`WfMachineSign`) turns and carries both colours, or stands still and red |
| Touch | `throw_the_lever()` and `lever_name()`, or `levers()` for several; `dial()` (where the needle stands, good up to, bad from) and `also()` (other dials of the ring), from `WfRingDials` where they are shared; `said()` (one short sentence a state); `state_now()` when more than `runs()` changes the levers |
| Open | `parts()`: name, icon, one sentence, the colour handed to the next part, and a function that draws the scene with the part and without it, and `opened_says()`: what is study value and what is OPEN (`air_reasons.gd`; people, fans, molecules and drops are in `machine_look.gd`) |
| More, where the room needs it | `more_to_touch()` for a second button, `opened_picture()` for another picture than the row of parts (`WfBodyOpened` hangs them on a body), `settle_in()` to take hold of real parts of the room, `let_go()` to put them back, `sounds()` for what the open panel lets one hear, `check_in_the_room()` for what the check tries there |

Read and switch `live` (`WfLiveRing`), the one state of the rings' air, heat, power, water, waste and food for all panels, on `WfRingServices`
with `WfRingProvisions` (joined in `WfProvisionedServices`) and one log, kept in `WfSession.habitat`; never start a second model. What people do
with water, waste and food goes through `live.provide(["swap", "A"])` (the events of `WfRingProvisions.apply`, and `["ahead", days]`). It sets the
clock for every panel: `waits()` stops ship time before anybody comes to harm, `pace_h_s()` slows it while the ring warms fast. A story of days
moves only water, waste and food, in whole hours, while air and heat wait: `goes_its_own_pace()` with `WfDaysAhead`. The engineer's lesson and the trainings have their own copies, and trainings show no
machine panels. An unknown value stays out of the dial and is named open in words. `touch_picture()` and `draw_heart()` can be replaced when the
loop or the fan does not fit. Where a bay is also a learning point the machine answers Use up close and the learning point from farther off;
beside the engineer or a lever of the lesson Use goes to what the visitor looks at. Check: `scenes/excursion.tscn -- --check-machines --tour` (WF_GODOT_MACHINES), in the
web package's native checks; it visits every file in the folder.

The rooms at A 15°, A 75° and A 90° have their files too: `quiet_cabins.gd` (its lever slides the cabin's own door and takes the pumps out of the
sound), `gym.gd` ("Run it yourself" leads into the corridor with the visitor's own weight in view, `WfGymReadout`; the weight is
`WfFrames.spin_gravity_g` at the body's real speed) and `clinic.gd` (the seven Burnmods, FICTION; its bearable loads are copied from
`lab/studies/human-acceleration/results/human_g.json`, and the figure in the room shows the same layers as the panel). `src/wayfarer/rest_places.py` lists the
places there for the crew's rounds, which `crew_routines.py` takes up by their id (`in_a_bay`), as it does with those of `living_bays.py`.

Every machine stands in its own open bay since #403; the check fails when the part a machine names in `bay` is not in the package. `WfRingTells` is what the walk itself notices of the
live ring: lamps go dark with their load, and a sentence says once when it gets warm or stale. The power panel cuts a line with the service log's
`open` and `reset`; its load switches act in both rings, because both hang on the same two lines.

**Fire practice (#399).** `WfFireDrill` (`fire_drill.gd`) hangs on every machine of a machine bay named in `data/bay_fire.toml` and is reached from
its panel. `WfBayFire` (`systems/bay_fire.gd`) repeats `src/wayfarer/bay_fire.py` step by step and is checked against its checkpoints. The machine
stops through the live ring's own service log, so every other panel shows it; the front is the bay's real front (`WfBayFronts.at`) and waits while
somebody stands inside. The practice runs on when the visitor walks off (`pass_time`). A bay with nothing the ring's power model knows (cultures,
mushrooms) has an empty `equipment` list: only its front, gas and air play (`stops_something`).

**Only the prompt.** In front of a machine, at the Atlas or in one of the rooms' places the walk shows its prompt alone: tour hint, way marker, ring map and status
line step aside (`_reads_a_prompt` in `excursion.gd`) and come back as soon as the visitor walks on.

**Water and waste (#385).** Both panels show SYS-004 as it runs in ring A. At the water bay (A 195°, pack `ring_a_water`) slime grows by days until the
membranes pass less than people use and used water piles up; time waits with three days of clean water left, and fresh membranes fill the tank again.
At the waste bay (A 210°, pack `ring_a_waste`) the dryer works off the wet waste by hours, water comes back and bricks are pressed; with the dryer off
the bin fills. The marks on the waste dial are PROTOTYPE. The share of water won back is the study's value and shown as such; the ship's own share, the growth of slime
on board and the use of the bricks are OPEN.

**Safety and balance (#386).** Both keep the ship's numbers in a pure module, which writes them with a rehearsed run as JSON for the game; the game's copy
counts for itself and is compared with that run in the check. A machine with a model of its own loads it in `prepare()`, sets its own time with
`pace_h_s()` and `waits()`, and ends what the visitor holds in `let_go()`; what only this machine does is tried by the file of the same name in
`machines/checks/`.

| Model | What it holds |
| --- | --- |
| `ring_leak.py`, `systems/ring_leak.gd` (`WfRingLeak`), `data/ring_leak.toml` | a 6 mm hole in the section behind the door beside the kit: air lost through it, the pull on the doors, foam that sets, new air from bottles, a plate for good. The machine's `holds_the_door()` keeps the real doors of that section shut from outside for the visitor, the automatic doors and the crew; from inside they open, and time waits before the air is too thin |
| `ring_trim.py`, `systems/ring_trim.gd` (`WfRingTrim`), `data/ring_trim.toml` | twelve people on one side of the ring, water in three stores, and the wobble that is left. The wobble is taken as linear in the unbalance |
| `ring_match.py`, `systems/ring_match.gd` (`WfRingMatch`), `[match]` in `data/ring_trim.toml` | the two rings against each other: the heavier ring's extra momentum turns the ship until water in the lighter ring or a slower heavier ring takes it away. One state for the balance bays of both rings; without a visitor the pumps keep them matched |

Their bays are the packs `ring_a_balance` and `ring_a_safety` (docs/MODULES.md).

**Radiation storm (#451).** `radiation_storm.py` computes the doses from `data/radiation_storm.toml` and packs them as `wf_radiation_storm.json`;
`WfRadiationStorm` (`systems/radiation_storm.gd`) only adds up stays from place to place. `load_package(storm, distance)` returns null unless the
checkpoints of that pair come out the same. Nothing in the game calls it yet. The model alone is checked with
`godot --headless --path godot --script res://scripts/systems/verify_radiation_storm.gd -- <package>`; `python3 src/wayfarer/radiation_storm.py`
prints every dose beside the published ones.

**Refuge machines (#456).** The storm refuge has four panels of its own in `scripts/machines/refuge/`: water wall, air unit, store of power and storm watch,
with their pictures in `pictures/refuge_*.gd`. Nothing in a visit opens them yet. To hang them in the room, make one `WfRefugePanels` (layer, live ring), hang a
`WfMachineSign` on each machine's `bay` and call `open(index)`; the models load with the first panel. They are no files of `bays/`, because they do not
live on the rings' state: all four share one `WfRefugeStay` on `WfRefugeLife`, and wall and watch read `WfRadiationStorm`. A panel begins with the door just
shut and keeps nothing when it closes; the rings go on meanwhile. What less water in the wall means comes ready from `refuge_wall.py`, which only asks the two
models (`wf_refuge_wall.json`). Check: `scenes/refuge_machines_check.tscn` (WF_GODOT_REFUGE_MACHINES) goes through every lever, story and part by the
keys, or with `-- --touch --upright` by a finger; `--shots=<dir>` saves the pictures and needs `--fixed-fps 60`.

**Food (#387).** `bays/food_*.gd` are the culture bay (A 225°), leaf and fruit farm (255°), staple farm (270°), mushroom bay (285°) and pantry (300°).
They extend `WfFoodMachine`, where `lever_after()` keeps Use on the main lever. `WfFoodBeds` reads lamps, water, oxygen, harvest, calories and days left bed by bed from the live ring; it counts nothing twice and has no growth of
its own. Its `join()` turns the live ring to the layout "farms" as soon as one of these bays stands in the ship: ring A's Garden lamps rest, salad and
tomatoes start in full light, potatoes at two thirds and wheat at one third, because the ring's cooler does not carry the Garden and the farms together
(31 °C). `WfLiveRing.opening` is where a machine sets such a first state. In a ring too warm for
people (over 27 °C) the farm lamps rest by themselves until it is 1 K cooler (`WfProvisionedServices`), otherwise the ring would not cool down again after its loops stood still. When a food panel skips days, `let_days_go_by()` has the crew change the water bay's
membranes meanwhile. Counted: one farm bay each of leaf and staple gives about 6 % of the crew's calories;
all calories take about 15 bays of potatoes, all oxygen about 10. The Garden gets no food credit in the pantry's days. OPEN, and shown without a
number: what mushrooms and cultures yield.

**Ring B's bays and one ring helping the other (#390).** Files ending in `_b` (and `safety_kit_ring_b_a/b`) extend ring A's machine by path: they set `ring`,
`bay` and add one part of their own to Open, the reason why ring B has it too (`twin_reasons.gd`). `ring_exit_a.gd` and `ring_exit_b.gd` show the
gap between the rings, whose rims pass each other at twice the rim speed. Ring B's bays are the pack `ring_b_survival`, in the ship since #403.

| Story, in both air bays (`WfRingLending`, kept in `WfSession.habitat["rings_helping"]`) | What happens in the one live state |
| --- | --- |
| Lend a fan | the other ring's fan breaks and CO₂ rises there; this ring's own fan goes over, all twelve follow it, and the broken one is mended for the way home |
| Shut a ring down | all twelve gather in one ring, the other's bays stop; the panel counts how long the water lasts by running provisions ahead on a copy |

The stories appear because both air bays are in the ship. `ring_trim.py` writes both rings, each with its own turning and places;
the food machines take a ring and `WfFoodBeds` adds the calories of every ring whose farms run. Check one ring or machine alone with
`--check-machines --machines=RING_B` or part of a file name.

**Rooms that lead on (#397, `scripts/rooms/`).** `WfRingPlaces` holds the ring exit's room (`ring_exit_room.gd`, with the ship's own hatch cover in
`roof_hatch.gd`) and the chart table (`navigation_table.gd`). The walk asks it what Use does, which page is open and whether the visitor stands still;
it is not made in the trainings. While somebody is in one of these places or at a machine, the walk hides its goal, status line, way marker and map
(`_busy_with_one_thing`) and brings them back afterwards. `check_loop.gd` plays the whole way.

**Rooms with something to do.** The Robocrat dock, signal room, ship brain and spin lab of ring B (`scripts/machines/rooms/`, one file each) extend
`WfSenseRoom`, a `WfMachine` that goes from beat to beat. `shown()` gives a beat either as a page (`head`, `said`, `picture`, `choices`) or as something
that happens in the room (`use`, `does`): then the panel makes way and Use stays in charge. `pack` and `stands_at` name the exported part the visitor
steps up to (`Prod_<pack>_<family>`); a room whose part is not in the package stays away without a word, so a switched-off pack needs no change
here. `furnish()` hangs up what the walk adds itself through `stage` (`WfSenseStage`: x to the bow, y up from the curved deck, z to the right looking to the
bow; it rides the ring). The ball falls by `WfSpinFall` with the ring's own rate and deck; the light takes what `WfCoursePlan.light_time_s` gives; the
blade's time comes from the helm's exercises. The ship brain's crack and the Robocrat are practice and placeholder. Check:
`scenes/excursion.tscn -- --check-sense-rooms --tour` (WF_GODOT_SENSE), in the web package's native checks; a ship without the rooms gets boxes in their
places.

**Atlas rules.** Each rule of the universe is one file in `scripts/atlas/rules/`; the Atlas finds it there (`WfAtlas`), no other file changes.
`heat_never_disappears.gd` is an example. The file extends `WfAtlasRule` and gives:

| | What to fill in |
| --- | --- |
| Where | `ring`, `bay_deg` (0 to 345 in steps of 15), `room` as it reads in "you will meet it in the ..." |
| Say | `name` (up to about 22 letters, it stands on a phone beside its icon), `says` in one or two short sentences, `icon` |
| Try | two or three `add_try(name, icon, what happens)`: ways to break the rule, and why it holds |
| Show | `draw(on, within, tried, seconds)`: one scene, `tried` is `NO_TRY` or the number of the try (`atlas_look.gd`, `machine_look.gd`) |

A rule lights up once its own bay is explored, and a bay is explored once a visitor has opened anything in it: a machine, a learning point or the
Atlas itself. So a bay with a machine needs nothing more. A room without one names an exported part in `stands_at`; Use there shows the rule. The
Atlas opens with both rings as the map and an icon at each rule's bay; a rule's name comes when it is chosen (`atlas_map_picture.gd`). The
bays explored are kept in `WfSession.habitat["atlas"]`; there is no score and nothing is locked. The table and the wall map stand in the detail
pack `ring_a_atlas`; in a ship without it the Atlas shows only with `--with-atlas`, at the shut wall of its bay. Check: `scenes/excursion.tscn
-- --check-atlas --tour` (WF_GODOT_ATLAS), in the web package's native checks; it picks up every rule in the folder.

A scene's `touch_state()` may ask for a quieter screen: `help_in_more` moves the Help button under More, and `waits_for_the_first_move` keeps
the buttons bright until the visitor has moved (`resting_controls.gd` otherwise fades them to a trace after 8 s without a touch).

`menu_icons.gd` is the one icon family (vectors on a 24-unit grid, as `wos.ICONS` on the site) and says which icon an action wears
(`OF_ACTION`), on the touch buttons, the small screen, the keyboard and the menus alike. `menu_look.gd` holds the colours: amber is chosen or
next, green is where you are, grey is shut. One-question dialogs (setup, a key already in use) stay dialogs.

**Making rooms (#402).** Fabrication bay (135°), lattice lab (150°), drone dock (165°) and burn deck (315°) of ring B are
machine panels whose page follows a piece of work instead of a lever. The walk puts them at their bays (`WfMakingPoints`). A room is one file in `scripts/making/rooms/` that extends `WfMakingRoom`: `choices()` (what can be
done now, one of them the next step), `said()`, `pass_seconds()`, `touch_picture()` and `rule()`, the one sentence it teaches with its picture. They
are practice pieces of their own and change nothing in `WfLiveRing`. Opening one marks its bay as explored in the Atlas.

- Numbers: `data/ring_b_making.toml` (PROTOTYPE). `src/wayfarer/ring_b_making.py` adds the lattice law, the drone's shapes, the ring's weight and the
  thrust load from their owners and writes `data/simulations/wf_ring_b_making.json`; rerun it after one of them changes.
- Furniture: the detail pack `ring_b_making`.
- Check: `scenes/excursion.tscn -- --check-making --tour` (`check_making.gd`, `WF_GODOT_MAKING`).

**Voyage (#202).** `WfSession.fly("voyage")` starts the flight (`"training"`, the #88 scenario, only with `--training` for check `flight`); `WfVoyage` (`scripts/flight/voyage.gd`) extends `WfFlightModel` with the
phases MOORED, TOW, CLEAR, TURN, BURN, COAST, FLIP, BRAKE, PORT and LOST and reads `generated/wf_voyage_v1.json` (copied like the training
scenario's file; written by `python3 src/wayfarer/voyage_scenario.py`). `orbit_tracks.gd` turns the solar catalogue into smooth tracks for the
integration, `solar_view.gd` draws the voyage with `WfCelestialView`, `voyage_helm.gd` holds the voyage's part of the helm (desk, look ahead,
yard, readings), `helm_camera.gd` the shot of each phase and the handover to the visitor, `voyage_desk.gd` the destinations on a chart of the Solar System (`scripts/menus/solar_chart.gd`), `voyage_preview.gd` the look ahead, `helm_yard.gd` the staged yard and tugs, `sky_names.gd` the names
`voyage_map.gd` the map and `flight_corner.gd` the corner where it stands beside the ship's attitude (`heading.gd`, `ship_stance.gd`). `warp()` is the chosen warp held down by `pace_limit()` while a scene is
shown or a near body sweeps the sky; the pacing sets only the tick's mission time, so the flight stays bit for bit the same. The saved state holds no list of
pulling bodies: `_cut_step_for_command()` surveys them at the start of the step it cuts (part `reload`).
A step places every body once, keeps its numbers in packed arrays and leaves a far body alone until the ship could be near enough for it to
matter (`_far_until`); the flight is bit for bit that of the plain step (#353, #318). A tick still stops after `TICK_BUDGET_US` (8 ms) and the
clock falls behind rather than the physics changing: near a planet 1,000,000x stays out of reach of GDScript. `clock_reached.gd`
(`WfClockReached`) measures the mission time gained against real time over 2 s and the helm says "this device reaches N×" when it falls short,
also while the ship waits in port. Checks: `check_voyage.gd` (`--script`; `--only=<parts>` and `--share=i/n` split it for
parallel runs; the `matrix` part, five start dates by seven destinations, runs on demand) and `check_voyage_helm.gd` (`scenes/helm.tscn -- --check-voyage-helm`).

**The flight in stages.** `flight_stages.gd` (`WfFlightStages`) is the strip at the helm from the tow to the arrival: stages, countdown, one
sentence, the time slider (command `warp`) and, on a desktop, the button to the next part. Its times come from `flight_rehearsal.gd`
(`WfFlightRehearsal`), which flies a copy of the voyage ahead through the same steps, 1.5 ms a frame, and starts again when a command changes the
course; an estimate from the speed would be wrong, since the Earth and the Moon bend the drift. The web check finds the slider as `pace` in the
helm's probe.

**Departure from four places (#250).** `departure_watch.gd` (`WfDepartureWatch`) holds the place, its camera and its readings; it only reads
`WfVoyage`. From the Yard the ship, glow and tugs are scaled about the origin and the eye comes nearer by the same factor (float32 and the
camera's far plane), `voyage_helm.gd` puts the cradle and the sky's sample at the Yard. `WfVoyage` adds `sunlight()`,
`hides_the_ship_from_the_yard()` and the command `skip`, which calls `step()` until the phase changes. Check: `scenes/helm.tscn -- --check-departure`
(WF_GODOT_DEPARTURE), in `runtime-export` and the web package.

**Cooling practice (#249).** `cooling_voyage.gd` (`WfCoolingVoyage` extends `WfVoyage`) adds the lithium's temperature, the blades that flow and
the engine power they allow; `cooling_exercise.gd` directs the steps, the engineer's card and the drone's camera at the helm, and flies the
compared arrivals out on copies, a few milliseconds per frame; `blade_heat.gd` colours the blades. The record lives in `WfSession.practice`, apart from the
flight. Numbers: `generated/wf_cooling_exercise_v1.json` (written by `python3 src/wayfarer/cooling_exercise.py`). Check:
`scenes/helm.tscn -- --check-cooling-practice` (WF_GODOT_COOLING_PRACTICE), in `runtime-export` and the web package.

**Distance and speed (#253).** `helm_exercise.gd` (`WfHelmExercise`) is what every exercise at the helm shares: card, record, camera, buttons. The
cooling practice extends it, and so does `flight_exercise.gd` (`WfFlightExercise`): ask, run, result, with the tries in `WfSession.practice`. Each exercise
is one file (`burn_`, `delay_`, `sunlight_`, `return_`, `dust_exercise.gd`; `places_exercise.gd` for the two that choose a place) and flies
`practice_voyage.gd` (`WfPracticeVoyage` extends `WfVoyage`: own clock pace, a burn with an end, a place without the trip). They are entries of
`WfAssignments` in the group `distance`, so start addresses (`#helm-assignment-burn` and so on), leaving and returning work as for the others.
Numbers: `python3 src/wayfarer/flight_exercises.py`. Check: `scenes/excursion.tscn -- --check-flight-exercises --tour` (WF_GODOT_FLIGHT_EXERCISES), in
`runtime-export` and the web package.

**Sound (#245).** The ship is silent, and nothing for sound is downloaded, until the visitor asks: *Start with sound* on a phone's first panel,
the Sound button beside Controls, or Controls › Sound and captions (A). The switches are independent and kept on the device: all sound, volume,
ship and machines, suit and radio, departure music, spoken guidance, sound captions (these also work with sound off). `WfSound`
(`scripts/sound/wf_sound.gd`, autoload) holds them and, while one is on, watches the running perspective through one listener:
`WfWalkSounds`, `WfSpacewalkSounds` or `WfHelmSounds`. The scenes themselves know nothing of sound. A listener names every sound with what carries it.
Air brings a sound from its place, fainter and duller as the airlock's pressure falls, and nothing in vacuum; the structure that a hand, a boot or
the seat touches brings only its low part, from no direction. So a drone that flies free is silent, and outside there is breath, suit fan, radio
and contact. A change is an event only when it is seen to happen: a perspective that opens replays nothing. About sixteen times a second
the names go to `web/play/sound.js`, which the shell loads once (`wayfarerLoadSound`, named by its content) and which computes every sound with Web
Audio; there is no recording, sample or music file, and the departure music is written as chords in that file. A voice left out of a frame
fades, so none can play twice or go on by itself; the page's one audio context is suspended while muted, paused or hidden. Loudness and pitch are chosen
for recognition (PROTOTYPE, a depiction), not computed acoustics of the ship. Spoken guidance reads the text already on screen with an English
voice stored on the device, never one from the network; without such a voice the switch says so. The native game has captions and no sound. Checks: `--check-sound` (what is
named, `check_sound.gd`), `tests/test_sound_maker.py` (measured output, mute, pause, hidden, duplicates), `web_check` main-play (the whole
path in the browser).

**Solar System renderer (#197).** `scripts/celestial/` draws the #192 catalogue at true directions and sizes around an eye given in float64
(the helm and the spacewalk use it on the voyage). `celestial_states.gd` turns the catalogue into places, axes and sunlight relative to the eye;
`celestial_view.gd` picks at most 20 bodies and draws each as a dot, an exact ellipsoid solved per pixel (`celestial_body.gdshader`) or, for a
small irregular body, a displaced sphere; `celestial_populations.gd` draws belt samples whose orbits run in the vertex shader;
`celestial_guides.gd` draws orbits and comet tails. API, evidence and limits: `godot/solar/README.md`, "Drawing it". Checks:
`check_celestial.gd` (headless) and `check_celestial_frames.gd` (rendered pixels); both run on demand, not in `runtime-export`.

## Cost-Efficient Design

Wayfarer follows Cost-Efficient Design (CED; doctrine and adoption guide in the public
[ApeDevil/v10r](https://github.com/ApeDevil/v10r/blob/main/docs/foundation/cost-efficient-design.md) repository): eliminate
unnecessary work, minimize necessary work, bound resource consumption, verify cost efficiency. Here it is computation and delivery
cost, not the spacecraft's energy engineering. A change that adds repeated work (a render loop, a CI job, a download, a retained
artifact) states its bound next to the code and keeps or adds the check that holds it; there is no separate cost report or dashboard.

The site is static (GitHub Pages): no server, function, database or metered API runs per visitor, so per-visit server cost is zero
by placement. What remains, with its bound and the check that holds it (#37 inventory, 2026-12-08; measured, not billed):

| Workload | Trigger, amplification | Units (measured) | Bound and check | Funding, failure | Exposure left |
| --- | --- | --- | --- | --- | --- |
| CI "Web explorer" | every push to `main`, `claude/**`, `local/**`; 7 jobs on a branch, 12 on `main` | 61–76 runner-min a branch run, 95–127 on `main`, of which 36–54 are the live browser checks (last 10 successful runs) | per-ref `cancel-in-progress`; job timeouts; docs-only pushes skipped (`paths-ignore`); Blender, Godot, three.js, MPFB and the headless shell cached by pinned hash | GitHub-hosted runners, free for a public repository; a failed or timed-out run never deploys | the squash onto `main` rebuilds and rechecks a tree its branch run already passed (about 70 runner-min); the live checks repeat the browser walk on the same files (about 43). Both are `.github` changes for the owner, not made here |
| CI artifacts and caches | per run: the site three times (117 MB: unchecked 1 day, site 14 days, Pages), the walk zip (65 MB, 14 days), checks and logs (≤ 30 days) | about 440 MB uploaded per `main` run | `retention-days` per upload; GitHub's 10 GB cache eviction | free for a public repository | the 14-day site copy duplicates the Pages artifact on `main` |
| GitHub Pages | every visit; one page loads only its own files | start page 96 kB raw, viewer 12 MB, play 90 MB, engine inspection 600 kB (budgets) | `tools/web_export.py` budgets, file and site limits (`verify_site`, fails the build) | Pages soft limits (1 GB site, 100 GB/month, no billing) | monthly transfer is not visible from the repository: unknown, not zero |
| Explore Ship on a visitor's device | every animation frame while the page is open | a still page drew every animation frame; now one per 2 s (`references/evidence/gfx_render_on_demand.json`) | `RENDER_BUDGET` in `web/viewer/viewer.js`; `web_check.py` "viewer: a still page draws at most one frame per 2000 ms" | the visitor's battery and GPU | fortress and the Human Systems simulations still draw every frame when idle (TODO W GFX-2B) |
| Godot walk and EVA | every frame while playing | engine wasm and pack within the play budget | play budget; touch 3-D scale (`wf_touch.gd`) | the visitor's device | a game loop by design; the Web build has no frame-time readout yet (GFX-1C) |
| Local pipeline | each modeling edit | quick build 328 s, web export without the Godot walk 251 s, full unit suite 486 s single-process (cloud container, 4 vCPU, 2026-12-08) | write lock, `STEP_TIMEOUT` 1,800 s, change-selected checks, `--quick`, `runtime-check` reuse against `build_identity.json`, `prune` only with approval | the workstation or cloud session | the unit-test runner and the repeated `layout.origins` computation are #38's |
| External downloads | first run per pin | Blender, Godot, MPFB (281 MB), three.js | pinned SHA-256/512, cached per pin, CI timeout 45 min for MPFB | free public sources | a source that disappears fails the build, it does not fall back |

Not here: paid services, credentials, scheduled monitoring and production load tests; adding any of them is an owner decision.
