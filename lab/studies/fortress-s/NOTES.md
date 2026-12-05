# Fortress-S: what 3 G for days would buy, and which lever could deliver it (FX-S7)

| Kind | Status | Question | Model base | Open owner questions |
| --- | --- | --- | --- | --- |
| Study | ACTIVE | Beyond fortress-sprint's 12.7x: does any lever (propulsion, exhaust velocity, FD-S1, thermal, structure, beamed power, mission architecture) close 3 G for days, and is it worth it? | main c1a7672 + FDA Phase III CP1 reverse sizing | none blocking |

**Function.** Treat the 12.7x specific power of `fortress-sprint` as a finding to investigate, not a delta to adopt. Physics fixed:
P = m a ve / 2, the rocket equation, sigma T^4. Drive values: the Fiji Drive study's reverse sizing (working values, imported).

## Results (`results/fortress_s.json`)

| Lever | Result | Closes |
| --- | --- | --- |
| More drive power | 6.9x the 0.5 g fusion power (8 PW); 320 GW absorbed needs 4,127 K on the same blades, or 3.1x the blade area at 3,000 K | no |
| Another exhaust velocity | the mission optimum is canon ve (1.001x): lowering it costs propellant faster than it saves power | no |
| FD-S1 held for days | about 17,000 t of reaction mass a day at the 0.5 g ship's power | no |
| Absorb less, run hotter | blades at 2,600 K and a 4x cut of the absorbed fraction still need 7.2x the drive's specific power (8x cut: 4.5x) | no (Fiction Delta pair, not adopted) |
| Structure | 253 t; the braced core of Fortress-F already carries 10 G | yes |
| Beamed power at departure | moves the 8 PW plant off the ship, but needs petawatts held on the ship for 1.67 days over about 2 AU, and nothing at the return end | no (SPECULATIVE, Track R direction) |
| Mission architecture | at 0.5 g the four burns cost 23 days of a six-year trip (1 %); 3 G saves 19 days (0.9 %) | not worth it |

**Verdict.** Fortress-S is not a ship to build. Sustained 3 G is purely a power and heat problem (energy and propellant per tonne do not
depend on the acceleration), no lever closes it on the ship, and it saves under one percent of the trip. 3 G stays a surge of Fortress-F
(FD-S1, about an hour, 708 t). Fortress-S is kept as a named technology requirement: drive specific power x7 with a 4x cut of the
absorbed fraction, or beamed power at departure. The crew side is not the limit: a full Burn Stack sustains 3.32 G for a week
(`sustained-burn`).

    python3 lab/studies/fortress-s/model.py
    python3 -m unittest discover -s lab/studies/fortress-s/tests
