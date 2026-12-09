# MAT2 evidence gaps and qualification plan (structural follow-through 1)

Research study, not canon. Every allowable is PROTOTYPE. Nothing here changes production geometry, `data/` or the released WSI-1.1.
Evidence classes: **C** contemporary (published, flown or commercial), **A** plausible industrial advance (scale, rate, process; no new
physics), **F** fictional delta, **LIT** literature figure not re-verified here, **RUN** computed in this study with the archived PSA
tools, **PLAN** proposed, not performed.

## 1. Result in brief

- **Like-for-like comparison.** MAT2 and a current-material control were both hardened and closed on the same WSI-1.1 it3 snapshot
  (WSI sha 56bcb3c). MAT2 saves **307 t on the structure line** and **320 t on the complete known structure** (1,650 t against
  1,970 t), with damage tolerance equal or better, a stiffer ship (f1 0.129 against 0.106 Hz at full tanks) and the same control
  requirements.
- **Damage and shutdown.** The full 46-event geometric sweep on MAT2 gives 17 NOMINAL, 17 REDUCED, 10 COAST, 0 SHUTDOWN-ONLY and
  2 CATASTROPHIC (the two radial spine cuts, R9 class); the control gives 11/23/10/0/2. MAT2 survives a damaged shutdown with an
  impulse of up to **1.5 full-thrust seconds** without new overloads. At 2.0 s it overloads 5 members.
- **R9.** Slide travel is 52.4 mm (worst tie budget 238 mm against the 0.30 m gap); stop forces are 7-298 kN, under the 502 kN case.
  The accepted owner decision (S-HUB residual risk, R9-A stops) stands. Two envelope corrections are needed: the verified on-axis
  sphere is **3.5 m, not 4.5 m**, and the **datum-cone region (X 88.8-93.6)** behaves like the S-HUB cut.
- **R3 fittings.** This is the largest finding. Pinned clevis lugs, which joints4 chose for mass, make both designs unstable
  (λ 0.84 / 0.85). Compression members need preloaded flange or bearing ends, with bespoke stiff ends on 13 (MAT2) or 11 (control)
  heavily loaded groups. That costs **+179 t on MAT2 and +192 t on the control**, against the +110 t booked so far. The WSI-1.1
  ledger is therefore about 82 t light on its own materials.
- **R4.** Split fail-safe fittings at the two spine/deck junction planes (about +0.2 t) make a half-fitting loss NOMINAL. Losing the
  whole node stays in the accepted S-HUB residual-risk class.
- **Post-buckling.** Neither design bifurcates below the ultimate load factor, so no post-buckling reserve is needed. Both need a
  global bow tolerance of **L/1000 (0.35 m)**: at L/500 collar:16-17 (MAT2) or rail:02 / deck:15-t4 (control) exceed strength at
  p = 1.4.
- **Recommended next candidate: MAT2-F.** MAT2 with flange/bearing ends on every primary compression member, bespoke ends on the 13
  stiff groups, R4 split fittings, the L/1000 bow tolerance and datum-cone protection. **MAT2-AL** (Al-Li rails) is the fallback if
  sleeve fatigue fails qualification.
- **Qualification.** The Luna Yard HM-CFRP supply, manufacture and qualification plan is section 9. It is a plan only: no test has
  been performed.

## 2. Inputs, reuse and what was rerun

