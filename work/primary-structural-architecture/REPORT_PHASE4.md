# PSA Phase IV report: robust structural and interface engineering (working draft)

This is a study, not canon, and not approved. Branch `claude/cloud/primary-structural-architecture`.

- **Reference:** WSI-1.0 through the psa-input/1 snapshot at 90b3dfd (frame wsi-research, production spec pinned at 6b863dd), with
  deck_shift 0.65 m and MRU lanes on. The structure is `WSI10K_it0`.
- **Code:** `phase4/`. **Results:** `results/p4_*`. Every result carries the WSI sha, config id, frame, snapshot commit, PSA code sha and
  build options.
- No production geometry, canon, Drive or deploy changes.

**Numerical closure vs robust closure.** Numerical closure means the criteria pass at nominal properties on one configuration.
Robust closure means they still pass under the variability listed in IV.3 and the damage in IV.5. The WSI-1.0 reference is
numerically closed. **It is not robustly closed (IV.3).**

## Phase III closeout (owner §2–3)

| Item | Result |
| --- | --- |
| MRU lane caps | PSA Build3 option `mru_lanes`. A capped group keeps its area at a smaller radius with a thicker wall. The clearance is reported in every package (0.05 m on WSI-1.0). |
| Brow displacement | The "412 mm" was the farm forward guide plane dishing 0.20 m, which fell into the Brow X band. The Brow moves about 160 mm aft relative to the thrust plane, from push-path shortening (cage 86 mm, rotor bay and deck 90 mm). The mount adds 2.5 mm and the tilt is 0.04°. WSI agreed the function limits and a 0.60 m guide slide stroke (`BROW_DISPLACEMENT_P3.md`). |
| Provenance | `phase3/case3.py` rebuilds any case from its closure file plus the stamped WSI snapshot and build options. psa-input/1 requires `frame` and `production_spec_sha`. |
| Clean-tree reproduction | At 0d61954 the lead is identical. WSI-1.0 is within 0.001 in λ; the difference is the lane caps, which PSA now applies. Earlier dirty-tree packages are kept in `results/p3_handoff/history/`. |
| Register and superseded results | See `REPORT_PHASE3.md` §10 and `results/RESULT_STATUS.md`. The ring-node thrust results are retired as stability evidence (P3-D2). |

## IV.1 Material optimisation: MAT2 on the current WSI snapshot

Script `phase4/mat_wsi4.py` (+ `robust_close4.py`). Snapshot 90b3dfd, deck_shift 0.65 m, MRU lanes. Packages are in
`results/p3_handoff/P4_*@9c94eaf.json` and closures in `results/p3_closure/P4_*`.

| Design on WSI-1.0 | Structure t (members + generic joints) | λ min | f1 at departure (Hz) | CFRP-HM t | Status |
| --- | --- | --- | --- | --- | --- |
| Phase III lead (WSI-0.1 placement, for reference) | 1,281.1 | 1.99 | 0.100 | 130 (rails) | historical; violates the MRU lanes |
| **WSI-1.0 reference** (CFRP rails, Al-Li frames/deck/collar, Ti) | **1,337.6** | 2.07 | 0.098 | 130 | numerical closure |
| MAT2 (CFRP rails, deck, collar, keel; Al 6061/5083 frames; Ti) | **1,144.7** | 1.95 | 0.134 | ≈ 500 | closed, strength passes |
| MAT2-AL (as WSI-1.0 with CFRP deck, collar, keel) | 1,138.1 | 2.06 | 0.129 | ≈ 470 | closed after two end-fitting rounds |
| WSI-1.0 re-closed to the robust target (λ ≥ 2.2, f1 ≥ 0.105) | 1,412.1 (+74) | 2.20 | 0.105 | 142 | robust target |
| **MAT2 re-closed to the robust target** | **1,187.7** (+43) | 2.20 | 0.134 | ≈ 500 | robust target |
| MAT2-AL re-closed to the robust target | 1,158.2 (+20) | 2.20 | 0.129 | ≈ 470 | robust target |

**Reading:**
- MAT2's benefit **holds on the current snapshot**: −193 t nominal and −224 t at the robust target, against WSI-1.0. f1 is 37 % higher.
  - That is close to the Phase III WSI-0.1 claim (1,113.5 t).
  - Most of the saving is in the deck (399 → 248 t) and the collar (130 → 97 t).
