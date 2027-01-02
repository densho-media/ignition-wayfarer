# Wayfarer implementation plan

## Goal — Wayfarer Review Release 1 (WF-R1)

Deliver one source-grounded spacecraft model and a matching playable/cinematic experience ready for a proper whole-project review:
exterior and inhabited spaces, the two induction characters, boarding and ring transfer, local crew physics, navigators, defense,
maintenance drones, EVA training, and the HR-001 heat-recovery study. Integrate the owner-released mass, thermal, survival and mission
inputs needed by those features. Review the whole ship, assemblies and human scale together, with reproducible evidence.

**Implementation complete** means every required step below meets its acceptance criterion. **Review accepted** additionally means
step R03 has explicit user/owner acceptance and no unresolved blocking findings. A required step waiting for owner data remains
incomplete; an UNKNOWN label or a passing simulation cannot close it. A partial prototype review may happen earlier but is not WF-R1.
Nonblocking engineering unknowns may remain only where the feature's stated maturity permits them, with their consequences and HOLDs
visible in the final review. No real spacecraft certification or automatic L5 qualification is claimed.

Scope: the existing standalone Blender/Godot project, its approved prototype studies and production presentation. No new runtime,
full filmed series, six-crew character production or optional web deployment. Physical operation of flight EVA remains HOLD until its
owner gates release; the review release includes the honest training experience. Comprehensive material/FEA qualification is required
only where an owner release or the accepted feature needs it. Scope changes require an explicit decision, never silent task deletion.

The dated [project overview](references/PROJECT_OVERVIEW_2026-10-16.md) records the starting assessment (~55%, judgment only).
Do not derive completion from the number of checkboxes: steps vary greatly in effort and risk.

## S — Primary focus: complete the spacecraft (user brief 2026-10-18)

Development effort moves from new Godot features to the ship itself; keep the walk and Explore Ship working
(maintenance fixes only; the other Godot scenes were retired 2026-10-29; commit 038ae90 holds them). Two coordinated tracks: A science/systems through the owner workbooks, B Blender/interactive production;
unresolved science blocks only irreversible steps. Each slice: validate the changed assembly and interfaces, whole-ship view plus a
close-up, regression check, MODEL/TODO and Model Status update.

