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
  profile at two time steps; the page's JavaScript model against the Python reference on 44 holds; and (FX-M4 remainder) the
  pages' compressed clocks, onset and jerk, posture changes in a run, repeated exposure, degraded and failed Burnmods, grid edges.

## Results

| Can keep working | 1 minute | 1 hour | 7 days |
| --- | --- | --- | --- |
| Natural, lying | 9.5 G (8.0 to 10.8) | 4.1 G (3.8 to 4.5) | 1.7 G (1.5 to 1.9) |
| Natural, upright | 3.9 G (3.6 to 4.1) | 2.1 G (1.7 to 2.7) | 1.3 G (below 1.25 to 1.4) |
| Full Burn Stack, lying | 18.0 G (15.8 to 20.8) | 8.6 G (7.7 to 9.6) | 5.2 G (5.0 to 5.3) |
| Full Burn Stack, upright | 10.5 G (10.4 to 10.5) | 7.9 G (6.2 to 9.9) | 2.9 G (2.7 to 3.0) |

- **The bands are narrow in G although the clocks are uncertain by a factor of three.** Endurance falls with a power of the load, so
  a factor of 3 in time is about a factor of 1.5 in load at most. The conclusions do not rest on the exact clock constants.
- **Short limits are a matter of definition.** The one-minute limit moves most with the ability counted as "able to work" (8.4 to
  10.8 G natural) and with the load at which the arms stop being usable. It is not a physiological cliff.
- **The reference week-long natural value is at the optimistic end** (1.85 G against a median of 1.70). In 45 % of samples no load
  on the grid (1.25 G and up) could be worked through for a week upright: the model does not settle whether an unmodified person
  can live on their feet above 1.25 G.
- **Statements that hold:** a natural crew cannot keep working through 10 G for 60 s (88 % of samples) but stays conscious (100 %);
  a full Burn Stack crew can (100 %); breathing fails first at 6 G lying (99 %); the Breath Mod moves that limit to another
  system (80 %); a natural crew can lie through a week at 1.5 G (98 %), which is the end of the canon cruise burns, so the
  "no margin" finding of fortress-propulsion stands.
- No single lever at the end of its range reverses any of these statements; the reversals need several at once.

## Audit

- Page model against reference: 96 values on 32 holds, no difference, same cause of failure in every case.
- Closed form against stepping ten times longer: at most 0.01 %.
- Time step: against 0.025 s, the reference step of 0.1 s changes a hold time by at most 3 % (0.2 s: 5 %, 0.05 s: 1 %).
- Emergency profile: lowest ability to work identical at 0.1 s and 0.02 s (0.395 natural, 0.859 stack).

### FX-M4 remainder (2026-12-04)

- **Compressed page clocks.** The Burn's runs (up to x96, sub-steps up to 0.32 s at a slow frame rate) report each chapter's limit
  within 0.9 % of fine stepping; the Human limits ride (up to x1,028, sub-steps up to 2.6 s) within one 0.1 s step (2 % of a 3 s
  limit). The fast clock is only used once the reflexes have settled.
- **Onset and jerk.** Sitting up, a faster onset lowers the tolerance, as it must: natural 4.2 G at 0.1 G/s, 3.9 G at 1 G/s, 3.7 G at
  6 G/s; full stack 10.5 G down to 5.7 G at 6 G/s (the Burn Heart has more pressure but the same reflex speed). The natural
  gradual-minus-rapid difference is 0.3 G; the centrifuge pattern is about 1 G (RECALLED, not re-read). **Finding: the model's
  baroreflex is too quick to punish rapid onset; open until the source is read.** **Refit 2026-12-05:** baroreflex lag 8 to 15 s, its pressure 25 to 50 mmHg.
  Sitting up, natural, operate endpoint: 4.9 G at 0.1 G/s, 3.9 G at 1 G/s, 3.7 G at 6 G/s, a gap of 1.07 G. Evidence (search excerpts only,
  the originals not read: PubMed and DTIC refuse automated download from this session): relaxed rapid-onset tolerance about 3.6 to 3.7 Gz
  (PubMed 30126512); relaxed gradual-onset tolerance 5.4 Gz before and 4.5 Gz after a high-G exposure at 0.067 G/s (DTIC ADA275204).
  Lying down nothing that matters moves (the column is a fifth as tall); sitting up, the natural crew stays conscious for a minute to 5.6 G
  instead of 5.0 G. Lying down, a slow onset means minutes on the ramp,
  and the slow channels tire on the way up (natural 10.0 G at 0.1 G/s against 10.7 G at 1 G/s): time under load, not an onset
  effect. Jerk has no term in the model; a smoothstep ramp and a linear one of the same length differ by 0.05 %.
- **Changing orientation in a run.** Fatigue carries across a change of posture without a jump (largest step 1e-5). Folding back
  from upright to lying under 4 G works; sitting up again under load is an instant onset after the reflex has relaxed, and gives the
  run's lowest ability to work (0.22 against 0.35 for a ramped upright run; full stack at 10 G: a momentary blackout). A 0.25 s step
  moves that minimum by 0.02.
- **Repeated exposure.** Two 8 G holds lying, natural: the second lasts 106 s right after the first (first: 168 s), 127 s after 2
  minutes' rest and the same as the first after 10 minutes. Never longer, recovering monotonically.
- **Degraded Burnmods and simultaneous failures. Error found and fixed:** a failed Burnmod (health 0) still counted as fitted for the
  couplings and the metabolic load, so a dead Vascular mod gave a different body from no Vascular mod (hold times off by up to
  264 %). Couplings and metabolic load now follow each mod's health, in the Python reference and the page model alike; a failed mod
  is now exactly the body without it, and the stack never gets better as health falls. The degraded-stack lever on Human limits had
  shipped with the error (only below 100 %). **Finding:** with the declared couplings, losing both of a coupled pair is better than
  losing one (Heart with Vascular, Web with Bone, Bone with Metabolic): if the Vascular mod fails, the Burn Heart over-pressures
  natural vessels. An operating rule for the fiction, not a numerical error.
- **Grid edges.** The pages read limits off a 48-point grid. At the durations shown (1 min, 1 h, 1 day) it agrees with bisection on
  the model within 0.6 %; at a vision cliff (stack upright at 10 s or 10 min) within 7 %, half a grid step. **Error found and
  fixed:** when the top of the grid (40 G) still held, the reading stopped one point short (37 G); it now returns the edge, shown as
  "over 40". The only headline it moved is the full stack upright, conscious for a minute (37 to over 40 G).
- Page model against reference: now 44 holds including degraded stacks, no difference.

This verifies the arithmetic. It is not a validation of the physiology: six of the seven clocks have no human data behind them.

## Not done here

Alternative formulations of the clocks (other than the power law) and the rapid-onset baroreflex refit remain in TODO section X.
