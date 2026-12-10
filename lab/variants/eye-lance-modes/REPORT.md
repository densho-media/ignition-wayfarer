# DPA-3: Deployable EYE turrets and directional stern Dust Lance candidate

Issue #48, program #45. Variant, CANDIDATE: nothing here is canon, nothing in `src/`, `data/` or the geometry baseline changes.
Number classes: MODEL (read from the released ship or computed from it), SOURCE (canon), THEORY (textbook formula), CANDIDATE
(chosen here, listed in `results/dpa3.json` "assumptions"), OPEN (unknown, never a number).

Three directions are kept apart throughout: the body axis (+X bow), thrust on the ship (+X while any engine burns) and the velocity,
which is the direction the dust comes from (bow first in acceleration and coast, engine first after the flip).

## Summary

- **EYE turrets (E1).** Four turrets at the released EYE azimuths 45/135/225/315 degrees hinge on pylons 2.5 m aft of the Brow rim at
  r 43.5 m. Stowed, the head lies in a cowled cradle at r 38.5 m, 0.5 m aft of the rim and inside the Brow shadow. Deployed (arm swung
  aft through 180 degrees), it stands at r 48.5 m, 5.1 m outside the silhouette, and points forward, aft or off-axis on a gimbal.
  Built-ship clearance over the whole swing is at least 0.90 m (MODEL, worst at the stowed end, to the alternative EYE spoke).
- **Line of sight.** From the deployed heads the union of the four turrets sees 71.7 % of the sky engines off and 66.4 % with all
  four plumes WIDE; nothing is blind forward, and the aft blind cone is exactly the plume exclusion cone (12 degrees NARROW, 32 WIDE,
  30 with one diagonal pair lit). The Brow wells see 11 % and are blind 68 degrees around aft: they cannot observe the braking
  velocity at all. Stowed turrets see 40 % and are blind 70 degrees forward (they look out of the cradle).
- **Stern Dust Lance (L1).** A four-stage mast (radii 0.70 to 0.34 m, CANDIDATE) on the cluster hub aft face runs out from 7.5 m to
  20.76 m, tip at x -199.996, 0.01 m inside the released 390 m envelope and 0.30 m (NARROW) or 1.29 m (WIDE) past the L4 faces. It
  stays on the cluster axis, 20.7 m inside the inner plume edge, and in tension whenever an engine burns. The DPA-1 8 m alternative
  would end 7.69 m outside the envelope (Q2).
- **Coordination without shared single points.** EYE, Lance and the DPA-2 L4 carriages each have their own actuator, power feed,
  controller and passive safe state, and are coordinated only through a protection state (`PROTECTION_STATE`, REPORT section 6).
- **No efficacy.** The Lance field and the protective plume are credited zero (FD-DPA-P OPEN, OD-018 OPEN). With the Science Baseline
  only, the stowed cowls, which lead in braking, take 155 breaches per inbound braking burn at 5 mm (NOMINAL) and 3.0 at 20 mm; the
  leading stern disc of DPA-1 remains the dominant exposure.
- **Budget.** 9.7 to 15.5 t added for four turrets and the Lance (CANDIDATE), against the DPA-1 band of 20 to 50 t; the optics are
  moved, not added. Four-burn mission change about -1.2e-5 to -2.0e-5 c.

Review: `REVIEW_DPA3.blend` (project files `dpa3/`), `renders/dpa3_replay.mp4`, the figures below. Nothing to run.

## 1. Fixed inputs (MODEL, SOURCE)

| Item | Value | Class |
| --- | --- | --- |
| Brow radius, aft rim face | 45.0 m, x 171.394 | MODEL |
| Crown (12 bays) | x 171.934 to 174.934, r 41.0 to 44.5 | MODEL |
| EYE wells (released) | x 174.118, r 31.098, azimuths 45/135/225/315, 2.5 m aperture | MODEL / SOURCE |
| Ship length / envelope | 389.688 m / 390.0 m (aft x -199.694 NARROW L4 face, envelope -200.006) | MODEL / SOURCE |
| Cluster hub aft face | x -179.238 | MODEL |
| L4 aft faces (DPA-2) | -199.694 NARROW, -198.704 WIDE | MODEL (DPA-2) |
| Plume display half-angles | 10 and 30 degrees, display and screening only (D6) | SOURCE (owner) |
| EYE telescope mass, field of view, pointing | OPEN in canon | OPEN |
| Lance field, coils, power | OPEN (OD-018); acts on charged and ionised matter only (LOCKED) | OPEN / SOURCE |

