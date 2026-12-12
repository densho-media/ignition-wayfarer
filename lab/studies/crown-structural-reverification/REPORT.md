# Crown structural re-verification (#74): report

Study, RESEARCH track, evidence class THEORY (linear FE and linear buckling on the archived PSA whole-ship model) with ESTIMATE rows where
marked. Nothing here changes canon, Drive, the technology register, production geometry, the baseline, the verified 21.77 MN rating, the
authoritative ledgers or the mission. The #57 variant, the #66 shield candidate and the PSA archive are read, never edited.

## 1. Answer

- **At the verified 21.77 MN the reinforced Crown works whole-ship, but only with much heavier walls than #57 drew.** Coupled into the
  PSA model with engines at their drawn radius, both frames carry every operating case of the FDA envelope with the hull unchanged
  (hull utilisation 0.885 candidate C, 0.887 released B, against 0.931 for the archived rigid district) and lambda 3.84 / 3.83. The #57
  walls fail the PSA shell local-buckling check, so the Crown re-sized under the full PSA check is **206 t (C) / 161 t (B)** at the drawn
  radii, or **154 t / 127 t** if the members may take a smaller radius, against #57's 104.6 / 98.6 t.
- **The candidate is the better load path, not a qualified one.** C halves the thrust-ring utilisation (0.42 vs 0.69) and the peak
  thrust-ring node load (4.0 vs 6.5 MN), but neither frame is single-member fail-safe, the sustained 3-of-4 engine-out of the PSA envelope
  fails for both (it is a bound; the dynamic isolation transient is OPEN), the first mode falls from 0.091 to 0.067 Hz, and the field
  sensitivity takes the Crown to 1.06 (C) / 1.17 (B).
- **The collar-leg reroute (H2) fails whole-ship as drawn and is cheap to fix.** Moving the twelve collar:14 feet to x 55.51 drops
  lambda from 3.84 to 1.95 (collar girder divergence, collar:16-20). Collar:15-21 radius +5 % (+0.9 t) restores 2.28, +10 % (+1.8 t) 2.65.
  #57's one-sector local model could not see this. The LOW tab move stays gated on a WSI thermal check (bounded deficit 11.5-52 kW
  against a 0 W one-loop-lost margin).
- **43.4 and 46.1 MN do not close with either frame.** After the Crown re-size (274 t B / 312 t C) and +95-100 t of hull upgrade,
  the hull stays at 1.12-1.20 and lambda at 1.97 (< 2.2); the overloads move forward to the deck and keel of stations 15-19. Stability
  sets the ceiling near 38 MN for the current hull. A higher rating needs a stability-targeted hull re-closure (CUR or MAT2) or a
  FORTRESS-F stiffness credit, at least about +200 t.
- **Ledger:** the FDA's ~50 t and #57's ~100 t are different scopes and different load bases, not one number done twice; the whole-ship
  Crown replaces the FDA cradle row (13.7 t) and adds **+114 to +193 t** over it at 21.77 MN (section 9).
- **Recommendation:** keep C (candidate) as the direction at the released station, with the reroute plus collar stiffening, and do not
  qualify either frame until the four gates in section 10 close. Owner questions C1-C6 (section 11).

## 2. Inputs and pinned revisions

| Input | Revision | Role |
| --- | --- | --- |
| main | 2e4e90d | base of the study branch |
| #57 habitat-crown-bracing variant | merged revision, inputs hash 4b7f181340080b31 | released frame B and candidate C, member layout, drawn radii, engines, TR nodes, #57 wall sizing; re-run unchanged (`crown_export.py`), masses reproduced to 0.1 t |
| #66 whole-ship dust protection | `dws.json` f14e305bf64a351b | Engine Armour + cowl 20.27 t per engine, Stern Shield 5.91 t (the Shield Skirt, 1.66 t, is a Bow Shield part and not on the Crown) |
| PSA archive | d6c7861 (`lab/studies/primary-structural-architecture/frozen`) | whole-ship FE, Phase III check (strength, column, shell local buckling), stability, modes, bypass4 damage rules |
| PSA closure | P4_WSI11i2h_byp (CUR) | hull member sizes, unchanged at 21.77 MN |
| Mass snapshot | FDA S2 (18,811 t), #23 substitution (`mat2-integration/fe_fda.py`) | district 1,100 t, FORTRESS mass-only, HOT upgrade, surge |
| #23 MAT2 integration | merged | CUR-F / MAT2-F alternatives and the mission trade used for comparison |