- MAT2 removes the CFRP-rail / Al-deck CTE mismatch (SC-08). It needs about 500 t of CFRP-HM (≈ 300 t of HM fibre, Earth-imported).
- **Coupled departure mass (first order, for WSI to converge):**
  - The snapshot's dry-to-departure ratio is 13,886 / 5,159 = 2.69 at fixed Δv.
  - That gives −520 t departure for nominal MAT2 and −600 t at the robust target. The joint correction (IV.2, +110–147 t on every
    design) applies equally.
- **Method caveats:**
  - The MAT2 designs are warm-started from the WSI-1.0 closed radii with the materials swapped. Strength and stability are re-checked
    and the end fitting closed, but the CFRP members are not re-optimised downward, so the saving is a lower bound.
  - A cold start (strength sizing from scratch) stalled at λ 0.37 after 4 stiffening passes. The farm tie ring governs. Cold
    sizing needs a stiffness-aware start rather than more passes.
- Thermal: CTE of CFRP-HM is about −0.5e-6/K against 22e-6/K for Al-Li. On MAT2, the deck/rail interface soak utilisation of 1.89
  (SC-08) disappears. The remaining CTE interfaces are the Ti/Al nodes and the farm tank skirts, which already slide.

## IV.2 Detailed structural joints (`phase4/joints4.py`, `results/p4_joints/`)

Every primary node now gets a fitting derived from its geometry, sized for the ultimate force at each member end (axial plus bending
on the tube):
- either a Ti-6Al-4V clevis lug and pin (double-shear pin, net tension, bearing, shear-out), or a bolted circular flange pair,
  whichever is lighter;
- plus a member-end sleeve: a bonded and bolted Ti sleeve on CFRP tubes, a welded end on metal tubes;
- plus a node body at 0.5 × its lugs.

The split fail-safe fitting sizes each independent half for max(Pu/2, Pu/1.4). That is the residual-strength rule: limit load on
the surviving half.

| Joint mass (WSI-1.0) | t |
| --- | --- |
| Phase II/III generic estimate (transfer volume × 1.6) | 94.5 |
| Single fittings, geometry-derived | 119.3 |
| Split fail-safe fittings | 156.7 |
| Member-end sleeves (CFRP bonded sleeves, metal ends) | 84.8 |
| **Single + sleeves / split + sleeves** | **204.1 / 241.5** |

- The generic estimate understated joint mass by **110–147 t**. Fail-safe splitting itself costs **+37 t**.
- Of 8,498 member ends, 917 are lighter as flanges (large CFRP and spine tubes). The rest are lugs.

Critical nodes:

| Node | X | Σ ultimate member force | Single | Split | Generic | Note |
| --- | --- | --- | --- | --- | --- | --- |
| Spine/deck junction (n954) | +107.7 | 155 MN | 4.2 t | 5.1 t | 1.8 t | Spine end as a flange: 120 × M10 at r 0.95 m, 34 kg. Deck chords as lugs: D 0.17 m, t 0.13 m, about 0.5 t each. This one node gathers 155 MN of member force. |
| Nozzle pickup (n903) | −135.8 | 59 MN | 1.4 t | 1.7 t | 0.55 t | Pickup strut 21 MN: lug D 0.17 m, t 0.12 m |
| Forward collar (n872) | +92.8 | 48 MN | 1.0 t | 1.2 t | 0.54 t | Frame 16.8 MN; CFRP rail ends as flanges (83 kg, 37 × M20) |
| Farm guide (n1236) | +190.3 | 1.9 MN | 9 kg | 11 kg | 10 kg | Small loads. Two **full-capacity** paths cost a few kg per node. |

### Findings

1. **Spine/deck junction.** This is the shared node that is catastrophic when lost whole (Phase III). It also concentrates 155 MN.
   The fix is distributed load transfer, not a heavier fitting: split the deck chords over two or three spine stations
   (X 106–110) so that no single fitting carries the deck. That is the Phase IV.5 geometry candidate.
