# First Ignition: Science Baseline, Fiction Delta and a preferred candidate (FX-E4)

| Kind | Status | Question | Model base | Open owner questions |
| --- | --- | --- | --- | --- |
| Study | ACTIVE | Which drive behaviour gives the canon First Ignition (days of outward acceleration, thermal crisis, failed shutdown, the turn, a lost return) without suspending physics? | main c1a7672 + FDA Phase III CP1 working values (f02bb7a) | Story governance: the candidate is engineering, the story stays canon until the story owner adopts it |

**Function.** Resolve the contradiction found in `fortress-flight` (first_ignition): canon has the drive run away for days, but the
only runaway that gives high G (exhaust velocity collapsing at constant power, a flow runaway) empties the tank in hours, and a power
runaway at fixed exhaust velocity was a heat event on the released ship. Each mechanism is carried through the whole chain on the Fiji
Drive ship of FDA Phase III (19,684 t, 927 TW jet, canon ve 19,201 km/s, braced Fortress-F core).

**Fixed constraints.** Conservation (rocket equation, F = 2P/ve at constant power), Stefan-Boltzmann radiators, the FDA working values
(IMPORTED as constants, not owner-selected), the lattice's held state at (150/132)^4 = 1.67 times (FDA: field rises with temperature to
saturation, a stable point; fusion follows B^4), the crew model of `sustained-burn` and `human-acceleration`.

## Candidates

| Id | Mechanism | Load | Lasts | Radiators | Verdict |
| --- | --- | --- | --- | --- | --- |
| A | planned departure burn | 0.50 to 0.64 G | 10.0 days to 0.016 c | 2,486 K | reference |
| B3/B6/B10 | flow runaway (ve collapses) | 3, 6, 10 G rising to 6.5, 12.9, 21.5 G | 16, 4.0, 1.5 h, tank empty at 0.008 to 0.0025 c | design | rejected: hours, not days |
| C1.38 | power runaway | 0.69 to 1.49 G | 7.3 days to 0.016 c, 17.6 to empty | 2,683 K | consistent |
| **Csat** | **power runaway held at lattice saturation (1.67x)** | **0.83 to 1.80 G** | **6.0 days to 0.016 c, 14.6 to empty** | **2,808 K** | **preferred** |
| C2 | power beyond saturation | 1.00 to 2.15 G | 12.1 days to empty | 2,934 K | rejected: past saturation the field and the power fall |

## The preferred candidate, Csat, through the chain (reviewed by the Fiji Drive thread 2026-12-05 10:52Z)

- **Lattice and power.** The core runs hotter than design; the field follows temperature to saturation and fusion follows B^4, so
  power climbs to (150/132)^4 = 1.67 times and holds: saturation is a stable point (hotter, the field and power fall; cooler, they
  rise). The exhaust velocity stays canon, no FD-S1 injection (mixing 1.0): thrust 161 MN, flow 8.4 kg/s.
- **Acceleration for days.** 0.83 G at ignition rising to 1.80 G as the tank empties: the canon multi-day acceleration, not an
  hour-scale depletion. At the canon 7.55 days the ship is at 0.0208 c.
- **Thermal crisis (the second countdown).** 80 GW to reject (77 GW absorbed, 4e-5 of fusion power, plus 3 GW) against 54 GW of design: the radiators must run at 2,808 K,
  beyond FT-15 (2,400 K) and FD-S2b (2,600 K), under the 3,000 K ceiling: hotter than predicted and still physical (FDA's own band reaches 2,890 K). Losing 23 % of the radiating area (isolated cells)
  drives the rest to the ceiling.
- **Structure.** Strength holds (18 % of the braced core's 10 g case); from day 12.1 the load exceeds the 1.5 g sustained case, so
  the event spends fatigue and creep life the design did not budget. The released WSI-1.1 would be loaded about ten times over.
- **Failed shutdown, a common-cause failure.** Cutting fuel ends the burn in 0.10 s whatever the field does, so a lost field dump
  alone does not hold it. It holds only because the optical fuel gating and the field dump both sit in the overheated lattice
  district: the heating that drives the lattice to saturation disables both. The 1.6 TJ stored field is then a second hazard (about
  1,100 GW over 1.4 s if a dump is tried on a hot path). Failed systems, not a suspended law.
- **Crew.** The working week with the rising load: a natural crew stays sustainable until day 9.1, stops being able to work at day 11.7,
  loses consciousness on day 14 during maintenance; lying still as passengers they would live through all of it (peak 1.80 G, limit 1.85 G).
  A Burn Stack crew (even with the Burn Heart at half) stays sustainable to the empty tank. The control fight needs a working crew
  for days: that is where the Burnmods are indispensable.
- **Kuiper deadline and the lost return.** Cut by day 6.1 (0.0163 c) and the ship can stop and come home at the cut speed; cut by
  day 8.65 (0.0245 c) and it can still just stop; at the canon 7.55 days it stops and returns at only 0.0074 c: the ordinary way home
  is gone. The natural crew's sustainable limit (day 9.1) falls just after the stop deadline (day 8.65).

**Fiction Deltas used.** FT-12..15 and FD-S1 as already registered by FDA; the event needs no new physics. The radiator temperature
during the event (2,808 K) is above every adopted delta: it is the failure the story describes, not a capability.

**Not adopted drive-side.** The Fiji Drive thread (owner of the drive model) reviewed it on 2026-12-05 and agreed with the drive side
after one change (the common-cause shutdown); its values are working values and the owner has not selected a concept. The story owner decides. The released ship and the story stay as they are until governance.

    python3 lab/studies/first-ignition/model.py      # under 1 s; writes results/first_ignition.json
    python3 -m unittest discover -s lab/studies/first-ignition/tests
