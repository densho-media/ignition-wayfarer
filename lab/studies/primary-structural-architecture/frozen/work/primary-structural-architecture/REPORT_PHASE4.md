# PSA Phase IV report: robust structural and interface engineering (working draft)

This is a study, not canon, and not approved. Branch `claude/cloud/primary-structural-architecture`.

- **Reference:** WSI-1.0 through the psa-input/1 snapshot at 90b3dfd (frame wsi-research, production spec pinned at 6b863dd), with
  deck_shift 0.65 m and MRU lanes on. The structure is `WSI10K_it0`.
- **Current coupled point:** WSI-1.1 it2 (`psa_input_WSI-1.1_it2_2026-12-04.json`, WSI hardening at 53c7a74): structure line
  1,764.3 t, converged within WSI's 20 t step (see WSI return).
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

**Owner 2026-12-03 15:02Z: residual λ 1.02 at X −55 is not enough.** byp2 had sized X −55 only against the union envelope. Every
pair-loss station was therefore re-sized per event to damaged **λ ≥ 1.35** (1.2 / 0.886, the IV.3 knockdown) with no factor-1.0
chain:
- **byp3:** X −55 and X +1, +41.3 t.
- **byp4:** X +57, +31.8 t. It was SHUTDOWN-ONLY at residual 1.16–1.19 on byp3.

| Design | Members t | Structure t (package) | Intact λ / f1 (departure) | 46-event classes | Lowest pair-loss residual λ |
| --- | --- | --- | --- | --- | --- |
| byp2 | 1,383.4 | 1,479.6 | 2.59 / 0.106 | 4 N, 11 R, 10 C, 19 S-O, 2 CAT | 1.02 (X −55) |
| byp3 | 1,424.8 | 1,521 | 2.67 / 0.106 | 8 N, 19 R, 10 C, 7 S-O, 2 CAT | 1.16 (X +57) |
| **byp4 (reference)** | **1,456.6** | **1,553.1 (+141.0 over robust)** | **2.84 / 0.106** | **11 N, 23 R, 10 C, 0 S-O, 2 CAT** | **1.49** |

The two CATASTROPHIC events are the radial spine-cut tracks (R9, closed by the R9-A stops). Package
`P4_WSI10_robust_byp4@9c94eaf.json` passes verification. The member export is `results/p4_members/P4_WSI10_robust_byp4@9c94eaf_members.json`.

**MAT2.**
- The union-envelope MAT2 run closed at +160 t (not verified, same flaw).
- The per-event MAT2 run on the MAT2 zone materials (AL6061 diagonals, AL5083 frames) closed at **+308.6 t**: diagonal walls grew to
  98 mm on r 0.24 m, because those alloys are too weak for the chain loads.
- MAT2 is therefore re-sized with the bypass-zone diagonals, frames and modframes in Al-Li 2195 (as on WSI-1.0), at all three stations
  (`P4_MAT2_WSI10_robust_byp4`). Result below in the complete-mass comparison.

### Damaged-state transient (owner 2026-12-03 15:02Z: quasi-static residual λ is not evidence of a safe shutdown)

`phase4/transient4.py`, `results/p4_transient/P4_WSI10_robust_byp3_*.json`.

**Method.**
- The ship starts in steady thrust (intact inertia-relief equilibrium). At t = 0 the damaged members lose their force in one step.
- The full free-free FE model then responds dynamically (linear Newmark, average acceleration, dt 5 ms), with the rigid-body share
  projected out and stiffness-proportional damping.
- Thrust holds for the detection delay t_d, then ramps to zero over t_s.
- Every member in the damage zone (±3 bays plus the spine) is tracked at factor 1.0 against max(1, 1.02 × intact).
  Members that cross this limit only in the dynamic response are a chain the quasi-static check cannot see.
- K_G is left out: held constant it is unconservative for free-free rotations. The compressive preload falls with thrust anyway.

**Why the X −55 residual λ 1.02 was not enough.**
- It came from departure chains (diag:05, rail:05) at a station that had been sized only against the union envelope.
- After per-event re-sizing to damaged λ 1.35 (byp3, +41.3 t), the 46-event sweep shows no SHUTDOWN-ONLY or CATASTROPHIC pair loss
  at X −55. The lowest residual λ of the X −55 events is 1.74.