2. **Farm guide fittings.** Use two independent paths, each sized for the full limit load: per-node mass grows from about 10 kg to
   about 20 kg. This closes the Phase III finding that the half-lug case was worse than losing the whole node.
3. **CFRP / Ti sleeve under a +60 K soak.** The Volkersen peak adhesive shear is 20.8 MPa (rail:14). That is at the limit of film
   adhesives (about 20–30 MPa) before any fatigue knockdown. Bonded-only joints are not acceptable for the long rails. The
   development direction is:
   - a stepped or scarfed sleeve with a low-modulus adhesive layer;
   - bolts carrying the thermal share;
   - or a CTE-tailored transition (Ti → Invar-class → CFRP).
4. **Bolt preload.** For the flange joints, preload must exceed the bending-tension separation load at limit, with
   relaxation and thermal cycling, so the joint stays closed and stiff. **Joint stiffness is a robustness item (IV.3): a 10 % joint
   compliance costs 10 % of λ.**
5. **Fatigue.** Thrust cycles are few (burns). Spin (4 rpm) and thermal day/night cycles dominate. DED + HIP Ti fittings need a
   process knockdown (0.92 on Fty) and inspection access (IV.5).

## IV.3 Robust passive stability (`phase4/robust4.py`, `results/p4_robust/`)

| Case (WSI-1.0, departure and half) | λ min (≥ 1.95) | f1 at departure (≥ 0.095 Hz) |
| --- | --- | --- |
| Nominal | 2.066 | 0.0972 |
| All materials at low modulus | 1.981 | 0.0954 |
| **Joint compliance 10 %** (EA and EI of every primary member) | **1.860** | **0.0924** |
| **Joint compliance 20 %** | **1.656** | **0.0873** |
| Nose mass +10 % (every body ahead of the deck) | 2.084 | 0.0971 |
| One sector's propellant +10 %, others −5 % | 2.067 | 0.0974 |
| **Combined: low E + joints 10 % + nose +10 %** | **1.784** | **0.0905** |

**Second-order imperfection** (critical mode imposed as a global bow; amplification 1/(1 − 1/λ) = 1.92):

| Bow | Max ultimate utilisation |
| --- | --- |
| None (perfect) | 0.903 (deck:15-t4) |
| e0 = L/3000 (0.11 m) | 0.909 |
| e0 = L/1000 (0.33 m) | 0.930 (rail:02) |

No group fails.

### Reading

- The margin is **robust to mass uncertainty and propellant asymmetry**: both raise or keep λ, since the inertia-relief field
  scales with mass.
- It is **not robust to stiffness knockdowns**. Joint compliance is the dominant uncertainty, and the margin is lost at about
  6 % stiffness loss.
- Geometric imperfections are second-order for strength, but they amplify by 1.9 near λ 2.

**Robust closure needs one of the following:**
- (a) a nominal design target of λ ≥ 1.95/0.88 ≈ 2.2 and f1 ≥ 0.105 Hz, covering low E and 10 % joint compliance, at the
  stiffening cost to be computed;
- (b) measured joint stiffness. Preloaded flanges and bonded sleeves can be stiffer than 10 % compliance, but that has to be tested.
  A Luna Yard cassette joint test is the first qualification item.
- (c) efficient load paths that lift λ without uniform stiffening. The distributed spine/deck transfer (IV.2 finding 1) is the
  first candidate.

The governing collar and farm-wall instability modes still need a **large-rotation post-buckling path**. That requires a
corotational solver and is OPEN. The amplified-first-order check above is not a substitute.

## IV.4 Active flexible-body control (`phase4/dyn4.py`, `results/p4_dyn/`)

**Corrected plant.** The Phase III dynamics module still built its geometric stiffness from the retired 12 thrust-ring nodes. Its
Phase III margins are superseded. IV.4 uses the four nozzle pickups. The first elastic pair is 0.097 / 0.127 / 0.150 Hz at
left 1 / 0.5 / 0.

