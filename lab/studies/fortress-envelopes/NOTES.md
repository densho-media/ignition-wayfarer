<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | Project FORTRESS: what acceleration can today's Wayfarer hold, by structure, drive, radiators, crew and direction, and what separates it from 3 G sustained and 10 G for a minute? |
| Model base | main 11f1e94 (plus WSI 2bc640a as a research reference) |
| Open owner questions | None blocking (Project FORTRESS mandate 2026-12-02). |
| Review | this note; the numbers join the page "Human limits" and the journey in FX-E1 |

# fortress-envelopes: notes

Project FORTRESS package FX-S1 (TODO section X). A study: `model.py` reads `data/wayfarer_3d.toml` and the crew limits of
`lab/studies/human-acceleration`, writes `results/envelopes.json`, and changes no geometry. The Fortress Principle asks for five
envelopes that are never merged into one number: structural, propulsion, thermal, biological and direction.

## Reference configuration

| | Mass | Status |
| --- | --- | --- |
| Approved ship, departure | 4,300 t (middle of the 4.0 to 4.6 kt band) | approved model, `physics.departure_mass` |
| Approved ship, burnout | 1,100 t | approved model, `propulsion.flight_thrust` basis |
| Research ship, departure | 13,642 t, 340.7 m | WSI Phase I, commit 2bc640a, not approved |
| Structural design reference | 2,000 t at 1.5 G, 29.4 MN | approved model, `propulsion.design_thrust` |

The drive is one relation used four ways: thrust = 2 x jet power / exhaust velocity; fusion power = jet power / 0.8; absorbed heat
= 4e-5 x fusion power; the drive may use 75 % of the ideal 1800 K rejection (10.8 GW of 14.4 GW). That heat budget gives 22.5 MN,
216 TW of jet power and 1.17 kg/s of propellant. The approved operating point flies 21.8 MN, inside it.

## The five envelopes today

| Envelope | Approved ship, departure | Approved ship, burnout | Research ship | Class |
| --- | --- | --- | --- | --- |
| Structural, along the thrust | 0.70 G (29.4 MN through the thrust structure) | 1.5 G (equipment proof load) | 0.22 G | canon design load |
| Structural, lateral and bending | OPEN | OPEN | OPEN | no proof load exists |
| Propulsion (power) | 0.53 G | 2.1 G | 0.17 G | canon operating point |
| Thermal (radiators) | the same number: the drive is power-limited at the heat it may reject | | | canon, with the absorbed fraction 4e-5 itself unexplained |
| Biological, couch, natural | 9.3 G for 60 s, 3.7 G for 1 h, 2.2 G for a day, 1.8 G for a week | | | measured anchors, estimate channels |
| Biological, couch, full Burn Stack | 19 G for 60 s, 9.0 G for 1 h, 5.9 G for a day, 5.1 G for a week | | | Fiction Delta FD-B01 to B07 |
| Direction | thrust along +X only; crew limits hold only on couches facing the thrust; rings stopped and locked | | | rule |

## Findings

1. **The crew is not the first limit. The ship is.** At departure the approved ship can hold 0.53 G and the research ship 0.17 G. A
   natural crew on couches tolerates more than three times that for a week.
2. **3 G sustained is a power and heat problem.** At the canon exhaust velocity, power scales with acceleration: 3 G at departure
   needs 5.6 times the jet power and radiator capacity on the approved ship (1.2 PW of jet power) and 17.8 times on the research
   ship, and 4.3 and 13.6 times the thrust-structure force.
3. **3 G buys almost no mission time at 0.016 c.** The cruise speed is reached in 1.9 days at 3 G instead of 9.4 days today. Held
   for the 7.55 days of First Ignition, 3 G would reach 0.064 c, at a mass ratio of 2.7 per burn and 54 for four burns. Cruise
   speed is set by energy and propellant, not by what the crew can take. The value of 3 G is manoeuvre, escape and short transfers.
4. **10 G for a minute is cheap for the drive and expensive for the structure.** With the same installed jet power and more
   reaction mass (thrust up, exhaust velocity down to about 1,000 km/s), 60 s at 10 G costs about 25 t of propellant on the
   approved ship and 250 t on the research ship, for 5.9 km/s. Physics allows the trade; whether the nozzle can load that mass is
   the new delta FD-S1. The structure is the gap: 14 times the proven thrust-structure force (45 times on the research ship) and
   6.7 times the equipment proof load.
5. **A natural crew cannot fly the emergency case, a Burn Stack crew can.** 10 G for 60 s is above the natural operating limit
   (9.3 G) and inside the Burn Stack's (19 G), on couches only.

## Decisions (FORTRESS authority)

- The high-G ship is designed from the structure down (FX-S2): 10 G axial as the proof load of the core load path, lateral load
  cases defined instead of OPEN.
- Two drive regimes are carried forward into FX-S3: cruise (canon exhaust velocity, power-limited) and surge (same jet power, mass
  augmented). Sustained 3 G at cruise exhaust velocity stays a quantified gap (power and heat, 5.6 times), to be closed or rejected
  there, not assumed.
- The 13.6 kt research ship is treated as a warning, not a base: each tonne of structure costs about 3.9 t at departure, so a
  10 G structure must be bought with layout (short, compressive, dense), not with added mass.

## Unknowns

Lateral and bending proof loads; the surge nozzle (FD-S1); radiator loads under thrust (182 m blades at 3 G); tank slosh and
feed at 10 G; the unexplained absorbed fraction 4e-5 (Vertex studies found no mechanism that keeps it that small).
