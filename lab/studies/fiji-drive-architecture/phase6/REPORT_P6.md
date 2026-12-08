# FDA Phase VI: Distributed Fiji Crown production integration (review report)

Owner brief 2026-12-05 15:36Z. Branch `claude/cloud/fda-production-integration` from Phase V (f786957) with main merged. This closes
the FDA exploration: Concept D, treatment D2 and root R3 are integrated as a production candidate on the branch. Nothing is squashed,
deployed or written to Drive. Concepts A, B, C and the Phase II ship stay research in this folder.

## What is integrated

| Part | Where | Status |
| --- | --- | --- |
| Four Fiji engines (lattice, seed rings, shadow crown, curtain feed, dump ring, reaction-mass train, nozzle) | `WF_FIJI_ENGINE`, `src/wayfarer/fiji_crown.py`, `[fiji_crown]` | PROTOTYPE geometry, Track F |
| Hub banks, switchgear, headers, cradles, pickups, MRU rail extension, crawlers | `WF_PROPULSION_CLUSTER` (`CL_`, `HUB_`, `MRU_`) | PROTOTYPE |
| R3 blade root: 25 m chamfer of each HOT blade's aft-outer corner | `components/revision.py`, `thermal_geometry.chamfer_cells` | PROTOTYPE; not globally fail-safe |
| One mass owner, three configurations, missions, operations, radiation, requirements | `data/architecture/fiji_crown.json` (`phase6/fda6.py`) | pinned snapshot |

The engine is the production Vertex generator on the Fiji overrides, so IDs, colours and hierarchy carry over and no Vertex or Fiji
geometry is duplicated. Plasma, curtain and fields are effects, never machinery. Envelope radius 11.43 m (limit 11.44 m); removal passage
clear (0.20 m). R3 removes 380 m² and 7 cells per blade, none in the root band; 92.7 % of the HOT cell area stays. The canon physical
radiator area is unchanged. R1 and R2 stay research.

## Configurations (one mass owner; no mass from geometry)

| | Engineering reference | Fictional production (selected) | Lightweight development |
| --- | --- | --- | --- |
| Track | RESEARCH | FICTIONAL (FT-P3-02) | FICTIONAL + MAT2 (conditional) |
| District | 3,725 t (Phase V point 3,633 t) | 1,100 t | 800 t |
| Design acceleration | 0.5 g | 0.25 g | 0.5 g |
| Departure / FORTRESS | 21,945 t / 1,238 t | 18,811 t / 1,062 t | 18,808 t / 959 t |
| Four-burn velocity | 0.0102 c | 0.0157 c | 0.0157 c |
| HOT temperature needed | 2,581 K | 2,227 K | 2,614 K |
| Diagonal-pair burns (engine-out) | 43 d | 123 d | 61 d |

FORTRESS is 923 t at WSI-1.1 (FX-S8) and is scaled with the ship, never counted twice. The released WSI-1.1 ledger, operating point and
thermal ledger stay as released; the candidate replaces only the 250 t drive package in its own ledger. The 800 t configuration never
replaces 1,100 t.

## Findings (kept, not waived)

1. **0.016 c four-burn full return does not close** at the fixed tanks with 1,100 t (0.0157 c) or 800 t + MAT2 (0.0157 c). Either advance
   alone closes it: FORTRESS at most ~734 t at WSI-1.1, or ve 24.07 Mm/s (above the 23.77 Mm/s ceiling). Neither is adopted; the ship is
   not enlarged. One-way 0.016 c with full reserves closes in all three configurations.
2. **Radiation gap 1,843×** (photons and neutrons). The curtain's 93.69 TW leaves as exhaust at 0.51 kg/s (26 % of the flow, no double
   counting), but its energy must leave the layer ~6×10⁵ times faster than its mass, and its gas pressure (165 GPa at 1 eV) exceeds the
   magnetic pressure (6.9 GPa). Its temperature is not assumed to hold. FT-12, FT-13 and FT-P3-03 stay requirements (RAD-1..7).
3. **HOT temperature**: FT-15's 2,400 K covers 1,100 t at 0.25 g only; revision proposed.
4. **Field dump**: a full fast dump of one 0.67 TJ seed field into the drawn ring would raise it 30,000-46,000 K. FT-P6-D (recovery into
   the hub bank, segmented quench) is proposed.

## Validation

- Full pipeline PASS (`runs/p6-full1`): all unit tests, whole-ship saved-asset inspection, fingerprint, Cycles COAST and HIGH_POWER
  previews; accepted as `references/baseline_fda6_fiji_crown_candidate`. The released WSI-1.1 baseline is kept.
- Website: local viewer check 67/67 (engine part inspection on all four Fiji engines); CI unit, build and export, equivalence,
  main-play and walk checks pass on the branch. Inspection payload 541.7 kB local (budget 600 kB); budgets unchanged.
