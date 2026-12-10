<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (DPA-1 decision packet; nothing promoted) |
| Question | DPA-1 (issue #46, program #45): how should observation, dust protection and the Fiji engine ends adapt to the flight direction, so that the ship is protected when it flies engine first while braking? |
| Model base | main 54b3020; `data/architecture/fiji_crown.json` inputs_hash 3940e6e3b638701d (FICTIONAL_PRODUCTION); geometry baseline `references/baseline_hardening_reconcile_22`; dust-impacts imports (Vertex 2.6 874dca7) unchanged |
| Salvaged from | none |
| Open owner questions | D1-D6 in REPORT.md section 9 (L4 retraction, plume Fiction Delta, aft-of-Brow EYE, stern Lance, passive stern protection, display angles) |
| Review | REPORT.md and the figures |

# Directional protection architecture (DPA-1)

Result: [REPORT.md](REPORT.md). Data: `results/dpa1.json`. Figures: `figures/`.

## Function, fixed constraints, freedom

- Function: one bounded architecture study and decision packet for directional protection: which engine-end assembly moves, how the
  plume modes, EYE and Dust Lance coordinate per flight state, what it costs, what stays OPEN. Research only; no geometry.
- Fixed: released WSI-1.1 + Distributed Fiji Crown (#21), #22 hardening, #34 baseline; 0.016 c target, 2,400 K ceiling, 21.77 MN
  verification envelope, 0.25 g sizing, the unadopted 0.0157 c four-burn compromise, canon EYE/Lance/Crown rules (neutral dust is not
  diverted by fields, LOCKED). No TODO, baseline, production, WOS, Drive or register edits while #42 is open.
- Freedom: the screening assumptions (all CANDIDATE, listed in `results/dpa1.json` "assumptions"), which concepts to compare, the
  reference legs (outbound to the dust-impacts turn-around at 324 AU; inbound from it to 1 AU).

## Decisions

- The marked assembly is read from the model, not the screenshot: the aftmost part of every Fiji engine is `VTX_L4_Joint_*`, part of
  the L4 collimating-loop group (39 parts). Cage hoop L4 and the longerons stay fixed and are the guide.
- The plume-grain screen is EXTRAPOLATION and is never credited; the Science Baseline exposure gives the plume and fields zero credit,
  as the dust-impacts study and Vertex T02 do. A Fiction Delta is stated as the removal it would need, not as an effectiveness.
- Reused unchanged: the dust environment and impact rules (dust-impacts imports), the Fiji ship ledger and operations
  (`fiji_crown.json`), the production geometry modules. No new solver.

## Reproduce

```
python3 lab/studies/directional-protection/model.py              # ~5 s: results/dpa1.json, figures/*.svg
python3 lab/studies/directional-protection/tests/test_model.py
```
