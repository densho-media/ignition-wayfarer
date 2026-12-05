# First Ignition on Concept D: the whole mission after a burn toward day 11

| Kind | Status | Question | Model base | Open author questions |
| --- | --- | --- | --- | --- |
| Study annex | FOR AUTHOR DECISION | What does an uncontrolled Concept D burn to about day 11 do to the rest of the mission, against the 0.016 c reference mission? | `mission.py`, `results/mission_consequences.json`, on `model.py` (FDA Phase V plant, IMPORTED) | M1 to M4 below |

The candidate is **not canon**, and nothing here changes canon, the released ship or the Drive workbooks (owner 2026-12-05 18:44Z:
"Retain the existing canon until the author selects the reconciled mission"). Evidence classes: the plant numbers are FDA Phase V
adopted fictional design (IMPORTED); the trajectories are THEORY (rocket equation at constant exhaust velocity); the destination is an
ASSUMPTION (the Kuiper anchorage at 45 AU used by the Vertex 2.6 dust model; canon position OPEN, 24_ROUTE_EVENTS); the crew limits are
ESTIMATE (`sustained-burn`); the dust numbers are the NOMINAL case of `dust-impacts` (MEASURED environment, EXTRAPOLATION above 100 km/s).

## The reference mission (0.016 c, four rated-power burns)

| Leg | Days | AU | Load |
| --- | --- | --- | --- |
| Accelerate out | 10.3 | 13.7 | 0.50 to 0.61 G |
| Coast out | 6.6 | 18.3 | 0 |
| Brake at the anchorage | 8.4 | 12.0 | 0.61 to 0.75 G |
| Accelerate home | 6.8 | 9.1 | 0.75 to 0.92 G |
| Coast home | 9.7 | 26.9 | 0 |
| Brake at home | 5.6 | 8.0 | 0.92 to 1.13 G |

25.2 days each way. Of the 10,533 t of propellant, 4,334 t is left at the anchorage and 203 t (0.002 c) at home: the Concept D ship
flies the whole return with a small reserve.

## The runaway toward day 11

All four lattices held at saturation (1.67 times rated power, S2 of `model.py`), cut on the given day, then braking at rated power once
the crew has the drive back. The ship coasts on and brakes into the anchorage when it can; otherwise it brakes at once and stops beyond.
The way home spends what is left, half to start and half to stop (burn time and the Sun's pull left out; both are small here).

| Cut on day | Speed | Run load | Braking | Stops at | Left | Way home | Reaction mass to resupply for a 0.016 c return |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 7.55 (told) | 0.020 c | 0.83 to 1.08 G | 9.7 d, 0.65 to 0.83 G | 45 AU, day 21 | 3,092 t | 3,843 km/s, 20 d | 936 t |
| 9.0 | 0.025 c | to 1.14 G | 11.0 d, to 0.94 G | 45 AU, day 20 | 1,880 t | 2,482 km/s, 31 d | 2,148 t |
| 10.0 | 0.028 c | to 1.19 G | 11.7 d, to 1.02 G | 53.8 AU (9 AU past), day 22 | 1,085 t | 1,495 km/s, 61 d | 2,944 t |
| **11.0** | **0.031 c** | **to 1.24 G** | **12.3 d, 0.75 to 1.11 G** | **64.7 AU (20 AU past), day 23** | **323 t** | **465 km/s, 237 d** | **3,706 t** |
| 11.4 | 0.033 c | to 1.27 G | 12.5 d, to 1.15 G | 69.3 AU, day 24 | 27 t | 40 km/s, about 8 years | 4,001 t |
| 11.0, the turn | 0.031 c | to 1.24 G | 7.4 d at saturation, 1.24 to 1.85 G | 50.4 AU, day 18 | 323 t | 465 km/s, 184 d | 3,706 t |

The latest cut that still stops is day 11.44. Stopped with nothing left at 45 AU, the Sun's pull alone brings the ship home in 53 years.

## What changes against the reference

- **Braking.** A runaway cut after day 9.1 cannot stop at the anchorage: at 0.031 c the ship needs 36 AU to stop at rated power and
  is already at 29 AU. Cut at day 11 it stops 20 AU beyond, at 65 AU, at the edge of the main Kuiper belt. If the crew turns the ship
  with the drive still running away (the told turn), the saturated drive stops it in 7.4 days and 21 AU, at 50 AU, but at up to 1.85 G.
- **Reaction mass.** The runaway spends the return. Cut at day 11, 323 t is left of the 4,334 t the reference mission has at the
  anchorage (7 %). The told 7.55 days leaves 3,092 t, enough to come home faster than the reference (the return is not spent).
- **Journey duration.** Out: the stop comes on day 23 instead of day 25, so the runaway does not shorten the trip out. Home: 237 days
  from 65 AU at 465 km/s (or 73 days back to the anchorage first), against 25 days. The return grows from weeks to most of a year, and
  the last half day of burn decides between months and years: cut at day 11.4, the way home takes about eight years.
- **Survival.**
  - Load: cut at day 11 with rated braking, the peak is 1.24 G, just inside the natural crew's sustainable 1.25 G, and both a natural
    and a Burn Stack crew hold. The turn at saturation reaches 1.85 G: past a natural crew's operational (1.46 G) and passenger (1.85 G)
    limits, so only a Burn Stack crew stays in control. Strength holds throughout (Fortress-F, 10 G core; everything stays under the
    1.5 G sustained case except the turn).
  - Dust: at 0.031 c each grain carries 3.9 times the energy of the reference cruise; the Brow stops grains only up to 1.9 µg instead of
    7.3 µg, and at 40 AU the ship meets 3.1 times as many breaching grains per square metre per AU (0.066 against 0.021). The Brow's
    layer thicknesses are OPEN in canon; the overshoot also takes the ship through 20 AU of belt the reference never flies.
  - Provisions: the return of 0.6 years sits inside any provisioning sized for the narrative six-year mission (owner 2026-11-27:
    provisions per mission, modular). An eight-year return (cut at 11.4) does not.
- **Return.** Every cut up to day 11 comes home under its own power, slowly. A return at the reference speed needs about 3,700 t of
  reaction mass from somewhere: a depot or ice processing at the anchorage would close it, and nothing in canon provides it yet.

## Questions for the author

- **M1 The ending.** Day 7.55 (the told length) keeps the return; day 11 spends it (323 t, a 237-day way home); day 11.4 strands the
  ship for years. Which does the story want?
- **M2 The turn.** Does the crew turn the ship with the drive still running away (1.85 G, a Burn Stack crew only, stops 14 AU nearer),
  or cut the drive and brake at rated power?
- **M3 The overshoot.** A day-11 cut stops 20 AU beyond the anchorage. Is the anchorage farther out than 45 AU in the story, or is the
  overshoot part of it?
- **M4 Reaction mass at the anchorage.** Should the anchorage be able to resupply about 3,700 t (for example from ice), which would make
  the reference return possible again?

Run: `python3 lab/studies/first-ignition-d/mission.py`; tests `python3 -m unittest discover -s lab/studies/first-ignition-d/tests`.
