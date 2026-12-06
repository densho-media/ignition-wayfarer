# First Ignition on Concept D: mission consequences (XA-1, decision packet)

| Kind | Status | Question | Model base | Open author questions |
| --- | --- | --- | --- | --- |
| Study annex | FOR AUTHOR DECISION, not canon | What does each ending of the Concept D runaway cost the mission: the 0.016 c reference, a cut at 7.55 days, an uncontrolled burn to day 11? | `mission.py` → `results/mission.json`, on `model.py` (FX-E12) and FDA Phase V (a262613) | A1 to A5 below |

Nothing here changes canon, Drive, the story, the released WSI-1.1 or production geometry. Three kinds of statement are kept apart:
**CANON** (Drive owner values as captured in `data/wayfarer_3d.toml`), **MODEL** (predictions of the lab models, with their evidence
class) and **PROPOSED** (changes the author may adopt; none is applied).

Run: `python3 lab/studies/first-ignition-d/mission.py`; tests: `python3 -m unittest discover -s lab/studies/first-ignition-d/tests`.

## 1. Canon

- **S&E Model 20_FIRST_IGNITION (BASELINE, DERIVED result):** linear ramp 0 to 1.5 g, reaching the LOCKED 0.016 c in 7.548 days over
  6.97 AU (`[mission.first_ignition*]`). The 7.55 days are therefore canon from S&E, not only a human-acceleration target.
- **Tale `13_FIRST_IGNITION`:** a self-reinforcing drive, rising acceleration, radiator cells isolated, a control fight, a failed
  shutdown, the turn, and braking that spends the return mass. No numbers.
- **Mission duration 6.0 yr LOCKED** (S&E 02_SHIP_INPUTS); the owner treats it as narrative (2026-11-27). No destination is canon.

These two canon sources already disagree with each other: a burn that stops at 0.016 c needs only the planned braking, so it cannot
spend the return mass. Concept D does not create this tension; it makes it measurable.

## 2. Model: the three endings (Phase V plant, each lattice at saturation, 1.67x)

Floors: *burnout* = FDA dry mass plus its 207 t unusable residual; *operational* = burnout plus the 126 t emergency-minute reserve that
FDA holds on every crewed leg. The earlier study burned to the bare dry mass, which is 199 t optimistic.

| | REF reference burn | CUT at 7.55 d | RUN to day 11 |
| --- | --- | --- | --- |
| Acceleration | 0.50 → 0.61 G over 10.25 d (planned) | 0.83 → 1.08 G | 0.83 → 1.24 G |
| Peak speed, burn distance | 0.0160 c, 13.7 AU | 0.0202 c, 12.6 AU | 0.0314 c, 27.9 AU |
| Structure (Fortress-F, LC1 = 1.5 G for days) | 41 % of LC1, margin 10.6 | 72 %, margin 5.6; 48 h above 1 G | 83 %, margin 4.7; 131 h above 1 G |
| Crew (sustained-burn model) | natural and Burn Stack sustainable | both sustainable | both sustainable; natural strain starts to grow (0.0003/day), at its 1.25 G limit on day 11.1 |
| Heat | 2,545 K, 246 h, 50 PJ | 2,876 K (ceiling 3,000 K; 15.5 % of cells may be lost), 181 h, 60 PJ | 2,876 K, 264 h, 88 PJ |
| Reaction mass left (burnout / operational) | 6,921 / 6,795 t | 6,142 / 6,016 t | 4,224 / 4,099 t |
| Braking at design power | 8.4 d, stops | 9.7 d, stops | 12.3 d; operational floor **4.4 km/s short**: stopping takes 1.6 t of the emergency reserve |
| Return cruise (burnout / operational) | 0.0160 / 0.0154 c | 0.0119 / 0.0113 c | 0.0006 c / none |
| Round trip to a 45 AU anchorage* | 48 / 49 days | 48 / 49 days | stops 18.7 AU past it; 1.8 yr home / cannot stop |
| Round trip to 3,014 AU* | 6.00 / 6.11 yr | 6.42 / 6.63 yr | 82.5 yr / cannot stop |

\* No destination is canon and no stay is counted. 45 AU is the Kuiper anchorage the Vertex 2.6 dust model and the earlier, unmerged
day-11 study (`claude/project-thread-492erk` bba94e7) assumed (24_ROUTE_EVENTS position OPEN); 3,014 AU (0.048 ly) is where the reference
mission takes the LOCKED 6.0 years. At 1,000 AU: REF 2.02, CUT 2.15, RUN 27.4 yr. At a near anchorage the 7.55-day ending costs no time;
the return speed matters only for far destinations. This packet supersedes bba94e7: its day-11 figures (323 t left, 465 km/s home) are
the bare-dry-mass bound here; holding the residual leaves 124 t and 177 km/s, holding the reserve leaves the ship unable to stop.

**Earlier figures corrected.** `CANON_RECONCILIATION.md` said the 7.55-day cut "comes home at 0.0256 c": that is the delta-v left
after stopping, which a return (accelerate and brake again) halves, so 0.012 to 0.013 c. The FX-E4 "stop and return at the cut speed"
deadline counted only two of the three burns it needs. The latest cut that still stops is day 11.4 only to bare dry mass; it is day
11.17 with the residual and day 11.0 with the reserve held. Day 11 is the edge, not a margin.

