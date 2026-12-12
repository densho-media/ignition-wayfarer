<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (DUST-4 architecture and decision packet; nothing promoted) |
| Question | DUST-4 (issue #65, program #61): how do the ship's dust protection pieces fit together as one layered system across bow-first flight, the flip, engine-first braking, coast and emergencies, what is real and what is declared fiction, and what must the author decide? |
| Model base | main 35b21ef; DPA-1 1fff304ea7bbaf74, DPA-4 d9f05f0d9d3053e4, DPA-6 93ab42dc438b92fc; evidence records DUST-1 (#62), DUST-2 (#63), DUST-3 (#64) at main 3eeb8ab |
| Salvaged from | none |
| Open owner questions | K1-K9 in REPORT.md section 9 |
| Review | REPORT.md and its four figures (threat to response, state matrix, layer placement, residual exposure) |

# Dust protection system (DUST-4 synthesis)

Result: [REPORT.md](REPORT.md). Contract: `results/architecture.json` (`WF_DUST_PROTECTION_ARCHITECTURE`), written by `architecture.py`.
Supporting records, unchanged by this piece: [physics](evidence/physics/REPORT.md) (#62), [inventory](evidence/inventory/REPORT.md) (#63),
[visual explanation](evidence/visual-explanation/README.md) (#64).

## Function, fixed constraints, freedom

- Function: one layered protection architecture from the three records, with roles, interfaces, operating states, safe and degraded
  behaviour, the gaps that remain, the Science Baseline and Fiction Delta split, visual principles for DUST-5 and DUST-6, and the
  author's decisions.
- Fixed: 0.016 c, the verified 21.77 MN, the unverified 0.25 g comparison, 2,400 K, the 390 m envelope, the single-leg versus four-burn
  split, the DPA interlocks (no switching under thrust), the LOCKED field boundary (neutral grains are not turned), every OPEN item
  (FD-DPA-P, OD-014/015/018/019/020/021/022), zero active credit. #57 and #59 keep their files and outcomes.
- Freedom: the architecture itself (CANDIDATE), and one new calculation: the passive stern protection DPA-1 left unsized (D5), on the
  DPA-4 timeline with the dust-impacts rules (ESTIMATE on EXTRAPOLATION). No geometry, parameter, register, Drive or website change.

## Decisions taken here

- Passive first: protection credit comes only from mass in the way and from where the ship flies; every field, plume, Crown or Veil
  effect is drawn as fiction and counted zero, as the program requires.
- New layers are named by role (stern annulus, engine-front armour, Strike Net) and stay CANDIDATE; DUST-5 places them on the ship.
- The DPA-4 counts are reproduced before anything new is computed; `architecture.py` stops if they differ or if the DPA-4 hash changes.
- The lab index row is written here, once, as the program assigns it to the synthesis.

## Reproduce

    python3 lab/studies/dust-protection-system/architecture.py
    python3 lab/studies/dust-protection-system/tests/test_architecture.py

Under 2 s, standard library only. The lab test runs outside CI.