## 2. Turret kinematics and clearance

Head pose (CANDIDATE geometry, `poses.head_pose`): with hinge angle phi, x = hinge_x - L sin(phi) and r = hinge_r - L cos(phi),
L = 5.0 m. phi 0 is STOWED (r 38.5 m), phi 180 DEPLOYED (r 48.5 m); in between the head passes aft of the hinge, never forward toward
the Crown.

| Pose | Head centre | Check | Value | Class |
| --- | --- | --- | --- | --- |
| STOWED | r 38.5, x 168.894 | inside the Brow shadow, aft of the rim | yes, 0.5 m aft | MODEL |
| DEPLOYED | r 48.5, x 168.894 | window inner edge outside the rim | 2.25 m | MODEL |
| Swing 0 to 180 | sampled every 5 degrees | built-ship gap, head | min 0.90 m (stowed end, `Alt_EyeN_Spoke_out_aft`, 15_FORWARD) | MODEL |
| DEPLOYED | | built-ship gap, head | 1.965 m (`Shield_Rim`) | MODEL |
| Pylon | Brow aft face to hinge | built-ship gap | 0.428 m (`Crown_Housing_Rib_02/05/08/11`) | MODEL |

The four turrets give identical numbers. The pylon gap of 0.43 m is the tightest: it leaves room for the
pylon but not for a thicker one (a local fit, not a structural margin). Figure: [turret_section.svg](figures/turret_section.svg).

## 3. Line of sight (MODEL, built ship, plume cones to 10 km)

Rays from each head centre (and from the well apertures, 0.5 m out) on a 2 x 4 degree sky grid against every evaluated mesh of the
built ship (5,817 objects, 1.77 M triangles) and against the DPA-2 plume cones.

| Observer | Plumes | Visible | Blind forward | Blind aft |
| --- | --- | --- | --- | --- |
| Four deployed turrets (union) | OFF | 71.7 % | 0 | 0 |
| | NARROW | 71.0 % | 0 | 12 deg |
| | WIDE | 66.4 % | 0 | 32 deg |
| | WIDE_PAIR (engine-out) | 66.8 % | 0 | 30 deg |
| Four stowed turrets (no cowl drawn) | OFF | 40.5 % | 70 deg | 0 |
| | WIDE | 35.8 % | 70 deg | 32 deg |
| Four Brow wells (released) | any | 11.1 % | 0 | 68 deg (146 deg half ring) |

The main blockers seen from a deployed head are the Shield rim, the outer He-3 tanks, the Crown rim panels and the Brow aft panels.
Braking survey: the turret points 35 degrees off the velocity (polar 145 degrees), outside every exclusion cone. Figures:
[sky_turret_deployed.svg](figures/sky_turret_deployed.svg), [sky_turret_stowed.svg](figures/sky_turret_stowed.svg),
[sky_brow_well.svg](figures/sky_brow_well.svg).

Consequence: no turret ever sees along the velocity while the engines burn in braking. That direction is inside the plume and is
observed only before the burn (end of the flip) and in engine-off coasts. This is a gap, reported in section 7, not closed.

## 4. Stern Lance kinematics and clearance

