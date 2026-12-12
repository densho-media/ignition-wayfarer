<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #74 decision packet; nothing promoted) |
| Question | Issue #74: does the #57 reinforced Crown (thrust girder and A-frames at the released station) and the rerouted collar legs hold up in the whole-ship PSA screens at the verified 21.77 MN rating with the #66 shield loads, is there a defensible route to 43.4-46.1 MN, and why does the FDA ledger book ~50 t of thrust structure where #57 screened ~100 t? |
| Model base | main 4a4dc1f (computed on 2e4e90d; #78 and #67 add no input used here, and #78's R1 stern +2.6 t is not included); #57 variant at its merged revision (inputs hash 4b7f181340080b31, `results/crown_frames.json` reproduces its 98.6 / 104.6 / 181.1 / 184.1 / 192.6 / 195.2 t); #66 C37K (`dws.json` f14e305bf64a351b); PSA archive d6c7861 with the hardened record P4_WSI11i2h_byp on the FDA S2 masses (#23 method) |
| Salvaged from | none; tools import the #57 variant, the PSA archive and the #23 FDA substitution unchanged |
| Open owner questions | C1-C6 in REPORT.md section 9 |
| Review | REPORT.md (numbers in `results/`) |

# Crown structural re-verification (#74)

Result: [REPORT.md](REPORT.md). Data: `results/wsc_*.json` (whole-ship runs), `results/crown_frames.json` (#57 frames exported),
`results/ledger.json` (ledger ladder), `results/collar_fix.json`, `results/thermal_gate.json`.

## Function, fixed constraints, freedom

- Function: carry the #57 H1-H4 decisions into the whole-ship structure: verify the candidate Crown and the collar-leg reroute where #57
  only screened a hull stub and one collar sector, size the route to higher thrust, and reconcile the thrust-structure ledger.
- Fixed: the verified rating 21.77 MN (unchanged by this study), the 390 m envelope, the 2,400 K ceiling, the released Crown station, the
  stern Lance envelope, the L4 carriage, radiator boundaries and area, engine removal passages, EYE sightlines, the authoritative ledgers.
- Freedom: how the Crown frame couples into the PSA model, the member walls (and optionally radii) under the PSA check, the hull groups a
  higher rating needs, the collar stiffening the reroute needs.

## Decisions (method)

- Coupling: the #57 frame (walls at the rating, Ti-6Al-4V) replaces the archived rigid district on the nozzle pickups. Its thrust-ring
  feet tie rigidly to the PSA ring 1.0 m forward; engines carry their 262.27 t on their own nodes; the FDA cradle row (13.7 t) leaves the
  district because the cradles are now members; #66 Engine Armour (20.3 t per engine, at the cowl) and the Stern Shield (5.9 t, x -186)
  ride on the Crown. Production x = PSA x - 33.2438.
- Two envelopes, reported apart: the PSA envelope (it prescribes a sustained 3-of-4 engine-out) and the FDA operations envelope (no
  sustained 3-of-4: the released isolation trips the diagonal partner within 0.05 s; the sustained diagonal pair is added).
- The Crown walls are re-sized under the full PSA Phase III check (strength, column, shell local buckling): the #57 walls (4-5 mm on
  r 0.6-0.8 m tubes) pass the #57 screen but fail local shell buckling by factors of 6-30.
- Damage: bypass4 rules (accidental factor 1.0, no surviving member above max(1, 1.02 intact), damaged lambda >= 1.2), at the two
  pair-loss stations and for single members of the Crown, the thrust ring and the collar legs.

## Unknowns

- Dynamic response of the engine-out isolation (failed engine down in 0.10 s, partner tripped at 0.05 s and ramped over 1.4 s): FDA
  research item, not analysed; the sustained 3-of-4 case is reported as a bound, not as the operating case.
- The Fiji inter-engine field (LC5 uses the Vertex NOMINAL 13.94 MN as a sensitivity), joints and node fittings, thermal stress, fatigue.
- The H2 tab move: WSI thermal check (bounded here only).

## Reproduce

    python3 lab/studies/crown-structural-reverification/scripts/crown_export.py                       (~2 min)
    python3 lab/studies/crown-structural-reverification/scripts/wsc.py --design PSA --tag PSA_control   (~7 min each run)
    python3 lab/studies/crown-structural-reverification/scripts/wsc.py --design B --damage
    python3 lab/studies/crown-structural-reverification/scripts/wsc.py --design C --damage
    python3 lab/studies/crown-structural-reverification/scripts/wsc.py --design C --legs rerouted --damage
    python3 lab/studies/crown-structural-reverification/scripts/wsc.py --design B --free-radius
    python3 lab/studies/crown-structural-reverification/scripts/wsc.py --design C --free-radius
    python3 lab/studies/crown-structural-reverification/scripts/wsc.py --design B --rating narrow --thrust 46.1 --upgrade
    python3 lab/studies/crown-structural-reverification/scripts/wsc.py --design C --rating narrow --thrust 46.1 --upgrade
    python3 lab/studies/crown-structural-reverification/scripts/collar_fix.py 1.05      (and 1.10)
    python3 lab/studies/crown-structural-reverification/scripts/ledger.py
    python3 lab/studies/crown-structural-reverification/scripts/thermal_gate.py
    python3 lab/studies/crown-structural-reverification/tests/test_results.py

Needs numpy and scipy. The whole-ship scripts run the archived PSA tools through `psa_env` (lab/studies/primary-structural-architecture)
and write their scratch closure and snapshot copies into the frozen workspace's ignored `results/` and `inputs/`.