Released geometry and candidate geometry are carried separately throughout: B is the released Crown frame (#57 layout of the production
Crown), C is the #57 candidate (girder and A-frames). Both stay at the released Crown station; no geometry is moved.

## 3. Method

- **Coupling.** The archived model hangs a rigid drive district on four nozzle pickups at r 2.6 m. Here the #57 frame replaces it: Crown
  nodes and Ti-6Al-4V tube members (walls sized, see below), thrust-ring feet tied rigidly to the PSA ring nodes at the same azimuth, the
  district node tied to the Crown hub, the four engines (262.27 t each, own inertia) on their own nodes at the drawn radius r 25.1 m, the
  FDA cradle row (13.7 t) removed from the district because the cradles are now members, #66 masses on the Crown. Every PSA load case is
  applied at the engines: steady thrust x DLF, shutdown reversal, engine-out 3 of 4, differential thrust 10 %, TVC y/z 2 %, attitude
  control pair, plus a sustained diagonal pair (N1+N4) per propellant state.
- **Two envelopes.** The *PSA envelope* includes the sustained 3-of-4 engine-out. The *FDA operations envelope* replaces it with the
  diagonal pair, because the released isolation trips the diagonal partner of a failed engine within 0.05 s; the transient itself is an
  FDA research item and is not analysed here.
