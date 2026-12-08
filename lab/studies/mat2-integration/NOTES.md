<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (decision packet for the owner; nothing promoted) |
| Question | Structural follow-through 3 (issue #23): should the validated MAT2 structure go into the next Wayfarer configuration now that the FDA propulsion configuration is released, and with what scope? |
| Model base | main 3335d32 (FDA release d5869fd, hardening reconcile 72f6af6); `data/architecture/fiji_crown.json` inputs_hash 3940e6e3b638701d; PSA archive d6c7861 (record 23b015f, MAT2 b17226d, hardening 53c7a74) |
| Salvaged from | none; tools import the PSA archive and the FDA Phase VI model unchanged |
| Open owner questions | adopt MAT2-F as the next structure configuration (recommended, scope in REPORT section 10); the structural thrust rating (SR-22-1) and first mode (SR-22-2) decisions that MAT2 does not settle |
| Review | REPORT.md |

# MAT2 integration decision

Result: [REPORT.md](REPORT.md). Data: `results/fe_<design>_<case>.json` (PSA FE of the current-material record and MAT2 under the FDA
masses), `results/mission_trade.json` (coupled mass, propellant, tankage, thermal), `results/r9_fda.json`, `results/r8_fda.json`.

## Function, fixed constraints, freedom

- Function: one decision-ready coupled trade of the hardened current-material WSI-1.1 structure (CUR) against MAT2 on the released FDA
  configuration, with a bounded promotion scope. Research only.
- Fixed: the FDA release (FICTIONAL_PRODUCTION, 1,100 t district, 0.25 g sizing), WSI-1.1 release, the released mission and geometry, R8/R9
  owner decisions, #20 and #22 evidence, no canon, Drive, register or production change.
- Freedom: how the two designs are put on one basis (chosen: the #22 FDA substitution on each closure's own snapshot, and the FDA Phase VI
  ship model for the mission), and which analyses the propulsion change affects (chosen: stability, first mode, strength, R8 damaged
  shutdown, R9 stops and slide).

## Decisions

- The PSA closures are run in the PSA frame for both designs; CUR is cross-checked against the #22 production run (same FDA S2 case).
- Structure mass rows come from #20's once-counted ledger with explicit flange ends (MAT2-F, CUR-F) against the released booked ledger.
- The FDA rating (46.1 MN) is screened by linear scaling and a first-order strength re-size, not closed: that is SR-22-1's work.

## Reproduce

```
git worktree add ../psa d6c7861 && git fetch origin claude/cloud/wayfarer-systems-integration   # PSA archive + hardening 53c7a74
pip install scipy
PSA_ROOT=../psa/work/primary-structural-architecture python3 lab/studies/mat2-integration/scripts/fe_fda.py <CUR|MAT2> <S0|S1|S2>
cd ../psa/work/primary-structural-architecture && python3 phase4/transient4.py results/p3_closure/P23_<design>_S2.json \
    --event "<#20 event>" ... --td 0.3 --ts 1.4 --dt 0.005 --tend 8.0 --label tr_fda      # and --td 0.5 --ts 2.0 --label tr_r8
python3 lab/studies/mat2-integration/scripts/r8_summary.py        # collects the transient outputs into results/r8_fda.json
python3 lab/studies/mat2-integration/scripts/mission_trade.py     # reads fe_*_S2.json for the re-size rows
python3 lab/studies/mat2-integration/scripts/r9_fda.py
```