- Vertex history evidence regenerated on a VERTEX_CLUSTER spec copy: values unchanged; the radiation cluster source sits 7 m further
  aft because of the earlier main merge.
- Not run locally: `runtime-export` (characters and EVA stages exceed the cloud session); CI's walk and play checks stand in for it.

## Proposed, not applied

- Register: `register_proposals_p6.toml` (FT-P3-01 withdrawn for D, FT-P3-02 and FT-15 revised, FT-P3-03 kept, FT-P6-D added).
- Canon: `CANON_AMENDMENT_P6.md` (four self-contained Fiji engines). Needs separate authorization; no Drive edit.
- Operations spec (modes ignition to failed-engine isolation, 0.05 s partner trip, 10 g with the Burn Stack, energy and dumps, research
  items): `fiji_crown.json` → `configurations.*.operations`; prepared for a later interactive experience, not built.

## Owner decisions

Approve the candidate and the squash; the register revisions; the canon amendment; the closure lever for 0.016 c four-burn (or accept the
one-way / reduced-velocity mission); the FT-15 ceiling.

## Release closeout (Goal Driver issue #21, 2026-12-07)

Branch `claude/cloud/21-fda-release` from the Phase VI candidate `5ec0568` (history kept) with main `c25ba40` merged: register 1.6
(#5/#7, #17), the acceleration couch (#6), burn care and habitability (#18), the mission packet (#14/PR #16) and MAT2 evidence (#20).
Rollback point: main `c25ba40`.

- **No duplication.** The integrated build differs from the Phase VI baseline only by main's couch, thrust-hygiene and human-scale
  changes, and from main's baseline (`burn_care_ths`) only by the FDA radiator, thermal, cluster, plume-proxy and Fiji-engine geometry.
  `fda6.py` reproduces `fiji_crown.json` unchanged on the merged tree (inputs hash `0893addb69a52e39`); only the register-revision texts
  were corrected (research value 3,725 t, FT-15 kept at 2,400 K).
- **Register 1.7** (PROPOSED, not adopted): FT-P3-02 Phase VI reading (1,100 t production at 0.25 g sizing, 800 t MAT2 conditional,
  3,725 t research); FT-P3-03 kept with the 1,843x gap, curtain confinement and energy transport open; FT-15 keeps 2,400 K and records
  2,227 / 2,581 / 2,614 K (a 2,600 K ceiling would not suffice); FT-P6-D added (field-energy recovery, segmented quench, independent
  per-engine emergency protection). FT-P3-01 stays withdrawn for Concept D. Fiction delta FD-D1 points at the new rows.
- **Mission compromise (recommended, for review).** Accept the 0.0157 c four-burn full return at fixed tanks rather than grow the
  tanks, shrink FORTRESS or exceed the ve ceiling. Consequence: that profile uses the whole reserve (0 t left). Holding the 252 t
  emergency reserve gives 0.0151 c per burn; the 0.016 c outbound leg with the reserve held leaves 0.0143 c for the return. One-way
  0.016 c with full emergency and surge reserves (1,293 t) closes. 0.016 c stays the intended maximum and canon reference.
- **Accelerations** are kept apart by standing in `CANON_AMENDMENT_P6.md`: 0.25 g modelled sizing, 0.5 g provisional sustained target,
  1.5 g / 3 g (~1 h) / 10 g (~60 s plus ramps) intended; 1.5 g is the locked envelope and 3 g / 10 g stay conditional on Fortress-F and
  REQ-S1 (Burn Stack, canon since 2026-12-07). None is a qualified capability.
- **Canon amendment** is decision-ready with affected owner ranges and proposed write-back; Drive was not read or written.

Verification on the integrated tree: unit tests 536 OK; full pipeline PASS (`runs/21-full`, 20.6 min: all tests, whole-ship
inspection, fingerprint with zero unexpected changes against `--expect WF_RADIATOR WF_PROPULSION_CLUSTER WF_THERMAL WF_FIJI_ENGINE
WF_SIMPROXY_PLUME`, Cycles COAST and HIGH_POWER previews), accepted as `references/baseline_fda6_release_integrated`. Every lab entry's
`site.py --json` is current (fusion-ignition and selective-fusion re-pinned, values unchanged). Browser, export and interactive checks
run in CI on the branch. Not run locally: `runtime-export` (character and EVA stages exceed the cloud session); CI's walk and play
checks stand in for it.

Integrated renders (Cycles 16 samples, rendered by `make_review6.py --render` from the integrated pipeline assets of `runs/21-full`,
2026-12-07): `figures/fda6_side.jpg`, `fda6_rear.jpg`, `fda6_aft3q.jpg`, `fda6_district.jpg`, `fda6_maintenance.jpg`,
`fda6_r3_root.jpg`, `fda6_engine.jpg`, `fda6_engine_cutaway.jpg`. Pink in the ship views is the review marker for the HOT area the R3
chamfer removes, not geometry.