- **Crown sizing.** Four passes of the PSA Phase III check on the FDA operations envelope (the last three only thicken). Drawn radii by
  default (the member OD never exceeds #57's, so #57's clearance results hold); `--free-radius` lets the radius fall below drawn.
- **Damage.** bypass4 rules: accidental factor 1.0, no surviving member above max(1, 1.02 x intact), damaged lambda >= 1.2; pair loss at
  the two stations, and single members of the Crown, the thrust ring and the collar legs.
- **Scripts:** `scripts/crown_export.py`, `wsc.py`, `collar_fix.py`, `ledger.py`, `thermal_gate.py`; numbers in `results/`.

## 4. Whole-ship results at 21.77 MN (FDA S2, #66 loads on)

| Run | Crown (t) | Hull u, FDA ops (governing) | Strength limit | Thrust ring / trans:00 / pickups | Lambda | f1 (Hz) | TR node peak / mean (MN) | PSA envelope hull u |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Control: rigid district (archive coupling) | (in district) | 0.931 (pickup, steady x DLF) | 23.4 MN | 0.78 / 0.82 / 0.93 | 3.81 | 0.091 | n/a | 0.931 |
| B released frame, drawn radii | 161.4 | 0.887 (rail:02, differential) | 24.5 MN | 0.69 / 0.51 / 0.50 | 3.83 | 0.068 | 6.54 / 1.79 (3.7x) | 25.4 (tie:08) |
| B free radius | 127.5 | 0.921 (ring) | 23.7 MN | 0.92 / 0.69 / 0.77 | 3.82 | 0.068 | 6.98 / 1.94 | 25.5 |
| **C candidate, drawn radii** | **206.2** | **0.885 (rail:02, differential)** | **24.6 MN** | **0.42 / 0.47 / 0.42** | **3.84** | **0.067** | **4.02 / 1.49 (2.7x)** | 25.2 (tie:08) |
| C free radius | 154.5 | 0.887 (rail:02) | 24.5 MN | 0.50 / 0.53 / 0.64 | 3.83 | 0.068 | 3.19 / 1.49 | 25.4 |
| C, collar legs rerouted | 206.2 | 0.885 (rail:02) | 24.6 MN | 0.42 / 0.47 / 0.42 | **1.95** | 0.067 | 4.02 / 1.49 | 25.2 |

Strength limit is the thrust at which the governing operating case reaches utilisation 1 in this screen; it is a screening margin, not a
rating. The verified rating stays 21.77 MN. The robust-lambda limit is ~38 MN for every released-leg run (19.3 MN rerouted).

**Local versus whole-ship.**
- *Local (Crown members):* the #57 walls (4-5 mm on r 0.6-0.8 m) meet #57's strength and Euler screen but fail PSA shell local buckling
  by factors of 6 to 30. Shell buckling, not strength, sets the Crown mass. The hub thrust struts and the cradles are the heavy groups.
- *Whole-ship:* the hull needs no change at the rating. The frame relieves the pickups and the aft transverse frame, so the governing hull
  member becomes rail:02 under differential thrust (0.885). Candidate C spreads the load over more ring nodes: thrust-ring peak node load
  4.0 MN against 6.5 MN for B.
- *Engine displacement:* axial motion of the engines relative to the thrust ring is 96-136 mm (B) and 123-140 mm (C) in steady thrust;
  lateral 14-44 mm. The free-radius frames are softer (190-234 mm). These numbers belong to the L4 carriage and the engine feed and
  busway flex budgets; they are reported here, not checked against them.

## 5. Load cases this study does not qualify

| Case | Result | Status |
| --- | --- | --- |
| Sustained 3-of-4 engine-out (PSA envelope) | fails for both frames: tie:08 25 (column, 2.4 kN on a 3 cm slide tie), rail:00 1.90, diag:00 1.17, ring 1.12 (C) / 1.29 (B), Crown hub struts 3-6; engine lateral 0.5-0.93 m | a bound only; the FDA isolation makes it a 0.05 s transient, whose dynamic response is OPEN |
| Engine-out isolation transient | not analysed | OPEN (FDA research item) |
| Inter-engine field (LC5, Vertex NOMINAL 13.94 MN radial per engine, LF 1.4) | Crown 0.92 to 1.06 (C), 0.93 to 1.17 (B); hull aft groups change by < 0.04. The B free-radius frame has a member at 110 under the field case | sensitivity only; the field is OPEN. A radius floor is needed before any free-radius sizing |
| First mode | 0.091 Hz (control) to 0.067-0.068 Hz with any frame | below the 0.105 / 0.095 Hz targets. The drop is a roll mode: the engines sit at the drawn r 25.1 m, while the FDA snapshot's district inertia assumes a 24 m pitch (r 17.0 m), about 2.1x less roll inertia. This is a snapshot inconsistency as much as a structural finding |
| Joints and node fittings, thermal stress, fatigue, proof | not modelled (rigid 2 m ring links, linear) | OPEN |

## 6. Damage tolerance (bypass4 rules)

| Event | B released | C candidate |
| --- | --- | --- |
| Pair loss, X -55.25 | lambda 1.81, no overload | 1.82, no overload |
| Pair loss, X +0.75 | 1.61, no overload | 1.62, no overload |
| One frame member next to N1 | thrust strut: holds (3.82) | A-frame member: holds (3.83) |
| Second frame member next to N1 | **flank tie: Spoke_B 1.92, Thrust_Strut_02 1.89, _01 1.56, Cradle 1.25, Spoke_A 1.09** | **flank strut: A-frame AR02 1.20** |
| Crown aft-ring segment | (no aft ring) | **Diag_00 1.71, Post_00 1.02** |
| Thrust ring segment near N1 | holds | holds |
| One collar:14 ring-side leg | holds (3.74) | holds (3.76) |

Lambda never drops below the 1.2 limit, but neither frame is single-member fail-safe: B loses a flank tie badly, C loses less but in two
places. Fail-safety needs either thicker neighbour members (sized on the damaged cases) or redundant flank load paths, a design gate.

## 7. Collar-leg reroute (H2) and the tab move

- **Reroute.** In the whole ship the twelve rerouted collar:14 legs remove the collar girder's support at x 55.51, and the girder
  diverges first: lambda 3.84 to 1.95, with collar:16-20 holding about 96 % of the mode's energy. The hull strength envelope does not
  change (0.885). With the rerouted legs, losing one leg *raises* lambda to 2.28, which confirms the mode is the collar girder.
- **Fix.** Collar:15-21 radius x1.05 adds 0.9 t and restores lambda 2.28; x1.10 adds 1.8 t and gives 2.65 (`results/collar_fix.json`).
  The radius change touches the collar envelope and needs a clearance check against the farm deck (0.39-0.70 m in #57) before adoption.
- **Tab move (ESTIMATE, `results/thermal_gate.json`).** Moving the LOW tabs costs the LOW zone 11.5 / 24.7 / 52.3 kW in low / mid / high
  cases (lost rejection 11-44 kW, shield leak 9-142 W x 60 cryo input), against a one-loop-lost margin of 0 W. This is an explicit
  **WSI thermal gate**: view factors of the moved tabs to deck 15 and vessel O7, the O7 shield leak with its actual MLI, and the
  one-loop-lost case, computed net of the blockage the released station already has. The leg reroute does not depend on it.

## 8. 43.4 and 46.1 MN

Runs at 46.1 MN with the #57 narrow-rating frames (`results/wsc_{B,C}_narrow_released_T46.1.json`): every state at 46.1 MN, the
Crown re-sized under the PSA check at drawn radii, then three passes of a hull upgrade (PSA grid sizing of every hull group above
utilisation 1 in the FDA operations envelope, radius never below its current value, never lighter) and a full re-check. 43.4 MN rows are
scaled linearly from 46.1 MN (utilisation x 0.941, lambda x 1.062) and marked SCALED; column-governed members are not linear, so these
are indicative.

| | B released frame | C candidate |
| --- | --- | --- |
| Crown at 46.1 MN (PSA check, drawn radii) | 274.0 t (+112.6 over 21.77 MN) | 311.7 t (+105.5) |
| Hull before upgrade (FDA ops) | 86 (deck:17-s, column), lambda 1.82 | 86 (deck:17-s), lambda 1.83 |
| Hull upgrade, 3 passes | +99.6 t (deck 53.2, spine 23.4, rail 7.4, keel 6.5) | +94.9 t (deck 52.9, spine 23.4, rail 7.4, keel 6.5) |
| After upgrade: hull u (governing) | 1.12 (deck:16-sf, shutdown reversal); 8 groups > 1 | 1.20 (deck:17-sf, TVC z); 9 groups > 1 |
| After upgrade: lambda / f1 | 1.97 / 0.068 Hz | 1.97 / 0.068 Hz |
| After upgrade: thrust ring / trans:00 / rail:00 | 1.00 / 0.94 / 0.89 | 0.79 / 0.94 / 0.90 |
| TR node peak (peak/mean) | 14.2 MN (3.5x) | 7.9 MN (2.6x) |
| Sustained 3-of-4 (PSA envelope) | hull 53 (tie:08), aft ring 2.7, rail:00 2.3, Crown 5.2 | hull 53, aft ring 2.5, rail:00 2.3, Crown 10.3 |
| 43.4 MN, SCALED from the upgraded 46.1 MN design | u ~1.05, lambda ~2.09 | u ~1.13, lambda ~2.09 |

- **Neither rating closes.** After +95-100 t of hull the strength envelope is still above 1 in 8-9 groups and lambda stays below 2.2 at
  both ratings. The overloads are no longer aft: they sit in the deck, keel and frames of stations 15-19 (the farm and collar region,
  column and shutdown-reversal cases). The higher rating is a whole-hull problem, not a Crown or thrust-ring problem: with the C frame the
  aft groups close after the upgrade (ring 0.79, rail:00 0.90).
- **Stability sets the ceiling.** With the 21.77 MN hull the lambda-limited thrust (lambda = 2.2) is about 38 MN for every frame; the
  strength upgrade lifts lambda only from 1.83 to 1.97. A first upgrade run without the radius floor lowered lambda to 1.36: re-sizing for
  strength alone can trade bending stiffness away. 43.4-46.1 MN needs a stability-targeted re-closure, not member patches.
- **Mass, at least:** Crown +106-113 t and hull +95-100 t over the 21.77 MN design, about **+200 t (C) / +212 t (B)**, still open. That
  is above #23's first-order CUR-F re-size (+129 t, hull only, no stability) and below its MAT2 re-size (+311 t on MAT2's own hull).
  Mission (linear on #23's trade): +200 t of structure is about +212 t departure and -0.00026 c at the released tanks, or +655 t
  departure at the same mission. ESTIMATE.
- **Released bracing vs candidate at the higher rating:** the C girder keeps the thrust-ring node peak at 7.9 MN against 14.2 MN for B
  and leaves the ring at 0.79 against 1.00; B is 38 t lighter in Crown. The engine-out and TVC cases are in the envelope (differential
  10 %, TVC 2 %, diagonal pair); the sustained 3-of-4 bound fails by factors of 2-50 at 46.1 MN and depends entirely on the isolation.

| Route to 43.4-46.1 MN | Structure change | Status | Source |
| --- | --- | --- | --- |
| R0. Stay at the verified 21.77 MN with C | Crown 154-206 t, hull unchanged | screens pass in operations; gates G1-G4 | this study |
| R1. CUR hull re-closure at the FDA rating with the C frame | >= +200 t over R0, not closed (u 1.20, lambda 1.97) | needs a PSA re-closure (stability-targeted, stations 15-19) | this study; #23 first order +129 t |
| R2. MAT2 hull re-closure | #23: MAT2-F re-sized +44 t net of its -267 t saving (first order, no stability) | needs the same re-closure on MAT2; the lightest route on paper | #23 |
| R3. FORTRESS-F stiffness credit | none in the WSI hull; the FDA ledger books FORTRESS-F above the WSI rating | conditionally qualified, no stiffness credit in any FE so far; Track F register entry | FDA, FORTRESS |

The research reading: R0 is the only route that screens today. R2 is the lightest on #23's first-order numbers but has never been closed
with the drive district, and R1 shows that a strength-only re-size of the current hull does not reach lambda 2.2. No route is adopted;
the rating stays 21.77 MN.

## 9. Ledger reconciliation: ~50 t versus ~100 t

| Item | Mass (t) | Scope and load basis |
| --- | --- | --- |
| FDA engine thrust structure, 4 x 9.12 | 36.5 | engine-internal cage, collar and trunnions; inside each engine (#57 models the trunnions as rigid links) |
| FDA cradle row | 13.7 | cradle rings and thrust struts; FDA's own calculation gives 38.3 t, the ledger books 13.7 t after the fictional divisor 3 (4.8 GPa class) and district scale 1.075 |
| **FDA thrust structure and cradle** | **50.2** | load basis 10 g x 18,811 t = 1,845 MN (85x the rating), 1.6 GPa carbon / 3 |
| FDA hub | 37.2 | hub machinery, mass only (no structural breakdown) |
| FORTRESS | in FORTRESS | the thrust ring and braced core (FX-S8) |
| #57 minimum-gauge floor | 60.4 (B) / 76.7 (C) | Ti-6Al-4V members at minimum gauge |
| #57 LC1 strength only | 66.3 / 95.4 | |
| #57 all cases (the ~100 t) | 98.6 / 104.6 | #57 screen: strength + Euler, rating 21.77 MN |
| This study, PSA check, free radius | 127.5 / 154.5 | + shell local buckling, whole-ship load distribution |
| This study, PSA check, drawn radii | 161.4 / 206.2 | |

- The two numbers book different things. The FDA's 50 t is engine-internal structure plus a carbon cradle row sized at 10 g and divided
  by a fictional strength factor; #57's ~100 t is an external titanium frame (cradles, hub struts, spokes, flanks, chords, A-frames) at
  the rating with minimum gauges. Only the cradle row overlaps.
- In the whole ship the Crown frame replaces the cradle row and the engine-internal 36.5 t stays: over the ledger the Crown adds
  **+114 t (B free radius) to +193 t (C drawn radii)**, +141 t for C at free radius. Part of the hub row may be structure that the frame
  also carries; the hub row has no breakdown, so these are upper bounds.
- Mission effect (linear on #23's trade: +182 t of structure gave +193 t departure and 0.01570 to 0.01546 c at the released tanks):
  +141 t is about +150 t departure and -0.0002 c on the four-burn; at the same mission about +460 t departure. ESTIMATE, not a closure.
- No ledger is changed. The finding for the owner is that the FDA cradle row and the #57/#74 frame cannot both stand: either the frame
  is FICTIONAL with a named material advance (a register entry, the same 4.8 GPa class the FDA divisor assumes), or the ledger row grows.

## 10. Recommendation

1. **Direction:** keep candidate C at the released station (H3), with the collar-leg reroute plus collar:15-21 stiffened (x1.05 to x1.10,
   +0.9-1.8 t) as the leg direction (H2). C is 45 t heavier than B at drawn radii but halves the thrust-ring loading and the node peak,
   and damages more gracefully.
2. **Do not qualify either frame yet.** Gates before any adoption:
   - G1 engine-out isolation transient (dynamic response of the trip, FDA research item);
   - G2 single-member fail-safety (size the neighbours on the damaged cases, or add a redundant flank path);
   - G3 first mode: resolve the engine radius in the FDA snapshot (24 m pitch vs drawn r 25.1 m), then stiffen or notch;
   - G4 WSI thermal check of the LOW tab move (the reroute itself does not wait for it);
   - joints, node fittings around the RCS pods, sensor and service brackets on the thrust ring (#57 clearances), thermal stress and
     fatigue as the detailed-design gate.
3. **Higher rating:** keep 21.77 MN (R0). If the owner wants 43.4-46.1 MN, open a PSA re-closure at the FDA rating with the C frame
   (R1 against R2 on the same model, stability-targeted), rather than patching members.
4. **Ledger:** route the 50 t vs 114-193 t gap to #79 (reconciliation) as a decision, not a silent change.

## 11. Owner decision packet

| ID | Question | Recommendation |
| --- | --- | --- |
| C1 | Candidate C or released B as the Crown direction at the released station? | C |
| C2 | Accept the collar-leg reroute with collar:15-21 stiffened (+0.9 to +1.8 t), the tab move still gated on WSI? | yes |
| C3 | Crown frame mass basis: titanium at the rating (127-206 t) or a FICTIONAL frame with a register entry at the FDA's 4.8 GPa class? | register entry, decided in #79 |
| C4 | Which engine radius does the FDA snapshot carry (24 m pitch, r 17.0 m, or the drawn r 25.1 m)? It moves f1 by 0.02 Hz | drawn r 25.1, snapshot corrected |
| C5 | Pursue 43.4-46.1 MN now (a hull re-closure, at least about +200 t, CUR vs MAT2) or keep 21.77 MN? | keep 21.77 MN; open the re-closure only with a rating decision |
| C6 | Open the dynamic engine-out isolation analysis (G1) as its own goal? | yes |

## 12. Limitations

Linear static, linear buckling and modal analysis on the archived PSA beam model. Rigid ring ties, no joint flexibility, no fittings;
Crown sizing on tube walls (and radii where stated) only; hull sizes from the CUR closure. The #66 masses are lumped. No dynamic
analysis, no thermal stress, no fatigue, no proof testing. Passing checks are a screen, not engineering proof.
