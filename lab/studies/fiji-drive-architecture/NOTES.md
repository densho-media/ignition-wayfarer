<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | PROMOTED into main d5869fd (issue #21: Concept D2 + R3 as the Distributed Fiji Crown production baseline; register rows PROPOSED, canon amendment a proposal) |
| Question | Which compact Fiji drive can Wayfarer fly inside 390 m, at what mass, and what must Track F declare? |
| Model base | WSI-1.1 (main 01e395b, f4280a5) |
| Salvaged from | work/fiji-drive-architecture, Phases I-V (f786957) |
| Open owner questions | the P6 register revisions; FORTRESS 734 t or ve 24.07 Mm/s to close 0.016 c four-burn; canon amendment authorization (its own goal). Cited intermediate results of the retired FDA branches are in pins/ (issue #34). |
| Review | phase6/REPORT_P6.md; REVIEW_FDA6_FIJI_CROWN.blend in the project files |

# fiji-drive-architecture: notes

FDA Phase I (owner brief 2026-12-05 07:09Z). Branch `claude/cloud/fiji-drive-architecture` from main 01e395b. Research only.

## Function

Establish the scientific, technological and architectural basis for the next Wayfarer propulsion system: what each acceleration from
0.136 g to 1.5 g costs the released WSI-1.1 ship, which drive architectures can pay it, and what Track F must declare.

## Fixed constraints

- WSI-1.1 (d4fbf6e) is the production reference; no change to `data/`, `src/`, geometry, Drive or canon.
- 0.016 c is the maximum reference velocity; four burns, full return.
- Canon Fiji law as written (Fiji workbook 04/05): no new property for the material.
- Physics holds in both tracks: P = F ve / 2, the fuel's energy limit, straight-line neutral radiation, sigma T^4, virial.

## Unknowns (OPEN)

- The drive's real absorbed fraction and plume photon share (Track R gives 4e-3 to 0.13; canon 4e-5 is a requirement).
- The Fiji magnitude (canon 150 T vs the 3.5 T atomic bound in Vertex 1.6/1.6A; REC-1..5).
- The thrust-scaled share of the PSA structure (two imported marginal rates used).
- D-3He ignition, burnup 0.8, recovery 0.95 (hypothetical, canon).

## Design freedom (PROTOTYPE)

- Field extent, cage specific strength, lattice share, nozzle mass, shield log law, drive and HOT centroids, beta, valve lag
  (all in `fda.py` PARAMS).

## Decisions

- One coupled closure for every candidate; WSI-1.1 reproduced to 0.16 t.
- Preferred direction: Fiji Lattice Core in the canon topology with FT-12 to FT-15 and FD-S1; 0.25 g sustained as the next design point,
  0.5 g stretch, 1-1.5 g as surge (REPORT section 11).
- **Owner 2026-12-05 08:08Z: design point 0.5 g sustained** (card option B). Phase I point F3 at 0.5 g: departure 23,674 t (+45 %),
  thrust 116 MN, fusion 1,393 TW, absorbed 55.7 GW, HOT area 1.2x at 2,400 K, drive 1,998 t, P21b allowance 147 ppm. It needs all of
  FT-12 to FT-15 (the canon-physics F0 at 0.5 g is 36,467 t with 5.9x HOT area). Detailed propulsion implementation (Phase II) waits
  for the owner's brief.

## Open owner questions

1. Design point: ANSWERED 2026-12-05, 0.5 g sustained.
2. FT-12 to FT-15: ANSWERED 2026-12-05 08:21Z (Phase II brief D3), APPROVED as working Track F assumptions, now in
   `data/technology_register.toml` 1.5. FT-14 raised to 6 MJ/kg working by the owner card 2026-12-05 08:52Z. FT-16 (hot-ion regime,
   nozzle efficiency 0.925) PROPOSED.
3. WTF-11: ANSWERED (D4). 0.016 c stays and 0.16 c is retired; WTF-11 is recorded as a resolved synchronization issue in the repository
   only. The Drive workbook is not edited in this phase.
4. The Fiji magnitude conflict stays open (D5): the heat-controlled amplification law is kept as the Track F law, distinct from
   conventional magnetization (which saturates near 2-3.5 T at the atomic bound); REC-1..5 remain research requirements.

## Phase II (owner brief 2026-12-05 08:21Z)

Work in `phase2/`: `fda2.py` → `results/fda2.json` and `layout.json`; `blade_check.py` → `results/blade_exposure.json`; `write_report.py` → `REPORT_P2.md`; `make_review.py` (Blender) → `../REVIEW_FIJI_DRIVE_ARCHITECTURE.blend` (not in Git; copy in project files fda2/) and renders; `build_page.py` → `page/` (private artifact https://claude.ai/artifact/LbgFkfM5x2wF2fRiJcUZVF, Phase I kept below). Reference: 61.2 kt, 299 MN, 3,587 TW, 764 m. Open: RP-BLADE (HOT blades in the burn's sky), RP-DOSE, RP-SYN, RP-BOOT; decide 0.5 g vs 0.35 g with honest masses.
Owner decisions: D1 0.5 g at loaded departure (constant thrust and acceleration-limited profiles both flown; 0.25 g alternative;
1.0-1.5 g surge); D2 canon topology, Vertex stays the WSI-1.1 reference; D3 FT-12..15 approved; D4 0.016 c, WTF-11 resolved in the repo;
D5 heat-controlled law kept. Card 2026-12-05 08:52Z: stronger field cage, FT-14 6 MJ/kg working.

## Files

`fda.py` (model) → `results/fda.json`; `REPORT.md` (the 15 deliverables); `register_proposals.toml`; `build_preview.py` + `preview_template.html` → `preview.html`, the private review page https://claude.ai/artifact/LbgFkfM5x2wF2fRiJcUZVF.
