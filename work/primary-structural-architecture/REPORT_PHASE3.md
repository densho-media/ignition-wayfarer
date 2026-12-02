# PSA Phase III report: owner review gate

Study, not canon, not approved. Branch `claude/cloud/primary-structural-architecture`. Integration point and coupled mass come
from WSI (`claude/cloud/wayfarer-systems-integration`, WSI-0.1 config, reconverged in WSI 2bc640a). Review file:
`REVIEW_PSA_PHASE3.blend`. Code is in `phase3/`, results in `results/p3_*`. No production geometry, canon, Drive or deploy changes.

## 1. Answer in brief

- **A lead structure closes the passive criteria.** It uses the TD-D deck (longitudinally integrated tank supports), the bypass
  rotor interface (TD-F), a farm tie ring, CFRP-HM rails and Al/Ti elsewhere (`D_byp_ring_HM_lead`). It weighs **1,283.0 t**
  (members 1,192.5, fittings 90.5). Static and follower λ are 1.99 / 2.04 / 2.15 at propellant left 1.0 / 0.5 / 0.0, against the
  1.95 target. f1 is 0.098 / 0.125 / 0.145 Hz, which meets WSI I-08 (≥ 0.095). No member is strength-short.
- **Coupled point (WSI):** 13,641.9 t departure, 8,620 t propellant, 340.7 m, 5,022 t end mass. That is +3.3 % over the sizing
  point. Re-checked at that point: λ does not change (uniform mass scaling leaves the inertia-relief force field unchanged), f1 is
  0.0964 Hz, and the maximum ultimate utilisation is 0.98. It holds.
- **The convention change matters.** Thrust is now applied at the four nozzle pickups, not the 12 thrust-ring nodes. Ring-node
  λ is unconservative: the ring-closed designs, including Phase II's convention, fall to λ 0.72–0.80. Re-closing costs +170 t.
- **What did the work was the load path, not thickness.** Two changes did it: the bypass interface and the integrated deck, and
  modal-sensitivity stiffening by radius (EI ~ r³t). From strength sizing to λ 1.95, stiffening added 11–180 t depending on
  variant. Uniform thickening was never used.
- **The bypass is a habitat-interface change (TD-F).** It needs the owner's decision. The hub-path equivalent
  (`D_hub_ring_HM_noz`) is 1,413.5 t with f1 0.084 Hz, which fails I-08.
- **Active track (TVC):** closed-loop stable at every state, with a 0.004 Hz attitude loop, 0.03 Hz sensor roll-off, gain margin
  ×2 and delay margin ×2–3. Robustness is OPEN: it diverges at structural damping 0.002, with the IMU moved aft, and at 3× delay.
- **Fail-safe joints:** one whole-node loss is catastrophic, the spine/deck junction at X +107 (see §6). A split fitting turns it
  into reduced thrust. Every other tested joint loss is REDUCED or NOMINAL.

## 2. Classes of result

| Class | Items |
| --- | --- |
| Numerical (FE, this study) | sizing, λ, f1, TVC margins, damage cases, thermal cases |
| Corrected faults (III.0) | floating bodies, 1e24 links, spine-slide roll stiffness, flutter test vs damping, vessel walls |
| PROTOTYPE | ζ 0.005, tank-wall credit 0.5, Al-Li walls, saddle/skirt/bearing stiffnesses, CFRP-HM allowables, end-frame rmax 0.6 m, R_LOCAL 2.5 m, λ_shut 1.2 |
| Track F (fictional) | FCNT rails, used as a sensitivity only |
| OPEN | TVC robustness, CTE mismatch under uniform soak, local damage between paired rails, slosh, nonlinear transient |

## 3. III.0 audit (owner §3)

- **Mass and inertia:** bodies sit on their physical supports. Vessels are on skirts and guide rings, rings on hub bearings free in
  roll. Remote masses carry their full inertia tensors. WSI-0.1 is reproduced: 11,989.1 t without structure, with total mass, CoM
  and inertia conserved.
- **Deck reactions:** tank-specific skirts and saddles (TD-D) replace the equal-node deck loading.
- **Sizing:** axial, biaxial bending, shear, torsion, combined stress, shell buckling, composite anisotropy (hoop ratio) and the
  effective-length factor (K 1.0 nominal, 1.2 sensitivity). The joint fitting factor is applied once (no double 1.4).
- **Stability:** three depletion states. Static, partial and full follower now agree because the thrust direction is resolved at
  the actual pickups. λ is normalised to operating thrust, 21.77 MN.
- **Flutter:** growth counts only above structural damping. Degenerate pairs split by the follower load were the Phase II artefact.

## 4. Thrust deck (III.1, TD-A..F on the WSI point, strength-sized)