| IMU position | Sensor filter | Full | Half | Dry |
| --- | --- | --- | --- | --- |
| **Navigation plate X 88.75** (WSI-agreed, first-bending node) | low-pass only | stable, gm ×3, dm ×3; ζ 0.002 stable; delay ×3 + ζ 0.002 unstable | stable; delay ×3 + ζ 0.002 unstable | all pass |
| Navigation plate | notch at 0.8 f1 (scheduled with depletion) | **all pass**: gm ×4, dm > ×5, ζ 0.002 and delay ×3 + ζ 0.002 stable | all pass | all pass |
| Navigation plate | notch exactly at f1 | gm ×1.5, ζ 0.002 unstable | all pass | all pass |
| Navigation plate | notch at 1.2 f1 (estimate 20 % high) | **unstable** | delay ×3 + ζ 0.002 unstable | pass |
| Spine X 40 (Phase III position) | notch 0.8 f1 | pass | pass | pass (without notch: ζ 0.002 unstable) |
| Aft backup X −80 | any | **unstable** at every state | | |

### Requirements derived

1. **Notch filter.** Notch the first bending pair, scheduled with propellant state and biased low (0.8 f1). The modal estimate must
   not err high by more than about 10 %, which calls for in-flight modal identification at each burn start.
2. **Sensors.** Redundant IMUs (2-of-3) on or next to the navigation plate. **An aft IMU is not an acceptable backup:** with a
   non-collocated sensor the loop is unstable at every state. A sensor failure is handled by voting within the plate cluster.
   Failing over to a distant IMU is not allowed.
3. **Delay.** The robust case (×3 delay at ζ 0.002) passes only with the notch. The control-loop latency budget is 0.6 s (3 × 0.2 s)
   end to end.

### Thrust histories with a 0.5° gimbal hard-over during the ramp (gimbal limit ±2°)

| Ramp | Shutdown peak (full / half / dry) | Startup peak |
| --- | --- | --- |
| 2 s | 0.23 / 0.19 / 0.20 m | 1.41 / 0.93 / 0.80 m |
| T1 (10.3 / 7.9 / 6.7 s) | 0.85 / 0.55 / 0.49 m | 0.98 / 0.64 / 0.56 m |
| 30 s | 1.19 / 0.81 / 0.73 m | 0.38 / 0.20 / 0.19 m |

Derived profile for a fault: **shut down fast and start up slowly.** Exposure to the fault forcing dominates. A long shutdown ramp is
worse, as the owner suspected. Ramps of k·T1 (input shaping) give no benefit while a fault forcing persists. Their benefit, a
shutdown free of residual vibration from releasing the axial preload, needs the axial preload in the perturbation model (OPEN).

### Ring harmonics

A rotor imbalance of 15,000 kg·m (PROTOTYPE) gives closed-loop elastic responses of:

| Harmonic | Full | Half | Dry |
| --- | --- | --- | --- |
| 1× | 4.6 mm | 2.5 mm | 2.2 mm |
| 2× | 0.3 mm | 1.2 mm | 3.4 mm |

At half tanks, 2× spin (0.133 Hz) sits within 3 % of the first bending pair (0.127 Hz). The response stays small because the 2×
forcing is small, but **this is a crossing during every burn, not a separation**. WSI I-08 should require the ring balance
tolerance, or a spin-rate change at mid-burn.

**No structural mass is credited to active control (P3-D5).** It is stable and robust only with the notch and the plate IMU
cluster. Fault cases remain OPEN until the closed-loop time-domain checks include actuator rate limits and sensor-voting transients.

## IV.5 Damage tolerance and repair

### SC-06 geometric damage sweep (owner P3-D4)

The owner pointed out that a 2.5 m damage sphere is 5 m across, so moving the paired rails more than 2.5 m apart does not, by
itself, stop one event from reaching both. Phase III's "separated pair" result was a member-removal sensitivity, not a geometric
check. `phase3/damage_geo3.py` now removes every member whose tube passes within the event volume (segment distance ≤ R + tube
radius) and classifies the result with the Phase III fail-safe rules (`failsafe3.evaluate`).

**Geometry (WSI-1.0 reference, analytic).**

| Quantity | Value |
| --- | --- |
| Rail circle radius | 5.0 m |
| Rail tube radius | 0.41 m |
| Gap between the two rail axes of a pair | 1.50 m |
| Gap between neighbouring sectors | 7.82 m |
| Event radius that reaches both rails of a pair (centred between them) | **0.33 m** |
| Event radius that reaches a rail and the spine | 1.82 m |
| Event radius that reaches two sectors | 3.49 m |