| Item | Value | Class |
| --- | --- | --- |
| Root | hub aft face x -179.238 | MODEL |
| Stowed | one stage, 7.5 m with tip, tip x -186.738 | CANDIDATE |
| Deployed | 20.76 m, tip x -199.996, 4.42 m per stage, 1.58 m overlap (26 %) | CANDIDATE |
| Stand-off past the L4 faces | 0.30 m NARROW, 1.29 m WIDE | MODEL |
| Free axial lane | starts at r 0.82 m (cluster trunks), stages r <= 0.70 m | MODEL |
| Built-ship gap | 0.909 m (`CL_HOT_THERMAL_hot`, 12_DRIVE), stowed and deployed | MODEL |
| Inner plume edge at the tip | 21.95 m NARROW, 20.99 m WIDE (clear by 21.7 / 20.7 m) | MODEL |
| Engine removal passages | each engine leaves along its own axis at r 24 m; mast clear by 17.4 m | MODEL |
| Aft HGA and optical terminal | r 5.6 to 10.9 m; a parallel aft beam clears the mast | MODEL |
| DPA-1 8 m alternative | tip x -207.694, 7.69 m outside the envelope; plume edge clear by 16.6 m (WIDE) | CANDIDATE, not adopted |

Figure: [lance_section.svg](figures/lance_section.svg).

## 5. Operating states and interlocks

EYE turret (`EYE_TURRET_0j`, one per azimuth):

| State | Hinge | Polar | Lid | Arm | Use |
| --- | --- | --- | --- | --- | --- |
| STOWED | 0 | 180 | CLOSED | LATCHED | default and safe; docking, EVA, acceleration, flip |
| DEPLOYING | 0 to 180 | | CLOSED | FREE | engines off only |
| FORWARD | 180 | 0 | OPEN | LATCHED | bow-first survey along the velocity |
| AFT | 180 | 180 | OPEN | LATCHED | engines off, or toward the departure side |
| OFF_AXIS | 180 | 145 | OPEN | LATCHED | braking survey outside the exclusion cone |
| FAULT_HELD | 180 | 90 | CLOSED | BRAKED | arm jam: lid spring-closes, head edge-on, EVA drone recovery |
| POWER_LOSS | to 0 | 180 | CLOSED | LATCHED | stored-energy retract, spring-closed lid |

Turret interlocks: the arm swings only with the engines off (the gimbal may slew under thrust); latched at 0 or 180 before any burn;
lid open only with the arm latched deployed; fail-closed and fail-stowed on loss of power or command; at most two turrets deployed
outside budgeted survey windows; STOWED for docking, EVA near the Brow and Crown engagement sectors.

Stern Lance (`STERN_LANCE`): STOWED, DEPLOYING (engines off), DEPLOYED (field STANDBY), FIELD_ON (braking), FAULT_HELD (stage jam:
brakes hold the mast where it is, field off, engines may burn), POWER_LOSS (brakes engage, field decays, no uncommanded motion).
Interlocks: moves only with the engines off; field ON only deployed and latched; never a field when DOCKED or in EVA; STOWED for
engine removal and MRU work at the hub.

Replay timeline (`poses.PHASES`, 24 fps, frames 1 to 290): acceleration; coast with turret F1 deploying, a forward survey with the lid
open, and stow; the flip, during which the Lance runs out, the L4 groups go WIDE and F1/F2 swing out last (frames 120 to 146, engines
off); braking with the Lance field ON and F1/F2 OFF_AXIS; a power-loss fault in which both turrets spring-stow and the field decays;
engine-out braking on the N2/N3 pair; safe state with the Lance retracting. The test suite checks every keyed frame against the
interlocks above.

## 6. Coordination and single points of failure

| Subsystem | Actuator | Power | Controller | Safe state |
| --- | --- | --- | --- | --- |
| L4 carriages (DPA-2) | strut drives, eight latch pins per engine | engine service feed | engine controller | NARROW_LATCHED |
| EYE turrets (E1) | hinge drive, gimbal, lid per turret | forward bus, one feed per turret | one per turret | STOWED by spring, lid closed |
| Stern Lance (L1) | stage drives and brakes, field coils | aft bus (cluster power bay) | Lance controller | braked in place, field off |
| Forward Lance and Crown | released | forward bus | forward defense | canon field states |