| Input | Reference |
| --- | --- |
| Released configuration | WSI-1.1 (main d4fbf6e), unchanged |
| Body snapshot | `psa_input_WSI-1.1_it3_2026-12-04.json`, WSI sha 56bcb3c, frame `wsi-research`, production pin 6b863dd |
| PSA archive (tools and Phase IV results) | `claude/cloud/primary-structural-architecture` @ d6c7861, archived in lab/studies/primary-structural-architecture (issue #34); hardening ref 53c7a74 (pinned there) |
| MAT2 closure (reused, not re-closed) | `P4_MAT2_WSI11h_byp`, handoff `P4_MAT2_WSI11h_byp@56bcb3c.json` (sha256 f5ab4195…), members export 50587723… |
| Control closure (new, same chain) | `P4_CUR_WSI11h_byp`: current materials re-closed on it3 from `P4_WSI11i2h_byp` with the archived Phase IV chain (hardening, SH-03 collar fix, strength sizing, bypass, handoff); handoff 259858b9…, members 9819ddd5… |

- **Why a new control.** The PSA hardened record of the current materials (`P4_WSI11i2h_byp`, 1,756.5 t) sits on the it2 snapshot,
  and MAT2 on it3. A like-for-like comparison needs both on one snapshot. The control re-closure moved +2.3 t (1,758.8 t), as
  expected from the +55 t (0.34 %) departure step it2 → it3.
- **Not rerun.** The MAT2 closure itself, the WSI-1.1 release and the Phase IV methods. WSI-1.2m (branch `wsi-mat2`) re-converges
  the ship around MAT2 and would reopen WSI, so it is not used here.
- **New tools (this study, `scripts/`).** R3 member-by-member fitting compliance, R3 mass by joint kind, the R4 junction transfer, the
  second-order post-buckling bound and the summariser. They import the archived modules unchanged. Reproduction is described in
  `scripts/_psa.py`.
- **Stamped data.** `results/summary.json` (schema `mat2-evidence/1`) holds one record per design: closure and package hashes,
  snapshot, materials, structure line by family, hardened stability, sweep, transients, joints, robustness, control, R9, R3, R4 and
  post-buckling. The per-analysis files sit beside it.

## 3. Identical-snapshot comparison (RUN)

Both designs are hardened, closed with the per-event bypass, and pass all five handoff checks.

| | MAT2 | Control (current materials) | Δ |
| --- | --- | --- | --- |
| Materials | CFRP-HM rail, deck, collar, keel; Al 6061/5083 and Al-Li elsewhere | CFRP-HM rail; Al-Li 2195 frames, deck, collar, diagonals; Ti pickups, ring, transitions | |
| FE members | 1,341.6 t | 1,653.3 t | −311.7 t |
| Generic joints | 110.1 t | 105.5 t | +4.6 t |
| **Structure line** | **1,451.7 t** | **1,758.8 t** | **−307.2 t** |
| of which deck / collar / rail / keel | 242.1 / 187.9 / 153.5 / 24.7 t | 431.6 / 277.1 / 180.1 / 37.5 t | −318.1 t |
| SH-01..10 hardening members (inside the line) | 25.6 t | 25.6 t | 0 |
| λ min (full … empty) | 2.81 … 3.10 | 2.91 … 3.19 | −0.10 |
| f1 full / half / empty | 0.129 / 0.167 / 0.189 Hz | 0.106 / 0.138 / 0.157 Hz | +22 % |

MAT2 is lighter and stiffer in frequency, with slightly less buckling margin. Both are well above the closure target (λ ≥ 2.2,
f1 ≥ 0.105 Hz).

## 4. Damage tolerance

### 4.1 Full geometric sweep (46 events, damage_geo3, RUN)

| Station | MAT2 classes | MAT2 min residual λ (pair loss) | Control classes | Control min residual λ |
| --- | --- | --- | --- | --- |
| X −111 (aft) | 10 C | 1.59 | 10 C | 1.54 |
| X −55 | 10 N, 2 R, 1 CAT | 1.85 | 4 N, 8 R, 1 CAT | 1.75 |
| X +1 | 4 N, 8 R, 1 CAT | 1.52 | 4 N, 8 R, 1 CAT | 1.50 |
| X +57 | 3 N, 7 R | 1.63 | 3 N, 7 R | 1.53 |
| **Total** | **17 N, 17 R, 10 C, 0 S-O, 2 CAT** | | **11 N, 23 R, 10 C, 0 S-O, 2 CAT** | |

- The two CATASTROPHIC events in both are the radial 0.75 m tracks at X −53.2 and +2.8. They sever the spine, which is the R9
  class, closed in S-AFT by the R9-A stops (section 5).
- MAT2 is equal or better at every station. The Phase IV byp4 result, where MAT2 had one SHUTDOWN-ONLY event at X −109.2, does not
  recur on the hardened WSI-1.1 closure.

### 4.2 Robustness (robust4, RUN; floor λ ≥ 1.95, f1 ≥ 0.095 Hz)

| Case | MAT2 λ / f1 | Control λ / f1 |
| --- | --- | --- |
| Nominal | 2.81 / 0.129 | 2.91 / 0.106 |
| Low E | 2.70 / 0.124 | 2.78 / 0.104 |
| Joint compliance 10 % | 2.57 / 0.123 | 2.62 / 0.101 |
| Joint compliance 20 % | 2.29 / 0.117 | 2.33 / 0.095 |
| Sector propellant +10 / −5 % | 2.37 / — | 2.05 / — |
| Combined | 2.49 / 0.118 | 2.51 / 0.099 |
| Imperfection L/1000 at p = 1 | max utilisation 0.998 (collar:14), none fail | 0.996 (deck:15-t4), none fail |

## 5. R9: slide travel, stop engagement and envelope (RUN)

Concept A (R9-A crushable stops, gap 0.30 m, 0.3 m stroke) at the four S-AFT stations.

| Event | X −85.2 | X −53.2 | X +42.8 | X +90.6 |
| --- | --- | --- | --- | --- |
| S3 spine severed | N / N | N / N | N / N | N / N |
| S4 spine + rail pair + frame | C / R | N / N | N / N | N / N |
| S5 sphere 2.5 m on the axis | N | N | (not run) | **CAT** |
| S5 sphere 3.5 m on the axis | N | N | (not run) | **CAT** |
| S5 sphere 4.5 m on the axis | CAT / CAT | CAT / CAT | N / N | CAT / CAT |

Cells give MAT2 / control. The 2.5 and 3.5 m spheres were run on MAT2 only, to locate the edge of the envelope.

- **Envelope restated: on-axis ≤ 3.5 m verified.** Phase IV quoted ≤ 4.5 m. The rail inner face is at r ≈ 4.42-4.47 m, so a 4.5 m
  sphere on the axis takes every rail sector of the station: geometric loss, the same on both materials. The verifiable statement is
  "≤ 3.5 m verified, < 4.4 m geometric limit".
- **Datum cone (X 88.8-93.6).** At X +90.6 even a 2.5 m sphere removes the datum cone (X 92.4-92.8). That leaves a mechanism
  (λ ≈ 0), the same nature as the accepted S-HUB severance (X 93.6-107.65) just forward of it.
  - Recommendation: extend the R9-D sleeve over the cone, or record the region under the accepted residual-risk class.
  - Either way this is a decision for the owner. It does not alter OD1.
- **Stop engagement (MAT2; control within 2 %).**

  | X cut | Freed mass | Stops | Peak force |
  | --- | --- | --- | --- |
  | −83 | 2 t | 3 | 7 kN |
  | −53 | 19 t | 30 | 53 kN |
  | +45 | 80 t | 102 | 219 kN |
  | +91 | 109 t | 138 | 298 kN |

  All four stay under the 502 kN case of OD2; the control peaks at 293 kN.
- **Slide travel.** MAT2 FE travel at the aft ties is 52.4 mm full, 39.0 mm empty, and 21.8 mm at X +81. The worst tie budget is
  thermal 161 + FE 52.4 + tolerance 25 = **238.4 mm against the 0.30 m gap: 62 mm margin.** The control FE travel is the it2
  reference, 54.0 mm (R9_ASSESSMENT); its slide-travel script is not in the archive, so it was not recomputed.
- **R9 owner decisions preserved.** OD1 (S-HUB residual risk, R9-D sleeve, utility separation) and OD2 (R9-A stops, ≥ 502 kN) are
  unchanged and hold on MAT2.

## 6. Damaged shutdown and R8 reconciliation

### 6.1 Damaged transients (transient4, Newmark, the four governing pair-loss events, RUN)

The shutdown impulse after damage is counted in full-thrust seconds: detection delay t_d plus half the ramp t_s.

| Case | Impulse (full-thrust s) | MAT2 peak dynamic utilisation | MAT2 newly overloaded | Control peak / newly over |
| --- | --- | --- | --- | --- |
| t_d 0.2 s + 2 s ramp (base) | 1.2 | 0.85 / 0.78 / 0.80 / 0.68 | none | 0.87 / 0.66 / 0.81 / 0.73, none |
| t_d 0.3 s | 1.3 | 0.90 / 0.82 / 0.84 / 0.72 | none | 0.93 / 0.71 / 0.85 / 0.76, none |
| t_d 0.3 s, all tank states | 1.3 | ≤ 0.90 | none | not run |
| t_d 0.3 s, ζ 0.005 | 1.3 | ≤ 0.90 | none | not run |
| Softened (−12 % E) | 1.2 | ≤ 0.82 | none | not run |
| **t_d 0.5 s** | **1.5** | **0.99** | **none** | not run |
| t_d 1.0 s | 2.0 | 1.21 | 2 + 3 members | not run |
| 5 s ramp | 2.7 | 1.08 | 2 + 3 members | not run |
| No shutdown | — | 1.53 | up to 11 members | not run |

### 6.2 R8 reconciled

- **Verified bound.**
  - MAT2 survives the governing pair losses with a shutdown impulse of **≤ 1.5 full-thrust seconds** and fails at 2.0 s.
  - The control is verified to 1.3 s. It sits 2-3 % above MAT2 at equal impulse, so its limit is likely just under 1.5 s; that is
    not run.
  - WSI-1.0 failed at 1.5 s (1.06, 2 new overloads), so MAT2 widens the margin.
- **FDA interface, not assumed.** The Fiji Drive initiative quotes about 1.40 full-thrust seconds (0.10 s burn-down lag). This study
  does not verify that figure: it is the drive owner's number, and no fast shutdown is credited beyond it. The structure states a
  requirement instead.
- **Interface requirement (R8).** After a structural damage trip the drive must deliver at most 1.5 full-thrust seconds of impulse.
  This covers detection, decision, command and burn-down. With a 2 s ramp it means detection-to-ramp-start ≤ 0.5 s.
  - Detection is a hard-wired structural trip: FBG strain and rail-pair break wires at the bypass stations, voted 2-of-3, routed
    direct to the drive's fast shutdown, not through GNC software.
  - Detection must finish within 0.2-0.3 s for the 1.2-1.3 s cases that both designs pass with margin.
- **Ramp limit.** Below about 1 s, the ramp itself excites the elastic modes. The shutdown peak elastic displacement with a 2 s ramp
  is 0.18-0.33 m on MAT2 and 0.19-0.22 m on the control. A ramp near 2 s is the reference; any faster ramp needs its own transient.
- **Residual risk.** A pair loss without shutdown overloads up to 11 members, which is progressive. So is a damage trip that takes
  longer than about 1.5 s. Both are residual risk that depends on the reliability of the drive shutdown (FDA), not on the structure.
  These risks stand alongside S-HUB, the datum cone and the R4 whole-node loss.

## 7. R3 fittings: stiffness and mass (RUN)

Method:
- Each fitting's compliance is taken from its own joints4 geometry and applied member by member to EA and EI.
- Lug: Huth's bolted-joint compliance for a pin in double shear.
- Flange: a preloaded ring pair in bearing.
- CFRP sleeve: an adhesive shear-lag spring.
- The method is a bound: end rotation is not modelled separately.

| Case | MAT2 λ / f1 | Control λ / f1 |
| --- | --- | --- |
| Rigid fittings | 2.81 / 0.129 | 2.91 / 0.106 |
| Uniform 10 % / 20 % allowance | 2.57 / 0.123 ; 2.29 / 0.117 | 2.62 / 0.101 ; 2.33 / 0.095 |
| **As sized by joints4 (mass-optimal, ~89 % lugs)** | **0.84 / 0.091** | **0.85 / 0.088** |
| All lugs | 0.62 / 0.064 | 0.63 / 0.059 |
| **All flanges (lug only where no flange fits)** | **2.86 / 0.110** | **1.98 / 0.102** |
| Flange wherever a lug adds > 10 % compliance | 2.86 / 0.110 | 1.99 / 0.102 |

- **Requirement R3-1.** Pinned clevis lugs are not acceptable on primary compression members. Their bearing compliance alone exceeds
  that of the tube (end share up to 0.99 on rail:14 and deck:15-v). Ends must be preloaded flange or bearing joints, with bonded and
  bolted stepped Ti sleeves on CFRP.
- **Requirement R3-2.** Groups whose bolt circle cannot hold a flange at their load need bespoke stiff ends (bearing cups, larger end
  radius or multi-bolt plates). Their compliance share is still 0.6-0.98 with the lug fallback.
  - MAT2 (13 groups): collar:14, cone, deck:15-b0, deck:15-t0, frame:14, keel:15, pickup, rail:14, ring, tie:08, tie:09, tie:12,
    trans:00.
  - Control (11 groups): the same less collar:14 and rail:14.
- **The control is the more fitting-sensitive design.** With flanges, MAT2 keeps λ 2.86 and f1 0.110, above the closure target. The
  control falls to λ 1.99 and f1 0.102: above the robustness floor (1.95 / 0.095) but below the closure target (2.2 / 0.105).
  - The softest control ends are on Al-Li frame:14, keel:15 and deck:15-t0.
  - This is a finding about the released WSI-1.1 structure. Once fittings are explicit it is only marginally robust, so the next
    structure promotion must carry explicit end stiffness (TODO A).
- **Thermal shear.** The worst +60 K Volkersen peak adhesive shear in the sleeves is 28.5 MPa on MAT2 and 25.8 MPa on the control,
  both on rail:14. That is at the top of film adhesives (about 20-30 MPa before fatigue knockdown), so a stepped or scarfed sleeve
  with bolts carrying the thermal share is required.

| R3 mass over the generic joint line (single fail-safe) | MAT2 | Control |
| --- | --- | --- |
| Mass-optimal (lugs, rejected) | +80.3 t | +90.1 t |
| **Flange where required (adopted)** | **+178.9 t** | **+192.1 t** |
| All split fail-safe (bound, not required) | +326.8 t | +337.7 t |

These include the sleeves (70.3 t MAT2, 90.7 t control).

## 8. R4, post-buckling and control

### 8.1 R4 distributed spine/deck transfer (RUN)

| Plane (node) | MAT2 transfer | Control transfer |
| --- | --- | --- |
| X 107.65 (954) | spine aft 14.0 MN, spine fwd 10.5 MN, SH-03 spokes 7 MN | 15.4 / 11.2 / 10.9 MN |
| X 109.25 (955) | spine aft 10.5 MN, SH-03 spokes 12 MN | 11.2 / 0 / 17.9 MN |

The load already splits between the two planes and the SH-03 spokes; there is no single 155 MN node.

| Loss | MAT2 | Control |
| --- | --- | --- |
| Whole node 954 (with or without the spokes) | CAT, λ 0.21 | CAT, λ 0.06 |
| Whole node 955 with spokes | no load path | no load path |
| Whole node 955, Phase III rule (spokes kept) | N, 2.89 | N, 2.91 |
| One half of a split fitting (either plane) | **N, 2.89** | **N, 2.91** |

- **Requirement R4-1.** Split fail-safe fittings at both planes, at about +0.1 t per node (joints4: single 101 kg, split 198 kg).
- Whole-node loss sits inside the S-HUB envelope (X 93.6-107.65 and its forward face) and belongs to the accepted residual-risk
  class.
- No third transfer station is needed.

### 8.2 Nonlinear post-buckling bound (RUN)

Method:
- The critical mode is imposed as a global bow, amplified by 1/(1 − p/λ) up to the ultimate factor p = 1.4.
- It is run on the nominal structure and on the knocked-down one (low E × 10 % joints).
- HM CFRP has little post-buckled reserve, so first bifurcation counts as failure. A corotational path was not built; this bounds
  what it could change.

| Bow | MAT2 nominal (λ 2.81) | MAT2 knocked down (λ 2.49) | Control nominal (λ 2.91) | Control knocked down (λ 2.51) |
| --- | --- | --- | --- | --- |
| L/1000, p 1.4 | 0.998, none fail | 0.996, none | 0.997, none | 0.969, none |
| L/500, p 1.4 | 1.158: collar:16, collar:17 | 1.14: collar:17 | 1.024: deck:15-t4, rail:02 | 1.006: rail:02 |

- No bifurcation below ultimate, so no post-buckling credit is needed or taken.
- **Requirement PB-1.** Global straightness ≤ L/1000 (0.35 m over the cage) as built and after thermal distortion.
  - Alternatively, MAT2 can strengthen collar:16-17. Their utilisation 1.158 at L/500 is the measure of the shortfall.

### 8.3 Control and rotor modes (dyn4, RUN)

- **Navigation IMU.**
  - At the nav plate (X 88.75) with a notch at 0.8 f1, MAT2 is stable at every tank state, including ζ 0.002 with a 3× delay. The
    control behaves the same.
  - A notch at 1.2 f1 is unstable on both at full tanks: on the control at nominal damping, on MAT2 at ζ 0.002.
  - The aft backup at X −80 is unstable at every state on both. The WSI-P08 requirement (no aft backup, 0.8 f1 notch) is unchanged.
- **Ring spin crossing.**
  - MAT2's higher f1 moves the 2× spin crossing (0.133 Hz) to full tanks, at burn start (mode separation 0.001). The response there
    is 1.42 mm, against 0.55 mm at half and 0.39 mm at empty.
  - The control crosses at half tanks (separation 0.034) with **17.5 mm**.
  - 1× response is 1.0-1.4 mm on MAT2 and 1.5-2.5 mm on the control.
  - The WSI-P10 requirement (ring balance tolerance, or a spin change at the crossing) is therefore lighter on MAT2.
- **Burn transients.**
  - With a 2 s ramp, the shutdown peak elastic displacement is 0.18 / 0.33 / 0.24 m on MAT2 (full / half / empty) and 0.22 / 0.19 /
    0.19 m on the control.
  - Start-up gives the static thrust deflection without overshoot: 1.98 / 2.00 / 1.27 m on MAT2 and 2.35 / 2.43 / 1.66 m on the
    control.
  - The C-01 profile (fault shutdown about 2 s, start-up about 30 s) holds for both.

## 9. Luna Yard HM-CFRP supply, manufacture and qualification plan

**Status of this whole section: PLAN.** No coupon, element, cassette or assembly test has been performed, bought or simulated as a
test. The MAT2 sizing allowables stay PROTOTYPE until the ladder below meets its exit criteria:
- CFRP-HM tube E 260 GPa;
- compression 450 MPa B-basis notched;
- shell knockdown 0.33;
- Ti/CFRP adhesive 12 MPa design shear.

This plan reconciles with the WSI industrial draft (`wsi-mat2` 6c392f9, INDUSTRIAL.md). The released WSI-1.1 already flies 180 t of
CFRP-HM rails, so the ladder is needed in any case; MAT2 extends it to the deck, collar and keel.

### 9.1 What has to be supplied (MAT2 on WSI-1.1)

| Item | Quantity | Basis |
| --- | --- | --- |
| CFRP-HM in members | ≈ 608 t (deck 242, collar 188, rail 153, keel 25) | FE member mass, `P4_MAT2_WSI11h_byp` (INDUSTRIAL.md: 610-630 t from geometry) |
| Fibre in the laminate | ≈ 370-420 t | V_f 0.60 |
| Fibre to procure | **550-750 t** | buy-to-fly 1.5-2.0 (scrap, trim, test articles, spares) |
| Tubes / distinct sections | 1,894 / 49 | D 0.18-1.50 m, L up to 29 m (collar), walls 2-82 mm |
| CFRP-to-Ti transitions | ≈ 3,800 | two per tube; R3-1/R3-2 make them flange or bearing ends (section 7) |
| R3 fitting and sleeve mass | +178.9 t over the generic line | section 7 |

### 9.2 Supply route (recommendation)

1. **Earth-made M55J-class PAN fibre, imported as tow or prepreg, plus resin (C).**
   - Published UD M55J laminates reach about 890-950 MPa in compression (Toray and cyanate-ester prepreg datasheets, LIT). The
     450 MPa design value therefore carries notch, impact and environment knockdowns, not a property gap.
   - 550-750 t is a large share of a niche grade. That is an allocation and contract problem, not physics: A if delivered in one
     year, C over 3-5 years.
2. **No lunar carbon, and no in-space graphitisation in Track R (C).**
   - Regolith carbon is about 100 ppm, so tonne batches would need about 10^7 t of regolith processed.
   - HM graphitisation needs more than 2,500 °C in an inert atmosphere.
   - An orbital fibre line from imported precursor is a Track F option only (F) and is not needed for closure.
3. **Luna Yard winds, cures, machines the metal ends and assembles (A).**
   - The long members (123 over 15 m) are filament wound and the shaped ones laid by AFP; both are mature on Earth (C), and the A is
     doing them in vacuum and low g.
   - Cyanate ester cures out of autoclave in vacuum ovens (C process, A location).
   - Ti ends are made by DED + HIP and machined (A).
4. **Metals are lunar (A).** Aluminium comes from the highlands; Al-Li 2195 needs about 3 t of imported lithium. CFRP is the one
   imported structural material.

### 9.3 Qualification ladder (coupon → element → cassette → assembly)

The numbers are planning values (PROTOTYPE). Each level fixes the allowables the next one uses, and analysis may not skip a level.

| Level | Articles | Purpose | Key tests | Exit criterion |
| --- | --- | --- | --- | --- |
| 1 Coupon | ~3,000-5,000 (fibre lots × environments × lay-ups) | statistical allowables, lot variability | UD and laminate tension and compression (CLC), in-plane shear, **CAI after barely visible impact damage**, CTE, outgassing (ASTM E595), thermal-cycled sets, **radiation-aged sets** (9.4) | Fc ≥ 450 MPa B-basis after CAI, cycling and ageing; CTE within the sizing band |
| 2 Sub-element | ~300 | thick sections up to 82 mm, ply drops, porosity, vacuum cure | thick-section compression, interlaminar shear, CT porosity, fatigue | knockdowns for thickness and porosity |
| 3 Element | ~60-100 | tube shell and column buckling; Ti sleeves and flange ends | 0.3-0.6 m tubes to failure (r/t 20-90); sleeve pull-off and fatigue at +60 K; **flange-end axial and rotational stiffness** | shell knockdown ≥ 0.33; sleeve ≥ 1.5 × limit; **end compliance share ≤ 10 % (R3-1/R3-2)**; adhesive peak ≤ the qualified allowable at the 28.5 MPa case |
| 4 Cassette | ~8-12 full scale (each rail type, deck and collar typicals, the 13 R3-2 ends) | 4 m rail cassette and a 6-18 m deck tube with both Ti ends | ultimate compression 3-6 MN after BVID, thermal-vacuum cycling, **robotic install and removal**, FBG baseline, modal tap | ultimate ≥ 1.5 × limit after BVID; repeatable install; measured stiffness within 5 % of FE |
| 5 Assembly | 1-2 bays (frame node, rails, diagonals, bypass zone) | load sharing, fitting slip, pair-loss redistribution | statically indeterminate bay under the damaged load case; jury-strut unloading; modal test against FE | damaged stiffness within 10 % of FE; no progressive failure; repair demonstrated |

- **Basis.** The sweep finds no CFRP family whose single loss is catastrophic: rails act in pairs and the deck and collar are
  redundant. B-basis is therefore the planning basis for CFRP. A-basis applies to the single-load-path Ti parts: the R4 junction
  fittings, the pickups and the 13 R3-2 ends.
- **Facilities.**
  - Levels 1-3: existing Earth test houses (C).
  - Level 4: a 10 MN-class compression frame for 4-18 m articles (C on Earth); the yard repeats the acceptance tests.
  - Level 5: a strongback test at the yard, the first structural assembly test in 1/6 g.

### 9.4 Radiation

- **Contemporary data (C/LIT).**
  - Deep-space GCR is about 0.3-0.5 Gy per year, negligible for the matrix.
  - Cyanate-ester systems keep most of their shear strength to very high doses: fusion-magnet insulation lost about 23 % of apparent
    shear strength after 124 MGy of neutron plus gamma, and performs well after 10 MGy of gamma.
  - Interlaminar (matrix-fibre) properties are the sensitive ones, and mixed neutron fields need a correction to gamma-equivalent
    testing.
- **Wayfarer dependency (OPEN, not invented here).** The drive neutron and gamma dose at the aft rails, keel and pickups behind the
  shadow shield is unknown. It belongs to the shield and propulsion owners (FDA).
  - The coupon programme therefore ages sets at 10^5, 10^7 and 10^8 Gy gamma-equivalent, plus a neutron set.
  - The result becomes an **interface requirement on the shield: cage dose ≤ the dose at which the aged CAI B-basis still meets
    450 MPa.**

### 9.5 Joints

- Per R3-1/R3-2, compression ends are preloaded flange or bearing joints, made as bonded and bolted stepped Ti sleeves, with bespoke
  ends on 13 groups. Pinned lugs are rejected on CFRP compression members.
- The +60 K peak adhesive shear (28.5 MPa on rail:14) is at the limit of film adhesives. Sleeves need a stepped or scarfed geometry
  with a low-modulus layer and bolts carrying the thermal share, or a CTE-graded transition.
  - Levels 3 and 4 qualify this under thermal-vacuum cycling to the service cycle count.
  - The cycle count per zone is OPEN; it needs the burn and shadow thermal history.
- Bolt preload must exceed the bending-tension separation load at limit, after relaxation and cycling, so the joints stay closed and
  stiff. This is verified at level 3 and monitored by FBG in service.

### 9.6 Robotic inspection and repair

- **In service (C techniques, A automation):**
  - FBG strain at every cassette end and along each rail;
  - acoustic emission on CFRP members;
  - robotic ultrasonic C-scan of the sleeves from the maintenance lanes;
  - the same FBG chain feeds the R8 structural trip (6.2).
- **Repair in coast (A).**
  1. A jury strut clamps the neighbouring frame nodes.
  2. The robot unbolts the flange pairs and removes the cassette (about 0.65 t) radially.
  3. It fits a spare and torques it to preload.
  4. An FBG baseline and a modal tap check the repair against the FE.
- **Access limit (unchanged).** The inner faces of the paired rails (1.5 m apart) cannot be reached. Level 4 or 5 must demonstrate
  outboard-only removal; otherwise the pairs need re-spacing in a later structural change, which is not proposed here.
- **Spares.** One cassette per rail type per sector. Not yet sized or booked (section 10).

### 9.7 If qualification falls short

| Shortfall | Consequence | Fallback |
| --- | --- | --- |
| CAI B-basis < 450 MPa (down to about 350) | rails lose about 20 % of their strength margin; they are stiffness-sized, so mass grows < 5 % (LIT bound, Phase IV.6) | re-size at the measured allowable |
| Flange-end stiffness above the 10 % share | λ and f1 fall (section 7) | thicker flanges and sleeves; otherwise MAT2-AL |
| Dose above the aged allowable | matrix-governed properties fall | more shield or Al/PE skins (shield owner) |
| Sleeve fatigue at the cycle count | joint life limit | CTE-graded transitions; **MAT2-AL** (Al-Li rails, CFRP deck, collar and keel) |

## 10. Mass ledger, each mass counted once

| Row | Owner | MAT2 | Control | Note |
| --- | --- | --- | --- | --- |
| Structure line: FE members (SH-01..10 inside, 25.6 t) + generic joints | PSA closure | 1,451.7 t | 1,758.8 t | replaces WSI's separate SH-01..10 row (27.7 t), which must not be added on top |
| R3 explicit fittings and sleeves over the generic joints (flange where required) | PSA R3 | +178.9 t | +192.1 t | replaces the +110 t booked so far |
| R4 split fittings at X 107.65 / 109.25 | PSA R4 | +0.2 t | +0.2 t | 2 nodes × about 0.1 t |
| SH-03 bulkhead path | WSI shelter row | +10.4 t | +10.4 t | a massless stand-in in the FE, so not inside the line |
| R9-A crushable stops | WSI spine row | +2.5 t | +2.5 t | 144 units, PROTOTYPE |
| R9-C spine module joints | PSA estimate | +4 t | +4 t | 8-12 flange pairs |
| R9-D hub spine sleeve | WSI hub-services row | +2.25 t | +2.25 t | 1.5-3 t; an extension over the datum cone (R9-2) is not sized |
| Repair spares (one cassette per rail type per sector, jury struts) | not yet owned | unsized | unsized | MAT2 spares are imported CFRP |
| **Complete known structure** | | **≈ 1,650 t** | **≈ 1,970 t** | **MAT2 −320 t** |

- **Against the WSI-1.1 ledger.** WSI books 1,764.3 (it2 line) + 110 (R3) + 27.7 (SH) + 10.4 + 2.5 + 2.25 = 1,917 t. On the same
  materials, this study's explicit accounting gives 1,970 t.
  - The +53 t difference is R3 (+82.1 t), R9-C (+4 t) and R4 (+0.2 t), less the SH row (−27.7 t, inside the hardened line) and the
    line change it2 → it3 hardened (−5.5 t).
  - This is a finding for the next structure promotion (TODO A). The released WSI-1.1 is not changed.
- **Phase IV comparison.** Phase IV estimated MAT2 at −226 t (byp4, R3 equal on both). On the hardened like-for-like closures with
  explicit R3, the difference is −320 t.

## 11. Interface requirements raised or confirmed

| ID | Requirement | To |
| --- | --- | --- |
| R8-1 | Damage-trip shutdown impulse ≤ 1.5 full-thrust seconds (MAT2; control verified to 1.3); detection-to-ramp ≤ 0.5 s at a 2 s ramp; hard-wired 2-of-3 structural trip | FDA, GNC |
| R8-2 | Ramp shorter than about 1 s only with its own transient check | FDA |
| R3-1 | Flange or bearing ends on all primary compression members; no pinned lugs on CFRP | structure, yard |
| R3-2 | Bespoke stiff ends on the 13 (MAT2) / 11 (control) groups; end compliance share ≤ 10 % | structure, qualification |
| R4-1 | Split fail-safe fittings at X 107.65 and 109.25 | structure |
| PB-1 | Global straightness ≤ L/1000 (0.35 m) as built and in service; otherwise strengthen collar:16-17 (MAT2) | yard, thermal |
| R9-1 | S-AFT survivable envelope restated as on-axis ≤ 3.5 m verified (< 4.4 m geometric) | WSI R9 record |
| R9-2 | Datum cone X 88.8-93.6: extend the R9-D sleeve or record it as residual risk (owner) | owner, WSI |
| RAD-1 | Cage dose ≤ the dose at which aged CAI B-basis meets 450 MPa | shield, FDA |
| GNC | Nav-plate IMU with a 0.8 f1 notch; no aft backup; ring-spin crossing at full tanks on MAT2 (1.4 mm) | GNC (WSI-P08/P10) |

## 12. Verified, bounded, open

| | Status |
| --- | --- |
| Identical-snapshot comparison, sweep, transients to 2.7 s, R9 S3-S5, stops, slide travel, R3 stiffness and mass, R4, post-buckling bound, dyn4 | **Verified (RUN)** on beam FE with PROTOTYPE allowables |
| Post-buckling | **Bounded**: second-order, no corotational path; no bifurcation below ultimate at L/1000 |
| End rotation of fittings | **Bounded**: the same factor is applied to EI as to EA |
| Control transients beyond 1.3 s; control slide travel on it3 | **Not run** (MAT2 is the candidate; it2 reference 54.0 mm) |
| Drive shutdown impulse | **OPEN, FDA**: 1.40 s quoted by FDA, not verified here; structure requirement R8-1 |
| Cage radiation dose, thermal cycle count | **OPEN**: shield, propulsion and thermal owners |
| HM-CFRP allowables, sleeve fatigue, robotic repair | **PLAN** (section 9); no test performed |
| Repair spares mass | **Unsized** |

## 13. Recommended next candidate

**MAT2-F**, i.e. MAT2 on WSI-1.1 with:
- the requirements R3-1, R3-2, R4-1 and PB-1;
- the datum-cone decision R9-2;
- the R8-1 interface agreed with FDA.

It carries 1,650 t of known structure (−320 t like for like), λ 2.86 and f1 0.110 Hz with explicit fittings, and damage tolerance
equal or better than the current materials. The next structural step is to re-close it with explicit end stiffness inside the sizing
loop (the 13 bespoke ends sized, not just booked) and to size the spares.

**MAT2-AL** is the fallback if sleeve fatigue or CAI fails at levels 1-3: Al-Li rails with CFRP deck, collar and keel. It is not
computed here.

A WSI re-convergence around MAT2 (WSI-1.2m) remains a separate decision and is not opened by this study.
