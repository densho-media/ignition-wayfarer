# R9 spine-severance assessment (WSI-1.1 CP2)

Owner brief 2026-12-03 20:58Z, section 6. WSI side, with the PSA answers of 2026-12-03 (PSA 40cf92e / 4b95640, structure byp4).
STUDY / PROTOTYPE, Track F working configuration. Nothing here claims guaranteed survival: every class below names what survives,
under which assumption, and what does not.

## 1. Package updated to the current geometry

`R9_INPUT_PACKAGE.md` revision 2 (this branch):

- H6a trunk rows corrected. The trunk column lies on the -z face at az 13.75 / 133.75 / 253.75, r 6.13-9.67, WSI X -111.6..39.0.
  The first package listed stale positions.
- The S0 aft-section row is added (az 30/150/270, X -133.25..-111.6, branch at -112.78).
- Section 6 records the PSA answers.
- S-AFT (X -87.25..93.6) and S-HUB (93.6..109.25) stay distinct zones.

## 2. Damage classes

| Class | Event | Structure (PSA byp4) | Utilities and crew (WSI-1.1) |
| --- | --- | --- | --- |
| DC-1 | Single spine member or connection, local | NOMINAL | No spine-borne utility. Hub trays isolated at both manifolds (SEP-02) |
| DC-2 | Trunk segment breach or fire, no spine cut | intact | Three other segments sealed by trunk hatches (SEP-01). Both rings and the refuge are reachable. Suited transit (SEP-08) |
| DC-3 | S-AFT full local severance, on-axis sphere <= 4.5 m | NOMINAL **with R9-A stops** (residual lambda 2.31-2.44). Without stops, a mechanism | S-AFT carries only the spine shell; utilities at r >= 4.6 m and the H6a column (r >= 6.13) are outside the sphere. The MRU flight tube (inner edge 2.35 m) is inside: MRU service lost until repair |
| DC-4 | Combined spine + rail pair + frame (S4 track) | NOMINAL with stops | as DC-3 |
| DC-5 | S-HUB spine cut (X 93.6-107.65) | **CATASTROPHIC** with or without stops | Rings on local stores (138 kWh, 72 h each). Refuge on its 72 kWh store. Survival comms. Separation does not change the structural outcome |
| DC-6 | Multi-path destruction (spine + several rail pairs + deck) | outside every closed case | not assessed (no credible design case) |

- PSA event sweep on the WSI-1.1 structure (P4_WSI11_robust_byp, carried to i2): 46 events, 11 NOMINAL, 23 REDUCED, 10 COAST,
  0 SHUTDOWN-ONLY, 2 CATASTROPHIC (the two radial-track spine cuts, DC-5); lowest pair-loss residual lambda 1.49 with the CP1 hardening.
- R9-A gap: 0.30 m accepted by PSA. Worst tie travel 240 mm (controlled thermal 161 mm + PSA FE 54 mm on i2 + 25 mm tolerance), margin 60 mm.
- Transient before shutdown: PSA's worst stop engagement is 502 kN total (about 11 kN per tie). Under thrust, the drive's safe shutdown ends the load. Continued thrust is not required (owner).
- Coast: the stops hold the aft piece. Ring rotation continues on the intact hub in DC-1 to DC-4. Thermal deformation: the spine is held in its controlled band (spine thermal owner, `results/wsi11/spine_thermal.json`), so the stop gap can be the combined travel envelope (about 244 mm at the aft end) rather than the full 0.6 m stroke (PSA to confirm).
- Repair: the crawler and suited crew. A severed S-AFT spine is replaced module by module between ties. The R9-C segmentation idea is already the tie pitch.

## 3. Concepts compared (complete masses)

| Concept | What it is | Mass | Result | WSI recommendation |
| --- | --- | --- | --- | --- |
| R9-A distributed transfer | passive crushable stops at the 144 sliding ties, gap = local travel envelope, no rate lock | 2-3 t | S-AFT cuts NOMINAL (sphere <= 4.5 m) | **adopt** (in the WSI-1.1 point at 2.5 t) |
| R9-B dedicated emergency path | S-HUB strut transfer round the rotor bay | +108 t (lambda 0.08) or +1.9 kt (lambda 0.52) | disproportionate, still fails; crosses the LOW blades and the T-A farm | reject |
| R9-C segmented spine | replaceable modules, distributed stations, failure isolation | joints only | the spine already slides at every tie; with R9-A each module is captured, so segmentation adds no load path | no separate adoption: R9-A + module replacement as the repair method |
| R9-D protection + residual risk | S-HUB protective sleeve round the spine and trays | 1.5-3 t | lowers the probability of DC-5, does not change its outcome | **adopt** (2.25 t provisional) + owner residual-risk decision |
| Utility separation SEP-01..08 | hatches, manifold isolation, end feeds, local stores, caches, survival comms, suited egress | 4.3 t | survives DC-1, DC-2, DC-4 (72 h), and gives time in DC-5 | adopted (section 7 approval) |
| Collar second string | power and data round the rotor bay on the bypass collar (r 35-37) | n/a | **not coherent as drawn**: the collar radial members converge from the rails to the collar node, the LOW blade lies in plane for prod X <= 67.18, the tab split panels sit at t +-1.0 m, and the ring sweep runs from prod X 67.43. A route there needs a change to the collar node, tab or blade arrangement. It would also only help classes the hub path already survives with isolation, because a DC-5 cut is catastrophic anyway | not pursued (owner may reopen with a collar-node change) |

No second full spine is introduced.

## 4. Owner decisions (with consequences)

1. **R9-OD1 — accept DC-5 (S-HUB spine cut) as a residual-risk class.**
   - **DECIDED 2026-12-04 05:46Z (owner, PSA thread; PSA REPORT_PHASE4.md 858c592): accepted, on condition of the R9-D sleeve and
     separation items 2-5. Both are in the WSI-1.1 ledger (sleeve 2.25 t on the hub-services step, separation SEP rows).**
   - Mitigation: R9-D sleeve (2.25 t) and utility separation (4.3 t).
   - Consequence: about +26 t departure (coupled). The ship is not designed to survive a through-axis penetration in X 93.6-107.65. The crew gets up to 72 h inside intact shells on local stores.
   - The alternative R9-B costs +1.9 kt and still reaches only lambda 0.52.
2. **R9-OD2 — adopt the R9-A stops** (2.5 t).
   - Consequence: S-AFT cuts inside the 4.5 m on-axis sphere become survivable (no collapse, safe shutdown, coast).
   - Larger or off-axis events stay outside the closed set.
3. **R9-OD3 — no collar second string** (geometry above). It can be reopened only with a collar-node redesign (PSA and WSI).
4. **R9-OD4 — ring B suited egress.**
   - The 0.90 m ring-B port blocks the largest EVA_SUITED body by 9 mm.
   - Options: carry emergency IVA suits in the ring caches (in the 4.3 t), or widen the ring-B port. Widening it moves hub 1's withdrawal paths, which changes the P1-008 service interface.
   - WSI recommends the IVA suits.

## 5. What remains common-mode (no redundancy claimed)

See `results/wsi11/separation.json` `remaining_common_modes`:

- the S-HUB spine cut
- all generation aft
- one power coupling per ring
- one crew port per ring (no second pressurized passage through the rotating region, owner rule)
- the refuge, the forward manifold and the ring-B coupling within 2.5 m of each other
- ring heat rejection through the hub coolant (a ring soaks its own heat for 72 h: +2.3 K)
- one A26 survival RF mast
