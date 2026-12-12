<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #78, DUST-7; nothing promoted) |
| Question | Issue #78 (program #61): can the DUST-5 passive stern (Stern Shield, Engine Armour, Shield Skirt, Strike Net) live next to the Fiji engines: what light and exhaust reach each part, how hot it runs, what happens when the FT-13 curtain fails, what the bores expose, what the parts do to the L4 cryostat and the HOT blades, and which bounded passive changes help? Plus one consistent EYE turret (telescope) state table. |
| Model base | main 2e4e90d; DUST-5 `f14e305bf64a351b`, DPA-2 `1d355552535d58b4`, fiji_crown.py and FDA-5 at that commit; inputs hash in `results/det.json` |
| Salvaged from | none |
| Open owner questions | T1-T6 in REPORT.md section 9 |
| Review | REPORT.md; data `results/det.json` |

# Engine survivability and thermal interfaces of the dust protection (#78, DUST-7)

Result: [REPORT.md](REPORT.md). Data: `results/det.json` (view screens, temperatures, trip survival, plume and halo allowances, bores,
cryostat, supports, growth, sensors, service, alternatives, EYE state table). Code: `study.py` (standard library; reads the pinned
DUST-5 and DPA-2 results and the pure Fiji engine module). Invariants: `tests/test_study.py` (outside CI, like every lab test).

## Function, fixed constraints, freedom

- Function: find out whether the passive stern of DUST-5 survives the engines it protects, and what it costs the engines, with
  bounded calculations on the pinned geometry. No new geometry, no production change.
- Fixed: the #66 candidate as published (88.8 t, x -186 Stern Shield, 26.6 mm Engine Armour), 0.016 c, the verified 21.77 MN, the
  unverified 0.25 g, the 2,400 K ceiling, the 390 m envelope, the single-leg / four-burn split, every interlock (no switching under
  thrust), radiator area, the R3 blade root. Whole-ship structural verification and the structural mass ledger belong to #74.
- Unknowns kept OPEN: the plume's radiated share and its angular wings beyond the 90 % display cone, exhaust contact at the throat,
  the FT-13 curtain itself (SPECULATIVE), joint design, cryostat MLI performance, sensor qualification.
- Freedom: bounded passive alternatives (station of the Stern Shield, frame material, inner edge of the Engine Armour, foil shield,
  injector-ring guard, sensor class), compared at system level.

## Decisions

- D1. The engine is modelled as annular boxes and radial plate sets taken from `fiji_crown.py` and `vertex_engine.py` at the pinned
  commit (shield, rims, seed rings, lattice, hoop bands, crown, injector ring, dump ring, loops with armour shoes, cage longerons);
  neighbours are solid envelopes. A screen, not the built mesh: the cloud session has no built assets.
- D2. Two power cases only: Track F with the FT-13 curtain working (photons through optical depth 7.5) and Track R with it lost
  (full photon output until the 1.4 s trip). Both from the FDA-5 radiation ledger at its design point; no new physics.
- D3. Rims radiate from their drawn fin-tip envelopes at 3,000 K. That gives 0.46 GW per engine, below the 0.01 TW ship capability
  FDA-5 states; the drawn envelope is used and the difference is recorded, not resolved.
- D4. Temperatures are grey equilibria with the DUST-5 blade load (943 K) added to every Stern Shield station; the blade view is not
  re-solved per station.