- [ ] **P4 — Phase 4 visual production and art direction ([docs/PHASE4_PLAN.md](docs/PHASE4_PLAN.md)). PRODUCTION 2026-10-24:
  S1 art gate passed (owner selected VC+ Expressive Hybrid, moderated values; Art Style Spacecraft row 19); S2 done; S3 (M8.2), S4
  (ring exteriors), S5 (radiator frames), S6 (spine casing, `spine_casing`) and S9 (library coverage, ram face, wear layer, ship name,
  runtime grammar), S8a (ring B transfer, crew tube and sector 2 in the M7 grammar, `ring_b_transfer`) and S10 (hero set,
  `presentation/p4_hero.py`) and S11 (runtime package, sharing and llvmpipe frame-time records, whole-ship review sheet) BUILT,
  owner review.**
  The grammar is
  `[production.exterior]` (families, tiers, marking scale, accent budget, ship-material mapping) with the grammar look
  (`hero_preview.dress(grammar=True, wear=)`), the runtime exterior (`look.exterior.grammar`) and the review set
  `presentation/p4_review.py`. **Open:** desktop-GPU and web frame-time measurement on the owner's machine (`profile_views.gd
  --hide-assemblies RA.EXT,RB.,SP.` and `--look 1/2/3`); S8b zones after their
  whitebox and cultural reviews (Z1 Garden/mess `ra3_garden`, Z2 work/medical/ops `ra2_work`, Z3 berths `ra1_berths`, and ring B's three
  sectors by one definition `rb_fitout` BUILT, owner review); S7 waits on engineering releases. **Owner review:** the ram-face look and the wear layer (P4-LOCKED (b), P4-STATE) with the other candidates. Every new asset
  stays `L4_VISUAL_CANDIDATE` until the owner reviews it; nothing reaches `main` without the owner's squash approval.
  **Done when:** the plan's S11 whole-ship review is accepted by the owner.
- [ ] **FSH — Fractal shielding on the Bow Shield's ram faces (user brief 2026-10-27), BUILT as shading, on main (owner squash 2026-10-29).** The
  hexagonal plate and Sierpiński pattern (`[production.exterior.fractal_shield]`, docs/MODEL.md) replaces the S9 running-bond ram tiles by
  default in the Blender grammar look, the walk and Explore Ship. **Open:** `runtime-check excursion`, the Blender grammar stills
  (`p4_review.py` ram_face, ram_close) and a desktop-GPU frame-time comparison of the Bow Shield view with `pattern` fractal_hex against running_bond.
- [ ] **FSE — Forward shield and EYE refinement, remainder (built and squashed 2026-11-03; docs/MODEL.md "Bumper facing and EYE well
  hardware", evidence `references/evidence/forward_shield_eye.json`).** **Open:** `runtime-export` (the Godot fractal shader now lands on
  the plates; the backing is plain); plate/layer material, thickness and
  mass (OD-014); EYE lance field strength, coils and power (OD-018). The EYE lances and well hardware retire if H05 is adopted.
- [ ] **MOD — Modular detail (docs/MODULES.md).** Every production assembly is a detail pack (phase 2, 2026-10-23: `m7_spine`,
  `ring_a_transfer`, `m8_forward` migrated with geometry, motion, runtime and pixel equivalence), packs carry their own contracts, and
  approved authored meshes travel as committed glTF data; each ring is its own engineering asset (phase 3, `WF_HABITAT_A`/`_B`).
  `assembly validate` passes for all six packs.
  - **Candidates (owner S1 art gate 2026-10-24):** `rad_frame` revised in Phase 4 S5 (frame rhythm by value: `BladeFrame` → `xf_frame`;
    PHASE4_PLAN section 4.6), awaiting owner review; `ra2_equip` RETAINED as designed, owner acceptance pending (before/after close-ups
    delivered 2026-10-24); both stay `L4_VISUAL_CANDIDATE` until accepted. M8 is under its own entry below.
  - Deferred: a linked part library for repeated fittings, until a detail pack repeats one detailed form often enough that measured sharing
    pays (the export already shares identical meshes; RAD.FRAME's three blades share one mesh).
  **Done when:** the owner has accepted or replaced the candidates.

- [ ] **M8 — Exterior production identity. M8.2 BUILT 2026-10-24 (Phase 4 S3, the owner's REVISE of M8.1), awaiting owner review.** The accepted M7 standard on the
  exterior as `[production.m8]` (its own switch and maturity). M8.1: the Bow Shield aft face (`M8.BROW.AFT`) and the Aegis Crown rim
  (`M8.CROWN.RIM`, all 12 bays after bay 1 passed its gates), all `L4_VISUAL_CANDIDATE`. Report and evidence:
  [M8_EXTERIOR_2026-10-20](references/M8_EXTERIOR_2026-10-20.md) (off-diff empty, 0 BVH clashes, r 45.0043 m, runtime-export 31/31,
  exterior +0.22 ms within noise; stills `runs/20261020T1445Z-m8-stills`).
  - **M8.2 (S3, PHASE4_PLAN section 4.4):** lane deck with blue boundary lines and graphite trays, calm cladding fields, light Crown
    panels on the graphite housing, markings sized for their distance; evidence `runs/20261024T-p4-s3`. **Owner review:** accept, correct
    or reject M8.2. The ram-face tile-and-repair look moves to S9.
  - Physics-locked: radiator hot faces, drive and nozzles (Q40), EYE apertures, the Dust Lance field, docking (Q33), EVA rails (RUN-011),
    livery (GU WAYFARER 001 stays provisional, 15!A216/A225). No access, rescue or pressure-boundary geometry.
  - Left over from M7: disposal of the original 869 MB capture `runs/20261019T1245Z-m7-walkthrough` waits on the owner.
  **Done when:** the owner has reviewed M8.1 and the agreed next module is built behind the same switch with the same gates.

- [ ] **M6 — Interactive subsystem expansion (owner 2026-10-19, S&E 15!A220 / 15!A227, 98!A121). PRIMARY presentation track.**
  M5 is closed: the owner accepted the hologram look and grammar as the preferred production direction (15!A220). The decisions of
  2026-10-19 are consumed in [OWNER_RESOLUTION_2026-10-19](references/OWNER_RESOLUTION_2026-10-19.md).
  - **Built:** the first M6 deliverable ([report](references/M6_HOLO_2026-10-19.md)). Chapters 6-8 of the same hologram scene:
    - EYE / Dust Lance / shield poses with the shadow test;
    - counter-rotating rings with lock and a crew walk;
    - radiator steps, damage and isolation.
    The report includes the discrepancy table.
  - **Left:**
    - the owner's optional hands-on review;
    - a user-visible clip at the milestone;
    - the next bounded chapters only after review.
  - **Not here:** the owner science track computes coupled fuel, engine, mass and heat in Sheets (15!A227). Claude canonizes none of
    those numbers.
  - Study states kept from M5, each a reversible L2 study with its numbers OPEN in the owner registers:
    - **Attitude and comms (15!A210/A211):** link budget, disturbances, dust limit and momentum storage OPEN.
    - **Nozzle supports (15!A214/A215, 15!A226):**
      - F8 into the central hub / spine and the sector trusses is the preferred topology;
      - load shares come only from FEA or a rigorous hand balance with joint stiffness;
      - the 0.20 m yoke standoff and the bore growth stay L2 comparisons;
      - next, when asked: parameterized joint stiffness, full 3D load cases and a readable cutaway.
    - **Aft robotic service (15!A213, 15!A225):** HGA gimbal ORU (0.88 m tool access) and the third cradle at 210 deg are the
      preferred studies. No HGA tool rating, no cradle build.
    - **BODY-C3 (15!A224):** the preferred L2 storage study. Deficits -1,752 / -4,294 m3 kept. No WF_STORAGE install, no wet-mass
      rebalance.
    - **Lettering (15!A225):** L1 GU WAYFARER 001 preferred, L2 the comparator. The project title is "G.U. WAYFARER 001" (the
      Y155 Great Union; the G.U.C. is founded in Y310, so it never names this ship).
- [ ] **S01 — Whole-body internal architecture (BODY-001). BUILT 2026-10-30 as PROTOTYPE (FUEL-SPLIT, WORKING), owner-accepted 2026-10-30.**
  TANK-AXIAL (owner brief 2026-11-01, approved 2026-11-01, S&E 15 OWN-TANK-AXIAL-2026-11-01): all propellant in thirteen axial vessels in the forward farm (X 109.25-137.85
  on the 289.5 m body), the body bay a dry store (docs/MODEL.md "Fuel storage"); the owner then moved every radiator aft of the rings
  (RAD-ZONE LOW/WARM sections, +44.5 m, Q38 panels removed; since the Graded Thermal Blade one V-groove bulkhead instead of the baffles; docs/MODEL.md "Radiator zoning"). **Open:** the hull penetrations, the cryocooler hardware (sized:
  0.40 MW into the LOW section), the zone sections' mass in B01, MLI beyond first order, PMDs for the coast. Also from the owner's 2026-11-01 07:13Z
  brief: ±X RCS jets on the aft and rim pods and the functional viewport colours (docs/MODEL.md "Functional review colours").
  **Done when:** those are released and applied.
- [ ] **S02 — Essential external hardware. READY where placement is independent of S01.** High-gain RF and laser comms, RCS clusters
  and tankage, star trackers and navigation sensors, position/warning/service lights, docking guidance and proximity sensors, EVA
  handrails and tether anchors along the maintenance routes, service panels. Size from bounded requirements (link budget, control
  authority, field of view); check ring sweeps, radiator/plume exclusions and the shield shadow before placing; each part with a
  function and a placement reason (S&E 37 F14–F17). **Done when:** reusable assemblies are built and inspected and a placement report exists.
  Slice 1 built 2026-10-18 (`exterior_hardware.py`, `components/exterior.py`, `[exterior_hardware]`; quick run
  `runs/20261018T065938Z-quick`, 27 added, 0 unexpected): docking targets, alignment lights and proximity sensors at both ports (below
  the corridor base, outside the capture rings, screened), airlock floods, rim and aft position strobes. Slice 2 built 2026-10-18 (report
  `references/S02_COMMS_RCS_2026-10-18.md`): two 4 m Ka dishes and a 0.5 m optical terminal aft of the blades, three aft and four
  rim RCS pods, all screened; sizing is a PROTOTYPE bounding case (owner rate, band, thrust and flip time NOT FOUND). Left: the owner's
  answers to the slice-2 questions; momentum storage (CMGs) inside the BODY-001 equipment bay once S01 is built; slice 3 (2026-10-29,
  owner review): three primary star trackers with coarse sun sensors at X 20 m, screened; lights' look pass done 2026-10-29
  (beacon and approach light classes); the service panels are the S04 casing access covers (ochre, S03). Slice 4 (2026-10-30, owner-accepted): the guided-EVA handrail on standoffs along `eva_route` at the airlock azimuth, tether anchor rings and two
  foot restraints on the forward collar (`exterior_hardware.eva_rails`, ochre); still a training fixture (EVA-048 HOLD, 44 RUN-011).
  Momentum storage built 2026-10-30: six CMGs on the body utility frames (`body_equipment`, PROTOTYPE sizing). Attitude check 2026-10-31
  (`attitude.py`, docs/MODEL.md "Attitude control check"): 44 min flips on the RCS (179 kg each at 300 s); the drive trims the burn's CG
  offset and its thrust axis must hold ±0.043°. Left: the owner's answers to the slice-2 questions; the RCS bottles (not placed); the
  rotor-bearing gyroscopic moment in a flip (about 130 kN m per ring) as a bearing load case.
- [ ] **S03 — Whole-ship material library and visual identity (Art Style Bible).** Structure, casing, insulation, hot radiator faces,
  cryogenic systems, optics, shielding, GU markings, maintenance zones; before/after hero renders.
  Slice 1 2026-10-18: the S02/S04 parts take the accepted M4 grammar (15!A202, 98!A112, Spacecraft!A16): ochre covers, dark
  joints and nozzles, off-white dishes and target (`look.exterior.functional_materials`). PARKED on the owner: the exterior stays proxy grey
  (15!H120) and the Drive gave no spacecraft palette, finish, GU marking, registry lettering or nav-light colour (reader 2026-10-18).
  Unparked 2026-10-24 into Phase 4 S9: the owner released a depiction-only PROTOTYPE family library and text-only markings (Art Style
  Spacecraft row 18, S&E 15 OWN-P4-LOCKED); its balance was selected at the S1 art gate 2026-10-24 (row 19), codified in S2
  (`[production.exterior]`) and completed in Phase 4 S9 (coverage, ram face, wear layer, ship name, runtime parity), with the S10 hero
  set. Remaining: the owner's review. The COAST exposure stays the owner's call (C01).
- [ ] **Exterior production refinement (2026-11-01).** Built on `claude/project-thread-sogbnr`: the bulkhead construction, the three hero
  cameras and the production families (docs/MODEL.md "Radiator zoning", "Hero cameras", S9). Left: the owner's review; then the next
  milestone: ring-exterior bearing and transfer hardware close-ups, Bow Shield panel mounting and EYE shutters in the hero views, nozzle and coil
  housing detail, tank dome closeouts and inspection ports, the First Ignition
  sequence on CAM_HERO_PROPULSION.
- [ ] **Thermal bulkhead mechanisms: follow-ups.** The gates, doors, bridge rail, interlock and panel mounts are built (docs/MODEL.md
  "Radiator zoning", references/evidence/thermal_bulkhead_mechanisms.json). Left: the Godot binding of the doors and bridge as a mechanism
  (the export carries each door's slide vector); panel-exchange tooling and drone class (OPEN); 1200 K part materials (layer 2's
  Ti-6Al-4V is not rated for 805 K; evidence open_items).
- [ ] **S04 — Construction detail across the remaining ship (M4 method).** Casing and access panels, drive section, thrust ring and
  nozzles, shield assemblies, internal framing and equipment mounts; L2 → L3 → L4 per assembly.
  Slice 1 built 2026-10-18 (`casing_panels.py`, `[casing_panels]`): aft body casing joint straps at the frame stations, longitudinal
  straps and access panels beside the keel lanes, screened. Slice 2 (`forward_shield.brow_panel_joints`): the Bow Shield's replaceable-panel
  joints on the skin's aft face (owner allowance 15!G202). Slice 3: forward collar straps broken round its openings and aids. Slice 4: thrust-ring node diaphragm plates. Left: drive section (physics-locked
  magnetic nozzles, Q40: no validated shell to detail), thrust ring and nozzles, further shield
  assemblies, internal framing and equipment mounts. Slice 5 (2026-10-30): cryocoolers on every fuel station and lobe hangers to the
  frames (S01). Slice 6 (2026-10-30): internal ring frames in the body module gaps, utility-frame beams (equipment mounts) and the
  thrust ring's bay splice sleeves. Slice 7 (2026-10-31): two handling fixtures on every replaceable Bow Shield panel (`brow_panel_fixtures`).
  Left: drive section (physics-locked), nozzles; further shield detail only where a function needs it.
  Nozzle construction slice (2026-11-02, owner-approved; evidence references/evidence/propulsion_detail.json): segmented warm coil casings,
  handling posts, strike-module inspection covers, per-nozzle service header and umbilical to the thrust hub, pin-jointed pickup lugs
  (docs/MODEL.md "Drive hardware"). Left: the services past the thrust hub, coil supports and loads (OD-024), strike-module coolant (OD-025).
- [ ] **S05 — Working interiors.** Workshop and fabrication, medical, operations/navigation, life support, cabins, storage and repair,
  Garden; connected to the traversal system, inside the pressure, rotation, thrust-gravity and evacuation rules.
  Built: berths, work/medical/ops, Garden/mess in both rings (ra1_berths, ra2_work, ra3_garden, rb_fitout), the SP-45 storeroom and
  (2026-10-31) a contained fabrication cell on the workbench and one ECLSS string per Garden sector (CO2, O2, water, Sabatier, trace
  units sized for six from the 41 study rates, PROTOTYPE); 2026-10-31 the Garden service lines end on the upper unit tops with a bulkhead
  flange per unit. Left: the ECLSS units' masses, volumes and powers beyond electrolysis; repair stations beyond the benches wait for G03's
  equipment release (no machine list is selected, so a station would be a guess).
  Helm room and lookout (`docs/MODEL.md` HELM-001, LOOK-001): built as PROTOTYPE. Left: helm shell structure, seals, air, cooling, fire
  protection and redundancy; the hoop's strength round the skylight, ring balance, shutter drive; both masses in the budget.
  Ring bays (`docs/MODEL.md` RING-BAYS): every bay of both rings is open, furnished and joined to one live ring, the crew's rounds,
  the way outside and the helm. Left: duties of the crew in ring B's new bays; drive, seals and latches of the fronts, a hold for their upper leaves under thrust, and
  the roof hatch, joints and fatigue of the collar round it, ring balance and the 473 t against the 330 t allowance
  (every open item of the habitat: `references/evidence/whole_habitat.json`).

## X — After Project FORTRESS: carried-forward objectives (FORTRESS closed by the owner 2026-12-05 17:12Z)

Project FORTRESS (owner mandates 2026-12-02 to 2026-12-05) is **complete** and closed: no further FORTRESS cycle and no autonomous
expansion without an authorized goal. Its results are reusable foundations, not production canon: the studies and variant in `lab/`
(human-acceleration, human-sensitivity, sustained-burn, burn-campaign, fortress-envelopes/-architecture/-propulsion/-manoeuvre/
-wsi/-topology/-sprint/-s/-flight/-qualification, acceleration-couch, first-ignition, first-ignition-d; variants fortress and
acceleration-couch), the pages Human limits, The Burn, Three ships, High-G flight and First Ignition (the seven-step journey in
`tools/wos.py` JOURNEY), the evidence in `references/evidence/fx_v1_journey.json` and `fx_journey_first_ignition.json`, and the
completion record (Claude Doc "Project FORTRESS: completion record, 2026-12-05"). Science Baseline / Fiction Delta stays the permanent
method (AGENTS.md). Ship configurations stay apart: **WSI-1.1** is the released reference; **Fortress-F** is a conditionally qualified
research configuration until production integration is done; **Fortress-S** is a future technology requirement, not a target for the
current ship. Work below starts only as an authorized goal (Goal Driver issue) or an owner brief.

**P — production integrations: open follow-ups** (XP-1 landed with #5 / PR #7, fc40539; the couch with #6 / PR #9, b0e426c)
- [ ] **XP-2 Acceleration couch, open items** (issue #6 landed): PMDS materials for shell and gel. The Burn and First Ignition stations draw the
      production couch in its burn pose (`tools/story_human.py` publishes `acceleration_couch.couch(..., 'burn')`), the berth panorama looks
      from its eye (`presentation/couch_view.py`), and The Burn's "Emergency trim" shows the study's 6 degree head-down trim (#24).
- [ ] **XP-3 Burn care and habitability** (issue #18): on main (23a3805); the author accepted the hold and trigger values as PROTOTYPE and kept
      ring A as the FAIL comparator (2026-12-06). `burn_care.py` (`[burn_care]`, PROTOTYPE): wrap litter with vacuum mattress, 9:1 haul kit and a powered capstan; the
      aft-down litter route to the refuge from every sector (spine-port sectors through their own hatch, the others along the corridor);
      the medical HOLD and thrust-reduction procedure; the thrust hygiene station (`Thrust_Hygiene`, every sector) and the burn day.
      Open: a 3D litter sweep with attendants (the screen is planar per bend), anchor and
      capstan ratings, suited casualties (no route: stabilize in place), medical acceptance of the class limits and postures.

**A — author decisions**
- [ ] **XA-1 First Ignition canon reconciliation** (decision packet #14, `lab/studies/first-ignition-d/DECISION_PACKET.md`; the decision and
      its integration are issue #25): waiting for the author on A1 to A5; write no day number to canon. Not canon. The
      First Ignition beat "Control fight" still tells the locked one-core canon; it changes with this decision. (XA-2 Burn Stack: done, #15 packet and #17 Drive write-back and register rows, c25ba40.)

**R — research carried forward (Track R unless named)**
- [ ] **XR-1 Fortress-F structure.** Shell and joint FE with damage and post-buckling; fatigue of core, joints and deck cone above the
      1.5 G sustained case (First Ignition days 14.9 to 19); margins beyond LC3 +0.02 / LC4 +0.01; reconcile the variant geometry with
      the qualified study (deck cone, thickened aft core).
- [ ] **XR-2 Fortress-F mission.** Arrival and departure near a station, abort and capture, surge reserve in the four-burn budget,
      braking and return margins; propellant management and equipment protection beyond the qualification.
      DPA-4 (#49, `lab/studies/mission-replay`, CANDIDATE) flies one rest-to-rest 0.016 c leg at the verified 21.77 MN (157 d, 6,439 t);
      DPA-1/DPA-3 used the unthrottled 46.1 MN profile, above the verified rating. Owner P1-P4 in its REPORT section 8.
      DPA-6 (#51, `lab/studies/dpa-integration`): wide braking on both braking burns costs about 379 t-equivalent of four-burn speed
      (0.0157 to 0.0152 c), more than the 52 t MAT2-F margin; passive stern protection (D5) stays unsized; options I1-I5 open.
- [ ] **XR-3 Fortress-S.** Beamed power at departure as a research direction (with the Fiji Drive study); register the requirement pair
      only if the story needs Fortress-S.
- [ ] **XR-4 Human model.** Originals still unread (DTIC Chambers, Bondurant, Clark; Pollock 2021, Whinnery and Forster 2013, Webb and
      Gray 1959, NASA-STD-3001 Vol. 2, the rapid-onset baroreflex sources); onset and jerk, repeated exposure, individual spread,
      off-axis loads; evidence per anchor (posture, onset, equipment, sample, endpoint); alternative clock formulations; sleep quality,
      a measured injury boundary, Burnmod maintenance.

**E — experience opportunities**
- [ ] **XE-1 Device acceptance.** A human review on a real phone and desktop (recordings), The Burn's stage in the phone's first view.
- [ ] **XE-2 First Ignition.** Sound (structure-borne only), the hub deck walked in 3D, the linked Burn Stack campaign flown
      interactively, more failure kinds.
- [ ] **XE-3 Envelope and pages.** Envelope chart: repeated exposure, injury, consciousness and survival lines, outcome-coded measured
      points, duty-cycle limits, bands; one section per Burnmod (mechanism, failure, maintenance, cost); a 3D anatomical model; the
      blood cloud contrast; a recorded voice; High-G flight with the WSI-1.1 hub interior, slosh, sensor error and more pilot actions;
      one visual language across mechanisms, anatomy, evidence and fiction (Art Style Bible, WEB_IDENTITY).
- [ ] **XE-4 Godot controls timing.** Read the IndexedDB line in the next runs and close once the pattern is clear (was FX-V2).

## A — WSI-1.1 production configuration: remaining problems

WSI-1.1 is the common production development baseline, released on main as d4fbf6e and deployed on 2026-12-04 (owner release gate; record
`lab/studies/wsi-architecture/REPORT.md`). ISSA, PSA and WSI are closed as architectural initiatives (owner 2026-12-04 13:36Z). Wayfarer now develops through its individual engineering systems, and Track R research stays separate from the Track F
ship. There is no further WSI convergence phase. The ISSA, PSA and WSI workspaces are archived in `lab/` (issue #34; lab entries
ship-systems-architecture, primary-structural-architecture and wsi-architecture/archive), so no branch is needed for them. Each item below is a real gap, declared in `data/architecture/deviations.toml` where a
production check reports it. None is silently accepted, and none changes canon or Drive data without the owner.

- [ ] **Distributed Fiji Crown: open items after the release** (FDA Phase VI, released as production by #21, d5869fd). Concept D,
      treatment D2, root R3: four `WF_FIJI_ENGINE` in `WF_PROPULSION_CLUSTER`, one mass owner `data/architecture/fiji_crown.json` with
      ENGINEERING_REFERENCE (Track R, 3,725 t district), FICTIONAL_PRODUCTION (1,100 t, 0.25 g sizing, selected) and
      LIGHTWEIGHT_DEVELOPMENT (800 t + MAT2, never the baseline). Open for the owner: adopting the register revisions (FT-P3-02/03, FT-15,
      FT-P6-D stay PROPOSED, register 1.7); the canon amendment (`phase6/CANON_AMENDMENT_P6.md`, its own authorized goal and Drive write);
      accepting 0.0157 c four-burn full return as the mission compromise (0.016 c needs FORTRESS at most ~734 t on WSI-1.1 or ve 24.07
      Mm/s above the 23.77 ceiling); the FT-15 ceiling (2,614 K before margin for the 800 t point). Kept open, not closed: the 1,843x
      radiation gap with curtain confinement and energy transport (FT-12, FT-13, FT-P3-03), field dump (FT-P6-D), HOT and mission
      findings. Wording still says "candidate" in the `fiji_crown.json` status (written by `fda6.py`; changes with the next FDA data
      revision, not by hand) and on the public Fiji Crown section heading (`tools/story.py`); found by #34. Follow-ups: MAT2 (#23 decision), GFX-9 (TODO W), First Ignition (#25).
      Explainer: journey page `engineering/fiji-drive/` (#42). History: `lab/studies/fiji-drive-architecture/` (REPORT_P6.md is the concise review).

- [ ] **D2 vessel seat margins (from the WSI-1.1 closeout).** Skirt struts r 0.14 m (D2 vessels at 1.5 g, margin +0.04; ledger row first
      order); slide 0.60 m against contraction 0.374 m plus 0.20 m dishing (margin 0.026 m).
- [ ] **T1-B residual requirements (FT-11).** IMLI-class blanket at 0.030 kg/m2 per layer with conventional per-layer performance, 6-year
      life and MMOD cover (unmet areal mass: +33.9 t; unmet performance: the +90 kW margin goes first, T1-A is the fallback); cooler-head
      ORU swap inside the 1.5-day helium-3 hold; the 8 mm vessel-envelope growth is not drawn (below proxy resolution).
- [ ] **MAT2 structural sensitivity (owner 2026-12-04: approved as a future development candidate, not in WSI-1.1).** Evidence closed in
      lab/studies/mat2-evidence (issue #20): like for like on WSI-1.1 it3, MAT2 is 1,650 t of known structure against 1,970 t (-320 t),
      sweep 17 N / 17 R / 10 C / 0 S-O / 2 CAT, damaged shutdown survives <= 1.5 full-thrust s. Still to do: re-close MAT2-F with explicit
      end stiffness in the sizing loop (R3-1/R3-2, R4-1, PB-1 L/1000), size the repair spares, owner decision R9-2 (datum cone X 88.8-93.6),
      R8-1 shutdown impulse agreed with FDA, a WSI re-convergence with the future propulsion architecture (Fiji Drive initiative), and the
      coupon -> element -> cassette -> assembly ladder (REPORT section 9, PLAN only); cage dose behind the shield stays OPEN.
      Propulsion-informed decision packet (issue #23, lab/studies/mat2-integration): on the FDA FICTIONAL_PRODUCTION ship MAT2-F is -267 t
      against the released ledger, four-burn 0.01607 c at the released tanks (0.016 c closes, 52 t margin) or -874 t at the same mission; the
      FDA shutdown (1.0 full-thrust s) meets R8-1; R9-A stops reach 502 kN at 0.234 g (R9-3: >= 540 kN for 0.25 g). Owner decision open:
      option B (adopt MAT2-F at the verified 21.8 MN rating, scope in REPORT section 10, its own protected goal) vs A (keep) vs C (defer).
- [ ] **WSI-1.1 explicit fittings (from mat2-evidence).** With explicit flange ends the current-material structure falls to lambda 1.99 /
      f1 0.102 Hz (closure target 2.2 / 0.105) and R3 costs +192 t, not the +110 t booked; the WSI-1.1 known structure is about 53 t light.
      The next structure promotion carries explicit end stiffness and the corrected R3 row.
- [ ] **WSI-P20 Overall length envelope (DEV-10).** Owner 2026-12-03: the 341.93 m body and ~373.7 m overall hardware (12 m Lance,
      19.73 m Vertex overhang) are accepted working prototype dimensions; do not shorten the ship. The deviation from the Drive WORKING
      220-360 m envelope stays until an explicit canon reconciliation.
- [ ] **PROP-WSI Propulsion capability initiative (owner 2026-12-03, proposal only; 2026-12-08: the FDA release #21 recorded the drive's
      capability in `fiji_crown.json`, and the structure's limit is SR-22-1; no separate task has started).** 21.8 MN / ~0.16 g at 13,886 t is the current WSI
      operating point, not the final Track F capability; 0.016 c stays the maximum reference velocity. A separate task (not started) covers
      thrust and acceleration profiles, Fiji capability, engine mass, power, exhaust velocity, propellant, heat, radiation, structural load
      envelopes, crew tolerance and whole-ship coupling; no proportional enlargement assumed.
- [ ] **WSI-P09 He-3 storage density (DEV-09).** The T-A He-3 vessels are sized at the he3.py bounded 58.748 kg/m3; the owner-screen
      58.61 kg/m3 leaves them 0.24 % short. A reference He-3 EOS check decides; a 0.2 m vessel stretch closes it if 58.61 stands.
- [ ] **WSI-P18 Vessel seats (PSA re-check).** Skirt struts re-sized to r 0.135 m (worst 1.5 g buckling margin +0.10, +1.8 t, +3.6 W
      conduction) and the forward V-link slide to a 0.60 m stroke (contraction 0.315 m + 0.20 m guide dishing); DEV-04/05 closed. PSA re-checks
      the deck seats with the new strut section; the margins hold only at today's vessel masses (see WSI-1.1 mass convergence).
- [ ] **WSI-P19 Lateral CG trim (DEV-06/07, interface requirement).** He-3 and H2 cannot load with zero lateral moment (538 and
      459 t m): lateral CG <= 0.072 m at departure, worst 0.050 m in the balanced burn, trimmed by 1.9 % differential thrust (5 % limit,
      PROTOTYPE) backed by RCS. A requirement on the propulsion initiative (PROP-WSI) and GNC; the per-species check is kept.
- [ ] **WSI-P17 Radiator datum frame (PSA re-check).** The aft root (axial datum) of each blade lands on a new Al-Li station frame
      at x -79.33 (SH-08, r 0.40 x 15 mm, 3.2 t, ring moment 2.6 MN m from a 5.1 MN m couple per blade, `wsi/p17_roots.py`); the forward root
      and the stays slide and keep their Ti clamps. PSA re-verifies the frame and the clamp bending in its model.
- [ ] **WSI-P21b H6a section S0 view (WSI-P21 done; bounded 2026-12-03, `wsi/p21b.py`; reconciled at the release gate: 2.0 MW/ppm is
      the plume-side share by reciprocity, 2.10 x the 0.0045 sheet-side factor; 784 ppm kept; the plume radiation itself goes to the Fiji
      Drive initiative).** The aft 21.65 m HOT sheet is fed as section
      S0 (33.1 t) and credited at the ISSA 20 % margin. Bounded: coast 1.53 GW of the 1.61 GW credit is available (drive-bay blockage 4.7 %
      per face), burn 1.54 GW before plume radiation; the plume takes 2.0 MW per ppm of jet power it radiates, so the credit holds only below
      ~784 ppm. The plume photon share of the Track F drive is OPEN (Vertex 1.5 needs < 0.59 % of yield): owner/propulsion decide. The reserve
      at fixed flow raises T_in 46 K to 2,037 K, inside the 2,050 K PROTOTYPE limit. Without S0 the owner-approved reserve is 76.34 MW.
- [ ] **WSI-P13 / WSI-P15 thermal (P13 bounded 2026-12-03, `wsi/p13.py`).** A flat three-layer bulkhead stack runs 1,347-1,573 /
      1,244-1,454 / 993-1,167 K and passes up to +4.31 MW into L2 (+9.3 % of its load; L2 has zero margin); layer 2 and 3 materials (Ti,
      Au on Ti) are over their ratings. Decision: refractory layers 2-3 and the Monte Carlo rerun (`lab/studies/graded-thermal-blade`)
      with the V-groove venting; L2 +0.9 m would cost ~80 MW of HOT. The HOT reactive reserve after trunk shading stays a working result.
- [ ] **WSI-P28 Transfer-drum end-wall sleeves (new 2026-12-03, `wsi/interfaces.py`; checked 2026-12-04).** The hub trays (r 0.985-1.05)
      cross the end walls of the rotating transfer drum: they need a stationary end-wall collar on the spine (r 0.975-1.07) with the drum
      rotary seals at r >= 1.07; the suited walk at r 1.45 keeps 0.03 m. CL-12 text corrected (it said "stationary on stationary").
      Accommodation checked at the release gate (`wsi/p28.py`): trays inside the collar (10/20 mm), crew port inside the primary seal
      planes (0.10 m), detoured trays 0.157 m clear of the suited passage, chamber depth 0.855 m. DEVELOPMENT LIMITATION: the collar is not
      drawn (it splits the rotating vestibule inner wall, a human-entry pack change); no structural, pressure or seal qualification claimed.
- [ ] **WSI-1.1 interfaces (2026-12-03, `wsi/interfaces.py`).** The 32 designed rotor gaps all hold their allowance stacks (station load
      59.7 kN, magnetic bearings >= 6.2 MN/m per station; drum gap needs 26.5 of 30 mm). Touchdown clearance is fully allocated (margin 0):
      bearing stiffness and the 2 mm control margin are requirements, not results. ECLSS ducts 5.8 m/s, 707 Pa (PROTOTYPE sizes).
- [ ] **Structure at full engine power (OF-1, `lab/studies/outer-frame`).** Three outer beams, the engine frame and heavier walls hold the drive's
      full 46.1 MN: 0.25 g at departure and 0.56 g at the end of the last burn. (1.5 g is a separate short surge rating of 277 MN; the frame
      is not sized for it.) Open: SR-22-1 joints, fatigue, creep and dust hits of the outer beams, and dynamic loads beyond the 1.12 ramp
      factor; SR-22-2 the first mode with the Fiji district on a WSI-placed snapshot; SR-22-3 pickups with the district.
- [ ] **R9 requirements (owner decisions 2026-12-04, `lab/studies/wsi-architecture/R9_ASSESSMENT.md`, release record section 5).** OD1: S-HUB cut (DC-5)
      accepted residual risk with the R9-D sleeve and separation items 2-5. OD2: R9-A crush stops adopted (144, 2.5 t; gap 0.30 m vs worst
      travel 240 mm, no restraint in ordinary operation); crush-stroke absorption >= the 502 kN case at every station stays a PSA sizing
      requirement. OD3: no collar string; ring-local survival 72 h booked; common modes stay registered (hub cut, aft generation, one power
      coupling and one crew port per ring, refuge/manifold/coupling within 2.5 m, hub coolant, one A26 mast); the collar string remains the
      future alternative. OD4: IVA suit family (no PLSS, >= 60 min breathing and bounded vacuum exposure, passage circle <= 0.80 m,
      donning < 2 min, never EVA-qualified); suit pattern and sizing, glove dexterity, leak rate and casualty transfer (RESCUE blocked at
      the 0.90 m ring-B port) are human-systems development items.
- [ ] **Bow Shield and guide-plane displacement (PSA P3 note).** The 412 mm was the farm forward guide plane (X 190.28) binned as Bow Shield; the Bow Shield moves
      ~160 mm aft at departure, tilt 0.04 deg steady / 0.3 deg engine-out. Function limits agreed as PROTOTYPE; open: Eye jitter under TVC (IV.4),
      shutdown profile (IV.4), IMU + star-tracker co-mount plate at the bending node (WSI to place).
- [ ] **PSA Phase IV return (c089494, 2026-12-03).** Taken into the hardened WSI-1.0: robust target lambda >= 2.2 / f1 >= 0.105 and the
      P4_WSI10_robust structure mass (1,412.1 t incl. fittings, first-order coupled update; member geometry unchanged until PSA exports
      members). Next snapshot WSI-1.1: MAT2 (1,187.7 t, CFRP-HM allowables unqualified) from a member-level export. SC-06R: survive the loss
      of a full rail pair at any station (X -55 and X +1 catastrophic today); owner 2026-12-03: pair-loss bypass at X -55 and X +1, six paired rails kept. PSA sized it per damage event (3b986f6, P4_WSI10_robust_byp2@9c94eaf: 1,479.6 t, +67.5 t, lambda 2.59, f1 0.106 Hz; residual lambda after a pair loss: X -55 shutdown-only 1.02-1.42, X +1 reduced 1.48-2.10; R3 fittings stay +110 t). Not yet in the built members or the hardening rows: take it with WSI-1.1. R9: damage classes and concepts assessed (see R9 decisions below; no second spine). R4 distributed
      spine/deck transfer at X 106-110 unsized (junction crew passage).
- [ ] **WSI-P08 / P10 GNC.** IMU: 2-of-3 cluster on the nav plate at WSI x 88.75 (PSA R5: notch at 0.8 f1, 0.6 s loop budget; no aft backup). Ring 2x spin within 3 % of f1 at half tanks: ring balance tolerance or mid-burn spin change (PSA R6). C-01: fault shutdown ~2 s, startup ~30 s (PSA R8). Closed-loop TVC and the ring-spin crossing on flight hardware (bounded, not closed).
- [ ] **WSI-P22 Collar inside the shield shadow (PSA re-check).** Every collar, farm-deck and guide node at r >= 34.9 m moved 1.05 m
      inward (SH-07; 2 m truss depth kept) and node fittings capped at r 36.9 m: outermost structure r 36.71 m, DEV-11 closed, rotor sweep
      clear. Geometric shadow only: dust and radiation protection of the collar are not validated. PSA re-verifies the shorter radial members.
- [ ] **WSI-P23 Casing penetrations (CL-01, CL-02, CL-11; designed).** Every member and thermal line crossing the 150 mm casing has a
      Ti sleeve with a 30 mm sliding gap and boot (`casing_penetrations.toml`), and the NaK mains run inboard at r 5.62 m. Open: the casing
      stays a closed proxy (cut-outs, seals and boot materials not modelled; sleeve mass is a first-order ledger row).
- [ ] **WSI-P25 Hub services (CL-12, designed).** Risers, manifold and six spine trays carry HVDC, data, refuge feed and ECLSS-A/B
      air, coolant and water from the hub rack to both fluid couplings (`hub_services.toml`). Open: duct and tray sizes are PROTOTYPE
      (no flow or pressure-drop calculation); the vestibule end-wall sleeves are not modelled. The four trays beside the two crew ports
      step out to 34 deg either side of each port over its length (`tray_detour`; the full pipeline's HUM-001 route sweep found the suited
      climb out of the spine 0.20 m into them); the suited walk round the vestibule clears the trays by 0.023 m, the tightest route margin.
- [ ] **WSI-P26 Rotor swept volumes.** CL-07 and CL-08 are closed: no stationary part lies in either ring's full-revolution sweep at
      the 0.10 m allowance except the designed bearing gaps (`wsi/rotor_sweep.py` (WSI branch, lab/studies/wsi-architecture), results/hardening/rotor_sweep_cp1*.json).
      Open requirement: the despun drum doors run on a 30 mm gap, below the 0.10 m deflection/play/assembly allowance; the drum
      bearing stiffness must hold the door gap, or the gap grows.
- [ ] **WSI-P27 Spine bore and forward fittings.** Trunk, refuge, shelter, airlock and docks are clear of the PSA truss
      (`structure_hardening.toml` SH-01..06; first-order sizing, PSA re-verifies the cone saddle, shelter ring frames, portal cages and
      collar fittings). CL-09 closed by the SH-09 and SH-10 K-braces (az 66 and 4, r 5.30, first-order; PSA re-verifies).

- [ ] **EC-1 reconciled candidate in production (#105).** `[reconciled]` builds the #79 candidate (closed Bow Shield and turrets,
      Crown girder, rerouted collar legs, Stern Shield, Rim Back Cover, Engine Armour, Strike Net, stern Lance) as CANDIDATE with zero
      protection credit and no booked mass. **Open (owner):** U1-U9, T4, T6, K9, E1-E7; EC-H (#111) moved the LOW tabs over the farm
      as an outward canopy (no ledger change; the LOW capacity gain, the tab feed lines and the clevis joints are not booked or drawn); PMDS bindings for the new display materials; the Vertex evidence stays on the released strut frame
      until re-run; EC-2 (#106) synced the public pages and pictures; EC-3 (#107) filmed the production ship on the pinned DPA-4
      timeline (the 2-D replay and the DPA-5 films stay as history; the leg is not re-flown for the +303 t). Record `lab/studies/production-integration/REPORT.md`.

## O — Wayfarer Operating System track (owner brief 2026-11-21)

The website as the ship's interface: one ship, one operating system, multiple devices. Rules: AGENTS.md "Wayfarer Operating
System"; standard: [docs/WOS.md](docs/WOS.md). The shell and the first-visit Overview are on `main` and owner-approved (2026-11-21);
issue 84 (owner review 2026-12-27) made the pages calmer and regrouped them into Ship, Experience and Engineering.

- [ ] **Home picture of the finished ship (issue 84).** `home_picture.py` and `thumbs.py pack --only home home-tall` again once issues 85 to 89 are built.
- [ ] **#155 mobile gateway.** The shared shell and its phone layout are in.
  Integrated and verified (#163, `work/wayfarer-mobile-integration/`). Left: physical-phone checks (thumb reach, safe areas, gestures,
  screen reader) and hardware numbers (Status › Benchmark, #145); the Fusion Engineering chapter and stage rows still scroll sideways
  inside their strip on a phone. AGENTS.md still names Discover, Explore and Science (`web/` row and "Wayfarer Operating System"); it is a protected
  file, so its update waits for the owner's authorization.

- [ ] **Story link (parked, owner 2026-12-23).** About links the story once it is published; lore stays off the site until then.
- [ ] **Mission clock.** A canonical mission epoch before any clock is shown (none until then).
- [ ] **WOS-UX follow-ups.** Simulation pages: result-to-record links where a result names an open problem; Explore Ship part panel linking the part's
  Engineering record. Thumbnails: rerun `tools/thumbs.py` when a simulation changes visibly (model pictures are held to the
  model identity, EC-4 #108).
- [ ] **WOS-2 — Checks.** Make the viewport matrix (7 viewports, overflow, ship line, modules reachable, control parity, 44 px shell
  targets) and the axe-core WCAG 2.1 A/AA pass a `web_check.py` part (axe injected, never shipped).
- [ ] **WOS-3 — Workspaces.** Ship (docked panels, Engine drawer as a side panel on a workstation); Engineering records with a section rail on a workstation. Viewer: drop its duplicated token block and base
  rules now that it loads `site.css`.
- [ ] **WOS-4 — Godot.** HUD configurations as in-world devices (Crew Cuff, slate) and the launch page under the shell; package
  becomes STALE, so a `runtime-export`.

## W — Web Graphics Engineering track (owner brief 2026-11-15, persistent)

The best practical combination of visual fidelity, physical plausibility, browser compatibility and rendering performance for the
three web experiences. Rules: AGENTS.md "Web Graphics Engineering"; technical standard, renderer limits, budgets and benchmark
method: [docs/WEB_GRAPHICS.md](docs/WEB_GRAPHICS.md). This section is the only tracker for graphics work. Optional, outside WF-R1.
One bounded GFX task per session, each with its own baseline, change, comparison and owner review; a phase starts only on the owner's
go. Evidence classes: HW (real device), EMU (emulation), SW (software WebGL/llvmpipe, relative only). No complete HW benchmark record
exists yet (the owner's first desktop run, 2026-12-19, is in `lab/studies/device-diagnostics/REPORT.md` section 8).

- [ ] **GFX-1 — Performance baseline. READY (GFX-0 rules approved 2026-11-15); keep it focused and lightweight.** Reuse the viewer `stats`/`?diag`,
  `web_check.py` metrics, `profile_views.gd` and the IMPLEMENTATION.md benchmark protocol; add no benchmark framework. SW numbers
  are for reproducibility and relative comparison only, never a statement of real-GPU performance.
  - 1A Viewer SW baseline: views B1–B3 (WEB_GRAPHICS §9.2) on current `main`, three runs each, recorded in
    `references/evidence/gfx_baseline.json`; texture and material counts of the GLB included.
  - 1B Godot camera marks: fixed, repeatable B4–B6 positions or scripted paths (walk corridor, ring A sector, EVA drone/hatch/radiator/
    cluster), and `profile_views.gd` views for the EVA scene; SW baseline of each.
  - 1C Web frame-time readout for the Godot build (a `?diag`-style overlay, presentation only), so the owner can read the same numbers
    on a device as on the viewer.
  - 1D Owner HW procedure: one page with the URLs, views, resolutions and the record of WEB_GRAPHICS §9.3; the owner's desktop and phone
    results recorded as HW. **PENDING (HW)** until then; this absorbs the real-hardware items of P05, P4 S11, FSH and WEB-003/004.
  - **Done when:** every B view has a SW record and a written HW procedure; HW rows exist or are marked pending.
- [ ] **GFX-2 — Viewer improvements in the existing renderer. AFTER GFX-1A.** One experiment each: baseline, one change, comparison,
  adopt only if better.
  - 2A Pixel density: review `min(devicePixelRatio, 2)`; evaluate a cap or preset with input coordinates, picking, canvas size and
    resize correct.
  - 2B Render on demand: done in the viewer (#37, docs/WEB_GRAPHICS.md §7). Left: the Engineering pages that still draw every frame
    when idle (`fortress.js`; `first-ignition.js`, `flight.js` and `burn.js` before a run starts and after it ends), each with its own
    before/after count (the journey pages settled with #24, 1b79fbf).
  - 2C Depth: done for whole-ship views of Ship 3D and the Build steps (#347, #319, docs/WEB_GRAPHICS.md §7). Left: close views and Luna
    Yard, by `reverseDepthBuffer` where `EXT_clip_control` exists, against logarithmic depth, with overlapping shells, picking and the
    ghost, hologram, outline and shield shaders verified; the comparison on a real graphics chip (#144).
- [ ] **GFX-3 — High-fidelity reference prototype. AFTER GFX-1; OWNER review before it spreads.** One interior corridor (spine or a ring A
  sector) and one exterior engineering assembly (a radiator root or the propulsion cluster), in `work/<task>/`, in the Godot web build:
  PMDS appearance consistency, roughness and normal detail, restrained wear, practical and emissive light, baked indirect light where
  static (ring-local only on rotating parts), reflection probes, ambient contrast, shadow quality, exposure and colour, hierarchy.
  Before/after stills and HW frame time where available. No new material selections or engineering assumptions as canon.
- [ ] **GFX-4 — Draw calls and geometry. AFTER GFX-1A.** The viewer's part is done (#193, WEB_GRAPHICS §6.2). Left: Godot MultiMesh or merged static detail where nodes are never picked or
  moved alone; generated render LODs and visibility ranges only after a benchmark (WEB_GRAPHICS §6.1). Includes the radiator blade
  lineage from P05 if instancing needs it.
- [ ] **GFX-5 — Godot scene optimization. AFTER GFX-1B and GFX-3.** Interior and exterior separately: the 8-lights-per-mesh limit against
  the nearest-8 lamps (#148), LightmapGI (bake needs a RenderingDevice machine) and probes, shadow budget, material and shader cost, culling,
  instance organisation, LOD and visibility ranges, texture memory, transparency and overdraw, camera clip distances (24-bit depth, no
  reverse Z). Physics, traversal, gravity transitions, mechanisms, EVA and controls unchanged; checked in the actual web export.
- [ ] **GFX-6 — Adaptive quality profiles.** Built in #124 (render scale and LOD threshold rungs, High/Medium/Low/Auto, stored apart
  from the controls; WEB_GRAPHICS §8). Left: tune the 50/28 ms thresholds and the Auto default per device class on HW records of the
  on-site benchmark (`status/benchmark/`, WEB_GRAPHICS §9.5; phone and desktop, #145) and whether #148's ambient occlusion on the top rung
  pays on a phone GPU (`lab/studies/route-lighting`); add MSAA, lamp-count and visibility-range rungs only with HW evidence (AFTER GFX-5); a 30 fps cap
  for sustained thermals only if a 10 min HW run shows throttling.
- [ ] **GFX-9 — Viewer scaling initiative (registered by the owner at the WSI-1.1 release gate, 2026-12-04; not started).** Draw-call
  reduction and shared looks are done (#193: 6,419 to 229 submissions, SW). Left: selective subsystem loading, the 21 MB of buffers #193 added, an LOD architecture, GPU and
  renderer-memory performance, all keeping individual equipment inspection (one ID, one pick per placement). Baseline: 11.76 MB, 5,829 draw
  calls, 1.76 M triangles (`references/evidence/gfx_viewer_wsi11.json`). Builds on GFX-4 and GFX-7; its own task and owner go. Requirements carried over from the release gate (owner 2026-12-04 13:36Z):
  natural browser memory use (without a forced collection), peak memory, long-session behaviour and real-GPU performance. The
  retained-memory check (`web_check`: one forced garbage collection, then start + 200 MB) is the standard regression check, not a waiver.
- [ ] **GFX-7 — Assets and loading. 7A READY after GFX-1A, the rest AFTER GFX-3.**
  - 7A The viewer download is 10.22 MB of its 12 MB budget since #316 (one Draco grid per mesh, `docs/WEB_GRAPHICS.md` §6.4), with the aft
    Brow's surface in it. Left: selective loading of inspection detail, measured, before the next large geometry growth (never raise the
    budget silently).
  - 7B Texture budgets, mipmaps and formats (S3TC desktop today; ETC2/ASTC or KTX2 for phones) once textures exist.
  - 7C Cache and wasm start-up cost; reusable material assets; generated render LODs. Deterministic, content-named outputs kept.
  - 7D The first spacewalk still stops the picture for about 2.5 s (SW, #317, `docs/WEB_GRAPHICS.md` §12), mostly for shaders that the
    new scene's first frame compiles together: sun and planets, lettering, plume and suit. Left: spread those over frames, and the phone session
    (#144, `play/<page>.html?phone-test`) that decides whether phones keep the views open too.
  - 7E The first start draws later than at program #260's beginning (SW, #320, `docs/WEB_GRAPHICS.md` §12): 89 shader programs, most of them engine
    variants that are never drawn. Left: fewer kinds of material in the walk, or an own engine build, which is deferred; a phone's figures are #144.
- [ ] **GFX-8 — Cross-browser and devices. AFTER GFX-1D, continuous.** Chromium, Firefox, Safari where accessible, desktop discrete and
  integrated GPUs, Android, iOS; record unsupported, untested and failing separately (absorbs the Firefox/Safari item of P05).
  8D WebGPU and other renderers as separate research only, never a production requirement.
- [ ] **GFX-10 — Explore · First look follow-ups (#133, #146).** The #128 hardware checks L1–L4 on the live page (orbit frame time on the
  reference phone, Android tab memory, a real 4G cold load, the walk handoff) and whether #146's batching (578 draw calls, +31 MB GPU
  buffers, about 0.4 s SW of merging at load) pays on a phone (#145). The wire headroom is 0.45 % of 5 MB: win margin before any growth,
  never raise the budget silently. Evidence: `references/evidence/gfx_explore_first_look.json`, `gfx_explore_draw_calls_146.json`.
- [ ] **GFX-11 — The ship's real materials (issue 87, 2026-12-27).** Families, light, surface pattern and wear cover the whole outside
  (docs/MATERIALS.md "The ship's outside"). Left: new model pictures with the new baseline, and a check on a real phone and a Mac with weak
  graphics (HW PENDING).
- [ ] **Fusion Ignition page (P08) follow-ups.** Render on demand while paused (it draws every frame today) and the Dust page's
  pixel-ratio policy; SW numbers in `references/evidence/gfx_fusion_ignition.json`, HW PENDING.

## How to work through this plan

- A01–A03 are done (capture 2026-10-16, full pipeline and runtime export PASS). **Primary focus: S** (the spacecraft). Select one step per implementation slice; the plan itself does not start all steps at once.
- Studies named `studies/<name>.py` below are retired: `git show 038ae90:src/wayfarer/studies/<name>.py`
  restores one into `work/<task>/` when its entry is picked up (AGENTS.md "Where things go").
- IDs remain stable when entries are removed; do not renumber. Only unfinished work stays here. On completion, put current behavior in
  `docs/MODEL.md`, evidence in the existing relevant review, and remove the entry. Git and `references/` retain history.
- Dependency IDs refer to acceptance evidence even after a completed entry is removed. A later phase may proceed when its own
  dependencies are satisfied. Numbering is the preferred order, not a requirement to idle behind an unrelated owner answer.
- Keep two primary tracks: **owner science** and **local production**, plus at most **one bounded architecture study**. Finish or park
  that study before starting another. Rescue, HR, EYE and drone architecture do not become four simultaneous studies.
- Status meanings: **READY** = actionable now; **AFTER IDs** = local prerequisites; **OWNER** = named release/review is required;
  **PARKED** = explicitly outside the current critical path. A step can contain preparation that proceeds before its owner gate.
- Every slice uses the existing AGENTS.md loop and selected checks. Geometry: scoped quick pipeline, expected prefixes and affected
  interface inspection; review whole-ship previews first. Full pipeline before a geometry-changing commit; accept only intended full
  results. Runtime: check a current package, export when stale, inspect the three runtime views after visual changes. Docs need no tests.
- Work on main, preserve ART and backups, one build writer. Commit only when asked. Pruning remains a separate user-approved action.
- Sheets owns physical calculations. Unsourced choices remain PROTOTYPE and unknowns remain `known = false`. No model measurements
  become canon automatically. S&E 27–31 remain HOLD / DO NOT REBUILD: no engine, ship-size or radiator redesign from those studies.
- Owner questions are batched root-impact decisions (S&E 48 WF-009..017), with timestamp IDs and existing queue threads reused.
  Any Drive write needs user authorization; completing a local step does not itself authorize posting or deleting correspondence.

## B — Obtain the science inputs that control shape and operation

These are owner tasks with local measurement/import support (WF-003, SIM-031). Reuse the posted P0 packet
[references/P0_SCIENCE_REQUEST_2026-10-14.md](references/P0_SCIENCE_REQUEST_2026-10-14.md), Doc 2026-10-14T12:12.
Reversible production work in C can proceed while these wait.

- [ ] **B01 — Operating point follow-ups. WORKING 2026-10-31.** The whole mission is closed (S&E 15 OWN-B01-FULL-RETURN-2026-10-31,
  docs/MODEL.md "First Ignition operating point"): 0.016 c kept, propellant for four burns (2,797 t, departure 4,426 t), the drive held at
  its 21.77 MN peak (first burn 0.50-0.64 g over 10 days), a return torus and a 245 m body. Left: the absorbed fraction (4e-5) is a drive
  requirement, not demonstrated; `flight_timeline` and the rig still show the 1.5 g design ramp, not the flown power-limited burn (switch
  them with B03); boil-off over the six-year mission and tank insulation are OPEN.

- [ ] **B02 — Release mass allocation, power and shielding interfaces. OWNER.** 2026-10-31 (S&E 15 OWN-B02-MASS-PLACEMENT-2026-10-31,
  13!A18:I36, `mass_model.py`, docs/MODEL.md "Placed mass model"): a WORKING placed mass model gives CG and inertia per burn state, the
  per-species zero-moment vessel loading (TANK-AXIAL), ring trim and spoke loads. Still open: owner adoption of positions (the rig keeps
  `physics.center_of_mass`/`inertia`/`mass_distribution` OPEN until then), whole-ship electrical loads and coast/survival generation,
  shield stack, spoke strength, rotor-motor and water-trim authority, and the 40.2 t corridor mass outside the
  330 t rotating allowance.

- [ ] **B03 — Import authoritative flight and thermal histories (FUT-001). OWNER; uses the B01 operating point.** Consume released frames through the
  existing importer: twelve time-tagged channels and two phase/event streams, including acceleration and the First Ignition heat clock.
  **Done when:** applicable released channels drive Blender/Godot consistently and provenance is verified; required missing channels
  keep this step open. Do not replace the 1-D route with an invented solution.

- [ ] **B04 — Release absolute mission/navigation data. OWNER; uses the B01 operating point.** Obtain epoch, heliocentric frame, absolute 3-D states,
  ephemerides and timed Kuiper/return events through S&E 22–26 and 50; 25 rows 14–21 are currently OPEN.
  **Done when:** the owner validation gates support the intended journey, Kuiper maneuver/resource assumptions and six-year return;
  data is ready for J03. This does not authorize a local mission solver.

## C — Finish the existing production milestone before expanding it

- [ ] **C01 — M4 final render signoff. OWNER REVIEW.** Direction answered 2026-10-17 (S&E 15!A202, 98!A112, Art Style Spacecraft!A16):
  the construction grammar is accepted for the continuing model; red/yellow root colours are a review legend only (applied: datum and
  slide mounts grey, Godot inspector key L draws the legend); IGNITION keeps physically plausible 1800 K emission, hierarchy by
  silhouette/framing/exposure; COAST off-burn carries the ordered shield/Crown/rings/radiator/drive read. Matched IGNITION and COAST stills
  of the current model: `runs/20261017T1200Z-m4-burn-coast` (`hero_preview.py --state COAST --functional`). Left: owner inspection of
  those images and the next shield-rear slices. 2026-10-19 (15!A222, 98!A123): matched pair kept as the comparison truth; COAST editorial
  stills `runs/20261019T0800Z-m4-c01-editorial` (`--editorial-ev`, +1 and +2 EV; +2 selected, no clipping, emission unchanged, captioned
  "COAST — +2 EV editorial exposure, not comparable brightness"). Left: owner inspection of the final stills.
  **Done when:** the owner signs off the final views; no render is marked approved unseen, concept fill stays labelled ILLUSTRATIVE.

- [ ] **C02 — Review Ship/Space Navigator and defense text. OWNER REVIEW; AFTER A03.** Review six Ship WHAT/WHY/SHOW ME cards,
  instrument appearance (NAV-018), Space chart/legend/line styles (SPACE-033), DRAFT WHY wording and celestial lore scope
  (Tale NAV-TOUR-11), and AVA PHYSICAL/EXPLAINER wording. **Done when:** reviewed wording and visuals are applied, provenance and
  LIVE/PREVIEW/SCHEMATIC/UNKNOWN/HOLD disclosures remain intact. No extra hotspots without a purpose/source.

- [ ] **C03 — Complete outstanding hands-on reviews. AFTER A03; repeat affected parts after C01/C02.** Review the walk (both rings, desktop,
  web and phone; J06) and Explore Ship's picking and styles. The 13 October M1/M2 user run is
  existing evidence, not a request to repeat unchanged work. **Done when:** remaining interactions have recorded human review,
  reproducible findings are fixed and affected checks pass. Scripted screenshots alone do not establish hands-on acceptance.

## D — Resolve the coupled rescue and service architecture (M3 / ACCESS-005)

Use `studies/access_integrated.py`, `references/ACCESS_INTEGRATED_2026-10-11.md`, `SHEETS_INPUTS_2026-10-11b.md` and
`RESCUE_REPLY_2026-10-14.md`. Current result: no chain passes; Ring B care 0/24 (the six Garden passes needed Garden_Rack_1 removed, which 15!A174 keeps; composer
re-run 2026-10-16), Ring A −0.171 to −0.455 m, 31/32 closures unqualified.
The earlier Garden 24/24 was a zone screen only. No pressure cutout, port, guard, pin, mass or rating is released by these studies.

- [ ] **D02 — Ring A/B care and transport coverage: owner HOLD items only.** Coverage closed by Claude under the owner's delegation
  (PROTOTYPE, `references/evidence/d02_coverage_2026-10-30.md` passes 4 and 5): 24/24 occupied-sector states PASS through the CIRC-001
  corridor with 0.75 x 2.00 m doors; the 1.5 g care station kneels at Burn_Couch_1 and leaves a 0.534 m sidestep passage to Burn_Couch_2
  (+0.077 m against the 0.457 m maintenance walkway; the side attendant yields for a forward-facing pass); the head-up door turn of a
  spinally immobilised patient is accepted with conditions (rigid support under the mattress, anti-slide strap, under 1 min, not when
  hypotensive). The hold times and thrust-reduction triggers of `burn_care.procedure` for 15!A197 are accepted as PROTOTYPE (XP-3, author
  2026-12-06); suited casualties keep the crew tubes (15!A221); ring A port remains a FAIL comparator (kept by the author 2026-12-06,
  though the XP-3 litter screen passes it in 2D).

- [ ] **D03 — Build the SP-13 second exit. TOPOLOGY DECIDED 2026-10-31; build with D04's SP-12 build.** Pass 6 (Claude under the
  owner's delegation, S&E 15 OWN-D03-SP13-EXIT-2026-10-31, `work/` study kept in `references/evidence/d03_sp13_exit_2026-10-31.json`):
  the 1.20 m side gallery (az 125°, r 3.8 m) ends in an isolation antechamber inside the refuge's water envelope, two pressure-seated
  plugs seating in opposite directions with equalisation valves and manual overrides from both sides; refuge sealed and shielded in 6 of
  6 single faults (one stepped closure: 2 of 5), +509 kg. At locked 1.5 g the gallery is a ladder shaft with protected fall arrest.
  Left: leaf/dog ratings and seals (pressure flight HOLD), the water-jacket stack, routing past survival reserve 1, the suited casualty
  (MARGINAL +0.021 m), then the built gallery and its sweeps. Nominal 80 kPa both ways is an analysis input, not a door rating.
  The suit rooms it led to are no longer there. A lock and gallery at 120° back into the trunk are built behind a switch that is off (#455,
  `data/spine_ways.toml`); left: switching it on with the owner (#460), seals, and the undrawn booked frame that crosses both exits.

- [ ] **D04 — Build SP-11/SP-12 forward access. PATH DECIDED 2026-10-31 (study); build after owner approval of the fitting change.**
  Pass 7 (Claude under the owner's delegation, S&E 15 OWN-D04-FORWARD-ACCESS-2026-10-31, `references/evidence/d04_forward_access_2026-10-31.json`):
  the suited-casualty turn into SP-12 was squeezed between the 1.20 m hatch rim and the floor (−0.013 m). Chosen: SP-11 aperture 1.35 m
  (2.4 m chamber), a 0.15 m turning well in the SP-12 floor layer, the forward plug rail only along the park run, and a relay handover at
  the floor slot (feeder above, receiver in the trunk extension). Three-seed sweep: suited-casualty turn +0.090 m and litter +0.10 m PASS,
  rescuers at the slot +0.109 m PASS. Left: rescuers during the turn +0.003 m MARGINAL; limp unrestrained casualty MARGINAL (secure limbs
  first); seal, dogs, rim pins and the 132 kN reverse retention (pressure flight HOLD); the Airlock_EVA fitting grows 2.2 → 2.5 m outside
  and the hull penetration 1.5 → 1.65 m (production change, owner approval); L1-A 205/210° stile S-bends, knees and tether loads; spin
  and 1.5 g SP-12 geometry (thrust: no casualty transfer, 15!A197). Then build the hollow shirt-sleeve SP-12 entrance and D03's gallery.
  `lab/studies/spine-heart` (#449) finds this way no longer needed in the ship of today once the opening from trunk to airlock is 1.10 m clear;
  that opening and its door are built behind a switch that is off (#455, `data/spine_ways.toml`), to be switched on with the owner (#460).

- [ ] **D05 — Close thrust steps, arrest and closure families. OWNER; AFTER D01–D04 as affected.** Resolve B3H2 newcomer +0.049 m and
  always-held grip +0.030–0.033 m margins without relaxing the 0.05 m study target; links above 0.206 m remain candidates until rated.
  Apply released closure-family two-way loads, seals/isolation and recovery requirements, including refuge egress/rotary interfaces.
  **Done when:** required actor/kit transitions and pressure/fault cases pass at the stated maturity; no family retrofit before
  owner qualification. Sources: `CHAR_STEP2_HATCH_STEP.md`, S&E CLOSURE-005 / OD-034–040.

- [ ] **D06 — Integrate selected access architecture. AFTER D02–D05 and required owner releases.** Move only selected forms into
  shared formulas/generators, preserve route/pressure interfaces, update the integrated chains and readback.
  **Done when:** affected build/inspection and complete required route cases pass, visual/human-scale review is complete, and MODEL
  distinguishes installed geometry from studies. No final fit-out on a failing rescue path.

## E — Implement HR-001 as one bounded L2 study

Dependencies: A01 and the architecture-study slot. Does not wait for a fictional numeric performance claim; geometry may be PROTOTYPE.
Source handoff: Model Status Heat Recovery Implementation HR-P00..19; S&E HR-001..004 / OD-041. Reuse existing Brayton A/B and all
four nozzles; preserve hot/warm/cold loop separation, fixed radiators, core and cryogenic tanks.

E04 accepted 2026-10-17 (15!A203, 98!A113): candidate B is the preferred L2 packaging study (fail-to-BYPASS, Brayton A/B and the
original H2 line kept); HR-F09..F11 replay the owner's register S&E 39!A32:I36 (`studies/hr001_states.py`). The first owner physics
packet (Q_src, T_src; H2 mdot, p, T, phase, enthalpy in/out; field/plume/dose keepouts) is an F02/F03 input; energy and flight HOLD.

## F — Integrate physical systems from released inputs

- [ ] **F01 — Package fuel/reaction mass and structural/shield consequences. AFTER B02 (B01 operating point WORKING).** Build sourced tank volume envelopes,
  feed/service/thermal clearances and mass-placement interfaces. Apply released shield layering/water distribution and consequential
  spine, ring, collar and thrust load-path changes through owner-approved designs. **Done when:** installed envelopes and source
  budgets agree, service routes fit, affected interfaces pass, and remaining unsized members are clearly bounded. No speculative
  acceptance of the held linear-engine/size studies; no additional mass hidden in proxy details.
  TANK-AXIAL (2026-11-01, `fuel_loads.py`, docs/MODEL.md "Tank-farm load path"): vessels fixed aft on CFRP skirts (+81 % at 1.5 g
  full) on a radial-truss deck, guided forward on sliding links (0.20 m vs 0.095 m contraction); every vessel only drains. The deck's
  outer trusses are tied to the bypass collar's forward hoop, laced to the mid hoop as a ring girder (owner pick): deck 161 t, tankage
  458 t within the 466 t budget. Left: the Q45 collar's load split (23.5 MN axial, 7.7-8.9 MN per girder at 1.5 g), hoop sizing,
  shell/skirt FEA, shield/water layering.

- [ ] **F02 — Warm/cold cooling: equipment and SP-52 packaging. ARCHITECTURE DECIDED 2026-10-31; AFTER D04 for service access.**
  Pass 7 (Claude under the owner's delegation, S&E 15 OWN-F02-LOOPS-2026-10-31, `heat_rejection.py`, docs/MODEL.md "Warm and cold loop
  architecture"): burn: the warm loop is heat-pumped into the hot loop (35 MW at burnout needs 210 MW of drive electric work, 6.8 % of
  the hot loop's other-loads allowance); coast: drain-back warm channels in the blades radiate at 440 K (51 MW capacity, the 15-30 MW
  normal band uses 29-58 % of the blades); cold loop on each ring's usable faces (0.15 MW in HIGH_POWER, +50 % over the 100 kW bound).
  Left: the heat pumps, exchangers and drain-back hardware and their SP-52 packaging; the blade channel design; the drive's electric tap
  (210 MW at burnout, with F03); Heat Debt buffer for 50-80 MW bursts; the hot coolant choice. The Q38 candidate panels are removed (owner,
  2026-11-01); the RAD-ZONE sections aft of the rings reject the 5 MW warm base load and the 1 MW low-temperature load in every mode, burns included (Graded Thermal Blade). Keep all three loops separate.

- [ ] **Open items carried from the ISSA and WSI initiatives (both closed with the WSI-1.1 release, owner 2026-12-04; record
      `lab/studies/wsi-architecture/`).** Each is a single engineering item, none reopens the architecture: WSI-P08/P10 GNC (node IMU x 89
      passes 4 of 5 states; 2x spin crossing at 10-20 % propellant left), C-01 transient, RAD-R, L1 900 K reject radiator, side and
      structure shielding, the hot-loop pressure boundary (Track R), the EPS-G1 generator after a district pick.

- [ ] **F03 — Integrate electrical, black-start and survival power. AFTER B02; F02 architecture set 2026-10-31 (drive tap rated 210 MW; EPS-A running work ~82 MW nominal).** Size/place owner-released A/B distribution,
  storage, survival reserve and drive-off generation; preserve category suballocations and failure domains. Proposed values and open points: `lab/studies/whole-ship-power` (#441).
  **Done when:** required operating/black-start/failure states consume sourced budgets and endurance, with matching geometry and
  presentation. Finite batteries alone cannot become a six-year energy source.

- [ ] **F04 — Resolve radiator expansion and material-dependent interfaces. OWNER; B01 operating point WORKING; AFTER thermal/material release.** Reuse
  `RAD004_FRONT_DATUM_COMPARISON.md` (CALC-R07, OD-039, SIM-028); compare wider seams/bellows, shadow/collision and actual net-area
  consequences only when the owner thermal case exists. Include truss temperature, material gradients and root/support interfaces.
  **Done when:** selected owner-released construction passes affected thermal-growth/geometry checks and its real area is retained
  in the shared data. No provisional datum/root move or radiator shrink to fit a visual/runtime budget.

- [ ] **F05 — Purpose–material design system: from candidates to evaluated selections.** The catalogue, applications and both Blender
  views exist (docs/MATERIALS.md, propulsion chain bound); PMDS 1.1 added evidence states, strict screening and the integration table.
  Left: read the primary sources (nothing is PRIMARY_VERIFIED: srd.nist.gov, specialmetals.com, arxiv.org and publisher hosts need to be
  allowed in the cloud environment, or the check runs on the workstation), first the W and Cu conductivity tables (Ho-Powell-Liley), the
  ITER MPH CuCrZr data, MMPDS Ti-6Al-4V and 2195 allowables and the W recrystallization threshold; resolve the two review items (bulkhead
  gold emissivity 0.05 vs 0.02-0.03; Ti-6Al-4V layer-2 foil at about 805 K over its 673 K screening limit) and the CFRP skirt's G-10-class
  conductivity integral; add hot emissivity and mean-CTE tables for the bulkhead foils; fill the OPEN properties a screen needs (CuCrZr expansion, 316L
  toughness and service limit, W yield and toughness, the 316LN 4 K allowables); bind the hot/warm/low coolant trunks once the loops have
  their own display materials (`APP-THM-HOT-LOOP`); extend applications to the hull, rings, forward shield and EYE; take the PREFERRED
  layers to the owner workbooks with OD-024/025/026 instead of choosing here. Research backlog (does not block using PMDS): primary-source
  verification; plasma-facing materials (OD-025); high-field superconductor Jc at the operating point (OD-024); radiation shielding;
  long-life high-temperature structures (Ti-6Al-4V foil vacuum limit and life at 805-870 K); radiator materials and coating aging;
  temperature- and radiation-dependent property tables; creep, fatigue and replacement intervals. **Done when:** each propulsion-chain layer has a screen
  verdict against Drive-sourced operating requirements and the owner has accepted or rejected it in the workbook.

- [ ] **F06 — Fuel & Propellant System after V1.1 (owner briefs 2026-11-18, 2026-11-19). V0, V1 and V1.1 BUILT (PROTOTYPE), owner-approved as the engineering prototype baseline 2026-11-19 (not validated propulsion physics); V2 Engineering Convergence next.**
  `docs/FUEL_SYSTEM.md` (sections 9 and 10), `fuel_system.py`, `components/fuel_feed.py`, Explore Ship Fuel drawer. V1.1 resolved the
  panel pitch, the ring tie and the panel/cradle overlap and modeled target fabrication, galleries, supports, intercepts, PMDs and the
  equipment detail. Open with the engine workstream: adopting or replacing the candidate target feeds and injection trains; the fuel rate
  (one gap: the engines' fusion power is 1/7.31 of the operating point); the jet share (NOMINAL 73.5 % charged is the current result, the
  80 % B01 share needs a conversion mechanism or 284 TW of fusion); the target recipe and fill/layering process (SPECULATIVE); the H2
  coupling (SPECULATIVE); the cradle split or guided-removal fixture behind the 0.20 m removal clearance. FPS side: clamp spacing against
  the pulse-rate vibration, fast-valve life at 5.7 kHz, hardware sizing for pumps, heaters and valves, PMD sizing, boil-off return, vent
  plume keep-outs, the refuelling approach and its tanker interface; D-D and water as later alternatives. Release readiness (section 11):
  canon decision on the drawn Vertex mass against the 250 t drive allowance (the V1.1 frame's +83 t alone would cost +191 t of
  propellant and fill He-3 to 98.4 %); the CONSERVATIVE frame case (1.66) and the thrust-ring node joints; the removal guidance
  fixture, spool joints and pin actuators; vessel ullage.
  V2 Engineering Convergence plan (owner review open; Claude Doc "Wayfarer V2 Engineering Convergence"): phase 1 browser room (byte
  table by drawer, lazy loading by drawer, instancing; GFX-7), phase 2 ledgers (drawn mass as justified/artifact/reducible, never scaled
  to fit; conserved fuel inventory with banded P/T), phase 3 power convergence on the 7.31x gap with the engine workstream, phase 4
  speculative items stay labelled. Open owner decisions: D1 accept the justified/artifact/reducible classes and remove artifacts from
  the drawing; D2 allow a short wait the first time a drawer opens (lazy loading); D3 which power levers to pursue once the engine
  workstream has ranked them; D4 keep the target supply and the H2 coupling SPECULATIVE in the viewer.

## G — Complete habitat, survival and service implementation

Owner scope: S&E 12A, 33–39, 41–42, existing room/recovery reviews. The 42 equipment groups and 32 survival groups overlap; map each
physical item once, reuse existing envelopes and do not fund components twice. No automatic factory or mining hardware release.

- [ ] **G02 — Integrate life support and refuge equipment. AFTER D06/F02/F03 and capacity releases.** Complete air/CO2/gas reserves,
  water recovery, food preservation/Garden support, waste isolation, medical access, alarm/comms/fire protection and independent
  refuge support. **Done when:** required capacity/endurance is owner-supported, equipment and utility access fit, pressure/fault
  isolation is represented and no protection credit is inferred from a visual envelope.
  G01 allocation (2026-10-31, `references/evidence/g01_allocation_2026-10-31.json`) splits this into: ECLSS unit masses/powers and 98 %
  water recovery; an O2/buffer-gas bottle farm beside the refuge (none placed; 41 72 h case O2 30.24 kg for 12); the refuge cartridge
  loop, water, dosimetry, comms and first-response kit; suppression media and backup breathing; 52 m³ packaged food stowage and cold
  chain (owner 2026-11-27: provisioning is per mission in dry-store containers; the 10 t line is about 7-10 months of crew consumables for 12, ISSA Phase II); medical diagnostics and sample storage; Seraph dock power (with F03);
  machinery mounts (S24); a black-box rack in the refuge/ops.

- [ ] **G03 — Integrate selected workshop and service district. AFTER D04/F02/F03 and equipment release.** Package approved
  machine shop, contained process cell, spares/stock, waste and SP-49 support within the existing non-additive budgets. Preserve
  contamination/pressure separation and SP-45's general-storeroom role; verify its aft-down entrance.
  **Done when:** selected equipment, stock, access and utilities fit and their source allocations close. S&E 42 fabrication/mining
  candidates remain studies until actually selected; no full industrial plant implied by the workshop proxy.
  G01 allocation (2026-10-31): the SP-46 sealed waste point exists; a waste bay with dryer and press stands at A 210°, its quarantine and exhaust are not placed;
  spares stock and machine bays, shield repair stock (S29, with I/F12) and SP-49 suit support (after D04) wait here.

- [ ] **G04 — Validate survival/failure coverage. AFTER G02/G03 and relevant F/H/I.** Reconcile S&E 38 requirements, 39 failure scenarios
  and 41 resource budgets with installed systems, including repair stocks, communications, safe attitude and drive-off endurance.
  **Done when:** every required in-scope capability has evidence and stated failure behavior; missing capability keeps WF-R1 blocked
  unless the user/owner explicitly revises scope. Geometric, functional and engineering evidence stay distinct.

## H — Finish forward defense and EYE service integration

Sources: Eye 45, S&E 50 AG-001..020, Tale 28; `references/FWD_V2_EYE_PLACEMENT_2026-10-13.md`.
The layout switch is already built. User 2026-10-29: the saved model carries r30 (2/3 of the shield radius) with hexagonal EYE shells;
the Drive owner rows (FD-B07) keep r4 / B_array 8 m and stay as they are (user 2026-10-29).

- [ ] **H02 — Carrier/station/raceway geometry. BUILT 2026-10-30 as PROTOTYPE, owner-accepted 2026-10-30.** Per facet of the r30
  layout (`eye_release_evidence.service_hardware`, `components/forward.py`): carrier guide out of the well-wall hatch, truss aft-face
  hand-off station, a parked raceway sled on two captured rails along the aft leg, the hull-side service station; the hand-off margins
  are positive at r30 (carrier 0.33 m, sled 1.50 m). A second crawler on the same DS-10 track stays the stranded-sled recovery (15!C191).
  **Open:** the in-well carrier and hatch, rail supports, mass, tow load, latches and the flight-time safe state (owner gates).
  The Bow Shield closure candidate (H05) would retire this path with the wells.

- [ ] **H03 — Review/publish the r24 variant and apply any geometry release. AFTER H02.** For a requested r24 showing, run its full
  geometry gate and runtime export as a labelled study. Change the default only after coupled Eye 02 + S&E 14 / mass / optics release.
  2026-10-17 (user): `runtime-export --eye-layout r24` publishes the r24 Godot package labelled STUDY for the hands-on review (TOML
  stays r4); restore canon with a plain `runtime-export`.
  **Done when:** the selected review variant has matching assets/evidence and the owner's layout disposition is recorded; study
  publication never silently changes canonical optical baseline, port radius or performance.

- [ ] **H04 — Complete sourced Crown/AVA cases. OWNER; AFTER C02 and relevant H03 release.** Add per-bay thermal/pulse-bank telemetry
  only with AG-009 fixture; detected-centimeter early/late, meter-class course-change-first and Eye/Crown jam cases only with AG-015
  scenario rows. Resolve FD-E13's unsupported timing/range references before displaying them.
  **Done when:** accepted scenarios replay source-bound states and failures; engaged beams only with an engaged case, no invented
  effectiveness/range. Review physical/explainer views and closed/shutter/jam behavior together.

- [ ] **H05 — Replace the Bow Shield EYE telescopes with the deployable turrets. CANDIDATE in production behind `[reconciled]` (#105); OWNER.**
  The production generators build the closed Bow Shield and the four stowed turrets (`eye_mount = "TURRET"`; `"WELL"` restores the
  wells and H02's path). **Open:** B2 (the EYE canon move in the owner workbooks), G1-G3 (turret optics, pointing, mass), the deployed
  poses and the turret table A9 (U3), the turret-head service path; record `lab/studies/production-integration` section 7.

## I — Finish maintenance drone function at the selected maturity

Sources: S&E 51–54, 56, Eye 46, Tale 29; `references/DRONE_001_2026-10-13.md`. Fleet, crawler demo and route overlay already exist;
all 54 engineering gates currently HOLD. No detailed robot art in the ship before the L2 layout is accepted (DGT-017): the body
candidates of all nine classes are separate accessory assets (docs/ACCESSORIES.md).

- [ ] **I04 — Review and integrate the accessory drone bodies. OWNER REVIEW; AFTER DGT-017.** Owner review of the GU-SIF interface
  proposal (DGT-012) and the class forms (owner 2026-10-24: continue as a separate accessory prototype, not integration or canon); then
  the ship session runs the placement and keep-out study for the taller exterior bodies (interface requests 1–4 in docs/ACCESSORIES.md;
  the owner review and handoff register was accessories/review/HANDOFF.md, now at commit 038ae90;
  no automatic proxy resizing), and the ship viewer uses the GLBs for the drones card and the crawler demo (the retired standalone accessory
  viewer played them). **Done when:** the bodies replace the proxies in the review views with every dock, keep-out and route check
  unchanged or re-run, and nothing implies a released capability.

- [ ] **I02 — Integrate drone stations, conduits and safe operating envelopes. OWNER thermal/alcove releases.** I01 answered 2026-10-17
  (15!A201, 54!A29 DGT-019, 98!A111): the five route choices are a per-job gap matrix (`drone_routes.dgt019`, 29 jobs, 0 pass; shown
  on the drones card); no rail, station or drone added; reach, force, mass, power, thermal and anchors stay HOLD. Resolve
  DS-01/09 stationary alcove beside SP-49 (CAD HOLD), DS-09 conduits outside the crew path, and DS-13 radiant-heat/baffle/cooldown/
  retrieval duty. Preserve HOME dock versus unpowered stops. **Done when:** selected placement and recovery routes fit, hot operation
  remains blocked unless released, and route/keepout inspection and the crawler replay agree.

- [ ] **I03 — Integrate payload, power, heat and mass forms. OWNER; AFTER I01/I02.** Supply measured envelopes, cycle times and track
  lengths for DGT-010/011; consume owner 51 H / DOP-12 mass and bus sizing. **Done when:** required job capacities and budget interfaces
  are source-bound, gate states reflect real evidence and the L3 demo/fault cases use the accepted configuration. Do not turn all 54
  gates green merely to complete the feature; required unreleased capability stays blocked.

## J — Complete runtime movement and navigation

- [ ] **J01 — Finish local physics coverage (PHYS-001). AFTER A03; D06 for changed access.** In bounded edits (trunk branch
  openings done 2026-10-16: seven rig openings cut into the SPINE trunk, closed 0.6 m stubs, `spine_branch_openings` check; Ring B room
  boxes done 2026-10-16: rig v41 `ring_rooms.rings.RING_B`, ring B beat and drop on the B1 boxes; vestibule drill done 2026-10-16: the handoff at the rig's real drum restraint pose, in
  the drum annulus; EVA rail contact and two-tether drift done 2026-10-16: rail rods, protocol keys T/Y/R, both tethers in the
  integrator step), consume the actor float pose from K02. Use shared geometry/frames; preserve DYN-023..027 handoff.
  **Done when:** each exposed interaction matches its geometry and source state, targeted runtime checks pass and hands-on review
  covers it. Transition timing and casualty/flight-EVA HOLDs remain until their own releases. `docs/PHYSICS.md` is the working guide.

- [ ] **J03 — Implement Space Navigator Stage 3. AFTER B03/B04; needs a runtime view again (retired 2026-10-29).** Replace only the
  schematic/unknown portions of `space_navigator.py` supported by released mission states. **Done when:** absolute ship/planet
  positions and accepted timed events reproduce owner data and LIVE versus future preview remains clear.

- [ ] **J04 — Interactive simulation systems (user brief 2026-10-17, S&E 57–59).** Plan and reuse matrix:
  `references/SIM_INTEGRATION_PLAN_2026-10-17.md`. Milestones A–C had Godot views (Space Navigator replay, thermal
  explorer, life-support simulator), retired 2026-10-29 with their scenes; the pure modules and data stay. Left: the owner's MECH approvals (58 all PROPOSAL, 59
  POL-015 selection pending), the out-of-date 55/47 SPACE statuses and the thermal owner conflicts in the plan to report; the drive
  waste heat, loop heat capacity and sunlight inputs for a real thermal clock (40!B11/B13/B15, OPEN); life support waits on the O₂ and water stores, O₂ recovery, Garden yield and ECLSS power (38 S02/S03/
  S05/S10, OPEN); D one fault chain from 39; F light time and detection uncertainty from the
  Eye workbook. Water, waste and food run as a PROTOTYPE model since #395 (SYS-004); its OPEN list is in `data/ring_provisions.toml` (water recovery of the ship's own membranes first), and the farm
  bays need cooling of their own before all their lamps can burn. No library is imported; the first import needs `references/THIRD_PARTY.md` (POL-010/011).
  **Done when:** each milestone has its owner rows, a playable view, checks against the owner values and its OPEN list.

- [ ] **UJ — Learning journey in the walk (Tale 30_UNIFIED_JOURNEY UJ-001..014; owner brief 2026-10-29). STATIONS BUILT 2026-10-30.**
  Eight UJ-013 stations in ring A (`learning_stations.py`, `learning.gd`): spin (UJ-003) and life support (UJ-004) in sector 3; the
  Eyes (UJ-006), Aegis (UJ-007) and mission preview (UJ-010) at the three ops screens, radiators (UJ-008) and drive (UJ-009) at the two
  engineering benches and the debrief (UJ-011) at the medical couch in sector 2, as internal teaching stops (S&E 15 Q48). The UJ-014
  coverage matrix is in `wf_learning.json`; 2026-10-30 a ninth station (drones, UJ-014) and a remote camera per station; the UJ-010 mission
  map and the UJ-011 physical egress (goal turns to the way out, `check.gd` asserts the return) are in the walk. **Open:** the
  instructor's appearance (K01).

- [ ] **J05 — Adaptive Control Induction (user brief 2026-10-17).** Plan, audit and library decision:
  `references/ACI_PLAN_2026-10-17.md`. ACI-01 to ACI-10 are built: the walk's keys are `WfInput` actions, with hold/toggle, stick
  dead zone and sensitivity, and text size. CTRL-001 (owner brief 2026-11-08, "Dynamic action mapping"): both experiences open a
  first-visit controls setup (Move forward first, no silent defaults), share the moves, and keep the keys per browser profile
  (schema 4, migration from 3); Controls button and menu in both (docs/MODEL.md "Player controls"). Left: prune the retired scenes'
  contexts and actions from `wf_input.gd`; the owner's hands-on first visit and return in a browser; first-run walkthroughs by a person
  with a real controller; a check of the labels on a real AZERTY or QWERTZ keyboard in Chrome, Firefox and Safari; asking newer
  optional actions (drone, EVA equipment) when first needed instead of their suggested keys; controller glyphs (optional,
  `godot_input_icons` MIT); the owner's controller/accessibility review (49 NAV-019 OPEN).
  **Done when:** the walkthroughs pass.

- [ ] **J06 — Station-to-ring excursion with continuous ring circulation (user brief 2026-10-26; EXC-001, CIRC-001, STN-001).**
  Built and checked: the circulation (`ring_circulation.py`, `[ring_circulation]`, both rings' corridors, doors and fit-out; baseline
  `p4_s9_circulation`), the station boarding area (`station.py`, `[station]`) and the playable excursion (`excursion.tscn`, the Godot main
  scene and the web launcher's Start: the main interactive experience; touch controls; runtime check `excursion`: both rings round
  trip, 72/72 bins; web check "touch walk" on an emulated phone). Kept as a PROTOTYPE decision 2026-10-31 (CIRC-D1,
  `references/evidence/circ001_tradeoff_2026-10-31.md`). Left: the owner's canonization or rejection of CIRC-001 against 12!A13, the
  400–460 m³ gross envelope and the 330 t rotating allowance (CIRC-C1..C8 in `ring_circulation.conflicts`); the frame load path round the tunnels
  (CIRC-C7: portal collars built 2026-10-31 on a hand check, 116 of 200 MPa; FEA OPEN); the station's owner workbook and the boarding straps versus ship hatch-rim handholds (STN-001 PROTOTYPE); the station context's OPEN items (STN-002, owner-approved form 2026-11-02: docking, capture and boom bending loads, the boom's sliding seals, gimbal stiffness, the standard's utility connectors and bonding; the boom interior is display-only, not walkable; the station is drawn from the rig, not from the WF_STATION asset, in the walk); a
  hands-on walk of both rings by a person (keyboard and controller, desktop and web, and on a real phone); the corridors' cultural pass (31_ARCHITECTURE)
  after the whitebox review. **Done when:** the owner accepts or replaces the circulation, the conflicts are canonized or removed and a
  person completes both excursions in the desktop and web builds.

- [ ] **J07 — Guided tours and the 3-D map in both experiences (owner brief 2026-12-22; plan Doc "Wayfarer experiences: EVA flight,
  habitat walk and 3D map").** Built: the Habitat Tour and the ship map in the walk (`#interior-tour`, docs/LOCOMOTION.md). The flight round the
  whole ship with the MMU-class backpack, pointer and the same map (`#exterior-tour`, docs/EVA_OPERATIONS.md). Left: the owner's hands-on
  tours on desktop and phone (both are the default starts since 2026-12-23, owner), the EVA's place and sun angle (22!A21 OPEN), presence (the helmet; the sound of #245 heard on a real phone), the frame time of the astronaut's shadow on real hardware; the hardened frame
  that crosses about 1 m above the EVA hatch (geometry unchanged, the runtime starts 3.25 m forward of it); the drawn EVA handrail, whose
  hold positions are still absolute. One map and one set of keys serve walk, spacewalk and helm, and a place picked on it leads across them
  (docs/LOCOMOTION.md "The map"); out and back in
  are one piece of movement through suit room and airlock; left there: one scene instead of a change behind the shut hatch. **Done when:** a person completes both tours on
  desktop and phone and the owner accepts them.

