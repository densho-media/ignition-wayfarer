# Structural follow-through 2: hardened record vs production (issue #22)

Model base: main d5869fd (FDA release, #21). Record: PSA `P4_WSI11i2h_byp@56bcb3c` (PSA 23b015f), the WSI-1.1 structural
verification. Tools: the archived PSA Phase IV FE (d6c7861), unchanged, run on the hardening exactly as production draws it
(`scripts/_prod_fe.py`). All analysis is at the released operating thrust 21.77 MN on the WSI-1.1 it2 body snapshot unless named.
Evidence class: numerical verification (beam FE, PROTOTYPE allowables). No physical qualification is claimed.

## 1. Did #21 resolve or supersede it?

No. The FDA release changed the drive district, the radiator planform (R3 chamfer) and the cluster; it did not touch the primary
structure: `wsi_1_0_structure.json` and `structure_hardening.toml` are unchanged since WSI-1.1 (d4fbf6e), apart from the WSI-1.1 frame
shift of the hardening entries. The documented SH-03 limitation therefore still applied to production on d5869fd.

## 2. Exact difference (`results/diff_main.json`, `diff_branch.json`)

Production's base list is the PSA it2 package node for node and section for section. Production applies the same
`hardened_members` (SH-01..10) that PSA applied to build the record, so the topology is the same; the record differs only in sections:

| Group | Production (d5869fd) | Record | Δ mass |
| --- | --- | --- | --- |
| collar:18 / 19 / 20 (SH-03 farm-collar fix) | r 0.118 / 0.099 / 0.108 m | r × 1.5: 0.178 / 0.148 / 0.162 m | +2.22 t |
| SH-03 ring frames (2 × 24) | t 30 mm (first order) | t 39.9 mm | +2.32 t |
| deck:15-b4 | t 4.43 mm | t 4.70 mm | +0.49 t |
| frame:16 | t 2.38 mm | t 3.19 mm | +0.20 t |
| diag:16 spans landed on the portals (PSA diag:16-hp) | t 2.17 mm | t 3.68 mm | +0.04 t |
| keel:17 spans landed on the SH-04 portal (PSA keel:17-hp) | t 2.87 mm | t 3.13 mm (production 3.22 mm, below) | +0.003 t |

Remaining differences are representation only and are carried the same way in both: PSA keeps the spine beam through the crew trunk
(production draws it as `Structural_Spine` with the trunk bore cut), models the SH-01 inner frame as three links and the SH-03 shelter
bulkheads as massless spokes (production: WSI ledger row, 10.4 t), and keeps SH-02 cut ends on their old joints as rigid offsets
(production: annular Ti collars). The crew-route clip (`architecture_parts.route_clip`) cuts no member after the hardening.

## 3. Change (this branch)

`structure_hardening.toml` carries the record's sections as `[[resize]]` entries (SH-R1..R7, applied last in
`architecture.hardened_members`) and the SH-03 ring wall. One deliberate deviation: on the production frame shift (-33.2438 m, 2.6 mm
from PSA's WSI-1.0 shift plus 7.027 m) the keel:17 portal spans reach shell utilisation 1.004, so their wall is +3 % (3.22 mm).
Drawn structure +5.3 t. The member export (`wsi_1_0_structure.json`) keeps its PSA provenance unchanged.

## 4. Verification of the drawn structure (`results/verify_<case>.json`)

| Case | λ min (all states) | f1 full / empty (Hz) | Max utilisation | Bypass λ_dmg (X -55 / +1 / +57) | Handoff checks |
| --- | --- | --- | --- | --- | --- |
| main as drawn (d5869fd) | **1.86** (full) | 0.106 / – | not run | not run | – |
| **this branch** | **2.97** | **0.106 / 0.158** | **0.97 (rail:02)** | **1.75 / 1.50 / 1.54**, 0 overloads in 23 events | **5 / 5 pass** |
| record (PSA) | 2.97–3.19 | 0.106 / 0.158 | 1.00 | 1.75 / 1.50 / 1.53 | 5 / 5 |

Targets: λ ≥ 2.2, f1 ≥ 0.105 Hz, utilisation ≤ 1 (ultimate, with DLF, engine-out, TVC and ACS cases), λ_dmg ≥ 1.35. The branch meets
every one on the production geometry; main as drawn fails the robust λ target (the collar mode SH-03 excites). The pipeline inspection
(rotor sweep, shield shadow, casing sleeves, crew passages, MRU lanes) passes on the branch.

## 5. FDA successor (screening; mass placement estimated)

The released FDA production configuration replaces the 250 t drive package with the 1,100 t district and adds non-geometric ledger
rows. Two screening cases on the branch structure, still at 21.77 MN:

| Case | Departure (FE) | λ min | f1 full / empty (Hz) | Max utilisation | Strength-limited thrust |
| --- | --- | --- | --- | --- | --- |
| S1: district (1,100 t, CG 13.8 m aft of the pickups, 4 engines on 24 m pitch) | 15,426 t | 3.87 | **0.095** / 0.105 | 0.90 (pickup) | 24.1 MN |
| S2: S1 + FORTRESS 1,062 t (mass only), HOT upgrade 493 t, surge injection 50 t | 17,030 t | 4.03 | **0.091** / 0.103 | 0.93 (pickup) | 23.5 MN |

S2's mass-placement check misses by 0.11 m CG / 3 % inertia because the screening FORTRESS row is a line mass; the structural results
are unaffected at that level. Branch structure alone (WSI-1.1 masses): strength-limited thrust 22.5 MN (rail:02), robust-λ limit 29.4 MN.

## 6. Requirements that stay open (not solved here)

1. **SR-22-1 Thrust above the verified point.** The structure is verified at 21.77 MN only (strength limit 22.5 MN; 23.5-24.1 MN with
   the district). FDA's FICTIONAL_PRODUCTION rating is 46.1 MN plain thrust (0.25 g) and 277 MN at 1.5 g. Any flight above ~22 MN needs
   Fortress-F (XR-1, conditionally qualified research) or a re-sized structure; until then the production rating is a fiction-track
   capability without a verified load path. The hard-wired structural trip (R8-1) must enforce it.
2. **SR-22-2 First mode with the Fiji district.** f1 falls to 0.091-0.095 Hz at full tanks (target 0.105). Needs either stiffening on a
   WSI re-closure with the FDA mass snapshot, or a lower TVC/IMU notch (R5: 0.8 f1 ≈ 0.073-0.076 Hz) agreed with GNC. Screening only:
   the district CG and inertia are estimated, not WSI-placed.
3. **SR-22-3 Thrust pickups with the district.** Pickups govern at 0.90-0.93 with the heavier district (0.93 on WSI-1.1): the cradle /
   pickup interface must be re-sized against the FDA engine loads before any higher rating.
4. **Explicit fittings (#20).** The record and this branch use generic joints. With explicit flange ends the current-material structure
   falls to λ 1.99 / f1 0.102 Hz and R3 costs +192 t, not the +110 t booked: the next structure promotion carries end stiffness.
5. R4 junction, post-buckling (bow ≤ L/1000), repair spares, cage dose and the S-HUB residual risk stay as recorded (#20, R9).

## 7. Mass ledger

| | t |
| --- | --- |
| WSI-1.1 booked structure (it2 line 1,764.3 + SH-01..10 27.7 + SH-03 path 10.4) | 1,802.4 |
| Record line (members 1,651.0 + joints 105.5, SH inside) | 1,756.5 |
| Branch drawn members (record + keel:17 +3 %) | 1,651.0 + 0.003 |
| R3 explicit fittings: booked / with flange ends (#20) | 110 / 192 |

The booked line bounds the record by 45.9 t, so this change needs no ledger row. The R3 shortfall (+82 t) leaves the known structure
about 53 t light at the WSI-1.1 point (#20); it is not corrected here because it changes the released departure mass and belongs to the
next structure promotion.

## 8. Not done

No MAT2 adoption, no change to propulsion, mission envelope, WSI ledger or operating point, no WSI/PSA re-closure, no canon or Drive.