**Events (46, WSI-1.0, results/p3_failsafe/WSI10K_it0@9c94eaf_damage_geo.json).** Spheres of R 2.5 m at four stations
(X −111, −55, +1, +57), each at the frame node and at mid-bay, centred between the pair, on one rail, 1.5 m outboard and 1.5 m
inboard. Spheres of R 1.5 and 3.5 m between the pair. Tracks of radius 0.75 m and length 10 m, axial, tangential and radial,
through the pair at X −53 and +3.

| Station | Events | Both rails of the pair lost | Class | Residual λ (min) |
| --- | --- | --- | --- | --- |
| X −111 (aft cage) | 10 | 10 / 10 | COAST (survives, thrust stops) | 1.31–1.50 |
| X −55 | 10 + 3 tracks | all | **CATASTROPHIC** | 0.00–0.90 |
| X +1 | 10 + 3 tracks | all | **CATASTROPHIC** | 0.00–0.82 |
| X +57 | 10 | 10 / 10 | SHUTDOWN-ONLY (survives a controlled shutdown) | 1.03–1.09 |

**Findings.**
- **Every event hit both rails of the pair**, including the R 1.5 m sphere and the sphere 1.5 m outboard of one rail. The reach
  radius for a pair is 0.33 m, so the pair is one target for any credible event. No event reached two sectors at R ≤ 2.5 m.
- **SC-06 as written ("separate the rails by > 2.5 m") is not sufficient and is withdrawn.** On a 5 m rail circle, rails in one
  sector cannot be separated by the 5 m diameter plus two tube radii (5.8 m) without becoming separate sectors.
- Location matters more than orientation or size. The mid-ship stations (X −55, +1) are catastrophic for every shape. The aft
  station survives because the thrust-ring fittings and the bypass carry the load around the gap. The forward station survives
  a shutdown because it carries less than the full thrust.
- Radial tracks are the worst case (λ 0: a mechanism). They cut both rails and the frame ring they cross.
- Joint position: events at the frame node and at mid-bay give the same class at every station. At X −55 the frame-node event is
  worse (residual λ 0.69 against 0.80). At X +1 the two are within 0.02.

**New requirement SC-06R (replaces SC-06).** The cage must survive the loss of **one complete rail pair over one 4 m bay plus
the adjacent frame node, at any station**, as at least SHUTDOWN-ONLY (residual λ ≥ 1.0 for a controlled shutdown) and COAST
afterwards. Development directions to meet it (not yet sized):
1. **Re-form the cage as single rails on more sectors** (for example 8 × 1 instead of 4 × 2). An event then removes one rail and
   at most its neighbours' bracing. The 8-rail chord is 3.8 m, so R 2.5 still reaches two adjacent single rails. The requirement
   therefore becomes "lose two adjacent rails of eight", which is a smaller fraction of the cage than one pair of four.
2. **Pair-loss bypass at X −55 and X +1**: frame-ring and diagonal sizing so that the neighbouring sectors carry a lost pair's
   load in shear. This concentrates mass where it is needed, not across the whole cage.
3. **Protection**: a Whipple-type shield on the outboard face of each pair to reduce the probability of the event. It does not
   change the fail-safe requirement.

The mass of options 1 and 2 is OPEN. It needs a closure run with the pair-loss load case inside the sizing loop (Phase V).
The transient part of a damaged shutdown (dynamic overshoot while the load redistributes) is also OPEN. The classes above are
quasi-static.

**MAT2 at the robust target** (quick set: 23 events at X −55 and +1, results/p3_failsafe/P4_MAT2_WSI10_robust@9c94eaf_damage_geo.json).
Every event again took both rails and stayed **CATASTROPHIC**, with residual λ 0.82–0.96 (WSI-1.0: 0.69–0.90) and the radial track
still a mechanism. The stiffer CFRP cage and the robust target raise the residual by about 0.1 but do not reach 1.0. **A material
change does not meet SC-06R; it needs the load-path change (options 1 or 2).**


### SC-06R pair-loss bypass (owner decision 2026-12-03: keep the paired rails, add a bypass at X −55 and X +1)

