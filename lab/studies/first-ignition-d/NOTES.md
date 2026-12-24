# First Ignition on Concept D (FX-E12)

| Kind | Status | Question | Model base | Open owner questions |
| --- | --- | --- | --- | --- |
| Study | ACTIVE | How does First Ignition happen, and how does it end, on the owner-selected Distributed Fiji Crown (four local engines and a hub), over the whole mission? | main 45ff7f7 (first-ignition FX-E4, fortress-qualification) | the story owner decides whether the candidate becomes canon |

**Status: CANDIDATE, not canon.** Reviewed with the FDA thread (2026-12-05 15:06Z, Phase V f786957) and adopted with its correction.
Drive values are FDA Phase V adopted fictional design (a262613), IMPORTED as constants.

**On the published ship** (`ship.py`, `results/ship.json`, 2026-12-23): the same runaway on the 16,356 t, 21.8 MN ship gives 0.23 to 0.61 G, 0.016 c on
day 22 (the planned burn takes 36.9 d) and a last day to stop near day 39. The website page plays these numbers; the tables below stay on
the heavier 91 MN study ship.

## Result (`results/first_ignition_d.json`)

| Scenario | Load | Lasts | Verdict |
| --- | --- | --- | --- |
| S0 planned departure burn | 0.50 to 0.61 G | 10.3 d to 0.016 c | reference |
| S1 one engine runs away | 0.25 G on the other pair | | a fault: local trip plus hardwired partner trip, not the event |
| **S2 hub common mode** | **0.83 to 1.93 G** | **6.1 d to 0.016 c, 19.0 d to empty** | **preferred** |

**The common mode.** The hub distributes the clock and set point that every engine's local trip limits are referenced to. The reference
drifts with the hub temperature; all four lattices go hot together and each settles at its own 1.67x saturation; against the drifted
reference all four read as on plan, so no local trip fires, the gates stay open and the healthy field dumps are never called. The shutdown
command goes through the same reference. The hardwired partner links bypass the hub and stay healthy. (FDA: each engine has its own dump
ring; the hub's charging banks charge only, so no shared store can block a dump.) Lesson after the event: each engine gets an independent
absolute trip reference; the hub may command a shutdown but never set the protection reference.

**Whole mission.** Strength holds (1.93 G against the 10 G core); fatigue life is spent above the 1.5 G sustained case from day 14.9; the
released WSI-1.1 structure would be loaded about ten times over. Radiators need 2,876 K against the 3,000 K ceiling: 15.5 % of the cells
may be lost before the rest reach it. The event crosses the 1.02 G slosh crossing slowly (control notch and baffles). Natural crew:
sustainable to day 11.1, operational to day 14.4; a Burn Stack crew works throughout. Cut at the canon 7.55 days: 0.0202 c, and the ship can
still come home at 0.026 c; the latest cut that still stops is day 11.4 at 0.033 c.

**Crew intervention.** From the hub deck, inside the crew shadow, an engineer pulls the hardwired manual trip line to one engine's gating
block; the partner follows in 0.05 s and the ship flies on one saturated pair at half power and half heat.

Compared with FX-E4 on the Phase III single-core ship (0.83 to 1.80 G, 14.6 d to empty): same start, a higher end and five more days,
because the D ship carries the same tank on a lighter dry mass.

## Run

    python3 lab/studies/first-ignition-d/model.py
    python3 lab/studies/first-ignition-d/mission.py
    python3 -m unittest discover -s lab/studies/first-ignition-d/tests

## Canon reconciliation

`CANON_RECONCILIATION.md` compares the told Y155 First Ignition with this candidate quantity by quantity and lists the author questions (TODO X, XA-1). The candidate is not canon.

## Mission consequences (XA-1)

`DECISION_PACKET.md` (`mission.py`, `results/mission.json`) compares the 0.016 c reference, a cut at the canon 7.55 days and an
uncontrolled burn to day 11: speed, acceleration, structure, crew, heat, reaction mass, braking, return and journey time, with the
propellant floors held (FDA residual and emergency reserve) and the saturation, floor and plant swept. It corrects two earlier figures
(the return after a 7.55-day cut is 0.011 to 0.012 c, not 0.0256 c; the last cut that still stops is day 11.0 to 11.2, not 11.4) and finds
that the S&E 0 to 1.5 g ramp needs 2.45x design power, beyond saturation. Author questions A1 to A5 are there.

