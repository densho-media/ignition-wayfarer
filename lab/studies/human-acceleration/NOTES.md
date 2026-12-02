<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | What acceleration can a natural human take, for how long, and what do the seven Burnmods have to change for 3 G burns and 10 G emergencies? |
| Model base | main 11f1e94 |
| Open owner questions | None blocking (Project FORTRESS mandate 2026-12-02). For information: the proposed crew envelope (3 G sustained, 10 G for up to an hour on couches) and the Burnmod mechanisms are proposals until written to Technology and S&E. |
| Review | the page "Human limits" (`engineering/human-g/`) |

# human-acceleration: notes

Project FORTRESS (owner mandate 2026-12-02), first study: the Human Acceleration Envelope and the Burn Stack, as one model that
drives the page `engineering/human-g/` (`tools/story_human.py` writes it, `web/engineering/human-g.js` mirrors `model.py`).
Method: **Science Baseline / Fiction Delta**. The baseline is the unmodified human with today's equipment and stands without
IGNITION lore; the delta is the Burn Stack, adopted fiction with a named biological analogue and, where physics gives one, the
smallest change the target needs (`model.deltas()`).

**Function.** `step()` advances one body by `dt` under a load `g` at a posture; `hold()` gives the times at which work,
consciousness and survival end; `duty()` lives through days of upright work and lying rest. `params(mods, health)` builds any
configuration: natural, single Burnmods, partial stacks, the full stack, and a mod fading toward natural (`health`).

**Science Baseline.**
- Fast part, physics and measured physiology: the blood column between heart and eye is rho g h, 23.4 mmHg per G upright and
  4.7 mmHg per G lying down; the baroreflex adds about 25 mmHg within 8 s; vision goes when systolic pressure at the eye falls to
  about intraocular pressure; the brain holds about 5.5 s of oxygen. Checks: relaxed vision loss near 4.2 Gz at rapid onset, no
  loss of consciousness earlier than 5 s at any load (Whinnery and Forster 2013), 9 Gz for 15 s with anti-G suit and straining.
- Lung under chest load: saturation 86 % at +6 Gx breathing air after 2 min (Pollock et al. 2021).
- Slow part: seven endurance clocks, T = A / (g_eff - g0)^n. The breath clock is fitted to the lying-down voluntary endpoints
  (about 1 min at 12 G to 1 h at 4 G; 2 G for 24 h without a limit). The other six natural clocks are ESTIMATES: no human has spent
  more than a day above 2 G, so every multi-day number here is an extrapolation and says so on the page.
- Source check: this cloud session could search but not open the reports. Anchors marked `checked: search` were re-read in search
  results on 2026-12-02; those marked `recalled` (Chambers 1963, Bondurant 1958, Clarke 1959, Stapp) are from the literature as
  remembered and must be re-read against the originals (backlog FX-H2).

**Fiction Delta.** Canon gives names, order, source Wild Zone and date (Wild Zones `08_BURN_SOURCE_MAP` A5:G12; Culture
`40_BODY_BIOMOD` row 4; Tale `04_TECH_LINEAGE` row 9, LOCKED: "Crew can exploit strong acceleration without inertia
disappearing"). Canon gives no mechanism and no number. Decisions made here:
- One Burnmod per endurance clock, in canon order: Breath, Burn Heart, Vascular Flow, The Web, Bone, Deep Blood (working short
  name for the Blood / Metabolic Mod), Neural Cradle.
- The stack has no muscle mod. Standing under load is given to The Web (elastic, tendon-like support), so Bone stays a bone mod.
- Couplings: Burn Heart without Vascular Flow, Bone without The Web, Breath without Burn Heart and The Web without Bone each load
  another system; every mod raises resting energy use and Deep Blood takes most of it back.
- Nothing circumvents the blood column: 10 G upright would need about 255 mmHg at the heart for full vision, so emergency burns are flown lying
  down. That is a ship requirement (couches aligned with thrust at every burn station), passed to the Fortress architecture.

**Result (model, not canon).** Natural human: works at 9.3 G for a minute lying down, 1.8 G for 7.55 days lying, 1.3 G upright.
Full stack: 19 G for a minute and 5.1 G for 7.55 days lying; 3 G lived through with up to 16 h a day upright (limit 3.9 G); 10 G
for about an hour on a couch. The owner's starting targets (3 G for days, 10 G for 60 s) are met with margin; the proposed crew
envelope for the ship is 3 G sustained and 10 G emergency on couches.

**Unknowns.** The six estimated natural clocks; recovery times; individual variation (the model is one median adult); repeated
exposure; jerk and vibration; off-axis and rotating loads; children, age, pregnancy; long-term cost of each mod.

**Run.** `python3 lab/studies/human-acceleration/model.py` (writes `results/human_g.json`, about 20 s), then
`python3 lab/studies/human-acceleration/tests/test_model.py`.