| Failure | Lost | Continues |
| --- | --- | --- |
| One engine (diagonal pair safed) | half the plume cover; braking time x2 | turrets, Lance, other L4 carriages |
| Aft bus | Lance drive and field (braked, decaying) | L4, turrets |
| Forward bus | turrets (spring-stow), forward Lance field | stern Lance, L4, engines |
| Ship-wide power | every drive and field | nothing moves uncommanded; passive protection only |
| Turret arm jam deployed | that turret | the other three; burns may proceed |
| Lance stage jam | Lance length, field | turrets, L4, engines |
| Protection-state controller | coordination | each subsystem holds its last latched state and its own interlocks |

Rule: coordinated by state, never by shared hardware. The test suite checks that no actuator, feed or controller is shared.

## 7. Exposure and residual gaps (Science Baseline, no protective credit)

Rates come from the DPA-1 population and perforation models (`lab/studies/directional-protection`). Nothing below credits the Lance
field, the plume, the Crown or a veil.

Deployed heads, grains above the failure energy per hour (four turrets):

| Case | r | Open windows (19.6 m2, 100 J) | Head rings and arms 5 mm | 20 mm |
| --- | --- | --- | --- | --- |
| NOMINAL | 5 AU | 10.6 | 2.0 | 0.038 |
| NOMINAL | 40 AU | 13.1 | 1.3 | 0.039 |
| NOMINAL | 100 AU | 0.005 | 0.001 | 2e-5 |
| HIGH | 40 AU | 113 | 39 | 2.1 |

Stowed cowls in the leading stern disc, breaches per braking burn (four cowls, 40.7 m2):

| Case | Leg | 5 mm | 20 mm |
| --- | --- | --- | --- |
| NOMINAL | outbound | 0.24 | 0.0025 |
| NOMINAL | inbound | 155 | 3.0 |
| HIGH | outbound | 10.1 | 0.19 |
| HIGH | inbound | 2,193 | 100 |

Residual gaps by flight state:

| State | Observation | Gap |
| --- | --- | --- |
| Acceleration and coast (bow first) | FORWARD turrets outside the Brow shadow; wells too | open windows take the DPA-1 rates (10 to 13 grains above 100 J per hour at 5 to 40 AU, NOMINAL); lid windows must be budgeted |
| Flip (broadside, engines off) | turrets stowed until the end; Lance deploying | whole side exposed (DPA-1); the turning velocity is seen only from the wells while the bow still leads |
| Braking (engine first) | turrets OFF_AXIS outside the exclusion cone | never along the velocity while burning; the leading stern disc takes 6,269 engine-front and 18,010 stern-disc breaches inbound to 1 AU (NOMINAL); Lance and plume credited zero |
| Engine-out braking | exclusion cone of the lit pair | braking path doubles: 14,645 and 42,076 inbound |
| Power loss | none: turrets stowed, lids closed | Science Baseline exposure only; the Lance field decays |

The Lance tip cartridge (0.20 m2) is a sacrificial first-contact surface, replaced like the forward one.
Its area is negligible against the stern disc; its only protective function is the field, which is OPEN. This is the D5 finding: passive
stern protection, not the Lance, has to carry the Science Baseline in braking, and its mass is not part of this candidate.

## 8. Mass, loads and modes (CANDIDATE, THEORY formulas)

| Item | Value |
| --- | --- |
| Per turret added (pylon 0.14 t, arm 0.24 t, cowl 35 m2, lid 8 m2, drives) | 1.70 to 3.02 t |
| Optical head (moved, not added; duplicated while the wells are kept) | 2 to 6 t, canon OPEN |
| Lance (stages 2.12 t, tip 0.27 t, drives) | 2.88 to 3.38 t, coils and power OPEN |
| Total added | 9.7 to 15.5 t (DPA-1 band 20 to 50 t) |
| Four-burn mission change | -1.24e-5 to -1.98e-5 c |
| Arm root moment at the braking start (0.306 g, 6 t head) | 91.9 kN m, 15.2 MPa in the CFRP tube |
| Retract spring torque | 90 kN m (holds the arm against the braking start load) |
| Lance under thrust | tension 7.2 kN, never compression |
| Arm first mode (head at the tip) | 5.39 Hz |
| Lance first mode (thinnest stage over the whole length, lower bound) | 1.92 Hz |

