<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | What acceleration can a natural human take, for how long, and what do the seven Burnmods have to change for 3 G burns and 10 G emergencies? |
| Model base | main 11f1e94 |
| Open owner questions | None blocking (Project FORTRESS mandate 2026-12-02). For information: the author adopted the Burnmod mechanisms (Working) and the crew capability reference (PROVISIONAL, ship envelope unchanged at 1.5 g) on 2026-12-06 (issue #17); they become canon once written to Technology, S&E, Tale, Wild Zones and Culture (`CANON_WRITEBACK.md` section 4). |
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
  4.7 mmHg per G lying down; the baroreflex adds up to about 50 mmHg with a 15 s lag (refitted 2026-12-05, FX-M4: gradual onset 4.9 Gz, rapid onset 3.9 Gz, a gap of about 1 G); vision goes when systolic pressure at the eye falls to
  about intraocular pressure; the brain holds about 5.5 s of oxygen. Checks: relaxed vision loss near 4.2 Gz at rapid onset, no
  loss of consciousness earlier than 5 s at any load (Whinnery and Forster 2013), 9 Gz for 15 s with anti-G suit and straining.
- Lung under chest load: saturation 86 % at +6 Gx breathing air after 2 min (Pollock et al. 2021).
- Slow part: seven endurance clocks, T = A / (g_eff - g0)^n. The breath clock is fitted to the average lying-down voluntary
  tolerance curve after Chambers 1963 as printed in the NASA Bioastronautics Data Book (1973, fig. 4-25: 12 G 1 min, 10 G 2 min,
  8 G 5.6 min, 6 G 18 min) and to +4 Gx withstood for up to an hour (Bondurant 1958, Miller 1959); 2 G for 24 h in a reclining seat
  (Clark 1960) is reached without a limit. The other six natural clocks are ESTIMATES: no human has spent
  more than a day above 2 G, so every multi-day number here is an extrapolation and says so on the page.
- Source check (FX-H2, 2026-12-04): every anchor says what was actually read (`checked`, `read`): `original` (NASA TN D-337,
  Creer, Smedal and Wingrove 1960), `secondary` (NASA SP-3006 Bioastronautics Data Book 1973, ch. 4, read in full; the Chambers
  curve read off fig. 4-25), `search` (excerpt only) and `recalled` (Stapp, not re-read). The re-read corrected two things: the
  24 h at 2 G record is Clark 1960 (reclining seat; rotational illusions and discomfort), and the average lying-down curve is
  longer at 6 and 8 G than the earlier fit (18 and 5.6 min, not 9 and 4), so the breath clock was refitted (A 50,658 s, n 2.8,
  threshold kept at 1.6 G). The DTIC originals (Chambers NADC-MA-6219, Bondurant WADC TR 58-267) still refuse automated
  download; their abstracts in FAA AM 63-30 agree (trunk inclined 25°, limit by breathing below 10 G and by sight above).

**Fiction Delta.** Canon gives names, order, source Wild Zone and date (Wild Zones `08_BURN_SOURCE_MAP` A5:G12; Culture
`40_BODY_BIOMOD` row 4; Tale `04_TECH_LINEAGE` row 9, LOCKED: "Crew can exploit strong acceleration without inertia
disappearing"). Canon gives no mechanism and no number. Decisions made here:
- One Burnmod per endurance clock, in canon order: Breath, Burn Heart, Vascular Flow, The Web, Bone, Deep Blood (everyday
  name for the Blood / Metabolic Mod, author decision 2026-12-06), Neural Cradle.
- The stack has no muscle mod. Standing under load is given to The Web (elastic, tendon-like support), so Bone stays a bone mod.
- Couplings: Burn Heart without Vascular Flow, Bone without The Web, Breath without Burn Heart and The Web without Bone each load
  another system; every mod raises resting energy use and Deep Blood takes most of it back.
- Nothing circumvents the blood column: 10 G upright would need about 255 mmHg at the heart for full vision, so emergency burns are flown lying
  down. That is a ship requirement (couches aligned with thrust at every burn station), passed to the Fortress architecture.

**Result (model, not canon).** Natural human: works at 9.6 G for a minute lying down, 4.1 G for an hour, 1.8 G for 7.55 days lying, 1.3 G upright.
Full stack: 18 G for a minute and 5.1 G for 7.55 days lying; 3 G lived through with up to 16 h a day upright (limit 3.9 G); 10 G
for about an hour on a couch. The owner's starting targets (3 G for days, 10 G for 60 s) are met with margin. These are crew numbers, not a ship
envelope: the ship stays at its 1.5 g design envelope, and 10 G for 60 s is a conditional Fortress-F emergency case (author decision
W2, 2026-12-06; the earlier "3 G sustained, 10 G emergency" ship proposal is withdrawn).

**Unknowns.** The six estimated natural clocks; recovery times; individual variation (the model is one median adult); repeated
exposure; jerk and vibration; off-axis and rotating loads; children, age, pregnancy; long-term cost of each mod.

**Run.** `python3 lab/studies/human-acceleration/model.py` (writes `results/human_g.json`, about 20 s), then
`python3 lab/studies/human-acceleration/tests/test_model.py`.