`phase4/bypass4.py`, `results/p4_bypass/`. With the damaged members removed, at every propellant state, the surviving members must stay
at or below max(1, intact) utilisation at factor 1.0 (no progressive chain) and the damaged λ must reach 1.2. Only the shear and
rail groups of the zone are resized (diag, frame, modframe, trans, rail at the station ±1 bay). Deck, collar, keel and spine stay as closed.

**The union envelope was not conservative.** The first sizing removed the union of three events per station (R 3.5 m sphere at the
frame node, R 2.5 m sphere at mid-bay, 10 m axial track). The 46-event re-sweep then still found five CATASTROPHIC events at X +1.
A smaller event (17 members) leaves members in place that pull load into diag:08 and set off a chain the larger union never shows.
The sizing was therefore redone **against each distinct event set separately** (7 sets at X +1: spheres at frame node and mid-bay,
all positions, plus the axial and tangential tracks).

| Design | Members t | Structure t (package) | Intact λ / f1 (departure) | Bypass groups |
| --- | --- | --- | --- | --- |
| P4_WSI10_robust (before) | 1,316.8 | 1,412.1 | 2.20 / 0.105 | – |
| P4_WSI10_robust_byp (union envelope) | 1,369.6 | 1,465.6 | 2.56 / 0.106 | not sufficient at X +1 |
| **P4_WSI10_robust_byp2 (per event)** | **1,383.4** | **1,479.6 (+67.5)** | **2.59 / 0.106** | diag, frame, modframe, rail of zones 04–05 and 07–09 |

**Verification, 46 events on byp2** (`results/p3_failsafe/P4_WSI10_robust_byp2@9c94eaf_damage_geo.json`):

| Station | Before bypass | After bypass (worst, residual λ) |
| --- | --- | --- |
| X −111 | COAST | COAST (1.53–1.70) |
| X −55 | CATASTROPHIC (0–0.90) | SHUTDOWN-ONLY (1.02–1.42) |
| X +1 | CATASTROPHIC (0–0.82) | REDUCED (1.48–2.10) |
| X +57 | SHUTDOWN-ONLY | SHUTDOWN-ONLY (1.15–1.21) |

Classes over all 46: 4 NOMINAL, 11 REDUCED, 10 COAST, 19 SHUTDOWN-ONLY, 2 CATASTROPHIC. **Both remaining catastrophic events are the
radial tracks** (X −53 and X +3): a 10 m penetrator through the pair and the hull axis cuts the spine, and no cage member can
replace it. That is a spine-cut event, not a pair loss, and SC-06R is met at every station for pair loss. Whether a spine cut must
be survivable (a second spine load path) or is accepted as a non-survivable event class is OPEN (R9).

**Fittings.** The bypass carries the load through diag and frame members at the existing frame nodes; the node itself is removed in
the frame-node sphere events and the structure still survives. It needs no split fail-safe fitting, so R3 stays at **+110 t**
(+147 t is not triggered). Fitting stiffness at the bypass nodes is still the generic joint model.

**MAT2.** The union-envelope MAT2 run closed at +160 t (not verified, same flaw). The per-event MAT2 re-sizing at both stations is
running; its mass goes to WSI-1.1 when it closes.

### Repair concept

The development direction (not verified) covers inspection, temporary unloading, robotic repair and cassette replacement.

- **Inspection.**
  - FBG strain fibres in every cassette end fitting and along each rail.
  - Acoustic emission on CFRP members.
  - Scheduled ultrasonic C-scan of bonded sleeves by the hull robots, along the rail-mounted MRU lanes.
- **Temporary unloading.** Repairs happen in coast (no thrust). The only loads are spin reaction, thermal and the robots
  themselves. A damaged bay is bridged by a **jury strut**: a telescoping CFRP strut with Ti end clamps, stowed per sector, that
  clamps onto the neighbouring frame nodes, so the damaged member carries nothing before it is cut out.
- **Cassette replacement.**
  - A rail cassette is one 4 m bay segment, CFRP-HM, with two flanged Ti ends.
  - The robot unbolts the flange pairs, translates the cassette radially out of the frame (the frame nodes are open-sided clevis
    fittings), inserts the spare and torques the bolts to preload.
  - FBG baseline check, then stiffness verification by a modal tap test against the FE.
