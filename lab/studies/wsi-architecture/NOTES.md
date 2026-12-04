<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | PROMOTED into main as WSI-1.1 (owner release gate 2026-12-04); WSI closed as an initiative, kept as the architecture record |
| Question | What spacecraft do the ship systems (ISSA), the primary structure (PSA) and their joint integration (WSI) converge on, and what stays open? |
| Model base | main e4532dc (pre-release); released configuration WSI-1.1 |
| Salvaged from | claude/cloud/wayfarer-systems-integration @ ARCHIVE_SHA (full WSI workspace); ISSA claude/cloud/ship-systems-architecture @ 8b30b71; PSA claude/cloud/primary-structural-architecture @ b17226d |
| Open owner questions | none for the release; open engineering items are single TODO A entries (WSI-P09, P13, P17-P21b, P28, R9, MAT2, PSA hardened record) |
| Review | REPORT.md (the release record); work/.../REVIEW_WSI_1_1.blend on the archive commit |

# WSI-1.1: the integrated spacecraft architecture

Full release record: [REPORT.md](REPORT.md). The R9 damage-tolerance assessment is in [R9_ASSESSMENT.md](R9_ASSESSMENT.md).

The development code and every intermediate result (ISSA phases I-VI, PSA phases I-IV, the WSI convergence iterations, the CP1-CP3
checkpoints and the review-file scripts) stay on the three branches named above. They are not on `main`: `work/` holds only unapproved
work, and the squash takes the released model, not the workspace. The `results/` folder keeps the records the release cites:

| File | What |
| --- | --- |
| `results/point_it3.json` | the converged WSI-1.1 point (before T1-B) |
| `results/psa_input_WSI-1.1_it3.json` | the pinned PSA handoff snapshot (sha 303557920b7d) |
| `results/t1b.json` | the T1-B insulation assessment (owner-approved) |
| `results/p13.json`, `p21b.json`, `p28.json` | bulkhead, S0 plume view (with the reciprocity reconciliation), drum end-wall collar |
| `results/interfaces.json`, `separation.json`, `spine_thermal.json` | rotor gaps, utility separation, spine thermal owner |
| `results/low_growth.json` | the LOW options that led to T1-B |

Data provenance in `data/architecture/*.json` that cites `work/wayfarer-systems-integration/...`, `work/ship-systems-architecture/...` or
`work/primary-structural-architecture/...` resolves on those branches at the commits above.

## Findings

WSI-1.1 is the released Track F / PROTOTYPE reference.

| Quantity | Value |
| --- | --- |
| Departure | 16,355.9 t |
| Dry | 5,814.6 t |
| Loaded propellant | 10,541.3 t |
| Body | 355.99 m |
| Hardware envelope | about 390 x 90 x 90 m |
| Thrust | 21.8 MN |
| Maximum reference velocity | 0.016 c |
| Occupancy | 12 |

- **Insulation (T1-B, FT-11).** It closes the LOW loss-of-one-loop case: +90 kW margin, cryocooler input 1.19 MW.
- **Structure.** The PSA it2 closure with the SH hardening. As drawn, the SH-03 collar mode is not corrected (development limitation).
- **MAT2.** The leading structural sensitivity: about -305 t of structure and about -820 t at departure. It is carried into the Fiji
  Drive initiative, not into WSI-1.1.
- **R9.** A hub-spine cut is an accepted residual risk. Rings survive 72 h on local stores, and IVA suits are the egress requirement.
- **Open items.** Each is a single TODO A item; none reopens the architecture.