- X +57 was then re-sized the same way (byp4, +31.8 t). On byp4 the lowest residual λ of every pair-loss event at any station is
  **1.49**. The two catastrophic events left are the radial spine-cut tracks, handled in R9.
- The governing transient events on byp3 are the four with the highest damaged utilisation at X −55 and X +1. The table gives the peak
  accidental utilisation over the history (static damaged value in brackets) and the number of members newly above the limit
  only in the dynamic response.

| Case | X −55 one rail (0.99) | X −55 R 3.5 pair (0.93) | X −53 mid-bay rail (0.78) | X +1 pair (0.91) |
| --- | --- | --- | --- | --- |
| t_d 0.2 s, t_s 2 s (reference) | 0.90 | 0.82 | 0.65 | 0.73 |
| t_d 0.2 s, t_s 2 s, empty tanks | 0.76 | 0.69 | 0.55 | 0.54 |
| ζ 0.005 instead of 0.01 | 0.91 | 0.83 | 0.65 | 0.74 |
| rail, diag, frame stiffness × 0.88 (joint compliance + low E) | 0.87 | 0.81 | 0.62 | 0.71 |
| t_d 0.5 s | 1.06 (2 new) | 0.94 | 0.75 | 0.86 |
| t_s 5 s | 1.13 (2 new) | 1.05 (4 new) | 0.90 | 1.00 (1 new) |
| t_d 1.0 s | 1.28 (2 new) | 1.08 (4 new) | 0.95 | 1.04 (2 new) |
| no shutdown | 1.51 (2 new) | 1.47 (6 new) | 1.29 (10 new) | 1.49 (8 new) |

**Reading.**
- Losing the members excites the slow global bending mode (period about 9 s at f1 0.106 Hz). A fast ramp-down removes the load before
  the first peak, so the dynamic peak sits **below** the static damaged value (DAF 0.8–0.9 on the increment).
- With thrust held, the amplification is 1.5–1.7 and up to 10 members overload. A quasi-static residual λ alone would have hidden that.
- Uniform stiffness uncertainty (−12 % on rails, diagonals and frames) is benign: it lengthens the period and makes the same shutdown
  relatively faster. Lighter damping is negligible.
- **The controlling parameter is the thrust impulse after the damage.** The reference (0.2 s + 2 s ramp) is ≈ 1.2 s of
  full-thrust-equivalent impulse. Exceedance starts near 1.5 s (t_d 0.5 s, or a 5 s ramp). The newly overloaded members are diag:04/05,
  rail:04/05, frame:04/05 and frame:08: the bypass groups themselves, at ratios ≤ 1.28.

**Requirement (R8 restated; corrected 2026-12-05).** The owner found an arithmetic error: a 0.3 s delay followed by a linear 2 s ramp is
0.3 + 2/2 = **1.3** full-thrust seconds, not 1.2. The verified reference was t_d 0.2 s (1.2 s); exceedance starts near 1.5 s. R8 is
therefore stated as an impulse, which the damaged response decides:
- Post-damage thrust impulse ≤ 1.2 full-thrust seconds, verified (t_d 0.2 s + 2 s linear ramp). 1.3 s (t_d 0.3 s) lies inside the
  1.2–1.5 s band that was not run on WSI-1.0; it is verified on MAT2 below.
- Thrust to zero within ≤ 2 s.
- Damage detection is structural (FBG strain step, acoustic emission). It needs a hard-wired trip to the drive, not a supervisory loop.

If the drive owner cannot meet this, the alternative is to thicken the bypass groups to the t_d 1.0 s envelope (ratios ≤ 1.3 on
zones 04–05 and 08). That is a few tonnes, sized on request.

**Robust damage-tolerance statement.**
- Pair loss at X −55 and X +1 is closed for the transient and for the quasi-static residual (≥ 1.2), under the shutdown requirement above.
- The stiffness variability is covered.
- Closure still rests on two conditions: the R8 trip, and the linear-elastic damaged model. Post-buckling, plasticity and fitting
  slip are not modelled.

### R9 Momentum Spine damage (owner 2026-12-03 15:02Z: severance is not yet accepted as non-survivable)

`phase4/r9_4.py`, `phase4/r9b4.py`, `results/p4_r9/`. Model: byp2 (spine and hub unchanged by byp3). WSI R9 input package 2026-12-03 (CP2 e931ae8).

