# DPA-2: Reconfigurable Fiji exhaust assembly and protective plume candidate

Issue #47, program #45. Lab variant, CANDIDATE: no production geometry, `data/`, baseline, canon, Drive or register change. It builds the
DPA-1 recommendation X1 on the released Distributed Fiji Crown, as the owner directed on 2026-12-10 (D1, D2, D6). Every number is in
`results/dpa2.json` (written by `poses.py`) with its class: MODEL (read from the production model), THEORY, CANDIDATE (this variant's
choice) or OPEN. DPA-1 numbers are cited from `lab/studies/directional-protection/results/dpa1.json`.

## Summary

- **What moves.** The same 39 L4 parts that DPA-1 identified, on each of the four engines:
  - a rigid **carriage** of 27 parts: coil segments, joints and winding, the armour ring and header, and the lead turret;
  - eight **seat struts**, which become telescoping struts between the carriage and the fixed longeron ends on cage hoop L4;
  - four **service lines** (current lead, cryogen branch, two lithium jumpers), which stay fixed at the hoop and flex at the carriage.

  Cage hoop L4, the longerons and the other 366 parts do not move.
- **How far.** The stroke check runs every carriage part against every fixed part of the engine. It finds that the **lead turret meets
  cage hoop L4 at 1.09 m**, before the coil reaches L3. DPA-1's 1.456 m checked the coil against L3 only. The coil body itself passes
  inside the hoop with a 0.26 m radial gap.
  - The candidate WIDE pose is **0.99 m forward** (limit less a 0.10 m margin). It keeps at least 0.21 m clearance to every fixed part.
  - The engine gets 0.99 m shorter at its aft end, and so does the ship. The radial envelope does not change, so the variant stays
    inside the 390 m envelope.
- **Mechanism (CANDIDATE).**
  - Eight spring-engaged, powered-open latch pins per engine carry thrust at both stations.
  - The struts shorten from 2.10 m to 1.19 m, which takes three telescoping stages. They guide the carriage and brake it; they never
    carry thrust.
  - Each service line needs 0.99 m of slack in its loop.
  - The whole pose change (unlatch, travel, latch, verify) takes **190 s, inside the 300 s engines-off flip**, at about 8 mm/s.
- **States.** NARROW_LATCHED is both the default and the safe state: it is the released production pose. The other states are
  UNLATCHING, TRANSIT_TO_WIDE, WIDE_LATCHED, TRANSIT_TO_NARROW, FAULT_HELD, FAULT_LATCHED, LATCH_UNCONFIRMED and POWER_LOSS. The
  interlocks:
  - thrust is permitted only with all eight pins confirmed at a station;
  - the carriage moves only at zero thrust;
  - all four engines must be in the same pose, except for a deliberate diagonal pair.
- **Plume.** The narrow white plume (10° display half-angle) is the propulsion plume. The wide cyan plume (30°) is the **proposed Fiction
  Delta FD-DPA-P**. Its protection effectiveness is OPEN, it gets zero Science Baseline credit, and it is a visual envelope, not a
  validated shield.
  - Wide mode gives 0.940 of the thrust (DPA-1). No load case rises.
  - The same burns take 161 t more propellant per braking burn (DPA-1).
- **Directions kept apart.** The body axis is always +X. Thrust on the ship is +X whenever an engine burns. The velocity is +X bow
  first and −X engine first after the flip. In braking, the exhaust runs *with* the velocity, ahead of the ship.
- **Interfaces the geometry can answer.**
  - In WIDE, the armour ring sits 0.70 m closer to the plasma column end. A point-source screen gives **1.11×** the direct flux; the
    real heat load is OPEN.
  - One engine in the other pose moves the resultant thrust line **0.36 m** off the axis (a 16.6 MN·m couple). This is why the
    interlock forbids a mixed pose.
- **Delivered.** A self-contained review file (`REVIEW_DPA2.blend`, project files `dpa2/`) with the real ship, the four candidate
  engines, plumes, latch lights, direction vectors and a keyed timeline. Model-based stills of the inspection poses, and a 27 s
  captioned replay (`renders/dpa2_replay.mp4`). The state and pose table is reusable by DPA-4 and DPA-5 (`results/dpa2.json`
  `replay`, `directions`, `interfaces`).

## 1. The moving set (MODEL)

`poses.role()` sorts every part of `fiji_crown.parts` (405 per engine). The L4 group is the DPA-1 set, split by what each part does:

| Role | Parts | Count | Moves how |
| --- | --- | --- | --- |
| carriage | `VTX_L4_Segment_01..08`, `VTX_L4_Joint_01..08`, `VTX_L4_Winding`, `VTX_L4_Armour_01..08`, `VTX_L4_Armour_Header`, `VTX_L4_Lead_Turret` | 27 | rigid, along engine +X (forward, toward L3) |
| strut | `VTX_Loop_Seat_L4_1..8` | 8 | fixed end at the longeron end on cage hoop L4, carriage end moves; telescoping |
| service | `VTX_L4_Lead_Branch`, `VTX_L4_Cryo_Branch`, `VTX_L4_Lithium_Supply_Jumper`, `VTX_L4_Lithium_Return_Jumper` | 4 | fixed at x −29.2 m, carriage end moves, the loop takes the stroke |
| fixed guide | `VTX_Cage_Hoop_L4`, `VTX_Cage_Longeron_1..8` | — | unchanged |

The axis is the engine axis of each placement (2° outward cant). In the ship frame, N1's L4 centre moves from (−199.02, 17.74, 17.74) m
to (−198.04, 17.72, 17.72) m.

## 2. Stroke and clearance (MODEL + CANDIDATE margin)

- **Method.** The carriage steps forward 0.01 m at a time.
  - Ring parts are compared as (x, r) boxes, a conservative test for tori.
  - Tubes (longerons, feeds, rails) are compared as sampled centre lines with their radius, inside the moving part's azimuth span.
  - The limit is the first step at which any gap falls below the 0.10 m clearance.

| Check | Value |
| --- | --- |
| Gap at rest (narrow) | 0.98 m, L4 joint to cage hoop L4 (axial) |
| Coil body against L3 hardware (DPA-1 method) | 1.456 m |
| **Full part check, first contact** | **1.09 m: `VTX_L4_Lead_Turret` (r to 10.93 m) against `VTX_Cage_Hoop_L4` (inner r 10.83 m)** |
| Coil outer radius / hoop inner radius | 10.57 m / 10.83 m: the coil passes inside the hoop with 0.26 m |
| **WIDE stroke (limit less 0.10 m, rounded down)** | **0.99 m** |
| Minimum gap over the stroke (0 to WIDE, 6 stations) | 0.98 m down to 0.21 m, never below the clearance |
| Engine aft face | x −31.87 m → −30.88 m (engine frame); the ship gets 0.99 m shorter while WIDE |

- **The turret sets the limit.** Moving the lead turret 0.15 m inboard, or onto the coil's inner side, would let the coil go on to the
  L3 limit (1.456 m). Whether a longer stroke widens the plume more is OPEN (stroke-to-angle needs a field solve), so the variant keeps
  the turret where production has it (R1).
- **The envelope.** Retraction only moves hardware forward, so the ship never gets longer and the radial envelope is unchanged. The
  released 390 m envelope holds in every pose.

![Engine end, narrow](figures/engine_end_narrow.png)
![Engine end, wide](figures/engine_end_wide.png)

## 3. Mechanism (CANDIDATE)

| Element | Candidate | Basis |
| --- | --- | --- |
| Latch pins | Eight per engine, in housings on cage hoop L4 at the strut roots. Spring-engaged and powered open. Stations at 0 and 0.99 m | DPA-1 rule: latches carry the load, moving parts never do. The L4 share of the thrust, and so the pin rating, is OPEN |
| Struts | The eight seats become telescoping struts. Length 2.097 m (narrow) to 1.190 m (wide), ratio 0.57. Incline 17° → 32° from the axis. **Three stages** (two cannot close to 0.57 with a 25 % overlap) | geometry from the seat end points |
| Strut brakes | Hold the carriage at any point; engage on loss of power | the fault and safe states |
| Drive | Carriage travel 120 s for 0.99 m (8.25 mm/s, quasi-static) | timing inside the flip |
| Service loops | 0.99 m slack in each of the four lines. The lithium jumpers already loop; the lead and cryogen branches need a loop | the cycle life is OPEN |

Mass: inside DPA-1's 20–50 t band for all DPA mechanisms. No figure is added here: strut, pin and drive masses are OPEN.

## 4. Operating states, sequence and interlocks