**The cut-day ladder** (operational floor, 3,014 AU): cut on day 6.0 → 0.0156 c, return 0.0158 c, 6.1 yr; 7.55 → 0.0202 c, 0.0113 c,
6.6 yr; 8 → 0.0215 c, 0.0099 c, 7.1 yr; 9 → 0.0247 c, 0.0067 c, 9.1 yr; 10 → 0.0280 c, 0.0034 c, 15.6 yr; 10.9 → 0.0311 c, 0.0003 c,
140 yr. A full 0.016 c return survives only a cut by day 5.9 to 6.5, before the runaway passes 0.016 c. Every later day costs return speed,
and the cost steepens towards day 11.

**The reference mission itself has almost no margin.** Four 0.016 c burns close with 5 t above burnout and no reserve (FDA: 0.016011 c);
holding the emergency reserve, the return legs drop to 0.0154 c (6.11 yr). Any runaway that overshoots 0.016 c therefore spends return
mass.

**The canon ramp does not fit the plant.** The S&E 0 to 1.5 g linear ramp needs 2.45x design jet power at its end and radiators at
3,158 K, beyond both the 1.67x saturation and the 3,000 K ceiling. A power-held runaway at fixed exhaust velocity starts high (0.83 G)
and climbs only as the tank empties (a few per cent a day); it reaches 1.5 G on day 14.9, past the last day it can stop.

### Uncertainty (`sweep` in the results)

| Input | Range | What moves |
| --- | --- | --- |
| Saturation level | 1.38x (FX-E4 consistent case) to 1.67x | CUT 0.0163 to 0.0202 c; RUN 0.025 to 0.031 c; last stop day 11.0 to 13.8 |
| Propellant floor | dry / burnout / operational | last stop day 11.43 / 11.17 / 11.00; CUT return 0.0128 / 0.0119 / 0.0113 c |
| Plant | Phase V adopted (0.5 g) / Phase VI candidate (0.25 g, not accepted) | Phase VI halves the power: the 7.55-day cut reaches only 0.008 to 0.009 c (below mission speed), 0.016 c comes on day 12 to 15, the last stop day is 21 to 27 |
| Not modelled | | fatigue life (full FE open, Fortress-F XR-1), dust at above 0.016 c (dust study goes to 0.016 c), radiator cell losses during the event, braking with one pair, crew deconditioning in the coast |

The plant is the largest uncertainty: the story's day count scales roughly with 1 / design jet power. Any canon day number should be
written after the FDA production plant is accepted.

## 3. The preferred candidate

S2, the hub common mode (`NOTES.md`): one drifting hub protection reference makes all four saturated engines read as on plan, so no
local trip fires and the shutdown is reported complete against a moved set point; the crew fights back by pulling the hardwired trip
lines, a pair at a time. It needs no suspended physics, gives days of rising acceleration, stays inside Fortress-F, the radiator ceiling
and the crew's sustainable envelope until about day 11, and its ending is set by when the crew stops it. That last property is why the
ending is the author's choice and the numbers above are its price list.

## 4. Questions for the author and their consequences

- **A1 Return mass.** (a) Cut near 7.55 d: the S&E day count holds, speed 0.0202 c (not 0.016 c), the return slows to 0.011 to 0.012 c
  (+0.4 to 0.6 yr at 3,014 AU); the Tale's "braking spends the return mass" becomes "costs a third of the return speed". (b) Run toward
  day 11: the Tale holds literally; the ship barely stops (it eats into the emergency reserve) and has no return without new propellant
  at the destination: a one-way ship. (c) Cut near 9 d: a middle ending, return at 0.0067 c, about 9 years at 3,014 AU. (d) Keep 7.55 d
  and add a named loss of reaction mass (for example hydrogen vented to save the hot loop): losing about 1,100 t slows the return to
  0.008 c, and about 3,600 t (a third of the tank) leaves only enough to stop. It must be a physical event in the story, not a book entry.
- **A2 The ship.** All three need Fortress-F: the released WSI-1.1 structure (0.19 G) would carry 3.2x its case in the planned burn and 5.7 to 6.5x in the runaway endings. Is the Y155 ship Fortress-F?
- **A3 The mechanism and the independent reference.** Adopting S2 means the Y155 hub sets every engine's protection reference. Its lesson,
  an independent absolute trip reference inside each engine (the hub may command a shutdown but never set the reference), removes this
  common mode from every later flight; it is a later design change to FDA's hub, not a property of the Y155 ship. Adopting it makes First
  Ignition the reason Wayfarer's protection is distributed.
- **A4 The crew.** The model shows no harm in any ending: a natural crew stays sustainable to day 11.1 and operational to 14.4. Showing
  strain is a story choice, carried by the days above 1 G (48 h at 7.55 d, 131 h at day 11), sleep in the couch and the braking burn
  weeks or years later, not by injury.
- **A5 Canon kinematics.** The S&E linear 0 to 1.5 g ramp cannot be flown by Concept D. Replace it in 20_FIRST_IGNITION with the D
  profile of the chosen ending (start 0.83 G, rise with the tank), or keep the ramp and leave the plant unnamed? Wait for the accepted
  FDA plant before writing any day number.

## 5. Proposed changes (none applied)

1. S&E `20_FIRST_IGNITION`: the D runaway profile and the chosen cut day, its speed and distance, in place of the linear ramp (A5).
2. Tale `13_FIRST_IGNITION`: the return cost in the words of the chosen ending (A1).
3. Fortress-F named as the Y155 configuration (A2); the independent engine reference as the post-event lesson (A3).
4. Research carried forward: the 0.016 c reference closes with no reserve (FDA / XR-2); fatigue above 1 G for days (XR-1).
