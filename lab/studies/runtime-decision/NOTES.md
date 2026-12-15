<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #120, C4 of program #114; a decision record, no production change) |
| Question | Issue #120: given the C1 (#116), C2 (#115) and C3 (#118) results, the #85 section 8 thresholds and the #94 verification, which runtime optimization should come next, how do delivery, memory, adaptive quality and engine options rank by visitor benefit, effort and compatibility, and what hardware checks remain? |
| Model base | main 6bd43e9 (inputs pinned at main 9fc1ba8, EC-H #111); live headers from main 02bbba5 (CI run 49388955840) |
| Salvaged from | lab/studies/mobile-runtime (#85), runtime-parity (#115), progressive-delivery (#116), device-diagnostics (#118), connected-experience (#94) |
| Open owner questions | G1 production pack split (#85 D2, protected paths of #122); G2 cross-perspective prefetch; G3 reference entry phone (#85 D1); G4 three.js first view (#85 D3, escalated separately) |
| Review | REPORT.md; data `results/decision.json` |

# Runtime decision (#120, C4 of #114)

Result: [REPORT.md](REPORT.md). Code: `rank.py` reads the committed results of the four studies and `results/live_headers.json`
(the live Pages response headers that CI recorded) and writes `results/decision.json`: the position against the #85 thresholds, the
measured benefit of each option in bytes and typical-4G seconds, and the ranking. Lab code: the build, CI and the site never read it.

## Function, fixed constraints, freedom

- Function: one comparable ranking for program #114, so #122 implements one measured, reversible same-engine change and #124 knows
  what to measure.
- Fixed: Godot stays the production engine; no migration, release, spending or production edit; evidence classes kept apart; HW
  numbers are never invented.
- Freedom: the ranking order and the specification of the #122 change, within the #114 scope.

## Decisions

- The ranking puts measured, reversible, same-engine delivery work first (D1), then the measured lever that needs HW frame evidence
  (D3); options without a measured benefit (Q1, M1, D4, D5) wait for their measurement.
- Bytes are device-independent, so the #85 cold-download row is decided now: after D1 and D3 the interior still needs 33.9 MB gzip
  (keep band 25 MB). That trips the #85 escalation condition for a browser-native first view; it is escalated as an owner decision,
  not adopted.
- The ship in Godot's imported form is the limit: the engine, core and character alone take 15.5 MB, leaving 9.5 MB for the ship,
  whose smallest measured Godot form is 18.4 MB. D4 (run-time GLB) is the only same-engine route that could fit and needs a lab
  measurement before any decision.
