<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Variant |
| Status | ACTIVE (issue #79, DUST-8 reconciled candidate; nothing promoted) |
| Question | Issue #79 (program #61): what single, coherent Wayfarer configuration do the accepted Bow Shield closure (#51), Crown bracing and collar legs (#57), Dust Protection System (#66), structural re-verification (#74) and engine-thermal evidence (#78) converge on; what must change for it to respect the retained rating, ceiling and envelope; what does it cost in mass, structure, heat, access and observation; and what is stale in the page (#67) and the film (#59)? |
| Model base | main 5139a6a; #51 `acf6d7262a930491`, #57 `4b7f181340080b31`, #66 `f14e305bf64a351b`, #78 `e228e817fe626fba`, DPA-4 `d9f05f0d9d3053e4`, #74 results as merged (3da3404); inputs hash in `results/reconciled.json` |
| Salvaged from | none |
| Open owner questions | U1-U9 in REPORT.md section 13 (the single candidate basis, the forced #78 items, the turret table, the collar legs and stiffening, the Crown mass basis, curtain loss, independent observation, the presentation update, release) |
| Review | REPORT.md, `figures/rwc_*`; review file `REVIEW_RWC.blend` in the project files `rwc_79/` (opens on its own: frame 1 production, 2 the reconciled candidate, 3 the same with the owner-gated items in yellow, 10-80 the eight states, 110-180 the same with the fiction overlay) |

# Reconciled Wayfarer candidate (#79, DUST-8)

Result: [REPORT.md](REPORT.md). Data: `results/reconciled.json` (decisions, applied and pending changes, mass ledger and mission effect,
structure, thermal, states, interfaces, access, observation, conflicts, residual risks, presentation handoff, adoption steps),
`results/clearances.json` (the review file's checks of the reconciled parts), `results/leg_low_contact.json` (collar legs against the LOW
blade front, released and rerouted).

## Function, fixed constraints, freedom

- Function: one inspectable configuration of the accepted candidate directions, with every change traced to an owner decision or to a
  retained constraint that forces it, and every conflict and residual risk named.
- Fixed: 0.016 c, the verified 21.77 MN, the unverified 0.25 g (a ceiling, not used), 2,400 K, the 390 m envelope, the single-leg/four-burn
  split, every interlock (no switching under thrust), the radiator area, the engine removal path, zero speculative efficacy credit. No
  production, canon, Drive, register or protected-source change; predecessor entries are read only.
- Freedom: only what a retained constraint forces or an accepted direction requires. Everything else from #78's R1, the injector guard and
  the LOW tab move stays pending in frame 3.

## Decisions

- D1. The #66 review builder runs unchanged inside this builder, so the #51, #57 and #66 parts are exactly theirs; its clearance record is
  restored and compared (identical).
- D2. A forced change is applied and flagged for confirmation (U2-U4) rather than left as a known violation; an unforced one waits.
- D3. Crown mass is booked at the #74 titanium figure (drawn radii nominal, free radius low); the FICTIONAL class is shown as an
  alternative only (U5).
- D4. The collar-leg contact with the LOW blade front is measured for both leg routes before calling it a conflict: it is an existing
  interface (X9).
- D5. No page or film change and no render campaign: the stale items and a bounded update path are recorded (U8).