**Present load path.** The spine is one AL6061 tube (r 0.95 m, t 38.5 mm) from X −87.25 to X 118.5, held by three radial ties per
station. Every tie slides axially. The **only axial datum is the cone at X 93.6**. In S-AFT (aft of 93.6) the spine carries
essentially its own shell, so a cut there is a support problem, not a strength problem: the freed piece slides. In S-HUB (93.6–107.65)
the spine is the primary path: 16.3 MN in departure from the farm deck through the rotor bay to the cone. The rings ride on it.

**Damage classes** (owner §4), at 8 stations (4 in S-AFT, 4 in S-HUB), each without (base) and with R9-A slide stops:

| Class | S-AFT, base | S-AFT, R9-A stops | S-HUB (both) |
| --- | --- | --- | --- |
| S1 spine shell holed (50 % A, I) | NOMINAL (2.58) | – | NOMINAL (2.58) |
| S2 one station's ties and slide lost | NOMINAL (2.57–2.59) | NOMINAL (2.57–2.60) | – (no ties in the rotor bay) |
| S3 full local severance | CATASTROPHIC (mechanism) except the aft-most bay | **NOMINAL (2.32–2.57)** | **CATASTROPHIC (λ 0.02)** |
| S4 spine + rail pair + frame (0.75 m radial track) | CATASTROPHIC | byp2: REDUCED (1.49–1.52), SHUTDOWN-ONLY at X −53 (res 1.17). **byp4: NOMINAL (2.35–2.59)** | CATASTROPHIC |
| S5 on-axis sphere 1.5 / 2.5 / 3.5 m | – | **NOMINAL (2.32–2.46)** | – |
| S5 on-axis sphere 4.5 m (ties and inner frame nodes) | – | byp2: CATASTROPHIC (res 0.64, diag chain). **byp4: NOMINAL (2.31–2.44)** | – |
| S5 on-axis sphere 5.5–6 m (ship cut through; run on byp2) | CATASTROPHIC | CATASTROPHIC | CATASTROPHIC |

Isolated spine damage and combined spine+cage damage are therefore different answers, as the owner expected:
- R9-A makes every isolated S-AFT spine event NOMINAL.
- Combined spine + pair damage falls to the pair-loss class of the station. With the byp4 bypass zones (sized for pair loss), it is
  NOMINAL at the two stations checked.
- Multi-path destruction that cuts the cage itself (on-axis radius ≥ 5.5 m, every rail sector at the station) is not survivable
  by any concept here.

**R9-A, distributed spine-to-cage transfer (S-AFT).**
- Every tie slide gets an axial end stop. No new path is needed: the ties, frames and rails already carry the freed piece.
- Engagement loads at departure acceleration 1.56 m/s². The worst case is a cut at X +90.75, which frees 107 t on 45 stations.
- A rigid stop after a gap is unusable: 6.3 MN at a 0.05 m gap, 21 MN at 0.6 m.
- A shock-transmission (rate-lock) unit has no gap and peaks at 2 m a = 335 kN. It would also lock at ignition, though: the slides move
  tens of mm/s as the cage shortens 43–58 mm under thrust, which would pull the spine into the thrust path.
- **Recommended: passive crushable stops** with a gap equal to the local travel envelope (≤ ±0.6 m at the aft end: thermal plus cage
  shortening, WSI) and a 0.3 m crush stroke.
  - Worst engagement 502 kN in total, about 11 kN per tie, so no tie resizing.
  - Estimated **2–3 t** for 144 units (PROTOTYPE).
  - Replaceable after a trip.
- Slide travel from FE, intact thrust: 58 mm at the aft end (departure), 43 mm (empty), about 17–28 mm at X +81
  (`P4_WSI10_robust_byp3_slide_travel.json`).

**R9-C, segmented spine (S-AFT).**
- With R9-A in place, the spine can be built as modules: one per 4–6 bays, each joint aft of X 93.6, each module captured by its own
  stops.
- Benefits:
  - a damaged module is replaced in coast (the cassette concept of the cage, at spine scale);
  - each joint is a deliberate weak link in bending that fails before the cage (isolation);
  - travel per module is local.
- Cost: about 0.3–0.5 t per joint flange pair. Roughly **3–5 t** for 8–12 joints (estimate, not sized).
- Structurally it is R9-A by construction. The joint stiffness only enters the S-AFT lateral modes, which are not critical.

