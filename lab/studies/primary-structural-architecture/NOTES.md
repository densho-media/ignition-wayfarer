<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | SUPERSEDED by WSI-1.1 (released d4fbf6e) and the production hardening (#22, 72f6af6); kept as the structural tool archive that mat2-evidence, hardening-reconcile and mat2-integration run |
| Question | PSA Phases I-IV: what physically credible, space-manufacturable, multi-material primary structure carries Wayfarer's loads, and what does it cost when hardened on the WSI snapshots? |
| Model base | PSA d6c7861 (production base of that commit in frozen/src and frozen/data); WSI snapshots it2 / it3 (56bcb3c); hardening 53c7a74 |
| Salvaged from | claude/cloud/primary-structural-architecture @ d6c7861 (archived by issue #34; the branch is no longer needed) |
| Open owner questions | none here; the structure decisions live in #23 (MAT2-F option A/B/C) and the SR-22 follow-ups |
| Review | frozen/work/primary-structural-architecture/REPORT_PHASE4.md (latest phase); REPORT.md, REPORT_PHASE2.md, REPORT_PHASE3.md for the earlier gates |

**Which ship.** This study uses an earlier ship: the configurations between 9,078 t and WSI-1.1 that each phase names. Its results stay as they are. Today's ship is 355.99 m long and departs at 16,356 t (`docs/MODEL.md`, "First Ignition operating point").

# PSA: primary structural architecture (archive)

PSA was the structural initiative of the ISSA / PSA / WSI convergence. It closed with the WSI-1.1 release (owner 2026-12-04); its
hardened record `P4_WSI11i2h_byp` is what production draws since issue #22. Nothing here is canon or production.

## What is here

| Path | What |
| --- | --- |
| `frozen/` | the d6c7861 repository root as far as the PSA tools read it, byte for byte: the workspace `work/primary-structural-architecture/` (tools, data, reports, pinned WSI snapshots, closures, member exports) and the `src/wayfarer/` modules and `data/` files of that commit that the tools import |
| `frozen/ARCHIVE_MANIFEST.json` | every file of the branch workspace and every imported file, with source commit, path, sha256 and whether it was copied; 36 raw dumps (review JSONs above 300 kB, superseded handoffs, HTML reports) are listed but not copied |
| `pins/` | the files the tools read with `git show` from WSI and ISSA branch commits (hardening at 53c7a74 and 5a4d7c1, WSI-1.0 snapshot 90b3dfd, the default WSI configuration 2bc640a, ISSA SSI-1.1 8b30b71), stored by full commit sha |
| `psa_env.py` | sets `PSA_ROOT` to the archive and answers those `git show` / `git rev-parse` calls from `pins/`; every other git call runs unchanged |

Reports, in order: `REPORT.md` (Phase I), `REPORT_PHASE2.md`, `REPORT_PHASE3.md`, `REPORT_PHASE4.md`, `QUALIFICATION_MAT2.md`,
`BROW_DISPLACEMENT_P3.md`, the handoffs `HANDOFF_ISSA.md` and `HANDOFF_WSI_2026-12-02.md`, and `results/RESULT_STATUS.md` (what each
result may be used for), all under `frozen/work/primary-structural-architecture/`. The original working notes are that folder's
`NOTES.md`; its status line (Phase III in progress) is historical.

## Reproduce

From a plain checkout of main, with numpy and scipy:

```
python3 lab/studies/hardening-reconcile/scripts/diff_hardening.py
python3 lab/studies/mat2-evidence/scripts/r3_mass.py results/p3_closure/P4_MAT2_WSI11h_byp.json
python3 lab/studies/mat2-integration/scripts/fe_fda.py CUR S1
python3 lab/studies/hardening-reconcile/scripts/verify_fe.py 72f6af6 prod
```

The study scripts import `psa_env` and run the archived tools from `frozen/`; no branch, worktree or fetch is needed. Reruns write their
outputs into the frozen workspace (`results/`, `inputs/`), which `.gitignore` keeps out of Git; a rerun of an archived closure shows
as a modified file. The tools stamp `psa_code_sha` with the checkout's HEAD; the code itself is d6c7861's. Checked by issue #34 on a clone without the development branches: `r3_mass` and `fe_fda CUR S1` reproduce the
committed results to floating-point noise (|d| < 1e-8 relative), `diff_hardening` reproduces its member diff.

Not archived (listed in the manifest or absent from every branch):

- `P4_CUR_WSI11h_byp`, the mat2-evidence control closure, was written in a scratch workspace during issue #20 and never committed;
  its stamped results (sha `3a1a6780bfc75aad`) are in `lab/studies/mat2-evidence/results/`. Rebuild it with the archived Phase IV chain
  (`phase4/close_h.sh` steps: robust re-closure of `P4_WSI11i2h_byp` on the it3 snapshot, hardening, strength sizing, bypass, handoff).
- `work/wayfarer-systems-integration/wsi/p27_structure.py`, cited by `data/architecture/structure_hardening.toml`, is on no branch.
- The `REVIEW_PSA_PHASE*.blend` review files stay in the project files (`psa/`, `review/`), not in Git.
