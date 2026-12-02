<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | Project FORTRESS: which limits and statements of the human acceleration model survive when every estimated number is moved, and is the model's arithmetic sound? |
| Model base | main b5384f2 |
| Open owner questions | None blocking (Project FORTRESS mandate 2026-12-02). |
| Review | this note; the bands are shown on the Human limits page under "How far to trust this" |

# human-sensitivity: notes

Project FORTRESS packages FX-M2 (sensitivity) and FX-M4 (numerical audit), TODO section X. A study: it moves the numbers of
`lab/studies/human-acceleration/model.py` and reads the results; it adds no physiology and changes no geometry. Results in
`results/sensitivity.json` (`python3 lab/studies/human-sensitivity/model.py`, about 13 minutes).

## Method

- **What is moved.** The seven endurance clocks (constant by a factor of 3 either way for the six ESTIMATE clocks and 1.4 for the
  FITTED breathing clock, threshold load by 0.15 or 0.10 G, exponent by 0.3 or 0.15), nine body numbers that are estimates or fits,
  each Burnmod's endurance constant by a factor of 2, and the two thresholds the verdicts hang on (ability needed to work 0.4 to
  0.6, survival strain 2 to 3). The ranges are this study's judgment (`ASSUME`), not measured error bars.
- **How.** One number at a time to each end of its range (which lever moves which headline), then all numbers at once, 240 seeded
  samples (5 %, 50 %, 95 % of each headline; the share of samples in which each statement holds).
- **Audit.** Time step 0.2 to 0.025 s; the closed-form extension of the clocks against stepping ten times longer; the emergency
  profile at two time steps; the page's JavaScript model against the Python reference on 32 holds.

## Results

| Can keep working | 1 minute | 1 hour | 7 days |
| --- | --- | --- | --- |
| Natural, lying | 9.3 G (7.8 to 10.6) | 3.7 G (3.4 to 4.0) | 1.9 G (1.5 to 1.9) |
| Natural, upright | 3.9 G (3.6 to 4.1) | 2.1 G (1.7 to 2.7) | 1.3 G (below 1.25 to 1.4) |
| Full Burn Stack, lying | 19.3 G (16.9 to 22.2) | 9.0 G (8.1 to 10.4) | 5.2 G (5.0 to 5.3) |
| Full Burn Stack, upright | 10.5 G (10.4 to 10.5) | 8.1 G (6.2 to 9.9) | 2.9 G (2.7 to 3.0) |

- **The bands are narrow in G although the clocks are uncertain by a factor of three.** Endurance falls with a power of the load, so
  a factor of 3 in time is about a factor of 1.5 in load at most. The conclusions do not rest on the exact clock constants.
- **Short limits are a matter of definition.** The one-minute limit moves most with the ability counted as "able to work" (8.1 to
  10.4 G natural) and with the load at which the arms stop being usable. It is not a physiological cliff.
- **The reference week-long natural value is at the optimistic end** (1.85 G against a median of 1.70). In 45 % of samples no load
  on the grid (1.25 G and up) could be worked through for a week upright: the model does not settle whether an unmodified person
  can live on their feet above 1.25 G.
- **Statements that hold:** a natural crew cannot keep working through 10 G for 60 s (94 % of samples) but stays conscious (94 %);
  a full Burn Stack crew can (100 %); breathing fails first at 6 G lying (100 %); the Breath Mod moves that limit to another
  system (95 %); a natural crew can lie through a week at 1.5 G (98 %), which is the end of the canon cruise burns, so the
  "no margin" finding of fortress-propulsion stands.
- No single lever at the end of its range reverses any of these statements; the reversals need several at once.

## Audit

- Page model against reference: 96 values on 32 holds, no difference, same cause of failure in every case.
- Closed form against stepping ten times longer: at most 0.01 %.
- Time step: against 0.025 s, the reference step of 0.1 s changes a hold time by at most 3 % (0.2 s: 5 %, 0.05 s: 1 %).
- Emergency profile: lowest ability to work identical at 0.1 s and 0.02 s (0.395 natural, 0.859 stack).

This verifies the arithmetic. It is not a validation of the physiology: six of the seven clocks have no human data behind them.

## Not done here

Alternative formulations of the clocks (other than the power law), repeated exposure and recovery, sleep and nutrition in the
duty cycle (FX-M3), and the evidence ledger (FX-M1) remain in TODO section X.