**R9-B, an independent path around the rotor bay (S-HUB).**
- A cut inside the rotor bay cannot be caught by stops: there the spine is the primary path itself.
- The existing bypass collar (collar:14, r 35–37 m, three legs at az 30/150/270) does pick up the full 19.7 MN in the damaged state.
  The forward core load reaches it only by bending the farm deck from r 0–5 out to r 35 (deck:15-t4 at 490 × capacity), and by
  running forward to the bow guide frame and back along the forward collar. That forward collar then shows a weak tangential
  (torsional) mode: λ 0.025, 1.9 m axial shortening.
- **Prototype:** two strut cones (r 5 ↔ 35, aft to X 64.75, forward to X 137.25) plus hoops at the cone heads, sized per hub-cut
  event to damaged λ 1.35.
  - They start at +108 t with λ 0.08.
  - After 8 passes: **+1.9 kt at λ 0.52**, governed by the cone feet in the forward cage (frame:17, diag:17).
  - No closure is in sight.
- **Hand bound for an ideal path:** a continuous cone or a 6 m-deep drum deck carrying 22.8 MN between r 5 and r 35 at each end is
  ≥ 150–200 t, with the farm deck and the radiator root rebuilt around it.
- **Integration (WSI, 2026-12-03):**
  - a continuous aft cone shadows the LOW radiator blades (X 67–93.4, r 6.5–37, az 30/150/270) and costs radiating area;
  - a continuous forward cone cannot pass the T-A farm (nine outer vessels at R 27.75);
  - discrete struts fit only between blades (clear of the H6a trunk columns) and through the farm gaps;
  - the prototype's struts sit in the blade planes and would have to move.
- **R9-B is disproportionate:** between +0.2 kt (ideal, not integrable) and >+1.9 kt (integrable direction, unclosed). That is 14 %
  to over 100 % of the primary structure for one 14 m spine segment.

**R9-D, protection and residual risk (S-HUB).**
- The 14 m rotor-bay spine sits inside the ring shadow. Anything that reaches it from the side has already passed through a ring
  (r ≤ 31.5 m) or the hub.
- From the bow it is behind the forward stack. From the aft it is behind the cone and 180 m of the aft ship.
- A cut there is therefore already a multi-path event, a ring loss.
- Protection: a local Whipple sleeve on the hub spine, r ≈ 1.5 m, 14 m, 10–20 kg/m², about **1.5–3 t**. Plus WSI's utility
  separation (package items 2–5: second power and data string over the collar, per-ring manifolds, trunk isolation hatches, a
  shelter-local store). That keeps crew survival functions alive if the trunk is lost, even though the structure is not saved.
- **Residual risk for the owner:** severance of the hub spine (X 93.6–107.65) remains CATASTROPHIC for the structure.
  - It cannot happen without first destroying a ring or the hub.
  - Making it survivable costs ≥ 0.2 kt in a form that does not fit the radiators and farm, or ≥ 1.9 kt in a form that does.

**Survivable damage envelope (definition).**

| Event | Outcome with R9-A + byp4 |
| --- | --- |
| Spine member damage (hole, local section loss), any station | no consequence (NOMINAL) |
| Loss of a tie station | NOMINAL |
| Full local spine severance, X −87 to 93.6 | NOMINAL. Stop engagement ≤ 11 kN per tie. Safe shutdown, coast, ring rotation unaffected, module replaceable (R9-C) |
| On-axis damage radius ≤ 4.5 m, X −87 to 93.6 | NOMINAL (byp4) |
| Spine + one rail pair + frame | NOMINAL at X −53 and X +43 (byp4); otherwise the pair-loss class of the station (REDUCED or better on byp4) |
| On-axis radius ≥ 5.5 m (cuts every rail sector) | CATASTROPHIC: outside the envelope |
| Spine severance inside the rotor bay (X 93.6–107.65) | CATASTROPHIC: outside the envelope. **Owner 2026-12-04 05:46Z: accepted as residual risk, with the R9-D sleeve and WSI utility separation** |

**Coast, ring rotation, thermal, repair.**
- **Coast:** after shutdown the loads are spin reaction and thermal only. The S-AFT freed piece hangs on stops and ties laterally as
  before. The ring bearings are on the S-HUB spine, which is intact in every survivable event, so ring rotation continues.