| Deck | t | deck t | λ static/follower at departure | note |
| --- | --- | --- | --- | --- |
| TD-A corrected reference | 1,157 | 599 | 0.63 / 1.02 | control |
| TD-B deep deck | 1,252 | 704 | 0.61 / 1.00 | depth adds mass, not stability |
| TD-C distributed cones | 2,344 | 1,359 | — | rejected |
| **TD-D longitudinal supports** | **976** | **442** | 0.62 / 1.00 | lightest |
| TD-E integral tank wall | 2,417 (1,836 after credit) | 470 | 0.60 / 0.97 | rejected (pressure-vessel qualification, fatigue) |
| **TD-F bypass interface** | 1,270 | 538 | **0.82 / 1.48** | most stable; owner decision |

## 5. Stability closure (III.3 passive, III.5 coupled)

| Variant | Structure t | λ min | f1 at departure | closed |
| --- | --- | --- | --- | --- |
| D bypass ring, Al rails (ring thrust) | 1,372 | 1.95 (ring) | — | superseded |
| D bypass ring, HM rails (ring thrust) | 1,104 | 0.72 at nozzles | 0.091 | no |
| D bypass ring HM, nozzle thrust | 1,275.9 | 1.95 | 0.091 | no (f1) |
| D bypass ring HM, nozzle + f1 | 1,284.9 | 1.95 | 0.095 | yes |
| **D bypass ring HM lead (end fitting)** | **1,283.0** | **1.99** | **0.098** | **yes** |
| D hub ring HM, nozzle thrust | 1,413.5 | 1.95 | 0.084 | no (f1) |
| D bypass, CFRP-HM deck/collar/keel/rails | see §8 | | | |

**Audit sensitivities on the f1 variant:**

- Mass ±10 %: λ 1.94–1.96 at departure and 1.75–2.24 at end of burn.
- ζ 0.002 and 0.01: no effect on passive λ (divergence, not flutter).
- **Puller (thrust at the Brow): stable to λ 12.** The problem is compression in the long push path, not the structure as such.

**Maximum sustainable thrust** (lead): the passive buckling limit is λ × 21.77 = 43.3 MN at departure. With the 1.95 margin that
is 22.2 MN (1.02× operating). The strength limit is u_max 0.98 at ultimate.

## 6. Damage tolerance and fail-safe joints (III.4)

Hierarchy (P2-D5), from best to worst:

| Class | Meaning |
| --- | --- |
| NOMINAL | λ ≥ 1.95 and strength holds at full thrust |
| REDUCED | f_red ≥ 0.30 |
| COAST | survives the shutdown, coast loads only; every member is a replaceable cassette, so repair restores thrust |
| SHUTDOWN-ONLY | λ < 1.2 |
| CATASTROPHIC | buckles below operating thrust, no load path, or the progressive chain leaves a mechanism or λ < 1 |

**Method:**

- The chain is evaluated at full thrust with factor 1.0, to cover the transient before shutdown.
- Members already above 1 intact do not count as damage.
- Equipment left floating re-seats on the nearest frame.
- Each case runs at two states, departure and end of burn.

Results are in `results/p3_failsafe/D_byp_ring_HM_lead.json`.

FAILSAFE_TABLE

**Fail-safe joint concept** (Phase IV detail):

- Every primary node fitting is a **split fitting**: two independent half-lugs on separate attachment planes, so a fitting crack
  takes one half, not the node.
