<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Variant |
| Status | ACTIVE (issue #66, DUST-5 candidate; nothing promoted; DUST-6 #67 publishes it as the Dust Protection System page; since EC-2 #106 `site.py` lays the #79 reconciled turret table, Engine Armour edge and limitations over it, as production builds them) |
| Question | Issue #66 (program #61): how does the DUST-4 layered protection architecture sit on the actual Wayfarer, with the accepted Bow Shield closure and deployable EYE turrets (#51) and the #57 Crown girder; how does each layer fit its neighbours and change through acceleration, coast, flip, braking and degraded operation; what does the optimized passive stern cost in installed mass, coverage, radiator view and access? |
| Model base | main 6e76aaf; DUST-4 `bff1fb3d27319da6`, DPA-1 `1fff304ea7bbaf74`, DPA-2 `1d355552535d58b4`, DPA-3 `de25c79a27ecd07e`, DPA-4 `d9f05f0d9d3053e4`, #57 `4b7f181340080b31`, #51 `acf6d7262a930491`; inputs hash `f14e305bf64a351b` (`results/dws.json`) |
| Salvaged from | none |
| Open owner questions | W1-W6 in REPORT.md section 10 (Stern Shield and skirt as the DUST-6 basis, the combined 0.1 reading, Engine Armour on a fixed ring, the bore residual, the Strike Net, K9 timing) |
| Review | REPORT.md, `figures/dws_*`; review file `REVIEW_DWS.blend` in the project files `dws_66/` (opens on its own: frame 1 before, 2 after, 10-80 the eight states, 110-180 the same with the fiction overlay); DUST-6 page `engineering/protection/` (Simulations), drawn live from `site.py --json` in the viewer names Bow Shield, Stern Shield, Shield Skirt, Engine Armour and Strike Net |

# Whole-ship dust protection candidate (#66, DUST-5)

Result: [REPORT.md](REPORT.md). Data: `results/dws.json` (map coverage, sizing per region and combined, residuals, four options,
supports, radiator view, checks), `results/states.json` (eight coordinated states from the DPA-4 replay), `results/stern_map.json`
(ray survey of the built ship, engine first), `results/clearances.json` (every new part against the built ship).

## Function, fixed constraints, freedom

- Function: protect the ship from neutral grains in every attitude it flies, passive first: the Brow bow first (released, #51
  closure), the Stern Brow, Brow skirt, cowl lips, cowl armour and Crown-face facing engine first, the Strike Net everywhere it
  counts impacts. Fictional fields, the Veil, the Crown cue and the protective plume are drawn dashed with zero credit.
- Fixed: 0.016 c, 21.77 MN, the unverified 0.25 g (a ceiling, not used), 2,400 K, the 390 m envelope, the single-leg/four-burn
  split, every interlock (no switching under thrust), the #57 geometry, the #51 closure and DPA-3 turrets, the engine removal path
  (aft along each axis), the Lance lane, radiator area, service passages, source authority. No production, canon, Drive or register
  change.
- Unknowns kept OPEN: the support structure beyond a stiffness/braking screen, nozzle and plume heating of the stern, the injector
  ring and lattice ends inside the bores, the foil bulkhead's own damage tolerance, Strike Net electronics.
- Freedom (owner 2026-12-12): component-shaped replaceable segments rather than a uniform ring; reuse the thrust structure; fixed
  rather than deployable unless a deployable shows a system advantage; a stern that reads as the Brow's counterpart.

## Decisions

- D1. The stern plane sits at x -186: 6.76 m aft of the Crown hub aft face (the DUST-4 stand-off) and 13 m forward of the exit
  plane. The ray survey shows the parts it shadows are far forward (bulkhead about 190 m, Brow aft face about 357 m), so the
  segments are bumpers only: every shadowed part is its own rear wall. No 5 kg/m² wall is added.
- D2. Stern Brow to r 37.6 m plus a Brow skirt (r 37-45 m at x 155, hung from the Brow rim) instead of a stern disc to r 45: lighter
  and it halves the radiator view the stern takes (1.45 % vs 2.36 % of the HOT view).
- D3. Cowl lips (bumper grade, r 11.44-12.44 m on each cowl ring) close the port margin that the first sizing left open: 150 m²
  of bulkhead and Crown parts seen through the gap between cowl and port.
- D4. The Stern Brow stands on eight posts from the Crown hub aft face. A first route from the #57 aft ring crossed the cluster fuel
  and power runs (BVH contact) and was dropped.
- D5. The stern is sized to one combined 0.1 (disc plus armoured cowls and Crown faces); the bores and the Brow bow first are
  reported apart, because nothing passive fits there.
- D6. Fixed segments. The deployable gains 1.45 % of the HOT view in acceleration only, adds hinges and a stuck-segment failure mode.
