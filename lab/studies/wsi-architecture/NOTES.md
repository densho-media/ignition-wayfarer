<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | PROMOTED into main as WSI-1.1 (owner release gate 2026-12-04); WSI closed as an initiative, kept as the architecture record |
| Question | What spacecraft do the ship systems (ISSA), the primary structure (PSA) and their joint integration (WSI) converge on, and what stays open? |
| Model base | main e4532dc (pre-release); released configuration WSI-1.1 |
| Salvaged from | WSI workspace 6067e91 and the WSI-MAT2 it0 additions 6c392f9 in archive/ (issue #34); ISSA 8b30b71 in lab/studies/ship-systems-architecture; PSA d6c7861 (b17226d is its ancestor) in lab/studies/primary-structural-architecture |
| Open owner questions | none for the release; open engineering items are single TODO A entries (WSI-P09, P13, P17-P21b, P28, R9, MAT2, PSA hardened record) |
| Review | REPORT.md (the release record); project files review/REVIEW_WSI_1_1.blend (not in Git) |

# WSI-1.1: the integrated spacecraft architecture

Full release record: [REPORT.md](REPORT.md). The R9 damage-tolerance assessment is in [R9_ASSESSMENT.md](R9_ASSESSMENT.md).

The WSI development code and its kept results are in [archive/](archive/) (issue #34): the `wsi/` scripts, `r9/`, the release note
`RELEASE_WSI_1_1.md`, the workspace notes, the `results/` records and the WSI-MAT2 it0 additions (`mat2/INDUSTRIAL.md`, `wsi/mat2.py`,
`results/mat2/`). `archive/ARCHIVE_MANIFEST.json` lists every file of the workspace with its source commit, path and sha256; superseded
loop iterations, raw member dumps above 300 kB, renders, `wsi.html` and logs are listed but not copied. ISSA and PSA have their own
entries (ship-systems-architecture, primary-structural-architecture). The `results/` folder of this entry keeps the records the release
cites (files identical to them are not duplicated in the archive):

| File | What |
| --- | --- |
| `results/point_it3.json` | the converged WSI-1.1 point (before T1-B) |
| `results/psa_input_WSI-1.1_it3.json` | the pinned PSA handoff snapshot (sha 303557920b7d) |
| `results/t1b.json` | the T1-B insulation assessment (owner-approved) |
| `results/p13.json`, `p21b.json`, `p28.json` | bulkhead, S0 plume view (with the reciprocity reconciliation), drum end-wall collar |
| `results/interfaces.json`, `separation.json`, `spine_thermal.json` | rotor gaps, utility separation, spine thermal owner |
| `results/low_growth.json` | the LOW options that led to T1-B |

Data provenance in `data/architecture/*.json` that cites `work/wayfarer-systems-integration/<path>` resolves as `archive/<path>` (or in
this entry's `results/` where the manifest says so), `work/ship-systems-architecture/<path>` as
`lab/studies/ship-systems-architecture/archive/<path>`, and `work/primary-structural-architecture/<path>` as
`lab/studies/primary-structural-architecture/frozen/work/primary-structural-architecture/<path>`. Not archived: `wsi/p27_structure.py`
(cited by `structure_hardening.toml`) was never committed to any branch, and the scripts expect the workspace beside a checkout of
their base commit, so they are kept as evidence rather than made runnable against today's main.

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