- **Feasibility check.** A rail cassette is about 0.65 t (r 0.58 m, 4 m). An MRU-class robot can move that mass in coast. Fitting
  access is required on the outboard side of every rail node. **This conflicts with the paired rails 1.5 m apart:** the inner faces
  are not reachable. That is another argument, with SC-06, for re-spacing or re-forming the pairs.

## IV.6 Industrial development (Luna Yard), materials evidence

Evidence classes: **C** contemporary, published or flown. **A** plausible industrial advance (scale or process, no new physics).
**F** explicit fictional delta. The values below are literature order-of-magnitude figures that have not been re-verified in this
study (LIT). The PSA allowables stay PROTOTYPE until a coupon and element programme qualifies them (owner P3-D3).

| Topic | Evidence | Class | Consequence for Wayfarer |
| --- | --- | --- | --- |
| HM fibre properties | PAN HM fibres (M55J / M60J class): fibre modulus about 540–590 GPa. UD laminate about 300–330 GPa axial; tension about 2 GPa; compression only about 0.8–0.9 GPa, falling to 0.3–0.5 GPa for pitch UHM fibres | C | PSA uses a 70 % 0° tube at E 260 GPa and Fc 450 MPa (B-basis plus notch knockdown). Compression and impact govern, not modulus. Pitch fibres are rejected for compression rails. |
| Matrix | Cyanate ester (space-qualified low outgassing, low moisture uptake, Tg about 250 °C) | C | T_max 400 K is respected inside the casing (250–330 K) |
| Thermal cycling | HM laminates microcrack under cycling (CTE mismatch fibre/matrix); toughened cyanate esters and thin-ply laminates reduce it | C/A | Thousands of day/night and burn cycles: the stiffness and leak-free requirements need thin-ply, toughened-matrix tubes (A) |
| Radiation | Matrix degradation threshold order 1e7–1e8 Gy (organic matrices); fibres insensitive | C | The cage is behind the drive shadow shield. The dose budget must come from the shield owner (OPEN); outboard members get an Al/polyethylene skin |
| Joints | Bonded Ti/CFRP: CTE shear 20.8 MPa (IV.2); bolted CFRP bearing knockdowns well known | C | Hybrid bonded + bolted stepped sleeves; Ti (no galvanic issue with carbon, unlike Al) |
| Large compression members | Filament winding and automated fibre placement of 1–6 m diameter structures exist (launch-vehicle interstages, aircraft barrels, wind-blade spar caps) | C | 4 m × r 0.58 m rail cassettes are within present process size; the yard needs AFP plus out-of-autoclave cure in vacuum |
| Carbon supply | Global carbon-fibre output is order 10^5 t/yr, but **high-modulus PAN fibre is a niche of order 10^2–10^3 t/yr** | C (order) | MAT2 needs about 500 t of CFRP-HM (about 60 % fibre): a multi-year share of today's HM niche. Earth import is required (Track R), or a dedicated HM line, which is an industrial scale-up (A) |
| Lunar alternative | Lunar Al, Al-Li (Li scarce), Ti from ilmenite; no lunar carbon | C/A | Metals are lunar; CFRP is the one imported structural material. Using it only where modal stiffness per kg pays (rails, then deck/collar/keel) is the functional allocation the owner asked for |
| Full-scale allowables | No full-scale qualification of HM compression tubes at this size and load | — | Coupon → element → cassette test sequence before credit. Until then MAT2 is a candidate, not a baseline |

**Fictional delta (only if needed).** If the coupon programme shows HM compression below about 350 MPa at B-basis, the rails lose
about 20 % of strength margin. They are stiffness-sized, so mass grows by under about 5 %. No fictional material is needed for
closure. The proposed delta is an industrial one: Track A, a lunar-orbit HM fibre line from imported precursor. It is a supply and
scale advance, not a property advance.