- [ ] **DS — Deadship integration (owner briefs 2026-11-12 to 2026-11-15). PHASES 2 AND 3 TECHNICALLY COMPLETE AND OWNER-ACCEPTED (2026-11-16, squashed onto main); PHASE 4 PARKED.** Report
  `lab/studies/deadship/REPORT.md` (squashed from branch `claude/project-thread-dfyyv7`, last commit 58631f9): Deadship as a station-run training simulation
  aboard Wayfarer on reusable conserving ship-systems models (SYS-001 v2, SYS-002 v2, docs/MODEL.md). Built: Phase 0 (`#interior-systems`),
  Phase 1, the unscored DS-1 "Scrubber" tutorial (`#interior-deadship`), finalized for phones, Phase 2A, ring A's air by compartment
  with the walk's doors as connections (`#interior-airflow`), and SYS-002 v2 (NH₃ beside CO₂: a finite source, a TCC in the sector 3
  bay, exposures against the Rev D SMACs). The first Phase 2B gate failed on CO₂ alone (report §27); the second, on SYS-002 v2 with a
  urine pretreatment failure in hygiene A, passed for the base scenario (report §30: containment is forced, then a real choice between
  keeping the crew's air clean and clearing the habitation sector sooner), not for the source's extremes. Phase 2B "Shared Air" is built and finalized (`#interior-shared-air`, report §34–§36, handoffs §35 and §38; separation now viable with a scheduled reconnection). **Open:** the owner's review
  of Phases 1 and 2A (checklist §22.4), SYS-002 v2 and the source's PROTOTYPE values; the owner's playtest of 2B (guide §36.10) and release (§36.11); the finite TCC bed failed its gate as a gameplay generator (§39); SYS-003 ring services (heat, humidity, CO₂, cooling, buses, battery, survival packs, parts; §40) carries DS-2C "Borrowed Air" (`#interior-borrowed-air`, §41) and DS-3 "Dark Bus" (`#interior-dark-bus`, §42), each with three non-dominated viable strategies; the owner's playtest (guide in the report's handoff) and review of their PROTOTYPE values (the electrical architecture, the 8 kWh packs, the 40 kW converters, the restart reserve taken as the pulse bank's full 200 kWh) are open; the closeout (report §49–§58) added the model-validity policy and the PROTOTYPE power sensitivity (Dark Bus viable only in a narrow band of converter rating, ship load, battery and window; §51) and records the ring cabins' passive exchange and heaters as OPEN (§52); **Phase 4 (competitive Deadship, Hullrun) is PARKED**: no further game development until the spacecraft design and model are complete, the routes and interfaces are stable and the owner reauthorizes it; Phase 5 stays planned, not authorized;
  ring ventilation stays PROTOTYPE (DS-O7), the crew-tube hatches outside the model (DS-O8). **Done when:** the owner accepts or
  declines the phases and SYS-002 v2 and squashes or declines them.

## K — Finish the two characters, EVA training and production art

- [ ] **LOCO — Character locomotion in both experiences (owner brief 2026-11-08; docs/LOCOMOTION.md).** Built and checked: Explore
  Interior starts the newcomer on ring A's deck (walk, run, jump, land, third-person camera; `--check-locomotion`), Explore Exterior
  starts the Y155 suit on a PROTOTYPE magnetic walkway (per-boot attach, bounded pull and friction, gait, release, push-off; 10 EVA
  checks), the characters ride in the browser package (`workflow.py play-characters`). Open: the owner's hands-on review and a decision on
  the magnetic boots and walkway (PROTOTYPE, no owner row; FLIGHT_EVA HOLD); the locomotion speeds, jump and camera values; foot IK on
  the deck and per-boot foot placement; the LOCO-003 movement feel (new walk and run, speed-blended gait, lean, run on touch, doors,
  ladder, 2026-11-12) to be played and judged; a hands-on run of both experiences by touch on a real phone (MOB-002 touch controls for Explore Exterior exist) and in Firefox and Safari.
  **Done when:** the owner has played both and accepted or changed the values and the boots.

- [ ] **K01 — Set the pair's approved appearance. OWNER REVIEW; AFTER C01.** Consume Tale WTF-16, Art Style and Fashion for the
  instructor and newcomer: identity/POV policy, silhouette, face/hair/skin, garments and kit. Reuse MPFB and existing fitted bodies.
  **Done when:** selected greybox/look is reviewed at ship and human scale; no prototype instructor body is silently treated as casting.

- [ ] **K02 — Finish required motion and garment/kit geometry (CHAR-001). AFTER K01 and D05 for hatch-step fit.** Add real garments,
  kit volumes, textures and required float/traversal actions; preserve corrective shapes. UAL/UAL2 Standard retarget of 3–5 actions
  waits for the manual licensed download/pinning; use current actions until available, with any substitute accepted explicitly.
  **Done when:** both characters fit every intended stop/action and gravity mode, required assets/licenses are pinned and Blender/
  Godot rig checks agree. Stepped material-zone outfits alone do not close garment production. See `docs/CHARACTERS.md`.

- [ ] **K03 — Complete the selected suit and EVA training pass. AFTER K02/D04 and affected owner gate inputs.** Both wearers use the
  EVA system suit (docs/WAYFARER_EVA_SYSTEM.md; the two-module PLSS and the compact ASSET-10 study are superseded). Life-support capacity
  stays OPEN (EVA-051), owner Art/Fashion markings, refresh the eva references (`workflow.py eva`: the torso envelope and access classes
  change with the rear-entry module), then re-gate the two actors and seven-station training/abort experience.
  **Done when:** suited envelopes, airlock, tether/anchor behavior and training review pass; actual H-05..H-11/O-01..O-06 releases
  are required for any operational claim. Missing flight gates remain visible and locked; no training PASS becomes FLIGHT_EVA GO.
  Sources: `docs/EVA.md`, S&E 43–45, Technology 53, Tale 26.

- [ ] **EVA-SYS — EVA system: suit and companion drone (PROTOTYPE).** Built, checked, exported and documented in
  docs/WAYFARER_EVA_SYSTEM.md. Open: post the drafted owner question (adopt the drone as Y155 crew equipment, the N₂ working case and the
  PROVISIONAL life-support targets); the PROVISIONAL analyses (life-support budget, structure) need owner rows, FE and test before any
  canon; the plume model is an order-of-magnitude estimate (no reflection, plume interaction or contamination transport); a hot 350 W
  EVA ends on feedwater at 6.1 h; the docked-arm assistance stays a study; Brow Games rules (reserve floor, gates).
  The suit's slimness rests on assumptions with no register entry yet (docs "What is assumed to be smaller than today"); the debris and
  thermal protection of the 34 mm layer stack and the joint torques are not calculated. The airlock and SP-11 study reports
  (`references/p1_eva_airlock.json`, `p1_eva_sp11.json`, `p1_eva_sp11_vehicle.json`) still describe the fitting at x 134.1 m; rerun on
  the current ship (100.9 m) the chamber shell and outer neck cut keel arches, collar seams and the forward handrail, so they need a
  ship-side decision before they are refreshed.
  **Done when:** the owner adopts or changes the numbers and the review items have owner-accepted analyses.

- [ ] **EVA-OPS — EVA Operations (PROTOTYPE, docs/EVA_OPERATIONS.md).** Built and checked headless (84 checks incl. a scripted First
  Flight and the magnetic boots). Open: owner review of the playable scene and of the RC-1 dock-channel cartridge and station rack (PROTOTYPE accessories);
  hand-over-hand rail translation without thrust; Brow Games rules on the same bodies; the ship's nitrogen stock that the refill drone's
  bottles come from (no owner row), and the drone's flight bottle and bottle masses (PROTOTYPE); the transport drone's size, masses and
  nitrogen (PROTOTYPE) and a repair task for its empty bed.
  **Done when:** the owner has flown it and accepted or changed the accessories, and the web build's EVA check passes.

- [ ] **K04 — Finish accepted exterior and interior art (FUT-003). AFTER C01/K01; D06/G for affected rooms; F/H/I for affected hardware.**
  Work one bounded zone at a time: stable assembly construction, cultural architecture, lighting/materials, functional wear and
  approved furnishings. Preserve engineering envelopes and human routes; retain ART separation and deliberate backups.
  **Done when:** each in-scope zone passes whole-ship/assembly/human-scale visual review with selected construction integrated, and
  owner art review accepts the result. Final tank/shield finish waits on their physical decisions.

- [ ] **K05 — Finish review shots and scenario presentation. AFTER K02–K04 and applicable B03/J03/H04.** Produce the accepted interior,
  First Ignition, survival-damage and route views using the shared assets/state data. Physical light and explanatory fill stay labelled;
  unsupported attitude, thermal clock or mission positions are never invented for a shot.
  **Done when:** the agreed review scenes are reproducible, readable and owner-reviewed in Blender and the relevant runtime views.
  This step produces a project review set, not an entire series.

## R — Whole-project verification and proper final review

- [ ] **R01 — Freeze and verify the review candidate. AFTER all required A–K steps.** Select one source/parameter/code snapshot;
  perform whole-ship inspection and full pipeline for the final geometry candidate, review the fingerprint and accept only intended
  changes, then export/check the matching runtime. Reuse an unchanged valid full receipt; do not rerun checks without cause.
  **Done when:** source capture, saved blends, rig, GLBs, runtime identity, character assets and documentation agree; required route,
  physics, failure and import checks pass. No unexplained geometry delta, stale package or missing required implementation.

- [ ] **R02 — Assemble and conduct the integrated review. AFTER R01.** Use existing preview/capture tools; no new review framework.
  Review in this order: whole-ship COAST/HIGH_POWER silhouette → assemblies/service access → occupied human-scale spaces → boarding,
  microgravity, both accepted ring routes and return → navigators/mission states → defense/drone faults → EVA training → art/characters.
  Include a playable replay plus manual interaction, source/status/readback summary, selected physical/fill stills and an explicit
  register of residual engineering limits with owner, consequence and HOLD behavior. Record hardware/resolution and measure only
  suspected performance problems; file triangle counts are not frame-time evidence.
  **Done when:** user and relevant owners have a concrete versioned review package and their findings are recorded as blocking or
  nonblocking with rationale. A test log cannot substitute for visual or hands-on review.

- [ ] **R03 — Resolve review findings and accept WF-R1. AFTER R02.** Fix blockers in bounded slices, rerun only affected checks plus
  the required final geometry/export gates if the candidate changes, and return changed views/interactions for review.
  **Done when:** user/owner explicitly accepts the final snapshot, all required scope is implemented and no blocking finding remains.
  Unresolved required science/architecture cannot be waived locally. An agreed scope reduction must be recorded as such, not “done.”
  Update MODEL and the dated review evidence; prepare authorized status/queue cleanup. Commit only on request, then propose pruning
  per AGENTS.md; do not delete evidence or ART backups automatically.

## Parked / optional work — not implicit WF-R1 prerequisites

- [ ] **P01 — FUT-006 PlayCanvas / Densho Expo. PARKED, separate scope decision.** If selected, resolve hosting, IP/public-source
  exposure, embed/CSP permissions and browser performance/accessibility before a prototype. Reuse the GLB pipeline and stable IDs;
  keep Godot. Acceptance would include publication, desktop/mobile interaction, iframe/new-tab fallback, credits and update procedure.
- [ ] **P05 — Website follow-ups (WEB-002). Optional, outside WF-R1.** The site, play build, checks, deploy and verify exist (rollback = revert on main) (docs/wayfarer-web-experience-plan.md); the first deploy (`b1db258`) passed the live verify job. Owner's order:
  - Explore Exterior follow-ups (the two homepage experiences, 2026-11-07): an in-game "back to the hatch" assist and a clearer end-of-session card; the canonical suit and drone
    GLBs in the web package (proxies today); Interior: a free-roam mode switch that hides the guided goal once a ring is done.
  - Real-hardware frame rates and Firefox/Safari coverage: tracked in section W (GFX-1D, GFX-8).
  - Ship session (WF-5, #89; lab/studies/mobile-runtime REPORT section 10): the walk's ring phase follows the session clock since
    WF-6 (#90); EVA's rings are still static; the walk restarts at the ring A landing after a switch (the worker's steps persist; since WF-7, #91,
    a visitor back in from the inspection starts at the trunk's EVA airlock); the airlock passage (#243) is drawn by the
    runtime only, its fitting and SP-11 lock stay a solid PROTOTYPE rod in the vehicle; the 2 s place lookup scans every
    part (6-7 ms SW), to be indexed if a real phone shows the hitch; real-phone switch times and long-session memory are PENDING (HW).
  - Out of a turning ring (#382, #397): the handrails and the still hoop are runtime-only PROTOTYPE gear, because no still structure leads from the hub to the
    airlock, so the ship needs an owner decision before any of it is built; the suit's grip on a turning spoke and the 125 N step are not
    tested by anybody; played on emulated phones only (HW PENDING, #144).
  - Flight and helm (WF-9, #93; lab/studies/flight-state REPORT section 9): the crew perspectives do not feel thrust (the walk and
    EVA keep their gravity while the drive burns; EVA is held instead); E-guidance thrusts until arrival, so guided flights hold EVA
    to the Mars orbit; away from the helm the flight runs at 1x; the #88 scenario stays only as the reference of check `flight`; the epoch, parking orbit, transfer and guidance law are CANDIDATE/PROTOTYPE;
    the voyage (#202) leaves out the pull of moons other than the Moon, oblateness, plume heating and any released Yard orbit; the windows of
    the walk's lookout and helm rooms do not show the voyage (the four places of #250 are pictures at the helm), and light delay is told, not drawn; real-phone sustained frame rate and heat at the helm are PENDING (HW).
  - Navigator glyphs ▶ ◆ ○ render as boxes on Web: ship a font with them or use drawn markers (Godot presentation only).
  - Build time: the site walk (5-8 min under software WebGL) is the longest step.
  - Touch (MOB-001, branch `claude/mobile-touch-controls`, docs/wayfarer-mobile-controls-plan.md): test on a real Android phone
    and an iPhone (plan §9 procedure), agree the reference phone and its 30 fps budget, then tune RENDER_DENSITY and the
    adaptive band from those measurements. Before promotion: Android Chrome and iOS Safari (iPhone; iPad if available) each
    complete the journey by touch, with real-GPU frame rate, input latency and thermal behaviour recorded in plan §11.
  - CI cost: split the browser check into independent jobs (desktop walk and equivalence; mobile touch journey) so each
    runs, fails and reruns alone and they no longer share one runner's four cores. Run 39926690587 spent 31 of its 35 minutes
    in the single browser-check step.
  - Hologram and hybrid appearance (WEB-003/004, branch `claude/affectionate-goodall-orfxcx`, web/README.md): owner review of the
    Subsystems, Engine holo and Hybrid looks, ghost strength default (6 %) and two-layer hologram cap, on real hardware (desktop GPU
    and phone frame times; all numbers so far are SwiftShader).
    Radiator blades cannot be isolated one by one: their cells carry no lineage below Assembly_THERMAL in the export (the viewer's
    Group scope reads the manifest lineage); a blade-level lineage in export/godot.py would add it. Later (P3): exploded views,
    section planes and cutaways.
  - Build sequence (`engineering/build/`, lab/studies/assembly-sequence): owner review of the ten-stage order (revised for the WSI
    hardening 2026-12-03, habitat before the propellant vessels); a `web` run to check per-part coverage of the Arch_ selectors; then grow
    it with the design (split steps as parts gain detail, the assembly yard once it is designed).
    WF-8 (#92) added the step origins and the followed part from Luna Harbor to service; open there: the origin split is INFERRED
    (no owner row says which modules are imported), canon gives the yard and the freight chain no geometry or positions (ISM-30
    numerics OPEN; the page's visit to Luna Yard, #180, is staged) and its frame rate is not measured on a real phone; a later step could show the transfer to the ISM-31 proving ground once canon places it.
    The ship session lasts for one browser tab, so a new tab keeps the trainee's part of the route but not the place aboard (#203); real phones are #144.
    The first shift's length (about 25 minutes, #251) is an estimate from 6 to 7 minutes of lunar film and 10 minutes of action aboard; no visitor has been timed.
    The short assignments (#252) have been played by checks and in emulation only; no visitor has tried them and no phone (#144). The air unit's one links no Science page, because none covers a ring's air yet.
    The five distance and speed exercises (#253) have likewise been played by checks and in emulation only. `references/p1_power_loads.json` still says 3.37 MW for the low-voltage coast; `power_loads.ledger` gives the 3.99 MW they use.
  - Visual identity (WEB-005, docs/WEB_IDENTITY.md): owner answer on a radiation-shielding function of its own (the site files WL-008 and P05 under
    SHIELD). Real-GPU check that the fixed scene layer costs nothing while scrolling.
- [ ] **P03 — Optional compliant-tether stress study. PARKED, owner-led.** Do only when OD-038/required interaction needs it; do not
  confuse a timestep-dependent impulse diagnostic with rated human loads. Required operational tether releases remain in D/K.
- [ ] **P04 — Full-gate policy relaxation. PARKED, optional process change.** Retain the existing full pre-commit geometry gate. Consider
  relaxation only after scoped-versus-full evidence over several real changes demonstrates no misses. No special benchmark project.

- [ ] **P06 — Vertex Propulsion Cluster (2026-11-14). SPECULATIVE working representation, owner review.** The ship shows four
  Compact Vertex Engines (docs/MODEL.md "Vertex propulsion cluster"); the Fiji canon is unchanged. Engine 1.2 sized the members for
  the NOMINAL coil forces (Structure in MODEL.md). Engine 1.3 (Magnetic design in MODEL.md) found no current set or coil geometry that
  closes the field's functions (Outcome B). Open: the forward loss cone onto the shield (WL-002, BT-003); the reversed closure-coil loads of a
  mirror field (struts and reaction ring 3–4× their 1.2 sizes); detachment (DETACHMENT_OPEN). Engine 1.4 (Coupled plasma in MODEL.md) ran the bounded D-21 study: Outcome D, no
  architecture shown to work. Engine 1.5 (Radiation and thermal in MODEL.md): Outcome C, THERMAL_CLOSURE_FAILED; the real hardware covers
  62 % of the sky, not 87 %, but photons are 12.5–85 % of the yield and the radiators would need 854× their capacity even at the most
  favourable bounds; the requirement is a photon share of at most 0.59 % (SR-1, 21–144× below the source; registered as the NON_CANON
  research requirement BT-008, SR-2..4 kept as its engineering alternatives). EXT-01 (`lab/studies/external-pulse/`) found no external
  pulse architecture that closes on established physics; owner decision on the next propulsion milestone (EXT-01 REPORT). Deferred by the
  owner (2026-11-15): Geant4 or OpenMC transport and xraylib attenuation tables. Next, each needing the owner's go: a 2D hybrid-PIC run (about 11 core-hours) and a 3D one (about 12,500
  core-hours, 1 TB); Engine 1.6 (Fiji-assisted in MODEL.md): NEGATIVE, Fiji, nanomaterials, polarization and channeling do not close the heat
  (best 43×); owner decisions on the canon reconciliation REC-1..5 (four engines vs the LOCKED single core; the 150 T calibration) and on
  the REBCO neutron-fluence finding (OD-024); Engine 1.6A (Fiji material limits in MODEL.md): BOUNDED, geometry dominated (an open shell gives
  76× the liner) but only with an orientation Fiji's one property does not hold and only out of sight of the burn's light, so nothing closes;
  owner decisions on the speculative magnitude (FM-3/FM-4), on allowing coercivity at 1000 K, and on applying the prepared REC-1/REC-4 rows;
  REBCO neutron damage OPEN; Engine 1.6B (fusion radiation source in MODEL.md): C, source and interface blocked (best photon share 10 %, neutrons
  alone hundreds of times the drive share at mission power, leakage 4-6 orders above its allowance); owner decision on the next milestone
  (radiation-hydrodynamic transport of the dense target, or a mission-level review of the power level); Engine 1.7 (dynamic lattice mechanism
  in MODEL.md): C, moving machinery helps locally only (best ratio 6,720× → 6,619×); owner decisions on the recommended Bloom hybrid as a
  research visual concept, on SP-17A/B/C/D, on the driver-recirculation channel the audit found, and on a Phase F prototype; Engine 1.8 (adaptive engine architecture in MODEL.md): recommended A+ (L4 carriage on straightened rails, seat alignment, leadless dynamos, shared flywheel, trim coils, cold-only service petals, engineering view modes); owner decided 2026-11-16 (A+ preferred, SP-18A parked, flywheel optional with its mass still counted); Phase F review in lab/studies/vertex-closure/vertex-1-8 (REVIEW_VTX18.blend and the browser review, +10 % frame time SW, +232 draw calls, +90 kB) awaits owner review; its budget ledger finds the drawn cluster (6.3 kt) 25x the 250 t drive allotment, only 64 t of carried hardware fitting the departure envelope at fixed delta-v, and absorbed heat 10^3-10^4x the drive share; Vertex 2.0 study (lab/variants/halo-vertex, owner brief 2026-11-16 13:07Z): unified ledger; no established architecture closes; E Halo Vertex (one principle, Vertex Burn Channeling) closes at 4,564 t only with a 0.6 yr longer trip; owner decided Q1-Q4 2026-11-16 15:00Z; the 2.2/2.3 rerun (ledger2.py, traced ring nozzle, VBC chain ignition, four-ring frame) finds the 2.0 closure does not survive: best 13.8 kt departure, 5.2 kt He-3 at +0.6 yr; 2.5 mass levers (levers.py): all levers together reach 6.9 kt, not 4.6 kt; owner accepted a ~7 kt research envelope (2026-11-16 18:35Z); 2.4 Halo Vertex 3D variant (REVIEW_VTX24.blend, make_review_vtx24.py) rejected as baseline by the owner 2026-11-17 and archived PARKED; Vertex 2.6 (lab/studies/vertex-closure/vertex-2-6, owner brief 2026-11-17 06:54Z): High-Velocity Protection Envelope and T02 dust gates added; compact candidates A/B/C/D on one ledger; none closes; C Protected Adaptive (200 m spines, stern annulus) reaches 6,271 t only with VBC + SR-26A (isotropic loss 0.39 % of fusion power) + SR-26F (forward stream 2.4e-4) and fails canon 4.6 kt, propellant, He-3 (1,988 t) and HIGH dust; owner decisions on C, HIGH dust and the next lever (He-3 or ve) decided by the owner 2026-11-17 08:03Z; Vertex 2.7 (lab/studies/vertex-closure/vertex-2-7, rerun on the corrected braking path): ve practical ceiling 0.074 c (velocity-spread correction, 5,889 t), 0.084 c with every lever; He-3 1.3-2.2 kt at any ve; VBC/SR-26A/SR-26F stay three assumptions (9.5 % photon floor); spine floor set by dust (~76 m NOMINAL, ~177 m JUSTIFIED envelope; 200 m survives JUSTIFIED at 216 t); 4.6 kt departure met only with every lever (4,523 t) while He-3, the speculative count and HIGH dust still fail; owner decided D1-D4 2026-11-17 10:13Z (JUSTIFIED design case, 200 m spine, He-3 as logistics, nozzle study); Vertex 2.8 (lab/studies/vertex-closure/vertex-2-8): two-regime traced nozzle (collective cavity calibrated to hybrid PIC, single-ion Boris tracing); the 2.7 cosine 0.883 is single-ion only (credited 0.47 at the ledger pulse energy, superseded); best credited plugged near-burn nozzle B2d 0.906 closes at 5,700 t only with SR-26F restated as <= 1 % of each pulse leaving the collective regime (mirror alone needs 681 T); SR-26A x0.03 now fails coil heat; no credible 4.6 kt closure (stated cosine 0.97 + f_tail 0.001: 4,781 t); all-pessimistic bands do not close; He-3 1.9 kt; owner decided Q1-Q5 2026-11-17 13:26Z (min-cosine screen provisional, SR-26F restated as an open requirement, B2d a conditional research reference at ~6,154 t with a 5 % delta-v reserve, He-3 supply as a PROPOSED Economy/Technology item, hybrid study next); Vertex 2.9 (lab/studies/vertex-closure/vertex-2-9): reduced 2D axisymmetric hybrid (kinetic ions, massless electrons, poloidal field only, free-space boundary) passes the field and single-particle benchmarks but is NOT validated: B2d energy closure 5-37 %, the cosine moves 0.71-0.94 with the dense-plasma cutoff (more than any physical input), the single-coil published case is reproduced only to ~20 % with the wrong peak angle; in every run but one the forward stream on the ship is 0.07-0.9 % of the pulse (3-30x what SR-26F needs) and the ledger finds no heat-passing closure (25 of 26 runs, a forward beam dump does not rescue it); analytic flute screen: 4-9 e-folds, so a 2D result cannot stand for the 3D pulse; B2d not shown to stay within 7 kt; owner decided O1-O3 2026-11-18 07:23Z (alternative forward-stream research, min-cosine screen kept, He-3 item approved for author review); Vertex 2.10 (lab/studies/vertex-closure/vertex-2-10): closed magnetic plugs only halve the forward stream (loss cone ~1/4R_m), a hot collector helps only at <= 3 % single-ion share, propellant coupling fails (4 kg gas per pulse); the Stern Mirror electrostatic reflector (SR-210B engineering extrapolation) closes at 6.4 kt with 10 % of each pulse single-ion (7.0 kt at 30 %), relaxing SR-26F about tenfold, but no candidate significantly improves the integrated mass (5.9-7.0 kt, none at 4.6 kt); owner decided P1-P3 2026-11-18 15:51Z (A1 + Stern Mirror as a parallel comparison candidate, staged validation, He-3 storage item posted to the request Doc as 2026-11-18T16:55+01:00); Vertex 2.11 (lab/studies/vertex-closure/vertex-2-11): benchmarked 1D electrostatic PIC, large-area hold-off screen, 3D field and four-engine trajectory check and ledger: the Stern Mirror fails its gate (the 2.10 stack exceeds large-area MeV-accelerator hold-off data x31; compliant stacks are 60-126 m deep plus a rear column, beyond the 200 m spine, and their space charge raises wire fields 4-13x; 92.5 % reflection with 13.6 % heat at the 2.10 design, two thirds from secondary electrons; unthermalized products reflect 21 % at 10 MV; the 2.10 facets send the beam through the spine and the cluster's coils turn 99 % of it back, inverted -10 deg facets pass 89 %; no hold-off-consistent closure below 8.1 kt, none at 4.6 kt), kept as a research result, no external hybrid package; owner R1-R3 (accept the gate, broader fuel-cycle and architecture comparison next, keep A1) pending; A1 pole steering and A2 aft or
  anisotropic sourcing in that model; the 0.1–5 GW eddy heat in the 20 K cryostat walls; REBCO critical current at the conductor field (OD-024); the
  CONSERVATIVE and EXTREME coil currents, which no member of this envelope survives; the cold-mass supports behind the loop seats and their
  heat leak; the lithium circuit at 1,800 K (no rated alloy) and its capacity; the bore shutter (tungsten chopper strength OPEN); pulse
  fatigue at 5.7 kHz; the collar's local design; the +1.3 kt engine and frame mass against the ship's mass budget (owner); 1.7 %
  radiator line of sight to the burn points; the design-point heat flux (29× research, VTX-S3) and pulse rate (VTX-S1/S2); whether
  canon adopts a Vertex drive (owner, Drive, not authorized here); six-engine layouts (`propulsion_cluster.engine_count` stays 4).
- [ ] **P07 — Selective Fusion Engineering (SFE, owner brief 2026-11-22). RESEARCH, lab only; Vertex stays the baseline.** The
  accelerator-driven engine is a grounded negative result (lab/studies/accelerator-fusion, PARKED). lab/studies/selective-fusion holds the
  energy-channel model behind the public Fusion engine explainer (engineering/fusion/): prevention alone (D-lean fuel, hot-ion mode,
  polarisation) cannot meet B01; the reference burn heats the ship 5,386x the drive's hot radiators, every lever with 5 % X-ray exposure
  ~348x, and neutrons alone ~37x. Open: owner S1-S4 (NOTES.md); SFE-1 Fokker-Planck hybrid with polarisation and synchrotron, then a
  burn-geometry X-ray avoidance study; the D-D suppression of polarised fuel is unmeasured (PolFusion) and stays SPECULATIVE.
- [ ] **P08 — Vertex Drive and Fusion Engineering: PARKED for a future phase (milestone accepted by the owner 2026-11-25 14:37Z; RESEARCH, not canon).**
  Do not start another Vertex iteration without a new owner brief. Handoff: lab/studies/vertex-compact-engine/NOTES.md "Phase close"; register
  lab/studies/vertex-compact-engine/PROBLEMS.md (ENG-001..080, all OPEN items kept); visual reference: the research geometry.
  Simulations · Fusion Engineering (`engineering/fusion-ignition/`, lab/studies/fusion-ignition with chapters.py, tools/story_ignite.py,
  web/engineering/fusion-ignition.js); the engine research behind it is lab/studies/vertex-compact-engine (MPN, RON, AMPN, HIMS, compact
  C1-C4, thermal, source, extraction, optimize). Owner decisions 2026-11-24: B edge-on blades, thin blanket optional, full blanket archived,
  source first; burn about 4 m aft with stronger closure coils approved as research geometry (page switch Original / Research), and on
  2026-11-25 as the primary experimental direction and working model (page default; geometry only, not the performance figures).
  Still open, nothing closes: coupled C1 0.41 MN at 2,200x; research geometry 0.94 MN at 1,155x (pickup re-traced); with 80 % early
  extraction 0.36 MN at 228x (the levers compete, ENG-072); against 21.8 MN, 19,201 km/s and 1x. Capture at the moved burn needs 286 GJ per
  engine and 30 T at the windings (ENG-067), 16 GN axial (ENG-068), a 19 min dump (ENG-069). Next: coupled plasma expansion in the research
  geometry, re-run the thermal study for the moved burn (ENG-070), hydrogen coupling model, blade and root dynamics (ENG-058), edge-strip
  life (ENG-057), R1 engine sized for the V4 ship, R4 `operating_point.species`; render on demand while paused; portrait-phone framing.
  Pulse study (vertex-pulse, 2026-11-25): pulse size moves the rate, not the heat (8,448x at mission power at every size); no size fits
  the face spike and the injector together (ENG-074); reconcile the burn-ledger and operating charged shares (ENG-075); re-trace steering
  with the optimised ring currents (83 GJ, 25 T; ENG-076); quench modules (ENG-077); jet must carry 80 % of the fusion power, carries
  5.1 % (ENG-078); armour covers for 1 header and 29 line runs (ENG-079); driver fixed by the gain (ENG-080).

## Owner routing and question continuity

Canonical route: IGNITION TOC → owner workbook → S&E `15_MODEL_INTERFACES`. Request Doc is the temporary queue; Model Status
Implementation/Readback are correspondence. Owner question IDs use ISO local timestamps; legacy Q39 stays as named. S&E A86's Q37
is the entrance workflow, not the retired local radiator-planform question.

Known queue items (2026-10-24, Phase 4 production):
- `2026-10-24T10:55+02:00 — P4`: the remainder of the Phase 4 packet, candidate acceptance (`ra2_equip` now; M8.2 and the
  `rad_frame` revision when presented). The S1 art gate is answered, canonicalized (Art Style Spacecraft row 19) and deleted.

Before that (2026-10-19), none. Q39 closed 2026-10-19 (12A!H5/H22 and 40!A18 repaired and read back on the owner's approval,
15!A223; references/Q39_PROVENANCE.md); 14:31 (D02) and 14:32 (C01) consumed and deleted (references/OWNER_RESOLUTION_2026-10-19.md).
The H02 crawler count is decided locally (same-track second crawler, payload-gated; 15!C191).
HR-001 is a new canonical study handoff, not an assumed numeric release. Maintain POST → RESOLVE → CANONICALIZE → CONSUME/APPLY →
VERIFY → DELETE; remove only consumed portions and keep unresolved remainders with their existing owner records.