- The **spine/deck junction** (X +107, the spine's axial datum) is the one shared node that is catastrophic whole. It needs a
  split fitting plus a secondary spine shear path to the deck ring.
- Paired-rail splices are **staggered** by half a bay, so that one local event cannot cut both rails of a sector.
- Detection: FBG strain fibres through every cassette end fitting, as in Phase II.

## 7. Active stability (III.3 active, `results/p3_dyn/D_byp_ring_HM_nozf1.json`)

| Criterion (P2-D4) | Result |
| --- | --- |
| C1 passive | λ ≥ 1.95 (lead) |
| C2 closed-loop nominal | stable at all states; minimum damping 0.0022–0.0027; λ_cl 2.9 / 1.7 / 1.7 (closed-loop divergence multiple) |
| C3 uncertainty | stiffness ±15 % and mass ±10 % stable; **ζ 0.002 unstable at all states** |
| C4 degradation | one gimbal out and half gain stable; **IMU aft and 3× delay unstable** (growth 0.0025–0.010 1/s, doubling 70–280 s) |
| C5 shutdown | ramp 2 s: peak elastic deflection 0.25–0.30 m; ramp 30 s: 0.79–1.30 m (the 30 s ramp is worse; it is not adequate by default) |
| C6 post-shutdown / spin | 1× ring spin is clear (separation 0.4–1.1); **2× spin lies within 6–28 % of the second bending pair** |

Conclusion: active control can stabilise the rigid ship without spilling into the 0.1 Hz bending pair. It does not yet reduce
structural mass. That needs a notch or modal filter and an IMU at the bending node, and those have to be demonstrated under the
degraded cases first. Seraph cannot substitute for actuator authority or sensor placement.

## 8. Materials by function (owner §8)

| Function | Lead material | Why |
| --- | --- | --- |
| Long compression rails (modal stiffness) | CFRP-HM (Track R) | 270–350 t lighter than Al for the same λ; CTE ~0 (Brow bow 27 mm vs 189 mm in Phase II H) |
| Thrust ring, pickups, cone, transitions (hot, aft) | Ti-6Al-4V | temperature, fatigue, fitting compatibility |
| Deck, collars, keels, diagonals, module frames | Al 6061 / 5083 (lunar Al) | strength-sized; lunar supply |
| Node fittings | Ti-6Al-4V | split-lug fittings |
| Tank walls | Al-Li (tankage-owned) | not credited to PSA (TD-E rejected) |

MATERIAL_ROW

**Thermal deformation (lead):**

| Case | Result |
| --- | --- |
| Hot sector +50 K | Brow bow 27 mm |
| Uniform soak +60 K | growth 147 mm; **utilisation 1.89 at the deck/rail interface (deck:15-sr)**. The CFRP rail against Al deck CTE mismatch is a new OPEN problem: it needs sliding or flexure interfaces at the deck, or a matched-CTE deck. |
| Rail through-section gradient 20 K | utilisation 0.004 |
| Warm spine +40 K | utilisation 0.04 (datum and slides work) |

## 9. The 11 owner metrics (lead)

| # | Metric | Value |
| --- | --- | --- |
| 1 | Primary structural mass | 1,283.0 t (FE members and fittings) |
| 2 | Total structural mass across budgets | 1,334.7 t (WSI: plus 47.2 t casing and rotating, plus 4.5 t WSI hardware) |
| 3 | Tank thrust support | about 442 t deck share at TD-D strength sizing; final by family in `D_byp_ring_HM_lead.json` |
| 4 | Dry / departure mass | 5,022 t end mass / 13,641.9 t departure (WSI 2bc640a) |
| 5 | Maximum sustainable thrust | 43.3 MN passive buckling limit; 22.2 MN at the 1.95 margin |
| 6 | Passive / active margins | λ 1.99–2.15; TVC gain margin ×2, delay margin ×2–3, robustness OPEN |
| 7 | Critical modes | first bending pair 0.098 / 0.125 / 0.145 Hz; governing buckling is local collar and farm-wall divergence |
| 8 | Thermal deformation | Brow bow 27 mm (hot sector); soak CTE mismatch OPEN |
| 9 | Damage tolerance | §6 |
| 10 | Manufacturing and lifecycle | CFRP-HM rails need carbon imports (Track R); everything else lunar Al/Ti; cassette replacement |
| 11 | Outstanding uncertainties | §10 |

## 10. Problem register (Phase III)

REGISTER

## 11. Owner decisions requested

- **P3-D1:** accept the bypass rotor interface (TD-F) as the research reference (habitat interface change), or keep the hub path
  and fund an f1 fix there (+130 t and still 0.084 Hz).
- **P3-D2:** accept the nozzle-pickup thrust convention, which retires the ring-node λ values, including Phase II's.
- **P3-D3:** accept CFRP-HM rails (Track R, imported carbon) for the lead.
- **P3-D4:** accept the damage hierarchy result: one catastrophic shared node, fixed by a split fitting plus a spine shear path,
  with the rest REDUCED or better.
- **P3-D5:** accept that active stabilisation is not credited to mass yet (robustness OPEN), and that Phase IV demonstrates the
  notch and node IMU.

## 12. Recommended Phase IV direction

1. **Freeze nothing yet.** Carry the lead (TD-D + TD-F + tie ring + HM rails) and the hub-path control.
2. **Detail the split fittings and the spine/deck datum shear path, and re-run the damage set.** Add paired-rail splice stagger,
   the local damage cases and a transient (time-domain) emergency shutdown with the damaged structure.
3. **Deck CTE interface:** flexure or slide fittings between the Al deck and the CFRP rails, or a CFRP deck if §8 closes lighter.
4. **Active track:** a modal notch at f1, an IMU at the first-pair node, an estimator with 20 % modal-frequency error, actuator
   saturation, slosh modes coupled in, then a ζ survey (measured damping of bolted CFRP/Ti joints).
5. **Nonlinear geometric response** of the lead at λ 1.0–2.0 (post-buckling path of the collar and farm-wall modes).
6. **With WSI:** the second-pair / 2× spin spacing (I-08 extension), the stationary crew passages through the bypass, and the
   final mass ownership ledger.