- **Thermal:** the stop gaps are set to the travel envelope, so stops never engage in normal service. After a cut, the freed piece
  still expands freely away from its engaged stop. An opposite-side stop with the same gap limits its travel to the gap, ≤ 0.6 m.
- **Repair:** in coast, a spine module (R9-C) is cut out and replaced while the stops of the neighbouring modules carry it. Crush
  cartridges are replaced.
- None of this changes WSI's utility placement: S-AFT utilities at r ≥ 4.6 m lie inside the 4.5–5.5 m band, where structure survives up to 4.5 m. A 4.5 m event can still cut utilities while the structure survives. That is WSI's separation item, not a structural one.

**Damaged dynamics for spine events.**
- The R9-A engagement is a short-duration impact (crush force ≈ constant).
- The global response is the pair-loss transient above at a far smaller load: 0.5 MN against the 16–20 MN redistributed in a pair loss.
- No separate transient is run. The shutdown requirement of R8 applies unchanged.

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

### Complete-mass comparison, MAT2 vs WSI-1.0 (owner 2026-12-03 15:02Z §6)

Both designs on the same WSI-1.0 snapshot (90b3dfd), at the robust target, with the per-event pair-loss bypass sized to damaged
λ ≥ 1.35 at X −55, +1 and +57 (byp4), and with the same adders. The MAT2 bypass zones use Al-Li 2195 diagonals, frames and modframes
(the MAT2 6061/5083 zone alloys gave +308.6 t).

| Item | WSI-1.0 materials | MAT2 | Note |
| --- | --- | --- | --- |
| R1 robust closure (members + generic joints) | 1,412.1 | 1,187.7 | λ ≥ 2.2, f1 ≥ 0.105 Hz |
| R7 per-event bypass (byp4) | +141.0 | +139.0 | package `P4_*_robust_byp4@9c94eaf` |
| **Package structure line** | **1,553.1** | **1,326.7** | λ 2.84 / 2.78; f1 0.106 / 0.138 Hz |
| R3 explicit fittings (single fail-safe) | +110 | +110 | not double-counted with the generic joints (WSI agreed) |
| WSI hardening SH-01..10 (WSI ledger rows) | +27.7 | +27.7 | FE effect −7.8 t net on WSI-1.0 (clipped spans), all SH pass |
| SH-03 structural bulkhead path | +10.4 | +10.4 | 6 spokes @ 30 + 60k° (WSI accepted on the shelter row) |
| R9-A crushable slide stops | +2.5 | +2.5 | 144 units, PROTOTYPE |
| R9-C spine module joints | +4 | +4 | 8–12 flange pairs, estimate |
| R9-D Whipple sleeve on the hub spine | +2.25 | +2.25 | 1.5–3 t |
| R4 distributed spine/deck junction | unsized | unsized | equal on both |
| Repair spares (one cassette per rail type per sector, jury struts) | unsized | unsized | MAT2 spares are CFRP (imported) |
| **Complete known structure** | **≈ 1,710** | **≈ 1,484** | **MAT2 −226 t** |

**Damage tolerance is equal or better on MAT2** (46-event sweep on byp4): MAT2 17 N, 17 R, 9 C, 1 SHUTDOWN-ONLY, 2 CAT, against
WSI-1.0 11 N, 23 R, 10 C, 0 S-O, 2 CAT. The two CATASTROPHIC events in both are the radial spine-cut tracks (closed by R9-A in S-AFT).
The one MAT2 S-O event is an R 2.5 m sphere at X −109.2, outside the bypass stations.

**Reading.** The MAT2 saving survives every robustness and damage adder: −226 t of structure, about −610 t of departure at the
snapshot's 2.69 ratio. It still costs about 500 t of imported HM CFRP with unqualified allowables (P3-D3, IV.6). **MAT2 is not
re-closed on WSI-1.1.** The WSI-1.1 reference below is WSI-1.0 materials; a MAT2 closure on the converged WSI-1.1 snapshot is the next
material step if WSI wants to carry the saving.

### WSI-1.1 coupled closure (WSI hardening at 53c7a74)

Each WSI-1.1 coupled point was re-closed from the previous sections: R1 robust + per-event bypass (λ_dmg ≥ 1.35). The iteration
chain did **not** carry the FE hardening (it started from byp4, not hard53); WSI booked SH-01..10 as ledger rows. The hardening was then
re-applied on the it2 sections as the structural verification record (below).

