# Wayfarer current model

What the model contains now. Update this file in the same change as the model.
Leave out history (Git and the reviews in `references/` hold it) and open work
(TODO.md). The parameters are in `data/wayfarer_3d.toml`;
`python3 tools/workflow.py status` shows the source snapshot and
`python3 tools/workflow.py report` the measured scene.

The ordered implementation steps and acceptance criteria for Wayfarer Review Release 1
live in [TODO.md](../TODO.md). This document describes implemented behavior; a planned
feature or a completed prototype study is not an installed or qualified system.

Study scripts named below as `studies/<name>.py` are retired; commit 038ae90 in `main`'s history holds them under
`src/wayfarer/studies/`, and their kept results are in `references/evidence/`. New studies live in `work/<task>/`, kept alternatives in
`lab/` (AGENTS.md). The FDP-1 drive, the four-burn mission study and the FDP-1 problem maps are in `lab/`; none of them is part of this
model. Studies there that keep an older ship say so in their header.

**Which ship the numbers describe.** One ship: body 355.99 m, departure 16,356 t, dry 5,815 t, the WSI-1.1 ledger that the code flies.
The engines drawn on it are the Distributed Fiji Crown, whose own ledger is heavier (18,811 t, "Distributed Fiji Crown" below). The
decided ship carries that drive and heavier rings in its mass; the change of the flown ledger is goal #439, and until it lands every
mass, flight time and load below is the 16,356 t ship. `ship_record.py` is where the code
reads them ("The ship record" below). `lab/studies/one-ship` holds the comparison.

## Blender development previews

Whole-ship standalone previews and the quick pipeline use Workbench for form and fit.
Optional `--quality material` uses Eevee on the graphics GPU for fast material previews
with direct lights; it does not establish indirect lighting or emissive illumination.
Cycles review/look modes retain the lighting review, and the full pipeline still defaults
to Cycles review. Previews pose saved assets in memory without changing geometry.
The perspective whole-ship camera sets its near clip to half the distance to the nearest
ship bound, so rasterized depth resolves the 1–2.25 cm radiator display-overlay lifts;
Eevee shadows use 4 rays and 16 steps. Workbench still tints blades with the
translucent glow overlay (material alpha), and Cycles remains the appearance reference.

## Runtime representation

Two experiences consume the generated package; neither computes spacecraft geometry.

- **Explore Ship** (`web/explore/`, three.js): the static COAST GLB (Draco) with the export manifest. Orbit, pan and zoom, the side,
  top and three-quarter views, picking by semantic `Assembly_*` lineage, and the standard, subsystem-hologram and engine-hologram
  styles (`representation.py holo-style`, `shots/m5_subsystems.toml`). A picked part shows its source name, geometry status, source
  status and source reference; a PROTOTYPE geometry label is never promoted by a sourced reference. Its buttons form two groups, Views
  and Look inside. A tool (drive, engine parts, fuel flow) moves the camera to its part and keeps it in the area no panel covers; closing
  the tool returns the view. **Cut-away** opens habitat ring A from the stern at its mid-plane and turns everything aft of it faint;
  its three rooms are the furnished files of the Sets page (`tools/room_files.py`), each with a person, an arrow for "down" and, close by, a
  link that starts the walk in that room (`cutaway.js`); **Size comparison** sets the ship beside a 71 m airliner and a 1.75 m person at the same scale, both illustrative
  (`scale.js`). Both change only what is drawn. The public name of the drive is Fiji Drive; "Vertex" stays with the engine history.
- **Explore Interior** (`godot/scenes/excursion.tscn`, "Station-to-ring excursion" below): the Godot project's main scene, on the
  DOCKED package and the rig. Start puts the newcomer on ring A's deck in spin gravity (walk, run, jump, LOCO-001; working doors, the ladder and the
  speed-blended gait, LOCO-003); the full station
  excursion is its other start. **Explore Exterior** (`godot/scenes/eva_ops.tscn`, [EVA_OPERATIONS.md](EVA_OPERATIONS.md)) starts the
  flight round the ship; the magnetic training walkway in drift (LOCO-002) is `#exterior-walkway`. Both: [LOCOMOTION.md](LOCOMOTION.md).

**In Blender** the vehicle file `WF_WAYFARER_001.blend` opens as `GEN_WF_WAYFARER_001` with `10_SHIP` (the linked assemblies by
system: `11_STRUCTURE` STRUCTURE, HULL; `12_DRIVE` PROPULSION, SHIELDING, POWER_STORAGE, STORAGE; `13_THERMAL`; `14_HABITAT` HABITAT,
ROTOR_INTERFACE, CREW_TRANSFER; `15_FORWARD` FORWARD_SHIELD, EYE; `16_SERVICE` SERVICE, DRONES), `20_HUMAN_SCALE` (one group per scale
figure), `30_CAMERAS` (the first-person review views) and `40_SIM_RIG` (anchors and the hidden simulation proxies), beside the empty
`ART_WF_WAYFARER_001`. Each system group carries its outliner colour (AGENTS.md "Inside every .blend"). The groups change no object, transform or link.

**Zones.** Every exported node record carries `zone` (`representation.zone`): `INTERIOR:<area>` for crew-side fixtures, fit-out,
passages and interior production detail (areas RING_A and RING_B by the ring frame a node turns with, TRUNK, SERVICE, else SPINE),
`SHELL` for the sector pressure envelopes and the storeroom shell, `EXTERIOR` for the rest; the manifest's `zones` counts them. One
model is tagged, never split into copies; inside the subsystem files exterior and interior stay mixed (no per-subsystem
interior files, user 2026-10-29). `profile_views.gd --hide-zone` compares a view with a zone hidden.

`python3 tools/workflow.py runtime-export` builds in a disposable workspace, exports the COAST and DOCKED snapshots (manifest, rig,
route, mechanisms, frames, characters) and runs the Godot checks before publishing; it never changes the production Blender assets.
Evaluated curves and linked geometry keep their dimensions and poses; debug fields, mannequins and simulation cages are excluded,
and materials are static presentation approximations. A node record's `frame` names the ring or despun drum it turns with; the
export finds it by turning each ring and drum in Blender, so the sector shells and their linked interiors turn too. The rig keeps
source status and unknown values. `godot/scripts/profile_views.gd` measures the walk's station view and an outside ship view on the
current machine (frame time, draw calls, primitives, memory); `--hide-assemblies` and `--hide-zone` hide detail for a comparison.

## Overview

The model is the P1 engineering prototype: proxy geometry (`REP_PROXY`) in one
vehicle file, `WF_WAYFARER_001.blend`, with the operating configurations as presets
of it (schema 5). The owner's answers come from the Science &
Engineering sheet `15_MODEL_INTERFACES`, the answer contract: one row per request
item with the canonical answer, its status, the PROTOTYPE allowance and a "do not
assume" rule. Final engineering, room-level interiors, materials and hero detail
are not modeled; the ring sectors carry only rough PROTOTYPE interior blocking.

- **Habitat:** two rigid coaxial counter-rotating rings, outer radius 30 m and
  occupied floor radius 28 m. Each ring is a PROTOTYPE annular frame (hoops, fills
  and six spokes) with three recessed pressurized sectors; water, storage and
  structure fill the rest of the frame, so only the sectors are pressure volume.
  The frame reads as construction inside its unchanged envelope (PROTOTYPE,
  `habitat_ring.construction`): 15° assembly segments with rim joints and web
  frames, flank frames either side of each sector, fill cassettes with inspection
  covers, a service node with ochre access covers at each structural spoke, and a
  muted amber band on the rim over each pressure segment.
  The rings stay at full size in every preset: they spin in COAST, LOW_THRUST and
  EVA, and are spun down, indexed and locked for high thrust and docking. Nothing
  retracts, no room turns and there are no rotor-bay doors. Each rotor hub carries
  labelled PROTOTYPE mechanism proxies: magnetic bearings, touchdown cartridges,
  hub motor, contactless power/data and fluid coupling, plus retracted ring-stop
  lock pins at the three crew-spoke angles. A PROTOTYPE crew route runs from a
  trunk in the spine bore through a despun transfer drum beside each hub (Q46: a gate
  in the spine shell, the drum on its own bearings on the spine with two seal planes
  per side and three sliding doors, and a sliding hatch in each crew-tube collar), then
  out along a crew spoke, to every sector; the same route serves both ring states. From the primary boarding port through its trunk
  node and the 1.6 m crew trunk into ring A's rotary vestibule, out along its three
  crew spokes and down through each sector's overhead hatch to the deck the route is
  hollow and human-scale (HUM-001 zones 1–5). Ring B's route is hollow the same way,
  through a 0.90 m spine port and 0.90 m tube necks (zones 3–4 at ring B); the rooms
  are rough blocks.
- **Ship:** a 355.99 m body from the engines' exit plane to the shield's reference face (PROTOTYPE inside the 220–360 m WORKING
  envelope), central body 13 m; the rings (60 m) and the 90 m forward shield are wider. The shield's nose stands 9.0 m ahead of the
  reference face; overall length is 390 m with the lances pulled in and 430.5 m extended, above the Drive envelope, a declared deviation
  (DEV-10, DEV-12 in `data/architecture/deviations.toml`). All propellant sits in thirteen axial vessels (TANK-AXIAL) between the
  rings and the shield. The flat thermal bulkhead and the L2, WARM and LOW radiator sections (RAD-ZONE) take 54.4 m between the 1800 K
  blades and the rings.
- **Protection names (owner 2026-12-12, #77):** the fixed forward shield is the **Bow Shield** (earlier the Bow Shield); the DUST-5 candidate's stern bumper plane is the **Stern Shield** (earlier Stern Bow Shield or stern annulus), the plates that close the back of the Bow Shield rim the **Rim Back Cover** (it replaces the removed ring, the Shield Skirt) and the protective engine surfaces (cowl armour, cowl lips, Crown-face facing) **Engine Armour**. **Strike Net** stays the impact monitoring and **Dust Protection System** the name of the whole. These are passive shields, distinct from the speculative Lance fields and the proposed protective plume. Identifiers, object names, TOML keys, source references, routes and older lab records keep the earlier words (`brow_*`, `BROW_*`, `40_BROW_SHIELD`, `lab/variants/brow-eye-closure`); `tools/shield_terms.py` maps them for the pages.
- **Front of the ship (reviews of 2026-12-27 and 2026-12-29, issues 86, 90, 91, 92, 95, 96; `lab/studies/front-protection`, PROTOTYPE):** the chain is See, Act early, Break, Guide, Stop. The Bow Shield (r 45 m, rim aft face X 171.4 m) is one shallow dome, 12 m deep: a cap of a sphere of radius 90.4 m, 29.9° steep at the rim, with its nose at X 187 m (`forward_shield.dome`). Seven telescoping lances (`forward_shield.lance_set`, `front_lances.py`: one on the axis, six at r 20 m, canister, four moving stages, replaceable tip) carry two thin sacrificial layers with truss frames (`forward_shield.front_layers`): pulled in 1.20 and 1.85 m ahead of the nose, extended 12 and 43 m. Overall length 390 m pulled in and 430.5 m extended; COAST shows them extended, DOCKED pulled in; above 0.56 g, for docking and for spacewalks they are pulled in. `ship.length` keeps its meaning (355.99 m to the FWD datum); the nose stands 9.0 m ahead of that datum (`forward_shield.nose_growth_m`). Both layers are closed (`forward_shield.front_plates`, 349 plates each): one hexagon mould cut to three sizes (4.91, 4.77 and 4.64 m across), because one size would open joints of 0.45 m on a sphere; 288 plates stay whole, 7 are cut round with a collar at a lance and 54 are trimmed at the edge under a round guard; the joints are 5 to 17 cm wide and a lip behind each closes it (`shield_plates.py`). Each plate hangs on locks that open from behind. The Stern Shield uses the same plates and Engine Armour the same construction. The shield and the layers have no opening for a gun. Eight arms stand behind the rim (`front_arms.py`, `reconciled.front_arms`, hinge r 43.5 m): telescopes at 45/135/225/315° and dust guns (`forward_shield.gun_arms`) at 75/165/255/345°. An arm swings its head out to r 48.5 m in 20 s; the head then turns to any direction of flight, forward, across in the 300 s turn and astern while braking. Without power a spring folds it behind the shield with its lid closed. At least two guns and two telescopes see every direction; directions that would touch the ship are blocked. The twelve closed bays in the rim hold the energy stores. The plate magazine (`forward_shield.plate_magazine`) is three racks of 20 spare plates on the Rim Back Cover beside the drones (0.8 t of plates, 1.16 t with racks). The four EYE turrets carry a detailed telescope with lid leaves, mirror, laser window and cooling (`eye_telescope.py`), and six scouts park behind the rim (`scouts.py`). The Rim Back Cover and Turret Guards replace the ring at X 155 m, which is gone with its frame and struts. Counts: 0.111 harmful grains on today's leg in expected dust with no fiction counted; telescopes, scouts, guns (curtain, light, hammer), field, dust map, curtain and workshop are technology entries FT-FP-01 to 07 with zero credit. A plate missing for a whole leg would give 0.71 instead, so a broken plate is exchanged; a grain that breaks a whole plate comes about once in 60,000 legs. The telescopes cannot look along the burning jet while braking, so scouts report from there. Where the older paragraphs of this file give a 3 m crown depth, a layer at 2.0 m or one 12 m Lance, they describe the source values and the earlier front.
- **Forward defense:** `WF_FORWARD_SHIELD` holds the fixed 90 m conical shield on a conical truss, the sacrificial front layers ahead of it, the four EYE facets (with `reconciled.eye_mount = "TURRET"`, the EC-1 candidate below, the Bow Shield is closed and the facets ride four stowed turrets behind its rim; `"WELL"` restores the recessed wells described here), the Dust Lance, an elongated display-only diversion-field zone, damage/repair display cells and the closed rim bays of the Aegis Dustbreak Crown (12, energy stores of the guns on arms). One normalized control, `FORWARD_DEFENSE_CTRL`, drives the field zone, damage, repair and Crown engagement. Rear construction (M4 slice 3, `forward_shield.rear_construction`, PROTOTYPE judgment): a gusset plate at every truss node in its spoke's plane, a dark rib on each Crown bay partition and one ochre service hatch per bay on the housing aft plate (the ring service-cover ochre), and (S04 slice 2, `brow_panel_joints`) the Bow Shield's replaceable-panel joints as dark grooves on the skin's aft face: radial joints 10° either side of every spoke, splitting each truss bay into thirds, and hoop joints midway between the truss rings at r 11.2, 20, 30 and 38 m, broken round each spoke's forward chord. Every replaceable panel carries two ochre handling fixtures on its centre line (S04 2026-10-31, `brow_panel_fixtures`: a post and a target flange at a quarter and three quarters of each hoop band, off the truss rings, 0.30 m from every truss member; 216 in all) so the Bow Shield crawler or the crew can lift a panel out and set a new one in; grip interface and loads OPEN. All of it stays inside the truss envelope (`rear_construction_screen`); joint, rib and hatch sizing and the way to the energy stores are OPEN.
- **Structure and thermal:** a 12-node thrust ring and three longitudinal trussed
  thermal blades (the BASELINE production direction), each drawn 172.27 × 30.5 m between r 6.5 and 37 m (the owner's equivalent
  rectangle of 182.149 m less the L2 section) with root booms and four bay stays.
  The blades are not thermally rigid (AFT-009). Each has a cooler root transition row,
  nine 0.125 m non-emitting bay joints in the sheet with guided sliding shoes and bellows
  on its feed and return trunks, and a single axial datum at the aft root boom carried
  by redundant lugs; the forward root and the stays slide on 0.20 m of local travel, and
  feed and return each run in a protected chase with an expansion loop beside the root post.
  Root construction (M4 slice 2, `radiators.root_construction`, PROTOTYPE judgment): every
  boom, stay and chase leaves the r 6.0 m casing through a sealed off-white boot (a flange
  covering its opening, a sleeve with a sliding gap), each root post sits in a dark steel
  saddle on its boom, and two dark stops at the ends of every slide rail bound the 0.20 m
  travel; booms, posts and the datum and slide mount blocks are structure greys (owner
  2026-10-17, 15!A202 m2: red datum / yellow slide is a non-diegetic review legend, key L in
  the Godot inspector, never paint). Nothing lies on the sheet or the root band
  (`thermal_geometry.root_construction_screen`); boot sealing and member sizing are OPEN. A display-only control, `RADIATOR_HEALTH_CTRL`, shows a thermal-state
  glow on the hot faces and isolated or resurfaced thermal-cell markers; it never moves the
  blades or changes an area.
- **Hull and service:** a station-lofted PROTOTYPE service casing (r 6.0 m under the
  blades, the 13 m body elsewhere), a stationary EVA airlock, two docking ports with
  structural capture rings and a storm refuge rated for 12, all in the service zone
  ahead of ring B. The primary boarding port leads through a double-hatch entry
  chamber and a trunk node into the crew trunk, on through a 1.6 m spine port into
  ring A's despun transfer drum, out along its crew spokes and down a ladder into each
  sector's landing well; a 0.90 m spine port and 0.90 m tube necks lead the same way
  into ring B's sectors, and a 0.90 m port off the trunk opens the storm refuge, with an
  anchor rail for each of its 12 occupants. For thrust, when aft is down, a ladder with a
  fall-arrest rail climbs the trunk from its aft end past ring B's port and the refuge
  port. Nine generic mannequins and eighteen first-person cameras are non-canon scale
  guides (HUM-001).
- **Exterior hardware (S02, `[exterior_hardware]`, `exterior_hardware.py`, all PROTOTYPE; owner rows name functions only):**
  each docking port has a passive approach target on a short post 2 m forward of the port, three amber
  alignment lights and four proximity sensors (lidar/radar). All of them stand below the visiting-vehicle
  corridor base less the mechanical clearance, and outside the capture ring plus clearance (screened), so the
  corridor and capture-ring interfaces are unchanged. The EVA airlock has two floodlights beside its hatch.
  White position strobes mark the extremities: four sit flush in the shield rim girder at the bisectors
  between Crown bays, inside the 90 m diameter, and three sit on the aft RCS pods.
  Primary navigation sensors (slice 3, `nav_sensors`): three star-tracker heads on pedestals on the hull at X −12.3 m, one at each
  radiator bisector (90°, 210°, 330°), clear of the survival masts and trackers. Each has a sun baffle, a radial
  boresight and a coarse sun sensor on its pedestal's forward face. The boresights are 120° apart, so with a 40° sun exclusion the
  sun can blind at most one head and two always see stars (`nav_screen`: the whole sky checked); each head's 30° stray-light cone meets
  no blade, ring, shield, hull or plume. FOV, exclusion and size are typical flight values, not requirements.
  Each thrust-ring node carries a 0.06 m diaphragm plate filling the ring section
  (S04 slice 4, `Thrust_Node_Plate_*`, PROTOTYPE judgment); the ring is built from twelve bay segments joined by a
  0.40 m bolted splice sleeve on each chord at mid-bay (S04 slice 6, `Thrust_Ring_Splice_*`). The engine frame fills the space round
  that ring, so the aft outside parts stand on the outward faces of the outer beams (`outer_frame.outer_face_r`). Primary comms sit on
  short booms at X −158 m: two gimballed 4 m Ka-band dishes at 30° and 150° and a 0.5 m optical terminal at 270°, beside the
  independent survival terminals. There they look aft past the Stern Shield and the engines, outside the blade tips and inside the Bow
  Shield's shadow. In COAST they point aft; 98 % of the 60° pointing cone is free, and the two dishes together see the whole aft
  hemisphere. During a burn the main plume (15°/20° study cones) blocks the aft axis. RCS: three aft pods on the beam legs at
  X −168 m (their jets canted 20° aft, which also settles ullage; the roll lever is about 35 m instead of 6 m) and four pods on the
  shield rim's aft face between Crown bays, docking corridors and rim beacons. Every nozzle fires outward or tangentially, canted
  so that its 15° jet cone meets no hull, blade, ring, tank farm, shield or antenna sweep (screened). Owner brief 2026-11-01
  (OWN-RCS-PODS): each aft pod also has an axial jet (+X, 25° cant) and each rim pod a forward-outboard jet (-X, 50° cant), so the
  ship has ±X translation for station-keeping (visiting craft close the last metres). The sizing behind these is a stated bounding case in `exterior_hardware.sizing()`:
  a free-space link budget, a mass-budget inertia bound, flip time at 100 N per nozzle and momentum storage
  at twice the ring residual. Momentum storage is internal and not built. The M5 readback (`studies/m5_attitude.py`) spreads the
  burnout mass budget over the built meshes for a full inertia tensor (near-diagonal, transverse ≈ 7.5e9 kg m², stationary roll
  1.8e8 kg m²) and solves duty-cycled pure couples from the 21 jets (all canted aft, so every couple carries forward thrust); the
  geometric shield-shadow tolerance from the built parts is 2.22° toward a blade (screen values; physics.inertia stays OPEN).
- **Casing construction (S04 slice 1, `[casing_panels]`, `casing_panels.py`, PROTOTYPE judgment):** the aft
  body casing (X −111 to 70 m) carries raised joint straps at every primary-cage frame station, where its panels
  bear on the frames, broken across the blade-root band at each keel. Longitudinal straps run on the 15° + 30°
  lines, which miss the keels, masts and trackers. An access panel (1.6 × 1.1 m) sits in every third frame bay
  beside each keel lane (0°, 120°, 240°), opening onto the cage-to-skin corridor. Fixed exterior parts clear
  every strap and panel by at least 0.05 m (screened). Strap and panel faces are wound outward (the runtime draws them double-sided).
  The forward collar (S04 slice 3, `casing_panels.collar_straps`) carries hoop straps every 3 m and
  longitudinal straps on the same lines. They break round every hull opening on it (the airlock, both docking
  ports, the bypass and sector ties, the shield-mount struts) and round each fitting's docking or airlock aids,
  0.25 m clear. Like the fittings, the straps are bounded by the 14 m maximum body diameter.
- **Power:** layered electrical storage (main battery and pulse bank aft beside the
  reactor, survival packs forward beside the refuge) and the owner's nine-step black
  start.
- **Drive (shown):** the ship shows the Distributed Fiji Crown candidate (FDA Phase VI, see "Distributed Fiji Crown"): four
  self-contained Fiji engines in the cluster positions. `VERTEX_CLUSTER` rebuilds the earlier Vertex Propulsion Cluster (see
  "Vertex propulsion cluster"). The Fiji drive below stays the canon drive and is rebuilt with
  `propulsion_representation.active = "FIJI_FOUR_NOZZLE"`; the two never render together.
- **Drive (canon):** the optically gated Fiji/lattice magnetic manifold, rigged. It runs
  from the core through a solid common plasma and a convergence throat to four
  flux channels and nozzles. The spine ends on a hub at the reactor shadow
  shield, and the three outer structural sectors carry the drive's thrust ring
  forward around it. The aft A/B lasers reach lattice gates L1–L4 by two
  independent routes, each with its own dog-leg bore through the shield and
  hot-side distributor heads. One normalized state control, 12 unassigned actions,
  and magnetics, separatrix and optics debug layers that the control's toggles
  switch on. The core, throat and nozzle coils carry replaceable plasma-facing
  liners; the seed and nozzle coils are conventional superconducting (HTS) coils;
  the nozzle pickups bear on warm yokes around the nozzle coils; deuterium and
  helium-3 lines feed the core and two hydrogen lines feed an injection ring ahead
  of the manifold, each through a stepped sleeve in the shadow shield.
- **Rig:** a simulation rig with a JSON contract that keeps flight thrust and
  structural load separate.
- **Configurations:** the owner's configuration table as presets of the one
  vehicle. COAST, LOW_THRUST and EVA have rings ROTATING; HIGH_POWER,
  FIRST_IGNITION and DOCKED have rings STOPPED_LOCKED; DAMAGED is declared but
  fault-specific.
- **Shots:** standard, hologram and cutaway representations built in shot files
  from the linked assets ([review](../references/FUT002_SHOTS_REVIEW.md)), and the
  induction shot `SH_INDUCTION`, camera cuts through the eight induction stops. The animated First Ignition
  flight `SH_FIRST_IGNITION_FLIGHT` (FUT-006) overrides the linked vehicle and keys its controls from the
  flight timeline over 1369 frames (below).
  The M5 study shots and the M5/M6 hologram scene are retired (commit 038ae90); their numbers are in
  `references/evidence/m5_*.json`, and `shots/m5_subsystems.toml` still classifies the web viewer's subsystem hologram.

## Ship architecture WSI-1.1 (Track F production configuration)

Released on main as d4fbf6e on 2026-12-04, and the common production development baseline. Its record is
`lab/studies/wsi-architecture/REPORT.md`.

The production ship is WSI-1.1: the corrected three-blade WSI-1.0 configuration (owner brief 2026-12-02 21:43Z; source WSI e7871cd) with
the production hardening, utility separation and R9 measures, converged with PSA (owner brief 2026-12-03 20:58Z; structure
P4_WSI11i2_robust_byp, three WSI-PSA rounds, last departure step 0.34 %, `wsi/wsi11.py` (archived in lab/studies/wsi-architecture/archive), `promote11.py`). It is the fiction
development reference of Track F. `data/architecture/` holds it (file names keep `wsi_1_0`) and `src/wayfarer/architecture.py` reads
it into the production frame (AFT at -L/2; the WSI frame is shifted -33.244 m; the longer farm moved the centred frame 7.027 m aft):

- `wsi_1_0.json`: configuration, dimensions, radiators (layout, H6a column), equipment, mounts, ledger, thermal ledger.
- `wsi_1_0_structure.json`: the PSA-sized primary structure (5,591 members, R1 robust + per-event pair-loss bypass, 1,764.3 t members and
  generic joints; PSA 6534fd5: lambda 2.97-3.18, f1 0.105 Hz full rising to 0.157 Hz dry, max utilisation 0.97).
- `wsi_1_0_bodies.json`: placed rigid bodies in five depletion states (psa-input/1), the mass model's parts.
- `wsi_1_0_assemblies.json`: the ISSA engineering assemblies at their ISSA maturity (M2-M3), exported from the ISSA 3D integration
  with the WSI-1.0 placement corrections (`wsi/export_assemblies.py` (archived in lab/studies/wsi-architecture/archive)).
- `deviations.toml`: every difference between the architecture and an older production model or a Drive envelope, declared.
- `clashes.toml`: every surface contact the vehicle inspection finds between a checked production part and other geometry, declared:
  designed penetrations and mounts (casing crossings, boom roots, the ring A duct at its fluid coupling) and OPEN conflicts where the
  ISSA/PSA geometry and the production crew route, refuge, docks and storage occupy the same space (WSI-P22..P27). Inspection refuses an
  undeclared contact and a stale entry and reports the OPEN count.
- Production hardening (owner brief 2026-12-03): `relocations.toml` (ISSA equipment out of the rotor sweeps: G1 pallets forward,
  hub electrical aft or into the inter-ring switchboard at x 73.5, RL-01..12; the six ring life-support units forward out of the
  walking corridor, RL-13), `hub_services.toml` (risers just aft of ring A, an
  annular manifold and six flat trays on the spine in the three stator gaps, stepped out round both crew ports, ECLSS take-offs into
  both fluid spokes, WSI-P25),
  `structure_hardening.toml` (PSA members re-landed or framed round the crew route: cone legs onto the spine wall at x 66.2 with an
  inner Ti frame, two Al-Li ring frames round the storm shelter, portal cages round the airlock and both docks, annular collar fittings
  on the spine instead of axis joints inside the trunk; nothing cut without its replacement load path, WSI-P27) and
  `casing_penetrations.toml` (one Ti sleeve per member or line crossing the 150 mm casing, NaK mains inboard to r 5.62, WSI-P23).
  CP2 adds a station frame at each blade's aft-root datum (SH-08, WSI-P17), the collar pull-in (SH-07, WSI-P22), skirt struts at r 0.135 m
  with a 0.60 m forward slide (WSI-P18) and the lateral-CG trim requirement (DEV-06/07, WSI-P19). The hardening's coupled mass
  rows are flown ledger rows in WSI-1.1 (`ledger.hardening_rows`, `hardening_mass.convergence`): the T-A vessels are stretched for the
  extra propellant and PSA re-closed the structure at the converged load.
  After hardening the vehicle inspection finds no OPEN contact: the spine bay-15 diagonal that crossed the storeroom face (CL-09) is
  replaced by two K-braces landing at r 5.30 (SH-09 at az 66, SH-10 at az 4, one per sector panel round the room); the rest are
  declared penetrations and mounts.
  The drawn sections are those of PSA's hardened verification record P4_WSI11i2h_byp (PSA 23b015f), which PSA closed on this same
  hardening: `[[resize]]` entries in `structure_hardening.toml` carry the SH-03 farm-collar fix (collar:18-20 radius x 1.5, without it
  the shelter links drop the robust lambda below 2.2), the re-sized deck:15-b4 and frame:16 groups, the portal-landed diag:16 and keel:17
  spans and the 39.9 mm SH-03 ring wall (issue #22; members +5.3 t, inside the booked hardening rows; the keel:17 portal spans carry 3 % more wall than the record for the drawn span lengths).
- Utility separation (owner brief 2026-12-03 section 7, `wsi/separation.py` (archived in lab/studies/wsi-architecture/archive)): three trunk hatches (between the ring ports,
  between ring B and the refuge, 2 m forward of the store port; 0.938 m clear, `crew_transfer.trunk_hatches`), ring A fed from the aft
  manifold and ring B back-fed from the forward manifold (isolation at both, `hub_services.toml` houses), local ring stores (138 kWh,
  72 h at 1.6 kW each), the refuge energy store (72 kWh, `Survival_Refuge_Energy_Store_*` at 240 deg), ring caches, survival comms and
  suited egress. These give isolation and time, not functional redundancy: one coupling and one crew port per ring, all generation
  aft and the hub spine (S-HUB) stay common modes. Spine thermal control (278-330 K band, 10.7 kW from the LOW loop) is the spine's
  thermal owner (`spine_thermal.py`). The full-revolution swept-volume check of both hubs is
  `wsi/rotor_sweep.py` (archived in lab/studies/wsi-architecture/archive).

Reference values: departure 16,356 t, dry 5,815 t, loaded propellant 10,541 t (usable 10,334 t), structure 1,811.5 t installed
(1,764.3 t members and joints + casing and ring structure) plus R3 fittings 110 t and the hardening rows, tankage 1,458 t, body 355.99 m
(nozzle exit to shield face; 367.99 m with the source's 12 m Lance, the owner-approved DEV-12 over the Drive 360 m envelope; the
overall length of the built ship is in the Overview, DEV-10), 21.8 MN, 0.136-0.369 g, burns of
36.9 / 28.7 / 22.4 / 17.4 days, 0.016 c, crew 12. TD-F bypass collar, CFRP-HM longerons, Al-Li frames, Ti fittings, T-A farm of 13
vessels (x 76.0-171.1), three radiator blades at 30/150/270 deg. The farm insulation is T1-B (owner 2026-12-04, register FT-11): 50
IMLI-class layers at 20 K, an inner blanket and support intercepts on the helium-3 vessels, cryocooler input 1.19 MW, LOW +90 kW with one
loop lost (`lab/studies/wsi-architecture/results/t1b.json`). MAT2 (CFRP-HM deck, collar and keel) is a development candidate,
not this configuration.

**One owner per component.** The architecture generators (`components/architecture_parts.py`) draw the PSA structure (one mesh per
member group, node fittings, radiator load fittings, `IF_SECTOR_*`), the H6a four-trunk column with saddles and section branches, the
103 forward-pointing HOT fin manifolds per blade, the split LOW tabs, and the ISSA machinery per subsystem (L2 power units, district
services, H6a in-line and aft-manifold hardware, L2 section internals, NaK loops, electrical, ECLSS hub, logistics, cryocoolers,
MRU, EXT-TA at 210 deg). The production generators skip what the architecture owns: the production cage, the storage deck, keels and
collar ties, the forward bypass collar members and the two Brayton proxies. Mass has one owner, the architecture ledger; meshes carry
none.

**Radiator.** HOT (1,800 K) runs from RADIATOR_AFT to x 12.80: the canon blade less the L2 section and its joint (`thermal_geometry.hot_area`);
the canon area records are unchanged. A flat three-layer bulkhead follows, then L2 (896 K, 9.38 m, 46.1 MW), WARM (489.78 K computed,
FT-09 adopts 490 K, 16.11 m, 5.50 MW) and LOW (320 K, 26.39 m, 1.59 MW), and the split LOW tabs to x 80.23. The HOT reactive reserve
is a working result of the WSI thermal ledger, subject to the open thermal items (WSI-P13, WSI-P15). The split LOW tabs are their own kind (`radiator_tab`), not blade cells; inspection counts HOT cells plus the converted L2 length
as the canon physical area.

**Envelopes.** Outside the 13 m body, the PSA collar, farm deck and guide frames and their fittings are bounded like the blades: inside the
rotor sweep clearance and the shield shadow (r 37.0 m): the hardening moved every node at r >= 34.9 m 1.05 m inward (SH-07, truss depth
kept), so the outermost structure is at r 36.71 m (geometric shadow only; dust and radiation protection of the collar are not validated). The ring ECLSS
units ride in their ring assets under the rotor; the hub ORUs, ducts and flight computers are stationary spine equipment (WF_SERVICE).

**Mission.** `operating_point.mission` takes the architecture ledger when the architecture is enabled; the pre-WSI parametric ship stays
as `operating_point.research_mission` for the Track R Vertex studies, which therefore keep their results.

**Checks.** `spec.validate` requires `architecture.check` (length, frame, blades, ledger closure, owners, zone and HOT positions).
`tests/test_architecture.py` holds the deviation list exact: every failure of the production checks is declared, and no declared entry
is stale. `inspect` adds the architecture report (families, H6a columns, manifolds, tabs, EXT-TA azimuth, radiator interfaces on the
sector interfaces, deviations).

## Reconciled configuration EC-1 (CANDIDATE, #105)

`[reconciled]` in `data/wayfarer_3d.toml` switches the production generators to the #79 reconciled candidate
(`lab/variants/reconciled-wayfarer`); `src/wayfarer/reconciled.py` owns its layout, `components/protection.py` draws it. Every
added part carries `configuration` (CANDIDATE), `protection_credit = none` and a `mass_owner` note: no mass is booked in a ledger.

- **Closed Bow Shield, EYE turrets** (`eye_mount = "TURRET"`): `forward_shield.wells` is empty, so the skin and disruptor layer close,
  the well hardware, eyelids, lids, EYE lances and the outer-Eye truss go and the base truss returns. `EYE_Facet_0j` (component ID
  `WF.EYE.FACET.0j`, owner facet Fj) is the telescope head of turret j at azimuth 45/135/225/315, hinge 2.5 m aft of the rim girder at
  r 43.5 m, stowed head inboard at r 38.5 m looking aft with its lid closed; `EYE_Pylon_0j`, `EYE_Arm_0j`, `EYE_Lid_0j`; the rig anchor
  `WF_SIM_EYE_FACET_Fj` sits at the window with boresight -X while stowed (`reconciled.eye_facet_frames`). Deployment is not posed.
- **Crown thrust girder** (`crown_frame = "GIRDER"`, replaced by the engine frame below): `reconciled.crown_frame` replaces the per-engine thrust struts and flank ties of
  `vertex_cluster.frame` with the 2 m girder, A-frames and flank struts (60 members). `vertex_cluster.frame` stays the released frame
  that the pinned Vertex evidence audits.
- **Outer frame** (`crown_frame = "ENGINE_FRAME"`, `[reconciled.outer_frame]`, OF-1, PROTOTYPE, Track F: FT-17, FT-18; owner note 88 of
  2026-12-27): three laced box beams at azimuth 30, 150 and 270 degrees run along the outer edges of the blades from the stern to the
  Bow Shield base (x 171 m), 4 m wide and 2.6 m deep, inner tubes at r 37.6 m. A braced collar round each engine, a ring between
  them and three legs lead the push into the beams; this engine frame replaces the thrust girder. The beams tie to the tank deck and
  the tank collar, and to a wheel behind the Bow Shield; nothing crosses a blade, a ring or an engine cartridge
  (`outer_frame.check`). The blades' tips slide in shoes and never carry the push. Each beam is built in sections of four bays with a
  joint, sensor and lock; leg adjusters preload the beams by 3 MN and stay locked without power. Tubes and walls come from
  `data/architecture/outer_frame.json` (`lab/studies/outer-frame`), sized at the full 46.1 MN, with one engine off or one beam cut
  through, and with the adjusters neutral. The main beam keeps its outer sizes; its walls grow where the study asks
  (`hardened_members`, 'OF-1'). The added 1,060 t (1,052 t of tubes and joints, 7.4 t of casing sleeves) stay below the 1,061.5 t reserved for the structure in the mass ledger, so ship mass and flights
  are unchanged. The side of the beams that faces the 1,800 K blades carries silver film. OPEN: joints, fatigue, creep.
- **Collar** (`collar_legs = "REROUTED"`): the twelve ring-side collar:14 legs land on the x 55.51 m nodes (ring A side 0.94 to 1.60 m),
  collar:15-21 take x1.10 outer radius (+4.38 t drawn, architecture hardening report `EC-1`).
- **Dust Protection System** (`dust_protection = true`, `WF_SHIELDING`): Stern Shield (`stern_shield.py`: a cap of the same sphere as the
  Bow Shield, 177 of the same plates, apex x -189 m, r 37.6 m; round framed openings for the four engines and the stern Lance; C/SiC frame of hoops, spokes and
  posts), Rim Back Cover (plates on the aft face of the Bow Shield rim, r 37.4-44.6 m, with openings for the three outer beams) and Turret Guards (`reconciled.rim_cover`), Engine Armour (`engine_collar.py`, per engine: two rows of
  16 equal curved petals of 26.6 mm from r 5.0 to 12.44 m over the last magnet coil, a strip under every joint, one lock per petal, an exchangeable throat ring, a rim
  ring, and an inner facing round the hydrogen injector; the drawn stern ends 4 cm aft of the coil flange it covers), Strike Net (236 witness tiles, refractory on the stern), stern Lance (four
  telescoping stages, stowed, tip x -186.74 m). The model draws one object per shield ring band (`SB_*`, segment count and
  area as properties), per engine armour item (`EA_*`) and per Strike Net face (`SN_*`), with the panels' 0.25 m cells merged
  into spans, which keeps Explore Ship's viewer inside its 12 MB budget.
- **LOW radiator tabs** (`low_tabs = "CANOPY"`, EC-H #111): the six tab panels leave the ring bay. `reconciled.low_tab_panels` lays
  them over the farm, x 77.5-92.0 m, beside the collar:15/16 truss of each blade (inner edge 1.0 m off the blade plane), the panel
  plane 36.0 m from the axis and normal to the blade azimuth: the white face looks outward, the low-e back faces the vessels 2.1 m
  below. Same six panels, same 71.6 m² face each (the released RAD-LOWTAB area), corners at r 36.49 m inside the Brow shadow. On the
  built ship the white faces see 99.3 % space (released 70.7 %, the ledger assumes 90 %) and the 20 K blanket leak they add is 46 W
  (released 34 W); nothing is booked. Over the rings only the collar:14 chords and the propellant trunks remain.
  `lab/studies/production-integration` REPORT section 10.

## Sources and implementation

| Quantity | Current source | Implemented proxy |
| --- | --- | --- |
| Body | 220–360 m overall length including the Dust Lance (top raised to 360 m in 02_SHIP_INPUTS for the radiator zones, 2026-11-01; the owner accepted the longer ship as DEV-12), WORKING; 12–14 m central body, BASELINE (not the maximum width); legacy station radii SUPERSEDED | 355.99 m body (`ship.length.value`, scope BODY_AFT_TO_SHIELD_FACE) / 13 m selections, PROTOTYPE; 367.99 m with the source's 12 m Lance, 390 m with the built front pulled in, 430.5 m extended; 6.0 m casing under the blades (blade root r 6.5 m less the 0.5 m member clearance; 12 m BASELINE minimum body) |
| Crew | **Design crew 12** (rated design occupancy, LOCKED by the owner 2026-11-08, 02!A42, 12!A14): the ship, its habitat, life support, refuge and couches are designed for twelve. Story manifest six, LOCKED (02!A5): only six people are aboard in the tale, and that never sizes a system (20 m³ usable per design person, 40 m³ per story person, DERIVED) | 1.8 m orange human scale annotation; 12 bunks and 12 aft couches as blocking |
| Habitat | Two rigid counter-rotating rings, fixed diameter, ±4 rpm, BASELINE; outer radius 30 m, occupied floor radius 28 m, working mass depth 2 m, WORKING; ring-equivalent COM 27 m, 0.501 g at the floor, DERIVED; 330 t rotating mass (165 t per ring; ~20 t of the 180 t water moved to the stationary refuge, Q32), PROVISIONAL; I 120.285e6 kg·m², H 50.38 MN·m·s, 23.45 kW combined peak spin power, 2.427 MN axial load per ring at 1.5 g (~405 kN per spoke), residual-momentum target 50.38 kN·m·s (0.1 %), DERIVED; six spokes per ring at 60° (three crew, three structural/service) of 1.2–1.5 m depth, ring-plane spacing 6 m, ring/radiator-spar clearance ≥ 1.5 m, WORKING; rim axial deflection ≤ 0.05 m is an FEA target | Two `Rotor_n` rings with PROTOTYPE frame r 24.5–30 m × 4 m (its construction relief inset, never proud of it: 24 segments of 15°, 0.08 m rim joints, 0.30 m webs, 0.35 m sector flank frames, cassettes inset 0.04 m with 0.025 m covers, service nodes ±4° to r 27.2 m, a 0.60 × 0.02 m rim band), six spokes (twin rails, 1.30 m deep, PROTOTYPE inside the WORKING 1.2–1.5 m) and three sectors each; ring A's aft sweep is 1.5 m ahead of the leading spar front (nominal, cold); ring rotation at 24 fps; ring section, spoke section, frame and flexible modes OPEN (08!A53, OD-016) |
| Pressurized sectors | 400–460 m³ gross across the occupied sectors of both rings, BASELINE; the torus is not a pressure vessel, BASELINE; fixed interior orientation (radial floor in coast, aft burn couches), WORKING | Six `WF_RING_SECTOR` instances, r 25.0–28.7 m × 3.5 m, 11.93° arc solved from 72.383 m³ gross each (434.298 m³ total), each a 0.05 m pressure skin inside that envelope (67.18 m³ inside it) opened under its crew tube by the 1.6 m overhead hatch (HUM-001 zone 5); deck at r 28 m, floor radially outward; furniture OPEN |
| Habitat volume | 230–260 m³ usable, BASELINE; 240 m³ working usable, 120 m³ per ring, the three functions mirrored in both rings, 80 m³ Garden distributed in both rings, WORKING | One sector of each function per ring (PROTOTYPE); one rough interior component per function with 40 m³ usable inside 57.9 m³ deck-to-overhead; rooms OPEN |
| Cabin atmosphere | 80 kPa, 25 % O2 / 75 % N2 dry-gas, BASELINE; 20 kPa O2, dry-gas approximation, DERIVED; CO2 0.3 % target / 0.5 % upper working limit and RH 40–50 %, WORKING; no pure-O2 nominal cabin, BASELINE; lower-pressure high-O2 suit with pre-breathe/airlock protocol, WORKING; anti-biofilm wetted surfaces and sensor-rich fluid cartridges, WORKING; tolerances, emergency O2, suit pressure/composition, decompression protocol, coating chemistry and cartridge life OPEN | Data and checks only; no geometry |
| Operating states | COAST, HIGH_POWER BASELINE; LOW_THRUST (≤ 0.1 g rotating), EVA (rings may keep rotating), DOCKED (rings stopped and locked, radiators fixed) WORKING; DAMAGED OPEN | Six buildable presets of the one vehicle |
| Service | EVA airlock and 2 docking ports on the stationary structure; one stationary refuge rated for 12 near the stationary transfer hub, reachable with the rings rotating or stopped, ≥ 20 g/cm², ~4 m³ per person and ~50–60 m³ in total, inside ~20 t of the 180 t water (Q31, Q32), WORKING; both ports share one androgynous soft-capture standard with a ~1.6 m clear passage, a larger structural capture ring (diameter OPEN) and a ~3 m keep-out corridor with radial approach through the ring-B/shield gap in DOCKED (Q33), WORKING; the docking path must clear the permanent ring and radiator envelope (D1) | PROTOTYPE service zone ahead of ring B: radial airlock (X 100.86 m) and ports (X 98.41 m, datumed to FWD because their forward bound is the shield truss; angles 195° (`Dock_Primary`, the primary boarding port) and 315° (`Dock_Service`)); annular refuge X 73.16–75.96 m around the spine core, cavity r 1.10–2.89 m (53.85 m³, 4.49 m³ per person) inside a 0.20 m water-equivalent shell (~19.5 t, inside the ~20 t allocation); both ports have a 0.80 m clear radius (1.6 m passage) in a 0.85 m fitting and an identical PROTOTYPE capture ring (r 1.40 m, 0.05 m deep, tip r 6.85 m, inside the 7 m body maximum by ~8 mm); a 3.0 m radial docking corridor (X 95.4–101.4 m) from each port out to the 45 m shield radius is checked against the ring sweeps (3.20 m to ring B), the blade front (15.00 m), the other corridor, the airlock, and the shield truss, rim, Crown housing, sector keels, hoops and ties (1.66 m to the keels); every pair of fittings clears by 0.15 m or more, the capture rings by 0.24 m or more. The corridor radius is compared with the 3 m figure (it also holds as a width). The capture-ring diameter and mechanism stay OPEN (`service.docking.capture_ring`). `Dock_Primary` is a hollow route (HUM-001 zones 1–2, `[human_entry]`, PROTOTYPE; 15!A86, 14!A32): see Hull and service fittings. |
| Structure | 12-node aft ring and 8 m transition to three sectors plus spine; the spine ends at the forward reactor/shadow-shield bulkhead and the three outer sectors bypass the core, common region and manifold to the aft thrust ring, WORKING (06!A47, 15!A72) | 12 m ring OD, 2 m axial depth, 1 m radial depth, 2.5 m hub from WORKING inputs; 1.75 m prototype spine diameter aft, widening over a 0.30 m cone (X 60.06–60.36) to a 1.90 m core that carries the 1.6 m crew trunk in its bore (HUM-001 zones 2–3), both inside the 1.5–2 m envelope, to the forward mount at X 172.9, on a PROTOTYPE r 2.0 m terminated hub (15!G70, G72); bulkhead sizing and load shares OPEN (07!H16) |
| Propulsion | One core, common region, manifold, four magnetic channels and nozzles, no plasma pipes, 25% nominal share, LOCKED; convergence throat, 2 A/B optical sources along −X, one distributor and 4 lattice gates, WORKING; two independent chicaned A/B routes with no shared combiner, cold-side lasers and robotic hot-side cartridges, WORKING (06!A55, 15!A73, A83); optical power, wavelength, gate response, optical-lattice coupling and the throat field profile OPEN | Four linked nozzle instances; smooth r 0.65 m flux-domain paths; solid common and throat plasma; WORKING throat (1.5 m long, ~2.4 m waist radius), PROTOTYPE lattice sectors, seed coils, lasers and gate optics, and per route a dog-leg bore through the hub and shield, a splitter in the shield-to-core gap, two corridor legs outside the primary cage and two distributor-head cartridges in lattice gaps (four heads in the one logical distributor; screened for zero open sight lines from the core to cold optics) (`[drive_manifold]`); `DRIVE_MANIFOLD_CTRL` normalized 0–1 controls saved drive-off; N1 +Y+Z, N2 −Y+Z, N3 +Y−Z, N4 −Y−Z (the EYE facet order, WORKING: 06!A48, 15!A71), carried by `Nozzle_0k`, its channel, gate Lk and `IF_*` names; the 20/30/20/30 `WF_MANIFOLD_IMBALANCE` is a yaw couple; `WF_FLUX_CHANNEL_FAIL` isolates the failed channel and derates its diametric opposite, so the surviving diagonal pair flies at about 50% thrust (WORKING: 06!A51, 15!A76); nozzle vector limits ±5° WORKING and ±8° DIAGNOSTIC are rig limits and preview cones only, with no keyed vector pose and the electromagnetic/mechanical authority OPEN |
| Drive hardware | Conventional nanoengineered HTS (REBCO-descended, flux pinning) seed/manifold/nozzle coils beneath the Fiji amplification, independently energized; replaceable graded W/UHTC plasma-facing shell on the core, throat and nozzle-adjacent hot structures; separately solved cryogenic storage and feed, not hidden in the reactor mass; all WORKING (05!A37:A39, 06!A44:A46, 98!A56:A57, 14!A22). Core stack 0.12–0.15 m and throat stack 0.08–0.10 m (Q17); pickups on the nozzle's warm structural yoke, never on the windings or the axis (Q18); dog-leg sleeves with thermal intercepts and no straight core-to-tank sight line (Q19); separate D, ³He, hydrogen and water inventories, D and ³He metered into the core and hydrogen injected downstream before the manifold (Q20, 06!A53:A54); all WORKING (15!A66:A69). Coil current density, temperature, stress, quench and radiation life (OD-024), PFC material, heat flux, erosion, module size and replacement interval (OD-025), and tank layout, temperatures, fuel split, boil-off and refrigeration (OD-026) OPEN | `PFC_LINER_CORE` (r 3.8 m, 0.15 m, 5 × 12 modules) and `PFC_LINER_THROAT` (0.10 m, 2 × 12) in their own refractory material; 0.02 m `PFC_NOZZLE_STRIKE_02/03` local strike modules on the two throat-side nozzle coil inner faces (Q40; magnetic standoff elsewhere, liner performance unknown); seed and nozzle coils keep PROTOTYPE geometry, with the HTS designation only in their `conductor_*` properties; no liner on a spine side, since the plasma is solid; a warm `Nozzle_Yoke_*` (0.08 m shell, 0.30 m wide, 0.05 m off the coil, four straps) around each nozzle's inlet coil carries `Nozzle_Pickup_*` to the thrust ring; the tanks are assigned to deuterium, helium-3 and two hydrogen families; `CRYO_FEED_LINE_01–02` (D, ³He; r 0.08 m) run from the tank aft caps to the core forward face, and `CRYO_FEED_LINE_03–04` (hydrogen) along an r 5.4 m corridor to `H2_INJECTION_RING` (r 3.8 m) around the common region (X −158.5), before the manifold; every line steps through a staggered dog-leg sleeve in the shadow shield, so no straight core-to-tank sight line exists (screened), with OPEN `IF_CRYO_FEED_*` and `IF_H2_INJECTION` interfaces; all sizes PROTOTYPE (`[drive_hot_section]`). Nozzle construction (propulsion detail, PROTOTYPE `casing_*`/`service_*` keys, `drive_hot_section.nozzle_construction`/`nozzle_services`): each yoke ring is closed into a warm coil casing (`Nozzle_Casing_Walls`, side walls from the coil inner face to the yoke, none on the exit and inlet coils' outer sides) split into four bolted segments (`Nozzle_Casing_Flanges`, dark, midway between the straps), each with a robotic handling post (`Nozzle_Handling_Posts`); two ochre `Nozzle_Inspection_Covers` on each strike-module casing (coils 2, 3) serve the condition-based inspection (06!A56); per nozzle a service header 30° from the pickup strap (`Nozzle_Service_Leads/Cryogen/Coolant_*`: HTS leads and coil cryogen to all four casings, strike-module coolant to coils 2, 3, bayonet `Nozzle_Service_Bosses_*`) runs on as an umbilical beside the pickup strut, aft of the thrust ring and along the hub web to `IF_NOZZLE_SERVICE_0n` at the thrust hub; the pickups seat in pin-jointed `Nozzle_Pickup_Lug_*`/`Nozzle_Ring_Lug_*`. Nothing enters a coil bore, the exhaust or the space aft of the exit plane; the services clear the other nozzles, flux domains, ring chords, webs, pickups and straps by ≥ 0.15 m (screened, min 0.22 m). Coil loads and supports, lead currents, cryogen and temperatures (OD-024), strike-module coolant, heat flux and life (OD-025) and the services past the hub OPEN |
| EYE | Four facets, LOCKED; F1 +Y+Z, F2 −Y+Z, F3 +Y−Z, F4 −Y−Z, BASELINE; 2.5 m aperture and 8 m baseline, WORKING; recessed into protected wells in the fixed shield (14!A4, Eye 40!A20), WORKING; window/shutter/baffle solution OPEN (OD-020); FOV OPEN | `EYE_Facet_01–04` follow the facet map, faces 2.0 m below the shield face in Ø 3.5 m wells (PROTOTYPE); `EYE_Shared_Mount` is a ring with a 1.15 m bore around the shield spine column; no fifth sensor; the wells sit in the flat hub, so the facets stay 2.0 m below the local face; each well has a coaxial open port in the disruptor layer of RADIUS 2.25 m (Ø 4.50 m; Eye 45 FD-A04, S&E 50 AG-A04, WORKING interpretation, `forward_defense.eye_wells.outer_port`), which is also the smallest that adds no vignetting inside the well's own unvignetted field; `validate` keeps the modelled port from shrinking below it. Q43 keeps these four separate open ports (15!A107, Eye 40!A35, ACCEPTED / vulnerability OPEN); a replaceable window cartridge `EYE_Window_0j` sits 0.4 m ahead of each facet inside its well, r 1.35 m, the unvignetted footprint at its station (owner 2026-11-05; `forward_shield.window_radius`), and two armoured eyelid leaves `EYE_Shutter_0j_A/B` part tangentially at the well mouth under the layer (FD-E03, AG-007; PROTOTYPE, mechanism and erosion life OPEN, OD-020); closed, they lap 0.05 m at an overlapping seam with leaf B one leaf thickness forward (FD-B10, PROTOTYPE; latch, jam and erosion are prototypes only); no second exposed transparent pane is added. Wells are placed at `forward_defense.eye_wells.centre_radius_m` (14!A28); B_array 8 m is the WORKING r4 calibration input only; geometric baselines follow the placement radius (opposite 2r, adjacent √2 r, rig `forward_defense.shield.eye_baselines`) and the coherent baseline `eye.coherent_baseline` is OPEN (FD-A03, AG-A03); the r16/r24 placement study is below; the saved model carries r30 with hexagonal EYE shells (Eye layout switch and EYE shell, user 2026-10-29). |
| Forward shield | ~90 m fixed shield with recessed EYE wells, WORKING (14!A4); WORKING targets: a shallow forward-convex/conical profile with ~3 m crown depth over 45 m radius backed by a ~3–4 m truss (Q3), carried into all three longitudinal sectors as well as the hub (Q1), behind full-area disruptor layer(s) (FWD1); wells Ø 3.5 × 2.0 m at r ~4 m (Q3); 15 m ring and 8 m radiator shadow margins; thickness, material stack and mass OPEN (15!A35, OD-014); attitude limit OPEN (OD-015) | The conical shield of the source, with its stations relative to the FWD datum; the dome, layers and lances built ahead of it are under "Front of the ship" above, and the PSA record replaces the keel, tie and collar members named here. `[forward_shield.prototype]`: 0.10 m display skin on a conical face (flat to r 7.4 m, linear cone to the sourced ~3 m crown depth at r 45 m; the depth is read from `forward_defense.shield_profile`), a 3.5 m two-chord truss of constant axial depth (inside the owner's 3–4 m; hub ring r 7.0–7.4 m, rim girder r 44.5–45.0 m with its aft face at X 171.4 m), 12 spokes and three truss rings. Load path (PROTOTYPE, 14!H15, 15!I30; Q1): hub path `Shield_Spine_Column` (r 1.0 m) from the Momentum Spine's forward end to the hub plate plus four radial `Shield_Mount_Strut_01–04` to the hub ring; sector path three `Shield_Sector_Keel_n` (r 5.0 m at 30°/150°/270°, the sourced sector radius and azimuths of 07!A10, A13; rail r 0.15 m, from ahead of ring B to behind the hub truss; hoops at both ends) and nine `Shield_Sector_Tie_n_*` (r 0.20 m; one to the hub ring and one to each adjacent truss spoke at the first truss ring) through derived hull openings. Disruptor (FWD1): `Disruptor_Layer_01`, a conical layer 2.0 m ahead of the face (0.05 m display thickness) carried on 60 posts at truss nodes, with four EYE ports, the Lance hole and twelve Crown ports (1.42 % of the disc open, DIAGNOSTIC); layer count, thickness and spacing OPEN. Every object carries its HSFP design class (`forward_shield.design_classes`, 98!A58). Q45 bypass collar (`forward_defense.bypass_collar`, WORKING principle 15!A99, 07!A57; geometry PROTOTYPE, FEA and mass OPEN): per sector a two-chord girder `Bypass_Chord_n_Outer/Inner` (r 35 m on the Bow Shield's outer truss ring and r 33 m, 2.8 m outside the ring sweep, 9.8 m inside the shield edge) with verticals and diagonals from the Bow Shield truss aft face aft to a frame in the slot between the LOW section and ring A; hoops at that frame, between the ring sweeps and at the keel aft ends; `Bypass_Aft_Spoke_n` from the inner chord down to the sector rails, which continue 0.67 m forward of the cage end (`Bypass_Rail_Extension_n`), and `Bypass_Keel_Tie_n` from each keel aft end out to the collar, both through derived hull openings. The Bow Shield now reaches the primary sectors round the rotor bay as well as through the hub path; the spine shares loads (Q1, Q45). |
| Dust Lance and field | Central ~12 m structural/field mast with a replaceable sacrificial tip, r 1.0 → 0.25 m with a ~1.5 m tip cartridge, WORKING (Q2; not the only first-contact surface); material and detailed taper OPEN (OD-017); pre-energized elongated axial/cusp-like diversion field for charged/ionized debris only, neutral dust not diverted (LOCKED, Eye 40!A22): on in COAST, LOW_THRUST, HIGH_POWER and FIRST_IGNITION, off in DOCKED and EVA unless threat procedures require it (Q4, WORKING, `forward_defense.field_states`; the 10,000 m³ stays DIAGNOSTIC); strength, coils and power OPEN (OD-018); regenerative shield, repair rate OPEN (OD-019) | Lance 12.0 m (r 1.0 → 0.25 m) with a 1.5 m replaceable tip cartridge (the sourced values, read from `forward_defense.dust_lance`), rooted on the shield spine column; the field is shown as `Field_Zone`, one translucent closed surface of revolution from the shield face to the Lance tip, pinched onto the Lance (0.30 m clearance) at both ends, 12.0 m long and about 9.8 m across at its widest (aspect 1.23, displayed volume ~470 m³, a display metric that is not the 10,000 m³ DIAGNOSTIC study volume); it is hidden when `field_on` is 0 or `field_strength` is 0. The presets take `field_on` and `field_strength` from `forward_defense.field_states` (Q4); OQ-F3 is closed. 4 × 24 damage cells as display states; no field strength or repair rate is modelled |
| Aegis Dustbreak Crown | Concealed annular close-in defense behind the shield rim: twelve protected bays at 30°, housing ~41–44.5 m, normal engaged hardware inside r ~45 m moving mainly forward, up to four cooperating sectors (Q5, Q6), sector carriages, armoured shutters, mixed effectors, WORKING (14!A19:H21); local sector/sub-array coherence, full-ring ~90 m phasing DIAGNOSTIC (Q7); ~25 t Crown suballocation inside the 100 t forward-protection envelope, never additive, and the 20 MJ pulse banks distributed at the Crown sectors and counted inside it (Q8, Q9); canisters seed a pre-positioned Dustbreak Veil (WORKING; parameters OPEN); engagement boundary LOCKED doctrine, OPEN performance (Eye 40!A28); N_crown 4, 250 kJ at 5 Hz, 20 MJ store WORKING; radius, count, travel, shutters, effector mix, mass and power OPEN (OD-021) | housing r 41.0–44.5 m (the rim girder is its outer wall), 3.0 m deep inside the conical truss; 12 bays at 30°, each with a shutter under its skin window, a carriage (2.0 × 1.2 × 1.0 m), one Ø 0.6 m emitter and one launcher tube, all PROTOTYPE. Engagement translates the four bays around `crown_azimuth` forward 2.949 m (derived: muzzles end 0.15 m ahead of the layer) through their skin windows (r 42.0–43.5 m × 3.0 m) and small disruptor ports; the shutters slide 3.1 m tangentially. Q44 (15!A108, Eye 40!A36): each layer port is only the carriage footprint plus clearance (r 42.0–43.5 m × 1.3 m, 23.4 m² for all twelve instead of 54 m²) behind a normally closed armoured `Crown_Port_Cover_nn` (1.6 × 1.4 × 0.05 m, 0.15 m aft of the layer) that slides 1.4 m tangentially with its skin shutter; the carriages move only forward in fixed bays, so the ports stay aligned, and the covers clear the posts, the stowed muzzles and the field zone (audited in `forward_shield.validate`). Exact apertures, cover cycle and firing round the rim stay OPEN (OD-021). No radial travel: the largest Crown hardware radius is 43.353 m, inside the 45 m limit and the 41–44.5 m housing band are met as hard checks. |
| Defense power and heat | Crown normal/heavy 5/10 MW optical, 10/20 MW electrical, 5/10 MW heat (WORKING), extreme 20/40/20 MW (DIAGNOSTIC) (Eye 20!A9:G16); 20 MJ pulse store; planning bands 15–30 / 30–50 / 50–80 MW with the heat routed to the warm ~450 K stationary loop, never directly to the hot blades (Q10; warm-loop area OPEN); field services 0.5–2 MW OPEN; root-calibration margin 71.8 MW (DIAGNOSTIC); closure OPEN (OD-022) | `[forward_defense.power]` values with their row statuses and pure-formula checks in `forward_shield.py`; no geometry, no radiator change |
| Radiators | Three double-sided petals at 120°, BASELINE; the owner accepts the built blade (Q52 option D, 07!A58:A63, 40!A7, A21:A22): 4,978 m² NET one-face hot area per blade at the 0.125 m working seam (4,972–4,984 m² across 0.10–0.15 m; the ~3 m root band and nine seams excluded), 14,935 m² net and 26,882 m² effective, DERIVED; 5,000 m² per blade is a nominal target the deliberately undersized radiator does not reach; 0.9 WORKING view factor; blade mass per sector OPEN; fixed in every mode (no fold, hinge or cant, R1/R8/E1); outside the nozzle plume and strong-field exclusion zones, BASELINE (boundary OPEN) | The canon blade is 182.149 × 30.5 m, 5,555.56 m² gross planform per blade (`radiators.physical_area`, WORKING, 07!D58), aft edge fixed; the drawn hot blade is 172.27 m long, because its front 9.38 m and the joint are the 896 K L2 section, and its aft outer corner is cut (R3); `[radiators.as_built_net_area]` (DERIVED, `radiator_net_area.as_built`) holds its net area at the three seam widths, and `radiators.effective_area` derives from the working one; static blades, identical in every configuration; the only control, `RADIATOR_HEALTH_CTRL`, is display only and never moves geometry or changes an area |
| Blade proportions | Longitudinal thermal blades are the BASELINE production direction; outer radius 37 m and root radius 6.5 m WORKING; equivalent rectangle 30.5 × 182.149 m (aspect 5.972), DERIVED; taper, cant and exact length may stay PROTOTYPE (R4 G5); cant is static only (OPEN) | Built from the equivalent rectangle less the L2 section: 172.27 × 30.5 m per sector; ten bays; 3 m WORKING truss depth; zero cant, one ribbon (PROTOTYPE); the 90 m shield (45 m radius) leaves 8 m beyond the blades and 15 m beyond the 30 m ring outer radius |
| Thermal expansion | Segmented cells, compliant/sliding mounts, expansion loops and a deliberate hot/cold root transition; "do not model the fixed blade as thermally rigid" (R6, MEC-013), BASELINE; no deployment joints (MEC-012); expansion allowance OPEN (OD-007) | AFT-009 (Q12, Q13, Q15, Q16, under Q52 option D; no length or station change): nine 0.125 m non-emitting bay joints at the bay frames (the cells stop at their edges; a bead in each gap; feed and return bellows on the trunks), truss chords continuous; the cells are 5,521.2 m² per blade and their net of the 3 m root band is the as-built 4,978.2 m² (`thermal_geometry.compliance`); root band = the innermost cell row (20 of each blade's 160 cells), still radiating sheet; the one axial datum at the aft root boom, carried by its datum block (dark grey; red only in the inspector's review legend) and two lugs on the root post (Q15); slide blocks (grey; yellow in the legend) on rails of block plus the WORKING 0.20 m local travel at the forward root and stays 2/4/6/8, and two guided shoes across every joint (Q12); feed A and return B on opposite sides of the sheet, each in a protected chase with a U loop beside the aft root post, leaving the hull aft of the mount block (Q16); all PROTOTYPE; actual growth, CTE and the temperature map `known = false`. RAD-DATUM-2026-10-10 (15!A116) keeps the datum and every station PROVISIONALLY and asks for a growth rig: `studies/radiator_expansion.py` ([RADIATOR_EXPANSION_RIG.md](../references/RADIATOR_EXPANSION_RIG.md), DIAGNOSTIC, free strain only) finds that with one guided datum per cassette the 0.20 m shoes have travel to spare but every 0.125 m seam closes at the owner's ~1.5 m equivalent growth (0.149 m per joint; SiC, W, Mo and Nb close too, C/C does not), and that growth accumulating from the aft-root datum overruns the collar for every material but C/C; reported to the owner, no geometry moved. RAD-002-2026-10-10 (15!A122) keeps this geometry WORKING and authorizes a material-led comparison: `studies/radiator_rad002.py` ([RAD002_RADIATOR_OPTIONS.md](../references/RAD002_RADIATOR_OPTIONS.md), alpha(T), 0.025 m PROTOTYPE margin) finds nine 0.175 m seams pass the owner equivalent, SiC and W (0.20 m Mo, 0.25 m Nb, C/C keeps 0.125 m), more cassettes at 0.125 m don't reach the margin up to 13, and the spar front, built at exactly ring A's 1.5 m sweep clearance, loses it to any forward growth unless the front cassette is held at its front edge (joint 9 about 0.25 m) and the truss stays cool; candidate seams are not built |
| Radiator surface | Nano-engineered stack (emissive skin → transition layer → sensor mesh → spreader → structural cell → coolant/heat-pipe network → crawler access), sensed isolatable cells, crawler repair doctrine, variable emissivity only on cooler roots, WORKING; ε 0.95–0.98 an unqualified target with 0.90 kept (OD-023); angular-emission gain OPEN | Metadata in `[radiators.*]` and on `Radiator_0n`; only the root band may carry the variable-emissivity tag; the build and the margin use ε 0.90; no layer thickness or material property is modelled |
| Radiator health display | Operating sequence fixed structure → coolant flow → heat admitted → high-power rejection → post-shutdown cooldown, "geometry remains unchanged; only thermal state and isolated-cell availability change", BASELINE (07!A39); isolatable thermal cells, BASELINE, count unsourced (40!A26); sensor mesh feeds a thermal-health map and repair doctrine detect → isolate/cool → resurface → reheat → recalibrate, WORKING (40!A55, A58); a resurfaced cell is unqualified and derated until requalified, then may return to full rating (Q42, 15!A102, interim derate OPEN); the hot coolant loop has its own state per configuration, independent of thrust, and DOCKED keeps cooling until safe (Q41, 40!A69, 11!E2:E6; flow and loop temperatures OPEN); prototype fault states may be modelled if clearly labelled (15!G29), degraded-mode matrix OPEN (OD-010 / 09!A11, 11!E7) | `RADIATOR_HEALTH_CTRL` (IMPLEMENTATION, normalized 0–1, saved neutral): `thermal_state` steps through the five sequence phases; `cell_isolation`, `cell_resurface` and `cell_requalify` show nested fractions of 480 PROTOTYPE cells (3 × 20 × 8) isolated, resurfaced or requalified in a PROTOTYPE scattered order (stride 77). Per blade, 4 `Radiator_Thermal_Glow_n_k` objects (one per glow step, hot face only, never the root band) and per cell a dark isolated and a pale resurfaced `Radiator_Health_Cell_n_jj_kk[_R]` marker (a requalified cell is back in service and shows neither) hang on the `Radiator_0n` instances, zero planform, saved hidden, with fixed materials shown by 1,944 simple hide drivers (no shader reads driven object colour). PROTOTYPE presets: HIGH_POWER and FIRST_IGNITION high-power rejection, COAST, LOW_THRUST and EVA heat admitted, DOCKED coolant flow; the cooldown step is shown by the control and the timeline. The rig's `radiator_health.fluid_status` gives each configuration's coolant state (`[radiators.coolant_modes]`: circulating, DOCKED circulating until safe) and `sources.cell_qualification` the four cell states. The `RADIATOR_DAMAGED` preview pose (COAST + 10% isolated, 5% resurfaced, 2% requalified) is not a configuration. The available-cell fraction counts healthy and requalified cells only (0.92 in that pose); it is DIAGNOSTIC and never changes an area, emissivity or the margin |
| Radiator placement | Old radial chords/reach/root radius SUPERSEDED; roots 12 m apart remain WORKING; root station, exact axial position OPEN/PROTOTYPE | Aft edge 1.0 m ahead of the thrust-ring forward face (X −166.49 m); hot front X +5.78 m (derived, `RADIATOR_FRONT`), zone front X +60.16 m (`RADIATOR_ZONE_FRONT`); roots at the blade mid-length; stays at bays 2/4/6/8 |
| Aft answers (data only) | Owner answers Q12–Q16, Q22, Q25–Q27, Q36 (S&E `06`, `07`, `15`, `40`; Fiji `25`): N1–N4 map, throat 1.5 m / ~2.4 m, nozzle placement accepted (WORKING, built), channel-loss recovery and vector limits (built as rig behaviour); radiator joints 0.10–0.15 m, travel 0.20 m per station, 3 m root transition; hot, warm and cold rejection regimes with separate loops; field profile, authority, life and dose OPEN. The drive structure answers (Q17–Q21, Q23, Q24, Q34) are built: see Structure, Propulsion and Drive hardware | `[propulsion.*]`, `[radiators.*]` and `[thermal.loops.*]` record these facts and are checked by `validate_aft_answers`; the radiator joints are built (AFT-009, see Thermal expansion); the warm and cold loops have no equipment or credited capacity, only the 18 candidate warm panels (Q38, built PROTOTYPE) that `thermal_loops.py` (AFT-010) screened (below). the as-built net area replaces the Q52 audit: the owner declined lengthening, widening or moving the rings to reach 5,000 m² |
| Power | Two Brayton trains, A/B buses, two habitat motors, BASELINE | Labeled proxy volumes/interfaces; ratings remain unknown |
| Storage | Layered storage and fault-isolated survival reserve, BASELINE; 2 MWh main battery (~800 Wh/kg extrapolation) and 200 kWh / 50 MW pulse bank, WORKING; nine-step black start; survival capacity, endurance and hotel source OPEN | `WF_POWER_STORAGE`: PROTOTYPE main-battery and pulse-bank boxes aft in the aft body (the free bay forward of the reactor shadow, between the aft feed runs and clear of the ISSA power-unit bay and removal paths, WSI-P24; the bank feeds ignition) and two survival-pack boxes in the service zone beside the refuge and airlock (pack 1 moved 0.5 m aft and 0.4 m out, clear of the airlock and dock portal cages, WSI-P27); ride-through markers, `WF_BLACK_START` action; mass stays in the 50 t power/computers item |
| Thrust | Flight 16.18 MN (4.045 MN/nozzle) and structural design load 29.42 MN, DERIVED | Separate rig channels; the structural load is never flight thrust |
| Rotor interface | Active magnetic primary support, serviceable touchdown cartridges, direct hub motor, contactless power/data with an emergency path, essential-only redundant fluid coupling, independent ring-stop locks that carry the high-thrust load and bypass actuators (MEC-011), seven health channels, WORKING; every size, gap, rating, loss, lock geometry, control law and spin-down OPEN | `WF_ROTOR_INTERFACE` (stationary segments, fluid cartridges, retracted ring-stop lock pins with OPEN drive interfaces) plus rotating drum and rings in the ring assets `WF_HABITAT_A`/`_B` (linked by `WF_HABITAT`); PROTOTYPE radii/stack on the 1.90 m spine core (stationary r 0.975 m to drum r 1.475 m, 0.075 m further out than before HUM-001, with unchanged gaps); `ROTOR_n_MECH_CTRL` saved at the vehicle's preset; `WF_RING_STOP_LOCK` / `WF_ROTOR_TOUCHDOWN` actions |
| Crew transfer | Per ring an independently closable stationary-side hatch, a double-boundary despun transfer drum that synchronizes with the ring, and an independently closable rotating-side hatch at each crew tube; routine transfer while the ring spins, controlled ring stop/index/lock as the backup (I5, Q46, MEC-019; BASELINE architecture, drum, seals, sync cycle and hatches OPEN); refuge reachable with the rings rotating or stopped, WORKING; essential routes passable aft-down to 1.5 g, BASELINE (Q47, MEC-020; step and arrest hardware OPEN); route, hatches, seals and pressurization OPEN (OD-002); entrance-first, human-scale route validation, BASELINE workflow (15!A86, 98!A60; HUM-001) | `WF_CREW_TRANSFER` (trunk in the spine bore, spine ports, connectors to airlock/docks/refuge) plus the despun transfer drums (`Drum_j`, the former vestibules, no longer strutted to the rotor) and one crew tube per sector in the ring assets `WF_HABITAT_A`/`_B`: it starts across a running gap from its drum opening with a radial collar, turns in two mitered elbows inside the 13 m body and runs out beside its crew spoke (1.15 m off the rail plane, bracketed to both rails every 4 m) to the sector's overhead hatch at the sector centre, on the ring plane; PROTOTYPE `[crew_transfer]`; one overhead hatch per sector, no end hatches. Each vestibule ends at u −1.30 m, bounded by the lock pins, with a 0.20 m guard band at each end, so each side has a primary and a secondary seal plane (`IF_VESTIBULE_j_SEAL_*`); `WF_VESTIBULE_SEAL_FAULT` isolates the rotor-1 vestibule and stops and locks both rotors on the stop-lock curve. The trunk (X 60.61–101.41 m) is a hollow pressure shell, 0.80 m clear (the 1.6 m docking passage carried on, PROTOTYPE) in the bore of the spine core, opened by equal tees to the primary port's hollow connector (HUM-001 zone 2) and to ring A's single 1.6 m spine port (zone 3). Ring A's vestibule (u −3.60…−1.30 m, X 60.46–62.76 m) is a hollow shell open toward the spine (see Hull and service fittings); ring A's crew tubes are hollow 1.6 m passages (zone 4) that pass through the opened inner hoop onto each sector's overhead hatch (zone 5). Ring B's vestibule (u −2.90…−1.30 m, X 67.16–68.76 m) is hollow too, entered through one 0.90 m spine port, the largest that hub 1's forward withdrawal paths leave room for (zone 3 at ring B). Ring B's crew tubes are hollow 1.6 m passages too, each rising from a 0.90 m neck through a bulkhead 0.175 m above the vestibule wall (zone 4 at ring B). The refuge port is hollow too, 0.90 m clear (the refuge leg); the other connectors are solid proxies, so the route is human-passable from the primary port to the deck of every sector of both rings and into the refuge. Q46 is built (PROTOTYPE, see Hull and service fittings, "Despun transfer"): spine-port gates, drums, drum doors and tube hatches, driven by `CREW_PORT_GATE_CTRL` and `TRANSFER_j_CTRL` (saved despun and closed). Q47 aft-down footing is built (trunk ladder, crew-tube floor ladders, sector thrust steps, drum crawl rails; every size PROTOTYPE, see the thrust review below) |
| Hull | Secondary service casing, BASELINE (14!A2); rings permanently at full size, no stow doors or fairings, hub fairings OPEN, BASELINE | PROTOTYPE lofted shell; the ring bay (X 61.76–72.36 m, the ring sweep) stays open; no door panels, no hub fairings |

The 330 t rotating-system mass (165 t per ring) is a PROVISIONAL reallocation of
existing allowances, not extra vehicle mass; the 180 t water is ~160 t rotating plus
~20 t stationary refuge shell, not additive. Mass items carry the owner's qualitative
regions (`13_MASS_POSITIONS`). The simulation rig keeps the centre of mass, inertia, reaction-mass load, fusion-fuel
load and drive output unknown; the placed mass model (B02 below) works them out as WORKING values beside it. The reactor shadow shield and the magnet/cage support (the nozzle yokes) are unsized,
non-additive suballocations inside the 250 t engine package (P5/P6, 15!A111, 10!A24:A25): their objects carry
`mass_known = false` and an unknown, not zero, centre-of-mass contribution (`[physics.mass_suballocations]`, rig
`mass_properties.suballocations`). **Fuel storage** (TANK-AXIAL, owner brief 2026-11-01, architecture WORKING (owner-approved 2026-11-01, S&E 15 row 244), every dimension PROTOTYPE;
`fuel_storage.py`, `components/storage.py`, `[fuel_storage]`; `references/p1_fuel_loads.json`): the full-return
inventory (³He 4,043 t, D 2,700 t, H2 3,591 t to burn; 10,541 t loaded with reserve and residual) in thirteen straight pressure vessels with axes parallel to X, in one forward farm in the Bow Shield's
shadow, X 76.0–171.1 m (95.1 m long, between the tank deck ahead of ring B and the EYE service sleds). Nine class L vessels (13.5 m insulated
envelope) on an outer ring R 27.75 m and four class M (11.5 m) on an inner ring R 13.5 m, all with 2:1 heads and a 0.30 m wall stack;
`Fuel_Tank_O1–O9_*`, `Fuel_Tank_I1–I4_*`. ³He in six outer vessels, H2 in three outer and two inner, D2 in the opposite inner pair; no
vessel holds two species. The EVA lane (50°) and both docking corridors (195/315°, 3.15 m keep-out) stay open the full length, the
outer vessels keep 0.5 m off the bypass girders (30/150/270°), and the vessels keep a 1.0 m access gap. Capacity over the
need with 3 % ullage, 1.5 % residual and 0.5 % boil-off reserve: ³He −0.1 % (68 m³ short of the full allowance; the mission load itself fits), D2 +6.8 %,
H2 +0.4 %. Each vessel stands aft on 16 insulating CFRP skirt struts (`Fuel_Skirt_*`) from its aft Y-ring to a seat ring on the thrust
deck (`Fuel_Deck_Truss_*`, one radial two-chord truss per vessel from the collar at X 73.91–75.71 m, 1.70 m clear of ring B's
sweep; `Fuel_Deck_Hoop_*`); each outer truss's tip is tied (`Fuel_Deck_Collar_Tie_*`) to the bypass collar's forward hoop, and lacing
between that hoop and the mid hoop (`Fuel_Deck_Ring_Lacing`) makes the two a 5.6 m deep ring girder to the three bypass girders; deck and guide members that meet a vessel end in a
saddle on its skin (`Arch_Tank_Saddles`, `architecture_parts.land_on_tanks`; drawn form only, the structural record keeps the full lines); the forward end slides on two V-links (`Fuel_Fwd_Link_*`, 0.60 m axial travel) to the collar or to a keel
rail at r 20 m (`Fuel_Keel_Rail_*`, `Fuel_Forward_Hoop`, `Fuel_Forward_Ties`). Each vessel drains from its aft apex (the sump under
thrust) through an isolation/metering valve (`Fuel_Outlet_*`, `Fuel_Valve_*`) into its species' ring main on the deck
(`Fuel_Ring_Main_*`); two trunks per species ride out to r 32.5 m, aft along the bypass collar, enter the hull in the slot between the LOW section's front and ring A
(`IF_FUEL_HULL_*`, OPEN) and run along the keel lanes to the four feed run tanks (`Feed_Run_Tank_01–04`, 4 × r 1.4 × 12 m at
X −138.5…−126.5 m, `[physics.fuel_tanks]`; `IF_FUEL_RUN_TANK_*`). Two cryocooler cold boxes per species sit on the deck's aft face
(`Fuel_Cryocooler_*`). Viewport colours: ³He amber, D2 violet, H2 pale blue, dry storage olive. The body bay (from X −123.0 m to the hot blade front)
is the dry store: 54 rectangular containers on racks between the keel lanes (`Dry_Store_*`, 2,419 m³; workshop, spares, cargo).
Loads, sizing and heat leak in "Tank-farm load path (F01)". No fuel mass enters the rig. **Body framing and momentum storage** (`body_equipment.py`, `[body_equipment]`, PROTOTYPE): an internal ring frame
(`Body_Frame_01–08`) in every module gap between the keel rails and the skin; on the two 3 m utility frames (X −86.5, −48.5 m) three radial
beams at the sector bisectors carry six double-gimbal control-moment gyros (`Body_CMG_*`, 1.1 m housings at r 2.9 m), sized so five of
six hold twice the rings' allowed residual momentum (100,770 N·m·s; 20,154 N·m·s each, 6000 rpm, 32 kg·m² rotor). Mass, power, loads
and slew rates are OPEN. No quantitative plume or magnetic exclusion boundary
is sourced. Art Style owns depiction; engineering owns dimensions and operating
constraints.

The old 7 m × 10–12 m habitat cylinder is SUPERSEDED and kept only in provenance
and history.

## One vehicle and presets

`WF_WAYFARER_001.blend` is the only vehicle (`[vehicle]` in the spec). It links every
non-debug subsystem once and is saved at the preset named by
`vehicle.saved_preset` (COAST). Ring planes are X = 64.056 m and X = 70.056 m, ahead
of the LOW radiator section, which ends at X = 60.156 m. `RING_A` is DERIVED (`layout.ring_a_offset_m`,
3.90 m): the 0.25 m spar radius plus the owner's 1.5 m clearance (Q29) plus the 2.15 m
half sweep (half the 4 m frame plus 0.15 m), so it follows the radiator front if the
blade changes. That leaves 1.5 m from ring A's sweep to the radiator spar, 1.70 m
between the rings. The analytic blade envelope and the saved-geometry checks cover this
separation. The initial phases align the two rotors, so bow/aft stills can show
three overlapping sector pairs.

A configuration is a **preset**: its `habitat` state, `radiators = "FIXED"`, and
`controls` (`ring_spin`, `ring_lock`), IMPLEMENTATION values of the rotor controls.
A preset never changes the file; tools pose it in memory on the linked controls
(`pose_configuration`) and the shots pose it locally (`preset = ...`).

| Preset | Drive | Rings | `ring_spin` / `ring_lock` |
| --- | --- | --- | --- |
| COAST | off | ROTATING | 1 / 0 |
| LOW_THRUST (≤ 0.1 g) | active | ROTATING | 1 / 0 |
| EVA | off | ROTATING | 1 / 0 |
| HIGH_POWER (> 0.1 g to 1.5 g) | active | STOPPED_LOCKED | 0 / 1 |
| FIRST_IGNITION | active | STOPPED_LOCKED | 0 / 1 |
| DOCKED | off | STOPPED_LOCKED | 0 / 1 |

- **Rotation:** each `Rotor_n` driver is `phase + rate * (integ * turned + (1 - integ) * spin * (frame - 1))`,
  reading the control's `spin_fraction`, `spin_turned` and `spin_integrated`. Presets are saved and
  posed with `spin_integrated = 0`: frames 1–361 at 24 fps play one 15-second revolution at ±4 rpm,
  every preset starts at the index angle (the phase), and with `spin = 0` the ring stays there. The
  rotor actions and the flight timeline key `spin_integrated = 1` and `spin_turned`, the integral of
  spin (`rotor_interface.spin_turned`, FUT-007), so a spin ramp slows the ring to rest without
  reversing. A ring at rest sits at its index angle: between two rests the integral is scaled to whole
  turns (a display rate, since the spin-down law is OPEN), and a run that starts spinning is counted back
  from its first stop. This is a PROTOTYPE display, not a control law.
- **Sectors:** the six `Sector_j_k` instances sit on the 28 m deck radius at 0°,
  120° and 240° in every preset and never turn relative to their ring; their
  interiors keep the floor radially outward and carry PROTOTYPE aft-bulkhead couch
  blocks; furniture is OPEN (`habitat.interior_orientation`).
- **Ring-stop locks:** retracted stationary pins on the spine at the three
  crew-spoke angles (`Ring_Stop_Lock_j_k`, `IF_RING_STOP_LOCK_j_k_DRIVE`), OPEN
  MEC-011; each lock set carries 2.427 MN per ring at 1.5 g before safety factors
  (DERIVED, `physics.rotor_dynamics`). The pin tip radius must stay inside the
  vestibule-strut sweep (derived limit 1.19 m).
- **Doors:** none. The rotor bay stays open (`hull.rotor_bay.treatment =
  FULL_SIZE_RINGS_NO_DOORS`); hub fairings are OPEN and not modelled.
- **Retirement:** a full build moves the files listed in `RETIRED`
  (`WF_WAYFARER_001_BURN.blend`, `WF_HABITAT_BURN.blend`, `WF_ROTOR_BAY_DOORS.blend`,
  `WF_HABITAT_POD.blend`)
  to their own `milestones/` folder as `<stem>_RETIRED_<UTC>.blend`, only after
  checking that the file is a generated asset with an empty `ART_` collection and
  nothing hand-made; otherwise the build stops and lists the content. Nothing is
  deleted. `inspect` requires the production file set to be exactly the components,
  the subsystems and the one vehicle.

The preset loop in `inspect` poses every buildable preset and checks the rotation
(a quarter turn in 90 frames for ROTATING, none for STOPPED_LOCKED, index angle at
frame 1), the drive state, hull contacts and the sweep coverage.

The endpoint geometry is modeled; the mechanisms between the states are not
solved: hub bearing/motor/coupler sizing and seals (the hub shows labelled
PROTOTYPE proxies only), the ring section, spokes and lock geometry and strike
fittings, the crew route's seals, hatches and tube telescoping.

## Configurations and operating rules

- The **vehicle** is one saved file (`[vehicle]`); there are no realizations.
- A **configuration** is one of the owner's operating tuples (`[configuration.*]`):
  drive (OFF/ACTIVE with `max_accel_g`), habitat state (`ROTATING` or
  `STOPPED_LOCKED`), fixed radiator state, rotor `controls`, `thermal_load` and
  `eye_mode`. DAMAGED is `buildable = false` because it is fault-specific (OD-010)
  and carries no habitat state or controls.
- Radiators never fold. An ACTIVE drive above `habitat.low_thrust_limit` (0.1 g)
  requires STOPPED_LOCKED rings; rotating rings need a positive rpm and stopped
  rings zero.
- `operating_rules.habitat` states the high-thrust rule: rings stopped and locked,
  never retracted (BASELINE, `habitat_mode_thrust`).

**Forward defense** states are kept apart from the configuration tuples (`[forward_defense.presets]`, PROTOTYPE). A preset row carries only the damage and Crown controls; `field_on` and `field_strength` follow `forward_defense.field_states` (Q4, WORKING): the field zone is shown in COAST, LOW_THRUST, HIGH_POWER and FIRST_IGNITION (14!H16) and hidden in EVA and DOCKED. Every preset keeps damage and repair at 0 and the Crown concealed with closed shutters (14!C20). The control is saved neutral (all 0), so the saved file shows no field. The display poses DEFENSE_ENGAGED (COAST + Crown engaged at azimuth 0.125) and SHIELD_DAMAGED (COAST + damage 0.6, repair 0.3) are only for previews. They are never saved and are not configurations. The EYE eyelid controls `eye_shutter_1..4` (0 open, 1 closed) are 0 in every preset (the Eyes observe); the display poses EYE_SHUTTERS_CLOSED (all closed) and EYE_F1_JAMMED (F1 at 0.6) show closure and a jammed lid, and inspect checks that a closed lid blocks its boresight.

**Crown sector states** (S&E 50 AG-008, Eye 45 FD-E04, PROTOTYPE rig): the states now pose the four guns on arms (`front_arms.pose`). `crown_engage` swings the arms out, `crown_prepare` opens the lids of guns that are fully out, `crown_point` turns the heads toward `crown_azimuth`, and `crown_fault` leaves one gun without power, folded by its spring with its lid closed. Display poses: CROWN_PREPARED, CROWN_ENGAGED, CROWN_RECOVERING and CROWN_DEGRADED (gun 1 folded, three left); STOWED is every preset. `forward_shield.crown_pose` names each gun's state, and inspect checks clearances of every arm in every pose. No range, power, heat or effectiveness stands behind these states. The runtime export bakes the head turns per state (`display.states[*].turn`, runtime axes) and the flight viewer applies them; `crown_bay_detail` is the close-up preview view.

**FWD-V2 Eye placement study** (Eye 45 FD-E01..E03, S&E 50 AG-004..AG-007): `eye_placement.py` screens the wells at r 4 (WORKING), 16 and 24 m (STUDY) against the forward structure, and `studies/eye_placement_study.py` renders the variants in memory on the saved vehicle (nothing saved). At r16/r24 the diagonal wells sit on four truss spokes and cross a truss ring and four layer posts, lose the shared mount and leave the hull; at r4 the Lance sits inside each well's clear field. Results and the owner issue register: [references/FWD_V2_EYE_PLACEMENT_2026-10-13.md](../references/FWD_V2_EYE_PLACEMENT_2026-10-13.md). The production layout stays r4.

**Eye layout switch** (`forward_defense.eye_layout`, user 2026-10-14; STUDY). `selected = "r30"` (user 2026-10-29: 2/3 of the 45 m shield radius, the Eyes as far apart as the review allowed; saved) builds the outer r30 layout through the generators; `"r4"` builds the WORKING source layout above, `"r16"` and `"r24"` the earlier study radii. `spec.apply_eye_layout` moves the well centre radius in memory (the r4 value stays as `source_centre_radius_m`), and `forward_shield.truss`, `disruptor_posts` and `sector_ties` return the alternate truss below (members named `Alt_*`, kinds `shield_truss`, `eye_facet_frame`, `eye_raceway`; raceways stop one clearance off the hull, entry OPEN); a sector tie rerouted onto a well collar still counts as its truss-node tie. At r30 the collars sit between truss rings 25 and 35, so no ring is rerouted, and the alternate-truss screen counts spoke ends on the hub ring, the Crown housing and kept rings as anchored. The skin and layer are cut at the cone wells and ports, the shared EYE mount gives way to the per-facet frames, the rig facet anchors follow the well bottoms, and inspection treats the facets as forward structure. At r30 the Eyes are 60 m apart across the array and 42.4 m adjacent (r16: 32 / 22.6 m). The Drive owner rows keep r4 and B_array 8 m WORKING (FD-B07) and will not be updated (user 2026-10-29), so the owner target `eye_wells` (Q3 r ~4 m) is reported unmet as a declared study deviation, never met. The window-cartridge carrier and sled hardware are not built yet (`eye_release_evidence.handoff`).

**EYE shell** (`forward_defense.eye_shell`, user 2026-10-29, PROTOTYPE/ARTISTIC). Each Eye wears one plate of the fractal facing: `EYE_Shell_0j`, a flat-top hexagonal plate (corners on ±Y, the tiling's orientation) of the facing plate side round the round well, 0.015 m proud of the local face and 0.08 m into the skin, and the disruptor-layer port is the same hexagon. The round well, window and 2.5 m aperture stay inside. The port's inscribed circle keeps the 2.25 m outer-port radius (FD-A04), so the facing plate side went from 2.4 to 2.6 m (apothem 2.252 m); clearances to posts, other ports, the Lance hole, the Crown housing and the collar radius (now 2.85 m) use the hexagon's corner radius. The fractal pattern's EYE keep-out is that hexagon plus the plate gap, so the shell reads as a neighbouring plate.

**Bumper facing and EYE well hardware** (used by the EYE well layouts; with the EYE turrets the closed plates of `forward_shield.front_plates` replace this facing) (FSE, owner brief 2026-11-02; `[forward_shield.bumper_facing]`, `[forward_shield.eye_hardware]`, PROTOTYPE; `forward_shield.bumper_plates` and neighbours, `eye_hardware_screen` in `validate`). The fractal facing is real geometry on the disruptor layer: 242 replaceable bumper plates of one size, whole cells of the facing tiling (2.875 m side, 0.08 m gap, one on the axis, so the shader's gaps and the plate edges coincide; owner 2026-11-02: one plate size, a continuous pattern), 0.06 m display thickness with a 0.10 m bevel, grouped per Crown sector as `Bumper_Plates_01–12` (plate lattice ids kept). The plates take the `DisruptorLayer` (fractal) material; the continuous layer under them becomes the plain `DisruptorBacking` and stays whole behind every seam, so no line of sight opens through the stack (a ray through a gap needs 53° incidence to reach the layer at a plate foot against a 5° design arrival cone; open fraction unchanged; plate thermal growth 21 mm of the 80 mm gap over 200 K). Each plate hangs on three tri-clamps (`Bumper_Clamps`, 276, every other corner) and carries a grapple socket at its centre (`Bumper_Sockets`) for the Bow Shield crawler or EVA crew. Each Eye fills one cell of the tiling (`forward_defense.eye_shell.snap_to_facing`: the cell nearest the r30 quadrant point, (±21.56, ±22.41) m, r 31.1 m at ±46.1°, a mirror set 43.1 × 44.8 m; the alternate truss keeps its spoke end nodes and bends the replacement spokes ≤ 1.1° onto the well), so its six neighbours are whole plates and the pattern runs on unbroken; the Lance hole and the Crown port frames sit in plain closeout fields (whole cells within 0.35 m left out). The rim carries 36 `Rim_Guard_nn` segments (r 44.0–45.0 m) that wrap the layer's outer edge aft by 0.20 m, and each Crown layer port a raised `Crown_Port_Frame_nn` outside the carriage footprint. Per EYE well: the cell's frame `EYE_Port_Coaming_0j`, flush with the port edge (port radius unchanged, FD-A04), bevelled at 30° (below the steepest ray leaving the port, 33.7°) up to plate height and flat out to the neighbours' plate gap; two armoured port lids `EYE_Lid_0j_A/B` one clearance aft of the layer that part tangentially and close with the eyelids on `eye_shutter_j` (owner 2026-11-02: the opening closes; closed they cover the port's corner circle plus 0.05 m with a 0.05 m lap seam); two `EYE_Shutter_Rail_0j_P/N` along the whole eyelid travel 0.08 m outside the leaves, on the EYE shell, and an `EYE_Shutter_Drive_0j_A/B` housing at each end, all outside the well's unvignetted cone and under the layer; three knife-edge `EYE_Baffle_0j_k` vanes at 0.4/0.6/0.8 of the well depth, 0.03 m outside the unvignetted cone; and an `EYE_Cartridge_Ring_0j` retaining the 1.35 m window cartridge out to the wall, its edge on the unvignetted cone. Material, thickness, areal mass, erosion life, clamp and drive loads stay OPEN; no impact rating comes with this geometry. **EYE dust lances** (owner 2026-11-02, `[forward_shield.eye_lances]`, PROTOTYPE; `eye_lances`, `eye_lance_screen` in `validate`): the six facing cells round each EYE cell are `EYE_Lance_Panels_0j`, the same plates and pattern with a hexagonal base housing (`EYE_Lance_Housings_0j`, with a fold cradle) in place of the grapple socket; each housing carries one short Dust Lance on a hinge frame `EYE_Lance_Frame_0j_k`: mast `EYE_Lance_0j_k` (r 0.14 → 0.09 m, 2.05 m) with a field coil ring near its top and a 0.35 m sacrificial tip cartridge `EYE_Lance_Tip_0j_k` carrying an impact-plasma dust counter, tip 2.7 m above the plate. The six coils fence the port with a field that cancels on the EYE axis and turns charged and ionized matter (interstellar plasma, impact-vapour plasma off the plates) away from the port; neutral dust is not diverted (Eye 40!A22) and stays the plates', layer's and lid's job; field, coil and power OPEN (OD-018). The frames fold each lance outward over its own panel when `field_on` is 0 (DOCKED, EVA); deployed, folding and folded, every lance stays outside every well's unvignetted cone (worst 1.71 m).

**FWD-V2 alternate truss for an outer Eye** (owner answers 2026-10-13: Eye 45 FD-A01/A02, S&E 50 AG-A01/A02, 15 FWD-V2-EYE; STUDY, in memory). `eye_truss_study.py` builds the reversible r16 (and r24 comparison) truss the owner selected: each diagonal spoke stops one collar radius before its well and bifurcates into a two-chord collar round the well (centreline radius 2.5 m: the 2.25 m outer port plus the post radius and the shared clearance), with verticals every 90° and the outer spoke resuming beyond it; the truss ring the wells cross (15 m at r16, 25 m at r24) ends on the collars, which carry it through; the four layer posts inside a port move to the collar's radial nodes (clear of the tangential eyelids); the two sector ties that landed on a replaced spoke node move to the collar node of the same ring. The 12-spoke pattern and the Crown bays are untouched. FD-A02: a per-facet backing plate with four struts to collar nodes replaces the shared mount, and a 0.4 m raceway envelope runs from each plate aft out of the truss and inward on the aft face, 1.0 m beside its spoke on the side away from the nearer keel, to the body hull. The screen checks clearances to the wells and facet stacks, the ports, the open eyelids and the structure, one connected structure, no member removed without replacement, member lengths by role (linear mass OPEN), and the window-cartridge service path: a well-wall hatch between two collar verticals, 7.15 m sideways at the window station, then aft out of the truss to the crawler (hatch, seal and latch OPEN; FLIGHT_EVA HOLD). Every size is PROTOTYPE; FEA, stiffness, optical stability, impact rating and frame mass are OPEN. `studies/eye_placement_study.py --alt-truss` renders it, and `studies/eye_truss_plan.py` draws the exact plan sheet (r4 / r16 / r24) with `alternate.md`.

**FWD-V2 Eye geometry-release evidence** (Eye 45 FD-A06 G, S&E 50 AG-A04/A05; STUDY, in memory). `eye_release_evidence.py` (contract `WF_EYE_RELEASE_EVIDENCE` v1) gathers the owner's evidence list for r4 / r16 / r24: one collision table (structure, eyelids through their whole travel against skin, layer, posts and the other wells, Crown, Lance, the cartridge path), a ray trace of the protected field of F1 (43 aperture points, theta 0–60°, through the well, the eyelids in the pose, the layer and its 2.25 m port, the posts, the Lance and all twelve Crown carriages at full engagement; the four facets are equivalent under the layout's 90° symmetry), the window-cartridge service path per facet out of the well wall, aft out of the truss and under the aft face to the body hull, the Bow Shield crawler's approach to that path from its DS-10 track (`crawler_approach`: closest track-to-path gap, the rim gap left after the crawler's half envelope, the cartridge's clearance to the DS-10 hardware, the DS-15 arm base distance), the cartridge hand-off the owner selected (`handoff`, OWN-EYE-H1..H4: well-wall carrier, truss aft-face station, captured raceway sled towed by a crawler; per facet the carrier stroke, the ~95° turn at the station, sled margin, tow and neighbouring-track recovery gaps and the Crown bays to lock; a positive-support sequence in which every hand-over overlaps; r4 as the hub-interior candidate), the mass sensitivity as lengths and break-even linear masses (every linear mass OPEN), and a known/unknown manifest. The field is geometric only (EYE FOV OPEN) and, reversed, the window's directional exposure (impact rating OPEN). On the cone (study wells) the eyelid frame lies on the local face (`eye_shutters` tilt, 0 in the flat hub), so the leaves keep their gap to the skin. `studies/eye_release_sheets.py` draws the section, the field maps, the pose sheet and `evidence.md`.

**Eye cartridge service hardware** (H02, PROTOTYPE, built at r30; `eye_release_evidence.service_hardware`, `WF_FORWARD_SHIELD`
`Eye_Service_F1–F4_*`, kind `eye_service`): per facet the carrier guide from 0.6 m outside the well-wall hatch aft to the truss aft
face, the hand-off station (a clamp frame across the path), the raceway sled (r 1.4 m annular frame, 0.15 m deep) parked there, two
captured sled rails 1.2 m either side of the 19.1 m aft leg and the hull-side service station at r 8 m. The in-well carrier and hatch,
rail supports, mass, tow load, latches and the swap safe state are not modelled (OPEN).

**Radiators** are fixed: `WF_THERMAL` has no hinge, action or radiator articulation control;
its only control is the display-only `RADIATOR_HEALTH_CTRL` and its only drivers are the overlay
hide drivers. The blade matrices are identical in every preset and control state. EVA and DOCKED do not fold, stow or cant them.
The slide mounts, joints and loops stand for thermal strain only; nothing moves in any preset.

**Rough interiors** are three components, `WF_INTERIOR_HABITATION`,
`WF_INTERIOR_WORK` and `WF_INTERIOR_GARDEN`, one per owner function. The
habitat recipe links the matching one into each sector as `Interior_j_k`, in the
sector frame (origin on the centreline at the deck, +X axial with the aft bulkhead
at −X, +Y radially outward), so it spins with the ring. The deck is at r 28 m and
the overhead panel hangs under the 0.05 m skin at r 25.1 m (2.90 m headroom);
deck-to-overhead (r 25–28 m) is 57.9 m³ and holds the owner's 40 m³ usable. Zones line
a 0.9 m centre aisle between the radial side walls. The OPEN overhead hatch sits at the
sector centre, 1.15 m to the side of the crew spoke (HUM-001 zone 4), over a 1.0 m
landing well on side −1 that opens onto the aisle (zone 5).

HABITATION is a human-scale whitebox (HUM-001 zone 6, IND-001 2.2; `sector_whitebox.py`,
`[sector_whitebox]`). Its blocks are envelopes, and the generator draws them as furniture:
- Six berths lie along the spin axis on side +1, in two columns of three, 2.0 m long with
  0.70 m clear over the platform. Rolling over in them turns the head about an axis
  parallel to the spin, so at 4.0 rpm it causes no cross-coupled (Coriolis) stimulus.
- The inner column opens on the aisle. The outer column opens at its aft end onto a
  0.75 m sub-aisle, which is also the couches' free strip.
- Aft down, a sleeper in the inner column stands on its closed aft end, one in the outer
  column on a 0.15 m footboard across the open aft end.
- The top platforms are 1.92 m up. Each column climbs on the lower platforms' edges and a
  0.30 m rung recessed 0.04 m into the near end of each lower berth's opening (the foot
  end, or the aisle side of the outer column's end opening), halfway between the
  platforms: steps of 0.30–0.41 m. A grab bar beside the rungs runs up every berth of the
  column. Nothing enters the aisle or the sub-aisle.
- Two burn couches, 0.74 m wide (room for a pressurized IVA suit) and 0.45 m deep, stand
  on the aft bulkhead with 0.30 m free in front. In coast the occupant stands in a couch,
  back to the bulkhead; under major thrust the same couch holds them supine. Personal
  lockers stand beside the couches.
- Each couch is the FX-C1 acceleration couch (`[acceleration_couch]`, PROTOTYPE, from the
  FORTRESS couch study), shaped round a body of 1.55 to 1.95 m (Drillis and Contini
  proportions, ESTIMATE): a gel-lined shell on a yoke riding on the bulkhead, a head cradle
  with bolsters that adjusts 0.16 m along the back, a side stick and keys on each armrest
  console, a five-point harness, a legrest on telescoping struts and a clip-on display
  arch. The model shows it stowed for coast, wholly inside its block: the legrest flat as
  the lower backrest, the sticks folded, the arch in the locker. A standing occupant
  clears every part. For a burn the couch rides headward on its yoke by 0.06 to 0.29 m
  (with stature), the thighs rise 20 degrees with the shins level and the feet on a 45
  degree plate, and the arch clips on 0.28 m in front of the eyes. The deployed couch
  reaches 0.29 m into its own free strip, inside the CIRC-001 passage band, and leaves
  0.46 m of the 0.75 m passage: enough to sidestep along the berths, not to carry a
  litter. The tallest occupant's head rises 0.16 m above the block, into free space
  (`python3 src/wayfarer/acceleration_couch.py`).
- Under thrust the aft wall is the floor. The 1.02 m strip between the two couches is the
  standing and working floor; a medic reaches a couched patient from the inner side and
  from the 0.74 m of free space at the head end.
- Casualty access and evacuation (issue #6 refinement, every rule PROTOTYPE; screen
  `access()` in `acceleration_couch.py`). The deployed couch narrows the passage band only
  while that band is a walking floor, so the couch's poses are tied to the ring state:
  - Poses: stowed (the coast geometry; the occupant stands in spin, lies flat in 0 g and
    under thrust), recline (burn pose with the arch unclipped: recovery and care in the
    couch) and burn (arch on). An occupied couch returns to stowed in 6 s from recline and
    16 s from burn (`RELEASE_S`, ESTIMATE: arch clips 10 s, legrest and yoke slide 6 s) on its damped
    drive or on a lever at the foot end that an attendant works; the drive is downhill or
    gravity-neutral in every state, so nothing has to be lifted.
  - Spin (coast, LOW_THRUST to 0.1 g): couches stay stowed. Deployment is interlocked to
    the ring-stop locks (08!A47, MEC-011), so a burn warning straps crew in standing and
    the couches deploy only after the lock, in 0 g. An empty stowed couch leaves the full
    0.75 m passage (litter, walking and the 0.70 m suited envelope pass); with its
    occupant standing in it 0.60 m (litter and walking pass).
  - 0 g (drive off, rings locked, before thrust and after shutdown): casualties move here.
    A deployed couch leaves 0.46 m; stowing the casualty's couch and any couch on the
    litter's way (16 s each) gives back 0.60 m or more, so the litter goes out through
    the sector door to the D02 corridor route. The way over the hatch, tubes and trunk to
    the refuge stays the open ACCESS-005 casualty chain (below). Spin-up waits until no nonambulant casualty is in a couch: a strapped casualty
    in a stowed couch would stand at 0.5 g. Recovering crew stay reclined through the
    spin-up (0.51 m left: sidestep only), and any of them can be stowed in 6 s when a
    litter or a walker needs the band.
  - Sustained thrust (up to 1.5 g, [habitat.thrust_movement]): crew may unstrap, step out
    on the inner side and stand, kneel and walk on the 1.02 × 2.9 m floor strip (walking,
    litter and suited envelope pass); the deployed couches stand beside it, not over it.
    The sector exit is the Q47 step below the overhead hatch, reached along the head end
    of couch 2: the climber stays 0.48 m (suited 0.42 m) clear of that couch's burn parts
    and occupant, and the approach is 0.73 m wide for occupants up to 1.80 m, 0.70 m at
    1.85 m and 0.60 m at 1.95 m. Rule: the hatch-side couch takes occupants up to 1.85 m,
    so a suited crew member always reaches the step. A medic reaches any couch from the
    floor strip or from another sector over the Q47 route. A nonambulant casualty is
    restrained and treated in the couch (owner 2026-10-17, 15!A197:A199) and leaves it
    only after a thrust reduction.
  - Thrust reduction: to 1.5 g or less so a medic may move (the end of a surge or hard
    manoeuvre, or a commanded throttle-back), to 0 g (drive off on the 1.4 s shutdown
    ramp, rings stay locked) to move a casualty; definitive care follows after spin-up at
    the treatment couch or the Garden care couch over the D02 route. Above 1.5 g (the
    ship envelope is 1.5 g; higher loads are the couch study's crew-capability levels or
    an off-nominal peak) nobody moves: the couch's monitoring, bladders and trim carry the
    casualty until the load drops. The trigger and the hold time stay with the owner
    (HOLD).
  - Limits: the couch rule above is a seating rule, not geometry. Litter evacuation under
    thrust, the thrust-reduction procedure and floor-level hygiene: burn care below.
- Burn care with aft down (issue #18, `burn_care.py`, `[burn_care]`, every value PROTOTYPE or
  ESTIMATE; screen `python3 src/wayfarer/burn_care.py` -> `references/p1_burn_care.json`):
  - Carrier: a wrap litter (SKED type, HDPE skin, rolls to 0.25 x 0.95 m in the couch-2
    locker) round a vacuum mattress, 2.10 x 0.55 x 0.28 m and 14 kg with the casualty strapped
    in; it is dragged on its skin and hoisted on a line. Folded at the hips (not for a spinal
    casualty) its longer link is 1.08 m. Per sector a 9:1 haul kit (3:1 on 3:1, 9 kg); per ring a
    battery rope capstan (2.5 kN, 0.2 m/s, 12 kg) that the medic brings. Anchors: the landing
    ladder stiles across the hatch, the floor-ladder stiles, the drum crawl rail, the trunk
    ladder; each needs four times its line load (up to 6.7 kN), ratings OPEN.
  - Sector exit: the hatch-side couch is stowed and becomes a platform 0.55 m off the floor;
    the litter lies on it in a band 0.55 m wide offset 0.33 m from the hatch axis toward the
    aisle (0.03 m clear of the Q47 step ladder's stile), and is hauled head first across the
    0.90 m between the couch's head end and the overhead wall onto the sill (1.17 m up for
    that band, slope 34.5 degrees, 1.01 m still bearing on the couch; 0.17 m aperture margin).
  - Route to the refuge at 1.5 g: the spine-port sectors (A1, B2) go out of their own hatch,
    along the run, up the 53 and 20 degree legs, straight across the drum and through the spine
    port into the trunk, up it to the refuge port; every bend screened in its plane as a
    0.28 m thick plank on the inner corner. Least margin 0.069 m (the 0.90 m refuge port, and
    ring B's 0.90 m neck and port). The other sectors go along the CIRC-001 corridor to the
    spine-port sector: both couches of each sector crossed are stowed, so the couch and locker
    tops are one platform level with the side door's sill; the litter turns on it, slides
    through the 0.75 m high door and is dragged along the corridor's aft wall (a 0.90 m high
    tunnel with aft down; the corridor floor 0.075 m below the sill). Through the drum instead,
    ring A's other sectors pass only as COMPOUND (out-of-plane turns, 3D sweep OPEN) and ring
    B's fail at the 0.90 m neck for a rigid litter. With a rescuer climbing beside the litter in
    the trunk 0.76 m stays between them.
  - Loads at 1.5 g (casualty 100 kg + litter): lift 1,677 N, drag 419 N (skin friction 0.25),
    sill incline 1,295 N. Two rescuers give 400 N pulling: every drag and lift needs the capstan
    (one operator, one guide) or three rescuers on the 9:1 kit. Couch to refuge with the
    capstan: 16-17 min from a spine-port sector, 28-29 min along the corridor (24-54 min by
    hand). Vertical in the trunk: 127 s on ring A (13.3 m), 93 s on ring B (6.6 m) with the
    capstan; 346 s and 173 s on the kit.
  - Suited casualties: no route (the suited envelope fails the hatch band, the 0.90 m ports and
    the 0.75 m doors); stabilize in place or de-suit first, as 15!A221.
  - Procedure (the PROTOTYPE answer to the owner HOLD of 15!A197:A199, accepted as PROTOTYPE by
    the author 2026-12-06, inside its rule that a
    nonambulant casualty is restrained and treated in the couch and moves only after a safe
    thrust reduction). Classes C1 critical (intervention in 5 min, definitive care in 1 h),
    C2 urgent (30 min, 6 h), C3 delayed (4 h, 24 h), C4 minor (24 h, 72 h). Help with aft down:
    the sector partner in 43 s, the ring's medic over the Q47 route in 4.2 min (5.5 min from
    the other ring). Triggers: up to 1.5 g with a reduction available, C1 and C2 request 0 g as
    soon as packaged and reach the Garden care couch over the D02 corridor in 11 min; C3 and
    C4 wait for the next 0 g window (at the latest 23.8 h and 71.8 h after injury). Above 1.5 g
    (the couch study's crew levels, Fortress-F, conditional) nobody moves and C1 and C2 request
    a reduction to 1.5 g at once (hold at most 61 s: 60 s command decision and the 1.4 s ramp).
    Outcomes: verified rescue wherever a reduction is available, except C1 above 1.5 g, which is
    stabilized in place by the partner (the medic 12 s late). Residual risk where no reduction
    is possible: C1 and C2 through a 6 h committed manoeuvre (definitive care late), C1 through
    a 3 g hour or a 6 g ten minutes, C2 through a 3 g hour. Refuge transfer under thrust (the
    refuge ordered, no reduction): ring B verified for every class; ring A passes the screen for
    C2 to C4 but stays under the owner row 15!A221 (FAIL comparator; the author kept it
    2026-12-06), and C1 hangs 127 s head down against a 120 s limit.
  - Thrust hygiene station (`Thrust_Hygiene`, every sector): a 0.35 m cabinet on the aft
    bulkhead over the couch-2 lockers on the hatch side beyond the Q47 step (0.08 m clear of
    its stile), 2.10-2.50 m up in spin (above the 2.10 m walking headroom), a floor-standing
    seat 0.45 m high with aft down: a vacuum commode under the lid (urine to the sector's
    wastewater line, faeces in sealed canisters, 18 uses per sector over the 7.55-day First
    Ignition burn against two canisters of 30), no-rinse wash and wipes, a grab bar on its aisle
    face and a privacy curtain to the overhead wall. The user sits facing the overhead wall with
    0.40 m of legroom and 1.85 m (habitation) to 2.85 m of headroom; the 0.74 m walk from the
    floor strip to the hatch step stays clear. The forward hygiene compartment serves spin and
    0 g.
  - Burn day (the sustained-burn study's day, placed in the sector): 8 h sleep in the reclined
    couch, 8 h watch in the couch with a stand break every 2 h, 2 h maintenance on the floor
    strip and the Q47 routes, 6 h meals, hygiene and exercise on the strip, at the hygiene
    station and half reclined; 8.7 h a day off the couch, never more than 2 h in it awake.
    Rations and drink bags in the personal lockers. Routine-movement g-bands (the PROTOTYPE answer
    to the OPEN `nonessential_movement_g_bands`): up to 0.5 g free movement and visits between
    sectors (First Ignition days 0.5-2.5, the rings lock at day 0.5), to 1.0 g between sectors
    only for duty, to 1.25 g in the sector only, to 1.5 g natural crew keep to the couch except
    breaks, hygiene and care (natural sustainable 1.25 G, sustained-burn study).
- Every couch, in every sector, has a five-point harness and a burn-go console on each
  armrest, under the hand of an arm hanging at the side (0.30 m from the shoulder). Aft down at up to 1.5 g, the arms lie on the armrests
  and work the consoles without lifting against the load (11!A9:J18; Q48(c)).
- The 1.0 × 2.1 m hygiene compartment stands forward of the landing well, with a shelf
  over it.
- 12A SP-22 (six berths per ring), SP-23 and SP-32 fit in 21.6 of the 40 m³. SP-28 (quiet
  retreat) and SP-30 (laundry) don't.

LIFE_SUPPORT_GARDEN_COMMON is a human-scale whitebox too (HUM-001 zone 7, IND-001 2.3):
- The couches and lockers are HABITATION's.
- A booth for six (rated 12 over two rings) stands on side +1, entered from the couch
  strip. Its benches run along the spin axis, so diners face tangentially and nod about an
  axis parallel to the spin.
- A 0.50 m Garden rack on the aisle screens the booth: four closed tray levels 0.45 m
  apart above a reservoir, 2.2 m³ of rack and 4 m² of trays. The gardener faces it
  tangentially and reaches the top tray without steps. Aft down, the trays' contents run
  to their aft ends, so the trays are closed and partitioned.
- The life-support service bay (12A SP-15, with the Garden service SP-44) stands on the
  forward bulkhead of side −1, 0.50 m deep, served from a 0.60 m strip beside the landing
  well. A worker reaches 1.82 m without steps and faces axially.
- The owner's Q50 answer (15!A105, 12!A7, 12!A28): the 80 m³ is the usable volume of the two
  life-support/Garden/common sectors, not planting volume, and the first racks are 4 m² of
  trays per ring (8 m²), as built. Every tray has pull-out slides (two rails and a recessed
  handle; `garden_pull_m` 0.35 m of travel toward the aisle, saved in), so the back of the top
  tray is in reach. The optional later expansion into spare lab space is a display state:
  `GARDEN_EXPANSION_CTRL['expansion']` (0 saved) shows two lit tray tiers (0.92 m²) on the lab
  bench of the work sector, between the bench top and the shelf. No berth, couch or common
  room is converted (15!H105, G106), and no growing area is credited.

WORK_MEDICAL_OPS is a human-scale whitebox too (HUM-001 zone 8, IND-001 2.4):
- The couches and lockers are HABITATION's; with their harnesses and consoles, the two
  couches are the burn station.
- The treatment couch (12A SP-33) lies along the spin axis on side +1, on the aisle:
  2.0 × 0.70 m at 0.80 m, feet aft on a foot plate. The medic works from the aisle,
  facing tangentially. Aft down, a patient on it would stand on the foot plate rather
  than lie chest-to-back, so patients move to a burn couch before a burn.
- Three seated operations stations (SP-39 to SP-41) run along the outer wall behind it,
  entered from the couch strip; operators face tangentially. Medical stowage hangs over
  their displays. Each display stands 0.30 m behind the desk's front edge, 0.60 m from the
  seated operator's eye. The fit-out makes the first station Seraph's post (below), so two
  seated stations per ring are for people and the review operator sits at the second.
- Forward of the landing well on side −1, the lab bench (SP-37) stands on the aisle and
  the workbench (SP-35, with fabrication SP-36) behind a 0.60 m strip off the well. Both
  are 0.95 m high and at most 0.70 m deep; bench workers face tangentially.
- SP-38 fits in the lab or workshop. The closable isolation/recovery berth (SP-34)
  doesn't fit.

The interiors carry 12 berths (two habitation sectors of six)
and 12 aft-facing burn couches against the bulkhead (six sectors of two): rated
occupancy 12, six aboard in the tale. A shot can
link only `WF_HABITAT`, or one sector shell and one interior; shot-local changes go
in library overrides inside the shot.

## Simulation rig

- 42 `WF_SIM_*` anchor empties in the vehicle, with the same frames and sourced
  quantities in `data/simulations/wf_sim_rig.json` (contract version 19), including the
  shield face, the Dust Lance tip, the field zone and the 12 Crown sectors. Anchors
  reference the `IF_*` interfaces, and inspect verifies they coincide.
- The contract separates `flight_thrust` (16.18 MN) from `structural_design_load`
  (29.42 MN). It exports the vehicle and its presets, each configuration's habitat state,
  controls, acceleration limit, thermal load and EYE mode, the low-thrust gravity tilt (11.29°), a `habitat.rings` section (sourced radii and
  occupancy, DERIVED loads, PROTOTYPE frame, sectors, spokes and lock angles), and sections for power
  (survival power is never a restart source), the rotor interface (with the
  `WF_VESTIBULE_SEAL_FAULT` action), the crew transfer route, the docking standard,
  clear passage and capture ring of each port, the refuge shell's water equivalent, `forward_defense` (stations, per-preset control values, Crown
  inputs and power rows with their statuses, the PROTOTYPE engaged envelope
  diameter, 86.706 m (no radial travel), the disruptor layers, sector keels and ties, and the field-zone display metrics) and `radiator_health` (control, sequence steps, PROTOTYPE presets and
  fault order, owner sources with statuses, diagnostics per preset and pose, and the
  unchanged physical area, emissivity and temperature). Its `flight_timeline` section names the First Ignition timeline file with
  its sha256, phases, marks, control bindings and unknown inputs (below).
- Centre of mass, vehicle inertia, mass distribution and drive outputs stay
  `known = false`; no centre-of-mass object is ever placed.
- Massless proxies (`WF_SIMPROXY_*`, nine) hang from the
  anchors: the body envelope, the fixed shield disc and the Dust Lance, the three radiator plates (fixed, anchored at the midpoint of the `IF_RAD_n_ROOT` pair), a ring-sweep keep-out per ring (`WF_SIMPROXY_RING_n_SWEEP`, r 6.5–30 m, ±2.15 m, ROTATING presets) and the hypothetical 15°
  plume keep-out (50 m display reach aft of the exit plane), a study case rather than canon. They are saved hidden;
  `preview.py --sim-proxies show` renders them as wire cages.

## First Ignition timeline

`flight_timeline.py` writes `data/simulations/wf_first_ignition_timeline.json` from `[flight_timeline]` (FUT-004), and the build rewrites it with
the rig. It is data for the flight animation; it changes no geometry.
- **Phases** (PROTOTYPE order, 1739 frames at 24 fps): the induction's three steps, taken from `[induction].sequence` (board docked, the
  visiting craft undocks and the rings spin up, the COAST tour), then the conditioned coast with the coolant loop online, spin-down, stop
  and lock, drive start, the burn, drive shutdown, then unlock and the paired spin-up while the hot blades keep cooling, and coast. The
  ordering follows 08!A47, MEC-011, 11!J4, 07!A39 and Q53 (15!A100, 20!A25:A27, 08!H47): no wait for ambient blade temperature, and no
  radiator cell-loss onset, time or fraction is shown (the failure clock is OPEN, OD-028).
- **Durations:** only the burn (IMPORTED: the 900 rows of the sheet-computed route, 652,166.89 s = 7.5482279 d, 1 frame = 725.436 s) and
  the spin-up (SOURCED, 1800 s, 08!C27) have one. Every other phase is NOT TO SCALE and carries no seconds: spin-down (MEC-010, S6), stop-lock and unlock
  (MEC-011), drive start and stop (S7, OD-009), cooldown (S4).
- **Channels:** each is a control property bound to the vehicle control that shows it (both `ROTOR_n_MECH_CTRL` take the same keys,
  `DRIVE_MANIFOLD_CTRL`, `FORWARD_DEFENSE_CTRL`, `RADIATOR_HEALTH_CTRL`) or a label (configuration, EYE mode, kinematics), keyed as
  `[frame, value, interp]`. The rotor and drive keys re-time `WF_RING_STOP_LOCK`, `WF_DRIVE_STARTUP` and `WF_DRIVE_SHUTDOWN`, and the ring turn integrates the spin (FUT-007, `rotor.spin_turned`); the
  forward-defense, radiator and EYE states follow the configuration a phase shows. Each channel carries its class: SOURCED (the
  kinematics, as imported), DERIVED (the display throttle a / 1.5 g) or PRESENTATION (switching instants and curves).
- **Kinematics** come from the sheet-computed route, never from a Claude formula (NAV-027, 26_BLENDER_CONTRACT C-001):
  `tools/route_import.py` (`workflow.py route-import`) copies 23_ROUTE_FRAMES with 22, 24 and 25 from the capture the `route_frames`
  source record names into `data/simulations/wf_route_v1.json` (scenario WAYFARER_001_IGNITION_V1, DIAGNOSTIC_1D_FIRST_IGNITION), and refuses
  unless 25_ROUTE_VALIDATION rows 2:13 all PASS (C-009). The burn plays one route row per frame, linear between rows (C-010): acceleration,
  speed, traveled distance and mission time are the row's columns. Before ignition they are zero, after it the speed holds; the distance
  after the burn is only a lower bound, because the coast time is OPEN. The timeline stays at the project's 24 fps, so the 900 rows play in
  37.5 s rather than the route's 30 s; mission time is unaffected (22!B17). The distance is traveled displacement along local +X, not a
  heliocentric distance (22!A36). `first_ignition.result` remains only the spec's cross-check of the sourced 20_FIRST_IGNITION values.
- **Flight frames** (FRM-002-2026-10-10, 15!A125, 98!A91, 26 C-017/C-018, WORKFLOW LOCKED / CHANNEL NUMERICS OPEN; refines
  FLIGHT-FRAMES 15!A117): Sheets alone computes and releases the non-trajectory states, as two products. `tools/frames_import.py`
  (`workflow.py frames-import`) declares 12 time-tagged continuous channels (S1–S4 mass, propellant, mass flow and thrust; reactor and
  nozzle power; hot, warm and cold loop heat; S6 measured spin per ring; S7 bus power) and two phase/event streams (OD-010 degraded-mode
  phases, OD-028 radiator-failure events) in `data/simulations/wf_flight_frames_v1.json`. A continuous table has field names in row 1, units in
  row 2, then owner samples with mission_t_s, scenario_id and scenario_version, status, source, the owner's validation and a frame only
  where the sample falls on a 23_ROUTE_FRAMES frame; a phase or event table has its id and start/end (or event) mission_t_s, and an empty
  time stays untimed. Everything is UNKNOWN with null values until Sheets releases its table; a released table is copied as stored and
  refused on any import-fidelity failure. `flight_timeline.bind_frames()` adds a `frames.*` channel per declared channel and stream: a
  released channel keys only its frame-matched samples (null on the next unsampled frame, nothing resampled onto the 24/30 fps frames),
  a stream carries its rows unkeyed; it marks each channel's authority (presentation or sheet-import) and the presentation channels that
  stand for them. The first owner release is planned as the mass, propellant and thrust working scenario (15!I125).
- **Checks** (`flight_timeline.validate`, run with the spec): the rotor display rules at every frame, the rings stopped and locked whenever
  the drive shows output or the ship accelerates, high-power rejection whenever the drive runs, the 07!A39 step order, and no seconds on a
  phase without a sourced duration. Marks `TL_*` (induction, coast start, locked, mid-burn, burn end, cooldown during the spin-up, coast end) name
  preview frames: `preview.py --state TL_*` poses the saved vehicle in memory with the timeline's control values at the mark and
  labels the still with the kinematics, the shown states, their classes and the time compression. Inspect checks every mark on the
  saved vehicle: the file is current, the rotor rules hold and each ring sits at its integrated turn (at its index angle when at rest), the drive drivers
  and exhaust run, the radiator and forward-defense displays match the sample, and the blades stay fixed.
- **Flight shot** (FUT-006): `shots/build_flight.py` writes `shots/SH_FIRST_IGNITION_FLIGHT.blend`. It links the saved vehicle by
  relative path through a fully editable library-override hierarchy, the nested `Assembly_*` subsystem instances included, and keys
  every bound control from the timeline JSON, so the vehicle's own drivers pose it; the vehicle assets stay byte-unchanged. Shot-local
  are the camera (fitted to the ship), lights, world, the `TL_*` markers, one caption per phase shown only in its phase, and a
  geometry-nodes readout of the keyed kinematics. `tests/verify_flight_shot.py` reopens it and checks every mark frame against the
  timeline; it still passes after the assets are rebuilt.
- **Navigation stage** (NAV-001, C-015): `shots/build_nav_stage.py` writes the stand-alone `shots/SH_NAV_STAGE.blend` from the imported
  route at its 30 fps, frame n = row n over 1–900. Metres become display units through one named, reversible transform (NAV_DISPLAY_GM,
  1 unit = 1e9 m, on the scene and on `NAV_DisplayTransform`, C-004). Two scenes share the track, the whole-AU ticks and the events with a
  numeric displacement (IGNITION_START, DAY_1_MARKER, HALFWAY_IN_TIME, TARGET_SPEED_REACHED, 24!D): ANALYTICAL shows the true 1D geometry
  with a symbolic marker, orthographic; PRESENTATION adds the vehicle, linked one way (no override) and enlarged 1e8 times with a label,
  riding the marker under a following camera. Both carry the permanent DIAGNOSTIC 1D legend (NAV-030), a readout of frame, mission time,
  acceleration, speed and traveled AU from the row, and the OPEN events (shutdown, Kuiper deadline, first loop, return) as a list, never
  placed (C-008). No Sun, planets or ephemerides: the frame, epoch, heading and ephemerides are OPEN (25!F14:F15). `tests/verify_nav_stage.py`
  checks every frame's marker (through the inverse transform) and readout against its row, the release gate and the one-way link.
- **Unknown:** centre of mass, inertia, mass history, drive outputs, waste heat and heat debt, rotor losses and spin-down, the hotel power
  source, degraded modes and the plume boundary stay `known = false` in the JSON's `unknown` block. The durations and release thresholds
  stay with S4, S6, S7 and 20!E25:E26.

## The ship record

`src/wayfarer/ship_record.py` is the one place the ship's figures are read from: masses, propellant by kind, push, exhaust speed, hot-loop
limits and ring masses, each row with its source and status (`python3 src/wayfarer/ship_record.py [configuration]` prints it). It types no figure;
every row reads the file that owns it. `FLOWN` names the ship that flies, today the released WSI-1.1 ledger; the configurations of
`data/architecture/fiji_crown.json` can be chosen instead. `flown(s)` returns the parameters with the record's values in them, and the mission,
mass, steering and heat calculations, the helm's data files and the website read that. Dry mass that no placed body carries yet is spread like the
placed dry ship (its place is OPEN). The rings as built stand in the record beside the allowance that every budget still counts.
The vertex studies, `operating_point.research_mission` and everything in `lab/` keep their own inputs. `tests/test_ship_record.py` switches the
ship and fails when a ship figure is typed anywhere else.

## First Ignition operating point (B01)

**WORKING (Claude under the owner's delegation of 2026-10-31; S&E 15 OWN-B01-OPERATING-POINT-2026-10-31 and
OWN-B01-FULL-RETURN-2026-10-31).** One consistent mission for the ship (`physics.operating_point`, `operating_point.py`, report
`references/p1_operating_point.json`). Owner decisions of 2026-10-31: Wayfarer keeps the 0.016 c cruise and carries the propellant for
the whole round trip (four equal burns: depart, stop at the target, depart for home, stop at home), and the drive keeps its power. The
mass comes from the WSI-1.1 ledger: 5,815 t dry, 10,541 t loaded propellant, of which 10,334 t is burned (4,043 t ³He, 2,700 t D,
3,591 t H2) and 207 t stays as residual and boil-off reserve. At ve 19,201 km/s (0.064 c) each burn needs a mass ratio of 1.284.

| Burn | Starts at | Ends at | Expelled | Days | Acceleration |
| --- | --- | --- | --- | --- | --- |
| 1 depart | 16,356 t | 12,740 t | 3,616 t | 36.9 | 0.136–0.174 g |
| 2 stop at the target | 12,740 t | 9,924 t | 2,816 t | 28.7 | 0.174–0.224 g |
| 3 depart for home | 9,924 t | 7,730 t | 2,194 t | 22.4 | 0.224–0.287 g |
| 4 stop at home | 7,730 t | 6,022 t | 1,709 t | 17.4 | 0.287–0.369 g |

The first burn covers 49.0 AU. The drive's peak (21.77 MN, 1.134 kg/s, 261.3 TW fusion, 10.45 GW absorbed at the 4e-5 absorbed fraction
against a 10.80 GW drive share of the 14.40 GW ideal hot-loop rejection) is held for every burn (`profile = "power_limited"`), and the
hot loop keeps its 0.35 GW margin. The absorbed fraction is a requirement on the Fiji drive, not shown physics. The report names two
envelope failures, both declared deviations: the departure mass and the mission propellant lie above the Drive envelopes.

The LOCKED 0 → 1.5 g ramp stays the design load case for the thrust structure (29.42 MN design thrust, set at a 2.0 kt reference mass):
the owner's case E (1,900 t, 420 t expelled, 1,480 t at burnout, 7.55 d) is still reproduced by `profile = "ramp"`. It describes no
flight of this ship, which reaches 0.37 g at most.

## Functional review colours

Owner brief 2026-11-01. `functional_colors.py`, applied by `build/common.py` `functional_review` on every save: each generator-owned
object carries its function's viewport colour (`obj.color`, Solid shading with Color = Object) and a `wf_function` property; production
materials are unchanged. STORAGE objects sit in `STORAGE_FORWARD_BANK_<species>`, `STORAGE_FEED_<species>` and `STORAGE_<function>`
sub-collections where the generator left them at the top level, THERMAL objects in `THERMAL_HOT_CIRCUIT`, `THERMAL_WARM_CIRCUIT`,
`THERMAL_LOW_CIRCUIT` and `THERMAL_BREAKS_AND_SUPPORTS`; each asset collection carries the nearest of Blender's eight tag colours. Every
file holds the legend as the `FUNCTIONAL_COLOR_LEGEND` text.

| Function | Colour | Tag |
| --- | --- | --- |
| Structure | neutral grey | brown |
| Shield / dust | ochre | yellow |
| EYE, sensors, comms | cyan | blue |
| Habitat, crew transfer | green | green |
| H2 | blue | blue |
| D | teal | blue |
| He-3 | violet | violet |
| Hot radiator | red | red |
| Warm radiator | orange | orange |
| Low-temperature radiator | pale blue | blue |
| Main propulsion | magenta | pink |
| RCS (incl. CMGs) | yellow | yellow |
| Power | indigo | violet |
| Docking, EVA, service | cream | yellow |

## Purpose–material design system (PMDS)

`data/materials/` (docs/MATERIALS.md): 14 engineering purposes (P01–P14), a material catalogue of 27 real materials with cited, unit-bearing,
temperature-ranged properties and explicit OPEN entries, three Level B variants (Wf/W, REBCO with artificial pinning, a nanophotonic
refractory emitter) and one Level C variant (Fiji-stabilized W, fictional, blocked from calculations), 20 appearances and 16 applications.
Nothing in it is canon. The applications cover the propulsion chain: the plasma armour (`APP-DRV-PFC`, the ITER-inspired stack W hot
face / Cu interlayer / CuCrZr cooling tube / steel support, only the hot face drawn; OD-025 keeps material, heat flux and life OPEN), the
nozzle strike modules, coils (REBCO-APC, OD-024), casings, pickups and services, the fuel and hydrogen vessels (MLI over Al-Li 2195) and
skirts, the cryogenic feed (OD-026), the hydrogen injection ring, the shadow shield (steel cans over W, LiH and B4C, unlayered), the hot,
warm and low radiators and the thermal bulkhead. Bound assets: PROPULSION, NOZZLE, STORAGE, SHIELDING, THERMAL, RADIATOR; their objects
and display materials carry the PMDS IDs, and each asset records `materials_hash`. Review files and previews switch between the
`PHYSICAL_APPEARANCE` and `ENGINEERING_MATERIAL` view layers (`common.material_views`); production files keep their review shading.
`material_physics` gives calculations property lookups without extrapolation. Every number carries its evidence state: none primary-verified
(the primary sources were not reachable), 25 secondary-verified (a 2026-11-05 snapshot), the rest TRANSCRIBED or UNVERIFIED; service limits are SCREENING_ESTIMATE
thresholds, never lifetime ratings. Screens return EXCEEDS_LIMIT, NOT_EVALUABLE or WITHIN_CHECKED_LIMITS and never approve; every
propulsion-chain layer is NOT_EVALUABLE today because its operating requirements are OPEN. No Wayfarer calculation reads the catalogue:
the integration table cross-checks the spec's material values (Ti-6Al-4V struts, Al-Li 2195 shells, CFRP skirt density, AZ-93, the
bulkhead foil densities, the standoff conductivity) and finds one difference, the bulkhead's gold layer emissivity (0.05 against
0.02-0.03 for polished gold), a review item. The bulkhead's layer 2 (Ti-6Al-4V foil at about 805 K) lies above that alloy's 673 K
strength screening limit, a second review item.

## Placed mass model (B02)

**WORKING (Claude under the owner's delegation of 2026-10-31; S&E 15 OWN-B02-MASS-PLACEMENT-2026-10-31, 13!A18:I36, 98!A130).**
`mass_model.py` (report `references/p1_mass_model.json`) takes the placed bodies of the architecture (`data/architecture/wsi_1_0_bodies.json`,
five depletion states between full and empty), so the structure, machinery, rings, tankage and propellant sit where the ledger puts them.

| State | Mass | CG at X | Off the axis | Roll | Pitch |
| --- | --- | --- | --- | --- | --- |
| Departure | 16,356 t | 84.9 m | 45 mm | 7.88e9 kg m² | 1.12e11 kg m² |
| End of the first burn | 12,740 t | 66.1 m | 42 mm | 5.82e9 kg m² | 9.06e10 kg m² |

The CG moves 18.8 m aft over the first burn, because all propellant sits in the forward farm. Its offset takes 1.7 % differential thrust
of the 5 % allowance. Helium-3 and hydrogen cannot each be loaded without a sideways moment (476 and 449 t m); they cancel against each
other, so the two have to drain in step (DEV-06, DEV-07).

The report also keeps the older parametric parts list, `dry_ship` (2,798 t, `physics.mass_placement`). It serves checks that compare
single items and is not the dry ship; the dry ship is the 5,815 t ledger.

Rings: one person moving between the rings
uses the whole 0.1 % momentum tolerance, so the rings run at equal momentum (0.0019 rpm per person) or move 256 kg of ring water per person
from floor to overhead; a full six-person sector (13.4 t m, 2.4 kN whirl at 4 rpm) is cancelled by 480 kg of water in the other two
sectors. Spokes carry 404.5 kN axial each at 1.5 g, 453.8 kN with the corridor mass. The simulation rig still reads the centre of mass and
inertia as OPEN until the owner adopts positions.

## Attitude control check

**WORKING (Claude under the owner's delegation of 2026-10-31; S&E 15 OWN-ATT-CHECK-2026-10-31).** `attitude.py` (report
`references/p1_attitude.json`, `physics.attitude`) puts the B02 inertia under the S02 actuators.

- **Turning round.** A 180° flip on the 32.2 kN m RCS couple (343 m between the jets) takes 110 min at departure and 99 min at the end
  of the first burn. It costs 450 and 404 kg of RCS propellant at 300 s, or 169 and 152 kg at 800 s.
- **Holding the burn.** The 42–45 mm lateral CG offset makes 0.92–0.97 MN m, about 30 times the RCS couple; it would fill the CMGs'
  101 kN m s in 0.1 s. Only the drive can hold it, by differential channel thrust (1.7 % of the 5 % allowance). What is left bounds the
  drive's thrust-axis alignment to ±0.019° about the CG line; a 0.1° error alone would need 17 %, more than the drive has (a drive
  requirement, not demonstrated).
- **Ring bearings.** In a flip each ring's 50.4 MN m s, turned at 0.054–0.061°/s, puts 48–53 kN m on its bearings. It stays inside the
  ship, because the counter-rotating pair cancels it; the 0.1 % residual leaves about 50 N m on the ship.
- **CMGs** absorb about two people crossing between rings before the rings retrim.
- **Gravity gradient** at the station (orbit not released, B04): in LEO at 45° off the local vertical it is 200 kN m, 6.2 times the RCS
  couple, so a LEO station parks Wayfarer along the local vertical; at GEO it is 833 N m.

## Tank-farm load path (F01)

**WORKING (TANK-AXIAL, 2026-11-01, Claude under the owner's delegation; deck tie-in the owner's pick 2026-11-01; first order, PROTOTYPE
geometry and materials).** `fuel_loads.py` (report `references/p1_fuel_loads.json`, `physics.fuel_loads`). Under thrust the propellant
settles aft, so each vessel is fixed aft and guided forward. Design case: every vessel full at 1.5 g (DOP-03); in flight the first burn
peaks at 0.174 g. This is a parametric screen of the tanks' own load path; the structure as built is the PSA record ("Ship architecture
WSI-1.1").

| Item | Result | Margin |
| --- | --- | --- |
| Shells (Al-Li 2195, MEOP 0.25 MPa plus the liquid head, weld factor 0.85, ultimate factor 1.4) | 965 t; MLI 77 t | barrel buckling without pressure, outer vessels, +124 % and +142 % |
| Skirts (CFRP tubes r 0.14 m, 8 mm wall, 16 per vessel, 10 t) | worst `Fuel_Tank_I3_D2`, 1.70 MN per strut at 1.5 g | strength +48 %, Euler buckling +4 % (knockdown 2) |
| Thrust deck (1.36 m between chord centres, 529 t) | worst root moment 155 MN m, 114 MN per chord | sized to fit, no margin claimed |
| Ring girder between the bypass girders | chords 63 MN, 0.100 m² Ti each; 11.8 MN per tip tie | requirement on the collar |
| Deck collar and the three bypass girders | 84.2 MN axial; 27.5, 30.0 and 31.7 MN each (2.5–2.8 MN in flight) | load split stays OPEN (Q45) |
| Guides | 45 t | |
| Tankage together | 1,625 t first order, budget 1,659 t | 34 t |
| Cold contraction | 0.374 m between the aft fixity and the forward links | 0.226 m of the 0.60 m slide, before guide dishing (WSI-P18) |

**Drain.** With every store drained in proportion, `Fuel_Tank_O5_He3` would have to be refilled while the first burn runs. The report
names this as a failure: the architecture's helium-3 transfer pumps are not in this model (DEV-03, TODO F03). The ledger's trim rule loads and
drains helium-3 and hydrogen against each other.

**Heat.** Uncooled, at 0.3 W/m² through MLI plus skirt conduction: ³He 5.95 kW (60.5 t/day at about 3 K), H2 4.66 kW (903 kg/day), D2
1.69 kW (479 kg/day). Zero boil-off concept (`fuel_loads.cooling`): a cooled shield at about 20 K round every vessel (10.0 kW lift) and a
3 K stage for ³He (0.26 kW) reject 0.99 MW into the LOW section, whose 1.59 MW load includes it with 0.30 MW to spare. The flown
insulation is T1-B ("Ship architecture WSI-1.1").

**Spine, parametric.** At departure the push carried forward is 17.1 MN just ahead of the drive, 12.6 MN near the docks and 6.7 MN in the
farm. The stations of this row are still typed in the older frame (TODO B02).

## Equipment-to-space allocation (G01)

**WORKING (pass 6, Claude under the owner's delegation of 2026-10-31; S&E 15 OWN-G01-ALLOCATION-2026-10-31).** The in-scope rows of S&E 37
(H04–H12, F14–F17, A08, A10) and 38 (S01–S32) map to 17 allocation areas in `references/evidence/g01_allocation_2026-10-31.json`, each
with its model space, B02 mass owner, utilities, service path and next step. 7 areas have a proxy installed in their space (ECLSS strings,
medical, SP-45 storeroom, EVA and exterior routes, comms and navigation, power stores, cryocoolers), 8 have a space without hardware
(refuge, fire isolation, waste, food, workshop spares, Seraph dock, attitude bottles, high-thrust/casualty paths), and 2 have no space:
the O2/buffer-gas store (G02) and the warm/cold rejectors (since built as the WARM and LOW sections). The missing hardware is listed under G02 and G03 in TODO.

## Warm and cold loop architecture (F02)

**WORKING (pass 7, Claude under the owner's delegation of 2026-10-31; S&E 15 OWN-F02-LOOPS-2026-10-31).** `heat_rejection.py` (report
`references/p1_heat_rejection.json`, `thermal.loops.architecture`) answers the AFT-010 screen's finding that nothing near the blades can
reject warm heat while they run at 1800 K. Two modes, all three loops kept separate. In the burn the warm loop is heat-pumped into the hot
loop with explicit work from the drive's electric supply: defense heat grows with the cube of speed, so at burnout 35 MW of warm load
needs 210 MW of work (half of Carnot), and 245 MW lands in the hot loop, 6.8 % of its 3.6 GW allowance for other loads. In the coast the
blades are dark, and drain-back warm channels in the blade panels (a separate circuit, drained and purged before a burn) radiate at 440 K:
51.4 MW over the 26,882 m² effective area, so the 15–30 MW normal defense band uses 29–58 % of the blades and the 50 MW limited duty fits;
50–80 MW bursts stay with load shedding and Heat Debt. The cold loop stays on each ring's usable faces: 1.31 MW in HIGH_POWER against the
owner's 100 kW bound, 2.28 MW in the coast. The capacity grew with the longer ship, because the rings stand 58 m ahead of the hot blades;
it is an upper bound (40 kW if everything in view stood at 450 K). The Q38 candidate panels keep no
credited area. The ship's built rejectors are the L2, WARM and LOW sections below.

## Electric loads and systems registry (EPS-A)

**PROTOTYPE (ISSA Phase II, owner brief 2026-11-27; no canon).** `power_loads.py` reads `[power.loads]` in `data/wayfarer_3d.toml`: 34
loads with min/nominal/max power, standby, peak and start energy, duty, bus, priority, heat loop, exported energy, dependencies, source and
maturity; 17 operating states (base chains, levels and duties per state, each naming its Phase I mode), 5 faults kept apart from the
states, and storage rules. Values owned elsewhere are references (`spec:`, `calc:`); doctrine duties stay PARAM and are never defaulted
(the time-averaged load is then left empty); unknown loads stay OPEN with a planning band that is never summed into a known total. The
ledger gives continuous, peak and time-averaged load, load by supply level (L1 burn, L2 ship service, L3 survival, stores), heat per loop
(RING_COLD, WARM, LOW, HOT, TANKS), exported light and stored energy, and balances energy exactly: loops + exported + stored = electrical
+ heat lifted from the tanks. Burn heat pumps lift only the warm heat the WARM section cannot reject (work = lift x (1800/450 - 1)/0.5).
Storage protects the black-start reserve (pulse-bank recharge plus one hour of restart services) inside the 2 MWh main battery.
**The reserve does not fit:** it needs 2,471 kWh of the 2,000 kWh, so there is no ride-through, and the report names the failure (DEV-08,
TODO F03). The 800 Wh/kg figure is pack-level (2.5 t pack, installed mass OPEN). Proactive coast is 4.0 MW nominal (2.5–6.2)
at the generators; HIGH_THRUST 104 MW (60–148). Proposed rating, engine-off source, shedding order and store endurance:
`lab/studies/whole-ship-power` (#441, PROTOTYPE). Report `references/p1_power_loads.json`; `data/systems.toml` (`systems.py`) is the systems registry, EPS
and TMS first: one physical owner and one mass-budget owner per assembly (a `physics.mass_budget` line or a PROPOSED line), its load ids,
heat loop, interfaces, failure domain, sources and maturity; OPEN masses are listed with their planning bands, never summed. Studies and
the proposal: the ISSA workspace (Phase II in `phase2/`, Phase III in `phase3/`; archived in lab/studies/ship-systems-architecture/archive, record lab/studies/wsi-architecture). HIGH_THRUST_PROACTIVE (ISSA Phase III, DR-01 working doctrine) is the burn with defense proactive: 4.7 MW nominal, warm heat inside the WARM section, no heat-pump lift. `storage()` splits the protected reserve into pulse-bank recharge and restart services and reports it in kWh; `engagement()` takes charge/discharge efficiencies and a discharge-power limit.

## Radiator zoning (RAD-ZONE): the Graded Thermal Blade

**WORKING layout (owner pick 2026-11-01, S&E 15 row 242); Graded Thermal Blade PROTOTYPE (owner brief 2026-11-01, Claude under the
owner's delegation; every value PROTOTYPE), sized for WSI-1.1.** `radiator_zones.py` (`[radiators.zones]`). Between the 1800 K hot
blades and ring A, aft to front: one flat three-layer thermal bulkhead, then three sections, 54.4 m in all (X 5.78–60.16 m). Each
section is its own sheet in each blade plane with its own root booms, trunk and isolation valves (`Radiator_Zone_<id>_<k>`): a
continuous blade outline, separate circuits; nothing crosses the bulkhead or the 0.5 m expansion joints.

| Section | Temperature | Length | X | Load | Capacity | Margin |
| --- | --- | --- | --- | --- | --- | --- |
| L2, Brayton reject | 896 K | 9.38 m | 7.28–16.66 m | 46.1 MW | 46.1 MW | 0 (sized to the load) |
| WARM, machinery base load | 490 K | 16.11 m | 17.16–33.27 m | 5.50 MW | 7.74 MW | +41 % |
| LOW, cryocoolers and stationary avionics | 320 K | 26.39 m | 33.77–60.16 m | 1.59 MW | 2.15 MW | +36 % |

The sheets run r 7.0–37 m (a 0.5 m zone root strip; no 1800 K root transition is needed at these temperatures) and
are white ceramic on both faces (ZnO/silicate family, AZ-93 as on the ISS radiators: ε 0.91, α_solar 0.15, 0.30 at end of life).

The bulkhead stays here and does not move forward: pumping the cooler sections' heat into the hot loop would take 44 MW
(`lab/studies/heat-shield-position`). The blades stay flat: closed curved or straight surfaces between the beams need 31 to 36 % more panel
mass for the same cooling (`lab/studies/radiator-shape`).

The bulkhead (`Radiator_Bulkhead_Layer_1–3`, rims stepped inward by 0, 0.6 and 1.2 m so that all three layers show, silver ribs `Heat_Shield_Ribs`
on the forward face, each layer with a segmented rim ring and three spokes along the blade planes) has three thin
flat specular sheets from the casing (r 6.1 m) to r 37 m at 0.5, 0.8 and 1.1 m ahead of the hot blade front: polished Mo or
Nb alloy (ε 0.12), polished Ti (ε 0.08), and gold or silver on Ti (ε 0.05). The gaps between them are open to deep space at the rim, so
part of the heat they pick up leaves sideways. The bulkhead stops every line of sight from the hot blades to the cooler sections, the
rings and the tank farm. One crawler/EVA gate per layer at the casing opens only in the coast.

**Construction (exterior production refinement 2026-11-01, PROTOTYPE; `radiator_zones.panels/trusses/gates/construction`,
`[radiators.zones.bulkhead]` construction keys).** Each layer is a tension-membrane wheel, not a plate: 36 gores of polished foil (Mo/TZM
59 µm, Ti-6Al-4V 79 µm, Ti with gold on both faces 78 µm: the thickness the areal mass stands for; the sheets are drawn without
thickness), each gore three replaceable panels between the hub, two anti-flutter hoops (r 16 and 26 m) and the rim (324 panels in all).
Neighbouring gores alternate high and low by 0.03 m with a 0.20 m labyrinth overlap, so no seam is a straight gap, and layer 2's seams
are staggered half a gore against layers 1 and 3. A radial seam batten carries every seam; the rim is a segmented compression ring with
a sliding sleeve joint per segment (0.06 m travel) and the foil hems wrap over it; the hub ring sits on 12 radial-slot sliding brackets
on the casing (0.25 m slide). Layers 1 and 2 hang from three tapered C/C trusses in the layer 1–2 gap along the blade planes (depth
0.21 m at the casing to 2.89 m at the rim, behind layer 1, never in the blades' view, on low-conductance standoffs); layer 3 hangs from
the WARM aft root booms every 4 m. One gate per blade plane per layer on the SP-51 crawler rail line (see the gate mechanism below), drawn closed. Checks: thermal growth 0.16 / 0.15 / 0.06 m against the 0.25 m hub slide
(×1.5 margin), rim segment growth 34 / 32 / 11 mm against 60 mm; seam leak bound 0.02 % of a layer's incident flux (a ray passes an
overlap only within 8.5° of grazing, into the vented V-gap); support conduction layer 1→2 about 10 W against 60 MW radiated by one face.
The layer surfaces, spacing and emissivities are
First-order mass 9.7 t (foils with overlaps 5.6 t, battens, hoops, rims and hubs 2.6 t, trusses
0.5 t, gates 0.45 t, panel clips 0.40 t). OPEN: foil qualification, gore tension and flutter, MMOD on layer 1, truss and standoff sizing, the drone
panel-exchange tooling. **Gate mechanism and panel mounts (thermal bulkhead mechanisms 2026-11-02, PROTOTYPE; `radiator_zones.gate_parts/gate_checks/
interlock/panel_mount`, `[radiators.zones.bulkhead]` gate_mechanism, bridge, interlock, panel_mount).** The SP-51 rail line (r 6.15 m,
2.30 m off each blade plane) runs inside the layer plane, so each gate is a notch cut up from the layer's inner edge (r 6.10–7.70 m, flanks
on radial lines, 1.40 m wide at the bottom, 1.78 m at the top), framed by a C/C yoke that carries the hub ring's hoop load round it (the
hub ring is broken across the notch; the bracket that fell there sits under the yoke foot). The door, a foil face of the layer's metal
on a TZM frame, sits on the layer's forward (cold) face and overlaps the notch by 0.15 m at 0.02 m standoff (a labyrinth: rays pass only
within 7.6° of grazing, leak bound 1.3e-6 of a layer's flux), its bottom edge closing into the casing gap; it slides radially outward
1.78 m on two TZM guides (Si3N4 rollers, unlubricated: it only moves cold) and is held by two sensed spring pawls. One drive per blade
plane on the casing forward of layer 3 turns a shaft along X in the casing gap with a capstan per layer, so a stack's three doors move
together; a constant-force spring closes them on power loss. A telescoping SP-51 bridge rail (three 1.44 m sections, 4.0 m extended)
stowed beside the drive reaches through the three open notches to the crawler track end; extended, it blocks every door's closing path.
The notch passes the crawler with 0.35 m each side and the 1.0 × 1.0 m suited envelope with 0.15 m. Interlock: open only with the drive
safed and every hot blade at or below 440 K (the WARM temperature, so no heat moves uphill; the open-passage bound is then 15 kW, under
2 % of the LOW load, against up to 4.1 MW at 1800 K); crew past the track end at or below 327 K (suit IR absorption no more than its
design sunlight, 245 W/m²); arming the drive needs all nine doors latched, the bridges stowed and nobody past the track end. Panels hang
on hem clips every 0.50 m in the batten clip track, one fixed clip per panel at its inner edge centre, the others sliding radially and
floating 0.05 m tangentially, with a 0.12 m constant-force tensioner at each outer corner (needed at ×1.5: 0.10 m for 58 mm hot growth
plus cold shrink); drawn on the gore beside each layer 1 and 3 gate. Panels are exchanged in the coast: layer 1 from aft, layer 3 from
forward, layer 2 through the V-gap from the rim. OPEN: exchange tooling and drone class, clip, roller and cable qualification at
1200 K, motor and shaft sizing, gate sensors.

The WARM/LOW sheets carry a return trunk on the
second face, an outer edge chord, edge-on transverse ribs at the panel-module boundaries (0.025 m footprint at sheet temperature; they
radiate as fins, no capacity change) and guided shoes across the WARM/LOW joint.

Capacities come from a band-spectral Monte Carlo study (8 wavelength bands, multiple diffuse and specular bounces, solved layer
temperatures; `references/evidence/graded_thermal_blade.json`) through a per-section net factor of both faces × εσT⁴ × planform (L2
0.823, WARM 0.899, LOW 0.836). The study was run on the first layout (WARM 440 K, LOW 300 K, layers leaning by 5° and 10°); WSI-1.1
carries its factors over, and a rerun on the flat layers and today's temperatures is OPEN (TODO R9, radiator items). On that layout the layers ran about
1200, 800 and 490 K; end of life (darkened coatings, layer ε 0.18/0.12/0.08) cost 8 to 14 points of margin and docking in full sunlight
at 1 AU 16 % of LOW (33 % at end of life). A lost circuit (one of three planes) is covered by heat-pumping the shortfall into the hot loop
(the F02 burn mode) or, in the coast, by the blades' drain-back warm channels. `check` requires a 20 % margin except for L2.

The same study found the flat two-station baffles of the first RAD-ZONE build inadequate: their forward hot-side layer reached 917 K at
ε 0.08 and put 3.7 MW into the WARM section beside it (net 2.4 MW for 5 MW). Without any shield the 1800 K blades put about 30 MW on ring A
and 34 MW on the tank farm's aft face in a burn, so a full-diameter bulkhead at the hot front is needed for the forward ship whatever the
cool sections do. Rejected: blocker-free gills (net-heated, 26–29 MW on rings and tanks), wedge reflectors only between the blades (5–7 MW
left on rings and tanks), optical solar reflector coatings without a blocker (still net-heated), separate arrays elsewhere (no shadowed
area), and directional hot-blade emission (about 20 % hot capacity lost). On that layout ring A's aft face received 0.33 MW from the cooler
sheets and the tank farm's aft caps about 0.38 MW (upper bound), both low-temperature radiation. The sections' mass is in the WSI-1.1
ledger. OPEN: gore seams, layer support conduction, bulkhead dynamics and coating qualification.

## Heat-loop screen

**Y155 radiator material scenario (owner 2026-10-17, OWN-RAD-Y155; 40!A110:F123, 98!A108, Technology 01!A20 T17).** An opt-in comparison,
never a build input (`radiators.y155_scenario`, source `radiator_y155`): the root baseline stays emissivity 0.90 and view factor 0.90 on
the canon three 182.149 m blades at 1800 K (40!B7:B10, B23 unchanged). `thermal_budget.y155` applies the sheet's formulas: uplift
(ε/0.90)(F/0.90), same-geometry ideal rejection 40!B10 × uplift, equal-load area fraction 1 − 1/uplift and the residual against the 16 GW
calibration. Y155 study (ε 0.96, F 0.92, WORKING SCENARIO / UNQUALIFIED): ×1.09037, 15.703 GW, −8.3 % theoretical area, 0.297 GW deficit;
optimistic sensitivity (0.98 / 0.93): ×1.12519, 16.204 GW, 0.204 GW ideal spare (not a margin). Every result is DIAGNOSTIC / UNQUALIFIED:
no blade is shortened or resized, and actual drive heat, other loads and 1800 K material qualification stay OPEN. The rig carries the
cases (`thermal.y155_scenario`, contract v42).

No temperature rise is shown: the loops' heat capacity and the Heat Debt state are OPEN (40!B13, B15). The actual drive waste heat
(40!B11) stays OPEN. Sunlight and the space background are left out: neither is sourced and the Sun distance is UNKNOWN. The blades are
never resized or recoloured. Check `flight-thermal` (4 checks): it reproduces the rig's `thermal_budget` rejection and 16 GW residual
for every Y155 case and 40!B17's ideal area to 1e-9; checks the energy bookkeeping (gross = net + self-view, the required temperature,
the debt integral) and the honest labels; and confirms that no blade, pivot, hot-face, frame or state changes. Stills:
`runs/20261017T1930Z-thermal-explorer`.

`thermal_loops.py` (AFT-010, `[thermal.loops.study]`, PROTOTYPE) writes `references/p1_thermal_loops.json`, a DIAGNOSTIC screen for owner
question Q38: it samples candidate warm (casing, collar, shield-shadow panels) and cold (ring rims and faces) surfaces against the
1800 K blade faces by ray casting and reports where a gray surface rejects heat and where it absorbs more than it emits. It selects no
area: `thermal.loops.warm.area` and `cold.area` stay `known = false`, and `radiators.view_factor` is never written.
- With the blades at full duty (HIGH_POWER) the whole casing is net-heated (it absorbs 628 MW), and so are the rings' inner rims and aft
  faces and the panel positions beside the bulkhead: 70 zones in all. Usable then are only panel positions farther forward (17.9 MW) and
  the rings' fore faces and outer rims (1.31 MW). With the blades dark the casing alone gives 13.6 MW ideal, below the 15 MW normal
  band; all warm candidates together give 42.8 MW (50.5 MW ideal) and the cold candidates 2.28 MW.
- The blocked directions exchange nothing (`zero_exchange_assumption`). That is optimistic for the cold loop, since the hull is a
  ≥450 K warm surface under the study's own premise (40 kW is the pessimistic end), and pessimistic for the dark-blade warm case, since
  cold blades would be sinks; the report flags every finding that depends on it.
- The casing sees the blades at a mean F of 0.20, context for revalidating the 0.9 blade view factor (40!A23).
- **Candidate warm panels (Q38, removed 2026-11-01).** The owner moved every radiator away from the habitat and the tanks: `enabled =
  false`, no panel is built; warm and low-temperature rejection is in the RAD-ZONE sections aft of the rings (below). The record: The owner accepted the direction (15!A98, 40!A67:F68): no warm or cold capacity from the
  hot-facing casing or ring surfaces; dedicated, baffled, cold-space-facing 450 K panels; capacity left unknown, candidates shown
  PROTOTYPE only (15!I98). `warm_panels.py` (`[thermal.loops.candidate_panels]`) places them where the screen's blade-plane family is
  least irradiated: in each blade plane, forward of the blade front and inside the shield shadow, where the blade is seen edge-on. The Q45
  bypass collar runs a planar truss in each blade plane there, so each candidate is a pair of 0.10 m single-sided plates flanking the
  collar truss (radiating faces outward), carried on brackets to its chords. They run from r 31.5 m (ring rim plus the 1.5 m ring service
  clearance) to r 37 m (the shield shadow), and from the collar's aft station to the shield truss, split into three segments around the
  collar's r 35 m hoops: 18 `Warm_Panel_<plane><P|M>_<k>` in WF_THERMAL, 746 m² of outward faces in all, about a tenth of the
  7,170 m² that 15 MW needs ideally (15!G98). The spec rejects a panel inside the ring service clearance, the shield truss, the collar
  members and hoops or a dock corridor, and any value for `thermal.loops.warm.area`. The baffles, the coolant route (the collar's aft
  spoke is the natural path to the casing), the temperature map and the net balance against the blades stay OPEN; the screen's panel
  zones (r 30.15 m inward edge) remain the closest DIAGNOSTIC, and no HIGH_POWER rejection is claimed (40!F68). No cold hardware is
  built: in HIGH_POWER only the ring fore faces see no blade (screen values above).
- **HR-001 heat-recovery study (not built).** Owner-approved L2 study (S&E 15!A193:A196, OD-041; source `hr001_heat_recovery`): a
  bypassable hot-loop → intermediate loop → H2 preheater branch on each hydrogen line before the injection ring, Brayton A/B unchanged.
  `studies/hr001_packaging.py` compares a shielded engineering-bay location (A, four new shadow-shield sleeves, 20 m of preheated H2) with
  the aft drive annulus beside the injection ring (B, no shield change, 1.5 m of preheated H2); both clear every built member by 0.21 m.
  B is the selected reversible candidate ([HR001_PACKAGING](../references/HR001_PACKAGING_2026-10-16.md)). Each hydrogen line keeps its built
  run as the bypass: the HR-002 valve table opens the branch only in PREHEAT_STUDY / HYBRID_STUDY, so BYPASS, BRAYTON_BASELINE,
  HX_FAULT_ISOLATED and NO_DATA are the built line (`topology()`, PASS). `studies/hr001_states.py` adds unpowered valve positions that
  land in BYPASS, BYPASS in every ship configuration (HX_FAULT_ISOLATED when DAMAGED), telemetry shown only from owner-approved samples, and
  fourteen faults that each keep hydrogen flowing and the hot branch isolated (three with unresolved consequences). Owner 2026-10-17
  (15!A203 OWN-HR, 98!A113) accepts candidate B as the preferred L2 packaging study only (fail-to-BYPASS, Brayton A/B and the original
  H2 line kept; energy and flight HOLD) and routes HR-F09 (Brayton trip), HR-F10 (HX breach contaminating H2) and HR-F11 (field / plume /
  dose / optical interference) to its supplemental register S&E 39!A32:I36 (distinct from the older F09..F11): each carries the owner row,
  trigger, routing and HOLD gate, and a step replay of the owner response; the bypass isolates the branch but never the consequence
  (heat that must still be rejected, contamination already in the line, an undefined field envelope). `studies/hr001_readback.py`
  returns the regression, proxy volumes, symbolic equal-power / equal-thrust accounting and the owner input packet
  ([HR001_READBACK](../references/HR001_READBACK_2026-10-16.md)); every duty, mass, rating and
  the plasma, field and dose keepouts stay OPEN / HOLD, and nothing is in the saved model.

## Life-support stock and flow

Milestone C (S&E 58 MECH-003, 59 POL-009). `data/life_support.toml` holds the owner's 41_SURVIVAL_RESOURCES study rows (read
2026-10-17; 41!A2 "numeric study targets are NOT canon"):
- five conventional consumers; Seraph eats no human food (41!B7, 38 S27);
- 2,191.5 days;
- per consumer-day: O₂ 0.84, CO₂ removed 1.0 (proxy), water turnover 4.16, food 1.83 with packaging, waste 1.0 kg;
- the 10 t food launch category (41!B21, consumables included);
- water recovery as the owner's 90 / 98 % scenarios (38 S05: 98 % not achieved);
- no O₂ recovery and no Garden credit (38 S02, 41!B20);
- O₂ and makeup-water stores OPEN (38 S03, S05).

`src/wayfarer/life_support.py` integrates per day. For each resource, need = Garden + recovered + drawn from the store + deficit; an
OPEN store has no number, so its draw counts as required. A store that empties stops supplying, the rest becomes a deficit, and the
exact empty day is recorded. Run through the simulator, the owner's eleven 41 results come out exactly:
- food 20,052.225 kg, shortfall 10,052.225 kg;
- 72 h for 12: O₂ 30.24, CO₂ 36, loop water 149.76, potable 90, rations 65.88 kg;
- waste 10,957.5 kg;
- 98 % recovered water 44,671.536 kg;
- makeup 4,558.32 kg at 90 % and 911.664 kg at 98 %.

The 10 t category runs out on day 1,092.9 for five consumers (day 455.4 for twelve).

Checks:
- `life-support` (4): the module's checkpoints for four scenarios, the 41 results, the daily mass ledger (worst 3e-9 kg) and the labels;
- `tests/test_life_support.py` (5).

Stills: `runs/20261017T2000Z-life-support`.

## Hull and service fittings

- **Hull:** `WF_HULL` lofts a PROTOTYPE service casing through the eleven
  `[[layout.stations]]` (the legacy station radii are
  SUPERSEDED). It skins X −167.24…61.76 m and 72.36…177.74 m and leaves the
  thrust ring and the ring bay (the ring sweep plus clearance) open; the forward
  collar ends 0.15 m behind the shield skin, inside the truss hub opening (r 7.0 m).
  The aft body is r 6.0 m from the blade aft edge to the front of the LOW section, then tapers to
  the 13 m body (r 6.5 m) before the bay; the forward collar is r
  6.5 m. Radiator root booms, bay stays, the three service fittings and the four
  shield-mount struts pass through derived openings (the forward collar also encloses the three sector keels, r 5.15 m outer edge, 0.15 m clearance to the inner skin), all flagged OPEN. The 0.75 m lip aft of the blade aft edge also
  keeps r 6.0 m.
- **Service:** `WF_SERVICE` holds the airlock, the two docking ports and the
  refuge (rated for 12) in the forward collar, ahead of ring B's sweep and withdrawal
  path. The fittings
  stand on a 0.3 m collar, to r 6.8 m: they are outside the body zone and bounded by
  the 14 m BASELINE maximum body diameter.
- **Primary boarding route (HUM-001 zones 1–5):** `Dock_Primary` is a hollow pressure
  route along the port axis, from the docking face (r 6.80 m) inward: the outer neck
  (0.80 m clear radius, the 1.6 m passage of Q33) through the hull; the outer hatch
  (frame r 0.80–0.90 m, leaf r 0.85 m × 0.06 m) on the chamber side of the outboard
  bulkhead; the `Dock_Primary_Entry_Chamber`, 2.6 m clear diameter × 2.2 m clear length
  (r 3.85–6.05 m, 0.05 m walls, 0.15 m inside the collar skin); the inner hatch on the
  inboard side of the inboard bulkhead; the `Dock_Primary_Trunk_Node`, 2.6 m clear
  diameter × 1.95 m (r 1.85–3.80 m); the inboard neck to r 1.2 m; and the hollow
  `Crew_Connector_Dock_Primary`, 0.80 m clear, which meets the trunk as an equal tee
  through the trunk and spine walls at X 98.41 m (each hollow connector starts on the trunk's outer skin, so its walls never share the
  trunk wall's volume). Both leaves seat from the ship side,
  so cabin pressure holds them shut. Each swings 90° on its hinge and parks beside the
  passage (0.84 m from the axis, 0.06 m from the wall): the outer leaf into the chamber,
  the inner leaf inboard into the node, whose floor sits one 0.05 m swing clearance
  below the open leaf. Both rooms take their 1.3 m radius from that parking geometry.
  Each room has two yellow handrails (±w) and two light strips; the chamber has a
  leak-check/equalization panel and two equalization valves, and the node has a ship-side
  hatch panel and valve. Both panels sit at 104° (+w side, just below the rail, about 1 m
  above the aft wall), so crew standing on the deck band face them (IND-001). All stay outside the clear passage and both leaves' swings.
  The trunk has two handrails (135° and 255°) and light strips (75° and 315°) that stop
  0.20 m clear of every branch opening, and the thrust ladder at 285° (see the thrust
  review below); together they leave a 1.10 m clear circle inside the 1.6 m bore. `DOCK_ENTRY_CTRL` (`Dock_Primary_outer_open`, `Dock_Primary_inner_open`,
  0–1) opens the leaves; it is saved closed, and DOCKED alone does not open them. The
  vehicle file holds two generic 1.8 m mannequins: `Human_Entry_*` in the chamber (head
  inboard, facing the panel, one hand on the rail, reach 0.63 m) and `Human_Trunk_*`
  floating head-first aft along the trunk just aft of the junction (one hand on a rail,
  reach 0.36 m). There are four 18 mm cameras: `CAM_HUM_ENTRY_PORT` (entering, looking
  inboard), `CAM_HUM_ENTRY_EYE` (the chamber mannequin's eye on the panel),
  `CAM_HUM_NODE` (through the inner hatch, down the neck) and `CAM_HUM_TRUNK_EYE` (the
  trunk mannequin's eye, aft along the trunk). All are non-canon guides.
  Zone 3 (rotary transfer, 12A SP-06): 36.8 m aft of the junction the trunk tees into
  ring A's single spine port, `Crew_Port_1_1` (0.80 m clear, on sector 1's hatch angle,
  90° at the index), at X 61.61 m, trimmed to the chamber's inner radius (a saddle), so
  none of it stands in the drum's annulus. The hollow `Crew_Vestibule_1` is ring A's
  despun transfer drum (Q46, below), on its own bearings on the spine. Its
  chamber is 1.80 m clear between 0.05 m end walls (u −3.40…−1.50 m: the port's 1.70 m
  outer diameter plus a 0.10 m seal allowance at each end) and 0.95 m deep (r
  0.975–1.925 m: the 0.70 m suited envelope between handrails on both walls). It is open
  toward the stationary spine, between the primary seal planes, with the guard rings
  outside them. The annular chamber joins the one port to all three sector hatches, so
  ring A has no other spine ports. On the rotating outer wall: three axial handrails
  midway between the hatches, three light strips, a frame around each 1.6 m sector
  hatch (a flat seal land in the crew tube's collar, its face on the wall's crown, so
  nothing hangs into the annulus) and a transfer panel (seal
  and guard-cavity pressure, hatch, spin and index-lock status) beside the rail next to
  the port. A third mannequin, `Human_Vestibule_*`, floats along a chord at mid-depth just
  past the port, holding that rail (reach 0.37 m), placed for the rotor at its index
  angle. `CAM_HUM_VESTIBULE_PORT` looks up from the trunk through the port, and
  `CAM_HUM_VESTIBULE_EYE` looks around the annulus to the sector-2 hatch.
  Zone 3 at ring B (12A SP-07, the redundant route): `Crew_Vestibule_2` is built the same
  way, with one spine port `Crew_Port_2_2` at X 67.96 m on its sector-2 hatch angle (210°
  at the index, so the trunk ladder runs beside it; thrust review). It
  has less axial room: hub 1's forward cartridge-withdrawal paths end at X 67.01 m, so
  with the 0.15 m clearance only 1.60 m is free aft of rotor 2's lock pins, and a 1.6 m
  port would need 2.30 m. The port is derived down to the largest that fits, 0.90 m
  clear (0.20 m wider than the suited envelope, above the ~0.8 m clear passage of
  current docking hatches); its guard ring sits on the clearance. Moving hub 1's
  withdrawal paths instead would change the P1-008 service interface to make a zone fit
  (15!H86). The chamber is 1.10 m clear (u −2.70…−1.50 m, X 67.36–68.56 m) and 0.95 m
  deep, the outer hatches take the port's 0.90 m, and the light strips are trimmed to
  0.90 m; rails, frames and the transfer panel are ring A's. `Human_Vestibule_B_*` floats
  at the port like the ring-A figure, and `CAM_HUM_VESTIBULE_B_PORT` and
  `CAM_HUM_VESTIBULE_B_EYE` repeat the two vestibule views.
  Despun transfer (Q46, MEC-019: BASELINE architecture, every size PROTOTYPE;
  `crew_transfer.closures`, `transfer_stack`): each ring's vestibule, its guard rings and
  its fixtures are the transfer drum, parented to `Drum_j` instead of the rotor; the
  guard rings carry its bearing races, seals and despin drive (OPEN), and no struts tie
  it to the rotor. Saved despun, it sits at the index angle under its spine port; with
  `TRANSFER_j_CTRL['drum_sync']` at 1 it turns with its ring (the rotor's driver scaled
  by drum_sync, a display, not a control law), so its three openings stay on the crew
  tubes. At the index angle the openings line up in either state, which is the owner's
  backup (isolate, controlled ring stop, indexed transfer). Three closures, saved
  closed, all curved 0.04 m plates that lap their clear opening by 0.05 m and ride a
  0.01 m track gap: the stationary-side gate `Crew_Port_j_k_Gate` in a pocket of the
  0.10 m spine shell between the trunk and the spine core (r 0.88–0.92 m), sliding
  forward 1.80 m on ring A and 1.10 m on ring B; a door per opening on the outside of the
  drum wall (r 1.985–2.025 m), sliding round the drum 55.7° (ring A) or 34.2° (ring B);
  and, across a 0.03 m running gap, the rotating-side hatch `Crew_Tube_j_k_Hatch` in each
  collar's base (r 2.065–2.105 m), sliding round the ring 53.6° or 33.0° into a pocket
  beside the collar. Least placement margins (`crew_transfer.transfer_fit`): the gate
  0.02 m inside the spine shell, parked 0.10 m clear of its port; the doors and hatches
  parked 0.53 m and 0.64 m clear of the next opening; ring A's hatch 0.035 m below its
  collar's first miter. Each opening frame is now the door's seal land on the drum.
  Transfer while a ring spins: in the drum, despun, crew hold the drum's rails (still
  relative to them); the gate closes, the drum spins up with them inside (0.03 g at
  mid-depth at 4 rpm), latches, and the door and the chosen tube's hatch open. The
  reverse leads to the spine and the refuge with the rings spinning (I4). Seen from
  the spine, crew never touch a surface that moves past them.
  Zone 4 (crew spokes, 12A SP-08): each ring-A sector hatch opens into `Crew_Tube_1_k`,
  a hollow tube (0.80 m clear, 0.05 m wall) along its axis. A radial collar starts
  across the running gap from the drum (r 2.055 m) and ends 0.85 m beyond the drum
  wall. It then turns 45° sideways while advancing 0.65 m, and 53°
  forward in a second mitered elbow at r 5.5 m (both inside the 13 m body, 0.03 m
  spare). From there it runs radially out beside its crew spoke on the ring plane,
  1.15 m off the rail plane (tube and rail radii plus the 0.15 m mechanical clearance,
  so neither rail nor web lacing between them touches it), to the overhead hatch at the
  sector centre. Five pairs of brackets tie the run to both rails. A 1.7 m tube fits
  neither between the rails nor aft of them inside the 3.5 m sector, which is why it
  runs beside the spoke. Inside, a ladder runs on the wall facing away from the spoke:
  stiles 0.40 m apart and 0.16 m off the wall (boot room) through both elbows, and 65
  rungs at 0.30 m on the run, where spin gravity grows outward. A grey fall-arrest rail
  (0.04 m) runs on the ladder's centre line, resting on the climber's side of every rung
  and bracketed to the wall through the collar and elbows, from the stiles' start to
  their end above the sector hatch (24.5 m). Crew clip a sliding arrester to a chest ring
  in the collar (0.04 g) and unclip at the hatch, feet 1.59 m above the deck (0.50 g).
  Light strips run on the wall facing the spoke, leaving 1.10 m clear between the rail
  and the lights. Above the sector hatch, a tube-side hatch
  panel (leaf drive, equalization, sector pressure) sits 50° around from the ladder,
  1.45 m above the lowest tube rung (reach 0.55 m from a climber standing there). A fourth mannequin, `Human_Spoke_*`, climbs the sector-1
  ladder with its feet at r 11.1 m (about 0.2 g at 4 rpm), both hands on the stiles
  (reach 0.38 m), clipped to the rail by an arrester at chest height. `CAM_HUM_SPOKE_TOP` looks down the shaft from the top of the run past
  the climber, and `CAM_HUM_SPOKE_EYE` looks up the ladder to the elbows.
  Zone 4 at ring B: a 1.6 m tube is 1.70 m outside, longer than ring B's 1.60 m
  vestibule and its 1.20 m chamber wall, so it can neither stand on the vestibule nor
  open through its wall. Each ring-B hatch therefore opens into a neck: `Crew_Tube_2_k`
  starts as a 0.90 m clear neck (0.05 m wall) that rises from the chamber through the
  outer wall to a bulkhead of the passage wall at r 2.15–2.20 m, 0.175 m above the
  wall. That height leaves room above the hatch frame for a leaf seated on it; the
  closure itself is Q46. Above the bulkhead the tube is ring A's: 0.80 m clear, a collar
  one tube radius above the bulkhead, the same elbows (45°/45°/52°), run, brackets,
  ladder (65 rungs), fall-arrest rail, light strips and hatch panel, 24.1 m along its axis (ring A's
  24.7 m; ring B's hatches sit 0.35 m nearer the ring plane). The stiles start 0.20 m
  above the bulkhead. Ring B's inner hoop is opened for the tubes like ring A's, so the
  route reaches the deck of every ring-B sector. `CAM_HUM_SPOKE_B_BULKHEAD` looks down
  the sector-2 collar (the spine port's sector) from the first elbow at the bulkhead and
  the neck. A second climber, `Human_Spoke_B_*`, stands near the top of ring B's sector-2 run (feet at
  r 7.33 m, 0.13 g), where a descent on ring B feels the Coriolis push most.
  Zone 5 (the occupied sector, the same in all six through the shared `WF_RING_SECTOR`):
  the sector envelope is a 0.05 m pressure skin inside the unchanged envelope. Ring A's
  inner hoop is opened for each hollow tube, which passes through it and lands on the
  skin, and the skin and the overhead panel are opened under it. `Sector_Hatch_Frame`
  (r 0.80–0.90 m) hangs 0.08 m below the overhead panel. The leaf (r 0.85 m × 0.06 m)
  seats on it from the sector side, so sector pressure holds it shut if the tube loses
  pressure. It is shown open: dropped 0.02 m off the seat and slid 1.75 m toward the
  aisle on two guide rails, parked 2.74 m above the deck. A hinged 1.7 m leaf fits
  neither the 1.6 m tube nor the 2.9 m sector without blocking the well. The ladder
  breaks at the leaf, 0.05 m clear on each side, and continues to the deck on the same
  rung grid: 9 rungs at 0.30 m, the first 0.25 m above the deck. It stands in front of a
  utility chase (leaf drive, equalization valve, power and data) carrying the hatch
  panel and a light strip, in a 0.80 × 1.62 m landing well that opens onto the aisle. A
  climber faces the ladder and steps back into the aisle. Two light strips sit over the
  aisle ends. The tube ladder faces away from the spoke: antispinward on ring A, so the
  Coriolis push on a descending climber presses them onto the rungs, and spinward on
  counter-rotating ring B, where it pulls a descending climber off them. A fifth
  mannequin, `Human_Landing_*`, stands on the deck of the sector-1 well at the foot of
  the ladder, both hands on the stiles (reach 0.54 m). `CAM_HUM_LANDING_EYE` looks up
  the ladder through the open hatch into the tube, and `CAM_HUM_LANDING_AISLE` looks
  from the aisle at the well, the ladder and the hatch.
  The refuge leg (OD-011 access path, 12A SP-14): 23.85 m aft of the junction the trunk
  tees into `Crew_Refuge_Port`, a hollow port at X 74.56 m (0° about the ship axis) that
  rises 0.25 m through the spine core into the storm refuge's unshielded inner face, so
  it crosses no shield. It is 0.90 m clear, the size of ring B's spine port, the route's
  narrowest point (0.10 m round the suited envelope), and opens 64° (18 %) of the spine
  core where a 1.6 m port would open most of it. Like the spine ports it is trimmed
  flush to the cavity's face and has no closure. On the trunk wall a 0.60 m rail at the
  port's angle on each side, 0.20 m beyond it (`Crew_Trunk_Refuge_Rail_*`), lets crew
  from the dock or the rings stop at the port and turn in: 0.44 m from the shoulder of
  crew floating beside the rim, where the trunk rails at 135° and 255° are 0.87 m away,
  beyond reach. `Refuge_Inner_Wall`, a 0.05 m pressure
  wall inside the 0.15 m clearance to the spine, closes the cavity's inner face, so the
  cavity keeps its 53.85 m³ (4.49 m³ per person). Inside the 1.79 m deep, 2.40 m long
  annulus: a hoop handrail round the inner wall 0.20 m beyond the port on each side; one
  axial anchor rail per rated occupant on the outer wall, 30° apart, the occupants lying
  axially inboard of them (1.8 m fits the 2.40 m length, not the 1.79 m depth), 0.57 m
  between suited bodies and 0.30 m from the end walls; six light strips between every
  other pair (one across from the port); and the refuge panel (dose rate, pressure and
  air, communications, port status) on the inner wall 60° from the port. Between the
  inner-wall fixtures and the occupants a 1.64 m circulation radius leaves 0.11 m round
  the suited envelope. Under thrust the aft wall is the floor: 2.40 m of headroom and
  1.87 m² per person. An eighth mannequin, `Human_Refuge_*`, floats beside the port over
  the aft hoop rail, head toward the port, one hand on the rail (reach 0.28 m) and the
  panel 0.51 m from its shoulder. `CAM_HUM_REFUGE_PORT` looks up from the trunk through
  the port, `CAM_HUM_REFUGE_EYE` looks round the annulus past the port to the
  anchor rails, and `CAM_HUM_REFUGE_APPROACH` looks forward along the trunk at the port
  as crew from the rings arrive.
  Thrust review (I1 and OD-006: emergency paths for both gravity vectors; I4): for major
  thrust the rings stop and lock and aft is down, at up to 1.5 g through the 7.5-day
  First Ignition ramp and up to 0.1 g in LOW_THRUST, so the trunk is a shaft.
  `Crew_Trunk_Ladder_*` stands on the trunk wall at 285°. It has the tube ladders' 0.40 m
  stiles, 0.16 m standoff and 0.30 m rungs, and runs from the trunk's aft end (the floor,
  X 60.66 m, beside ring A's spine port, whose sill is 0.15 m up) 36.96 m to just short of
  the primary branch, with 117 rungs from 0.25 m above the floor. `Crew_Trunk_Arrest_Rail`
  runs on its centre line and rests on the rungs, as in the crew tubes. Ring A's 1.6 m
  port opens the half of the trunk wall around 90° at the floor, so the ladder stands on
  the other half. Ring B's spine port moved to its sector-2 hatch angle (210°) and the
  refuge port stays at 0°, so the ladder runs midway between them. A stile passes 0.07 m
  beside each mouth, a rung stands at each sill (6.85 m and 13.45 m up), and the rail is
  0.50 m from the mouth's edge, so crew clip on from inside the port. The ladder ends
  0.20 m below the primary branch's sill (16.95 m up); the service dock and the airlock
  above it are not reached. A ninth mannequin, `Human_Trunk_Climber_*`, stands on the
  ladder with its eye level with the refuge port, both hands on the stiles (reach 0.38 m),
  clipped to the rail, with the port's rim 0.60 m from its shoulder. `CAM_HUM_TRUNK_SHAFT`
  looks up the shaft from the floor, and `CAM_HUM_TRUNK_CLIMB_EYE` looks across from the
  climber's eye into the refuge port.
  `human_entry.check()` screens the passage from the docking face to the trunk, the hull
  gap, both leaf swings, fixture intrusions, the trunk fixtures against the branch
  openings, every neighbour, the vestibule chamber against the port and the suited
  envelope, its fixtures against the port passage, each crew tube's fixtures against
  its bore and the suited envelope swept along its axis (and through ring B's necks),
  the landing's leaf sweep, well, fixtures and the blocks of every function, the
  suited envelope down the hatch axis to the deck and across to the aisle, the refuge
  port, fixtures, occupant stations and circulation annulus, the emergency route (the
  port rails' reach, and the distance and rungs from each sector's aisle to the refuge),
  the thrust review (the trunk ladder from the floor, a rung at each sill it passes, its
  stiles beside the mouths, falls to the floor and each sector's way to the refuge with
  aft down), the Q47 footing (each inclined leg's floor ladder and its first and last
  step, the run's handrail height, the step below the sector hatch and the headroom
  above it, each drum chamber's crawl rail), and all eleven mannequins'
  fit and reach (each climber 0.03 m from the fall-arrest rail, its arrester on it),
  and the push across each ring's tube ladder (`human_entry.ladder_push`).
  The vestibule screen sweeps the suited envelope through each spine port and around
  each annulus at mid-depth (0.04 m to the handrails in both rings; ring B's port
  leaves 0.10 m). `inspect` sweeps a suited body (two chords of the route,
  bending at the hip) every 0.1 m along `human_entry.route`, from outside the docking
  face to the aisle of every sector of both rings, and into the refuge from the dock and
  from the spine ports (route `E`, the emergency approach) round its whole annulus,
  against every built surface, docked with the entry leaves open (least
  margins: entry 0.45 m, trunk 0.20 m (the trunk ladder's rail), vestibule 0.04 m in both rings, ring B's spine
  port and necks 0.10 m, tubes 0.10 m on ring A and 0.08 m on ring B, where the body
  turns from the annulus into a neck, landing 0.10 m, refuge 0.09 m past the refuge
  panel and 0.10 m in its port from aft). The eye-level reviews and their open items are in
  [HUM001_EYE_REVIEW](../references/HUM001_EYE_REVIEW.md) (ring A, zones 1–5) and
  [HUM001_EYE_REVIEW_RING_B](../references/HUM001_EYE_REVIEW_RING_B.md) (ring B, zones 3–5)
  and [HUM001_EYE_REVIEW_REFUGE](../references/HUM001_EYE_REVIEW_REFUGE.md) (the refuge leg
  and the emergency route to it) and [HUM001_THRUST_REVIEW](../references/HUM001_THRUST_REVIEW.md)
  (the route with aft down: the trunk ladder) and
  [HUM001_Q47_THRUST_ROUTE](../references/HUM001_Q47_THRUST_ROUTE.md) (the footing for
  every essential route with aft down, and every leg in both gravity vectors).
  `presentation/entry_preview.py` renders the exterior, the twenty eye views, a cutaway
  through the port and the junction, a cutaway of the whole trunk, a cutaway through
  each ring's vestibule (on ring B up through the neck and bulkhead), a cutaway along
  the crew tube of each ring's spine-port sector (ring B's labelled with its ladder
  push), a cross-section of the sector-1 landing and a cutaway of the refuge through its
  port.
- **Survival envelopes (12A SP-46–54, Eye 50!A25:A30; `survival_fit.py`, `[survival]`, `components/survival.py`):**
  PROTOTYPE envelopes inside existing spaces, as 34!B110 asks, each tagged with its SP, source and installed volume
  (kind `survival_envelope`; the sector ones are fit-out elements). Size, mass, power, heat and contents stay OPEN in
  the owner rows, and nothing feeds a budget.
  - Storm refuge: an SP-48 service rack at each end of the annulus opposite the port (0.42 m³ with the rest; the refuge
    net becomes 53.43 m³), the SP-50 triage kit at the aft end, and the SP-54 / Eye A30 hazard alarm on the forward end
    cap. All are clear of the port leg (0.52 m), the hoop rails (0.17 m) and the twelve occupants' envelopes (0.19 m).
    Places and stores for twelve people and 72 hours wait, switched off, in the pack `spine_refuge` (docs/MODULES.md).
  - Ring sectors: the SP-50 overhead medical unit above the treatment couch (in the overhead zone), the SP-47 sealed
    incubator on the lab shelf, the SP-46 sealed waste collection point as the workbench cabinet (its door and filter on
    the cabinet face; collection only, not processing: WK-HYBRID-2026-10-10, 15!I115), and an SP-54 hazard and cue panel high on every sector's aft bulkhead. None enters the aisle, well or strips.
  - SP-49: one 1.8 m³ rack bay of the SP-45 storeroom for general clean stock (12A I52), placard "SP-49 STOCK"; cartridge
    exchange, heavy fabrication and contained SP-46 processing belong to a stationary machine-bay candidate, surveyed as an
    envelope only (references/SERVICE_HOST_SURVEY.md: no free stationary 4.0 m bay has its own trunk port). SERV-002-2026-10-10 (15!A123) prefers the district ahead of the docks as a study: two NONCANON access mock-ups (trunk extension, external corridor) with separate workshop, sealed-cell and SP-52 warm containments screen clear, in references/SERV002_FORWARD_DISTRICT.md; nothing built.
  - Outside: the SP-53 / Eye A25 lasercom terminal and the A26 RF dish on 0.45 m masts at the 90° and 210° bisectors
    between the blades (heads inside the 14 m maximum body diameter), and two A29 star trackers at 330°. Each has a clear 55° cone about its boresight
    against the blades, rings and shield (sampled screen).
  - Guided-EVA handrail (S02 slice 4, PROTOTYPE training fixture; EVA-048 HOLD): along `eva_route` at the airlock azimuth (50°) on the
    forward collar, `Ext_EVA_Rail_Aft` and `Ext_EVA_Rail_Forward` on standoffs at every anchor
    station, a tether anchor ring beside each standoff and a foot-restraint plate on the collar straps at each hold; ochre. No crew
    rail crosses the rotor bay.
  - SP-51: per blade a two-rail crawler track on the casing, from 2 m inside the blade's aft end
    to 2 m inside its front, 2.3 m off the blade plane outside the root truss (0.45 m clear), with seven docks (each root and stay, and a charging dock forward). It is 1.30 m clear of
    the radiator supports and chases. The crawler's swept box along the three tracks is 128 m³.
  - Not modelled: SP-52 (split architecture accepted, TH-SP52-2026-10-10, 15!A114: ~320 K equipment ring-local, ~450 K
    stationary; hosts surveyed as envelopes only in references/SERVICE_HOST_SURVEY.md, siting waits on 40_THERMAL / OD-022);
    crawler docks on the Crown rim; reach across the
    blade; the terminals' independent supply lines.
- **Storeroom (HUM-002, 12A SP-45):** the owner's compact walk-in general storeroom,
  5 × 2.5 × 2.4 m clear (30 m³, 33!C85:C88, WORKING with DIMENSIONS PROVISIONAL), as a
  PROTOTYPE `Storeroom_Shell` in `WF_SERVICE` (`storeroom.py`, `[storeroom]`). Its
  2.4 m height runs along +X, so with aft down its aft wall is the floor (X 76.66 m),
  0.65 m forward of the refuge; its 5 m side is tangential and its 2.5 m side radial,
  r 1.65–4.15 m clear, at 35° about the ship axis. `studies/storeroom_survey.py`
  screened every placement of that cuboid against the saved vehicle: the only ones a
  port off the trunk reaches without revising the route lie here, at 30–35° or 65–70°
  (`runs/20261009T140000Z-sp45`); the body aft of the ring bay has room but no access
  short of a hatch in the trunk floor and a bored spine. `Crew_Store_Port`, a new 0.90 m
  clear branch (the refuge port's size) at X 77.11 m, runs from the trunk to the room's
  inner wall with its sill on the floor; the trunk's ends, ladder and boundaries do not
  move, the 75° light strip skips it and two `Crew_Trunk_Store_Rail_*` stand beside it, as
  at the refuge port. The thrust ladder passes the sill, 1.18 m from the
  ladder across the trunk. The sealed hatch is a round leaf on the room side, hinged on
  an axis along X, folding flat against the inner wall beside the door
  (`STOREROOM_CTRL['hatch_open']`, saved closed), so room pressure holds it if the trunk
  loses pressure. Two full-height racks of the owner's 0.6 m depth line the 5 m walls
  (the inner row breaks for the door and the parked leaf) and leave the 1.3 m aisle;
  shelves at 0.10, 0.70, 1.30 and 1.90 m carry illustrative containers (no inventory),
  a retention net covers each rack face (0 g) and two tie-down rails run along the aisle
  floor. A panel above the door (fire and smoke detection, ventilation, pressure,
  hatch) and a ceiling light strip. Real spare parts wait, switched off, in the pack
  `spine_storeroom` (docs/MODULES.md). Net after racks 18.9 m³ (racks 11.1 m³, against the
  owner's 12 m³ stowable and 18 m³ unobstructed). Least clearances: 0.18 m to survival
  pack 1, 0.28 m to the service dock, 0.63 m to sector keel 1, 0.35 m from the port to
  the service dock's branch. The figure `Human_Store_*` stands in the aisle with aft
  down (0.60 m headroom, 0.46 m to the shelf); `CAM_HUM_STORE_PORT` looks from the trunk
  through the port and `CAM_HUM_STORE_EYE` along the aisle to the door. `inspect`
  screens the shell against all geometry. Shell structure, seals, ventilation, fire
  detection and suppression, lighting power and mass are OPEN.
- Set `hull.enabled = false` to unlink the hull.

## Induction layers

IND-001 adds two PROTOTYPE layers over the engineering geometry for the induction route
(S&E `98!A36`, request Doc §13). Neither changes a pressure boundary, an interface or the
route clearance: the route sweep is unchanged.

- **Route.** The induction runs on ring A (`[induction]`, `human_entry.induction()`). Its
  eight stops follow S004A–C: the greeting in the entry chamber, the trunk under the refuge
  port, the transfer drum, then the sectors in the order 1 (HABITATION), 3 (Garden) and
  2 (WORK_MEDICAL_OPS: burn readiness, specialist stops at pressurized operations stations,
  and the burn station at the sector's aft couches, Q48). The route ends there: the
  newcomer's departure is Tale-owned (15!I89). Moving between sectors climbs one crew tube,
  crosses the drum's annulus and descends the next, 60–63 m and 148 rungs. Dock to the burn
  station is 179 m and 370 rungs. Each sector stop
  names the review figure it is about (`pose`) and stands on the aisle where the newcomer
  leaves for that station (`human_entry.induction_stations()`): the berths, the Garden
  rack, the treatment couch, the operations row's aft strip and the first burn couch. The
  route sweep covers the legs `A1-A3`, `A3-A2` and Seraph's service leg `A1-A2` and the aisle walk to every stop, at
  0.10 m. The ten `sector_whitebox` figures stand in ring A's induction sectors
  (`Human_Ind_*`), and `CAM_IND_<STOP>` views each stop from the aisle
  (`entry_preview.py --views stop_*`; eye-level review
  `references/HUM001_EYE_REVIEW_SECTORS.md`).

- **Architecture.** The fit-out of the entry chamber and trunk node uses the scheme
  "Layered (§13)" (`[route_fitout]`, `route_fitout.py`, `components/fitout.py`). Its 51
  elements live in `WF_SERVICE` with kind `route_fitout` and layer `ARCHITECTURE`, and each
  carries its grammar, function, HSFP design class and a signage flag. Colour carries
  meaning: greys for structure, blue for wayfinding, orange for safety, line colours only
  in the chase.
  - Spacer: 0.035 m ring frames and stringers carrying replaceable wall panels; a
    ventilation supply in the chamber and a return in the node; orange hatch-rim marks;
    a foot restraint on the deck.
  - Great Union: a blue orientation band on the aft quadrant (160–200°), which is the
    deck under thrust (Culture `42!A3`). Hatch and route signs sit on the bulkhead faces,
    fore up, in 5 cm letters. Each panel has a standard bezel with guarded equalize and
    release handles.
  - Bolt-Sworn: the service chase between the valves (202–215°) stays open, showing its
    air, condensate and power lines and service tags. The node holds the emergency
    locker (12A SP-21).
  - The trunk (built with `WF_CREW_TRANSFER`) has ring frames every 1.5 m, broken round
    the rails, lights and ladder, and a blue route stripe at 105° the length of the trunk
    with a placard at each branch and orange chevrons pointing to the storm refuge. A
    supply diffuser at the floor end sweeps air forward to the node's return.
  - The landing (in `WF_RING_SECTOR`, so in every sector) has the standard bezel and
    handles at its hatch panel, a route placard, an orange hatch-rim mark under the
    overhead and service tags on the chase; each interior adds its sector placard
    ("SECTOR 1 / HABITATION").
  - Each despun transfer drum (`route_fitout.drum_elements()`, parented to `Drum_j`, so
    it turns with the drum) has a placard beside each crew-tube opening, toward its
    handrail: "RING A  SECTOR 1 / HABITATION". The ring letter appears here only, since
    sector numbers are the same on both rings. A Bolt-Sworn service tag for the drum door's
    drive and seal sits below each placard. The aft end wall is a blue deck band, because
    it is the floor under thrust. Both end walls carry an orange moving-edge mark on their
    inner rims, where the drum turns past the stationary spine. The transfer panel has the
    standard bezel. Axial frames run every 10° on the outer wall wherever it is clear of
    the openings, rails, lights and panel, above the crawl rail.
  - Each crew tube (`route_fitout.tube_end_elements()`, on `Rotor_j`) has the standard
    hatch interface at its sector end: a bezel behind the tube-side hatch panel, guarded
    equalize and release handles below it, and a placard above it ("DOWN: SECTOR 1 /
    HABITATION"). At the top of the run a placard points back up ("UP: RING A DRUM /
    SPINE REFUGE DOCKS"). Placards read upright in spin, with up toward the axis. A blue
    deck band runs along the run's aft wall, which is the level floor under thrust (Q47).
    Together that is 73 elements on both rings (91 objects with the placard text); only
    the bezels touch their panels.
    Baseline `ind_transfer_fitout`.
  - Each furnished interior (so both rings) carries the sector fit-out, scheme A
    "Layered" (`route_fitout.sector_elements()`, built by `fitout.sector()`):
    - Spacer: overhead frames every 0.70 m carrying the overhead panels, broken round
      the hatch's rim mark and the aisle lights. A supply diffuser over side +1 and a
      return grille on the aft bulkhead above the aisle, so air crosses over the people.
    - Great Union: a blue route band on the overhead along the aisle's well side, with
      chevrons to the landing, and a placard on each room (HYGIENE, BERTHS 1-6, GARDEN,
      LIFE SUPPORT, MEDICAL, OPERATIONS, LAB, WORKSHOP).
    - Bolt-Sworn: the service block forward on side −1 shows its air, water and power
      lines with service tags. The hygiene compartment's and the life-support bay's open
      faces are recessed 0.06 m to hold them. At the workshop the lines run along the
      tool wall above the bench top, with a tool rail.
    - Below 2.2 m nothing enters the swept aisle or the landing well and nothing reaches
      more than 0.04 m into a floor strip (`route_fitout.sector_check()`, also asserted by
      `inspect`). Placards on aisle faces sit flush. The route sweep is unchanged except
      the habitat stop, now 0.103 m to Bunk_1 (the hygiene face was the 0.10 m limit).
  - Wayfinding by place (issue 46, PROTOTYPE display): each sector has one colour (`fitout.PALETTE` sector_1..3) on its door plates
    (BERTHS, WORKSHOP AND MEDICAL, GARDEN AND MESS), its thresholds, the corridor band that leads to it, the deck band of its tube and its
    share of the drum. Corridors carry floor lights, service covers with bezels and a second handrail; the tubes a light ring with the
    distance in metres at every spoke light, and the drum light rings and large sector numbers that show the turning.
  - Seraph's spaces (12A SP-31, Q51 ACCEPTED: a counted crew person and refuge occupant
    with no human berth, 15!A106, 12!A29). The work post: the first operations station's
    chair gives way to a standing dock (two posts, a spine rail, a docking ring at shoulder
    height and a charging and data rail), Seraph working at the console. The private niche
    by the berths (Rian's domestic area): the couch-2 lockers end at x −1.15 m, as couch 1's
    do, and the 0.55 × 1.26 m slot between them and the landing well, 2.10 m high, holds the
    same dock behind a partition on the well side, a lid, a self-maintenance shelf, a privacy
    panel half drawn across its mouth and a SERAPH placard (1.46 m³ of locker space given
    up; every berth and couch stays). Large repairs go to the workshop by the crew route
    from the habitation to the work sector (`A1-A2`, 58 m, swept with the suited body); it
    ends at the work landing beside the workbench strip. Both spaces are in both rings'
    sectors. The rig's `interior_states` (contract 24) carries the post, the niche, the
    service path and the Garden expansion state. Footprint, posture, charging and service
    stay OPEN (12A I34); the objects carry `sp = SP-31` and that status.
- **Look (FUT-003 step 1, ART-S004-2026-10-10).** The S004 look (`[look]`, `look.py`, local brief
  `docs/SURFACE_BRIEF.md`) is a presentation layer that the induction stills (`entry_preview.py --look`)
  and the runtime export apply in memory over the generated materials. The saved assets keep their
  review colours. It follows the owner's three classes (15!I120):
  - **Physics-locked:** the pressure shells, tubes, drums and the refuge and storeroom walls are
    REP_PROXY grey. The hatches, closures and seal guards are a darker grey. None gets a hero
    finish (15!H120).
  - **Engineering-flexible:** the fit-out keeps its palette's meaning, with matte finishes. The
    handrails and ladders are satin metal, the polish of the touch points. The furniture changes
    from its function-coded review colours to quiet greys and off-whites: charcoal couches, warm-grey
    berths, off-white hygiene and medical. The harness straps are safety orange.
  - **Light (artistic freedom):** the route's 95 light strips emit a cool 6500 K cabin light.
    Each berth has a warm 2900 K reading light, recessed in its lid 0.25 m from the head end
    (`sector_whitebox.shapes`, `berth_light_m`), the only warm light: where people live.
    The lights' look pass (2026-10-29) adds four classes: the Garden/mess pack's 5000 K daylight panels over the table and
    4200 K grow-light bars (spectrum and light level OPEN), the exterior position strobes as 6500 K beacons and the docking
    alignment lights and airlock floods as 1900 K amber approach lights. The walk hangs a light at each of them like the strips.

  Cycles lights the stills from these emitters alone. The export records each emitter's light class
  and emitter centre (`light` on its node record, `look` in the manifest), and the boarding walk
  hangs its lights there. Nothing here is a lighting design, power or heat allocation. The
  MPFB pair wears the S004 outfits (docs/CHARACTERS.md "Outfits": material zones, no geometry). The
  Blender stills still show the IND-001 proxies. Evidence: `runs/20261010T121700Z-s004-look`
  (Blender stills; Godot stop views with the look and the inspection light) and
  `runs/20261010T130000Z-s004-outfit`.
- **First Ignition exterior (FUT-003 step 2, 15!C120 item 2).** `presentation/hero_preview.py` poses
  the vehicle at FIRST_IGNITION and dresses it in memory (`[look.exterior]`, `look.exterior`):
  - **Surfaces:** the exterior is physics-locked (shield, radiators, drive, shells and their
    structure), so every surface is one proxy grey, with no hero finish (15!H120). The field
    display, envelopes, scale figures and the radiator glow overlays are hidden.
  - **Sun:** one hard sun, 1 AU-class. The burn points outward (22!A21), so it stays in the aft
    hemisphere; it sits 87° from aft, and its angle, distance and the global pointing are OPEN.
  - **Hot face:** the radiator cells emit as a grey body at the WORKING 1800 K and emissivity 0.9,
    uniform because the temperature map is OPEN. That is about 104,000 cd/m², 4.0× the luminance of
    a sunlit grey hull and deep orange. The 0.125 m seams and the root band stay dark, and the
    blades light the hull. The exposure is set for the hot face.
  - **Exhaust:** the plume is not drawn (`physics.plume_boundary` and its luminosity are OPEN), and
    the plasma inside the nozzles keeps its display colour without lighting anything. The first-ignition
    light budget (`references/evidence/first_ignition_render.json`, PROTOTYPE) finds the ~1.9 MeV/nucleon
    beam effectively invisible (under 10 W of visible light per 100 m); what shows is the nozzle
    refractory and the hot blades as grey bodies and a faint Balmer sheath, a few metres long, where
    the last neutral hydrogen burns out at the beam edge.

  The views follow the Art Style spacecraft shot (Spacecraft A14): the establishing three-quarter,
  the Bow Shield, the drive and a blade, plus flat side and three-quarter silhouettes (A16). The Bow Shield's
  forward face lies in its own shadow during the outward burn, so it reads as a dark disc with a
  sunlit rim and Lance against the glowing blades; the EYE wells read only under a sunward attitude,
  which is OPEN. In the three-quarter silhouette the three blades merge into one cylinder; the
  side silhouette shows the slab, the rings and the Bow Shield. Evidence:
  `runs/20261010T143000Z-hero-first-ignition`.

  The Godot flight timeline shows the same look on X (`look.runtime_exterior`, manifest
  `look.exterior`): the sun, the grey and the exposure match the stills. The hot face emits only while
  the timeline's radiator thermal state is FIRST_IGNITION's step, HIGH_POWER_REJECTION (frames
  481–1547, the burn), because the other steps' temperatures are OPEN. The Compatibility renderer has
  no bounce light, so the blades don't light the hull as they do in the stills. Evidence:
  `runs/20261010T200000Z-flight-exterior` (every state and timeline mark).
- **M4 visual identity (WF-006, SIM-035, LOOK-005 next pass).** `presentation/m4_look.py` renders two
  controlled comparisons and one inhabited-space proof in memory. In each pair the illustrative fill is
  the only variable, and the fill still is captioned NOT PHYSICAL.
  - **Crew end, First Ignition:** the working camera's azimuth (120°), 80° off the aft axis, because at
    50° the blades stand in front of the rings. The frame holds both rings' rims. One non-diegetic scale
    figure, the MPFB instructor at 1.78 m, stands on ring A's outer frame (radius 30.0 m by ray cast; the
    shell is at 28.7 m). It is captioned as nobody being outside during the burn. The rings take most of
    their light from the hot blades, so they read orange-grey against the dark shield back.
  - **Ring A habitation aisle, COAST:** the MPFB pair in their S004 outfits stands on the aisle deck in
    the sector frame. The instructor stands by the berths, turned back to the newcomer. The physical still is
    lit only by the S004 emitters.
  - **Proof:** the newcomer's eye view of the instructor. The fit is measured from the evaluated
    meshes in the sector frame: both pairs of feet on the deck within 1 mm; the instructor is 1.78 m tall
    and 0.12 m from the hygiene block, the newcomer 1.70 m tall and 0.14 m from Bunk_1.

  The staging and the framing are PROTOTYPE. It changes no geometry, look value or canon. Evidence:
  `runs/20261012T160000Z-m4` (five stills, `m4_look.json`).
  - **Constructed exterior under the physical light (2026-10-14):** `presentation/hero_look3.py` adds a
    functional-mark variant of the working three-quarter view (`tq_functional`: only
    `look.exterior.functional_materials` keep their colour, the rest proxy grey) and three assembly views
    with a non-diegetic 1.8 m figure (`asm_shield_rear`, `asm_ring`, `asm_roots`). The 1800 K hot faces
    give about 326,000 lm/m², about 2.5 times the sunlight, so the blades read first and light the
    aft-facing structure; the marks are assembly-scale cues. Evidence: `runs/20261014T1600Z-look005`,
    [LOOK005_PASS2_2026-10-14.md](../references/LOOK005_PASS2_2026-10-14.md).
  - **S02/S04 parts in the same grammar (S03 slice 1):** the casing access panels are ochre service covers, the
    casing straps and RCS nozzles are dark joints, and the dishes and the passive docking target are off-white.
    All five materials are functional marks; the pods, booms and sensors stay proxy grey. No owner row gives
    any other spacecraft colour, finish, marking or registry lettering (Drive read 2026-10-18).
- **Characters.** The figures and their cameras live in their own asset,
  `assets/characters/WF_CHAR_INDUCTION.blend`, which is never linked into the vehicle
  (`[characters]`, `characters.py`, `components/figures.py`).
  - The instructor is 1.78 m, in a Spacer suit under a fitted Great Union field vest
    with shoulder boards and a high collar.
  - The newcomer is 1.70 m, in an issued suit with a visitor band and a kit pack.
  - Both carry a seal collar, a safety-orange harness with an arrester ring, and an
    emergency mask.
  - S004A staging: in microgravity the instructor stands anchored on the deck band,
    head fore, and offers a hand to the newcomer, who comes head-first through the outer
    hatch.
  - `CAM_IND_GREETING` (profile) and `CAM_IND_GREETING_POV` (the newcomer's view) frame
    the scene. `entry_preview.py --views greeting greeting_pov` appends the asset in
    memory.
  - S004B staging: the newcomer lies on the treatment couch in ring A's work sector
    (`characters.couch()`), named `S004B_Newcomer_*`.
  - Only these two get figures (user direction 2026-10-08): the six crew of the tale have
    no figures; their stations stay as furniture.
  - The roles are fixed (Q49, 15!A104); identities, faces, bodies and outfits stay open (Tale WTF-16): the male instructor mesh is a
    PROTOTYPE rig, not casting.
- **Sequence and stills.** The induction runs through operating states
  (`[induction].sequence`, `human_entry.induction_sequence()`), the owner's Q48 answer
  (15!A89, 98!A66, BASELINE physical sequence; `[induction.doctrine]`):
  - Board DOCKED: arrival and spine with both rings stopped and locked at their index
    angles (14!A8).
  - The visiting craft may undock; the rings unlock and spin up to COAST.
  - The COAST tour: the despun transfer drum takes the newcomer from the stationary spine
    port and synchronizes with ring A (0.03 g at mid-depth), then the five sector stops at
    4 rpm and 0.50 g on the deck. Every move between sectors stays in COAST; no ring stops
    (15!H89). `induction_sequence()` checks this: the first step docked with the rings
    stopped, every ring stop held by one spinning state.
  Transitions carry no duration (not to scale); FUT-004's timeline takes the sequence as its
  pre-ignition segment, so First Ignition starts from COAST.

  `entry_preview.py --views ind_<stop>` renders one eye-level still per stop with the
  characters of its scenes and no review figures, labelled with the stop, its scenes,
  operating state and sources; the ring stops are drawn at the index angle. At the garden,
  burn-readiness and specialist stops the stop camera stands too close to the station, so
  the still takes a wider view (`characters.STAGE_VIEWS`). The stills and the shot
  `SH_INDUCTION` open ring A's transfer closures in memory; the shot cuts through the same
  views with captions from the sequence.
- **Route graph and runtime.** `human_entry.induction_graph()` writes the route into the
  rig as `induction_route` (since contract 18), with semantic IDs:
  - one camera rail of 171 waypoints over 186 m, each with its zone (entry, trunk,
    vestibule, tube, landing, aisle), leg and distance;
  - the eight stops (`WF.STOP.IND.*`), each with its rail distance, operating state and
    step, scenes and eye-level view (`characters.stop_views()`, from each stop's `view`);
  - the sequence steps (`WF.STEP.IND.*`);
  - three legs (`WF.LEG.IND.*`), each with its ladders (`WF.LADDER.A<k>.TUBE`, 65 rungs,
    and `.LANDING`, 9 rungs) and the openings it passes (`WF.OPENING.*`: the entry
    hatches, the spine port (its Q46 gate), the drum doors with the tube hatches and the
    sector hatches), each with its closure status. An opening's point is the rail waypoint at the zone boundary, not a hatch
    centre.

  The DOCKED runtime package appends the characters as static proxies, tagged with their
  scene; the Godot walk is described under Runtime representation.
- The unpicked variants live in `studies/induction_entry.py` (fit-out A–C),
  `studies/induction_characters.py` (instructors I2, I3)
  and `studies/induction_sector_fitout.py` (sector scheme B's exposed utility spine, Seraph's
  berth Sb).

## Production layer (M7)

M7 adds a generated L4 visual layer to one contiguous path: the primary port, the entry chamber and trunk node, the stationary
trunk, ring A's spin transfer, ring A's crew tube and ring A sector 1 (`[production]`, the detail packs `m7_spine`,
`ring_a_transfer` and `m7_ra1`, `production_detail.py`, `components/production.py`). Its source is the L4 definition in S&E 48!A23 (WF-022). It sits over the unchanged engineering
geometry and carries no load. It changes no pressure boundary, interface, volume or clearance.

- **Assemblies (stable IDs):** `M7.EXT.PORT`, `M7.ENT`, `M7.TRK`, `M7.XFR`, `M7.SPK` and `M7.RA1`, each a detail pack assembly in its
  own linked asset (see Modular detail). Each assembly family becomes one joined object, `Prod_<assembly>_<family>`, of
  `kind = production_detail` and `layer = PRODUCTION`, with `representation = REP_HERO`, its `m7_assembly`, its
  `surface_class` and `maturity = L4_VISUAL_ACCEPTED`. The owner accepted the six assemblies on 2026-10-20, after the M7.1 correction
  pass. The acceptance is visual and asset-level for this section only, not engineering GO. They are the production standard for later
  sections, whose new elements start as `L4_VISUAL_CANDIDATE` until reviewed. Physics-locked parts keep their PROTOTYPE labels and
  proxy grey (15!H120).
- **Scope:** only the engineering-flexible and artistic surface classes are detailed. `M7.RA1` is placed on ring A sector 1
  alone, parented to that sector's instance. The shared sector and interior components carry no production layer, so ring B
  and the other sectors stay as reviewed.
- **Switch:** `[production].enabled = false` rebuilds the assets without the layer, and the geometry diff against the baseline
  is empty. This was verified 2026-10-19 in run `runs/20261019T110757Z-quick` (0 changed, added or removed; rig changed only
  in its input hashes).
- **Built:**
  - `M7.EXT.PORT`: two flush ochre service covers beside the primary port (external hatch release and the docking umbilical), each
    with fasteners and a stencil, plus the D1 identification. They sit off the hull opening, inside the strap-free window round the
    approach aids and clear of them.
  - `M7.ENT`: replaceable wall-panel modules on dark carrier trays with quarter-turn fasteners in every free bay of the chamber and
    node walls, radial panels on the bulkhead faces, and housings round the light strips. All of it stays outside the valves' 1.08 m
    floor and off every fixture window. Stills: `presentation/m7_section.py`, before and after from one build.
  - `M7.TRK`: the same cladding component (`clad_bay`) in every free patch of every trunk bay between the route frames, off the branch
    openings (with `opening_margin_m`), handrails, lights, ladder, route stripe, placards and chevrons, plus housings round the
    light strips.
  - `M7.XFR`: ring A's drum lining, darker machinery panels on the outer wall above the crawl rail, beyond each tube opening's frame
    by `opening_margin_m` and off the rails, lights, transfer panel and placards. On the despun drum (anchor `WF-RING-A.DRUM.1`,
    `Drum_1`). The closures, door seal lands and guard rings stay physics-locked grey.
  - `M7.SPK`: ring A's sector-1 crew tube, radial run. Ring frames every 1.5 m and cladding between them, off the ladder, arrest rail,
    lights, hatch panel and fit-out. On ring A's rotor (anchor `WF-RING-A.ROTOR.1`, `Rotor_1`). The collar, elbows and sector hatch
    are unchanged.
  - `M7.RA1`: ring A sector 1's overhead. Removable service panels on trays in the bays of the route fit-out's overhead frame grid, off
    every item that reaches the overhead, the hatch opening and the landing well's column. Housings round the aisle lights. Nothing
    comes below -2.85 m. On sector instance `(1, 1)` (anchor `WF-RING-A.SECTOR.1.1`).
- **Runtime:** the production nodes (manifest v2: `layer`, `representation`, `assembly`, `maturity`, `surface_class`) are drawn
  within 28 m of the camera and fade out beyond (`godot/scripts/production_layer.gd`, in the walk). Measured cost: `references/M7_PERF_2026-10-19.md`.
- **Hologram styles (WEB-003):** the web viewer redraws the same meshes as the M5 subsystem hologram (overlay
  colour per subsystem, additive rim and scan) or the engine exposition hologram (one colour, rim glow), from `wf_holo.json`
  (`representation.py holo-style`: `shots/m5_subsystems.toml` and the SH_ENGINE_HOLOGRAM colour). Instance overrides only.
  The subsystem overlay colours are the sRGB encoding of the matching `functional_colors.py` function (WEB-005, owner
  2026-11-10), so holograms, Blender review colours and the website agree (docs/WEB_IDENTITY.md).
- **Value hierarchy (M7.1, owner 2026-10-20):** `[production.materials]` steps from inhabited panels (warm off-white, ~0.69 linear)
  through service panels (~0.45), machinery (~0.26) and structure and housings (~0.15) to trays and seams (0.05). Fasteners are dulled.
  No texture maps.
- **Interior light (M7.1):** in Godot the emitter lamps run at 0.65 of their manifest energy (`lamp_scale`, `-- --lamp-energy=<f>`),
  so the interiors stop washing out; the light count, range and draw calls are unchanged. Lamp shadows were measured and rejected:
  +1.6–2.0 ms, with blow-outs and hard wedges in the Compatibility renderer. The stills use AgX medium-high contrast at -0.4 EV,
  labelled. Emission is unchanged.
- **Evidence (2026-10-19):** all 49 route-sweep zones keep their pre-M7 least margins (`runs/20261019T120301Z-pipeline`).
- **Ring A safety:** ring A remains a FAIL comparator for casualty transfer (15!A221). The production layer depicts the
  healthy-crew training route and claims no rescue or pressure qualification.

## Modular detail

Production detail is organised in subsystem modules (`data/modules.toml`) and detail packs (`data/detail/*.toml`), each assembly in its
own linked asset (`assets/wayfarer/detail/WF_DETAIL_<assembly>.blend`) at a declared anchor, with its pack's own contract and publication
record (`references/modules/<pack>.json`); docs/MODULES.md. Every production assembly is a pack; the hosts build none themselves.
- Habitat engineering: each ring is its own asset, `WF_HABITAT_A` (WF-RING-A) and `WF_HABITAT_B` (WF-RING-B), with its rotor, control,
  hub, drum, crew tubes, frame, spokes and sectors. `WF_HABITAT` is the assembly that links both at the ship origin and holds the
  whole-habitat rotor actions. The split (2026-10-23) changed no geometry: every object moved verbatim (fingerprint split proof),
  evaluated geometry at every pose and the runtime manifest, node IDs included, are identical, and the stills are pixel-identical.
- `m7_spine` (M7.EXT.PORT and M7.ENT on the SERVICE origin, M7.TRK on the CREW_TRANSFER origin), `ring_a_transfer` (M7.XFR on the
  despun drum `Drum_1`, M7.SPK on `Rotor_1`) and `m7_ra1` (M7.RA1 on sector `(1, 1)`): the M7 section, `L4_VISUAL_ACCEPTED`, scope M7.
  Migrated without change (2026-10-22 and 2026-10-23): identical generated elements, a fingerprint relocation proof, identical evaluated
  geometry with the rings turned, the drum synchronized, HIGH_POWER and DOCKED with every closure open, an identical runtime manifest
  (frames included; the XFR/SPK node IDs changed with the lineage) and pixel-identical stills.
- `m8_forward` (M8.BROW.AFT, M8.CROWN.RIM on the FORWARD_SHIELD origin): M8.1, `L4_VISUAL_CANDIDATE`, scope M8, static with the Crown
  in every state; migrated with the same proofs and an unchanged `m8_readback`.
- `rad_frame` (RAD.FRAME, WF-THERMAL, L4_VISUAL_CANDIDATE): how the sheet hangs in its truss and how heat reaches it, 703 elements in one
  detail asset linked once into the blade component, so all three blades share it. Attachment: at each transverse frame, five band
  clamps per truss face each carry a tapered flexure hanger down to a foot on the sheet's bay joint, with diagonal webs between them and
  haunch plates at the truss nodes. Heat path: on the feed and return root trunks, a tee at each HOT fin manifold (left out where a bellows,
  the feed end, an H6a branch or a section valve already sits) and one capped service union per bay; section isolation stays with the H6a
  valves. The blade is fixed, so nothing deploys: paired dark bands on the root chords mark the stops of each axial slide, its only travel.
  Every fitting ends at the aft-outer cut, whose edge carries the guard. Footprints lie inside a 0.125 m non-emitting bay joint, beyond
  the blade's edges or in the plan shadow of a trunk or chord already there: the cells, their planform (radiator area) and the health
  overlays are unchanged; the hangers' and webs' effect on view factors is not computed (OPEN). The ship-scale frame rhythm is carried
  by value: the blade frames and edge chords have their own display material `BladeFrame` (same review colour as `Structure`) and, with the
  joint beads (`ExpansionJoint`), take the light `xf_frame` family over the dark COAST sheet in the grammar look.
- `ra2_equip` (RA2.EQP, WF-RING-A, L4_VISUAL_CANDIDATE): a transverse cable tray down the centre of each of the four fit-out frame bays of
  ring A sector 2 (WORK_MEDICAL_OPS), broken round every item within 2 cm of the overhead, the hatch opening and the landing well, with
  a junction box at each run's ends (45 elements), all in the overhead band (-2.90 to -2.85 m), on sector instance (1, 2) only.
  Below the trays (issue 186) three more assemblies on the same sector instance, all against existing furniture and bulkhead faces: RA2.STO, twelve labelled
  locker doors with flush cups on the through-passage, three soft bags lashed behind a fence rail and a strap-in card beside each burn
  couch; RA2.SVC, drawers with lock bars and a foot rail on the laboratory bench, a supply unit and a medic pack under the couch, removable
  units and a foot rail under the consoles, lap belts, the waste door's seal, latch and filter cap, and four flush deck panels in the aisle, beside the line where the suited body touches the deck;
  RA2.FWB, on the forward bulkhead between two grab rails a socket plate (power, data, air, vacuum), an access cover and the duty board,
  at the couch's head a monitor (illustrative trace) and outlets, and between the benches wall pockets and a hand vacuum. The screen keeps
  every part out of the aisle, strips, passage and well (flush fronts stand at most 2.1 mm into them) and out of the furniture and fit-out.
  Labels name stowage places, not a stock list; no load, power, pressure, stock or mass claim.
- `ra3_garden` (RA3.GDN, WF-RING-A, L4_VISUAL_CANDIDATE): the first cultural pass (S8b Z1) of ring A sector 3
  (LIFE_SUPPORT_GARDEN_COMMON), on sector instance (1, 3) only. Garden (issue 46): every tray is planted in rows by `trays` (chard, two lettuce
  mixes, tomato; `crop_rows`, crop choice and spacing PROTOTYPE) over a dark substrate bed (`garden_bed_m`), under pink-white grow-light bars. Mess: a
  planked long table with place mats, bowls and a herb trough, seat and back cushions on both benches and a fiddle
  rail round the table (a spill lip for Coriolis and burn transients); on the outer wall above the far bench a rail with twelve equal cups
  and twelve equal cubbies, each with a rolled cloth; two daylight panels over the table in the overhead frame bays,
  clear of the supply diffuser. Garden rack: two grow-light bars under the lid and under each tray. ECLSS bay, in its 0.06 m service
  recess: a GU-standard LIFE SUPPORT resource board with WATER, O2 and CO2 gauges (illustrative levels; the hook for the UJ-004
  learning station) and the bay's ECLSS string as five removable unit fronts (fasteners, a pull handle clear of the service lines, a
  colour strip and a label; the sector's three overhead service lines end on the tops of the upper units at y −1.80 with a stub and a
  bulkhead flange into each unit front, so no line crosses a unit front): CO2 SCRUB (amine swing beds), O2 GEN (water electrolysis), WATER (distillation, multifiltration,
  catalytic oxidizer), CO2 REDUCE (Sabatier) and TRACE (contaminant control), each a packaging envelope 0.30–0.42 m deep behind the
  face, and an orange maintenance tag. One string per Garden sector (ring B's through rb_fitout), each sized for six people from the
  owner's 41 study rates (`pack_ra3_garden.eclss_string`, PROTOTYPE): 5.0 kg O2 and 6.0 kg CO2 a day, 25 kg of water turnover;
  electrolysis 5.7 kg water and about 1.7 kW at 60 % of the higher heating value; the Sabatier reactor, limited by the electrolysis
  hydrogen, reduces 3.5 kg CO2 and returns 2.8 kg water a day, venting 1.3 kg methane, and 2.5 kg CO2 a day goes to the Garden or
  overboard (OPEN). At 1.7 × nominal, the ISS OGA's ratio, one string carries 10 people, so either ring's string carries the crew and
  the two carry the 41 stress case of 12. Unit masses, volumes, powers other than electrolysis, and the water processor's recovery stay OPEN. Its screen keeps every part off
  the aisle, the access strips, the through-passage and the landing well (unless in the overhead band), off the leaning outer wall and
  out of every whitebox part and fit-out item; no clearance, interface, light level or growing area changes.
- `ra2_work` (RA2.WRK, L4_VISUAL_CANDIDATE, S8b Z2) on sector instance (1, 2), below the `ra2_equip` trays: an ops screen with a
  bezel and an "OPS k" number per chair on the display wall, lit with ship, ring and systems marks (illustrative, no live value), and a
  keyboard on the desk (one exported node per station, `Ops_1–3`); an examination lamp on an arm over the couch;
  chest and thigh restraint straps over the medical mattress; a drawer-line front, the red cross and a MEDICAL label on the medical
  stowage; on both tool walls a dark shadow board with real tool shapes over pale outlines, each on a tether, a task lamp under the shelf
  (`Lamp_<bench>`), parts bins and a maintenance tag (`Tools_<bench>`).
  On the workbench (S05, 2026-10-31) a contained fabrication cell (`Fab`): a sealed cabinet for the printer or mill with a window and two
  glove ports facing the aisle, ducted to a HEPA / carbon filter box beside it with an ochre cartridge cover, so spares are made without an
  open process in the cabin. Machine, power and stock OPEN (G03).
- `ra_quiet_cabins`, `ra_gym` and `ra_clinic` (L4_VISUAL_CANDIDATE, #400) furnish the bays at 15°, 75° (second part) and 90° of ring A.
  Three cabins with beds on soft mounts behind sealed sliding doors; a gym whose
  track is the ring's own deck, with a belt runner, a flywheel, wall bars and latched weight balls; a clinic with a walk-through scanner, a
  treatment bed and a life-size figure that wears the seven Burnmods (fiction) as seven layers. Beds, doors and loose things are held with
  spin, under thrust and without either. `room_frame.py` is the frame they are built in and checks the free floors; `rest_places.py` lists where
  the crew can stand, hold on and lie; `crew_routines.py` leads its rounds through these places.
- `rb_fitout` (RB1.BRT, RB2.WRK, RB3.GDN, L4_VISUAL_CANDIDATE): ring B's three sectors take ring A's berth, work/medical/ops and
  Garden/mess passes by one definition (ring A's builders and checks, names RB*, berth numbers B1-k), so either ring has places for all.
- `ra1_berths` (RA1.BRT, L4_VISUAL_CANDIDATE, S8b Z3) on sector instance (1, 1): per berth a mattress, a sleep-restraint strap, a
  pillow, a folded blanket, hand loops, a pocket strip with a book and a tablet, a pleated curtain on a rail across the berth mouth drawn back, a stencilled "A1-k" number, a free/taken slide, a towel and a pressed
  leaf; the same linen and curtain cloth in every berth, so none has an owner; the hygiene cubicle's door skin, pull and label. Soft goods stay within 0.14 m of their berth's walls and platform; every pack keeps the aisle, strips, passage and well clear.
Both candidates were built in parallel on separate branches that touched only their own packs, then merged without conflict.
Approved hand-authored meshes can be committed as glTF data under their pack (`data/detail/<pack>/*.glb`) and are then rebuilt from a
clean checkout; none is committed yet.

## Exterior production layer (M8.3)

M8 applies the accepted M7 production system to the exterior, starting with the Bow Shield's aft face and the Aegis Crown rim
(`[production.m8]`, same pure module and generator as M7, user brief 2026-10-20). Owner evidence and its limits are in source
`m8_exterior_identity`. M8.2 (Phase 4 S3, 2026-10-24) is the owner-requested revision of M8.1 in the selected exterior grammar
(`[production.exterior]`), keeping its bay/module construction. M8.3 (#187) lays the Bow Shield panels out round the handling fixtures. Every M8 object is `L4_VISUAL_CANDIDATE` until the owner's art review; nothing is engineering GO, and the shield's
thickness, protection performance and structural mass stay unqualified (S&E 36, Eye 40).

- **Switch:** `[production.m8].enabled` is independent of `[production].enabled`. Off rebuilds the assets with an empty geometry diff
  against the accepted M7 baseline (verified 2026-10-20, `runs/20261020T1300Z-m8-off-quick`: 0 changed, added or removed).
- **Assemblies:** `M8.BROW.AFT` and `M8.CROWN.RIM`, the detail pack `m8_forward`, linked into `WF_FORWARD_SHIELD` at its origin. Objects `Prod_BROW_AFT_<family>` and
  `Prod_CROWN_RIM_<family>` (panels, frames, closeouts, caps, boundary, fasteners, markings, lane_lines, trays): one joined mesh per
  family, 12 objects,
  `kind = production_detail`, `design_class = ARTISTIC` (the layer over the shield), `production_scope = M8`, their own maturity and a
  Godot draw range (`detail_range_m`: 1500 m for panels and frames, 160 m for fasteners and lettering).
- **Bow Shield aft face:** panel modules on the skin's aft face between the existing joints (`brow_panel_joints`), 30 mm aft of it, inside the
  truss envelope and off the forward chords by member radius plus the shared clearance. Each Crown bay's 30 deg of Bow Shield is one module:
  a 10 deg service lane on the bay azimuth (the crawler side, 50!AG-A02) between two structural columns of light shell cladding, and a
  graphite protected-equipment band over the hub, EYE mounts and Lance root inside r 11.2 m with a dark closeout groove at its edge.
  The lane is a mid-value deck with a GU deep-blue boundary line along each edge (functional wayfinding) and an exposed graphite utility
  tray (0.30 × 0.14 m, power and data to the Crown bay, routing PROTOTYPE) on brackets inside each line, broken at the ring-chord
  keep-outs. Ochre inspection caps at the forward-chord nodes; stencils `S01..S12` (1.06 m, off-white on the graphite band) and `Cnn SERVICE LANE` (0.48 m, off-white on the deck).
  The panels depict the existing aft-face panelization; they add no plate, mass or access commitment.
- **Panel joints and fixture access (M8.3):** each of the 216 handling fixtures (`forward_shield.brow_panel_fixtures`) stands in a service
  port of 0.27 m opening radius: a plate with a guard collar, alignment ticks, a worksite socket and a tether loop, in a 0.9 m service row
  whose seams follow the fixture. Cladding panels are pressed fields on a clamping rim, held by seam clamps and captive rim bolts over a
  dark carrier; the lane deck is bolted inboard of its trays. Handrails run along the tray covers and from the lane to each fixture beside
  it. The pack's screen fails when any part comes within 0.25 m of a fixture's axis. Interfaces, fit and loads are OPEN.
- **Crown rim:** a sector module per bay on the housing's aft plate and the rim girder. A graphite doubler frame round the existing ochre
  carriage-service hatch, three replaceable access panels on each side in light shell value against the graphite housing, off the
  partition ribs, with fasteners; thermal-break closeouts at the plate's joints with the inner wall and the rim girder; and markings: a
  charcoal boundary half-stripe (0.24 m) at each partition (two modules make one stripe, split round the rim beacons), the sector number
  `Cnn` (1.38 m) wrapped on the rim girder and the hatch stencil (off-white, 0.28 m: the service-stencil height capped by the band above
  the doubler). Bay 1 was built and
  gated first; then all twelve. The shutters, port covers, carriages, emitters, launchers and their travel, the windows and the Crown
  ports are unchanged; repeating the module qualifies no sector mechanism.
- **Silhouette and clearances:** M8 reaches r 45.0043 m (marking film on the rim girder; the engineering rim is 45.0002 m), so the 90 m
  silhouette is unchanged. Nothing lies on the sunward side of the skin's aft face (closest 30 mm aft). The BVH readback finds no overlap
  with any of the 440 forward engineering meshes (`validation/m8_readback.py`). The EYE wells, ports and shutters, the Dust Lance, the
  disruptor layer and the Crown housing volume are untouched.
- **Exterior materials:** the shared families `[production.exterior.families]`: shell cladding and access panels, structure lane deck and
  tray brackets, graphite protected band, doubler and trays, ochre caps, blue lane lines, dark closeouts, charcoal and off-white marks.
  No livery and no registry; GU WAYFARER 001 stays a provisional casing and dock stencil (15!A216, A225), not used here.
- **Stills:** `presentation/m8_exterior.py` renders each view with the layer off and on under the same camera, one 1 AU-class sun
  from the aft hemisphere (direction a labelled presentation choice) and the COAST editorial +2 EV of 15!A222, plus an x-ray cutaway
  (engineering clay, M8 amber).

## Habitat ring exteriors (Phase 4 S4)

The detail packs `ring_a_exterior` (WF-RING-A) and `ring_b_exterior` (WF-RING-B) put the selected exterior grammar on both rings so they
read as assembled, maintained, inhabited pressure structures by value and rhythm, never by size or position. One shared pure module,
`ring_exterior.py` (WF-HABITAT), builds the 15° segment module in the rotor frame (anchors `WF-RING-A.ROTOR.1`, `WF-RING-B.ROTOR.2`), so
the detail turns with its ring; each ring has a forward (+u) and an aft (−u) flank assembly (`R<A|B>.EXT.FWD`, `.AFT`), each claiming
only the slab between the frame flank and the 2.15 m sweep. All `L4_VISUAL_CANDIDATE`, PROTOTYPE: no load, shielding, mass, balance,
pressure boundary or mechanism.

- **Segment module (24 per ring, both flanks):** light shell cassettes 20–60 mm off the flank between the joints; a mid-value joint cap
  either side of every 15° joint over a dark 80 mm joint gap (the frame rhythm); at each structural spoke a graphite node housing with
  an ochre service cover; over each pressurized segment a calm shell panel on the pressure face in its 0.25 m recess (10 mm off the
  sector skin), a muted amber occupancy band, the text-only sector ID (`A1..A3`, `B1..B3`, 1.06 m) and a GU deep-blue identifier bar.
  246 elements per ring; accents blue 0.06 %, amber 1.3 %, ochre 0.6 % of the detail area.
- **Rotating identity (habitat ring refinement, 2026-11-02, PROTOTYPE).** Only rotating parts carry these, so each ring reads as an
  inhabited, turning wheel against the stationary Q45 collar, fuel mains and tank farm round it:
  - *Spin index:* a dark block flush in the rim face on the first half of every 15° segment outside the pressure segments, 0.25 m of
    light frame at each rim edge (`habitat_ring.construction.index_edge_m`, frame class `index`, `RingSpinIndex` → xf_mark), and the
    same rhythm on both flanks' outer edge (r 28.98–29.92 m). At 4 rpm the rim passes at 12.6 m/s, so the blocks stream in the runtime.
  - *Crew viewports:* four per sector flank (48 in all) in the pressure-face recess, centred at standing eye height (floor − 1.55 m),
    0.40 m clear pane in a 0.11 m frame, an armoured external shutter on two guides that slides 0.72 m toward the hub (a stable pattern
    leaves some closed); the pane shows the warm cabin light (`xf_viewport`, the families' optional sixth value is an emission
    strength). The pressure-skin penetration, pane stack, seal and shutter drive are OPEN.
  - *Spoke service trays:* on each structural spoke, between the twin rails, a graphite tray with three insulated lines (water,
    coolant, power/data), clamps every 2.4 m and ties to both rails, plus a run along the drum from the rotating half of the rotary
    coupling: where the coupling's rotating side goes. Routing and media are OPEN (OD-002).
  - *Inner-face blankets:* off-white beta-cloth blankets on the frame's inner face (|u| 0.95–1.90 m), cut back 1.6 m round every spoke
    root and crew-tube opening. Lay-up and thermal credit OPEN.
  Assemblies `R<A|B>.EXT.TRAY<060|180|300>.<IN|OUT>` and `R<A|B>.EXT.BLANKET.<FWD|AFT>` in the same packs. Rotation clearance over a
  full turn ((x, r) half-plane, vertex-sampled): the ring's own minimum is unchanged (0.015 m, the touchdown cartridges by design); the
  index, viewports and blankets keep ≥ 2.6 m from stationary structure, the outer trays ≥ 1.2 m, and the drum runs end on the rotating
  coupling half, 0.08 m from its stator (the coupling's own running gap is 0.04 m). The patterns are 3-, 24- and 3-fold symmetric
  (no first-order imbalance); their mass is unbudgeted like the rest of S4.
- **Screens** (`ring_exterior.check`, `check_hub`): every vertex inside r 24.5–30.0 m and |u| ≤ 2.15 m, outside the frame body except the
  recess panels and viewports, and no part in a sector pressure envelope; trays and blankets inside r 24.5 m, the sweep and off the crew
  spokes; the envelope screen keeps each assembly off ring A's crew-tube pack. The M4 construction inside the frame (joints, webs,
  cassettes, covers, nodes, rim band), the spokes, crew tubes and hub are unchanged apart from the rim index.

## Continuous ring circulation (CIRC-001)

The owner's design direction of 2026-10-26 (no owner row yet) makes continuous circulation a requirement: every crew member can walk the
whole circumference of either ring and back. `ring_circulation.py` (`[ring_circulation]`, all PROTOTYPE) joins each ring's three
pressurized sectors into one walking circuit while every sector stays an independently closable compartment. Plan:
`references/RING_CIRCULATION_PLAN.svg`; fit screen `python3 src/wayfarer/ring_circulation.py` (`references/p1_ring_circulation.json`);
renders `presentation/circulation_preview.py` (whole ring with the fill cut away, eye level in a corridor and in the through-passages).

- **Through-passage.** Every sector has a tangential passage at x −1.15..−0.40 m (sector frame), between the aft couch row and the
  berths, stations, Garden rack and landing well, from side wall to side wall across the aisle. It is the only band free in all three
  functions; the work and Garden couch-2 lockers now end at x −1.15 m like the habitation ones, the Garden rack starts at −0.40 m and
  the mess runs −0.40..1.35 m, and the landing well is 0.80 m long (x −0.40..0.40), 0.20 m each side of the 0.40 m ladder. Seraph's habitation niche (Q51 slot) lay in that band: it moves to a reserved alcove (0.80 × 0.55 m) on the
  corridor side of that sector's −z door, still beside the berths but outside the sector boundary, and is not built (owner to confirm).
- **Doors.** A sliding pressure door in each sector side wall (0.75 × 2.00 m clear, the width beside the landing well; it passes a
  rigid litter with its bearers' hands and a 1.90 m bearer upright with 0.05 m, not the 0.86 m suited envelope) and one in a pressure bulkhead at each structural
  spoke node, half way along each fill. Leaves slide aft into pockets in the flank frame and the bulkhead, seat on their frames and are
  normally closed. Per ring 9 doors and 9 compartments (3 sectors, 6 corridor halves of 56 m³).
- **Corridors.** One per fill, from the side wall of one sector to the next (about 53 m each, 159 m per ring), 0.90 m clear (the sector
  aisle) × 2.10 m (interior.min_headroom_m), centred on the door band, so aft of the ring plane. The floor is the cylinder through the
  sector deck plate's edge (r 28.152 m): the threshold is flush and the corridor is level in spin gravity (0.504 g). Inside the liner
  0.15 m of utilities over the ceiling and under the deck; the tunnel cut in the fill keeps 0.10 m round the liner. The fill's
  construction (`habitat_ring.frame_mesh`) is split round the tunnel: the web frames become portals and the spoke-node housing splits
  round it; each cut frame is a portal with a collar lining the opening (0.06 m, 0.08 m at the node; CIRC-C7 hand check:
  the 1.5 g spoke load's torque on the ring box, 405 kN at 2.75 m, gives 116 MPa in the collar against a 200 MPa PROTOTYPE working stress;
  `ring_circulation.portal_check`, FEA OPEN). Light strips every 3 m (the route's cabin light class) and a handrail on the forward wall. Shirt-sleeve only: suited crew
  keep the crew tubes.
- **Casualty route.** The corridor is the ring's inter-sector casualty route (D02 study 2026-10-31,
  `references/evidence/d02_coverage_2026-10-30.md`): a rigid carrier, preferably the vacuum mattress, is stood upright over its foot in
  the door band, turned and lowered along it, carried through the doors and corridor, and slid sideways to the garden sector's fold-down
  care couch. No bend is needed. With the 0.75 × 2.00 m doors every carrier passes with 0.05 m or more (PASS); suited casualties do not
  fit.
- **Interior language.** The corridors take the sectors' scheme A grammar (`ring_circulation.fitout`, depiction only): the sector deck
  and overhead finishes, flush dark frame strips across walls and ceiling at the sectors' 0.70 m overhead-frame pitch, the blue route
  band along the floor by the forward wall and safety-orange trim round both faces of every door opening. In the runtime each door
  carries a sign on both faces, "here > beyond" by compartment (A1, AC1a, ...). The cultural pass (31_ARCHITECTURE) waits for the
  whitebox review.
- **Consequences (budget(), PROTOTYPE estimates).** Pressurized volume +338 m³ per ring: both rings 434 → 1,111 m³ gross, 2.4 × the
  BASELINE 400–460 m³ maximum; atmosphere +641 kg at 80 kPa and 295 K. Mass about 40 t for both rings (liner 15 kg/m², deck, 18
  doors, fit-out), 12 % of the 330 t rotating allowance and not budgeted; at the sectors' areal mass it would be 301 t. Spoke axial load
  and spin energy grow with it (+49 kN per spoke at 1.5 g). The tunnel takes 507 m³ of each ring's 2,249 m³ fill, leaving room for the
  80 m³ of rotating water per ring. Aft down (rings stopped) a corridor is a 0.9 m high tunnel, so it is not one of Q47's essential
  1.5 g routes: those stay the crew tubes and the spine.
- **Conflicts (conflicts()):** 12!A13 (BASELINE: pressurized rooms only in sectors), the 400–460 m³ gross envelope (BASELINE), the
  330 t rotating allowance (PROVISIONAL), Seraph's niche slot (Q51 ACCEPTED, dimensions OPEN), the frame load path (OD-016 OPEN), the
  re-blocked lockers and Garden rack (PROTOTYPE, Q50 tray area). The docked rule (14!A8) means a ring walk from the station needs
  undocking first. Nothing here is canon.
- **Benefits weighed.** Each sector gains two level exits besides its crew tube (egress and fire isolation by door), the crew can move
  between sectors of a ring without two crew-tube ladder climbs (about 20 m each), and the fill cassettes become reachable in shirt sleeves. Against them:
  the volume, gas, mass and leak paths above, through-traffic in the habitation sector's sub-aisle (between the other two sectors the
  shorter way avoids it; a full circuit cannot) and less water beside the crew in a corridor than in a sector.
- **Decision (CIRC-D1, 2026-10-31, PROTOTYPE).** Kept, by Claude under the owner's delegation: two level exits per sector and the
  D02 care route, which passes in all 24 states only through the corridors, outweigh the unbudgeted 40 t and 641 kg; the shell stays
  an internal liner shielded by the fill. Trade-off and conditions: `references/evidence/circ001_tradeoff_2026-10-31.md`. The owner rows
  above still report the conflict until the owner canonizes or rejects it.

## Galley, long table and wash room (LIVING-BAYS)

Three detail packs furnish ring A's places at 315, 330 and 345 degrees (`ra_galley`, `ra_long_table`, `ra_wash`). All are PROTOTYPE.
`src/wayfarer/living_bays.py` holds their common frame, the fall in the spinning ring, places for the crew's routines and
`wf_living_rooms.json`, which the walk reads and which is written only when a pack is on. The packs' numbers stay in their own files.

- **Galley.** Soup poured from 0.52 m above the bowl lands 7 cm beside the plumb line. Pots, boards and all twelve bowls are clamped or latched.
- **Long table.** Twelve seats on six cradles. In spin each cradle stands square to its own floor, so the table bends with the ring; a
  quarter turn about each cradle's own pivot lines the tops up flat for thrust. The bowls go back to the galley before the turn.
- **Wash and laundry.** Shower water let go 2.04 m up lands 0.54 m beside the point under the head, inside the tray. The washers' axes
  lie along the ship, like the ring's own, so the turning ring does not twist them. They stand at the end away from the berths and do
  not spin while the door `CIRC.A1N` is open.
- **Ring B.** `ring_b_survival` repeats the wash room at ring B's 345 degrees. That ring turns the other way, so the same water lands 0.54 m to
  the other side, and the tray and drain are mirrored.

- **Pins of the cradles.** With both seats taken at 1.5 g a pivot pin carries 1.9 kN and the lock pin up to 6.9 kN. Standing out 20 mm, a pivot pin
  of 12 mm bends to 113 MPa and a lock pin of 16 mm to 172 MPa (`living_bays.pin_stress_mpa`, hand check without joints and fatigue).

Open: the material of the pins and the measured mass of the three rooms; the ring's mass still counts 1,000 kg for each (RING-BAYS).

## Ring B route in the M7 grammar (Phase 4 S8a)

The detail pack `ring_b_transfer` (WF-RING-B) gives ring B's route the accepted M7 standard (owner P4-INT zone Z4: ring B transfer and
first sector): `RB.XFR` lines ring B's despun transfer drum (`WF-RING-B.DRUM.2`), `RB.SPK` clads the radial run of the crew tube to
sector 2, the sector of ring B's spine port (`WF-RING-B.ROTOR.2`), and `RB.SEC` is sector 2's overhead service layer
(`WF-RING-B.SECTOR.2.2`, WORK_MEDICAL_OPS: its fit-out sets the keep-outs). One definition serves both rings: the shared pure module
`m7_route.py` (WF-HABITAT) holds the drum, tube and sector layers parameterised by ring, sector and function, moved unchanged from ring A's
packs, whose output is identical (fingerprint: no object changed). Drum 66 elements (the 0.90 m openings leave more lining than ring A's
1.6 m), tube 841, overhead 88; every M7 screen passes. `L4_VISUAL_CANDIDATE`: the M7 acceptance does not extend to these assets. Ring
B's closures and rescue path stay HOLD (15!A197, OD-032/034/040) and physics-locked proxies; the 0.90 m port, necks and bulkheads are
unchanged.

## Spine casing (Phase 4 S6)

The detail pack `spine_casing` (WF-SPINE, assembly `SP.CASING` on `WF-SPINE.HULL.ORIGIN`, vehicle frame) makes the aft body casing
read as a serviced keel in the selected grammar. `L4_VISUAL_CANDIDATE`, PROTOTYPE: no load, mass, shielding, pressure boundary,
opening, interface or mechanism.

- **Casing modules:** five modules (K1–K5, aft to forward, about 36 m each) between the casing ends and the four primary-cage frames
  the radiator bay stays bear on (bays 2, 4, 6, 8), so the blade frame rhythm continues round the body. Each boundary carries a 0.60 m
  mid-value frame band, broken across the keel lanes like the hoop straps. In the grammar the raised casing straps take the light-mid
  frame value (`xf_frame`), so the panel fields stay calm and the module bands lead.
- **Followable route:** each blade's SP-51 crawler track (graphite rails and stops in the grammar) runs on a 0.70 m mid-value rail bed
  from the thrust ring to the blade front; each of its seven stops has a GU deep-blue approach marker either side of the bed and a
  text ID (`C<track>-<stop>`, 0.48 m). The DS-13 track (operations HOLD) and its docks are unchanged and undressed.
- **Module numbers:** `K1`–`K5` (1.38 m) at each module's aft end on the three bisectors between the blades; the ship name runs
  along K3 (S9, next section).
- **Screens** (`pack_spine_casing.check`): every element inside the casing x range and within 0.12 m of the casing, off every hull
  opening (plus 0.25 m) and access panel, and at least 0.05 m from every fixed exterior part (survival masts, terminals, trackers,
  crawler rails and stops; drone rails, docks and units; service fittings, docking corridors and the shield spokes' aft members).
  102 elements; blue 1.1 % of the detail area.
- **Exterior hardware in the families:** the SP-51 crawler hardware, the SP-53 survival terminals and the A29 star trackers map to
  graphite machinery, like the S02 RCS pods, antennas and sensors.

## Phase 4 materials, markings and wear (S9)

The grammar look (`hero_preview.dress(grammar=True)`) and the runtime exterior (Godot `flight.gd`, manifest `look.exterior.grammar`
from `look.runtime_grammar`) apply the same `[production.exterior]` data. Depiction only: no geometry, coating, capacity or canon change.

- **Library coverage:** every exterior-visible generated material has a family or keeps its own look (probe of the saved vehicle):
  the 450 K warm panels take the dark thermal depiction (no capacity credit), the coolant trunks, bellows and the hub's rotor-interface
  parts graphite, the crew tubes, transfer drums and the port neck light shell; `none` now keeps the material's own colour (the
  exterior lights' lenses). Hatches and closures stay proxy grey (physics-locked); the engines, tanks, shields and beams take the
  material they are made of (docs/MATERIALS.md "The ship's outside").
- **Ram face** (`[production.exterior.ram_face]`, ILLUSTRATIVE, OWN-P4-LOCKED (b)): on the forward-facing faces of the disruptor layer and
  the Bow Shield skin, a running-bond tile pattern (1.6 × 0.8 m, dark 30 mm seams), each tile's value varied by ±4.5 % and 3 %
  of the tiles a fresh repair; no tile size, layer or repair-rate claim. `fractal_shield.pattern = "running_bond"` selects it; the
  default is the fractal shielding below.
- **Fractal shielding** (`[production.exterior.fractal_shield]`, PROTOTYPE, user brief 2026-10-27; reference `fractal_shield.py`): the
  same ram faces read as the replaceable facing plates of the segmented Bow Shield laminate (`forward_defense.regenerative`). Flat-top hexagonal
  plates of 2.4 m side (one centred on the axis, projected along X; the cone is within 5° of the plane) with 80 mm dark gaps; each plate
  is six triangles (30 mm spokes) subdivided Sierpiński-fashion to depth 4 (sides 1.2, 0.6, 0.3, 0.15 m; grooves ×0.75 per level), each
  triangle subdividing with chance 0.85 from a stable integer hash. The centre triangle of every subdivision is a 1.5 mm recessed face,
  grooves are 3 mm V reliefs and the plate gaps 6 mm: 4.5 mm in all, within 10 % of the 50 mm disruptor sheet, never an opening. A
  0.11 m tri-clamp sits at every other plate corner (each clamp holds three plates, each plate hangs on three), so a plate is replaced
  alone. A plain collar of 0.35 m (0.5 m at the rim) surrounds the EYE wells and their layer ports, the Lance root and the Crown skin
  windows and layer ports. Each level fades in once its triangles span 4 px (fwidth): hexagons and plate tones from whole-ship
  distance, spokes and the first levels at subsystem distance, the finest triangles near a person. Shading and procedural normals only;
  the skin, layer, thickness, openings and clearances are unchanged and no shielding, mass or stack value is claimed
  (`forward_shield.stack` stays OPEN). One GLSL file, `godot/shaders/fractal_shield.gdshaderinc`, serves the Godot flight look
  (`p4_exterior`), the walk (`WfFractalShield.apply` on the exported Shield and DisruptorLayer materials, keeping their colour and alpha)
  and Explore Ship (`web/viewer/shield.js`, the file copied into the site as `shield_file` with build.json `shield`); the Blender grammar
  look builds the same formulas as nodes (`hero_preview.fractal_nodes`, Blender white noise for the hash, fixed footprint, Bump node).
  `python3 src/wayfarer/fractal_shield.py [--png out.png --centre y z --half m]` prints the fit screen and draws a preview raster.
- **Exterior production families** (2026-11-01, depiction only): every thermal surface reads by its own finish: the HOT blades keep the
  black COAST depiction, WARM/LOW are matte white ceramic (`xf_ceramic`, two panel lots), the bulkhead layers polished Mo, Ti and gold
  foil (`xf_foil_mo/ti/au`, two lots each), its trusses near-black C/C; the cryogenic vessels wear quilted aluminized MLI, metal side out
  on hydrogen and deuterium (`xf_mli`), gold polyimide side out on helium-3 (`xf_mli_gold`), and the transfer lines insulation wrap
  (`xf_insul_line`); deck and guides bare titanium, skirts carbon fibre, valves and cryocoolers graphite.
  `[production.exterior.surface]` adds foil pillowing, MLI quilting and crinkle and ceramic lot jitter to the review stills
  (`hero_preview.finish`); the hero look, the website and the games draw the ship skin instead (docs/MATERIALS.md "The ship's outside"). The
  coatings' optical data stay in `[radiators.zones]`; a shader qualifies nothing.
- **Wear layer** (`[production.exterior.wear]`, off for the Y155 launch baseline): handling grime on service covers, heat staining on the
  root boots and blade frames, load marks on structure and machinery, faint weathering on shells; on the ram face denser repairs, more
  tile variation and pitting. A world-space noise with a soft threshold per family; Blender and Godot use their own noise, so the
  pattern differs in detail but not in where or how strongly it appears.
- **Ship name:** `G.U. WAYFARER 001` (text only, no G.U.C. or crest; the provisional casing stencil of 15!A216/A225) along casing module
  K3 on the three bisectors, 3.06 m cap height (the 300 m class, capped by the module length), bent onto the casing like the module
  numbers and stop IDs (`spine_casing`).
- **Runtime:** X in the timeline cycles the exterior looks: the grammar (Y155 baseline), the grammar with wear, the FUT-003 proxy grey,
  off. `godot/shaders/p4_exterior.gdshader` carries the ram face and the wear; plain families are standard materials; pack (`Prod_`)
  materials keep their exported finishes. Exterior packs draw each family to its scale tier (`detail_tiers`: segment rhythm, module
  bands, routes and numbers to 6 km, covers and markers to 1.5 km, clamps to 160 m); interior detail keeps 28 m.
  `flight.gd --capture-p4=<p4_review.json>,<dir>` renders the Blender review cameras in the runtime for the parity check (under
  Xvfb with the Compatibility renderer: same families and markings; more tile contrast and no bounce light than Cycles). The look
  materials draw both sides, like the exported materials they replace. The headless runtime check `flight-grammar` binds every look.

## Phase 4 hero set (S10)

`presentation/p4_hero.py` renders the five hero moments of the plan from the saved master assets in the grammar look: S004 induction
(DOCKED, primary port), departure (COAST, Y155 baseline), First Ignition (1800 K hot faces at matched exposure, plume not drawn),
survival (ram face with the wear layer) and return (wear layer). Posed and dressed in memory only; each still is captioned with its
configuration, look, sun (presentation choice, pointing OPEN) and exposure; `p4_hero.json` records every camera.

## Helm room (HELM-001)

A three-seat control room on the dorsal side of the spine in the forward collar, x 84.4 to 88.2 m (PROTOTYPE; `helm_room.py`,
`components/helm.py`, `[helm_room]`). It fills the free space under the primary structure's dorsal chord plane (z about 2.97 m), so no
member, casing, tank or radiator moves: a raised deck over the spine carries the helm seat, a deeper well on each side carries Engines and
Navigation. All seats face forward, so thrust presses the crew into their backs. There is no window, because the shield and its collar fill the
view ahead; three forward screens show the ship's cameras. Access is one radial port off the trunk (`Crew_Helm_Port`, 0.90 m clear) through
the raised deck, with a hatch that cabin pressure holds shut. In the walk the visitor reaches it from the trunk (Use at the Helm hatch,
`helm_visit.gd`), sees live pictures of the outside on the screens, and Use at the seat opens the flight. Volume and mass (ESTIMATE 2.6 t) are
outside the habitat envelope and unbudgeted. OPEN: shell structure, seals, air, cooling, fire protection, redundancy of the helm.

## Visits to the refuge and the storeroom (#452)

Switched off in the published walk. `--with-refuge-store` lets a visitor leave the trunk at the refuge port and at the storeroom port, go
round the room and come back; `--with-start-at-refuge` begins beside the ports, `--with-start-under-thrust` on the trunk ladder with the drive
on (LOW_THRUST, 0.1 g). On the page: `?arg=--&arg=--with-start-at-refuge`.

- **Ways.** `src/wayfarer/refuge_store.py` lays a body (0.22 m radius, tucked to 1.0 m or standing 1.75 m) through the rooms of
  `human_entry.py` and `storeroom.py` and writes `data/simulations/wf_refuge_store.json` (PROTOTYPE, SIMULATION_ONLY). Each way is a loop, so
  on and back both end in the trunk. Weightless the visitor floats in head first along the rails; under thrust the aft wall is the floor and
  the trunk ladder leads to both ports. Least free space round the body: 7.5 cm weightless, 2.6 cm under thrust (walls, rails, racks, ladder).
- **Hatch.** The storeroom's leaf turns 180° about its built hinge. It opens for a visitor from the trunk, shuts behind them, and is worked
  from inside; the body waits outside its swing until it stands still. The refuge port has no leaf in the model.
- **Second way out of the refuge: OPEN.** The package marks its place in the forward wall, 120° and r 2.00 m, 1.20 m clear (the study of
  #449); the way round the room passes it within arm's reach, so its branch can start there. Nothing is drawn or usable yet.
- **Runtime.** `excursion/refuge_store_visit.gd`, `refuge_store_way.gd`, `refuge_store_plan.gd`; check `--check-refuge-store`
  (`WF_GODOT_REFUGE_STORE`), by keys and by touch. A visitor who leaves the game inside comes back at the room's port in the trunk; a place
  under thrust is not kept. Under thrust the walk reaches from trunk hatch 2 to the storeroom port; the flight's own clock does not burn.
  Seals, air and pressure of both rooms are not part of this visit.

## The storm practice (#457)

Switched off in the published walk. `--with-storm-practice` (on the page `?arg=--&arg=--with-storm-practice`) puts "A radiation storm" among
the short missions, on the set-aside practice ship. PROTOTYPE, SIMULATION_ONLY; the numbers are those of Radiation storm (RAD-STORM).

- **Starts.** Ring A, ring B, the spine, the helm room or outside; the place the visitor is in comes first and begins exactly there,
  outside with the gas the visitor has. Every other start has its usual place.
- **Warning and way.** The storm is that of August 1972 as if the ship were near the Earth: 14 minutes until the first protons. The way runs in
  the ship's own time and distances, through the decks, transfer drums, trunk, airlock and suit room that the walk has; outside the flight leads
  to the airlock hatch. "Finish the work first" costs 3 hours (PROTOTYPE). The checked ways take 1 minute from the helm room, 3 to 4 from the far
  side of a ring and 10 from outside beside the rings (219 m).
- **Whom one meets.** The crew at work in the visitor's ring go to the ladder; four people float in the refuge. Roles, never named persons.
- **What stays on.** Air and cooling, the tanks' coolers and the turning rings have to run (the priorities ESSENTIAL and MISSION of
  `power.loads`); garden lamps, kitchen and workshop may sleep. The door stays open until what has to run is on. Nothing is switched in the
  simulations of power, air or heat.
- **Door and storm.** The door is the one of `spine_ways.py`, drawn by the game only. Behind it 72 hours pass in 12 seconds.
- **Dose.** One picture shows outside, the ring and the visitor against the 250 mSv for one storm, each from least to most. Who is late sees
  more dose, never a death. OPEN is what RAD-STORM leaves open; the ring's span is so wide because the place of its water is undecided.
- **Runtime.** `excursion/storm/`, `src/wayfarer/storm_practice.py`, `data/simulations/wf_storm_practice.json`; check `--check-storm-practice`
  (`WF_GODOT_STORM_PRACTICE`, `--touch`, `--only=storm-<start>`), pictures in `references/evidence/storm-practice/`. Not part of it: the refuge under thrust, seals and air of the refuge, a wounded person.

## Lookout (LOOK-001)

A bay off ring A's corridor between the berths and the workshop, ring-local 30°, with a skylight and two recliners (PROTOTYPE;
`lookout.py`, `components/lookout_bay.py`, `[lookout]`). The ring's own up points at its axis, so the skylight looks across the ship at the
spokes, the spine, the ring's far side and the other ring turning the opposite way. The bay is 4.20 m long and 3.10 m high (16 m³ clear); the
opening is 1.19 by 2.83 m in three panes, each with two 55 mm pressure panes that can hold the cabin alone (7.7 MPa of the 10 MPa allowable, a
hand check) and a 20 mm debris pane, 0.77 t of glass; sliding shutters close it. The inner hoop is cut between two web frames, and the window
frame carries its load round the opening. No spoke, tube, tray or radiator moves. The bay takes water and storage fill away and so has less
shielding: a place to visit, not to sleep. OPEN: hoop strength round the opening, ring balance, shutter drive.

## Ring bays (RING-BAYS)

The table `[ring_bays]` names all 48 places round the two rings, one every 15° and forward of the corridor (`ring_bays.py`,
`components/ring_bay_shells.py`, all PROTOTYPE, sizes from the checked bay plan `lab/studies/habitat-bays`). A place is `built` (the
rooms and the lookout), `open` or `closed`. All are open and furnished (packs `ring_a_*` and `ring_b_*`):

| Room | Place | Clear size |
| --- | --- | --- |
| Ring exit | ring A 60° and the first 2.30 m of 75° | two rooms of 1.46 m beside the spoke for stores and a control post, one of 2.30 m, 3.10 m high, with two suit stands under a sliding roof hatch, 1.35 m clear |
| Machine bays: power, balance, air, heat, water, waste | ring A 105°, 135°, 150°, 165°, 195°, 210° | 6.96 m long, 1.73 m deep, 2.40 m high each |
| Safety kit | ring A 180°, one room on each side of the middle door | two half bays with the same leak kit |
| Food: culture bay, leaf and fruit farm, staple farm, mushroom bay | ring A 225°, 255°, 270°, 285° | 6.96 m long, 1.73 m deep, 2.40 m high each |
| Pantry | ring A 300°, one room on each side of the spoke | two rooms of 1.46 m |
| Living: galley, long table, wash and laundry, quiet cabins | ring A 315°, 330°, 345°, 15° | 6.96 m long each |
| Gym, clinic, Atlas | ring A 75° (behind the ring exit), 90°, 45° | the gym is the rest of the exit's place, the others 6.96 m long |
| Navigation room | ring B 90° and 105° | two bays of that size with the web frame between them |
| Ring B's own rooms: robocrat dock, signal room, ship brain, spin lab | ring B 15°, 30°, 45°, 75° (behind the ring exit) | 6.96 m long; the spin lab is the rest of the exit's place |
| Making: fabrication bay, lattice lab, drone dock, burn deck | ring B 135°, 150°, 165°, 315° | 6.96 m long each |
| Staying alive in ring B: ring exit, leak kits, heat, air, cultures, leaf farm, water, power, pantry, balance, wash | ring B 60°, 180°, 195°, 210°, 225°, 255°, 270°, 285°, 300°, 330°, 345° | as their twins in ring A |

- **Opening a bay.** Set the row's `state` to `open`. The fill, corridor, colliders, handrail, name plates, ring map and air record follow
  the table; its equipment comes as its own detail pack. `python3 src/wayfarer/ring_bays.py` lists the places and checks them.
- **Front.** Three leaves slide down from a housing over the opening and latch every 1.10 m. A latch carries 615 N of its 5,000 N when
  the ship thrusts at 1.5 g with the bay empty (hand check). A bay that is not open shows the same front, shut, with the room's name.
- **A bay closes and floods alone (BAY-FIRE).** Every machine bay has a fire practice on its panel (`bay_fire.py`, `data/bay_fire.toml`, PROTOTYPE,
  hand sizes from the study's one-bay case). Its machine stops, where the ring's power model knows one (not in the culture and mushroom bays), and its air duct shuts, the front comes down once nobody stands in the bay, CO₂
  brings the bay's 27.7 m³ down to 10.5 % oxygen (34.5 kg), it soaks, then the bay is blown out and filled with 88 kg of new air before the front
  opens: 27 minutes. The rest of the ring runs on without that machine, and the other panels show it. OPEN: gas stores and their place, the real
  soak time, tightness of a shut front, smoke detection.
- **One ring alone.** With ring B empty and dark, ring A keeps six people for 30 days at 23 to 26 °C and 0.15 % CO₂ with a growing clean tank
  (`ring_alone.py`, `references/evidence/stay_alive.json`, SIMULATION on SYS-003 and SYS-004). Twelve breathe and stay cool too, but their
  clean tank runs dry after 10 days, because the membranes are sized for ten. One stopped machine, six people: a power line or the cooling
  makes it too warm in 0.2 h, the air unit reaches the CO₂ limit after 10.9 h, water loses 73 kg of clean water in three days, the dryer leaves
  29 kg of wet waste. With its farm bays lit and the Garden's lamps at rest the ring holds six people between 23 and 26 °C and up to 77 % humidity;
  in the first 30 days the farms give 13 % of their calories, 24 % of their oxygen and take 28 % of their CO₂. With twelve people the farm lamps have to
  rest at times, because the ring reaches 27 °C (`references/evidence/live_well_model.json`). Ring B keeps six people just as well with ring A dark
  (22.9 to 25.2 °C, 0.15 % CO₂, `references/evidence/working_ring_model.json`), and twelve for 10 days on its clean water, like ring A, whether the farms are lit or not. The dryer keeps up with ring A's lit farms: each harvest leaves
  a pile of up to 54 kg with six people (71 kg with twelve) that it works off, and the humidity does not drift in 60 days (`references/evidence/whole_habitat.json`). Ring B has no waste bay and no staple farm:
  288 kg of wet waste wait after 30 days, and its farm gives six people 4 % of their calories and 11 % of their oxygen. At either air unit a visitor shuts the
  other ring down and sees this on the live ring. Not in the model: leaks, a machine's own heat and mass in the
  bay, yields of mushrooms and cultures.
- **Two rings matched (`ring_match.py`, `data/ring_trim.toml`, PROTOTYPE).** Fitted out, ring B's bays weigh 1.75 t more than ring A's. Turning against each other at 4 rpm the
  rings then leave 0.53 MN·m·s, 10.6 times the allowed rest, and the ship would turn 14° an hour about its long axis (roll inertia of the departure state, `mass_model.py`).
  1,704 kg of water more in ring A, or ring B 0.029 rpm slower, closes it. The ship's own pumps do it with water; at the balance bays a visitor tries both ways. The mass outside the
  bays is taken as the same in both rings; where the water comes from and the ring motor's rate are OPEN.
- **A shut front as the floor under thrust.** Then the front lies below the bay. Held only by its guides at the ends, a leaf of 22 mm would sag
  0.32 m under its own weight at 1.5 g and 1.6 m with twelve people on it. Held every 1.10 m it sags 1 mm (`ring_bays.front_as_a_floor`, hand check
  of a sandwich with 2 mm skins). So all three leaves need a hold every 1.10 m, not only the lowest one at the floor; what holds the upper two is OPEN,
  and until then nobody stands on a front.
- **Walked as a whole (#392).** `references/evidence/whole_habitat.json` lists what each of the 48 places does and shows, where the twelve rules are met, and the
  ship's numbers beside the first check: 2,156 m³ of rooms (2,154), 473 t turning (472), 8.4 and 4.3 t of water to balance the rings (8.6 and 4.6).
- **What stays whole.** No web frame or spoke block is cut, and 0.50 m of fill stays forward of a bay. Only the exit's roof hatch goes through
  ring A's inner hoop, wide enough for a person who cannot help (1.35 m clear, 3.10 m of height below it). A collar carries the hoop round the
  hole: 26 MPa in the collar, 38 MPa in the hoop's remaining 61 % of width, of 200 MPa allowed (`ring_bays.hatch_strength`, hand check without
  joints and fatigue). The cover slides 1.6 m along the roof; cabin air presses it out with 132 kN, 11.0 of 15 kN per latch. Flight use stays HOLD.
- **Mass.** With all bays fitted the two rings would turn 473 t beside the 330 t allowance (`ring_bays.finished_mass`). No budget reads this
  figure, because the balance and the allowance are the owner's open decisions (O1 to O4 in the study).
- **Air.** An open bay's air belongs to its corridor half: either ring holds 990.6 m³ with its open bays, 482.1 m³ without them. The ring's live
  air, the trainings and their reference cases count it, so a training no longer shuts the fronts. The published studies keep the ring without
  bays (`params(with_bays=False)`) and their results; in the training itself the times moved with the larger volume: four people behind the shut doors
  cross the 0.5 % limit after 11.4 h, so the timely reconnection is at 5 h and the one that comes too late at 12 h. A visitor walks slower than that case and is still in time at 12 h (peak 0.45 %), so the bay also offers 16 h.
- **Ways on.** From the exit room outside and back (`docs/EVA_OPERATIONS.md` "Out of a turning ring"); at the navigation room's chart table Use
  opens the sky over the ship's own voyage and the course kept there waits at the helm.
- **OPEN:** guides, drive, seals and latches of the fronts and of the roof hatch, air supply, cooling, fire protection, ring balance, the load path round a bay.

## Second exit of the refuge (SPINE-WAYS), switched off

`src/wayfarer/spine_ways.py` builds three parts from `data/spine_ways.toml` (PROTOTYPE, #455, plan: `lab/studies/spine-heart`). Each has its own
switch there, and all three are off: the ship holds none of them, and nothing of it changes.

- **`refuge_door`**: a round door on the refuge's side of its port at the trunk. It lies flat on the inner wall when open.
- **`second_exit`**: a lock 1.70 m wide and 2.60 m long on the refuge's forward wall at 120 degrees, a vestibule, and a gallery 1.20 m wide that leads
  back into the trunk at 30 degrees. The lock has two doors: the refuge's air holds the first shut, the gallery's air the second. The first carries
  the storm shield. Rungs stand on one side and a rail on the other, for climbing under thrust.
- **`airlock_opening`**: the opening between trunk and airlock, 1.10 m clear instead of 0.90 m. Its door is curved like the trunk and turns round it,
  so under thrust it moves level.

Every door has a control empty `SPINE_WAY_<DOOR>_CTRL` with `open`, `latch`, `valve` and `override` (0 to 1, saved 0). Hand wheel, levelling valve,
latch override and gauge stand on both sides. A door opens on its display control alone: that pressure has to be level first is a rule for the
integration (#460) and the practice (#458).

With a switch on, the parts that stand in the way are shortened or left out (`past_ways`), and `spine_way_checks.py` and
`validation/spine_way_sweep.py` check the result: walls, doors and cut openings by hand, then a suited person, a carried one and a rescuer through the
built ship. Results and the list of parts that give way: `references/evidence/spine_ways.json`.

## Film sets

The finished spaces double as film sets (issue 60, PROTOTYPE presentation; `film_sets.py`, `[look.film_sets]`): Garden and mess, Workshop and
medical, Berths, Corridor, Climbing tube and drum, Station and airlock, Helm, Lookout, and the outside. Each set has a wide camera, one across and one along
the room, defined in its own frame and resolved to the ship; the rooms add one camera with the aft wall and one with the ceiling taken away
(`cut_m`, where the picture begins), so no dimension changes. The runtime manifest carries them with four light moods (day, night, alarm,
engines on) for the walk's Set view (`set_view.gd`, F8 or `#interior-sets-<set>`), which hides text and people and saves 4K pictures: as seen,
the set without walls and background, or depth. People come back on request, the camera can drift in a closed ten second loop, and outside
the sun shines at half its hero strength so that white hull keeps its detail. `godot-4 --path godot -- --set-stills=<dir>` writes them all; `tools/room_files.py` cuts one GLB
per room from the runtime package with ceiling, floor and each wall as a separate group. The Sets page (`web/sets/`, `tools/set_cards.py`) lists
size and state. In the walk `interior_look.gd` adds procedural surface detail and contact
shadows, display only.

## Hero cameras

Three permanent exterior cameras (exterior production refinement 2026-11-01, presentation only, PROTOTYPE; `hero_cameras.py`,
`[look.hero_cameras]`), fitted to the ship's own stations and saved in the vehicle file as `CAM_HERO_*` in 30_CAMERAS. Each camera keeps
a view direction and lens and fits the ship's cylindrical subject envelope (from one station to another at a radius), panning until the
envelope is centred and backing off until it fills 1/margin of the frame, so another thread's geometry rerenders in the same
composition. **CAM_HERO_ENGINEERING** (50 mm, about 460 m: the whole ship in true proportion, the ventral blade nearly face-on, the
primary promotional view), **CAM_HERO_FORWARD** (40 mm, about 230 m, 63 deg off the axis from the forward quarter and below: the rings,
40 m behind the r 45 m Bow Shield, clear its disk and open twice as wide as at broadside; a sun 30 deg forward of broadside rakes the Bow Shield face so
the EYE wells cast shadow) and **CAM_HERO_PROPULSION** (35 mm, about 220 m, from aft and below: nozzles, HOT blades, bulkhead, WARM and
LOW; also FIRST_IGNITION). `check` keeps the nearest ship part at least a quarter of the ship length away (no swollen Bow Shield).
`presentation/hero_set.py` renders each camera as **engineering** (Workbench, the functional review colours carried on the materials,
cavity and outlines), **physical** (the reference: Cycles, the grammar look with the production families, one sun per camera as a
presentation choice, black space, AgX at the matched exposure; nothing else lights the ship), **cinematic** (the physical render plus
`[look.hero_cameras.cinematic]`: an EDITORIAL_FILL from the camera side and an EDITORIAL_RIM from behind, named and tagged `wf_editorial`
as presentation light, never ship or physical sources, and the camera's editorial exposure in COAST) and a separate **overlay** of review
labels on a transparent frame, composited only onto the engineering image. In FIRST_IGNITION both lit variants emit the hot faces and
bulkhead layer 1 as grey bodies at their temperature and emissivity; the hot face adds the ceramic skin's directional emissivity
(1 - Fresnel, ior 1.7, PROTOTYPE) and a per-cell coating-lot emissivity within +-0.03 of 0.90 (PROTOTYPE). No temperature gradient is
drawn: the hot loop's inlet/outlet split is not sourced, so an isothermal 1800 K blade correctly reads nearly uniform. The ship name and
casing numbers stand letter tops dorsal, reading left to right from either side and from below.

## Phase 4 grammar study (S1)

The NONCANON S1 experiment of [PHASE4_PLAN.md](PHASE4_PLAN.md) (owner P4-EXP, 2026-10-24) compared six exterior variants on Crown
bay 1 and one ring A segment; the owner selected VC+ with moderated values (next section). Its script is retired with the other
studies (commit 038ae90, reproduces the S1 images at 88ab15a).

## Phase 4 exterior grammar (S2)

The owner's S1 selection, **VC+ Expressive Hybrid with moderated values** (Art Style Bible Spacecraft row 19, source
`p4_exterior_grammar`; depiction only, S&E 15 `OWN-P4-LOCKED-2026-10-24`), is the shared production system `[production.exterior]`
that every exterior pack and the grammar look read. It changes no geometry and no accepted M7 value (`[production.materials]` stays the
interior standard).

- **Material families** (`[production.exterior.families]`, keys `xf_*`, linear base colour, roughness, metallic; glTF-safe, so Godot gets
  the same finish): light shell 0.73, structure 0.25, graphite machinery 0.05, dark thermal depiction 0.028, off-white root boots 0.68,
  ochre service, muted amber occupancy, GU deep-blue wayfinding, dark joints, charcoal and off-white marks, metallic fasteners. Starting
  points inside the owner's ranges, tuned under matched COAST/IGNITION; no reflectance or coating claim. `production_detail.material_value`
  resolves them like the M7 and pack materials.
- **Allocation:** pressure and protected volumes in calm light shells; load-bearing members mid value where they meet something;
  machinery and articulated interfaces graphite with readable assembly; ochre only for maintenance access; amber only over occupied
  sectors; blue only for service-lane boundaries, pressure-segment identifiers and navigation references; thermal surfaces dark with the
  frame and joint hierarchy visible.
- **Scale tiers** (`tier_range_m`, `tier_min_feature_m`, `tier_bevel_m`, `production_detail.tier_of`): MACRO assembly rhythm (bays, 15°
  segments, blade frames, casing modules; drawn to 6 km), MESO panels, caps, trays and covers (1.5 km), MICRO fasteners, small stencils and
  placards (160 m). Below 3 cm a feature is a value change or a seam, not geometry. Detail at distance comes from rhythm and value, never
  from enlarged small parts.
- **Panels, joints, negative space:** shell modules 2.0–6.5 m between joints, 30 mm dark seams, exposed mid-value joint caps over an
  80 mm dark gap; a shell zone keeps at least 35 % of its area free of meso and micro detail (`calm_field_min`, a review rule); fasteners
  only where a panel is serviced.
- **Markings** (text only): `production_detail.marking_height(s, class)` sizes the cap height so it spans 20 px in the reference camera
  (54° horizontal field, 1920 px) at the class's reading distance: ship name 3.2 m (300 m), bay numeral 1.38 m (130 m), sector ID 1.06 m
  (100 m), lane label 0.48 m (45 m), service stencil 0.32 m (30 m), handling 0.13 m (12 m), placard 0.03 m (3 m).
- **Accent budget:** `production_detail.accent_report` measures each accent's share of a pack's detail area against `accent_area_max`
  (blue ≤ 3 %, amber ≤ 10 %, ochre ≤ 8 %).
- **Blender/Godot mapping:** `[[production.exterior.ship_families]]` maps generated engineering materials by name prefix to a family
  (`production_detail.ship_family`; `none` keeps the material's own display look); production materials keep their pack finishes;
  unmatched materials (interiors, display layers, EYE optics) keep the hero proxy grey. The
  grammar look `hero_preview.dress(grammar=True)` applies it in memory for stills, including the dark COAST blade depiction; the 1800 K
  IGNITION emission is unchanged. The runtime exterior applies the same mapping (S9).
- **Review set:** `presentation/p4_review.py` renders the matched cameras from the saved assets in the grammar look (or the pre-Phase-4
  hero look): whole ship (three-quarter, side, rings), forward (Bow Shield sector, Crown bay, human scale), ring A (segment, human scale),
  radiator 1 (clamp, aft edge, 35 m, root) and the spine (between the blades, a module boundary, a crawler stop at human scale),
  with the matched COAST/IGNITION pair; `--pairs` makes before/after sheets.

## Characters

The two induction characters, the instructor (trainer) and the newcomer (trainee) of Tale S004A–D, derive from one MPFB 2.0.17
human system (C1–C3; [CHARACTERS.md](CHARACTERS.md)): recipes in `data/characters.toml`, one 53-bone `game_engine` skeleton, five shared
PROTOTYPE actions (idle, walk, sit, crawl, climb), the S004A greeting pose and eight driven corrective shape keys (knees, hips, elbows,
shoulders), assets `assets/characters/WF_CHAR_HUMAN_<ID>.blend`,
separate from the vehicle, with two technical fixtures. Bodies, clay skin and the S004 outfits (material zones; [CHARACTERS.md](CHARACTERS.md) "Outfits") are PROTOTYPE (roles fixed by Q49; identity OPEN in Tale WTF-16). The IND-001 proxies
stage the induction in Blender; in the Godot boarding walk the MPFB pair replaces them at the S004A greeting and the S004B couch. The six crew of the tale get
no character assets and no proxies. The generic mannequins stay the scale gauge.

## EVA suit and guided spacewalk

WAYFARER_EVA_Y155 ([EVA.md](EVA.md), [WAYFARER_EVA_SYSTEM.md](WAYFARER_EVA_SYSTEM.md)) is the induction pair's guided-EVA suit, the
same suit for both wearers: a hybrid rear-entry gas-pressure suit (cooling garment, continuous bladder, restraint and thermal/MMOD outer
layer as offset shells of each body, closed at every rigid junction by a neck ring, a cuirass seal skirt and scye sleeves; a rigid cuirass
with an integral helmet and wrap-around visor; a life-support module that is the rear hatch, with a PROVISIONAL consumables budget of 8 h
plus 1 h reserve and a 30 min emergency purge; a fold-out hand controller; bearings, gloves, soles, two tether reels, 16 cold-N₂ reserve
thrusters, sockets) on the unchanged MPFB rigs, with fifteen PROTOTYPE EVA actions, assets `assets/characters/WF_EVA_<WEARER>.blend`,
separate from the vehicle. The pressure boundary covers the body in every EVA action, system pose and intermediate sweep for both wearers.
Its companion drone WAYFARER_EVA_DRONE (26.4 kg, two arms, 26 × 4 N cold N₂, near-suit single-fault tolerant) docks into the module; it
is crew equipment, not an S&E 51 fleet class, and the ship's drone fleet is unchanged. The pair's review file is
`assets/characters/WF_EVA_SYSTEM.blend`, checked by `validation/eva_system.py` (PASS / PROVISIONAL / UNVERIFIED / FAIL classes); the
runtime package carries both suits, the system scene and the drone (`export/eva_gltf.py`, `godot/scripts/check_eva.gd`). It is PROTOTYPE and NOT CERTIFIED; every unreleased
physical value (suit pressure setpoint, prebreathe, consumables, heat rejection, tether length, keep-outs, exposure inputs) is OPEN, and
the 40 kPa pure-O₂ case appears only as S&E 45's WORKING TRADE CASE. The interior induction is shirt-sleeve: suits are donned in SP-12
beside SP-11 and serviced in SP-13 (43 EVA-040), and the legacy 0.70 m `suited_envelope_diameter_m` is the UNSUITED route-control envelope
(EVA-041). The SP-11 door and chamber candidates (1.00/1.10/1.20 m, two-person and sequential) and the SP-12/13 rooms are a STUDY measured
against the vehicle, never ship geometry (EVA-043). The exterior route is a TRAINING SIMULATION on the stationary forward collar along the
SP-11 airlock's azimuth: every hold is SIMULATION_ONLY and FLIGHT_EVA is HOLD (locked, 45 O-07) because the ring,
thermal, debris, radiation and anchor gates have OPEN inputs; nothing in the vehicle changed. The old Godot drift scene is retired (commit
038ae90); EVA Operations (below) is its playable successor.

## EVA Operations (EVA-OPS-001)

`godot/scenes/eva_ops.tscn` ([EVA_OPERATIONS.md](EVA_OPERATIONS.md)) flies the canonical suit and companion drone outside the hull as
a TRAINING SIMULATION (FLIGHT_EVA HOLD): Newtonian 6-DOF bodies in the rig's SHIP frame, contact through Jolt only, and thrust from the
built nozzle layout (`validation/eva_system.py` `runtime_layout`) through NNLS duty tables per configuration (drone 26 × 4 N, 22 near the
suit, docked about the pair's mass centre, suit reserve 16 × 8 N). Gas leaves at ΣF/ve from four separate inventories (suit reserve, drone,
RC-1 cartridges, station rack) with a conserved ledger. It is never created and only refilled by a counted training reset; the
assisted modes fire the same valves. The drone follows, returns, docks, works its arms and runs a rescue state machine (FETCH a
cartridge or SHARE by docking, success only when the astronaut's Δv rises, refusals with their reasons). The package
`data/simulations/wf_eva_ops.json` comes from `src/wayfarer/eva_ops.py` and `data/eva_ops.toml` (PROTOTYPE: the RC-1 dock-channel
cartridge, the station rack, burn presets at the rig's 1.5 g bound and 1.1 g, assist gains, reach and tether). Its Δv matches the
canonical budget (34.9 / 5.12 / 2.67 m/s). The guided "EVA — First Flight" has eight stages driven by the scene's state. The walk's F9
(Outside on touch) and the website's Explore Exterior (`/exterior/`, `#exterior`) open it; F8 (Inside) returns to the walk. Walk and
EVA are one ship session (`WfSession`, WF-5): one session clock, the visitor's place named by its manifest component ID, the ship
scene loaded once. `eva_check.gd` checks movement, gas, drone and a full scripted First Flight
(34 checks, runtime-export `eva-ops`).

## Crew physics

PHYS-001 ([PHYSICS.md](PHYSICS.md)) moves crew and loose objects as free bodies in Godot/Jolt from the owner rows of S&E 46/47,
Technology 54 and Tale 27 (WORKING). `crew_dynamics.py` writes the rig's `dynamics` block (contract 32): the SHIP frame (non-rotating,
`a = −a_ship`) for the spine, vestibule, airlock and exterior, and one RING frame per ring (centrifugal, Coriolis and Euler terms, geometry
static in the frame); a body changing frame transforms position and velocity together. It reproduces the 08/11 values (0.50097 g floor,
0.46519 g head, 0.0854 g Coriolis at 1 m/s, 11.29° LOW_THRUST tilt, HIGH_POWER rings locked and aft down). Ring A (aft) turns +4 rpm and ring B
(forward) −4 rpm about +X (08 ring_sign_convention, owner 2026-10-11). The three actor profiles are owner test fixtures (DYN-024); the
2.0 m training tether is tension-only with every impulse logged (DYN-025; stiffness, damping and loads `known = false`). Mode transitions
follow the owner sequence (drive off, occupants secured, spin down, lock, then HIGH_POWER; DYN-026, WORKING scenario, no event time) and
hold fail-closed; the rotary vestibule opens only the side the drum matches, with the occupant restrained and pressure equalized, and
hands over position and velocity with ω×r (DYN-027). Mode transitions are SIMULATION_ONLY, the drive's acceleration under thrust is the mode's envelope bound
(labelled, never a flight value), FLIGHT_EVA and the casualty route stay HOLD, and no key accelerates an unpowered body. The walk (below)
moves the trainee through these frames; its colliders come from the shared route and hull formulas (rig `dynamics.stages`), never from
the visual meshes. Blender bakes recorded traces onto proxies
(`shots/physics_traces.py`); a character there is an ARTISTIC layer.

## Radiation storm (RAD-STORM)
What a great solar storm gives a person in the refuge, a ring, the spine, at the helm and outside, hour by hour (#451; `radiation_storm.py`,
`data/radiation_storm.toml`, PROTOTYPE, SIMULATION_ONLY). The game shows them in the storm practice (#457), which is switched off.

- **Storms.** August 1972 in two published spectra and October 1989 in its three bursts. The course of 1972 is fitted to two measured points
  (0.027 Gy at 1 cm depth 39 minutes after the flare, 10 Gy after 7.7 hours); that of 1989 is an ESTIMATE from its two measured peaks.
- **Dose.** Protons slow down in water by the Bethe formula. Every dose is a range: spectra, undecided shielding, a real body against a slab,
  fragments of nuclei. Seven of eight published doses lie inside it, the eighth 12 % above; neutrons are not followed, so behind 10 g/cm² and more it may be too low.

| Dose to the marrow at the Earth, mSv | August 1972 | October 1989 |
| --- | --- | --- |
| Refuge, 20 g/cm² of water on every side | 17 to 154 | 54 to 190 |
| Refuge, nothing counted along the open spine bore | up to 274 | up to 260 |
| Ring, its water 25.1 or 3.3 g/cm² (OPEN) | 7 to 1,770 | 36 to 992 |
| Helm (2.5 g/cm² of aluminium, ESTIMATE) | 514 to 2,665 | 432 to 1,249 |
| Spine (2 g/cm², PROTOTYPE) | 570 to 3,010 | 466 to 1,341 |
| Outside in a suit (1 g/cm²) | 713 to 3,881 | 548 to 1,563 |

- **Measures.** NASA allows 250 mSv for one storm and 600 mSv for a career; a year on the Earth gives 3 mSv (UNSCEAR). The marrow stands for the
  whole body.
- **Time.** The first protons follow the flare's light by at least 14 minutes at the Earth, 26 at Mars, 74 at Ceres and 4 hours at Jupiter. In the
  worst case of 1972 a person outside near the Earth has 250 mSv after 3.1 hours, near Mars after 6.5. Farther out a storm is weaker (distance to the
  power -2 to -3) and longer; beyond Jupiter and inside the Earth's orbit the model gives nothing.
- **OPEN.** What shields the spine bore beside the refuge: 6 % of the sky seen from the middle of the room goes out through it, and in the worst case
  it adds 120 mSv to the 154 of 1972. Where the rings' water sits, the spine's wall, the suit, the ship's own shadow, the running engine's
  dose, cosmic rays and storms larger than these two.

## Station-to-ring excursion (EXC-001)

`godot/scenes/excursion.tscn` (`scripts/excursion/`) is one continuous, player-controlled run from the development station into Wayfarer,
round a whole habitat ring and back to the station, for either ring and as often as wanted without a reset. It reads the DOCKED
package and the rig (contract 43: `dynamics.stages.boarding`, `trunk`, `access` / `access_b`, `tube` / `tube_b`, `circuit`); Godot
computes no spacecraft geometry. It is SIMULATION_ONLY. It is Explore Interior's other start (`#interior-excursion`,
`-- --excursion`); the default start is the Habitat Tour from ring A's deck: both rings with checkpoints and the 3-D ship map; the first shift's part aboard is `#interior-shift` ([LOCOMOTION.md](LOCOMOTION.md)). On a touch device (MOB-001) the left thumb's stick moves along the body line (1-D) or
on the deck (2-D), the right thumb drags to look, and Use (labelled with what it works, e.g. "Use · open outer hatch"), Ops at a
trunk panel and Map appear when they apply, everything else is behind More; a phone layout keeps one text at a time top left and the ring map
under the utility row.

- **The station (STN-001, `station.py`, `[station]`, PROTOTYPE, not part of Wayfarer).** A docking adapter mated to Dock_Primary through
  the common soft-capture standard (Q33, 1.6 m passage) with the station's own hatch, a 3 m boarding tunnel and a 4 m boarding node
  (3.2 m diameter) inside the 3 m docking corridor: handrails, light strips, a boarding panel, two windows looking at the collar and the
  closed hatch to the station core (not modelled). Docked, station and ship are one rigid stack in free fall: the SHIP frame, zero field,
  no floor to stand on (the painted band is an orientation convention). Godot builds its whitebox and colliders from the rig.
- **The station context (STN-002, `station.context_*`, `[station.context]`, PROTOTYPE, not part of Wayfarer; owner-approved 2026-11-02).**
  The approach is radial through the ring B / shield gap and the 45 m shield and 30 m rings leave only the 3 m Dock_Primary corridor, so
  the station's body stays beyond r 50 m (shield radius + 5 m) and reaches in with a telescoping boarding boom: three nested pressure
  stages (r 1.36 / 1.18 / 1.00 m, 13.5 m long, 1.0 m overlap, sliding seal rings), 38.5 m from the node's far-end hatch to the hub.
  The inner stage carries the head (adapter, tunnel, node); the stroke, 2 x 12.5 = 25 m, is the walk's undock stand-off, so undocking is
  the boom retracting and the ship never thrusts toward the station at close range. A pressurized hub (axis along X) with a compliant
  two-axis gimbal at the boom root, the station's EVA airlock, an EVA work platform on its aft side with two floodlights aimed at the
  collar, a truss segment and a core stub (the station beyond is not modelled); one umbilical (power, data, water, N2/O2, bonding) on
  clips along the boom to a utility panel on the adapter; an EVA inspection hoop with two foot-restraint sockets round the tunnel at the
  adapter. `station.check` holds every part inside the shield radius in the corridor less 0.15 m (widest 1.95 m), the body 50.8 m from the
  axis, docked and retracted, and the mate to DOCKED only (drive off, rings stopped and locked). Loads, seals, gimbal stiffness and the
  standard's utility connectors are OPEN. `WF_STATION` (`components/dock_station.py`, `assets/station/`, built with `all` or
  `--target STATION`) is its own asset, never linked into the vehicle; built docked in the vehicle frame so it appends onto the ship;
  `STN_BOOM_CTRL['retract']` (0..1, saved 0) drives the stage movers; four review cameras CAM_STN_*. The rig's boarding stage carries the
  boom (`station.boom`) and the walk draws it as display-only tubes and the hub.
- **Moving.** Weightless (station, airlock, trunk, drums, crew tubes) the trainee moves hand over hand along the rig's body lines (the M2
  technique): W/S pull toward the view; where no rail is in reach the body coasts at its push-off speed and cannot stop, so a push-off
  into a stretch with a shut closure is refused. A push-off brings the body to the line's pace before the hands let go; E within 0.8 m
  of the ring B junction lets the hands carry the body to it and turn in; the ladder taken from the deck draws the body onto it at no
  more than the line's pace. In a ring the trainee walks the deck (friction-limited foot contact, 1 m/s) with the
  mouse to look; the crew-tube and landing-well ladders are climbed rung by rung on the same line. E operates what is in reach (a hatch
  from its panel at the nearest rail stop, a corridor or sector door, the drum's cycle at its restraint station, the ladder, the ring B
  branch at its spine port); O asks for the operating change at a trunk panel; C outside view; M the map.
- **The boarding line** (`station.boarding_line`): a push-off from the node's handrail straight to the port axis at the tunnel mouth,
  then down the axis through the station hatch, Wayfarer's outer hatch, the entry chamber (the stop for the airlock cycle), the inner
  hatch and a pivot head-aft into the trunk (least clearance 0.126 m), then aft along the trunk axis to ring B's and ring A's access
  starts. Every coast is straight: a free-flying body cannot turn, so each turn lies where a grip is in reach. Wayfarer's chamber and
  trunk node have rails only at their walls (1.23 m off the axis, out of reach), so the station's boarding kit rigs a webbing strap
  on the axis in each, clipped to the hatch frames and never across a hatch plane (PROTOTYPE; hatch-rim handholds would be the ship's
  alternative). The station opens its own hatch while docked and shuts
  it before separating; the airlock's two hatches are never open together.
- **Operating modes.** Docked, the rings are stopped and locked (14!A8): O at a trunk panel runs DOCKED → COAST in the owner's order
  (UNDOCK, OCCUPANTS_SECURED, RINGS_UNLOCKED, RINGS_SPIN_UP) and, on the way back, COAST → DOCKED (spin down timed to end at the
  index, lock, DOCK). The trainee holding still on a rail is the secured occupant; the 1800 s study ramp runs ×90 (display choice,
  PROTOTYPE) and while undocked the boom stands retracted: the head 25 m out, the middle stage 12.5 m (STN-002).
- **Transfer.** Both rings' access lines and tube runs come from the rig; ring B's (`crew_dynamics.access_stage(s, 2)`): its
  0.90 m spine port opens into a drum annulus 0.95 m deep and 1.2 m long, where a rigid 1.75 m body turns at most 5° with 0.10 m
  clearance, so the trainee tucks to a 1.0 m body there (`[excursion] tuck`, PROTOTYPE technique, 1.1 m does not pass) and is guided
  on the port's frame into the restraint pose (least clearance 0.101 m), unfolding at the top of the crew tube. At the restraint pose E
  cycles the drum through the DYN-027 interlock: shut the open side, wait for the ring's phase, the 4 s ramp (MEC-019 OPEN), open the
  matched side; the same on the way back. Frames change only where they coincide (despun drum at the index, synchronized drum on the
  ring), so the body never jumps.
- **The circuit** (`ring_circulation.stage`): the sectors' deck, overhead (open round the hatch), bulkheads, interior blocks, landing
  chase and side walls with the door openings as boxes; the corridors' clear surfaces as a two-sided trimesh; each door a closed-leaf
  collider, disabled only when the leaf is fully open (mesh and collider move together). 177 m round each ring. The HUD records the
  circumference walked (72 bins) and the checklist per ring: boarded, circuit, back aboard the station.
- **Learning stations (UJ-013, `learning_stations.py`, `wf_learning.json` in the package; `scripts/excursion/learning.gd`).** A GU
  instructor (no identity defined, UJ-001) greets the trainee at spawn. At a learning point Use steps WHAT, WHY and SHOW ME and closes;
  walking away closes it. Two points in ring A sector 3: spin gravity at the mess table (UJ-003: 4 rpm at 28 m gives 0.50 g; the
  Coriolis push on a walker and a lifted mug; SHOW ME switches to the outside view) and life support at the ECLSS board (UJ-004: the
  owner's STUDY daily O2, CO2, water and food flows for the five human consumers, Seraph using none; the Garden credited with no food or
  O2; the stores' status, O2 and water makeup OPEN; SHOW ME a stock/flow overlay). Each finds its exported node by name and follows its
  ring; every number comes from the spec or data/life_support.toml with its source and status. The HUD counts the points learned.
  Six more points in sector 2 (internal teaching stops, S&E 15 Q48; placement PROTOTYPE): the Eyes (UJ-006, OPS 1: four facets, 2.5 m
  apertures, a 1 mg grain at 0.016 c carries 11.5 MJ), Aegis (UJ-007, OPS 2: microdust / cm / metre hazards and their answers), the
  mission preview (UJ-010, OPS 3: 0.016 c, 6 years, the planned state sequence), radiators (UJ-008, lab bench: three blades at 1800 K,
  26,882 m² effective area, drive waste heat OPEN), the drive (UJ-009, workbench: one core, four nozzles, 29.4 MN design load) and the
  debrief (UJ-011, medical couch), and the drones (UJ-014, under the sector-2 cable trays: the interior and exterior drone classes,
  every route HOLD). `wf_learning.json` carries the UJ-014 coverage matrix. Each SHOW ME except life support and the preview (overlays)
  is a remote camera: a fixed ship-frame eye and target per station (`show_me.camera`), shown from the stationary ship while the step
  is open; the walk resumes where the trainee stood. The open station stays in reach until 1.5 reaches; stations not yet learned are
  offered first.
- **The engineer on ring A (#200).** Teaches spin weight, air and heat by things to do, if the visitor wants ([LOCOMOTION.md](LOCOMOTION.md)
  "The engineer on ring A").
- **Worker shift (WF-6, #90).** On the default ring A start a generic worker climbs the crew tube (the goal panel shows apparent
  gravity ω²r and the Coriolis push), crosses the drum into the trunk, lets go into free float (a 0.4 m/s push, PROTOTYPE), catches a
  trunk handhold (rig `stages.trunk.handholds`), recovers onto the rail and checks in at the storeroom-port work station (PROTOTYPE
  placement), held on; the trunk's hatch frames are colliders from `stages.trunk.hatch_frames`. Steps and profile persist in the
  session ([LOCOMOTION.md](LOCOMOTION.md)); check `worker`.
- **Inspection by suit and drone (WF-7, #91).** After check-in the work station offers one inspection: panel fixture 25 of the Bow Shield
  (`Brow_Panel_Fixtures_02`), seen from behind. Suit up in the EVA airlock off the trunk, go out through its pressure cycle (docs/EVA_OPERATIONS.md, "Through the
  airlock"), take the drone at the station, go hand over hand along the rail to the next anchor, hand control to the drone, which flies 74 m behind the shield, observe the
  fixture from aft, take control back, recover the drone, re-enter at the airlock; steps on the session clock, the result (fixture,
  manifest component ID, range, finding) kept in the session and shown at the work station ([LOCOMOTION.md](LOCOMOTION.md)); check
  `inspection`. PROTOTYPE task and suit-up point, SIMULATION_ONLY.
- **From freight to service (WF-8, #92).** The build page (`engineering/build/`) places the assembly sequence at Luna Yard and marks
  each step's origin (yard-made from lunar stock, imported finished module, mixed, open), an INFERRED reading of Technology 43
  ISM-30 to ISM-36. It follows one Brow fixture set (`Brow_Panel_Fixtures_02`) from the lunar surface up the
  Luna Lift, by tug through Luna Harbor to Luna Yard, through yard inspection and installation (the shield step) to the proving ground
  and service, on the same exported geometry. The visit to Luna Yard on that page (#180, program #172) draws the lift, harbor and yard
  around the ship as SIMULATION staging in the browser only: the ship model holds no yard, freighter or position, and canon leaves them
  OPEN. Its workers on the Moon, in the harbor and at the Yard wear the ship's own EVA suit (`web/engineering/yard-worker.js`); simple
  figures stand in while that model loads or where it is missing. A set that has not passed the visit's scan is never installed. The piece followed closely is fixture 25, the one the spacewalk inspects:
  the page data carry the set's ship-wide numbers and places, and a piece of the loaded model takes a number only where it stands at that
  number's place (`web/engineering/fixture-identity.js`, #246). The visit's last stop leads to it in Ship 3D (`viewer/#fixture=25&yard=…`,
  `web/viewer/fixture.js`) with the visit's SIMULATION record; without a match no piece is named. `[trace]` in `lab/studies/assembly-sequence/sequence.toml`; the
  visit in `web/engineering/build-yard.js` and `yard-*.js`. A visitor may take the visit as a trainee (#201, `web/play/trainee-route.js`): the
  browser keeps the place and the scan seen at the Yard, and the systems engineer's lessons stand beside each stop. This is the first shift (#251):
  Moon, lift, harbor, Yard, aboard with the inspection above, flight. The spacewalk names fixture 25 as the one seen at the Yard, with its scan
  (SIMULATION; a repair is in the record, not drawn), and the shift ends once the tugs have let the ship go. The habitats and the experiments are
  trips beside it that lead back. Nothing is locked, and a visitor who does not join stores nothing.
- **Short assignments (#252).** Five tasks of a few minutes, in any order and as often as wanted: the falling ball and the air unit on ring A,
  the fixture's inspection and a loose drone outside, the cold blade at the helm. They reuse the engineer's lessons, the inspection, the drone's own
  docking and the cooling practice, and each ends with what it brought about. All run on a practice ship at its berth that begins the same way
  every time; only which blade fails changes from run to run. The visitor's own visit, flight and clock are set aside and come back as they were.
  SIMULATION; the drone's drift (0.08 m/s from about 11 m away) is PROTOTYPE staging.
- **A working radiator blade (#247).** Ship 3D (`viewer/#blade=3…`, `web/viewer/blade.js`) shows one of the three HOT blades in place, alone or cut
  across a section, with the drawn lithium route, the service places and one section that can be shut off and opened again. Its data
  (`build.blade_file`, `src/wayfarer/blade_inspection.py`) come from the generators' inputs: section S0 and the six equal H6a sections, the area
  of the emitting cells in each, the trunk and branch lines, the part names. Shutting a section scales the drive's part of the HOT rejection with the
  fed area and gives the drive share or the sheet temperature (fourth power) that closes the heat: CALCULATED, uniform temperature, view-factor
  changes ignored. OPEN: flow rates, loop temperatures and the degraded-mode matrix (OD-010); the return branches from the sheet to the
  return trunks are not modelled. Display only: no part, area or parameter changes. The cut copies materials with a clipping plane.
- **One visit through every part (#203).** The route goes on from the inspection to the habitat tour, three suggested simulations (dust,
  energy budget, Fiji Drive) and the helm, where the ship they followed stands moored at the Yard; its departure ends the route. The
  walk, the spacewalk and the helm keep the visitor's place, tour, lessons and flight in the one visit this browser keeps (#442), so
  another part, a simulation page or a reload leads back to them. Physical limits stay: nobody goes outside under tow, under thrust or in
  the ten minutes before a planned burn (PROTOTYPE margin), and a flight whose engine would light while somebody is outside waits for them.
- **Voyage from the Yard (#202).** The helm starts moored at the Luna Yard and flies to Mercury, Venus, Mars, Ceres, Jupiter, Saturn,
  Uranus, Neptune, Pluto, Arrokoth, an empty point at the inner edge of the inferred Oort region (3,000 AU) and home
  (`data/simulations/wf_voyage_v1.json`, written by `src/wayfarer/voyage_scenario.py`). The ship is the released operating point: 16,356 t at
  departure, 6,022 t dry, 21.8 MN at 19,201 km/s exhaust speed. No engine today demonstrates that exhaust speed (FICTIONAL); masses of the
  bodies are JPL's, their places are those of the solar catalogue. Tugs pull the ship clear (SIMULATION staging) and the main engine stays
  locked until the Yard is 1,000 km away and outside the plume's cone, where the jet spread over that cone is about 550 W/m2, below
  sunlight at the Earth (an upper bound; plume heating and erosion themselves are not modelled). A closed-loop guidance then burns, turns
  the ship and brakes with the same engine into an orbit clear of the catalogue's moons; the visitor can steer, pause, warp up to 1,000,000x,
  turn for home under way or go back to the last stop. **Look ahead** moves only the camera to the destination on arrival day while the
  mission clock waits, and the HUD says so. PROTOTYPE: the Yard's orbit (8,000 km about the Moon), tugs, arrival orbits, guidance and the
  start date. Left out: moon and ring gravity except the Moon's, oblateness, finite light time. Check `voyage` (every arrival and return within
  0.1 m/s; 1 m/s at the Oort point) and `voyage-helm`; numbers in `references/evidence/helm_voyage_202.json`.
- **Practice: a blade stops cooling (#249).** A training copy of the voyage; the visitor's own flight waits unchanged and comes back when the
  practice ends, is interrupted by the walk or a reload, or is started again. Two pumps of one radiator blade stand still in the burn for Mars.
  One temperature stands for the lithium that still flows: heat capacity times its change is the drive's heat minus what the fed blades radiate
  (fourth power of the temperature, 1,800 K at the budget's limit). Drive heat 10.45 GW and limit 10.80 GW come from the heat budget; three
  blades carry the full engine, two carry 69 % of it. The engine eases itself at 1,900 K. The engineer suggests a drone look, which needs the
  engine off; the drone's heat camera shows the blade that has cooled for longer, and starting its pumps restores full thrust. Measured in the
  native check: planned arrival 5.1 days, about 15 hours later on two blades, under 15 minutes later after the repair (the guidance does not
  resolve less). Classes: the 4 in 100,000 share of the fusion power that reaches the ship is a TARGET that research has not shown; the blades'
  limit is MODEL; 565 t of lithium in the loops and the 100 K margin are ESTIMATE, the allowed heat storage stays OPEN (OD-010); the melting
  point is MEASURED; the fault and the readings that disagree are FICTION. Left out: temperature differences inside a blade, pump run-down,
  thermal stress, sunlight. Source `src/wayfarer/cooling_exercise.py`, file `data/simulations/wf_cooling_exercise_v1.json`, check `cooling-practice`.
- **Distance and speed: five exercises (#253).** Each sets one condition at the helm, shows what follows, says how sure that is, keeps the tries
  side by side and starts over as often as wanted. They run on the practice ship; the visitor's own flight waits unchanged. *A first burn*: 1, 6 or
  24 hours of full thrust on the voyage's own flight model (a training burn, not the ship's First Ignition). *Ask the Earth*: light time from the
  Moon, Mars, Jupiter, Pluto or the Oort point against three invented faults, each with the time the ship's models leave: lithium at its limit after
  76 s, the ring's cooling 17 minutes, the air unit 10.7 hours. *Live on sunlight*: sunlight at the same places and the solar panels a coasting ship
  would need (ESTIMATE: cells that keep 30 %, the 4.0 MW coast load). *Come home again*: the rocket equation with the ship's masses for the way out
  at 0.8, 1.6, 2.4 or 3.2 % of light speed; home after 11.9 years with 38 % left, after 6.1 years on empty tanks, after 8.1 years at 0.8 % home, or
  not at all. Reserve, food, wear and dust are left out, so none of it shows that the return is feasible; the exhaust speed is a TARGET. *A grain of
  dust*: the energy of a 1 µg grain is physics; the shield rule is quoted only at 7 and 10 km/s, where walls were tested, and above that the answer is
  OPEN (`lab/studies/dust-shield-validity`). Source `src/wayfarer/flight_exercises.py`, file `data/simulations/wf_flight_exercises_v1.json`, check
  `flight-exercises`.
- **The flight as the visitor sees it (review note 73).** One flight is offered, the voyage. At the Yard and in orbit one button,
  **Choose where to go**, comes first; the key line names only what works in the phase at hand. Each phase has its own camera
  (`helm_camera.gd`): the tugs from close by, the turns from beside among still stars, the engines from behind as they light, the arrival
  with the ship on the left and the planet growing on the right; in orbit the view goes round with the planet. A drag, the wheel or Camera
  takes the view over until a later phase. The clock slows by itself while the ship turns, lights its engines and arrives, and one turn round a
  planet takes at least 20 s on screen; the readings say so, and only the display is paced, never the integration. A destination whose way is still
  shut can be waited for at the Yard or in orbit. Ending a voyage by the buttons asks once more. PROTOTYPE presentation.
- **The flight in stages.** From the tow to the arrival a strip shows the stages (tow, release, turn, engine on, turn round, brake, arrive),
  which one runs, how long until the next and why it happens. One slider sets how fast time runs. The countdown is exact, since a copy of
  the flight is flown ahead. The last ten seconds before the engine starts run in real time. PROTOTYPE presentation.
- **Where the ship points.** Beside the solar map the ship is drawn as it stands against the plane of the planets' orbits, with up as north of that
  plane, the Sun and the goal. The attitude is the flight's; the roll is PROTOTYPE (dorsal side toward up).
- **One departure, watched from four places (#250).** *Watch from* takes the eye to the helm's forward picture, the lookout in ring A, a drone
  beside the hull and an observation post at the Luna Yard. All four show the one flight: the same clock, tugs and 1,000 km rule; only the camera
  changes, and steering works from each. The readings give the distance to the Yard, the time a signal takes over it (distance over the speed of
  light), the angle the ship fills seen from the Yard, and the sunlight at the ship: inverse square of the Sun's distance times the part of the
  Sun's disc that the Moon, the Earth or the world beside the ship leaves free (CALCULATED; no air, no light from the Moon or Earth). From the
  Yard the ship is drawn at its true angular size, with a telescope of 8 and 40 times, and hidden while a world stands between. The picture shows
  the ship where it is now, not where its light left it, and says so from 1 s of delay on. The drone keeps 35 m from the hull's box and flies
  only with the engine off, so it is home before the turn for a burn. *Skip ahead* runs the tow, the drift and the turn on through the same
  steps as waiting. With reduced motion no camera glides or drifts. PROTOTYPE: the Yard, its post, the tugs, the clearances and the drone's
  rules; the rings stand still in the picture. The lookout and helm rooms of the walk do not show the voyage. Check `departure`.
- **Flight state (WF-9, #93).** The session holds the ship's flight (`godot/scripts/flight/flight_model.gd`), the #88 flight state ported to
  the runtime. It advances every tick in every perspective: at the helm's time warp while someone is at the helm, at 1x otherwise; the crew
  clock stays 1x. A spacewalk is held while the engine thrusts. The distance test places the ship at Jupiter, 40 AU, 324 AU and 4.24 ly in
  sector coordinates with a marker 120 m ahead. The #88 Mars scenario (`data/simulations/wf_flight_v1.json`, with the study's earlier 18,811 t
  ship, `fiji_crown.json` inputs 3940e6e3) is no longer offered to visitors and stays as the reference of check `flight`. CANDIDATE flight; helm controls and guidance PROTOTYPE.
- **Check** (`-- --check-excursion`, WF_GODOT_EXCURSION, in `runtime-export`): both excursions driven through the player's own actions:
  the shut outer hatch and spine-port gate stop the body, the inner hatch refuses while the outer is open, a shut corridor door blocks a
  body walking into it, both circuits are walked completely (72 of 72 bins, out of the landing well onto the passage and back), the
  rings lock at their index, every learning point is found and stepped through on the ring A circuit, the station is reached again, and no step moves the body more than 0.05 m beyond its own velocity (0.04 m
  measured, at spawn). Both excursions take 88,000 physics frames, about 100 s headless natively; the same check passes in the
  WebAssembly build in headless Chromium with drawing off (about 1,470 s), and the scene draws there without errors.

## Ring cabin CO₂ in the walk (SYS-001, SYS-002) and the Deadship scrubber tutorial (DS-1)

`src/wayfarer/cabin_air.py` (v2) is ring A's cabin CO₂ as one engineering state, with no game logic: one well-mixed free gas volume
(PROTOTYPE 990.6 m³ = the three sectors' net volume + ring A's CIRC-001 corridor gross with its open bays, crew tubes excluded), the cabin's 80 kPa
(BASELINE), the 0.3 % target and 0.5 % control maximum (WORKING), 1.0 kg CO₂ per person-day (41!B15, STUDY), and PROTOTYPE values for
six occupants, 295 K and a removal unit rated to hold twelve at the target (k ≈ 116 m³/h). The step is the exact solution of
dm/dt = G − k·m/V. The unit has three independent fields: mode RUNNING / ISOLATED, fan OK / FAILED and the spare fan's place
NONE / BENCH / CARRIED / INSTALLED; it removes CO₂ only when RUNNING with its fan OK. Operations (isolate, restore, fault_fan, take_spare,
install_spare) come from one table of requirements and effects; a refused operation changes nothing and has a stated reason (a fan is
replaced only with the unit isolated and the spare carried; a unit with a failed fan is not restored). Component readings
(`diagnostics`: supply, controller, fan command and speed, scrubbed flow, bed, removal rate) follow from the state. The time to the
control limit counts from the present state at the present trend. Bands by partial pressure: the control limit (WORKING), plus degraded
habitability (0.8 kPa) and physiological danger (3.0 kPa), PROTOTYPE reference levels, never canon (medical limits OPEN, 12!G22).
The ring is one volume because its intermodule ventilation is assumed to mix it (PROTOTYPE); CIRC doors stand normally closed and do
not change the gas here, so the walk claims no door effect.

The export writes `wf_cabin_air.json` (the operation and refusal tables, 41 checkpoints of a 10 h proof run with its expected
outcomes, the tolerance 1e-9 relative + 1e-9 kg). In the walk, `WfCabinAir` (`godot/scripts/systems/cabin_air.gd`) must reproduce
them before anything is shown. `#interior-systems` (`-- --systems`) creates `WfEquipment` (`scripts/excursion/equipment.gd`, a small
registry of equipment points): at the sector 3 ECLSS bay (`Prod_RA3_GDN_ECLSS`) Ops isolates or restores the unit, and a board above
the bay shows the readout at a labelled ×60 rate.

**DS-1 "Scrubber"** (`#interior-deadship`, `-- --deadship`; TUTORIAL, unscored) is a scenario on the same model. `data/deadship/
ds1_scrubber.toml` holds only the scenario: start state, the injected fan fault and how long before the trainee arrives (10 h, so
the ring starts at the model's 0.326 %), time scales, the bench node (`Prod_RA2_WRK_Tools_Workbench`), eight steps with their completion
conditions on engineering state or player actions, evidence and debrief texts with placeholders filled from the model. It refuses any
engineering value (`deadship.py`). The export writes `wf_deadship_ds1.json` with the Python reference replay; `WfDeadship`
(`godot/scripts/deadship/scrubber.gd`) replays it against the runtime model before starting. The trainee recognizes the warning,
inspects the unit (Use), reads supply, fan, bed and conclusion, isolates (Ops), fetches the spare fan from the sector 2 workbench (one
carried item), fits it (Use), restores (Ops) and starts a stability watch (Ops): 6 h of ship time on the same model at ×1800, which
passes when the ring is removing CO₂ and ends at or below the target, then a debrief. Ship time runs ×30 for the CO₂ model only (rings,
locomotion and doors keep real time) and stops while a page or the controls overlay is open; Ops after the end replays the training.
Checks: `tests/test_cabin_air.py` (12), `tests/test_deadship.py` (4), the runtime checks `systems` and `deadship`
(`--deadship --check-deadship`, WF_GODOT_DEADSHIP) and the opt-in browser part `web_check.py --part training` (real keys and touch).
The default start is unchanged. Design, decisions and the Phase 2B proposal: `lab/studies/deadship/REPORT.md`.

The trainings' consoles fill the screen as drawings with the switches on them (`WfTrainingConsole`, docs/IMPLEMENTATION.md "Drawn menus");
the body stands still while one is open. On a phone (`WfInput.compact`) a learning station's page takes the free band between the page's top row and the
touch buttons, full width inside the safe area, its type stepped down until it fits (`WfPagePanel`, one rule for every screen); the
goal, prompt and map step aside while it is open and return when it closes. The map stays under the touch utility row, which an
upright phone moves below the page's Exit row. A training's equipment points (the ECLSS bay, the workbench) are amber marks on the
map's rim.

**Ring A air by compartment (SYS-002, Deadship Phase 2A).** `src/wayfarer/ring_air.py` splits the same CO₂ into ring A's nine pressure
compartments: sectors A1–A3 at their net volume and the six corridor halves AC1a–AC3b at their gross cavity with the open bays, 990.6 m³ in all (the
SYS-001 volume, nothing counted twice; crew tubes and vestibule outside, their hatches held CLOSED, PROTOTYPE). Connections: the nine
CIRC doors, one loop round the ring, and one PROTOTYPE intermodule-ventilation duct pair per bulkhead (balanced supply and return,
0.066 m³/s, with a damper; no ventilation is in canon). An open door exchanges Q = (Cd/3)·W·H·√(g·H·ΔT/T) both ways (Cd 0.6, ΔT 0.5 K,
PROTOTYPE: about 139 m³/h at ring A's floor gravity); a closed door or damper seals. Every exchange is balanced, so each compartment's
gas amount stays P·V/(R·T) and no pressure state is needed. The occupants (PROTOTYPE two per sector) add CO₂ where they are; the unit
draws from sector 3 only, at SYS-001's k. The linear system is stepped exactly, y(t+Δt) = exp(AΔt)·y(t), with the generated and removed
totals inside the same exponential, so the ledger is a check, not a definition. In DS-1's configuration (doors shut, ventilation on)
the steady state runs from 0.150 % in sector 3 to 0.223 % in sector 2 (well-mixed: 0.150 %); DS-1 keeps its one well-mixed volume.
The export writes `wf_ring_air.json` (topology, exchange rates, 11 hourly checkpoints of a 10 h run through cases C, D, E, B and F); `WfRingAir`
(`godot/scripts/systems/ring_air.gd`) repeats the step operation for operation and must reproduce them first. `#interior-airflow`
(`-- --airflow`) creates `WfAirflow` (`scripts/excursion/airflow.gd`, a WfEquipment): the walk's CIRC door leaves are the door edges
(off the seat = open, read every frame, no second door state), Ops at the ECLSS bay switches the ventilation, the bay's instrument panel (a chest-height screen on the bay's face,
shared with SYS-001's readout, `WfEquipment.mount_display`) lists the nine compartments by sector and the ring map colours them by CO₂ with each bulkhead's connection (green door, blue duct, red none). Checks:
`tests/test_ring_air.py` (14) and the runtime check `airflow` (`--airflow --check-airflow`, WF_GODOT_AIRFLOW), also in
`web_check.py --part training`.

**A trace species: NH₃ (SYS-002 v2).** The same compartments and exchange flows carry ammonia as a second, independent species with
its own state z = [c₁…c₉ (kg), S (kg left in the source), released, removed, ∫c₁…∫c₉], stepped exactly as z(t+Δt) = exp(BΔt)·z(t); the CO₂
equations and their checkpoints are unchanged (NH₃ never enters A). A source is scenario data, never a default: a finite inventory in one
compartment releasing at the first-order rate S/τ, LEAKING until it is empty or ISOLATED (what it still holds stays in it, accounted).
The only NH₃ sink is a trace-contaminant control element (TCC) in the sector 3 ECLSS bay, independent of the CO₂ unit: 15.3 m³/h through
a phosphoric-acid-treated carbon bed at 0.95 single-pass capture (ISS TCCS values, NASA NTRS 20070019823 and 20170006640; PROTOTYPE for
Wayfarer). Left out, both conservative: NH₃ dissolving in cabin condensate, and the bed's capacity. Concentrations are kept in kg, mol/m³,
mole fraction, ppm and Pa (`trace_units`) at the ring's 80 kPa and 295 K. The integral states give each compartment's exact exposure
(ppm·s); `src/wayfarer/air_exposure.py` adds them along a person's places and takes time-weighted means over the reference durations of
NASA JSC 20584 Rev D (02/2026) p. 9, ammonia: 1 h 30, 24 h 20, 7 d to 1000 d 3 ppm (`NH3_SMAC`, an external reference, not Wayfarer's
medical limit, which stays OPEN). The package carries a second checkpoint run (`trace.proof`); `WfRingAir.verify` reproduces both, and
`godot/scripts/systems/verify_ring_air.gd` reports the deviations and the cost without a scene. Tests: `tests/test_ring_air_nh3.py` (21).

**Deadship DS-2B "Shared Air" (training, unscored).** `#interior-shared-air` (`-- --shared-air`) runs a scenario layer over SYS-002 v2
without changing it: `data/deadship/ds2_shared_air.toml` (scenario values only, PROTOTYPE; `shared_air.load` refuses engineering keys) sets
the hygiene A urine source (7 g, τ = 1 h), the alert, the trainee's containment work at the store, three crew pairs and the 3 ppm reuse
criterion. `src/wayfarer/shared_air.py` (`Run`) is the deterministic reference: a fixed 10 s step; pairs ordered by intercom walk door
routes at 40 s per compartment and never cross a sealed bulkhead (door and damper pair shut); each person's exposure is the model's
compartment integral; a watch continues the same model at ×1800 to 24 h, takes a verdict (NOT_CONTAINED, CO2_LIMIT, TEMPORARY,
STABLE_RESIDUE, STABLE) and projects to 7 d, applying only what the trainee declared: a duct reconnection scheduled at the ECLSS bay (every damper pair
opens and the fans run at that ship time, doors untouched; `[watch] reconnect_options_h`) and the RESTORE plan at 24 h (dampers, fans
and both units; doors stay as left). The verdict also reports the CO₂ peak where people were and the crew-hours above the 0.3 %
target (`degraded`); 0.5 % stays the limit. Three strategies are viable and non-dominated in play: isolate, purge, and separate with
a timely reconnection (report §36). The package `wf_deadship_ds2.json` carries 21 reference cases with checkpoints;
`godot/scripts/deadship/shared_air.gd` (`WfSharedAir`) mirrors the machine and `check_shared_air.gd` replays all 21 within the
model's tolerance and plays five strategies through Use and Ops. Tests: `tests/test_shared_air.py` (23).

**Ring services (SYS-003).** `src/wayfarer/ring_services.py` keeps both habitat rings as one well-mixed volume each (990.6 m³ with its open bays, SYS-001's
resolution): cabin temperature, water vapour and CO₂. It also models the cooling chain that holds them (a CHX fan over an ε-NTU coil,
a proportional temperature control valve, two coolant pumps, a heat pump at 0.5 of Carnot into the 320 K cold loop, with normal and
economy setpoints; the coil's surface temperature is the root of its heat and condensation equations, found to 10⁻¹⁰ K with the heat
pump's capacity limit), the electrical side (G1/G2 on buses A/B while the plant runs; the 2 MWh main battery through converters BC-A/BC-B;
a tie breaker; trips on overload; each ring's survival packs for its survival loads only; the pulse bank's 200 kWh charge for a
restart) and the line-replaceable parts (ECLSS fan, coolant pump, converter families). Crew loads come from BVAD 2022 and the owner's
1.0 kg/d CO₂. Every watt drawn in a ring heats it. Water, CO₂, heat, coolant, energy and parts ledgers close. The architecture, the
capacities and the loads are PROTOTYPE (the whole-ship load `power.rating` and the survival reserve's capacity are OPEN). The
package `wf_ring_services.json` carries a model proof; `godot/scripts/systems/ring_services.gd` (`WfRingServices`) must reproduce it
at relative 10⁻⁹ before a scenario starts. Tests: `tests/test_ring_services.py` (11).

**Ring provisions (SYS-004).** `src/wayfarer/ring_provisions.py` gives the water, waste and food of both rings, coupled to SYS-003 without a
second model of the air: it adds machines (membranes 1 kW, dryer 0.5 kW, farm lamps) to a copy of SYS-003's equipment list and passes it each
ring's vapour, the CO₂ plants take, and the power that leaves as vapour or plant matter. Water: drinking, washing and urine go through membranes
at the owner's 90 % scenario; slime doubles about every 6 days (LITERATURE range 2.3–15.4 days) and leaves a quarter of the flow at full
cover (PROTOTYPE) until a swap. Waste: brine, trash and plant waste are dried, the vapour returns through the cooling coil, bricks remain.
Food: plantings of staggered age grow by light, CO₂, humidity and water at NASA BVAD 2022 rates (leaf, fruit, potato, wheat); the crew eat fresh
food first, the owner's 10,000 kg store covers the rest. Rates, sources and the OPEN list: `data/ring_provisions.toml`. Mass, plant carbon and food
ledgers close. Two layouts: `today` (4 m² of Garden trays per ring) and `farms` (three bays of 31 m² more, PROTOTYPE).
What it says for twelve people, membranes swapped monthly: today's Garden gives 0.5 % of the calories and 1 % of the oxygen, and the store lasts
458 days; with the farm bays 10.6 %, 23 % and 509 days. Of potatoes alone, twelve need about 10 bays for oxygen and 14 for calories, at 135 W of lamps
per m² averaged over the day. The water loop needs no makeup while the dryer runs, because packaged food and breathing bring water in; the gain is about what making
the missing oxygen would take, which is OPEN and not drawn. The farm lamps pass what a ring's one 16 kW heat pump can carry: with the Garden and Lab
lights off, ring B holds its bay, ring A only with the wheat dark. In an empty ring the plants use up the CO₂ and stop.
Beside the package `wf_ring_provisions.json` stand a 36 h coupled proof and a 60-day one (`wf_ring_provisions_cases.json`); `godot/scripts/systems/ring_provisions.gd` (`WfRingProvisions`) must
reproduce both at relative 10⁻⁹ (native check `ring_provisions`). The machine panels' one live ring carries it in the service log (`WfProvisionedServices`).
Tests: `tests/test_ring_provisions.py` (14).

**Refuge life (SYS-005).** `src/wayfarer/refuge_life.py` keeps twelve people in the sealed storm refuge with the ship dark: 53.1 m³ of air, oxygen
from bottles, carbon dioxide into lithium hydroxide, heat and damp into the water wall (88 m², 19.5 t), drinking water, food and the 72 kWh store. Laws and
rates are those of SYS-001, SYS-003 and the life-support rows; the rest, its sources, ranges and OPEN list: `data/refuge_life.toml` (PROTOTYPE).
Stores for 72 h (the owner's rows): 30.2 kg of oxygen, 47.8 kg of lithium hydroxide for 36 kg of CO₂, 90 kg of water, 65.9 kg of food. **The cold of the wall is a store too:**
people, machines and cartridges give off about 2.1 kW of dry heat and 0.9 kg of vapour an hour (72 h mean). With the wall at 10 °C when the door shuts, the room is at 22 °C and 88 % humidity after 72 h;
at 17 °C it just holds, or at 12.6 °C with poor contact and still water. At 20 °C the room passes the heat limit for miners' shelters (35 °C apparent) after
47 h, at 23 °C after 21 h. So the wall must be kept cold in normal times; nothing in the ship does that yet.
What ends the stay is carbon dioxide: 4.4 h after the last cartridge (76 h in all), two hours before the lack of oxygen would. A stopped fan does the same 4.4 h later,
a shut oxygen valve after 6.7 h. Six people with the stores of twelve are stopped by the power at 75 h (the heater runs) and by the air at 84 h; with heater and lights off they
pass 120 h. One of the two power modules gives 39 h, or 117 h for fan, air watch and wall pump alone. A day more for twelve takes 10.1 kg of oxygen, 15.9 kg of lithium hydroxide,
30 kg of water and 22 kg of food, and a wall no warmer than 14 °C (9.7 °C with poor contact); the power then ends at 94 h unless something sleeps.
`godot/scripts/systems/refuge_life.gd` (`WfRefugeLife`) must reproduce the packaged proof at relative 10⁻⁹; the native check `refuge_life` also replays all nine cases. Tests: `tests/test_refuge_life.py` (6).
**Shown in four panels (#456, not yet in the room):** water wall, air unit, store of power, storm watch. Less water in the wall (`refuge_wall.py`, August 1972 near
the Earth, marrow) means 17 to 274 mSv and 129 h of cold with the full 20 cm, 47 to 365 and 97 h with 15, 110 to 557 and 65 h with 10, 256 to 1,223 and 33 h with 5,
915 to 4,962 and no cold without any. So the wall could lose a quarter and still be cool for 72 h. The upper end is over NASA's 250 mSv even with a full wall, because nothing is counted along
the open spine bore (OPEN, RAD-STORM). Near Jupiter the storm outlasts the stores (82 h to its last hundredth), but there a person outside gets 144 mSv at most.

**Deadship DS-2C "Borrowed Air" and DS-3 "Dark Bus" (training challenges, unscored).** Both run on SYS-003 through one scenario machine,
`src/wayfarer/ship_ops.py` (`Run`), mirrored by `godot/scripts/deadship/ship_ops.gd` (`WfShipOps`). The scenarios
`data/deadship/ds2c_borrowed_air.toml` and `ds3_dark_bus.toml` own only training values (PROTOTYPE); `ship_ops.load` refuses
engineering keys. The trainee works at ring A's sector 3 ECLSS bay (inspect, isolate, remove and install parts, take and stow) and
the sector 2 ops console (switch loads, the tie, breaker resets, the economy setpoint), and orders two abstract pairs by intercom (fetch a
ring B part, move to ring B; a crossing is 15 min). A page pauses the clock. The declared watch runs the same model to 24 h (DS-3:
through its 48 h restart window), then a 7-day projection. Verdicts: CO2_LIMIT, HEAT_LIMIT, HUMIDITY_LIMIT, COLD_LIMIT,
RESTART_FAILED, TEMPORARY, STABLE (degraded above the 0.3 % CO₂ target or outside the humidity band). The metrics are shown side by
side and never weighted.
- *Borrowed Air* (`#interior-borrowed-air`, `-- --borrowed-air`): ring A's CO₂ fan and pump 1 fail together, no spare, ring B empty
  in coast setback. Three non-dominated ways out: shed and borrow ring B's fan; borrow its fan and a pump; warm ring B and move the crew.
- *Dark Bus* (`#interior-dark-bus`, `-- --dark-bus`): plant down for a 48 h service, then converter BC-B fails. Bus B's survival loads
  fall to the packs, and the tie only holds if enough is shed. Three non-dominated ways through: shed the Garden; darken ring B;
  economy. Each ends with a different battery margin against the restart's 200 kWh.

The packages `wf_deadship_ds2c.json` (11 reference cases) and `wf_deadship_ds3.json` (9) carry checkpoints and debriefs. Godot replays
one case at load and all of them in the runtime checks `borrowed_air` and `dark_bus`. Tests: `tests/test_ship_ops.py` (18).

*Model validity.* SYS-003 is a cabin balance with the CHX as its only heat path. It is valid for cabins between 10 °C and 35 °C
(the habitability limits ±8 K). Outside that range the omitted mechanisms would act: passive exchange with the lining and hull,
cabin heaters, and equipment cutouts. Where people live, `ship_ops` records the first step outside the range and the last valid
state, and keeps peaks inside it. The debrief and readouts show the bound, never an extrapolated temperature. The state is not
clipped, so the ledgers still close. Every viable strategy stays inside the range. The ring cabins' passive exchange and heater
power are OPEN.

*Sensitivity.* Dark Bus's viable set depends on three PROTOTYPE or OPEN values within a narrow band: the converter rating
(≥ ~37.5 kW), the lumped ship load (≤ ~16 kW per bus), and the battery and restart window (within about ±10 % and ±6 h). The
lessons and the ranking of the strategies' margins hold across every variation. Borrowed Air is insensitive to the electrical values.
Its one-pump "shed" requirement is a 0.3 K margin result that any passive hull loss would remove.

Phases 2 and 3 are TECHNICALLY COMPLETE and owner-accepted (2026-11-16). Phase 4 (competitive Deadship, Hullrun) is PARKED until the
spacecraft model is complete and the owner reauthorizes game work. Design and evidence: `lab/studies/deadship/REPORT.md` §39–§58.

## Retired runtime scenes

The Godot review menu, the ship inspector, the guided induction walk, Demonstrator 01 with the Ship Navigator, its SPACE view and the
forward defense explorer, the First Ignition timeline player and thermal explorer, the life-support simulator, the physics lab, the EVA
drift and the M5/M6 hologram scenes are retired; commit 038ae90 holds them. The pure modules and data they
read stay as engineering screens with their tests: `ship_navigator.py` and `data/ship_navigator.toml`, `space_navigator.py`,
`forward_explorer.py` and `forward_scenario.py`, `life_support.py` and `data/life_support.toml`. No runtime scene consumes them now;
the export still packages the First Ignition timeline (`flight_timeline.py`) in the manifest. The walk's action registry still lists
the retired scenes' contexts (below) until it is pruned.

## Maintenance drones (DRONE-001)

S&E 51–54, Eye 46 and Tale 29 (TOC route keys `ignition.wayfarer.drones.*`) give a STUDY fleet: seven task classes, 11 IVA + 13 EVA = 24
mobile units (20 active, 4 reserve) and two fixed arms outside the 24. Every mass, power, speed, reach, load and latch rating is OPEN and every
station is UNPLACED / CAD OPEN, so `[drones]` holds the owner counts and envelope classes as OPEN and each station as a PROTOTYPE anchor on
existing geometry. `drone_fleet.py` resolves them; `WF_DRONES` (`Assembly_DRONES`, kind `drone_proxy`) holds the stationary docks, units,
rails and arm bases; the ring rover and duct cassettes are sector fit-out (`Drone_Dock_FloorCassette`, `Drone_Dock_DuctCassette`), so they
turn with their ring; the DS-11 radiator crawlers sit on the existing SP-51 root docks. The owner's answers of 2026-10-13 (S&E
15!A182:A187, source `owner_drones_2026_10_13`) are applied: the first root dock of each blade is the only powered HOME dock and the other
SP-51 positions are unpowered track / tool stops (same envelopes, relabelled); DS-01 and DS-09 sit in the bay next to SP-49; DS-13 is an
accepted L2 route with operations HOLD; every class carries its DGT-016 precedent with the owner's 54 DGT-SRC-01..08 status, as provenance only (DR-IVA-03 and DR-EVA-04: NO
DIRECT FLIGHT PRECEDENT IDENTIFIED); the latch (F_axial = m x 1.5 g0) and energy (Wh = P x h) formulas are carried with their inputs OPEN.

| Where | Stations |
| --- | --- |
| SP-45 storeroom racks | DS-02..04 reserves in the SP-49 bay (Outer bay 1.1); DS-01 survey flyers (shelves 1–2) and DS-09 micro crawler cassettes (shelves 3–4) in the bay next to it (Outer 1.2), as the owner's SP-49 service area; the stationary spine alcove itself is CAD HOLD. No illustrative containers in drone cells |
| Ring sectors (both rings) | DS-05/07 rover floor cassette (WORK_MEDICAL_OPS); DS-06/08 duct crawler door on the ECLSS bay (Garden) |
| Shield truss, aft side | DS-10 four Bow Shield crawler docks on spokes 15/105/195/285° with radial rails; DS-15 forward arm base |
| Casing | DS-11 (SP-51 first-root HOME docks), DS-12 reserve, DS-13 spine crawler track at 110° with three docks (operations HOLD: no traversal while hot blades operate), DS-14 aft cradles, DS-16 aft arm base |

The fit screen covers DGT-002 counts, DGT-003 clearance to existing hardware, fittings, corridors and shield spokes, the 14 m maximum
body, DGT-005 ring sweeps (0.5 m margin), DGT-006 truss aft face, EYE ports for r4/r16/r24 and Crown ports, DGT-007 blades and DGT-008 the
casing's aft end; a geometric blade gap is not a radiant heat duty (15!A184). The rig block `drones` carries the fleet (`WF_DRONE_FLEET` v3, with precedent, operations and formulas), its keep-outs and `WF_DRONE_SCENARIO` v1: the DR-EVA-03-U03 service run on the
DS-13 track (inspect the SP-53 mast foot, tool-changer latch check) and three fault replays (power loss, rail jam, lost link), on explainer
time, gated by the 53 configuration rules (HIGH_POWER LOCKED). The keep-outs (`drone_fleet.keepouts`) bind DGT-005/006/007/008 to the
rig's existing massless volumes (`WF_SIMPROXY_RING_n_SWEEP`, `_SHIELD`, `_RADIATOR_nn`, `_PLUME_STUDY`) with the drone margin and measured
gap; they are not duplicated as drone meshes. The Ship Navigator's drones hotspot SHOW ME plays it (`drone_demo.gd`:
X run, K what-if configuration, Z/Y by guidance mode; check `nav_drone_demo`). `drone_routes.py` maps DGT-009: per class the 51 J jobs onto existing geometry as ROUTED / CARRIED / HOLD / PROHIBITED edges, the swept
clearance of each routed unit to existing hardware and the reach each job needs from its route (rig `drones.routes`, `WF_DRONE_ROUTES` v1;
reach OPEN, so no job passes). DGT-019 (owner 2026-10-17, 15!A201 / 54!A29 / 98!A111): `drone_routes.dgt019` turns the five route
choices into a per-job gap matrix (WF_DRONE_ROUTES v2): (a) DS-16 arm for aft utilities and DS-14 recovery, roots by DR-EVA-02 from DS-11
(no 94 m root service from DS-16); (b) ring rovers sector-bound, crew carry between sectors; (c) the one-sided 110° spine track, the far
side (19.3 m) by arm or crew EVA; (d) remote dock recovery by fixed arms or crew (9.3–12.3 m, a geometry demand); (e) Bow Shield rail + arm
first. 29 jobs, 0 pass: each keeps a reach, payload or route deficit; no rail, station or drone is added. On the drones card C overlays it (OFF, all with the DGT-019 summary, one class at a time): routed legs, each target coloured by status
with a dashed reach line and its length, the interior classes on the card text (check `nav_drone_routes`). Every 54 gate stays HOLD; the gate register, conflicts and
the owner answers are in [references/DRONE_001_2026-10-13.md](../references/DRONE_001_2026-10-13.md). Evidence: full pipeline
`runs/20261013T193251Z-pipeline` (baseline `drones_l2_owner`), close-ups `preview.py --views drone_spine_detail drone_brow_detail drone_root_detail`,
navigator stills `drone_stills/` in `runs/20261013T142915069047Z-runtime`. Body candidates for every class (mechanisms, GU-SIF fittings,
actions, GLBs) are accessory assets outside the ship and replace no proxy (DGT-017 HOLD): [docs/ACCESSORIES.md](ACCESSORIES.md).

## Player controls (ACI, CTRL-001)

Wayfarer defines the actions; the player chooses the inputs. The Godot runtime has one player-action registry, the autoload `WfInput`
(`godot/scripts/controls/wf_input.gd`). Each action has a stable id (`player.move_forward`), a name, a description, its contexts, its
kind (press, hold, axis), its layout policy, and, new with CTRL-001, `setup` (the experiences that need it before the player can move)
and `share` (the action whose keyboard input it uses in another context). Actions are bound through Godot's InputMap, one context per
scene beside the always-active `ui` (Confirm, Back, Controls, guide, details): the walk sets `excursion` (Explore Interior), EVA
Operations `evaops` (Explore Exterior), the helm `helm`. Gameplay reads only action states: `WfInput.strength(id)` / `held(id)` for holds, and
`WfInput.action_of(event, contexts)` or `event.is_action_pressed(id)` for presses, so no playable scene knows which key was pressed.
The registry still lists the retired scenes' contexts and actions (`walk`, `body`, `demo`, `nav`, `explorer`, `space`, `inspector`,
`flight`, `thermal`, `life`, `lab`, `eva`, `holo`); no scene activates them, and they never block a key of a playable action. Bindings
change which input triggers an action, never forces, speeds, propellant or permissions (S&E 46 DYN-007, 47 SIM-010, 49 NAV-003).

- **Essential actions.** Explore Interior needs Move forward, back, left, right, Jump and Run; Explore Exterior needs the same four
  moves (its `evaops.fwd/back/left/right` share them: on the walkway they walk, flying they thrust), Turn left, Turn right and the
  Magnetic boots. Mouse look needs no binding. Every other action keeps its suggested key and is listed with it on screen.
- **One set of keys.** What does the same thing everywhere has one key in all three experiences and is changed once: moving, turning, use,
  camera, map, next place, pointer, going out, going in and the helm (`share`). The helm steers with the moving and turning keys and keeps the arrows
  and Page up/down beside them (`also`). Controls lists these first, then what exists only here.
- **First visit.** A new profile has no keyboard input for any essential action (controllers keep their defaults; touch-first
  devices get the touch welcome and on-screen controls instead). When an experience starts (`WfInput.begin`), any essential action not
  configured takes its suggested key at once (W/A/S/D, Space, Shift; J/L, V; owner 2026-12-22) and a notice names the keys and the
  Controls menu that changes them; nothing pauses. The step-by-step setup ("Configure your controls · Which key would you like to use
  to move forward?", then the rest in order) opens from the Controls menu (Set up again, Clear all). Each press is taken at once;
  Shift, Ctrl or Alt alone count when released alone; Esc goes back a step and is never a game key; "Play with the controller" skips
  the keyboard setup for the visit. A conflict shows the other action and offers swap, replace or another key.
- **Configured** means the player chose or knowingly kept the key (`[setup] confirmed`) and it still has one; a profile file alone is
  not enough. Shared moves are chosen once: Explore Exterior after Explore Interior suggests only Turn left, Turn right and the boots.
- **Conflicts.** The same input on two actions that can be active together is refused until resolved (swap, replace, cancel); a
  shared key is checked in every context that reads it (Move forward on I would collide with EVA's Pitch up). The same key may serve
  contexts never active together (Interior Jump and EVA Push off are both suggested on Space). Confirm, Back and Controls and every
  essential action always keep a keyboard input, and Esc stays locked on Back.
- **Controls menu** (the Control Codex). The Controls button at the bottom left (beside the page's Exit) or F10 opens it in both
  experiences; it works with the mouse alone. It lists what a player can do, in groups with moving first, and says in a sentence what each
  action does; its input stands beside it as a chip. No keyboard or controller is drawn, since layouts differ. Walk inside, Go outside, Helm
  and Settings are its tabs; it opens on the running experience. A chosen action can be changed there: change a key, add a second key,
  remove a key (refused where a key is needed), the suggested key, hold or toggle. Settings holds set up again, suggested for all, clear all.
  The tree pauses while a key is captured. Accessibility settings (latching holds, stick dead zone 0.2–0.65, sensitivity ×0.75–×2,
  never past full speed, panel size 100/125/150 %) are set under Settings.
- **Labels.** Every HUD line, goal, prompt and key list prints the player's current binding (`WfInput.label`, `WfInput.keys("{id}")`)
  as coloured key chips (`controls/key_text.gd`); an unbound optional action reads "unassigned". The web shell and the launcher pages
  name actions, not keys. The web export's font has no arrows, ticks or warning signs, so keys are named in words ("Up arrow", "Full
  stop") and the HUDs use no such symbols.
- **HUD size and layout.** The interface is drawn in CSS pixels on every screen (`wf_touch.gd ui_density`), enlarged up to 2x with a
  desktop window larger than 1280 x 800; HUD text is 15 px or more (14 on a phone) on dark panels (`WfKeyText.dark_panel`). The
  spacewalk shows speed, nitrogen, contact, next stop and the main keys; `evaops.details` (0, or Settings on a phone) shows every reading and key. On a
  phone the text, the two sticks and the buttons have separate areas, world markers stay between them (`marker_area`), one button at the lower right does the next
  step and everything else stands in the Menu, and one start screen explains the touch controls. In the spacewalk only the
  next step's line and the buttons that can act now stand on a phone; the rest, Help too, is under More.
- **Cameras.** The walk's camera widens its field of view on an upright phone. The spacewalk camera swings past a part of the ship that comes between it and the astronaut until the visitor turns it; from then on only the visitor does. The helm's camera puts Mars to the right of the ship.
- **Keyboard layouts.** Movement binds the key position (physical keycode), so a chosen key stays put on QWERTY, QWERTZ or AZERTY, and
  keeps the printed character the player pressed for its label (AZERTY's Z, not "W"); every other action binds the printed character.
  A key nobody pressed yet takes its label from the system's layout, in the browser from `navigator.keyboard` (Chrome and Edge); where
  neither is known it keeps the US name until the player presses it. Conflicts still compare key positions on the web.
- **Profile and persistence.** `user://wayfarer_controls.cfg` (ConfigFile, schema 7): bindings, `[setup] confirmed`, lesson
  preference and progress, accessibility and touch settings. In the Web export every save also writes the same text into the page's localStorage in the same call
  (`keep_browser_copy`), and the next visit reads that copy first: Godot's own copy of `user://` to IndexedDB is asynchronous and can
  lag or stall under software rendering, and a change no longer depends on it,
  so the profile survives reloads, both experiences (one package) and new deployments,
  per browser profile; nothing is synced to an account. If the browser does not persist it (private window, blocked storage:
  `OS.is_userfs_persistent()` false) or a save fails, the setup and Controls say the keys last for this visit and play goes on.
  An unreadable file is kept as `wayfarer_controls.cfg.bad` and the first-visit setup starts. **Migration:** unknown actions and
  damaged entries are dropped, a required action without a keyboard input is repaired; from schema 3 every custom key is kept and
  counts as chosen, an essential key still on its old default is offered to keep ("Keep W") in the setup, a custom key saved on a
  shared EVA move moves to its source, and an essential action newer than the profile starts without a key.
  Schema 7 made the experiences share their keys: a key chosen for a shared action in one experience now serves all, chosen movement keys stay,
  and an action whose key is taken by that gets its suggested or the first spare one. A notice says so once.
- **Checks.** `scripts/check_controls.gd` (runtime check `controls`, CI after the Godot import; isolated profiles in
  `user://ctrl_check/`) asserts the first-visit setup (Move forward first, custom keys act, the old default does not), returning
  profiles, the shared exterior moves, conflicts (swap, refused replace, cross-experience, allowed reuse), add and remove, clear and
  suggested, schema-3 migration, a corrupted profile, a failed save, semantic injection (touch stick, `trigger()`), touch and
  controller labels, and that checks are never gated. The web check answers the setup in a fresh Chrome profile with the arrows,
  Space and Shift, shows W does nothing, changes Move forward to W in Controls, reloads with the same profile and finds no setup,
  then answers only the exterior's three questions. The physics checks drive the bodies through semantic requests, never keys.

Controller prompts are text, not glyphs. The keyboard-layout labels were checked only on a US layout in a browser. The controller and accessibility review stays OPEN
(49 NAV-019). Audit, library decision and stages: [references/ACI_PLAN_2026-10-17.md](../references/ACI_PLAN_2026-10-17.md).

## Distributed Fiji Crown (FDA Phase VI, released by #21)

`propulsion_representation.active = "DISTRIBUTED_FIJI_CROWN"` links four instances of `WF_FIJI_ENGINE` (`components/`, build target
`FIJI_ENGINE`, source `src/wayfarer/fiji_crown.py` + `[fiji_crown]`) into `WF_PROPULSION_CLUSTER`. Concept D, treatment D2, root R3;
the owner selected them on 2026-12-05, and issue #21 released them as the production propulsion on main (d5869fd). The status is PROTOTYPE
geometry, Track F; the LOCKED one-core canon chain (`[propulsion]`) stays until the proposed four-engine canon amendment
(`phase6/CANON_AMENDMENT_P6.md`) is authorized and written.

- **Engine.** The production Vertex generator runs on the Fiji overrides (shield 2.66 m, radii 5.0/9.0 m), so the Vertex IDs,
  colours and hierarchy carry over; the pulse-only parts (`fiji_crown.core.removed`) are gone. Fiji machinery added: fusion-region
  lattice (24 vanes, 8 longerons, hoop bands), seed rings S1/S2 (the former closure coils), local shadow crown (8 struts, 12 injectors,
  32/40 fins), curtain feed, field-dump ring and the reaction-mass train. Plasma column, curtain and fields are effects (`FX_BURN_CORE`,
  `FX_CURTAIN`), never machinery. Envelope radius 11.43 m within 11.44 m; the removal passage holds (min clearance 0.20 m).
- **Hub and district.** Hub deck, ring rail, 12 bank stands (3 banks per engine, 0.71 TJ each), switchgear, HOT header branches, cradles
  with pickup pads, the MRU rail extension and two crawler robots; parts `CL_`/`HUB_`/`MRU_` in the cluster file.
- **R3 blade root.** Each HOT blade loses its aft-outer corner along a 25 m chamfer (`fiji_crown.root.chamfer_axial_m`); cells, members,
  trunks, markers and fin manifolds stop at the cut (`thermal_geometry.chamfer_cells`): 380 m2 per blade, 7 cells, none in the root band,
  92.7 % of the HOT cell area kept. `radiators.physical_area` (canon) is unchanged; the candidate's HOT balance lives in the mass owner.
  R3 protects the blades from each crown's direct view only; it is not globally fail-safe. R1 and R2 stay research.
- **What flies today.** The engines are drawn, and their mass is not flown yet: the operating point, mass model and every load above
  use the WSI-1.1 ledger (16,356 t, with its 250 t drive row). The heavier ledger below is the decided ship's drive; goal #439 switches
  the flown ship to it, together with 473 t rings.
- **Mass and missions.** No mass is read from geometry. `data/architecture/fiji_crown.json` (written by
  `lab/studies/fiji-drive-architecture/phase6/fda6.py`) holds three configurations: ENGINEERING_REFERENCE (Track R, 3,725 t district,
  21,945 t departure, 0.0102 c four burns), FICTIONAL_PRODUCTION (selected; 1,100 t, 18,811 t, 0.0157 c) and LIGHTWEIGHT_DEVELOPMENT
  (800 t + MAT2, 18,808 t, 0.0157 c; conditional, never the baseline). FORTRESS is 923 t at WSI-1.1 (FX-S8). The released WSI-1.1
  ledger, operating point and thermal ledger stay as they are; the candidate replaces only the 250 t drive_package row in its own ledger.
- **Accelerations.** Kept apart by standing: 0.25 g is the modelled sizing of the 1,100 t district, 0.5 g sustained the provisional
  target, and 1.5 g performance, 3 g surge (~1 h) and 10 g emergency (~60 s plus ramps) are intended only. 1.5 g is the locked ship
  envelope; 3 g and 10 g stay conditional on Fortress-F and the Burn Stack crew requirement REQ-S1. None is qualified.
- **Route (owner 2026-12-23).** Out to the Kuiper belt (30–50 AU), then on to the inner Oort cloud (about 2,000 AU), and home; About shows the cruise-speed travel times (`tools/wos.py`).
- **Mission.** 0.016 c stays the intended maximum. The release compromise is the four-burn full return at 0.0157 c with no emergency
  reserve left; holding the 252 t emergency reserve gives 0.0151 c per burn. One-way 0.016 c with full reserves closes.
- **Gaps kept.** Four-burn 0.016 c full return does not close at fixed tanks (needs FORTRESS at most ~734 t or ve 24.07 Mm/s); the
  radiation gap is 1,843x with curtain confinement and energy transport unresolved; HOT needs 2,227-2,614 K against FT-15's 2,400 K
  (a 2,600 K ceiling would not cover 2,614 K); a full fast field dump is not credible (FT-P6-D proposed). Register rows FT-P3-02/03,
  FT-15 and FT-P6-D carry these as PROPOSED (register 1.7).

## Vertex propulsion cluster

`[propulsion_representation]` selects what the vehicle links: `VERTEX_CLUSTER` links `WF_PROPULSION_CLUSTER` with the Vertex engine,
`FIJI_FOUR_NOZZLE` links the historical `WF_PROPULSION`. The status is SPECULATIVE_WORKING_REPRESENTATION by the owner brief of
2026-11-14: working geometry and the deployed visual only; lore, mission physics and workbook values are unchanged, and the Fiji
canon (S&E 06, Fiji 25) remains the drive of record.

Three assets, one source each (`src/wayfarer/vertex_engine.py`, `vertex_cluster.py`, `components/vertex.py`):

- **A, Vertex Research Demonstrator** `WF-VTX-RD` V4-gate2 (`components/WF_VERTEX_RESEARCH.blend`). The Gate 2 result is kept:
  BLOCKED (`vertex_research.gate2_reason`). It is a reference asset and is never linked into the ship.
- **B, Compact Vertex Engine** `WF-VTX-CE` 1.2.0 (`components/WF_VERTEX_ENGINE.blend`, build target `VERTEX_ENGINE`). The front is at
  local X 0, thrust +X, exit at X −31.2. From the front, it has a target cartridge and launcher, a collar, a 2.2 m X-ray shield,
  closure coils C1 and C2, the burn point 6.0 m aft of the shield, and four nozzle loops L1–L4. Envelope 31.9 m × r 11.44 m (limit 11.5).
  Version 1.1 (owner brief 2026-11-14, `vertex_engine.refinements`) closes the mechanical gaps of the 1.0 audit without changing the
  envelope or the triangle budget: eight shield tie rods carry the closure-coil reaction ring round the shield cone to the collar; every
  coil has a lead turret where its HTS leads (az 270° for C1/C2, 90° for L1–L4) and its cryogen branch enter; each loop's armour shoes
  share a lithium header fed by supply and return jumpers that arc round the cryostat (the hot and cold circuits never share a line);
  the target path runs magazine → transfer → launcher, whose muzzle is held by an alignment ring with three actuators and closed by a
  bore shutter between pulses (there is still no chamber). Unseen tessellation was lowered to pay for these parts.
  It has 264 parts in 12 functional categories (`VTX_<CATEGORY>` collections, with functional colours separate from the physical
  materials). They are built as 22 objects: the closure coils and cryostats stay one object each, and every other part joins
  one object per category and material, `VTX_<CATEGORY>_<material>` (`vertex_engine.families`; `wf_units`, `wf_parts` list the
  parts). The cluster frame and distribution are built the same way as 9 `CL_<CATEGORY>_<material>` objects. Each exported node
  costs about 0.43 kB in the play package, so this keeps the four placed engines inside the play download budget. The mass is about 1,244 t (drawn volume × density, ENGINEERING_PROTOTYPE; 1,090 t before the 1.2 sizing). Interfaces are `IF_VTX_*`; cameras are
  `CAM_VTX_MODULE_PERSPECTIVE`, `_CUTAWAY` and `CAM_VTX_ENGINE_REAR`. The scalings from the research engine (C-01..C-10,
  `vertex_engine.calculations`) hold the research armour fluence: 0.375 t TNT per pulse and 0.31 TW at the research rate
  (CALCULATED). The quarter-power design point needs 5.7 kHz and 29× the research areal heat load, which is SPECULATIVE (VTX-S1..S5,
  each extending a Breakthrough Lab entry).
- **C, Propulsion Cluster** `WF-VTX-CL4` 1.0.0 (`subsystems/WF_PROPULSION_CLUSTER.blend`, in `12_DRIVE`). Four linked instances
  `ENGINE_N1..N4` of asset B sit in the owner nozzle order (+Y+Z, −Y+Z, +Y−Z, −Y−Z) at azimuth 45°, 135°, −45° and −135° on a
  24 m pitch circle, canted 2°, with their fronts at X −134.6. Neighbours have opposite polarity (a quadrupole, so the net torque is
  zero). The frame has a hub, cradles with trunnion pins, spokes and chords, cross-fire vanes and per-engine thrust struts to the
  two nearest of the 12 thrust-ring nodes that clear the comms gimbal sweeps. The power bay sits at X −118.25 with
  `IF_REACTOR_MOUNT`, six trunk lines, and six service lines per engine. Gap 12.7 m, central opening 13.7 m, outer radius 36.5 m
  (0.81 of the shield radius), overall hardware length 323.2 m (ship max 330). Screens (`vertex_cluster.check`, `radiation`):
  135 layouts, 57 pass. The radiator line of sight to a burn point is 1.7 %, and neighbour exhaust onto the loops is 0.48 % with
  the baffle. The field force between the engines is steady while the coils are energised and pulls each engine toward the axis
  (side-by-side neighbours of opposite polarity attract): 13.9 MN and 160 MN·m about its collar (exact coil sets, NOMINAL currents;
  Structure below). The 1.1 dipole estimate of 68 MN "repulsion, a pulse transient" is superseded. Six engines stay parametric (`vertex_cluster.arrangement(6)`, `six_engine()`). This is a screen only: at the 24 m pitch the gap
  is 2.3 m, so the layout fails, and it needs a 30 m pitch, which gives an outer radius of 42.5 m inside the 45 m shield radius.
- **Effects.** One shared mesh per effect (burn core, plasma shell, ignition flash, plume, driver beams, hot loops and shield face,
  ready lamps) is placed four times as `N<j>_FX_*`. The drivers read the dm control props on `DRIVE_MANIFOLD_CTRL`, and each engine
  reads only its own share `s<j>`. The states are OFF, PRE_IGNITION, IGNITION_PULSE, SUSTAINED and SHUTDOWN
  (`vertex_cluster.STATES`). Explore Ship replays them from `model/drive-<hash>.json` (the Drive panel, key D). Each engine holds its
  own state (shown as Off, Prepare, Ignition, Running, Shut down; `web/viewer/engine-words.js`, shared with the fuel panel, which follows
  the engines and sets them): the state buttons command the chosen engines, Start one by one runs N1..N4 on one fixed timeline (3 s apart:
  pre-ignition, ignition at +2 s, sustained at +3 s). Hot hardware follows a
  first-order display temperature (about 4 s to heat, 12 s to cool, PROTOTYPE) and warms from dull red to its display colour; the
  bookmark is `#drive=SUSTAINED` or `#drive=N1.SUSTAINED,N2.OFF,...`. Fields stay invisible; no field lines are drawn.
- **Part inspection** (Vertex Engine 1.1). `vertex_inspect.py` derives from the same part list one record per logical part (stable id
  `WF.VTX.CE.<part>`, category, material, evidence, note, ENGINEERING_PROTOTYPE mass, bounds, render object, related parts) with the
  category anatomy (`[vertex_engine.anatomy]`: purpose, how, physics, speculative, open, interfaces, Weakest Links and Breakthrough Lab
  ids) and the four engine placements, plus the parts' own meshes in one raw buffer (int16 at 1 mm, engine frame). The web export
  writes them as `model/engine-<hash>.json` and `model/engine-parts-<hash>.bin`; Explore Ship loads them only when the Engine drawer
  (key I) opens, picks against the part meshes placed by the engine matrices (about 1.5 cm off the Draco render mesh; hidden render
  objects take no pick), highlights the part's own surface and links `#eng=N2&cat=<CATEGORY>&part=N2.<part>`. No node is added to
  the export. engineering/vertex/ section 4 (Engine anatomy) shows the same categories and links the registries by id.
- **Single source.** `tests/verify_vertex_propagation.py` changes C1 r 2.5 → 2.9 m in a copy, lets `tools/checks.py` select the
  `VERTEX_ENGINE` target, and verifies the new radius in all four instances, in the exported GLB, in the inspection manifest and
  geometry, in the Engine anatomy section, and that each engine's part link lands on that engine's GLB node
  (`references/evidence/vertex_cluster.json`). Since 1.2 it also follows the change through the structural calculation (coil forces,
  C1 strut loads, the manifest's engineering records and the Structure section).
- **Structure (Engine 1.2, `vertex_structure.py`, `fe_frame.py`).** What the engine has to carry if the drive worked, sized against
  PMDS data (`material_physics.get_property`, never typed values). It is a screening calculation, not a certified analysis, and never
  propulsion evidence: the drive stays SPECULATIVE and Gate 2 BLOCKED.
  - *Loads.* Exact circular-loop fields of C1, C2, L1–L4 (elliptic integrals; no third closure coil) under three current sets in
    `[vertex_engine.structure]`: NOMINAL (the C-07 field at the burn point, a null at the shield face), CONSERVATIVE (each loop alone gives
    C-07 at its centre, the cluster study's rule) and EXTREME (conservative with flux compression). The coil-to-coil forces are steady and
    internal: closure coils push L1 aft with 272 MN, L4 is pulled forward with 187 MN, C2 is pushed forward with 93 MN, against a
    0.73 MN thrust. Load cases LC-01..06 (`load_cases`) name each load, its size, its path and its evidence.
  - *Members* (Ti-6Al-4V tubes at the mass model's solid fraction; yield/1.5, buckling factor 3): longerons r 0.31 m, inclined loop seats
    r 0.28 m (the loop's hoop sits `seat_offset_m` forward of it: 2, 2, 1, 2 m, so the seat is a strut; a radial seat would have taken
    the axial force in bending at up to 75× its allowable), hoops 0.35 m, closure struts 0.19 m (C1 set turned 15° to free 270° for its
    feed), reaction ring 0.39 m and tie rods 0.36 m (frame FE, converged on a 3.75° grid; the ring now sits clear of the burn face it cut
    in 1.1). The cage lines (feeders, leads, cryogen, exchange rails) ride 6° round from their longeron inside the hoops, and the lithium
    manifold and cryogen header moved forward of the collar (feeders cross it through penetrations). The cage clearance follows
    (0.63 m), and every structural member clears every other line (`clearances`). NOMINAL utilisation 0.86–0.98; CONSERVATIVE about
    3.4–3.9 and EXTREME about 13–15: no member of this envelope survives those cases. Windings: hoop stress in the 50 % steel case share
    578 MPa on L4 against 667 MPa (2/3 of 316LN's 4.2 K proof stress), CONDITIONALLY_SIZED for NOMINAL only.
  - *Cluster frame:* one FE model of every frame member with the hub and engines rigid; members r 0.68 m (spokes, chords; flank ties
    ×0.8) and thrust struts 0.60 m (engine struts ×1.2; their feet land on the node's inboard face, `strut_foot`, so they stay below the
    aft RCS pods on the node fittings), sized for thrust, nominal field forces, one engine's coils off and one engine
    firing alone. Engine mount modes 1.8–8.2 Hz, far below the 5.7 kHz pulse; the frame is about 1,600 times stiffer than the field's
    pull grows. One engine firing alone turns the ship with 17.4 MN·m; diagonal pairs cancel it.
  - *Blocked or open:* the lithium circuit (no catalogue alloy rated at 1,800 K; a drawn line carries 0.002 % of the fusion power), the
    bore shutter as a tungsten chopper (6.2 GPa rim stress; W strength OPEN), the armour heat flux (VTX-S3), pulse fatigue (2.05e7 cycles
    per firing hour), the cold-mass supports behind the seats and their heat leak, the collar's local design. Every part carries a
    status (ANALYTICALLY_SIZED, CONDITIONALLY_SIZED, FEA_SCREENED, UNSIZED, BLOCKED, SPECULATIVE; `part_engineering`).
  - *Mass:* about 1,244 t per engine (1,090 t before) and 1,353 t of cluster frame (633 t), +1.3 kt in all; ENGINEERING_PROTOTYPE, not
    read by the ship's mass budget or the mission numbers, which are unchanged.
  - Explore Ship shows each part's status, utilisation and note in the Engine drawer, and an optional engineering overlay colours one
    engine's parts by status (legend in text; `#ov=eng` or `#ov=eng.BLOCKED`); engineering/vertex/ section 5 shows the tables.
- **Magnetic design (Engine 1.3, `vertex_magnet.py`, `[vertex_engine.magnet]`).** What the six coils have to do (MF-01 capture,
  MF-02 protect the shield face, cryostats and cage, MF-03 redirect, MF-04 collimate, MF-05 detach, MF-06 stability and degraded modes,
  MF-07 hardware limits and the four-engine field) and whether any current set or coil geometry inside the drawn engine does it. Verdict
  **Outcome B**: no candidate passes every hard requirement, so the 1.2 geometry and NOMINAL currents stay the engine
  (`selected = "M0-NOMINAL"`, `verdict = "PROPULSION_FEASIBILITY_BLOCKED"`) and the candidates are research records.
  - *Evidence levels, reported apart:* VACUUM_FIELD_SOLVED (exact loop fields; finite windings at the conductor; forces checked against
    the energy gradient), REDUCED_PLASMA_MODEL (energy-balance stopping of the 1.22 GJ charged pulse in every direction against the
    distance to hardware, margin ≥ 1.25; a flux-conserving coil response to the diamagnetic pulse), PARTICLE_TRAJECTORY_SCREENED (Boris
    test particles of four species in the vacuum field: no self-consistent response), PLASMA_COUPLING_OPEN, DETACHMENT_OPEN.
  - *Audit:* the 1.2 NOMINAL rule (C-07 at the burn point and a null on the shield face) makes a cusp: nothing stops forward plasma
    (margin 0; 68 % of test particles reach the shield). CONSERVATIVE is a load bound with the same null; the EXTREME flux-compression
    factor is replaced by a model, whose point-dipole form is invalid where the bubble reaches the coils (NOMINAL). The three cases stay
    reproducible as M0 and are still what the 1.2 members are sized for.
  - *Candidates* (deterministic Nelder–Mead, starts and results stored in the TOML, `--optimise` re-runs them): M1 independent currents on
    the 1.2 coils gives a forward mirror (closure coils in the loops' polarity) but stops at margin 1.23 because the C2 cryostat is 4.6 m
    from the burn point; M2 moves C1, C2 and L1 (≤ 1 m, ≤ 10 % radius) and thickens the windings inside the drawn cryostats and passes the
    capture screen at 1.27 with a 106 MN peak coil force (NOMINAL 272 MN), 9.3 T at the conductor and case utilisation 0.83; M3 adds the
    net dipole moment to the objective (no gain: the moment is set by the field the capture needs); M4 (SPECULATIVE, VTX-S1 pushed to a
    quarter yield at 22.8 kHz) keeps the capture at half the currents and a quarter of the forces. A Pareto sweep on the 1.2 coils: margin
    1.0 needs only 48 MN peak force; nothing reaches 1.25.
  - *Why it stays blocked:* every mirror candidate still sends about 19–20 % of the test particles onto the shield through the loss cone
    (limit 5 %); the closure coils are pulled aft by about 100 MN each, so struts and reaction ring need about 3–4× their 1.2 sizes (M2
    resized: struts 0.55 m, ring 0.80 m, +130 t per engine, inside the envelope; never applied); the exit is sub-Alfvénic and the electrons
    stay magnetised, so detachment is OPEN; the pulse-rate field swing heats the cryostat walls at about 7 GW per engine for every 0.1 % of
    the charged power it couples. Fields do not stop X-rays or neutrons: the shield and VTX-S3 still carry those. Breakthrough Lab Weakest
    Link WL-002 (shield field zero, BT-003) carries these limits.
  - engineering/vertex/ section 6 reads `references/evidence/vertex_magnet.json` (written by `python3 src/wayfarer/vertex_magnet.py
    --evidence`; the tests fail when its input hash is stale). Explore Ship's Engine drawer shows each coil's current, force, conductor field
    and case utilisation for M0-NOMINAL and M2, and an optional field-line overlay (`#fl=M2`), fetched only when switched on and drawn as one
    line object: computed vacuum field lines, not light and not plasma.
- **Coupled plasma (Engine 1.4, `vertex_plasma.py`, `[vertex_engine.plasma]`).** The bounded D-21 study of how the pulse and the coils
  act on each other, for M0-NOMINAL and M2. Verdict **Outcome D** (`PROPULSION_FEASIBILITY_BLOCKED`, `THRUST_UNPROVEN`, `DETACHMENT_OPEN`):
  no architecture is shown to work, and the 1.2 geometry and NOMINAL currents stay the engine.
  - *1.3 audit:* the M2 shield share of 18.5 % is the adiabatic mirror loss cone, the same for every species (14.7 MeV p, 3.6 MeV α,
    debris), timestep, origin and speed, count- and energy-weighted alike; NOMINAL puts 68 % of test particles on the shield (cusp).
  - *Model:* a sharp-boundary diamagnetic cavity (Lagrangian thin-shell markers; sheet currents solved against flux-conserving coils;
    sphere benchmark 0.2 %; energy ledger 1.1 % for M2, 0.3 % for NOMINAL; Newton-3 between sheet and coils 6 %). Fast products are
    collective (interaction radius 2–4 m, inside the hardware), so a hybrid-PIC run is the next tool: about 11 core-hours in 2D, about
    12,500 core-hours and 1 TB in 3D (cost only, not run).
  - *Results:* on first pass M2 puts 1–2 % of the pulse mass on the shield and none on other hardware; NOMINAL hits the C2 cryostat at
    0.23 µs and 15–25 % reaches hardware. About 89 % stagnates inside; where it goes next is a closure, not a result: 1 %, 9 % or 28 % on
    the shield (aft, isotropic, channelled). The coils take the pulse: C2 current +37 %, peak coil force 167 MN against 106 MN static,
    conductor 11.0 T against 9.2 T. Impulse 92–126 N s per pulse against 127 assumed.
  - *Heat:* hardware covers 87 % of the burn's sky, so X-rays alone put about 1.6 TW per engine into it (1.8 GW/m² on the shield face, about
    100× a tungsten divertor); the charged share adds 0.7–21 GW/m². The shield needs about 0.02 % or less of the charged energy to survive,
    far below what any closure gives. Eddy heat in the 20 K cryostat walls 0.1–5 GW per engine. Regenerative cooling (T-REG) does not
    replace radiators: a lithium loop needs about 160× the ship's radiator area, hydrogen expelled as propellant millions of times the
    engine flow.
  - *Alternatives:* A1 non-axisymmetric fields cannot remove the cavity's leak points (hairy-ball), only move them, and the free sky is
    only at 134–139° and 143–180°; A2 moving the burn 2 m aft lowers the shield share to 0.2–28 %, a quarter pulse does not help; A3 liner
    and FRC families give exhausts of 30–200 km/s, far below the mission; A4, a renewable lithium-film first wall (VTX-S6, NON_CANON), only moves the heat to radiators the ship
    lacks. engineering/vertex/
    section 7 reads `references/evidence/vertex_plasma.json` (written by `python3 src/wayfarer/vertex_plasma.py --evidence`).
- **Radiation and thermal (Engine 1.5, `vertex_radiation.py`, `[vertex_radiation]`).** Radiation physics, the true 3D exposure of the
  engine's own meshes and the four-engine heat balance. Verdict **Outcome C** (`PROPULSION_FEASIBILITY_BLOCKED`, `THERMAL_CLOSURE_FAILED`):
  no conventional architecture closes; the missing capability is bounded. The engine, M0-NOMINAL and the 1.2 geometry are unchanged.
  - *Audit:* 1.4 booked the whole non-jet 21 % of the yield as X-rays, gave neutrons the photon sky and full absorption, and used an
    axisymmetric screen in which the eight cage longerons were a surface of revolution.
  - *Sources:* the ledger E = charged + photons + gamma + neutrons closes with nothing unassigned. Photons are 12.5 % (hot-ion R2-A), 21.7 %
    (thermal R2-A) and 84.8 % (R2-B, a uniform expanding burn of the implied 6.6 mg target, ρR 97 g/cm², which runs away to about 630 keV)
    of the yield, mostly 30–1000 keV; neutrons 2.9–4.8 % (2.45 MeV D-D, 14.1 MeV bred D-T); 16.4 MeV gammas below 0.01 %. The 1.4 share is
    inside the bracket (UNDETERMINED), but the design jet's 78 % fits the yield only in the hot-ion case.
  - *Geometry:* rays through the 263 real part meshes intercept 62 % of the sky (65,536 rays; mesh refinement −0.2 %), not 87 %. In the
    cluster, neighbours take 0.3 %, radiator blades 0.14 % directly and 3.6 % behind the first part; the cluster frame 6.7 %.
  - *Transport and loads:* Compton-only deposition (lower bound) to full absorption (upper bound): the engine absorbs 6.8–62 % of the
    NOMINAL photon energy. Peak first-hit fluxes are 1–5×10⁹ W/m² at the LOW source, hundreds of times a tungsten plasma-facing limit;
    coils at 20 K absorb 16–242 GW per engine. Photoelectric and pair data and Geant4/OpenMC were not available (bracketed, not run).
  - *Thermal:* the 14.4 GW hot radiator would need 854× its capacity for four engines' radiation alone at the most favourable bounds
    (12.3 TW); with 1.4's charged and eddy heat up to about 4×10⁵×. T-REG options do not help; the engine's own heat capacity holds about
    0.2 s of that heat (storage is not closure).
  - *Candidates:* opening the structure, larger loops and moving the burn point (A1–A3) reduce interception to 38–58 %; the best bound
    (no cage, burn 6 m aft, coils perfectly shielded) still needs 18× the radiator. A5 fits at 0.05 % of design power. A pusher standoff
    closes only as a different engine (shield 470 m from a 37 m ship disc at NOMINAL).
  - *Gap (SR-1..4, Breakthrough Lab requirement):* photons at most 0.59 % of the yield, against 12.5–85 % (21–144×); the lowest point of the
    plasma scan (Ti 150 keV, Te/Ti 0.1) is still 8× above. engineering/vertex/ section 8 reads `references/evidence/vertex_radiation.json`
    (written by `python3 src/wayfarer/vertex_radiation.py --evidence`, about 30 s).
- **Fiji-assisted advanced fusion and nanomaterials (Engine 1.6, `vertex_fiji.py`, `[vertex_fiji]`).** Research only; outcome
  **NEGATIVE**: no configuration closes. Four independent engines, M0-NOMINAL and the 1.2 geometry are unchanged; nothing is canon.
  - *Fiji model:* M = Ms(T, S) tanh(B_seed/B_align). The temperature shape is the Fiji workbook's lattice law (WORKING: activation 650 K,
    saturation 1100 K, release 550 K, quench 1400 K, A_max 30 as the hot/cold magnetization ratio). Bounded, seed-dependent, hysteretic,
    collapsing at quench or beyond 0.2 % strain, inversely magnetocaloric. μ0Ms is held at or below the atomic-moment bound (about 3.5 T),
    because more would be a second extraordinary property.
  - *Field:* the exact dipole-kernel integral with optimal orientation. Fiji liners add millitesla at the burn point; even a solid 2–30 m shell
    adds at most 13 T. The canon law (5 T × 26.3 = 132 T) would need μ0Ms of about 35 T in that shell and about 5×10⁴ T in liners
    (CANON_CONFLICT, reconciliation REC-1..5 for the owner).
  - *Assembly:* thermal isolation from REBCO works (foils, a 300 K shield, MLI). The liner fails: hysteresis from the pulse-rate ripple costs
    GW, and the burn's photon flux on its face is 20–480× what a cooled tungsten face carries, so it collapses.
  - *REBCO:* Jc margin of 6× or more at ≤ 8 T. The fast-neutron fluence at the closure coils reaches a typical limit within seconds; about
    10⁵ attenuation (about 1.7 m of shield) is needed.
  - *Fusion:* spin polarization gives at most ×1.5 (THEORETICAL). The hot-ion electron-balance floor is ≥ 16 % photons even with
    polarization and 90 % channeling, above 1.5's held LOW case (12.5 %); coupled R2-B burns give 51–85 %. The channeling drive costs
    67–300 GW per engine.
  - *Closure (F0–F6):* 854× (F0), 23× (Fiji liner), 18× (an ordinary W liner at 1300 K, which beats Fiji), 43× integrated (24× without
    the channeling and liner overheads). An emissivity of 0.98 adds 8.9 %. Regenerative hydrogen for F6's excess needs 7–40 Mt.
    engineering/vertex/ section 9 reads `references/evidence/vertex_fiji.json` (written by `python3 src/wayfarer/vertex_fiji.py --evidence`,
    about 10 s).
- **Fiji material limits and magnetic architecture (Engine 1.6A, `vertex_fiji_a.py`, `[vertex_fiji_a]`).** Research only; outcome
  **BOUNDED**. Engine 1.6 and its evidence are kept as the record; the engine, its geometry and the four independent engines are unchanged.
  - *Solver:* an axisymmetric bound-current integral solver (uniform-M ring cells, surface currents as Gauss-Legendre loops, exact loop
    fields), validated against 14 closed-form cases (sphere, cylinder, thick ring, radial annulus, Biot-Savart loop, solenoid, Halbach and
    optimal shells, Lorentz vs Kelvin vs virtual-work force, Newton's third law, the interaction-energy identity); open-source FEM tools could
    not be installed. Two modes: SEEDED (M along the local H, the one Fiji property) and ORIENTED (a fixed easy axis).
  - *Materials:* FM-1 2.45 T (measured), FM-2 3.5 T (screening bound), FM-3 5 T (speculative, a full d shell per atom), FM-4 10 T (extreme);
    same canon temperature shape for each, none canon.
  - *Geometry decides:* an open shell 3.5–4.5 m from the burn (FG-2) gives 76× the liner's field; at 3.5 T it adds 44 % of the stop field
    (oriented), and 0.8 T of μ0Ms would already give 10 %. Seeded Fiji beside the axis lowers the burn field (−12 % for FG-2), because a dipole
    seen beyond 54.7° opposes it. Oriented cells see 0.5–7.5 T reverse fields; holding them at 1000 K needs coercivity no known magnet keeps
    (a second property, SPECULATIVE). Fiji replacing C1 and C2 (FG-3) needs 18.7 T. Nozzle rings (FG-4) do nothing at the burn.
  - *Heat:* every geometry in sight of the burn takes 1,700–7,400× the face flux a cooled face carries; tungsten in front still beats Fiji.
    Only FG-5 (shield shadow) survives, adding 2.6 % at 3.5 T. The radiator ratio stays 676–1,112× (1.5: 854×). REBCO neutron damage
    stays OPEN (limit in 2 s–19 min; about 10⁵ attenuation, 1.2–2.4 m and 0.5–1.4 kt of shield per closure coil).
  - *Canon:* B_eff = B_seed·A_B is kept as the single-core calibration; read as a field gain it needs 230–700 T in the best open geometry.
    Successor: B_total = B_coils + B_Fiji(M(T)). REC-1/REC-4 workbook rows prepared cell by cell, not applied.
    engineering/vertex/ section 10 reads `references/evidence/vertex_fiji_a.json` (`python3 src/wayfarer/vertex_fiji_a.py --evidence`, about 15 s).
- **Fusion radiation source and plasma-hardware interface (Engine 1.6B, `vertex_source.py`, `[vertex_source]`).** Research only; outcome
  **C** (SOURCE_AND_INTERFACE_BLOCKED). Engines 1.5, 1.6 and 1.6A and their evidence are kept as the record; the engine, its geometry and the
  four independent engines are unchanged.
  - *Ledger:* 1.5 F0 854× (recomputed exactly), 1.6 F6 43× and W liner 18×, 1.6A 769–1,112×, EXT-01 ≥132× answer different questions (source,
    geometry, thermal convention, capacity) and are not a sequence of improvements.
  - *Source:* a two-temperature, three-species balance with every channel separate; D-D and D-T reactivity beyond the fit limits from the
    Bosch-Hale cross sections (validated to ~1 % in range; D-D is about 2× the held value at 200 keV), D-3He held above 190 keV with a bracket,
    cyclotron emission, impurities, ion-ion exchange. Best defensible photon share 10.1 % (S1, nominal, with electron
    transport), optimistic 8.3 %; radiative-only states stay at about 48 %.
    1.6's 16.4 % floor counted four electrons per D-3He pair (quasineutrality gives three): with the same levers it is 12.6 %.
    Hot-ion, channeling and prompt-escape states need auxiliary heating that leaves no valid nominal state (Rider's limit).
  - *Non-equilibrium:* in the dense target electrons and ions equilibrate in about 1 % of the burn; Compton trapping (depth 18) is an
    unresolved two-sided bound (at most 3.3× lower).
  - *Interface:* canon gives the drive 75 % of the 14.4 GW radiator (2.7 GW per engine). Allowed charged leakage at the mission point:
    5e-05 (hot) to 2e-07 (20 K) of the stream, against 18.3 % computed by Engine 1.4. The coils
    alone take 43 % of the burn's sky.
  - *Budget:* at the mission point neutrons alone put ≥424× the drive share into the hardware; with neutrons, leakage and losses at zero,
    photons could be at most 6.6e-04 of fusion power (SR-1). No case closes; the feasibility map closes only with UNSUPPORTED values.
  - *Neutrons:* the nearest REBCO lasts about 1 s unshielded at mission power; a credible life needs ~10⁶ attenuation and ~45 kt
    of wrap shields against a 174 t departure margin (FAIL).
    engineering/vertex/ section 11 reads `references/evidence/vertex_source.json` (`python3 src/wayfarer/vertex_source.py --evidence`, about 1 s).
- **Dynamic lattice drive mechanism (Engine 1.7, `vertex_dynamic.py`, `[vertex_dynamic]`).** Research only; outcome **C**
  (DYNAMIC_HELPS_LOCALLY). Four moving-machinery candidates costed on the unchanged 1.6B mission budget; the engine, its geometry, the four
  independent engines and the 1.5-1.6B evidence are unchanged.
  - *Timescales:* the exhaust reaches L2 in about 400 ns and mission pulses repeat every 24 µs; a 1 km/s rim moves 0.4 mm in the transit and a
    segmented crown modulates the field at 0.4 % of the pulse rate, so motion only sets geometry between burns. Rotating-field current drive
    would need ~1e5 times faster rotation. Static superconducting flux compression is already the lossless dynamic coupling.
  - *Candidates:* C1 Rotary Field Crown REJECTED (an axisymmetric crown makes the same field turning; a loaded CFRP band is limited to
    150 m/s; gyroscopic and burst loads); C2 Pulsed Lattice Dynamo: flywheel storage for sustained or kHz power rejected
    (one second of mission power needs 327 kt), switched pulse coils rejected (need 99.995 % recovery),
    Fiji thermomagnetic cycle rejected (≤1.8 %, below radiator temperature); kept: an ignition bootstrap flywheel and
    leadless persistent coils (HTS dynamo or retractable leads); C3 deployable petals KEPT (k 1.40: coil sky ×0.79, coil fluence
    ×0.51, field energy unchanged, inter-engine pull ×2.7, +193 t per engine); C4 armour treads (added)
    KEPT (peak flux ÷π, VTX-S3 29× → 9.3×, +151 t per engine).
  - *Budget:* the recommended hybrid (C3 + C4 + leadless coils, electronic trim) moves the best ratio from 6,720× to
    6,619× (charged leakage dominates). Audit finding: the driver's recirculating power is outside the 1.6B ledger; at
    gain 100 and a 50 % driver it alone is 1,084× the drive share. Closing would need near-perfect capture (SP-17A), a
    180× quieter source (SP-17B) and a target gain near 108,401 (SP-17D), proposed for the
    author's decision and not applied; SP-17C (Fiji coercivity) helps magnetics only.
  - *Mass:* every kept part adds mass; the 1.2 engine and frame estimate (6.3 kt) is outside the 1.1 kt ship mass budget.
  - *Sequence and integration:* nine states (dormant to failure) with bloom, tread, dynamo, field, Fiji temperature and burn values; ten
    failure modes; a Phase E plan (WORK_VTX17 assemblies, axes, drivers, render cost). Phase F needs a separate go.
    engineering/vertex/ section 12 reads `references/evidence/vertex_dynamic.json` (`python3 src/wayfarer/vertex_dynamic.py --evidence`, about 1 s).
- **Adaptive engine architecture (Engine 1.8, `vertex_adaptive.py`, `[vertex_adaptive]`).** Research and 3D integration design only;
  nothing in the generators reads it. Recommended concept **A+** (Adaptive Vertex: A with B's visible startup machinery).
  - *Audit:* the engine is 264 parts in 22 objects (24,950 triangles), placed four times as linked collection instances, so per-engine motion
    needs per-engine objects in the cluster (the effect-object pattern); 8 merged families hold parts that would move and must be split.
    Each nozzle loop is one continuous winding inside eight cryostat segments; the cage longerons are conical, so no ring can slide on them as built.
  - *L4 carriage:* the aft longeron segments become cylindrical rails at the L4 hoop radius (11.13 m; envelope unchanged) and the L3 hoop
    grows to it; L4 parks 4.8 m forward when cold (engine 27.1 m instead of 31.9 m, L4 cantilever arm ×0.77). Moving L4 aft of its canon
    station only costs current (+2 m: ×1.34, stored energy ×1.78), so the carriage has two stations. L1-L3 get actuated seats.
  - *Alignment:* a 10 mm sideways offset of C2 tilts the burn field by 0.50 mrad (2.7 kN on 5.44 MN); 0.5 mm: 0.025 mrad. L2 sits in the
    burn plane and has no first-order error. The plume's response to field tilt is OPEN.
  - *Petals:* a petal that moves a winding cuts it (a closed REBCO ring can change radius by centimetres); every turn needs a demountable
    joint at each boundary. Inner-loop petals inside today's envelope (coil sky ×0.86) need 1,923 joints: at 10 nΩ 26 MW at the radiators
    and a 61 h decay; persistent mode through a 10-day burn needs < 2.6e-11 Ω per joint (SP-18A, proposed, not applied). 1.7 C3 did
    not count the joints. Fiji (1.6A) adds 0.3 % of the stop field in the shield shadow for ~700 t; its display stays a thermal-state indicator.
  - *Concepts:* A Minimal (L4 carriage, seat actuators, 6 HTS dynamos and switches, shared flywheel, trim coils; +48 t per engine, fits the
    174 t margin only without the flywheel), B Bloom compact (A + inner-loop petals with joints + treads; +259 t), C Integrated (all-loop
    petals, Fiji carriers, treads; +514 t; SP-18A and SP-17C), A+ (A + service petals that open the L1/L2 shells only cold).
  - *Sequence:* nine states (dormant, mechanical preparation, digital alignment, field formation, plasma calibration, first ignition, Vertex
    lock, sustained/modulation, shutdown or failure) mapped onto the five existing STATES, eight subsystem-specific faults, nine proposed
    controller properties beside the existing ones; view modes for field lines (traced from the coil currents), plasma flow, energy, thermal,
    control and synchronization. Browser: rigid transforms and a per-state pose table, estimates only until Phase F measures them.
    engineering/vertex/ section 13 reads `references/evidence/vertex_adaptive.json` (`python3 src/wayfarer/vertex_adaptive.py --evidence`, about 1 s).

## Fuel & Propellant System (FPS V0, V1, V1.1)

`[fuel_system]` (PROTOTYPE, `src/wayfarer/fuel_system.py`, generator `components/fuel_feed.py`, built into `WF_STORAGE` when the
Vertex cluster is the shown drive; the Fiji representation keeps `drive.cryo_feed`). Technical record, trade study and the model
inventory: `docs/FUEL_SYSTEM.md`. It joins the existing farm and the four feed run tanks to the four Vertex engines:

- **Fusion fuel.** `Feed_Run_Tank_01` (D2) and `_02` (He-3) each feed an outlet valve, a metering and conditioning unit
  (`FPS_Fuel_Meter_*`) and a fail-closed isolation valve ahead of the shadow shield, cross it in the canon stepped sleeves and end on
  the forward face of the cluster's power and conditioning bay (`IF_FPS_FUEL_BAY_D2/HE3`, OPEN: target fabrication is the engine
  workstream's). D and He-3 are metered separately and meet only in the target; the blend is a setpoint (`he3_per_d_molar`: 1.0 canon,
  0.0 for the brief's D-D V0, which the trade study flags: catalysed D-D puts about 38 % of the fusion power into neutrons).
- **Reaction mass.** `_03`/`_04` (H2) feed a boost pump and a conditioning skid (vaporiser, mass-flow controller: the throttle), an
  isolation valve and their sleeves, run aft in the r 5.4 m corridor, step inside the thrust ring to r 3.4 m and meet the
  `FPS_H2_Header` ring at X −137.75; four branches run in each engine's azimuth plane, forward of the hub and spokes, to an H2 inlet
  2.0 m forward of the engine collar (`IF_FPS_H2_ENGINE_01..04`, OPEN). Hydrogen never enters the fuel path.
- **Safety and service.** Sensor sleeves on every line, supports to the primary frames, a relief valve and non-propulsive tee vent per
  run tank (`IF_FPS_VENT_0n`), helium purge bottles for the hydrogen lines, and a refuelling receptacle on the farm deck with one fill
  line per species to its ring main (`IF_FPS_REFUEL`).
- **Numbers** (from the B01 operating point): peak D 0.296, He-3 0.444, H2 0.385 kg/s (21.8 MN, 19,201 km/s); per-engine bores
  16/35/29 mm at 2 m/s; H2 conditioning 1.7 MW; at the fixed jet power, H2 off gives 17.7 MN at 23,600 km/s and 2× H2 25.2 MN at
  16,600 km/s. The cluster's present target rate carries about 38 g/s of fuel per engine against the 185 g/s the operating point needs:
  reported to the engine workstream, not changed here.
- **Fit.** `fuel_system.check` (pure) and the BVH screen `lab/studies/fuel-propellant/probe.py` on the saved vehicle: no unexpected contact.
  Every dimension is PROTOTYPE; the inspection checks the built lines and interfaces against the pure module.
- **Explore Ship.** The Fuel drawer (`web/viewer/fuel.js`, `build.fuel_file` from `fuel_system.web`) isolates the feed train in its
  species colours, animates flow dots along every pipe and shows the eight operating states (standby, prep, ignition, propellant feed,
  active, throttle, shutdown, refuel) with the flows, thrust and exhaust velocity the shared numbers give: a CONCEPTUAL display.
- **V1 (owner brief 2026-11-19; D–³He baseline, H2 reaction mass; `[fuel_system.v1]`).** The chain is closed from the farm to every burn
  face: an H2 crossover joins the inner H2 ring main to the outer one; jacketed feedthroughs carry the six transfer trunks through the aft
  hull skin; the trunks end at a tee on each run tank's axis with a fill nozzle into its cap, an inlet valve and a check valve per trunk.
  On every engine (CANDIDATES for the engine workstream, built from its placement and stations): a target feed from the service panel's
  `TARGET_FEED` slot to the target magazine, and a hydrogen injection train (control valve, manifold ring forward of the thrust collar,
  eight fast-valved injector ports through the collar and dog-legged through the shadow shield to the burn face). Target fabrication in
  the cluster bay stays conceptual (no geometry). Pipe classes with bore and wall, flanges and instrument sleeves; the energy ledger
  (the engine burn model's NOMINAL charged share, 73.5 %, falls short of the 80 % jet share) and the fuel-rate finding (the engines' own
  pulse point is 1/7.3 of the ship operating point) are in docs/FUEL_SYSTEM.md section 9. The Fuel drawer adds the whole-chain, fuel,
  propellant and combined views (the last also sets the drive state), a component list and markers where flows end unresolved.
- **V1.1 (owner brief 2026-11-19 09:23Z; `[fuel_system.v11]`).** One service pitch, 0.36 m (`vertex_engine.geometry.service_slot_pitch_m`
  and `vertex_engine.service_panel`), for the engine panel, its interfaces, the cluster's six lines and the target feed. The panel sits
  forward of the cradle on the collar's forward face (X −9.2 to −8.3, r 5.55–5.80). Symmetric flank thrust ties `CL_Nj_Flank_Tie_A/B`
  (cradle flanks to the thrust ring) replace the ring tie that ran through the engine. Engine removal aft through the cradle: trunnion
  lugs 0.30 m, every forward part inside r 5.92, cradle R 6.8 (bore 6.12), least clearance 0.20 m (`vertex_cluster.removal_sweep`). The
  cluster bay is an annulus round an FPS target-fabrication core (receivers, blend unit, fill and layering, inspection, buffer magazine,
  transfer to the target trunk; process SPECULATIVE); trunk spider rings; shielding galleries round the injector ports; cryogenic clamps
  and thermal intercepts; PMDs (vanes and outlet sponges) in all 17 tanks; pump, regulator and conditioning detail. Fuel rate and power
  are one gap, ×7.31 in fusion power (`fuel_system.rate_reconciliation`; the V1 ×4.9 set reacted fuel against exhaust mass); the NOMINAL
  73.5 % charged share is the current result and the 80 % jet share is not claimed. Explore Ship adds Target fabrication and Propulsion
  assembly views. docs/FUEL_SYSTEM.md section 10. Release readiness (section 11): the cold-strap collars on each engine's target feed and
  H2 line sit on the lines' radial-in legs, inside the removal passage; removal withdraws the trunnion pins 0.42 m and takes out a spool
  of 0.30 m (cluster lines) or 0.38 m (H2 branch) at each panel and inlet connection before the engine moves aft on a guidance fixture.
  The drawn cluster (6.4 kt, frame 1,436 t) stays outside the ship's mass budget, whose drive is the 250 t allowance.

## Limits

- The owner ring comparisons 08!C37 and C41:C45 (1.581 g at ~71.5° from radial if a ring kept
  spinning under 1.5 g; 88 N·m at 0.1°/s; 100.8 MN·m·s single ring; 1925 rpm / 1008 m/s / 10.2 GJ
  for a 20 t, 5 m flywheel, recalculated for 330 t) are DIAGNOSTIC comparisons that motivate stop-and-lock and
  counter-rotation. They are not limits, and the atmosphere does not size any airlock, refuge or sector.
- The radiators' 14,935 m² as-built net area stays whatever view factor is assumed; at
  factors 0.6/0.75/0.9 the effective area would be 17,921/22,402/26,882 m². The
  sampled sky-escape fraction (0.9028) is a geometric screen, not a validated
  thermal factor.
- The radiator health display changes colour and visibility only. The available-cell
  fraction is DIAGNOSTIC display, never multiplied into the 14,935 m² net area or
  the root-calibration margin; the 480-cell count, the fault order and the preset
  thermal states are PROTOTYPE, and the glow colours are not temperatures, emissivity or flux.
- The root-calibration margin is −1.60 GW (`thermal_budget.py`, DIAGNOSTIC, 40!B73):
  ideal rejection at the as-built 26,882 m², ε 0.90 and 1800 K (14.40 GW) minus the 16 GW calibration
  heat, before EYE, Crown, machinery and other ship loads. The deliberately reduced radiator
  is short at that load (the First Ignition overrun, OD-028); neither number is an operating
  load, and the 1e-4 heat fraction behind the 16 GW is itself DIAGNOSTIC (P1).
- The nozzle relies on magnetic plasma standoff first (Q40, 15!A103). `PFC_NOZZLE_STRIKE_02/03` are local, replaceable
  strike modules (8 per coil station) only at the two throat-side coils, a PROTOTYPE choice of contact zone (OPEN); they
  keep the 0.02 m envelope the coil-to-plasma gap allows, and their liner performance, active cooling, heat flux and life
  are unknown. Thickening them or the coils waits for a field/plasma/thermal study of the 0.09 m clearance and the Q26 offsets. The warm
  yoke sections, the cold-mass supports inside them, the terminated hub's local
  shielding, and the bulkhead's sizing and load shares are PROTOTYPE or OPEN (15!G67,
  G70, 07!H16). The stepped cryo sleeves and the optical bores block direct sight
  lines only: scattered dose and heat into the tanks and optics, and the sleeve and
  bore materials, are OPEN (OD-025, OD-026). So are the nuclear and radiant heating
  and the boil-off of the hydrogen lines along their hot-side corridor beside the
  core. The hydrogen injector ports, their count and the mixing are OPEN; only the
  injection ring's station is drawn. The corridor routing and the head positions are
  PROTOTYPE (15!G73, G83).
- With one axial fixed point per blade, the whole 1.5 g axial blade load passes
  through the aft root boom and its lugs; its share and sizing are OPEN (07!A29, A34).
  The feed and return now leave the hull aft of the mount block and clear the post, truss
  and block by at least 0.24 m with their chases (sampled screen). If the ~1.5 m aggregate
  free growth (Q12) accumulated from the aft-root datum rather than closing up at the joints,
  the leading edge would move about 0.80 m forward, into the bulkhead 0.5 m ahead of it, and the
  trailing edge about 0.70 m aft against 1.0 m to the thrust ring; actual growth, CTE and
  the temperature map are OPEN (OD-007), and where the datum belongs is the owner question
  2026-10-09T15:05.
- The blades lie wholly ahead of the nozzle exit plane (aft edge 11.5 m ahead), so no
  hypothetical 5–20° cone reaches them. The actual propulsion plume and strong-field
  exclusion boundary is OPEN, and the roots and coolant feed may still cross it.
- Casualty movement and the integrated access architecture (HUM-002, ACCESS-005, OD-032/OD-040): full-length supported transport
  and care from every occupied sector in 0 g, spin, stopped and locked 1.5 g are REQUIRED; no hatch, port, guard, pin or pressure
  boundary changes yet. `studies/access_integrated.py` composes the worst-case segment studies (ring B `ringb_unified.py`, SP-11/12
  `eva_sp11*.py` and `eva3_exits.py`, SP-13/L1-A `eva3_sp13_l1a.py`, hatch step `char_step2.py`, in-sector care
  `ringb_insector_care.py`, L1-A stile `l1a_stile.py`) into route chains, sector coverage and closure families
  (references/ACCESS_INTEGRATED_2026-10-11.md). The chains follow the owner's 2026-10-13 answers (S&E 15!A169:A180): ring A at its
  worst-case re-run, SP-12 N2 fwd45 with its complete route and single faults, the SP-13 hinged dogged leaf with the shared-extension
  failure tree, the L1-A port at 205–215° with the stile candidates, the thrust step as B3H2, care at the in-sector points with the 1.5 g
  aids as options. No chain passes in any state: ring A fails (−0.171 to −0.455 m), in-sector care covers 0 of 24 sector states (the
  six Garden-couch passes needed Garden_Rack_1 removed, which 15!A174 keeps; best 1.5 g aid −0.066 m), SP-12 is MARGINAL behind the failing
  SP-11 limp casualty and fails single faults, an SP-12 fault blocks SP-13's trunk exit (−0.373 m); the D03 gallery study
  (`studies/d03_sp13_gallery.py`, [D03_SP13_GALLERY](../references/D03_SP13_GALLERY_2026-10-16.md)) gives SP-13 a second, separately
  pressurized exit to the refuge outside the trunk (az 125°, r 3.8 m, D 1.20 m: suited crew, litter and kit PASS, suited casualty
  MARGINAL +0.021 m; nothing built, owner approval of the pressure architecture pending), L1-A clears +0.064 m with the CB2J6 stile but stays OPEN on loads, B3H2 is MARGINAL (+0.049 m);
  31 of 32 closures lack a qualified two-way load path.
  Owner 2026-10-17 (15!A197:A199, 98!A109:A110): under locked 1.5 g a nonambulant casualty is restrained and stabilized at the rated burn
  couch and moved only after a safe thrust reduction (a disposition in the composer's `operating_rule_1_5g`, never a PASS; hold time and
  trigger HOLD); ring A stays a FAIL comparator and its port and spin-port turn are a reversible L2 whitebox
  (`studies/ringa_port_whitebox.py`, [RINGA_PORT_WHITEBOX](../references/RINGA_PORT_WHITEBOX_2026-10-17.md): deeper chamber variants
  under the same worst-case sweep: a 0.20 / 0.40 m deeper chamber lifts the unsuited annulus legs to MARGINAL +0.012 / +0.033 m; with the 0.40 m chamber, the trunk ladder and arrest rail joggled 30° or cut above the port window (PROTOTYPE, in-memory) lift the unsuited trunk legs A1 / A2 / A3 to −0.033…−0.050 m, still FAIL, limited by the cut rail end, trunk handrail 2 and the port rim; a couch-side transfer space (litter alongside the couch, Lab_Bench relocated) removes the Medical_Couch limit; the suited casualty fails every leg (−0.113 to −0.344 m; best −0.114…−0.169 m); with the cut 1.00 m above the port, trunk handrail 2 cut and
  the tube floor-ladder-2 arrest rails folded, A1 unsuited reaches MARGINAL +0.012 m and the 1.60 m port rim alone limits the spin-port turn
  (−0.013 m unsuited, −0.165…−0.169 m suited); rail, stile, bracket and couch ratings stay OPEN; a port wider than the 1.6 m trunk is not buildable without a trunk-side flare); B3H2 links stay ≤ 0.206 m;
  the SP-13 side gallery is the preferred L2 topology study (no cutout, no pressure facility); pass 6 (2026-10-31) chose its refuge end:
  an isolation antechamber with two opposite-seating pressure plugs (refuge sealed and shielded in 6 of 6 single faults), not yet built.
  Pass 7 (2026-10-31, D04, study, nothing built) chose the SP-11/SP-12 rescue path: SP-11 aperture 1.35 m (2.4 m chamber), a 0.15 m
  turning well in the SP-12 floor layer, the forward plug rail only along the park run and a relay handover at the floor slot; the
  suited-casualty turn clears +0.090 m (1.20 m: −0.013 m), the litter and the rescuers at the slot pass, the rescuers in the turn stay
  MARGINAL (+0.003 m); the larger Airlock_EVA fitting (2.5 m) waits for owner approval
  (references/evidence/d04_forward_access_2026-10-31.json).
  The M3 trade (`studies/ringb_rescue_trade.py`, references/RINGB_RESCUE_TRADE_2026-10-12.md, a study, nothing released) finds:
  - ring B's 0.9 m port is set by hub 1's forward cartridge withdrawal path, and a 1.6 m port needs 0.70 m of it;
  - a ring stop means both rings, since one ring stopped leaves 1000 times the allowed residual momentum;
  - the "24/24 sector-states with a Garden fold-down couch" was a zone screen only; the worst-case care study gives 0 of 24 with the rack kept.

  It recommends distributed care plus refuge in place. That waits on the owner's answer to where the ring water sits: 25.1 g/cm² on
  the sector shells, or 3.3 g/cm² round the frame.
- The primary entry is PROTOTYPE human-scale geometry, not a pressure design. Leaf
  latches, seals, the equalization and leak-check procedure, the chamber's
  pressurization and atmosphere, and the hinge hardware are OPEN (14!G32). The
  mannequin, eye height 1.65 m, suited envelope 0.70 m and reach 0.65 m are review
  selections, not anthropometric canon. The secondary port `Dock_Service` is still a
  solid proxy.
- The docking corridor (3.0 m radius) is a PROTOTYPE keep-out; the 3 m corridor is a WORKING value, not a docking-loads analysis, and the capture-ring diameter and mechanism are OPEN.
- The body is 355.99 m × 13 m; the radiators (r 37 m), rings (r 30 m) and forward
  shield (r 45 m) are wider. The overall lengths are in the Overview.
- The shield's conical skin, truss, keels, ties, posts, disruptor layer, wells, load path and Lance are PROTOTYPE display geometry: the shield stack, mass and strength are OPEN (OD-014), and the spine column, struts, keels and ties carry no sized load. The disruptor layer's count, thickness, spacing and material are OPEN (Eye 40!E33), and its translucency is a display choice (checks treat it as opaque). The diversion-field zone is a display, not a field solution, and the damage cells show a state, not a repair rate.
- The engaged Crown hardware stays within r 43.353 m (inside the 45 m limit); its stroke, shutters and ports are PROTOTYPE and the Crown's range, power closure and effector performance are OPEN.
- **Bypass collar (Q45).** Its radii, depth, lacing and member sizes are PROTOTYPE and carry no sized load; the load split between collar and spine, the stiffness and the FEA are OPEN. The blade's datum stays at its aft root (AFT-009), so the gap to the bulkhead holds only if the joints absorb the growth locally; the datum's place is the owner question 2026-10-09T15:05.
- The ring cross-section, spokes, frame, lock sizing and flexible modes are OPEN
  (08!A53, OD-016): the frame, sector arc, spoke rails and hatch position are
  PROTOTYPE display geometry, and the 2.427 MN per-ring axial load is not carried by
  any sized member.
- **Owner targets.** Every Q1–Q33 target the geometry is checked against is met (`owner_targets.pending` is empty); the rim axial
  deflection target (≤ 0.05 m) is an FEA target and is not checked.
- The 1.5 m ring/spar clearance is nominal (cold); the blade's thermal growth is unknown. The capture ring keeps
  only ~8 mm to the 7 m body maximum, a proxy fit, not a soft-capture mechanism. The refuge's inner-bore streaming
  and full areal-density map are not checked, so its shell is no radiation certification.
- HUM-001 zone 2 opens a 1.7 m hole in the 1.9 m spine core at X 98.41 m for the
  primary branch, so most of the spine section is cut there. That station is on the
  Bow Shield's hub load path, which the spine shares with the Q45 bypass collar. The framed spine opening or node frame that
  must carry the load around it is not sized (OPEN), and neither is the 0.10 m
  residual spine shell around the trunk.
- HUM-001 zone 3 opens ring A's 1.7 m spine port at X 61.61 m, beside hub 1, across
  127° (35 %) of the spine core; that framed opening is not sized either. Its rim is a
  saddle on the 1.9 m core, so no hinged leaf fits; since Q46 a PROTOTYPE gate slides in a
  pocket of the 0.10 m spine shell, which slots the shell for 1.80 m forward of the port
  (3.5 m of slotted shell at ring A, 2.1 m at ring B; pocket framing, seal and drive
  OPEN). Ring B's 0.90 m spine port opens 64° (18 %) of the core at X 67.96 m, between
  the hubs; its framed opening is open in the same way. Ring B's port is the route's narrowest point
  (0.10 m around the suited envelope), and its guard ring sits exactly on the 0.15 m
  clearance to hub 1's withdrawal paths, so any growth of those paths or of the guards
  shrinks the port. The vestibule and spoke mannequins and cameras assume the rotors at
  their index angle. The despun transfer (Q46) is built as geometry and display controls
  only: the drum's sync cycle, despin drive, bearings, seals, latch collar and every
  closure's drive and seal are OPEN, and the route sweep proves the open, indexed pose
  (with the rings spinning the drum carries the crew between the same two poses; no
  sweep of the motion).
- Thrust review (aft down, rings locked): the trunk ladder and its rail make the shaft
  climbable from the floor to the primary branch. An unarrested fall from the refuge
  port's sill (13.45 m) reaches the floor at 19.9 m/s at the 1.5 g First Ignition peak
  (a 20 m fall at 1 g) and 5.1 m/s at the 0.1 g LOW_THRUST limit. The arrester must lock on
  speed across 0.04–1.5 g; its arrest distance and loads are OPEN, like the tubes'.
  Q47 (2026-10-07, `[habitat.thrust_movement]`, MEC-020) requires every essential route
  passable aft-down to 1.5 g, with the same hardware safe in spin and weightless; the
  footing below is built, every size PROTOTYPE (rung spacing, arrest threshold, distance
  and load, stretcher movement and certification OPEN):
  - Each crew-tube leg that rises with aft down carries a floor ladder
    (`Crew_Tube_j_k_Floor_Ladder_i_*`, `human_entry.floor_ladders`) on the line its floor
    takes, 90° round the tube from the side-wall ladder: the tube ladders' width and
    standoff, a rung every 0.30 m of rise from the leg's floor, its stiles the handholds.
    The 53° leg (52° on ring B) gets 5 rungs (4 on ring B) and the 20° ramp leg 3; the
    top rung of the steep leg is 0.11 m (0.07 m) below the run's floor. The run is
    level with aft down: 1.6 m high, walked stooped on its aft wall, the side-wall
    ladder's rungs standing upright beside it and the fall-arrest rail running 0.80 m
    above its floor as a handrail. A climber on the steep leg reaches the floor
    ladder's stiles (0.62 m). Each floor ladder carries its own fall-arrest rail on its
    centre line, resting on its rungs and bracketed to the wall at both ends, so the
    climber clips beside the body with a 0.21 m link. Nothing is fitted for resting on the
    run: the walker sits on its floor (0.66 m above a seated 1.8 m figure's head) and
    rises by the handrail.
  - Below each sector hatch (in a side wall with aft down, its sill 0.90 m above the aft
    skin) a step ladder on the overhead (`Sector_Thrust_Step_*`, `human_entry.thrust_step`),
    0.20 m off the hatch axis toward the landing ladder, rungs 0.25 m and 0.55 m above
    the aft wall, stopping below the leaf's guide rails; from it the landing ladder's
    stiles, which cross the opening at chest height, are the handholds (0.41 m and
    0.48 m reach). The last step to the sill is 0.35 m. In HABITATION the upper
    stowage forward of the hatch leaves 1.73 m above the top rung, so crew lean into the
    hatch from it; the other functions leave 2.83 m.
  - In each drum chamber a crawl rail (`Crew_Vestibule_j_Crawl_Rail_*`) runs round the
    outer wall 0.10 m above the aft end wall, between the openings and below the axial
    handrails, 10.4 m of rail with 0.40 m bare beside each opening. Ring B's chamber
    stays 1.10 m long (the height with aft down, a crawl; it cannot grow without moving
    hub 1's withdrawal paths, 15!H86); ring A's is 1.80 m, a stoop.
  A ring-A crew member reaching the refuge drops 2.45 m from the deck's level to the spine
  port and climbs 13.30 m (45 rungs) up the trunk; from ring B it is 2.10 m and 6.60 m
  (22 rungs). `Human_Elbow_Climber_*` stands on ring A's sector-1 steep floor ladder and
  `Human_Thrust_Step_*` on the step below that sector's hatch, with `CAM_HUM_THRUST_ELBOW`
  and `CAM_HUM_THRUST_STEP`. The route sweep is unchanged. The service dock and the
  airlock lie above the trunk ladder's top.
- HUM-001 zone 4 moved every sector's overhead hatch to the sector centre, 1.15 m
  beside the crew spoke, and zone 5 cleared a landing well under it by moving the
  side −1 blocks. Counts and functions are kept (12 bunks, 12 couches, Garden racks at
  their volume), but some blocks shrank: crew stowage 5.53 → 3.05 m³ with the new
  shelf, the lab rack 3.76 → 1.77 m³, medical 4.57 → 3.27 m³ and the common table
  2.11 → 0.67 m³. Ring B's sectors carry the same landing under their hollow tubes. Ring B's 0.90 m tube
  necks, like its spine port, leave 0.10 m around the suited envelope, and their flat
  bulkheads under cabin pressure are not sized (OPEN).
  The mitered elbows are a display choice. The framed openings in the inner hoop
  (1.7 m of its 4 m width beside each crew spoke), the tube-to-skin joint, the elbow
  shells and the bracket loads are not designed (OPEN). The sector leaf's seal, drive,
  latching and equalization are OPEN, and the vestibule hatch frames (1.6 m on ring A,
  0.90 m on ring B) carry no leaf.
- Each tube run lies 1.15 m off its sector's radial, so spin gravity leans a climber
  0.027 g toward the ladder on both rings. The Coriolis push of moving along the run
  (0.085 g per m/s) pulls a climber off the rungs climbing out of ring A and descending
  into ring B. The two cancel at 0.32 m/s, about one rung a second. At 0.5 m/s the net
  is 0.016 g off the rungs: the ladder feels 9° overhung at the top of the run (0.10 g)
  and 2° at the tip. Ring B keeps the shared ladder side. Mirroring ring B (tubes on the
  other side of the spokes, mirrored sectors) would only move its exposure from the
  descent to the climb, and is worth it only if crew climb the tubes while the rings
  spin (Q46). An unobstructed fall from the top of the run would reach the deck radius at
  up to 11.5 m/s, like a 6.7 m fall at 1 g, so each tube ladder carries a fall-arrest
  rail. The arrester's locking (spin gravity varies 0.04–0.45 g along the rail, so it must
  lock on speed, not weight), its arrest distance and loads, and the rail's bends through
  the mitered elbows are OPEN. The 9-rung sector ladder below the hatch has no rail.
- The refuge leg makes the storm refuge reachable at human scale from every sector with
  the rings stopped: 38–47 m and 74 rungs from each aisle, 1.3–1.6 min at the 0.5 m/s
  review pace (not a procedure). The owner's I4 (15!I20) requires it reachable with the
  rings rotating too: since Q46 crew cross from a spinning ring in the despun transfer
  drum (Hull and service fittings, "Despun transfer"), which carries them from the
  tube to the spine port, so nobody grabs a wall passing at 0.61 m/s; a controlled ring
  stop is the backup, whose spin-down duration is OPEN. The refuge port has no
  closure and the refuge has one egress: the hatch, its side and a second egress are OPEN
  (OD-011; the Q46 answer leaves them OPEN; a built proposal stands behind switches that are off: "Second exit of the refuge"). Its 64° opening in the spine core at X 74.56 m, between the hubs and
  the primary branch, is a third framed spine opening that is not sized. The
  inner wall is an unsized pressure wall on the unshielded inner face. The twelve occupant
  stations are a PROTOTYPE layout, not restraints: sleep and thrust restraints (under
  thrust the occupants would stand on the aft wall), air, water, food, hygiene,
  communications and the endurance for 12 are OPEN (OD-011).
- The sector skin is a 0.05 m PROTOTYPE thickness inside the envelope; the gross
  volume is read as the envelope's (molded to the skin's outer face, 434.3 m³). Read as
  the volume inside the skin, the six sectors hold 403.1 m³, still inside the BASELINE
  400–460 m³, but near its floor.
- Preview success and geometry checks do not certify structural strength, thermal
  performance or radiation protection.

## Evidence

Each area's sources, checks and open questions are in its review:
[P1 engineering](../references/P1_ENGINEERING_REVIEW.md),
[P1B owner answers](../references/P1B_REVIEW.md),
[P1A schema, rig and hull](../references/P1_REVIEW.md),
[radiator hinges](../references/P1C_REVIEW.md),
[interiors](../references/P1D_REVIEW.md),
[simulation proxies](../references/P1E_REVIEW.md),
[drive manifold](../references/P1F_OPTICAL_MANIFOLD_REVIEW.md),
[power storage](../references/P1_007_POWER_STORAGE_REVIEW.md),
[rotor interface](../references/P1_008_ROTOR_INTERFACE_REVIEW.md),
[crew transfer](../references/P1_001_CREW_TRANSFER_REVIEW.md),
[HUM-001 eye-level review](../references/HUM001_EYE_REVIEW.md) and [its ring-B part](../references/HUM001_EYE_REVIEW_RING_B.md),
[shots](../references/FUT002_SHOTS_REVIEW.md),
[radiator measurements (V3)](../references/V3_REVIEW.md) and
[radiator trade](../references/MODEL_ADJUSTMENT_PLAN.md).
