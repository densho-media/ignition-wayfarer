# PSA result status (owner decisions 2026-12-03)

Every result is kept as evidence; this table says what it may be used for. Superseded results are not deleted.

## Controlled references (clean tree, all five verification checks)

| Result | Configuration | Status |
| --- | --- | --- |
| `p3_handoff/WSI10K_it0@9c94eaf.json` | WSI-1.0, snapshot 90b3dfd (frame wsi-research, spec 6b863dd), deck_shift 0.65, MRU lanes; PSA 0d61954 | **current numerical engineering reference** (owner 2026-12-03) |
| `p3_handoff/D_byp_ring_HM_lead@2bc640a.json` | Phase III lead on WSI-0.1, PSA placement; PSA 0d61954 | Phase III lead (historical baseline; violates MRU lanes by 0.10 m) |
| `p3_handoff/history/*_dirty-tree_2026-12-02.json` | same, computed with uncommitted code | superseded by the clean runs (λ within 0.001) |

## Superseded assumption: thrust at the 12 thrust-ring nodes (retired, owner P3-D2)

The following closures applied thrust at the thrust-ring nodes. Their λ is unconservative (0.72–0.80 at the nozzles) and must not
be cited as stability results: `p3_closure/D_byp_ring.json`, `D_byp_ring_HM.json`, `D_byp_ring_HM_f1.json`, `D_byp_ring_f1.json`,
`D_hub_ring.json`, `D_hub_ring_HM.json`, `D_hub_ring_HM_f1.json`, `D_hub_ring_f1.json`, and all Phase II (`p2_*`) stability numbers.

## Nozzle-pickup results on WSI-0.1 placement (valid for that configuration only)

`D_byp_ring_HM_noz`, `_nozf1`, `_lead` (1,283.0 t before the III.0 slice fix; 1,281.1 t after), `D_hub_ring_HM_noz` (hub control),
`D_byp_ring_MAT*` (material variants; MAT2_ef 1,113.5 t), `p3_failsafe/D_byp_ring_HM_lead.json` (joint and node-based local damage
cases; the `local_sep` rows only kept the partner rail and are not a geometric verification of SC-06). **SC-06 is superseded by SC-06R** (`p3_failsafe/*_damage_geo.json`, REPORT_PHASE4 IV.5).

## Mixed or rejected inputs

`p3_handoff/WSI-1.0@9c94eaf_rejected.json` (mixed frames), `p3_handoff/psa_input_WSI10K_e7871cd.json` (PSA's own export; ring-
structure bodies at the origin; rejected by the frame check, kept as evidence), `p3_closure/WSI10K_it0@e7871cd.json` (WSI's closure,
sections used for the reference above).
