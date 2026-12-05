# Burn campaign: when the first manoeuvre is not enough (FX-E10)

| Kind | Status | Question | Model base | Open owner questions |
| --- | --- | --- | --- | --- |
| Study | ACTIVE | Across linked burns (repeated emergencies, a surge, a failure fixed by hand), what does the crew's body decide, and where does the ship decide instead? | main c1a7672 + first-ignition, sustained-burn, FDA Phase III CP1 working values | none blocking |

**Function.** One body lives through a sequence on the Fiji Drive ship: 6 h of ordinary 1.5 G thrust with an hour of inspection on
the feet; a committed 10 G emergency (45 s) whose track update, 40 s in, asks for 60 s; 20 min of recovery; a 3 G surge to regain the
trajectory, during which a hot-loop cell fails and must be isolated by hand on the feet within 15 min, and which the crew should cut
at 45 min to keep the reserve; a second 10 G emergency that must be re-armed within 30 s. Strain carries from one event to the next.

**Automation keeps working.** Every committed burn is flown to its end whether the crew is conscious or not. What it does not do is
new judgment (extend, re-arm, trim the surge) or the valve-block repair (PROTOTYPE layout without a remote actuator there: a named
limited-automation choice). Each needs capability >= 0.5; the repair also needs arms and an upright posture. The natural body is the
unchanged model of `human-acceleration`; nothing is weakened for the scenario.

**Two settings.** A fresh crew on the designed ship (base 0.5 G), and the same events on day 10 of the First Ignition candidate after
nine working days under the rising load (base 1.25 G).

## Results (`results/campaign.json`)

| Setting, body | Tasks | Lowest capability | Strain at the end | Hours in harm range | 10 G work left after (fresh) |
| --- | --- | --- | --- | --- | --- |
| Fresh, natural | 5 / 5 | 0.40 | 0.64 (bone) | 0.6 | 6.7 s (45 s) |
| Fresh, full stack | 5 / 5 | 0.86 | 0.00 | 0 | 1,374 s |
| Fresh, Burn Heart at half | 5 / 5 | 0.85 | 0.02 | 0 | 799 s |
| Ignition day 10, natural | 4 / 5: re-arm lost | 0.32 | 0.89 (bone) | 0.6 | 3.8 s |
| Ignition day 10, full stack | 5 / 5 | 0.86 | 0.01 | 0 | 1,368 s |

- **A natural crew can do the campaign once, by spending itself.** It finishes with 89 % of its bone endurance used on day 10 of
  the runaway (64 % fresh), loses the second re-arm on day 10, and is left with seconds of working time for a third emergency.
- **The stack does it with margin.** Twenty minutes of working time at 10 G remain after the campaign.
- **Then the ship decides.** After the trimmed campaign 45 t of the 839 t reserve are left; a third 10 G minute needs 131 t. When the
  plan is not enough a third time, the Burn Stack crew is limited by reaction mass, the natural crew by its own body.
- The upright repair at 3 G is where the natural strain comes from (bone channel). Whether a person can stand and work for ten
  minutes at 3 G is outside the measured data (ESTIMATE, motor limits).

    python3 lab/studies/burn-campaign/model.py      # about 25 s
    python3 -m unittest discover -s lab/studies/burn-campaign/tests
