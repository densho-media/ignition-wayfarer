# Structural follow-through 3: propulsion-informed MAT2 integration decision (issue #23)

Model base: main 3335d32. Propulsion inputs: the accepted FDA release (#21, main d5869fd), `data/architecture/fiji_crown.json`
(inputs_hash 3940e6e3b638701d), configuration FICTIONAL_PRODUCTION: 1,100 t Distributed Fiji Crown, 0.25 g departure sizing, 46.1 MN
plain rating, 18,811 t departure on fixed WSI-1.1 tanks, four-burn full return 0.01570 c, controlled shutdown 0.10 s burn-down + 1.4 s
ramp, 0.05 s diagonal partner trip. Structure evidence reused: #20 (lab/studies/mat2-evidence, MAT2 and control closures, once-counted
ledger, qualification plan) and #22 (lab/studies/hardening-reconcile, production draws the hardened record; FDA screening S1/S2).
Tools: the archived PSA Phase IV FE (d6c7861) and the FDA Phase VI ship model (fda6.py), both unchanged.

Evidence classes used below: **release reference** (released, built and checked: WSI-1.1 hardened structure as drawn, FDA
FICTIONAL_PRODUCTION), **numerical research** (beam FE with PROTOTYPE allowables, rocket-equation ship sizing; not engineering proof) and
**physical qualification** (none exists for MAT2 or for the current-material structure; the Luna Yard ladder of #20 is a plan only).

## 1. Answer

- **MAT2-F is worth promoting, as a mass lever, at the structural rating that is actually verified.** On the FDA basis it removes
  267 t of structure from the released ledger (320 t against the corrected current-material structure). At the released tanks this lifts
  the four-burn full return from 0.01570 c to **0.01607 c**: MAT2-F alone closes the 0.016 c reference mission, with 52 t of dry-mass
  margin, without the ve (FT-P3-06 +0.45 Mm/s) or FORTRESS (≤ 734 t) advances the FDA release names. Flown to the released mission
  instead, the lighter ship departs **874 t lighter** (×3.27 on the structure saving).
- **It does not change the open structural limits of the FDA configuration.** With the Fiji district both structures carry only
  23.5-24 MN in strength (FDA rating 46.1 MN), and both lose the 0.105 Hz first-mode target (0.091 / 0.094 Hz). MAT2's stiffness gain
  (0.129 vs 0.106 Hz on WSI-1.1 masses) disappears under the district mass. If the WSI primary structure alone had to carry 46.1 MN,
  MAT2 needs more re-sizing than the current materials (first order +311 t vs +129 t) and its net saving shrinks to about 138 t.
- **R8 and R9 are compatible at the structural rating, not at the FDA rating.** The FDA shutdown (1.0 full-thrust s) passes the damaged
  transients with margin on both designs; the R9-A stops reach their 502 kN case at 0.234 g on either design, just below the 0.25 g economy
  rating.
- **Recommendation for the owner (section 10):** adopt MAT2-F as the next structure configuration candidate (option B), promoted in its
  own protected goal at the released 21.8 MN structural rating, with the fittings, ledger correction and interface requirements below;
  keep the thrust-rating and first-mode problems (SR-22-1/2) as separate decisions, because MAT2 neither solves nor worsens them at the
  verified rating.

## 2. Inputs and the dependency check

| Input | Source | State |
| --- | --- | --- |
| Thrust histories, envelopes, modes | `fiji_crown.json` operations (economy 0.25 g 46.1 MN; ordinary 0.5 g; performance 1.5 g 6 h; surge 3 g 1 h; emergency 10 g 60 s) | released, FICTIONAL operating specification, "not analysed dynamically" |
| Shutdown | controlled shutdown: burn-down 0.10 s, thrust ramp 1.4 s; failed-engine isolation with a 0.05 s diagonal partner trip | released FICTIONAL spec |
| Mass and thermal | district 1,100 t (four engines, hub, cradles), FORTRESS 1,061.5 t, HOT upgrade 493.4 t (2,400 K, FT-15), surge 50 t | released |
| Interfaces | engines on a 24 m pitch on the four nozzle pickups; R3 chamfer; FORTRESS owns the braced core (FX-S8) | released |
| Structure | #20 closures P4_MAT2_WSI11h_byp (it3) and P4_WSI11i2h_byp (record, it2; production since #22) | numerical research |

Every required propulsion input exists as an accepted release, so the goal did not stop on a dependency. The FDA dynamics ("flexible-body
dynamics of cradle, thrust ring and braced core", pair-trip transient) are an FDA research item and are not redone here.

## 3. Structure, counted once (#20 section 10)

| Row | Released ledger (booked) | CUR-F | MAT2-F |
| --- | --- | --- | --- |
| Structure line (FE members + generic joints; SH-01..10 inside) | 1,764.3 (it2) + SH 27.7 | 1,758.8 | 1,451.7 |
| R3 explicit fittings over the generic joints | 110.0 | 192.1 | 178.9 |
| R4 split fittings, SH-03 path, R9-A, R9-C, R9-D | 15.15 (no R4, R9-C) | 19.35 | 19.35 |
| **Known structure** | **1,917.1 t** | **1,970.3 t (+53.2)** | **1,649.9 t (−267.2)** |

CUR-F is the structure production would have to carry with explicit fittings; the released ledger is 53 t light on its own materials
(#20). MAT2-F is MAT2 with the same explicit fittings. Repair spares stay unsized for both.

## 4. Both structures under the FDA masses (`results/fe_*.json`)

Same substitution as #22 on each closure's own snapshot (it3 carries 55 t more tank inventory than it2, 0.3 %): S0 WSI-1.1 masses,
S1 + the 1,100 t district, S2 + FORTRESS (mass only, no stiffness credit), HOT upgrade and surge injection (the 18,811 t ship).
Released operating thrust 21.77 MN; targets λ ≥ 2.2, f1 ≥ 0.105 Hz, utilisation ≤ 1.

| Design / case | λ min | f1 full (Hz) | Max utilisation (governing) | Strength limit (MN) | Robust-λ limit (MN) | At 46.1 MN: utilisation / λ | First-order re-size to 46.1 MN |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CUR S0 | 2.97 | 0.106 | 0.99 (keel:17) | 21.9 | 29.3 | 2.10 / 1.40 | +245 t |
| CUR S1 | 3.50 | **0.095** | 0.90 (pickup) | 24.1 | 34.6 | 1.91 / 1.65 | +147 t |
| CUR S2 | 3.79 | **0.091** | 0.93 (pickup) | 23.5 | 37.5 | 1.96 / 1.79 | +129 t |
| MAT2 S0 | 2.81 | 0.129 | 1.00 (collar:14) | 21.8 | 27.8 | 2.12 / 1.33 | +464 t |
| MAT2 S1 | 2.96 | **0.096** | 0.93 (collar:14) | 23.3 | 29.3 | 1.98 / 1.40 | +363 t |
| MAT2 S2 | 3.23 | **0.094** | 0.91 (pickup) | 24.0 | 32.0 | 1.93 / 1.52 | +311 t |

- CUR S2 reproduces #22's production run (f1 0.091, pickups 0.93, 23.5 MN); λ is 3.79 here against 4.03 on the production frame
  (PSA hardening frame, keel:17 3 % thinner). Mass placement misses by 0.11 m CG / 3 % inertia in S2 only, as in #22 (FORTRESS as a line
  mass); the structural results are not sensitive at that level.
- **First mode (SR-22-2):** the district puts 850 t more on the aft thrust structure, and the first mode becomes a district mode. MAT2
  gains at most 0.002 Hz there. Neither design meets 0.105 Hz; both need either aft stiffening in a re-closure with the FDA mass
  snapshot or the GNC notch at 0.8 f1 (0.073-0.075 Hz) that #20 showed stable on the nav plate.
- **Strength and stability above the rating (SR-22-1):** both structures are sized to their own utilisation ≈ 1 at 21.8 MN. At 46.1 MN
  both are near twice over strength, and both fall below λ 2.2 (MAT2 further: 1.52 vs 1.79). The first-order re-size (area × utilisation,
  axial; buckling-governed groups need more, stiffness for λ not included) is MAT2 +311 t (collar:14 dominates, 147 t), CUR +129 t
  (spine, pickups). MAT2 is the tighter-sized structure, so a higher rating costs it more. This only bounds the problem: the FDA ledger
  books FORTRESS-F for loads above the WSI rating, and FORTRESS is conditionally qualified research with no stiffness credit here.

## 5. Coupled mass, propellant, tankage and thermal trade (`results/mission_trade.json`)

FDA Phase VI ship model, reproduced to 0.0 t and 0 c at the released point. At 0.25 g departure sizing, thrust, fusion power, HOT and
FORTRESS follow the departure mass; the district stays 1,100 t; tankage scales at the WSI ratio (0.138 t per t of propellant).

| Design | ΔStructure vs released | Fixed tanks: Δdeparture / four-burn | Same mission (0.01570 c): Δdeparture / Δpropellant | Propellant to close 0.016 c / departure |
| --- | --- | --- | --- | --- |
| Released ledger | 0 | 0 / 0.01570 c | 0 / 0 | +410 t / 19,305 t |
| CUR-F (ledger corrected) | +53.2 t | +56 t / 0.01563 c | +174 t / +97 t | +511 t / 19,484 t |
| **MAT2-F** | **−267.2 t** | **−283 t / 0.01607 c** | **−874 t / −490 t** | **−99 t / 18,408 t** |
| MAT2-F + FORTRESS MAT2 core | −267.2 t (core −106 t) | −390 t / 0.01622 c | −1,189 t / −666 t | −287 t / 18,077 t |
| CUR-F re-sized to 46.1 MN (first order) | +182.1 t | +193 t / 0.01546 c | +596 t / +334 t | +757 t / 19,917 t |
| MAT2-F re-sized to 46.1 MN (first order) | +44.2 t | +47 t / 0.01564 c | +145 t / +81 t | +494 t / 19,453 t |

- **Actual departure benefit.** Against the corrected current structure, MAT2-F is −320 t of structure, −339 t at the released tanks, and
  −1,048 t at the same mission. The first-order "−820 t" of PSA is not used; the converged value at this configuration is −874 t against
  the released ledger, with the drive allocation fixed (the FDA §9 ×4.5 also re-sized the drive).
- **Closure.** At the released tanks the ship closes 0.016 c when its dry mass falls by 215.1 t. MAT2-F gives 267.2 t: margin 52 t, which
  is less than the unsized repair spares could take. The 0.016 c closure therefore depends on the spares staying under about 50 t of
  imported CFRP, or on the FORTRESS MAT2 core (another 106 t).
- **Thermal.** HOT demand falls with thrust (2,219 K vs 2,227 K needed; FT-15 stays at 2,400 K, the 493 t HOT upgrade is unchanged).
  Fusion power at 0.25 g falls 1.5 % with MAT2-F (45.4 vs 46.1 MN). No thermal row changes sign.
- **Tankage and geometry.** The fixed-tank rows change nothing in the released geometry. The same-mission rows shrink the farm (tankage
  −68 t); they are geometry trades for a later WSI re-convergence, not proposals for the released ship.

## 6. R8: damaged shutdown under the FDA configuration (`results/r8_fda.json`)

Archived transient4 (Newmark, full free-free FE), the four governing pair-loss events of #20, FDA S2 masses at 21.77 MN.

| Case | Full-thrust s | CUR peak dynamic utilisation | MAT2 | Newly overloaded |
| --- | --- | --- | --- | --- |
| FDA shutdown: 0.2 s detection + 0.10 s burn-down + 1.4 s ramp | 1.0 | 0.60 / 0.42 / 0.52 / 0.45 | 0.61 / 0.43 / 0.56 / 0.44 | none |
| R8-1 bound: 0.5 s + 2.0 s ramp | 1.5 | 0.67 / 0.50 / 0.61 / 0.53 | 0.67 / 0.49 / 0.61 / 0.49 | none |

- The FDA shutdown meets R8-1 (≤ 1.5 full-thrust s) on both designs, and the 1.4 s ramp does not excite the elastic modes beyond the
  2 s reference (lower peaks at lower impulse).
- The heavier FDA ship accelerates less at the same thrust, so the margins are larger than on WSI-1.1 (#20: 0.99 at 1.5 s for MAT2).
- **At the 46.1 MN rating** the same events scale to 1.3-1.4 (linear in thrust): R8 holds only up to about 32 MN dynamically, and the
  intact strength limit (23.5-24 MN) governs first. R8-1's hard-wired 2-of-3 structural trip is therefore also the enforcement point of the
  structural rating (SR-22-1).
- The 0.05 s partner trip leaves at most 0.05 s of three-engine thrust; the engine-out cases are already inside the utilisation envelope.

## 7. R9: Momentum Spine stops and slide (`results/r9_fda.json`)

The spine, ties and stops are the same on both designs, so R9 does not discriminate between them.

- **Stops (OD2, 502 kN case).** #20's 7-298 kN are the rate-lock case (2 m a; the gap recovers as zero). The worst freed piece (109 t at
  X 90.75, 45 stations) reaches 502 kN at **0.234 g**. FDA ship at the structural rating 0.118 g: 253 kN, pass. FDA economy 0.25 g: 536 kN,
  **7 % over**. 0.5 / 1.5 / 3 / 10 g: 1.1 / 3.2 / 6.4 / 21 MN, far over. A rigid stop with a gap is worse (8.0 MN at 0.25 g, 0.05 m).
- **Slide travel.** Linear in thrust: 52 mm at 21.8 MN, 111 mm at 46.1 MN, inside the 238 mm tie budget and the 0.30 m gap.
- **OD1 (S-HUB residual risk) and R9-2 (datum cone)** are unchanged by the propulsion: the district hangs on the thrust structure aft of
  the spine. R9-2 stays an open owner question from #20.
- New requirement **R9-3:** the stop case is set by the highest sustained acceleration the structure is rated for; at the 0.25 g economy
  rating it becomes ≥ 540 kN per freed piece (rate lock), and the high-g FDA modes need the FORTRESS load path, not the spine stops.

## 8. Materials, qualification, safety and risks

| Item | MAT2-F | CUR-F |
| --- | --- | --- |
| Material | CFRP-HM rail, deck, collar, keel; Al-Li/Ti elsewhere | CFRP-HM rail; Al-Li 2195 deck, collar, keel; Ti nodes |
| Supply | 550-750 t imported M55J-class fibre, Luna Yard winding/AFP, vacuum cure (#20 section 9) | established alloys; rails already CFRP-HM |
| Qualification | coupon → element → cassette → assembly ladder, CAI, radiation-aged sets, sleeve fatigue: **PLAN only** | rails need the same CFRP-HM qualification; alloys established |
| Damage tolerance (#20 sweep) | 17 N / 17 R / 10 C / 0 S-O / 2 CAT | 11 N / 23 R / 10 C / 0 S-O / 2 CAT |
| Fallback | MAT2-AL (Al-Li rails) if sleeve fatigue or CAI fails | — |

Unresolved risks, both designs unless named: the structural rating above ~23.5 MN (SR-22-1); f1 with the district (SR-22-2); pickups at
0.91-0.93 (SR-22-3); repair spares unsized (MAT2: the 0.016 c margin); cage dose behind the shield OPEN (MAT2's organic matrix is the more
sensitive); B-basis compression of CFRP-HM below about 350 MPa costs 20 % of rail margin; post-buckling bow ≤ L/1000 (PB-1); S-HUB residual
risk (accepted); R9-2 datum cone. MAT2 carries the larger qualification and supply risk; the current materials carry the larger mass.

## 9. What each number is

| Statement | Class |
| --- | --- |
| WSI-1.1 hardened structure as drawn passes at 21.77 MN (λ 2.97, f1 0.106 Hz) | release reference (#22) |
| FDA FICTIONAL_PRODUCTION ship, 18,811 t, 0.01570 c | release reference (#21), FICTIONAL track |
| Sections 4, 6, 7: FE, transients, stops under FDA masses | numerical research, PROTOTYPE allowables |
| Section 5: MAT2-F −267 t, 0.01607 c, −874 t | numerical research (rocket equation on fda6) |
| Re-size to 46.1 MN | first-order estimate, not a closure |
| Any MAT2 or CFRP-HM allowable | unqualified; no physical test performed or claimed |

## 10. Decision packet

| Option | What it means | Consequence |
| --- | --- | --- |
| A. Keep current materials | correct the ledger (+53 t, R3 flange ends) in the next structure promotion | four-burn 0.01563 c at the released tanks; 0.016 c needs +511 t of propellant or an advance |
| **B. Adopt MAT2-F at the verified rating (recommended)** | MAT2 sections + R3-1/R3-2 flange ends + R4-1 + PB-1 + R8-1 trip + R9-3, at 21.8 MN | 0.01607 c at the released tanks (closes 0.016 c, 52 t margin) or −874 t for the same mission; ~600 t CFRP-HM supply and a qualification programme |
| C. Defer until the rating is decided | wait for SR-22-1 (Fortress-F stiffness credit or WSI re-sizing at the FDA rating) | no mass change now; at a 46.1 MN WSI-only rating MAT2's net saving falls to ~138 t |

**Bounded promotion scope if B is approved** (a separate protected goal and pull request; nothing here is promoted):

1. Structure: the MAT2 closure members and sections (P4_MAT2_WSI11h_byp member export) into `wsi_1_0_structure.json` /
   `structure_hardening.toml`, with explicit flange-end stiffness in the closure (R3-1/R3-2) and a re-closure to λ ≥ 2.2, f1 as decided.
2. Ledger: one structure row of 1,649.9 t replacing the 1,917.1 t booked (R3 row and SH row absorbed); repair spares sized.
3. Interfaces: R8-1 hard-wired 2-of-3 structural trip on the FDA engines (agreed with FDA: 1.0 full-thrust s fits); R9-3 stop case; PB-1
   straightness in assembly.
4. Configuration data: the FDA ship ledger re-run with the new structure row (`fiji_crown.json` regenerated by fda6, a protected
   data change), four-burn velocity reported, tanks unchanged.
5. Register: a MAT2 / CFRP-HM entry (Track F if any allowable is beyond today's B-basis) before a value uses it.
6. Checks: full pipeline, whole-ship inspection, geometry baseline accept, the FE verification of the drawn MAT2 structure on production.

Out of that scope: the FDA rating above the verified point, the first-mode fix, a WSI re-convergence of the tanks, canon and Drive.

## 11. Not done

No production, canon, Drive or register change; no MAT2 promotion; no FDA research repeated; no PSA/ISSA/WSI/FORTRESS reopening; no re-closure
at the 46.1 MN rating; no physical test. The CUR-F and MAT2-F rows use #20's R3 increments; the explicit-fitting closure itself is part of
the promotion scope.