| Point | Input (sha256) | Members t | Joints t | Structure line t | Step | Intact λ / f1 (full) | Bypass λ_dmg (X −55 / +1 / +57) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| WSI-1.1 base (5a4d7c1), unhardened | `…byp4_2026-12-03` (aed8bf5d) | 1,605.1 | 98.3 | 1,703.3 | – | 2.88 / 0.105 | ≥ 1.35 |
| it1 (53c7a74) | `…it1_2026-12-03` (38d2f9ef) | 1,650.6 | 99.4 | 1,750.0 | +46.7 | 2.96 / 0.105 | ≥ 1.35 |
| **it2** | `…it2_2026-12-04` (c60f3610) | **1,664.5** | **99.8** | **1,764.3** | **+14.3** | **2.97 / 0.105** | **1.75 / 1.51 / 1.54** |

- it2 package `P4_WSI11i2_robust_byp@56bcb3c.json` passes all five handoff checks. The step is under WSI's 20 t convergence threshold.
- **Hardened verification record `P4_WSI11i2h_byp@56bcb3c.json` (commit 23b015f; WSI cites it as the WSI-1.1 structural verification):**
  SH-01..10 at 53c7a74 on the it2 sections. SH-03's fixed bulkhead links at research X 107.65 / 109.25 put the forward collar (az 30,
  r 34–36, X 141–197) into a lateral mode, λ 1.19; skipping SH-03 alone gives 2.99. Fix: collar:18–20 radius × 1.5 (+2.2 t), recorded
  by WSI as a requirement of SH-03. Result: members 1,651.0 t (25.6 t SH family inside), joints 105.5, line **1,756.5 t**, λ 2.97–3.19,
  f1 0.106 / 0.158 Hz, bypass λ_dmg 1.75 / 1.50 / 1.53, all five checks pass. WSI keeps its booked line (1,764.3 + 27.7 + 10.4 t),
  which bounds this record by about 33 t; the 16,379 t point stands.
- Events carry from it1 (11 N, 23 R, 10 C, 2 CAT); sections moved by under 1 %.
- Snapshot mass: all bodies 14,575.6 t vs departure minus line 14,574.0 t, a +1.5 t convention offset (logged, within 2 t).
- R9-A slide travel on it2: 54.0 mm at the aft slide (full), 40.5 mm (empty), about 25 mm at X +81. The 0.30 m gap WSI accepted
  holds: with WSI's thermal travel the combined worst case is 240 mm, 60 mm margin (`P4_WSI11i2_robust_byp_slide_travel.json`).
- **WSI promoted this record as WSI-1.1** (it3 point, 2026-12-04): departure 16,379.1 t (+55 t, 0.34 % step), ship 355.99 m. The
  1.5 t offset was a WSI double-count (skirt-strut row) and is fixed; bodies now sum to departure within 0.2 t.
- Hardening loads (byp4 local): SH-01 saddle per leg N 2.9 MN, V 5.3 MN, M 12.5 MN·m; SH-03 about 8 MN out-of-plane shear per plane;
  SH-08 frame utilisation 0.41.

### MAT2 on WSI-1.1 (owner gate 2026-12-04: close Phase IV, re-close MAT2 on WSI-1.1)

Snapshot `psa_input_WSI-1.1_it3_2026-12-04.json` (WSI-1.1 promoted point, departure 16,379.1 t). Chain: robust re-closure from the MAT2
byp4 sections (`P4_MAT2_WSI11`, λ 2.85, no stiffening needed) → per-event bypass (+3.5 t) → WSI hardening SH-01..10 at 53c7a74 with the
SH-03 farm-collar fix → strength sizing to the handoff envelope → bypass re-check → handoff. On MAT2 the SH-03 collar mode is softer
(λ 0.86 hardened; CFRP collar, thinner sections), so collar:18–20 radius × 2.0 (+2.3 t). SH-09/10 member numbers are now matched by end
points against the export WSI numbered (`harden4.py`), since the MAT2 element list differs.

| Hardened WSI-1.1 record | Members t | Joints t | Structure line t | λ (full … empty) | f1 full / empty (Hz) | Bypass λ_dmg (X −55 / +1 / +57) |
| --- | --- | --- | --- | --- | --- | --- |
| Current materials `P4_WSI11i2h_byp@56bcb3c` (it2 snapshot) | 1,651.0 | 105.5 | 1,756.5 | 2.97–3.19 | 0.106 / 0.158 | 1.75 / 1.50 / 1.53 |
| **MAT2 `P4_MAT2_WSI11h_byp@56bcb3c`** (it3 snapshot) | **1,341.6** | **110.1** | **1,451.7** | **2.81–3.10** | **0.129 / 0.189** | **1.85 / 1.52 / 1.64** |

