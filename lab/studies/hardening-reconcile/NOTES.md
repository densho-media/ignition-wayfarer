<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (production change in the issue #22 pull request; evidence references/evidence/hardening_reconcile_22.json) |
| Question | Structural follow-through 2 (issue #22): does the drawn production structure after the FDA release (#21) match the PSA hardened verification record of WSI-1.1, and does it pass that verification as drawn? |
| Model base | main d5869fd (FDA release); PSA archive d6c7861 (record 23b015f, hardening 53c7a74); WSI-1.1 it2 snapshot 56bcb3c |
| Salvaged from | none; tools import the PSA archive on `claude/cloud/primary-structural-architecture` @ d6c7861 |
| Open owner questions | authorize the protected PR; the FDA 46 MN rating needs Fortress-F before production may fly above the verified thrust |
| Review | REPORT.md |

# Hardening reconcile

Result: [REPORT.md](REPORT.md). Data: `results/diff_main.json` / `diff_branch.json` (geometry and sections against the record),
`results/verify_<case>.json` (FE verification of the drawn structure).

## Function, fixed constraints, freedom

- Function: make the drawn WSI-1.1 primary structure the verified one, and say exactly what the FDA successor changes for it.
- Fixed: WSI-1.1 release, the FDA release gate (#21), propulsion architecture, accepted mission envelope, R8/R9 decisions, current
  materials (no MAT2), the WSI-1.1 ledger and operating point (21.77 MN).
- Freedom: how production carries the record's sections (chosen: `[[resize]]` entries in `structure_hardening.toml`, applied last in
  `architecture.hardened_members`, so the member export keeps its PSA provenance); the FDA mass placement for the screening cases.

## Reproduce

```
git worktree add ../psa d6c7861 && git fetch origin claude/cloud/wayfarer-systems-integration   # PSA archive + hardening 53c7a74
pip install scipy
python3 lab/studies/hardening-reconcile/scripts/diff_hardening.py                    # PSA_ROOT defaults to ../psa/work/primary-structural-architecture
PSA_ROOT=<psa>/work/primary-structural-architecture python3 lab/studies/hardening-reconcile/scripts/verify_fe.py <branch commit> [main prod fda_s1 fda_s2]
```

`verify_fe.py` reads the hardening from a commit of this repository (git worktree) and maps it with the production frame shift
(`architecture.dx`, -33.2438 m), so the FE topology is the one production draws; it checks that every production group's section equals
the FE section before analysing.
