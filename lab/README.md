# lab/

Kept work that is not part of the approved ship. Nothing here is canon. The model is `data/`, `src/` and the current baseline in
`references/`; it changes only through an owner squash. AGENTS.md "Where things go" is the rule; this is the index.

| Kind | Answers | Folder |
| --- | --- | --- |
| Variant | "What if part of the ship were built like this?" A whole alternative form, built from its own parameters. | `variants/<name>/` |
| Study | "What do the numbers say?" Tables, figures, results; no ship geometry. | `studies/<name>/` |
| Problem map | "Where and how badly does the design fail?" Reference geometry plus overlays; never proposes a fix. | `problems/<name>/` |

Status: ACTIVE, PARKED, SUPERSEDED (by which entry) or PROMOTED (into which `main` commit).

## Entries

| Entry | Kind | Status | Question | Model base | Open owner question |
| --- | --- | --- | --- | --- | --- |
| [fiji-drive-architecture](studies/fiji-drive-architecture/NOTES.md) | Study | PROMOTED into d5869fd (#21) | Compact Fiji drive inside 390 m: Concepts A-D, D2 + R3 integrated (FDA VI) and released as the Distributed Fiji Crown | f4280a5 | register revisions; canon amendment (own goal); 0.0157 c compromise; FT-15 ceiling |
| [fdp1](variants/fdp1/NOTES.md) | Variant | SUPERSEDED by fiji-drive-architecture (2026-12-08) | Pulsed D-3He drive, one Fiji nozzle, four 0.016 c burns | 92b83f0 | none (6.0 y vs 6.35 y moved to #25) |
| [fortress](variants/fortress/NOTES.md) | Variant | ACTIVE | Fortress-F braced core (705 t) inside WSI-1.1: struts, battens, stays, nodes, tank bulkheads, ring burn stays | c1a7672 | none |
| [acceleration-couch](variants/acceleration-couch/NOTES.md) | Variant | ACTIVE | The acceleration couch in the ring A berth sector in place of the generated burn couches; fit clear; review file in the project files | 45ff7f7 | none blocking |
| [fiji-exhaust-modes](variants/fiji-exhaust-modes/NOTES.md) | Variant | ACTIVE | DPA-2 (#47): the L4 assembly of every Fiji engine retracts 0.99 m (the lead turret meets cage hoop L4 at 1.09 m) between a narrow propulsion pose and a wide braking pose, latched, engines off; wide plume = FD-DPA-P, effectiveness OPEN; review file in the project files | 3cdceec; fiji_crown 3940e6e3 | R1-R4 (REPORT section 9) |
| [eye-lance-modes](variants/eye-lance-modes/NOTES.md) | Variant | ACTIVE | DPA-3 (#48): four EYE turrets aft of the Brow swing out 5.1 m past the silhouette (71.7 % of the sky, blind aft only inside the plume cone; wells 11 %), and a stern Lance telescopes to 20.76 m inside the envelope; own feeds and safe states, field and plume credited zero; review file in the project files | 7029cb3; fiji_crown 3940e6e3 | Q1-Q5 (REPORT section 10) |
| [mission-replay](studies/mission-replay/NOTES.md) | Study | ACTIVE | DPA-4 (#49): one clock from rest to 0.016 c and back to rest (accelerate bow first, coast, flip, brake engine first); at the verified 21.77 MN the leg takes 157 d with 43 d and 37 d burns; the leading stern takes 21 breaching grains on the reference leg and 17,000 braking inbound (Science Baseline, zero credit); DPA-5 (#50) film of the reference leg (99 s MP4, captions, stills) | 228b198; fiji_crown 3940e6e3 | P4 release (REPORT section 8); P1-P3 candidate directions |
| [brow-eye-closure](variants/brow-eye-closure/NOTES.md) | Variant | ACTIVE | DPA-6 (#51): the DPA-3 EYE turrets replace the Brow telescopes; the production forward generator run without wells removes 288 parts (wells, eyelids, lids, EYE lances, H02 path, outer-Eye truss) and restores 52 (base truss, gussets), ram-face open share 1.52 % to 0.42 %, turret sweep 0.888 m, -0.8 to +15.6 t against production, optics counted once; review file in the project files | ba6c184 | B1-B5 (REPORT section 8) |
| [dpa-integration](studies/dpa-integration/NOTES.md) | Study | ACTIVE | DPA-6 (#51): do the directional protection pieces fit the ship? Consistent and clear on the built ship, but not adoptable: zero protection credit leaves the stern far above the 0.1 rule, wide braking costs about 379 t-equivalent of four-burn speed (MAT2-F margin 52 t), the candidate thrusts exceed the verified 21.77 MN, and the Brow closure moves LOCKED EYE canon | ba6c184 | I1-I5 (REPORT section 6) |
| [fiji-drive](variants/fiji-drive/NOTES.md) | Variant | SUPERSEDED by fdp1 | Integrated Fiji Drive v2-v4 | 5a913f9 | none |
| [redesign-layout](variants/redesign-layout/NOTES.md) | Variant | SUPERSEDED by TANK-AXIAL (90df1a9) | 343.5 m split-storage layout | 702ff62 | none |
| [four-burn-mission](studies/four-burn-mission/NOTES.md) | Study | SUPERSEDED by fiji-drive-architecture (2026-12-08) | What drive and ship fly four 0.016 c burns, by tier | 92b83f0 | none |
| [graded-thermal-blade](studies/graded-thermal-blade/NOTES.md) | Study | PROMOTED 1f9eba1, kept as a tool | Radiator view-factor Monte Carlo and blade concepts | 90df1a9 | none |
| [fdp1-requirements](problems/fdp1-requirements/NOTES.md) | Problem map | SUPERSEDED by fiji-drive-architecture (2026-12-08) | Where FDP-1 fails: 0.016 c x4 closes, 1 g does not | e251f7c | none (OD-014 stays in TODO) |
| [breakthrough-lab](studies/breakthrough-lab/NOTES.md) | Study | SUPERSEDED by fiji-drive-architecture (2026-12-08) | Which declared breakthroughs, and how few, make the Vertex drive close? | 279a612 (T00 030fc14, T05 f497778 imports, Gate 2) | none |
| [assembly-sequence](studies/assembly-sequence/NOTES.md) | Study | ACTIVE | In what order could the approved ship be assembled in orbit, from the first structure to first ignition? | WSI-1.0 hardening (2026-12-03); first 0aa94a3 | is the order right; the assembly yard |
| [deadship](studies/deadship/NOTES.md) | Study | PROMOTED into main 2026-11-16 | How should Deadship teach the ship's real systems, and what do its gate and sensitivity studies say? | c77026d | Phase 4 PARKED; sourced power values; cabin hull exchange and heaters |
| [ignition-failures](studies/ignition-failures/NOTES.md) | Study | ACTIVE | What breaks first when the drawn Vertex cluster ignites at the mission point, and what would a visitor have to change? | bbe1d7e (Vertex b87a9c1 imports) | is the training page right; squash order with the engine studies |
| [dust-impacts](studies/dust-impacts/NOTES.md) | Study | ACTIVE | What does dust do to Wayfarer at speeds up to 0.016 c, and what would a visitor have to change? | c7cca43 (Vertex 2.6 874dca7 imports) | is the training page right; Brow layer and skin thickness; HIGH dust as residual risk or gate |
| [fuel-propellant](studies/fuel-propellant/NOTES.md) | Study | PROMOTED with the FPS V1.1 squash, kept as check tools | Does the integrated fuel and propellant system fit, connect, come apart for engine removal and stay inside the browser budget? | 3532857 + FPS V1.1 (577bff8) | drawn Vertex mass vs the 250 t drive allowance; CONSERVATIVE frame case; thrust-ring joints |
| [external-pulse](studies/external-pulse/NOTES.md) | Study | ACTIVE | EXT-01: is an external pulse drive (plate, magnetic pusher, remote field) worth building for the 0.016 c mission? | eb33a44 | next propulsion milestone; directional pulse and leak-free field stay UNVERIFIED |
| [halo-vertex](variants/halo-vertex/NOTES.md) | Variant | PARKED (rejected as baseline 2026-11-17) | Vertex 2.0-2.5: four halo rings about 2 km aft with Vertex Burn Channeling; closes at 6.9 kt at best, not 4.6 kt | f1601d4 | none; VBC stays a research hypothesis |
| [vertex-closure](studies/vertex-closure/NOTES.md) | Study | PARKED (gate failed 2026-11-18) | Vertex 1.8 Phase F and 2.6-2.11: can the Vertex cluster close the mission ledger near 4.6 kt? No; no hold-off-consistent closure below 8.1 kt | eb33a44 | R1 accept the gate; R2 broader fuel-cycle and architecture comparison; R3 keep A1 |
| [accelerator-fusion](studies/accelerator-fusion/NOTES.md) | Study | PARKED (negative result accepted 2026-11-22) | Could an accelerator-driven, selective D-3He system replace or beat the Vertex drive? No: Coulomb scattering, space charge and the heat budget block it | 3866ebf | none |
| [selective-fusion](studies/selective-fusion/NOTES.md) | Study | ACTIVE | Selective Fusion Engineering: how much cleaner can selective fuelling, spin polarisation, hot-ion operation and burn geometry make the Vertex burn, and the public Fusion engine explainer | 3866ebf + accelerator-fusion | is the explainer right; SFE-1 next; quintet suppression as a Breakthrough Lab entry; burn-geometry study |
| [fusion-ignition](studies/fusion-ignition/NOTES.md) | Study | PARKED (milestone accepted 2026-11-25) | Fusion Engineering, From Nucleus to Engine: six chapters and 24 stages from one D-3He reaction to the running engine in the ship; what do the models predict at each step, and where does it fail? | 4419550 (compact, thermal, source, extraction, optimize and pulse imports) | next Vertex phase: reconciled source model (ENG-075), coupled plasma expansion, burn physics (ENG-078) |
| [vertex-compact-engine](studies/vertex-compact-engine/NOTES.md) | Study | PARKED (phase closed 2026-11-25), behind the Fusion Engineering page | Can the compact Vertex engine reject its heat and reach the mission exhaust speed? Not yet: 1,575x the radiator share with edge-on blades, 8,772 of 19,201 km/s; topology and burn position, not field strength, set the interception; the research geometry (burn 4 m aft, closure x4) gives 0.94 MN at 1,155x and needs 286 GJ, 30 T coils to capture; moved burn is the working model and visual reference (2026-11-25): pulse size moves the rate, not the heat; ring currents cut capture to 83 GJ, 25 T; register PROBLEMS.md | 4419550 | adopt the moved burn as canon (not done); reconcile the charged shares (ENG-075); face and injector window (ENG-074); hydrogen coupling; blade dynamics |
| [human-acceleration](studies/human-acceleration/NOTES.md) | Study | ACTIVE | Project FORTRESS: what acceleration can a natural human take, for how long, and what must the seven Burnmods change for 3 G burns and 10 G emergencies? | 11f1e94 | none blocking; Burnmod mechanisms and crew capability reference in Drive canon since 2026-12-07 (Working / PROVISIONAL) |
| [fortress-envelopes](studies/fortress-envelopes/NOTES.md) | Study | ACTIVE | Project FORTRESS: what acceleration can today's Wayfarer hold, by structure, drive, radiators, crew and direction, and what separates it from 3 G sustained and 10 G for a minute? | 11f1e94 | none blocking |
| [fortress-architecture](studies/fortress-architecture/NOTES.md) | Study | ACTIVE | Project FORTRESS: what does a Wayfarer built for 10 G cost, load path by load path, and which layout carries it? | d6357e9 | none blocking |
| [fortress-propulsion](studies/fortress-propulsion/NOTES.md) | Study | ACTIVE | Project FORTRESS: what must the drive and the radiators do for cruise, for short high-G surges and for 3 G held for days, and can the crew fly each? | d6357e9 | none blocking |
| [wsi-architecture](studies/wsi-architecture/NOTES.md) | Study | PROMOTED as WSI-1.1 (release gate 2026-12-04), WSI closed; workspace in archive/ (#34) | What spacecraft do the ship systems, the primary structure and their integration converge on, and what stays open? | e4532dc; ISSA 8b30b71, PSA b17226d | none for the release; open items in TODO A |
| [ship-systems-architecture](studies/ship-systems-architecture/NOTES.md) | Study | SUPERSEDED by WSI-1.1 (d4fbf6e); archive (#34) | ISSA Phases I-VI and 3D integration: which ship systems are missing, and where do they fit (WF-F1-C1.1)? | 8b30b71 | none |
| [primary-structural-architecture](studies/primary-structural-architecture/NOTES.md) | Study | SUPERSEDED by WSI-1.1 and the #22 hardening (72f6af6); runnable tool archive (#34) | PSA Phases I-IV: what multi-material primary structure carries the loads, hardened on the WSI snapshots? | d6c7861 | none (structure decisions in #23) |
| [fortress-manoeuvre](studies/fortress-manoeuvre/NOTES.md) | Study | ACTIVE | Project FORTRESS: how does a 290 m ship manoeuvre at 0.016 c, what does an emergency 10 G push buy, and does the crew stay in control of it? | d6357e9 | none blocking |
| [fortress-wsi](studies/fortress-wsi/NOTES.md) | Study | ACTIVE | Project FORTRESS (FX-S4b): what do cruise, surge and emergency loads demand of the released WSI-1.1 ship, and which structural principle carries them best? | 01e395b | none blocking |
| [fortress-sprint](studies/fortress-sprint/NOTES.md) | Study | ACTIVE | Project FORTRESS (FD-S2): what would 3 G held for days take on WSI-1.1, which advances close it, and what do they cost elsewhere? | 01e395b | none blocking |
| [fortress-flight](studies/fortress-flight/NOTES.md) | Study | ACTIVE | Project FORTRESS (FX-E3): one coupled loop from ship to acceleration to body to pilot and back; does the human decide the outcome of an emergency? | 01e395b | none blocking |
| [sustained-burn](studies/sustained-burn/NOTES.md) | Study | ACTIVE | Project FORTRESS (FX-M5): under days of thrust, at what load does a crew survive, stay conscious, do its daily work, and keep it up? | c1a7672 | none blocking |
| [first-ignition](studies/first-ignition/NOTES.md) | Study | ACTIVE | Project FORTRESS (FX-E4): which drive behaviour gives the canon First Ignition without suspending physics? Preferred: a power runaway at the lattice's 1.7x self-feeding limit | c1a7672 + FDA f02bb7a | story governance |
| [burn-campaign](studies/burn-campaign/NOTES.md) | Study | ACTIVE | Project FORTRESS (FX-E10): across linked burns, a surge and a hand repair, where does the crew's body decide and where the ship? | c1a7672 | none blocking |
| [fortress-topology](studies/fortress-topology/NOTES.md) | Study | ACTIVE | Project FORTRESS (FX-S6): can Fortress-F's 831 t come down by topology? 705 t with rails as battens and a jerk-limited onset; bays, nodes, onset, slosh checked | c1a7672 | none blocking |
| [fortress-qualification](studies/fortress-qualification/NOTES.md) | Study | ACTIVE | Project FORTRESS (FX-S8): does Fortress-F close with farm deck, joints, dynamics, Concept D pair trip, mounts, propellant and margins? Conditionally qualified at 922 t added; full FE open | 45ff7f7 | none blocking |
| [acceleration-couch](studies/acceleration-couch/NOTES.md) | Study | ACTIVE | Project FORTRESS (FX-C1): the acceleration couch as a human system (orientation, skin, head, limbs, harness, stack, medical, controls, entry and recovery); one part list for Blender and the burn station | 45ff7f7 | none blocking |
| [first-ignition-d](studies/first-ignition-d/NOTES.md) | Study | ACTIVE | Project FORTRESS (FX-E12): First Ignition on Concept D over the whole mission; hub protection-reference drift as the common mode, crew pair cut, reviewed with FDA; mission consequences of three endings (XA-1 decision packet); CANDIDATE | 45ff7f7 | author A1 to A5 (DECISION_PACKET.md) |
| [fortress-s](studies/fortress-s/NOTES.md) | Study | ACTIVE | Project FORTRESS (FX-S7): beyond the 12.7x finding, does any lever close 3 G for days, and is it worth it? No: power and heat, under 1 % of the trip | c1a7672 + FDA f02bb7a | none blocking |
| [human-sensitivity](studies/human-sensitivity/NOTES.md) | Study | ACTIVE | Project FORTRESS: which limits and statements of the human acceleration model survive when every estimated number is moved, and is the model's arithmetic sound? | b5384f2 | none blocking |
| [mat2-evidence](studies/mat2-evidence/NOTES.md) | Study | ACTIVE | Structural follow-through 1: is MAT2 a reliable input? Like for like on WSI-1.1 it saves 320 t of known structure, damage tolerance equal or better; R3 needs flange ends (+179 t, WSI ledger 82 t light); Luna Yard qualification plan | baa38f2; WSI-1.1 it3 56bcb3c; PSA d6c7861 | R9-2 datum cone; adopt MAT2-F |
| [hardening-reconcile](studies/hardening-reconcile/NOTES.md) | Study | PROMOTED into 72f6af6 (#22) | Structural follow-through 2: production now draws the PSA hardened record (SH-03 collar fix) and passes it as drawn at 21.77 MN (lambda 2.97, f1 0.106 Hz, bypass >= 1.50); the Fiji district lowers f1 to 0.091-0.095 Hz and the structure carries ~22.5 MN, not the FDA 46 MN rating | d5869fd; PSA d6c7861 (record 23b015f) | Fortress-F before flight above ~22 MN (SR-22-1..3) |
| [mat2-integration](studies/mat2-integration/NOTES.md) | Study | ACTIVE | Structural follow-through 3: MAT2-F on the released FDA ship saves 267 t of structure, lifts the four-burn return to 0.01607 c at the released tanks (closes 0.016 c, 52 t margin) or saves 874 t for the same mission; neither structure carries the 46.1 MN rating or keeps f1 0.105 Hz with the Fiji district; R8 passes, R9 stops reach 502 kN at 0.234 g | 3335d32; fiji_crown 3940e6e3; PSA d6c7861 | owner decision A/B/C on #23 (recommended B: adopt MAT2-F as its own protected goal) |
| [directional-protection](studies/directional-protection/NOTES.md) | Study | ACTIVE | DPA-1 (#46): how should the Fiji engine ends, EYE and Dust Lance adapt when the ship flies engine first to brake? Braking is unprotected today; a real plume vaporises but does not remove dust, so the wide plume is a declared Fiction Delta with effectiveness OPEN | 54b3020; fiji_crown 3940e6e3 | D1-D6 (REPORT section 9) |

Each entry's `NOTES.md` opens with the same table: kind, status, question, model base, the branch it came from, open owner
questions and where its review file is.

## Rules

- Nothing in `src/`, `tests/`, `tools/`, `godot/`, `web/` or CI reads `lab/`, except `tools/story.py`, which publishes this index,
  each entry's NOTES header and body, its REPORT.md summary, its committed figures (SVG, or PNG without an SVG twin, up to 1.5 MB) and
  an entry's `site.py --json` (a problem map's also `--compare`, the 3D comparison's blockout and problem pairs) as the website's Engineering pages. Everything here is public: write it for outside engineers.
  Lab code may read `data/` and `src/`.
- Run lab scripts from the repository root (`python3 lab/variants/fdp1/run.py`). Their tests are not part of the pipeline:
  `python3 lab/variants/fdp1/tests/test_fdp1.py`, `python3 lab/studies/four-burn-mission/tests/test_fourburn.py`,
  `python3 lab/studies/breakthrough-lab/tests/test_breakthrough_lab.py`, `python3 lab/studies/ignition-failures/tests/test_model.py`, `python3 lab/studies/dust-impacts/tests/test_model.py`, `python3 lab/studies/external-pulse/tests/test_ext01.py`, `python3 lab/studies/fusion-ignition/tests/test_model.py`, `python3 lab/studies/human-acceleration/tests/test_model.py`, `python3 lab/studies/human-sensitivity/tests/test_model.py`, `python3 lab/studies/fortress-envelopes/tests/test_model.py`, `python3 lab/studies/fortress-architecture/tests/test_model.py`, `python3 lab/studies/fortress-propulsion/tests/test_model.py`, `python3 lab/studies/fortress-manoeuvre/tests/test_model.py`, `python3 lab/studies/fortress-wsi/tests/test_model.py`, `python3 lab/studies/fortress-sprint/tests/test_model.py`, `python3 lab/studies/fortress-flight/tests/test_model.py`, `python3 lab/studies/sustained-burn/tests/test_model.py`, `python3 lab/studies/first-ignition/tests/test_model.py`, `python3 lab/studies/burn-campaign/tests/test_model.py`, `python3 lab/studies/fortress-topology/tests/test_model.py`, `python3 lab/studies/fortress-s/tests/test_model.py`, `python3 lab/studies/fortress-qualification/tests/test_model.py`, `python3 lab/studies/acceleration-couch/tests/test_model.py`, `python3 -m unittest discover -s lab/studies/first-ignition-d/tests`, `python3 lab/studies/directional-protection/tests/test_model.py`, `python3 lab/variants/fiji-exhaust-modes/tests/test_poses.py`, `python3 lab/variants/eye-lance-modes/tests/test_poses.py`, `python3 lab/variants/brow-eye-closure/tests/test_closure.py`, `python3 lab/studies/dpa-integration/tests/test_integrate.py`.
- A lab number reaches canon only through its Drive owner workbook and the normal loop (AGENTS.md).
- `.blend` files and renders stay out of Git; the entry's script rebuilds them, and the review copy sits in the project files
  `review/` folder or on GitHub Pages.
- In `.blend` files: the approved ship stays in `GEN_`, a variant's parts in `VAR_<name>`, problem overlays in `PROB_<name>`,
  study figures in `STUDY_<name>`. All are pink (unapproved), like `WORK_<task>`. Replaced model parts are hidden, never deleted.
- New entries come from a task: `work/<task>/` on its branch, then on the owner's verdict either into the model, into `lab/<kind>/<name>/`
  (squashed), or dropped (the branch's last commit hash goes into this index). Branches are deleted after the squash.

## Dropped

| Work | Last commit | Why |
| --- | --- | --- |
| retired `src/wayfarer/studies/` (57 scripts) | 038ae90 | cleanup 2026-10-29 |

## Branches (retirement inventory, issue #34, 2026-12-08)

Every remote branch except `main`, with its head, what of it is not on `main` and where that went. "Not on main" counts file versions
whose exact content is in no commit of `main`'s history and not in this tree. No branch has been deleted; deletion is the owner's
action (the cloud cannot delete remote branches). Once this consolidation is on `main`, no listed branch is needed to reproduce or cite
any kept result: the pinned commits resolve through the archives named here.

| Branch | Head | Landed as | Not on main | Where it went / why it can go |
| --- | --- | --- | --- | --- |
| claude/cloud/primary-structural-architecture | d6c7861 | archive (#34) | 36 raw dumps | lab/studies/primary-structural-architecture (frozen/ + pins/); the 36 superseded review JSONs, handoffs and HTML are listed in its manifest |
| claude/cloud/ship-systems-architecture | 8b30b71 | archive (#34) | 50 renders | lab/studies/ship-systems-architecture/archive; four renders in references/evidence/baseline-2, the rest listed in the manifest |
| claude/cloud/wayfarer-systems-integration | 6a7e6e6 | WSI-1.1 d4fbf6e; archive (#34) | 0 | workspace (6067e91) in lab/studies/wsi-architecture/archive; pins 53c7a74, 5a4d7c1, 90b3dfd, 2bc640a in lab/studies/primary-structural-architecture/pins |
| claude/cloud/wsi-mat2 | 6c392f9 | archive (#34) | 165 | its WSI-MAT2 it0 additions in lab/studies/wsi-architecture/archive (mat2/, results/mat2/); the rest are older copies of the PSA (11 files older than d6c7861), ISSA and WSI workspaces and their dumps |
| claude/cloud/fiji-drive-architecture | f786957 | FDA d5869fd (#21) | 26 | intermediate versions of the files main holds in lab/studies/fiji-drive-architecture; the result states that studies cite (f02bb7a, a262613, f786957) are in its pins/ |
| claude/cloud/fda-production-integration | 5ec0568 | FDA d5869fd (#21) | 0 | all on main |
| claude/project-thread-492erk | bba94e7 | superseded by 4542bb6 (#14 / PR #16) | 7 | MISSION_CONSEQUENCES.md and its JSON were replaced by DECISION_PACKET.md; TODO and lab versions replaced later |
| claude/project-thread-ae02qr | 78ec2ae | 250a756 | 0 | all on main (squashed before a history rewrite, so Git shows no merge base) |
| claude/project-thread-1p6mtu, -ck8gnc, -ifjyhu, -p5e343, -sh0isp, -urdlqp | 3c976d6, 6549d31, 410765e, e8f22c7, b06b01c, 306dbb5 | 11f1e94, PR #16, ddd6da6, d016d5d, cab00b1 (#20), 2ecadda (#15) | 0 | all on main |
| claude/project-thread-149lml, -ckbfas, -ug2uc9 | 91b829e, f83135e, 3dd0fa0 | 7d2e87c (#23), PR #40, PR #41 | 0 | all on main |
| claude/18-burn-habitability, claude/6-couch-production | d8f1ca5, cc033bf | PR #28, PR #9 | 1 each (TODO.md) | work/ scratch was committed to main and removed; the TODO versions were replaced |
| claude/5-concept-d-register, claude/27-design-targets | 683fa71, 8705c3a | PR #7, PR #30 | 0 | all on main |
| claude/cloud/17-burn-stack-integration, -17-burn-stack-canon, -21-fda-release, -22-hardening-reconcile, -37-cost-efficient-design | 234a184, ea7f633, 5e63533, f71911e, 183a60d | PR #26, #31, #35, #36, #39 | 0 | all on main |
| claude/cloud/goal-driver-dispatch, -handoff, -programs, -human-attention; goal-driver-setup, goal-driver-skill | a7aa561, e059ff5, 8675e45, 0cdde8d, 7169b4b, c4d95e3 | PR #10, #13, #12, #29, #2, #8 | 0 | all on main (Goal Driver infrastructure) |
| goal-driver-check | 934994d | PR #4 (closed, throwaway) | 1 (README.md) | a test edit; nothing to keep |

Already deleted before #34 (commits no longer fetchable): fefi5d, 9rsgog, ctwplp, oeqad4, 6qwiwi, dqcppt, 6ryvmv, 8e13aa. Their kept results
are in `lab/`; two tools still name them and are documented: `breakthrough-lab/compute.py` (T00 030fc14) and
`problems/fdp1-requirements/check.py` (record branch 8e13aa) skip or need that commit. The runaway story (39f34d5) is replaced by #25.
