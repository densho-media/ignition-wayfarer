<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | Structural follow-through 1 (issue #20): is the hardened MAT2 candidate a reliable engineering input? Like-for-like with the current materials on WSI-1.1, full damage sweep, R9 slide and stops, damaged shutdown (R8), R3 fittings, R4 junction, post-buckling, control, and a Luna Yard HM-CFRP qualification plan |
| Model base | main baa38f2; WSI-1.1 it3 snapshot (WSI 56bcb3c); PSA archive d6c7861 (hardening 53c7a74) |
| Salvaged from | none; tools import the PSA archive d6c7861 from lab/studies/primary-structural-architecture (issue #34) |
| Open owner questions | R9-2 datum cone (X 88.8-93.6): extend the R9-D sleeve or record it as residual risk; whether to adopt MAT2-F as the next structure candidate |
| Review | REPORT.md |

# MAT2 evidence

Result: [REPORT.md](REPORT.md). Stamped data: `results/summary.json` (schema `mat2-evidence/1`, one record per design) and the per-analysis
files beside it (`r3_fittings_*`, `r3_mass_*`, `r4_*`, `pb_*`).

## Function, fixed constraints, freedom

- Function: verify MAT2 (CFRP-HM rail, deck, collar, keel) as an engineering input and plan its qualification. Research only.
- Fixed: WSI-1.1 released configuration, paired rails, R9 owner decisions OD1/OD2, 1.5 g envelope, 21.8 MN / 0.016c, no mass credit
  for active stabilization, no canon or Drive writes, no production geometry.
- Freedom: analysis method within the archived PSA tools; the control re-closure on the same snapshot; the requirements stated.

## Decisions

- A new current-material control (`P4_CUR_WSI11h_byp`) was closed on the it3 snapshot, because the hardened current record sits on
  it2; the MAT2 closure itself was reused.
- WSI-1.2m (wsi-mat2) is not used: it reopens WSI.
- The R8 drive shutdown is stated as a structural requirement (≤ 1.5 full-thrust seconds); FDA's 1.40 s figure is not credited.
- R3 uses flange ends where a lug would add more than 10 % of a member's axial compliance; lugs are rejected on primary compression members.

## Reproduce

```
python3 lab/studies/mat2-evidence/scripts/<script>.py results/p3_closure/<closure json>   # PSA archive: lab/studies/primary-structural-architecture
python3 lab/studies/primary-structural-architecture/run.py phase4/<tool>.py <closure json> [args]   # the archived analyses
python3 lab/studies/mat2-evidence/scripts/summarize.py
```

The archived analyses (damage_geo3, transient4, joints4, robust4, dyn4, r9_4) run from the archive with the closure name; their
outputs are summarised, not copied. Needs numpy and scipy.