| State | Stroke | Latch | Thrust | Plume | Note |
| --- | --- | --- | --- | --- | --- |
| NARROW_LATCHED | 0 | LATCHED | permitted | NARROW | The released production pose. Default and safe state |
| UNLATCHING | 0 | FREE | inhibited | off | Pins withdraw; the strut brakes hold the carriage |
| TRANSIT_TO_WIDE | 0 → 0.99 m | FREE | inhibited | off | Engines off, in the flip window |
| WIDE_LATCHED | 0.99 m | LATCHED | permitted | WIDE | Braking pose (FD-DPA-P candidate); thrust 0.94 |
| TRANSIT_TO_NARROW | 0.99 m → 0 | FREE | inhibited | off | Back for acceleration, docking, EVA, service |
| FAULT_HELD | any | BRAKED | inhibited | off | Drive or position fault mid-stroke. Recovery: drive to the nearer station on the backup drive; otherwise that engine and its diagonal partner are safed (DPA-1 engine-out case) |
| FAULT_LATCHED | 0 or WIDE | LATCHED | permitted (that pose) | as latched | A transit that cannot start: the engine stays where it is |
| LATCH_UNCONFIRMED | 0 or WIDE | PARTIAL | inhibited (that engine and its diagonal) | off | Fewer than eight pins confirmed |
| POWER_LOSS | any | as is | down | off | Pins spring-engage, struts brake: no uncommanded motion. Field decay OPEN (OD-018) |

**Sequence in the flip (CANDIDATE):**

| Step | Time |
| --- | --- |
| Cut-off confirmed | 0 s |
| Unlatch | 20 s |
| Travel | 120 s |
| Latch | 20 s |
| Verify | 30 s |
| **Total** | **190 s** of the 300 s window (110 s margin) |

The attitude manoeuvre and the pose change run together.

**Interlocks:**
- Thrust needs eight pins confirmed and the carriage within 5 mm of a station.
- The carriage moves only at zero thrust, with the L4 coil at its standby current. The field forces on a moving coil are OPEN.
- All four engines must be in the same pose, except a deliberate diagonal pair.
- Pose changes happen only in the flip window or at rest.
- Docking, EVA and engine removal: NARROW_LATCHED.

**Mixed pose (THEORY).** If one engine is wide and three are narrow, the resultant thrust line moves 0.36 m off the cluster axis. At the
braking start thrust that is a 16.6 MN·m couple. The steering authority that could trim it is OPEN (06!E52). The diagonal pair keeps the
thrust central, which is why a LATCH_UNCONFIRMED engine takes its partner with it.

## 5. Directions per flight state (body frame, +X bow)

| State | Thrust on ship | Exhaust | Velocity | Incoming dust | L4 | Plume | Leading face |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Docked / stowed | — | — | — | — | NARROW | off | none |
| Acceleration | +X | −X | +X | −X | NARROW | NARROW | Brow |
| Coast | — | — | +X | −X | NARROW | off | Brow |
| Flip | — | — | turning | turning | TRANSIT_TO_WIDE | off | broadside |
| Braking | +X | −X | **−X** | **+X** | WIDE | WIDE | engine fronts and stern disc |
| Braking, FD-DPA-P declined | +X | −X | −X | +X | NARROW | NARROW | engine fronts and stern disc |
| Post-brake / rest | — | — | — | — | TRANSIT_TO_NARROW | off | none |

In braking, the exhaust points along the velocity: the plume runs ahead of the ship into the dust it is about to meet. This is the only
reason a plume can be a protection candidate at all (DPA-1 section 1). The replay shows the two vectors separately, as green thrust and
amber velocity, and turns the velocity through the flip.

![Ship, acceleration](figures/ship_acceleration.png)
![Ship, braking](figures/ship_braking.png)

## 6. Plume display and the Fiction Delta

The display envelopes are cones from r 3.0 m at each engine's L4 plane, 140 m long (CANDIDATE). The narrow one is 10° and white. The
wide one is 30° and cyan, and its origin moves forward with the carriage.

- **Science Baseline.** Neither plume protects anything. A real plume vaporises grains, but it does not remove them (DPA-1 section 5).
  A wider plume puts less energy on each grain.
- **FD-DPA-P (PROPOSED, D2).** In wide mode the reconfigured nozzle field forms a magnetised umbrella that turns the ionised residue
  aside.
  - Effectiveness is OPEN, maturity M0, class SPECULATIVE.
  - It is not registered and gets no credit.
  - The removal it would need is 98.9–99.999 % (DPA-1 section 4).
- **Stroke to angle.** The 30° is not derived from the 0.99 m stroke. It is the D6 display value. The direction of the trend is real:
  a shorter nozzle opens the field earlier. The magnitude needs a field solve (OPEN).

![Cluster, narrow](figures/stern_narrow.png)
![Cluster, wide](figures/stern_wide.png)

## 7. Interfaces and constraints