- **MAT2 saves 305 t of structure on WSI-1.1** (like for like: both hardened, both with the collar fix, both with the bypass). That is
  more than on WSI-1.0 (−226 t), because the heavier WSI-1.1 ship grew the Al-Li deck and collar more than the CFRP ones.
- By family, the saving is deck −190 t (431.6 → 242.1), collar −87 t, rail −26 t, keel −13 t.
- All five handoff checks pass; max utilisation 1.00 (collar:14). Equal adders (R3, SH-03 plate, R9) are unchanged.
- First-order departure at the 2.69 ratio: about −820 t. WSI must re-converge to get the real value.
- Not re-run on MAT2/WSI-1.1: the 46-event damage sweep (the three bypass stations pass) and the R9 slide travel.
- The caveats stand: about 500 t of imported HM CFRP, allowables not qualified (P3-D3, IV.6).

### Changes and their consequences for WSI

| # | Change PSA proposes | Mass (structure) | Consequence WSI owns |
| --- | --- | --- | --- |
| R1 | Robust target (λ ≥ 2.2, f1 ≥ 0.105 Hz) | +43 t (MAT2) / +74 t (WSI-1.0) | in every WSI-1.1 closure |
| R2 | MAT2 materials (CFRP-HM deck, collar, keel) | −226 t complete (table above) | Departure ≈ −610 t first order. About 500 t imported HM CFRP; allowables not qualified. Not yet on WSI-1.1 |
| R3 | Explicit fittings | +110 t | equal on every option; booked once |
| R4 | Distributed spine/deck transfer over X 106–110 | not yet sized | Deck attachment stations; stationary crew passage at the junction |
| R5 | Navigation-plate IMU cluster at X 88.75, notch at 0.8 f1 | avionics only | WSI I-08; no mass credit (P3-D5) |
| R6 | Ring balance tolerance or mid-burn spin-rate change | none | WSI I-08 and the rotor schedule |
| R7 | SC-06R per-event bypass at X −55, +1, +57 to damaged λ ≥ 1.35 | +141 t (WSI-1.0) / +139 t (MAT2) | inside every WSI-1.1 closure |
| R8 | Shutdown trip: post-damage thrust impulse limit (1.2 full-thrust s verified; 0.3 s + 2 s = 1.3 s under verification on MAT2), thrust zero ≤ 2 s; hard-wired structural trip | none | Drive sequencing owner. Fallback: thicken bypass groups to the t_d 1.0 s envelope (a few t) |
| R9 | Spine damage: R9-A stops (gap 0.30 m), R9-C modules, R9-D sleeve; survivable envelope on-axis ≤ 4.5 m, X −87 to 93.6 | ≈ 9 t | Utility separation (WSI items 2–5). **S-HUB severance (X 93.6–107.65) stays CATASTROPHIC: accepted residual risk (owner 2026-12-04), sleeve + utility separation required** |

**Review file.** `REVIEW_PSA_PHASE4.blend` (copied to `/mnt/project-files/review/REVIEW_PSA_PHASE4.blend`), built on WSI's
`REVIEW_WSI_1_1.blend` by `phase4/make_review_p4.py` from `results/p4_review/P4_WSI11i2h_byp.json` (`phase4/post4.py`). Views: 01 structure
by family (shown), 02 materials, 03 utilisation, 04 buckling mode, 05 first mode, 06 pair-loss bypass zones and events, 07 WSI hardening,
08 spine slides by FE travel, crushable stops and the S-HUB sleeve. Cameras: whole structure, bypass X +1, rotor-bay spine.

**Closure statement.**
- WSI-1.1 it2 is numerically closed and closed at the robust target, with SC-06R pair loss, the R8 transient and the S-AFT spine
  envelope met.
- It is **not fully robustly closed**: the explicit fittings (R3) are booked but not inside the stiffness loop, R4 is unsized,
  post-buckling, plasticity and fitting slip are not modelled. The S-HUB spine cut is an accepted residual risk (owner 2026-12-04).
