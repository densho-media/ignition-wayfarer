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
2. Accept FT-12 to FT-15 as the declared Track F advances (PROPOSED in `register_proposals.toml`)?
3. Close Tale WTF-11 (0.16c) as resolved in Drive?
4. The Fiji magnitude conflict (REC-1..5) is still open from Vertex 1.6/1.6A.

## Files

`fda.py` (model) → `results/fda.json`; `REPORT.md` (the 15 deliverables); `register_proposals.toml`; `build_preview.py` + `preview_template.html` → `preview.html`, the private review page https://claude.ai/artifact/LbgFkfM5x2wF2fRiJcUZVF.