| Interface | Effect of the WIDE pose | Class |
| --- | --- | --- |
| Thrust and loads | 0.940 of the narrow thrust (43.4 vs 46.1 MN at the braking start). No load case rises. The 21.77 MN verification envelope, the 0.25 g sizing and the 2,400 K ceiling are untouched | THEORY (DPA-1) |
| Thrust path | Through eight pins per station into cage hoop L4 and the longerons (unchanged members). The pin rating depends on the L4 share of the thrust: OPEN | OPEN |
| Thermal, armour | The armour ring is 0.70 m closer to the plasma column end (13.54 → 12.84 m): 1.11× the direct flux (point-source screen). View factor, curtain shadow and cooling margin: OPEN | THEORY screen |
| Thermal, plume | The plume wings and radiation onto the stern with the wider flare: OPEN (DPA-1 section 8) | OPEN |
| Structure | No member changes. The struts and pins are new hardware within the cage | CANDIDATE |
| Envelope | 0.99 m shorter aft while WIDE; radial envelope unchanged | MODEL |
| Mission | Wide braking costs +161 t per braking burn. The unadopted four-burn compromise falls to 0.0152 c if both braking burns fly wide. Not a target change | THEORY (DPA-1) |
| Engine removal and service | NARROW_LATCHED (the released geometry and removal path) | CANDIDATE rule |

## 8. Views and replay

All views are rendered from the review file: the real released ship (WF_WAYFARER_001 made local), production engines hidden and the
variant drawn in VAR_DPA2. The renderer is Workbench, software rendering in the cloud.

| File | What |
| --- | --- |
| `figures/engine_end_{narrow,transit,wide,fault}.png` | N1 side-on, axis level, bow to the right: the L4 ring, struts and latch lights at 0, mid, 0.99 m and the held fault |
| `figures/stern_{narrow,wide,fault,safe}.png` | the four engines side-on with the plume envelopes |
| `figures/ship_{acceleration,braking}.png` | the whole ship with the thrust and velocity vectors |
| `renders/dpa2_replay.mp4` | 27 s, three parts from one timeline. (1) The whole ship with the thrust and velocity vectors, acceleration to braking: the velocity arrow turns through the flip while the thrust arrow stays +X. (2) The four engines side-on through acceleration, cut-off, the pose change, braking, the N1 fault and the safe state. (3) The N1 close-up of the pose change against the two latch-station gauge rings (white NARROW, cyan WIDE). Captions from `poses.PHASES`; the time compression is marked on every frame |

The timeline (frames 1–290, 24 fps; markers in the review file) is a display clock. DPA-4 replaces it with mission time and keeps the
per-engine fields of `results/dpa2.json` `replay.keyframes`: stroke, lamp, plume and the body-frame velocity angle.

## 9. Production protection and owner questions

Production is unchanged: no file in `src/`, `data/`, `tests/`, `tools/`, `godot/`, `web/` or `references/` is touched. Adopting X1
needs a separate selection and release. The questions for that step:

| # | Question | Recommended |
| --- | --- | --- |
| R1 | WIDE stroke 0.99 m with the lead turret where production has it, or move the turret inboard and allow up to 1.456 m (needs the stroke-to-angle field solve first) | 0.99 m now |
| R2 | Three-stage telescoping seat struts with brakes and eight spring-engaged latch pins per engine as the mechanism candidate | yes, as a candidate |
| R3 | Interlock: all four engines in one pose, except a deliberate diagonal pair; a latch fault safes the diagonal partner | yes |
| R4 | Keep this as a lab candidate until FD-DPA-P has a supporting model; promote the mechanism (not the protection claim) only through its own release | keep in lab |

## 10. Open

- The stroke-to-plume-angle mapping (a field solve of the shortened nozzle).
- The L4 share of the thrust, and so the pin rating.
- The field forces on the coil while it moves.
- The armour heat load in WIDE.
- Plume wings and radiation onto the stern.
- Strut, pin and drive masses.
- The cycle life of the service loops.
- FD-DPA-P effectiveness (D2).

## Sources

- Production model on main 3cdceec: `src/wayfarer/fiji_crown.py`, `vertex_engine.py`, `vertex_cluster.py`, `components/vertex.py`,
  `data/architecture/fiji_crown.json` (inputs_hash 3940e6e3b638701d), the built assets (`build.py`), baseline
  `references/baseline_hardening_reconcile_22`.
- DPA-1: `lab/studies/directional-protection` (REPORT sections 2–10, `results/dpa1.json`), owner decisions D1–D6 (issue #46,
  2026-12-10).
