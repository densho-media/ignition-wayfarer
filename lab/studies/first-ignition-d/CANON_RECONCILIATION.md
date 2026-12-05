# First Ignition: the told story against the Concept D candidate

| Kind | Status | Question | Model base | Open author questions |
| --- | --- | --- | --- | --- |
| Study annex (FX-E12) | FOR AUTHOR DECISION | Where does the Concept D runaway agree with the told Y155 First Ignition, and where would the story have to change? | `results/first_ignition_d.json` (inputs 961e565bd8722905), Fortress-F `lab/studies/fortress-qualification` | A1 to A4 below |

The candidate is **not canon**. Canon (Tale of Wayfarer `13_FIRST_IGNITION`, read 2026-12-04) tells the event without numbers: a
self-reinforcing drive, acceleration outward, a thermal crisis in which radiator cells are isolated and the area shrinks, a control
fight channel by channel, a shutdown that fails, the turn, and braking that spends the return mass. The one number used here, the
7.55-day burn, comes from the human-acceleration targets (`sustained_days`), not from the Tale. Nothing below changes the released
ship, the Drive workbooks or the story; the author decides.

## Side by side

| Quantity | Told story | Concept D candidate (S2, all four lattices held at saturation) | Agrees? |
| --- | --- | --- | --- |
| Cause | self-reinforcing drive | each lattice follows its temperature to saturation (150 T, 1.67x power) and holds there; one drifted hub protection reference silences all four engines' local trips (FDA review 2026-12-05) | yes, with a named mechanism |
| Acceleration | outward, rising | 0.83 G at the start, 1.08 G at day 7.55, 1.27 G at day 11.4, 1.50 G at day 14.9, 1.93 G when the tank is empty (day 19.0) | yes |
| Speed | no number | 0.016 c on day 6.1; 0.0202 c at day 7.55; 0.033 c at day 11.4 | no conflict |
| Burn duration | 7.55 days (target, not Tale) | the event can run 19.0 days to an empty tank; it ends when the crew stops it | the story chooses when it ends |
| Shutdown | fails | the supervisor reports it complete against a moved set point; the dumps are healthy but never called | yes |
| Control fight, the turn | channel by channel, then the turn | the crew can pull one hardwired trip line per engine pair from the hub deck; each pair cut halves the thrust | yes, the lines are the fight |
| Thermal | cells isolated, area shrinks | radiators at 2,876 K against a 3,000 K ceiling; 15.5 % of the area may be lost before the ceiling | yes |
| Structure | no number | Fortress-F holds by strength (1.93 G against a 10 G qualification); from day 14.9 the event spends fatigue life above the 1.5 G sustained case. The released WSI-1.1 (0.19 G) would be loaded ten times over | needs Fortress-F |
| Crew | no number | full Burn Stack sustainable throughout; a natural crew stays operational to day 14.4 and sustainable to day 11.1 | no conflict |
| Reaction mass | spent by braking | 6,340 t left at day 7.55 (of 10,533 t) | see braking |
| Braking and return | braking spends the return mass | cut at day 7.55: the ship stops and still comes home at 0.0256 c. The return is spent only by a cut near day 11.4 (0.033 c), the latest cut that still stops | **conflict at 7.55 days** |

## The 1.93 G peak against the 1.5 G sustained qualification

Fortress-F is qualified for 10 G for a minute and 1.5 G for days (`fortress-qualification`, margins LC3 +0.02 and LC4 +0.01). The
candidate reaches 1.5 G on day 14.9 and 1.93 G only on day 19.0, with an empty tank. Every ending in which the ship can still stop
(cut by day 11.4, at most 1.27 G) stays inside the 1.5 G sustained case. Above 1.5 G the structure is not overloaded in strength,
which is set by the 10 G minute, but it spends fatigue life faster than the sustained case was qualified for: days 14.9 to 19.0 need a
fatigue check of the core, joints and deck cone (carried forward as Fortress-F research, TODO X). The 1.93 G figure is therefore the
end of an unattended run, not a load the told story needs.

## Questions for the author

- **A1 Return mass.** At the told 7.55 days the Concept D ship can stop and come home at 0.0256 c. Keep the return (the story changes),
  lengthen the event toward day 11 (the return is spent; 1.27 G), or keep 7.55 days and add a second loss of reaction mass the story
  names (for example propellant vented to save the hot loop)?
- **A2 The ship.** First Ignition needs the Fortress-F structure; the released WSI-1.1 cannot carry it. Is the Y155 ship the
  Fortress-F configuration?
- **A3 The mechanism.** Adopt the drifted hub protection reference as the common cause, and its lesson (each engine gets an
  independent absolute trip reference) as part of Wayfarer's later design?
- **A4 The crew.** The candidate needs nobody in the harm range if the crew carries the Burn Stack; a natural crew can still work to
  day 14.4. Should the story's crew show the strain of the days or not?

The playable page `engineering/first-ignition/` lets a visitor try these endings; it is labelled CANDIDATE.
