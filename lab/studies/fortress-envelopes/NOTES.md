<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | Project FORTRESS: what acceleration can today's Wayfarer hold, by structure, drive, radiators, crew and direction, and what separates it from 3 G sustained and 10 G for a minute? |
| Model base | main 11f1e94 (plus WSI 2bc640a as a research reference) |
| Open owner questions | None blocking (Project FORTRESS mandate 2026-12-02). |
| Review | this note; the numbers join the page "Human limits" and the journey in FX-E1 |

**Which ship.** This study uses an earlier ship: the ship before WSI-1.1, 289.5 m long and 4,426 t at departure (1,629 t at the end of the mission), beside an early WSI draft; WSI-1.1 is answered in `fortress-wsi`. Its results stay as they are. Today's ship is 355.99 m long and departs at 16,356 t (`docs/MODEL.md`, "First Ignition operating point").

# fortress-envelopes: notes

Project FORTRESS package FX-S1 (TODO section X). A study: `model.py` reads `data/wayfarer_3d.toml` and the crew limits of
`lab/studies/human-acceleration`, writes `results/envelopes.json`, and changes no geometry. The Fortress Principle asks for five
envelopes that are never merged into one number: structural, propulsion, thermal, biological and direction.

## Reference configuration

Since WSI-1.1 reached main (d4fbf6e, owner release 2026-12-04) the approved ship is the architecture ledger that
`operating_point.mission()` flies. The pre-WSI parametric ship, which the earlier FORTRESS, Vertex and fusion studies used, stays as
the comparison column.

| | Mass | Status |
| --- | --- | --- |
| Approved ship, departure | 16,356 t, 356.0 m | WSI-1.1 architecture ledger (Track F PROTOTYPE reference) |
| Approved ship, end of mission | 6,022 t | WSI-1.1 ledger, `end_of_mission_t` |
| Research ship, departure | 4,426 t | pre-WSI parametric full return, `operating_point.research_mission` |
| Structural design load | the drive's own thrust, 21.8 MN | WSI-1.1 load rule: thrust-bounded (limit x 1.4 ultimate, owner PSA-D01) |

The drive is one relation used four ways: thrust = 2 x jet power / exhaust velocity; fusion power = jet power / 0.8; absorbed heat
= 4e-5 x fusion power; the drive may use 75 % of the ideal 1800 K rejection (10.8 GW of 14.4 GW). That heat budget would allow
22.5 MN; the drive's power cap is 21.8 MN (209 TW of jet power, 1.13 kg/s), so the drive, not the radiators, sets the thrust.

## The five envelopes today

| Envelope | Approved ship, departure | Approved ship, end | Research ship | Class |
| --- | --- | --- | --- | --- |
| Structural, along the thrust | 0.14 G (sized for the drive thrust) | 0.37 G; 1.5 G equipment proof | 0.50 G | WSI-1.1 load rule |
| Structural, lateral and bending | OPEN | OPEN | OPEN | no proof load exists |
| Propulsion (power cap) | 0.14 G | 0.37 G | 0.50 G | canon operating point |
| Thermal (radiators) | 0.14 G | 0.38 G | 0.52 G | canon, with the absorbed fraction 4e-5 itself unexplained |
| Biological, couch, natural | 9.6 G for 60 s, 4.1 G for 1 h, 2.4 G for a day, 1.8 G for a week | | | measured anchors, estimate channels |
| Biological, couch, full Burn Stack | 18 G for 60 s, 8.5 G for 1 h, 5.8 G for a day, 5.2 G for a week | | | Fiction Delta FD-B01 to B07 |
| Direction | thrust along +X only; crew limits hold only on couches facing the thrust; rings stopped and locked | | | rule |

## Findings

1. **The crew is not the first limit. The ship is.** At departure the approved ship holds 0.14 G and 0.37 G at the end of the
   mission. A natural crew on couches tolerates about five times the end value for a week.
2. **3 G sustained is a power and heat problem.** At the canon exhaust velocity, power scales with acceleration: 3 G at departure
   needs 22 times the jet power (4.6 PW) and 21 times the radiator capacity on the approved ship, and 22 times its structural
   design force. On the 4.4 kt research ship the factor was 6.
3. **3 G buys almost no mission time at 0.016 c.** The cruise speed is reached in 1.9 days at 3 G instead of 37 days for the first
   burn today. Held for 7.55 days, 3 G would reach 0.064 c, at a mass ratio of 2.7 per burn and 54 for four burns. Cruise speed is
   set by energy and propellant, not by what the crew can take. The value of 3 G is manoeuvre, escape and short transfers.
4. **10 G for a minute is affordable in propellant, not in structure.** With the same jet power and more reaction mass (exhaust
   down to about 260 km/s), 60 s at 10 G costs about 369 t on the approved ship (2.3 % of it) for 6 km/s, against 27 t on the
   research ship: the cost grows with the square of the mass. Whether the nozzle can load that mass is the delta FD-S1. The
   structure is the gap: 74 times its design force and 6.7 times the equipment proof load.
5. **A natural crew cannot fly the emergency case, a Burn Stack crew can.** 10 G for 60 s is above the natural operating limit
   (9.6 G) and inside the Burn Stack's (18 G), on couches only.

## Decisions (FORTRESS authority)

- The high-G ship is designed from the structure down (FX-S2): 10 G axial as the proof load of the core load path, lateral load
  cases defined instead of OPEN.
- Two drive regimes are carried forward into FX-S3: cruise (canon exhaust velocity, power-limited) and surge (same jet power, mass
  augmented). Sustained 3 G at cruise exhaust velocity stays a quantified gap (power and heat, 5.6 times), to be closed or rejected
  there, not assumed.
- The heavy ship is the reason to buy the 10 G structure with layout (short, compressive, dense), not with added mass: WSI-1.1
  carries 2.8 t at departure for every tonne it keeps at the end of the mission. The 10 G structure sizing (fortress-architecture)
  was done on the 4.4 kt research ship and is rerun on WSI-1.1 under FX-S4b.

## Unknowns

Lateral and bending proof loads; the surge nozzle (FD-S1); radiator loads under thrust (182 m blades at 3 G); tank slosh and
feed at 10 G; the unexplained absorbed fraction 4e-5 (Vertex studies found no mechanism that keeps it that small).