**Luna Yard cassette philosophy.**
- Standard 4 m bays.
- Replaceable longeron cassettes: CFRP-HM tubes with flanged Ti ends, made by AFP on Earth or in the yard.
- Independently inspectable joints: the split lugs carry FBG.
- Specialised vertebral modules: thrust ring, spine/deck junction and collar are Ti/Al-Li, lunar-made by DED + HIP, and machined.
- Metallic fittings join CFRP by stepped hybrid sleeves (IV.2).
- One spare cassette per rail type per sector is carried (mass to WSI, Phase V).

## WSI return (integrated package)

Every package stamps the WSI config, WSI sha, snapshot commit, frame, production pin, PSA code sha (clean tree) and build options.
They are read from `results/p3_handoff/`. WSI remains the only configuration owner: nothing below is applied to WSI files.

**Packages (psa-input/1 snapshot WSI-1.0 at 90b3dfd, deck_shift 0.65 m, MRU lanes on).**

| Package | Role | Structure t | λ min | f1 (Hz) |
| --- | --- | --- | --- | --- |
| `WSI10K_it0@9c94eaf.json` | current numerical reference | 1,337.6 | 2.07 | 0.098 |
| `P4_WSI10_robust@9c94eaf.json` | reference at the robust target | 1,412.1 | 2.20 | 0.105 |
| `P4_MAT2_WSI10_robust@9c94eaf.json` | **Phase IV material lead at the robust target** | 1,187.7 | 2.20 | 0.134 |
| `P4_WSI10_robust_byp2@9c94eaf.json` | reference at the robust target with the SC-06R bypass | 1,479.6 | 2.59 | 0.106 |
| `P4_MAT2-AL_WSI10_robust@9c94eaf.json` | material alternative (Al-Li frames) at the robust target | 1,158.2 | 2.20 | 0.129 |

Each package carries masses by group, stiffness, modes per propellant state, margins, attachment reactions, the deformation
envelope (including the Brow profile) and the constraint list.

**Structural changes and their consequences for WSI.**

| # | Change PSA proposes | Mass (structure) | Consequence WSI owns |
| --- | --- | --- | --- |
| R1 | Adopt the robust target (λ ≥ 2.2, f1 ≥ 0.105 Hz) instead of the nominal one | +43 t (MAT2) / +74 t (WSI-1.0) | Coupled departure ≈ 2.69 × that. Replaces the stiffness margin lost to joint compliance and low E (IV.3) |
| R2 | MAT2 materials (CFRP-HM deck, collar, keel) | −224 t against WSI-1.0 at the robust target (−254 t for MAT2-AL) | Departure ≈ −600 t (first order). About 500 t of imported HM CFRP; allowables not qualified (P3-D3) |
| R3 | Explicit fittings replacing the generic joint allowance | +110 to +147 t (single or split fail-safe fittings) | Applies equally to every material option |
| R4 | Distributed spine/deck transfer over X 106–110 instead of one node | not yet sized | Changes the deck attachment stations WSI places; affects the stationary crew passage at the junction |
| R5 | Navigation-plate IMU cluster (2-of-3) at X 88.75, notch at 0.8 f1, 0.6 s loop budget | avionics only | WSI I-08 control interface; no mass credit (P3-D5) |
| R6 | Ring balance tolerance or a mid-burn spin-rate change (2× spin within 3 % of f1 at half tanks) | none | WSI I-08 and the rotor schedule |
| R7 | SC-06R: survive loss of a full rail pair at any station (replaces SC-06); owner chose the bypass at X −55 and +1 | +67.5 t (WSI-1.0 robust, `P4_WSI10_robust_byp2`); MAT2 running | Shear and rail groups thicken in zones 04–05 and 07–09; outboard cassette access |
| R9 | Spine-cut event (radial penetrator through the axis): survivable or accepted non-survivable | OPEN | Owner/WSI: a second spine load path or an accepted event class |
| R8 | Shutdown fast (≈ 2 s) on a fault, start slowly (≈ 30 s) | none | Drive sequencing owner |

**Numerical vs robust closure.** WSI-1.0 is numerically closed. The robust-target packages close λ and f1 under the IV.3
variability. **None is robustly closed yet**, because:
- the joint correction (R3) is not inside the closure loop;
- SC-06R is met for pair loss on WSI-1.0 robust with the bypass, but MAT2 is not yet verified and the spine cut (R9) is OPEN;
- post-buckling and the damaged-shutdown transient are OPEN.