Attitude control bandwidth and the pointing jitter budget are OPEN, so the modes are reported, not judged. Thermal: the deployed
heads and the Lance sit outside the plume envelopes (sections 3 and 4); plume radiation and glare onto them are the open DPA-1
section 8 question and are not computed here.

## 9. Interfaces for the simulation

`results/dpa3.json` "interfaces" and "replay":

- `EYE_TURRET_0j` (j = 1 to 4, azimuths 45/135/225/315): `hinge_deg` 0 to 180, `polar_deg`, `point_az_deg`, `lid`, `arm_latch`;
  states as in section 5.
- `STERN_LANCE`: `extension_frac`, `extension_m` (7.5 to 20.76), `field` (OFF, STANDBY, ON, DECAYING), `mast_latch`;
  `field_strength` OPEN (OD-018).
- `PROTECTION_STATE`: `attitude`, `velocity_body`, `incoming_dust_body`, `thrust_on_ship`, `l4_stroke_frac`, `plumes`, `eye`, `lance`,
  one row per keyframe in `replay.keyframes`; consumers DPA-4 (mission replay) and DPA-5 (film).

## 10. Owner questions

- **Q1.** Accept the E1 geometry as the turret candidate (hinge 2.5 m aft of the rim at r 43.5, 5 m arm, 0.43 m pylon gap), or
  ask for another hinge station?
- **Q2.** Lance length: stay inside the 390 m envelope (20.76 m, 0.3 to 1.3 m past the L4 faces, this candidate) or allow a deployable
  to pass the envelope (DPA-1 8 m, 7.69 m outside)?
- **Q3.** Cowl and lid thickness: 5 mm gives 155 breaches per NOMINAL inbound braking burn, 20 mm gives 3; choose the class, or move
  the stowed cradle out of the stern disc.
- **Q4.** Keep the Brow wells (11 % of the sky, blind aft) beside the turrets, or replace them by the turrets (the optics would then
  not be duplicated)?
- **Q5.** Release of this candidate: it changes no production geometry; adopting any part of it is a separate, authorized change.

## 11. Open

- EYE telescope mass, field of view and pointing accuracy (canon OPEN).
- Lance field strength, coils, power and ionisation (OD-018).
- Cowl and lid material and thickness (OD-014 class).
- Attitude control bandwidth and pointing jitter.
- Plume radiation and glare onto the deployed heads and the Lance (DPA-1 section 8).
- Whether a deployable may pass the 390 m envelope (Q2).
- Service-life cycles of hinges, stages and lids.
- Crown engagement sectors with a deployed turret beside them.

## 12. Views

| View | File |
| --- | --- |
| Turret stowed, deploying, forward, off-axis, power loss (Brow close) | `figures/brow_*.png` |
| Brow wide, forward and off-axis | `figures/brow_wide_*.png` |
| Stern stowed, field on, engine-out | `figures/stern_*.png` |
| Whole ship, coast survey and braking | `figures/ship_*.png` |
| Replay with captions from `poses.PHASES` | `renders/dpa3_replay.mp4` |
| Review file (cameras `CAM_DPA3_BROW`, `_BROW_WIDE`, `_STERN`, `_SHIP`; timeline keyed) | `REVIEW_DPA3.blend`, project files `dpa3/` |

## Sources

- DPA-1 `lab/studies/directional-protection` (REPORT, `model.py`, `results/dpa1.json`).
- DPA-2 `lab/variants/fiji-exhaust-modes` (REPORT, `results/dpa2.json`).
- `data/wayfarer_3d.toml` `[forward_defense]`, `references/evidence/forward_shield_eye.json`, TODO FSE and H02 to H04.
- `src/wayfarer/vertex_cluster.py`, `src/wayfarer/forward_shield.py`, `data/architecture/fiji_crown.json`.
- The built vehicle assets (`assets/`, generated) for every MODEL clearance and line-of-sight number.
