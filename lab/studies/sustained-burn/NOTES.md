# Sustained burn: the working week under thrust (FX-M5)

| Kind | Status | Question | Model base | Open owner questions |
| --- | --- | --- | --- | --- |
| Study | ACTIVE | Under days of steady thrust, at what load does a crew still survive, stay conscious, do its daily work, and keep it up? | main c1a7672 (human-acceleration after the FX-M4 refit) | none blocking |

**Function.** Remaining conscious is not a successful multi-day burn. This study runs the body model of
`lab/studies/human-acceleration` (the same `step()` the pages run) through a working day and keeps four verdicts apart:
SURVIVES, CONSCIOUS, OPERATIONAL (watch and maintenance done at capability >= 0.5, arms usable for repairs and meals, every day),
SUSTAINABLE (operational, no body system gains strain at any time of the night, the strain carried into each morning does not
grow, no hours above a strain of 0.5). A crew member who loses consciousness is laid flat for the rest of the week, so survival is
still followed.

**Fixed constraints.** The body model and its evidence classes (no change here). OPERATE_CAP 0.5.

**Design freedom (PROTOTYPE, ESTIMATE).** The day: 8 h sleep lying flat, 8 h watch in the couch at 65 degrees, 2 h maintenance on the
feet, 6 h meals, hygiene and exercise half reclined. A block is done at 95 % of its time. Arms usable at motor >= 0.5. Harm proxy:
hours above strain 0.5 (no data exist for tissue injury after days above 2 G). Steady: morning strain growth <= 0.01 a day.

## Results (7 days, `results/sustained.json`)

| Highest steady load | Passenger, lying | Conscious, working | Doing the work | Sustainable |
| --- | --- | --- | --- | --- |
| Natural body | 1.85 G | 1.46 G | 1.46 G | 1.25 G |
| Full Burn Stack | 5.16 G | 4.04 G | 4.04 G | 3.32 G |
| Stack, Burn Heart at half | 3.62 G | 2.70 G | 2.70 G | 2.53 G |
| Stack, Breath failed | 2.01 G | 1.98 G | 1.98 G | 1.57 G |

- **Conscious is not sustainable.** For every body the sustainable limit sits 0.2 to 0.7 G below the conscious one. Above it the
  crew works for a few days and then loses consciousness (natural, 1.5 G: heart strain grows 0.10 a day, lost on day 4).
- **Posture is the first gap.** A natural crew lying still lives through a week at 1.85 G; the same crew keeping watch and
  repairing the ship loses consciousness above 1.46 G.
- **A 1.5 G cruise needs the Burn Stack** (natural sustainable 1.25 G). FDA Phase III flies the cruise at 1.5 g through FD-S1, so
  this is a crew requirement of that drive plan, not of the released WSI-1.1 (0.14 to 0.37 G).
- **3 G for days is sustainable only with a full, maintained stack** (3.32 G, margin 0.3 G). Burn Heart at half health fails at 3 G
  on day 1; the Breath Mod failed limits the crew to 1.57 G. Burnmod maintenance is a mission-critical system.
- **In this model the work stops when consciousness does**: capability stays above the working threshold until a body system
  reaches its endpoint, so OPERATIONAL equals CONSCIOUS. The gaps are posture (passenger to working) and recovery (working to sustainable).
- Natural at 1.25 G is sustainable for the week but its metabolic strain creeps (0.005 a day; the endpoint would be near day 185 at
  that rate).

## Not modelled

Sleep quality, arousal and breathing during sleep; tissue injury (proxy only); food, water and gut function beyond energy; Burnmod
maintenance beyond fading health. The page states these beside the results.

## Page

engineering/human-g/ section "A working week under thrust": web/engineering/week.js plays the week (time compressed 7,200 times,
one day in 12 s, labelled) on web/engineering/week-model.js, a mirror of `run()` and `verdicts()`; `tools/web_check.py` compares
the page's verdicts with this study for every body at 1.5 G and 3 G.

    python3 lab/studies/sustained-burn/model.py          # about 15 s; writes results/sustained.json
    python3 -m unittest discover -s lab/studies/sustained-burn/tests
