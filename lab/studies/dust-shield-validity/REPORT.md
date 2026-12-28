# Where the dust shield model loses support

## Result

**Stop claiming validation at 10 km/s.** That is the fastest a complete double-wall shield has been tested with grains whose shape is known. The ship cruises at 4,797 km/s,
480 times faster, and passes 10 km/s about two hours after departure on a leg of 150 days. None of the grains in the published dust count
arrives slower than 10 km/s. The whole count is extrapolation.

- **The rule is not validated below 10 km/s either.** It has been compared with tests there, and it is a rough, usually strict guess. Of 22
  tested walls that held behind a bumper that broke up the grain, it calls 15 failed. Of 11 that failed, it calls one safe.
- **The ship's own shield has never been tested at any speed.** Its gap of 2 m is 2.6 times the widest in the tests, and it is carbon, not
  aluminium.
- **Nobody can say today whether the published count is too high.** The rule is strict at test speeds. At cruise the answer depends on how damage grows with speed. In
  expected dust the options below give from fewer than one grain to about 73,000 grains past the Bow Shield on one leg. The published
  7,203 is one of them.
- **For a visitor:** the energy of a grain is certain. Whether the shield holds at cruise is unknown. The numbers show how large the problem
  could be, not how well the ship is protected.

## What was compared

The rule is the one behind Dust impacts, Dust protection and The 0.016 c leg (`lab/studies/dust-impacts`, unchanged). A front layer at
least a quarter as thick as the grain breaks it into a cloud. Half the energy lands on the wall behind, spread over a 30° cone. The wall
fails above 10,000 J/m². LOW and HIGH damage cases bracket those choices.

The tests are the head-on shots of NASA's double-wall database [1, Appendix C], transcribed in `data/nasa_whipple_tests.tsv`: 148 shots, of
which the 143 at 3 km/s or faster are scored, because the rule lets grains break up only from there. A wall counts as failed when it is
pierced or throws off a detached piece, as NASA counts it.

## The rule against the tests

Only the first group behaves like the ship's shield, whose front layer is always thick enough to break the grains that matter at cruise.

| | Walls that held | wrongly called failed | Walls that failed | wrongly called safe |
| --- | --- | --- | --- | --- |
| **Grain broken up** (33 shots) | | | | |
| Ship rule, LOW damage | 22 | 8 | 11 | 5 |
| **Ship rule, as published** | 22 | 15 | 11 | 1 |
| Ship rule, HIGH damage | 22 | 21 | 11 | 0 |
| NASA's equations | 22 | 13 | 11 | 0 |
| **Bumper too thin for that** (110 shots) | | | | |
| Ship rule, as published | 44 | 33 | 66 | 6 |
| NASA's equations | 44 | 19 | 66 | 9 |

- **Why it is strict.** For walls of 2 mm or more hit at 5 km/s or faster (9 shots), the weakest failure came at 133,000 J/m² and one wall
  held at 546,000 J/m². The rule allows 10,000.
- **Why it can still be wrong the other way.** The rule does not look at the wall's thickness once the grain has broken up. A soft wall
  0.3 mm thick failed at 1,100 J/m², and the rule called it safe (shot A201). The ship's 5 mm wall is far from that case.
- **"Stricter than the test everywhere" is too strong.** That earlier finding (SC-17) came from one shield. Over the database the LOW case is more lenient than some tests.

## The test range against the ship

| | Tests | Ship's shield at 7 km/s | Ship's shield at cruise |
| --- | --- | --- | --- |
| Speed | 3 to 8.06 km/s | 7 km/s | **4,797 km/s** |
| Energy per kilogram | 4.5 to 32 MJ/kg | 24.5 MJ/kg | **11.5 million MJ/kg** |
| Heaviest grain the rule stops | shots from 25 µg to 10 g | 3.4 g | 7.3 µg |
| Its width | 0.18 to 19 mm | 14 mm | 0.18 mm |
| Its energy | 0.7 J to 267 kJ | 84 kJ | 84 kJ |
| Gap between layer and wall | 0.011 to 0.76 m | **2 m** | **2 m** |
| Gap over grain width | 3.5 to 141 | 145 | **11,300** |
| Layer over grain width | 0.04 to 3.6 | 0.36 | **28** |
| Material | aluminium | **carbon** | **carbon** |

Bold values lie outside the tests. The energy of the grain is inside them. A tiny grain at cruise carries the energy of a tested pellet,
but in 470,000 times less mass, and no test says what that does.

**The impact is also of a different kind** (estimate from momentum alone). At cruise the piece of front layer covering this grain
weighs about 30 times as much as the grain. If the two share their momentum, they move on at about 150 km/s and keep 3 % of the energy as forward motion.
The other 97 % becomes heat and drives the cloud apart. The rule's 30° cone and half share of the energy were not derived for that. This does not show
which way the error goes.

## Where to stop

| Impact speed | What supports a claim | What may be said |
| --- | --- | --- |
| up to 8 km/s | the shots scored here [1] | "compared with tests; usually strict" (aluminium shields, gaps up to 0.76 m) |
| 8 to 10 km/s | a few shots with aluminium spheres at 8.9 to 9.3 km/s [2], up to 9.89 km/s in the journal version [3]; the ship's rule was not scored on them | "shields have been tested here", not "our rule holds here" |
| **10 km/s** | **stop** | **no validation of any shield rule beyond this line** |
| 10 to 15 km/s | thin discs and hollow cylinders fired at shields [1, 4] | single results, not a check of the rule |
| to about 115 km/s | grains of 0.03 to 2 µm on single surfaces [5] | what an impact does to a surface, nothing about a shield |
| 115 to 4,797 km/s | energy and momentum | "extrapolation; nobody has tested this" |

NASA draws its own line lower. Its handbook says that above 7 km/s "there is very limited experimental data" and that its equation
continues with constant energy as "a conservative approach" [4]. The 2003 report asks for "impact data above 10 km/s" [1].

## What this does to the dust count

One outbound leg of today's ship, bow first. Only the shield limit changes; the flight and dust model stay the same.

| Shield limit | Stops at cruise | Thin dust | Expected dust | Thickest dust |
| --- | --- | --- | --- | --- |
| Ship rule, HIGH damage | 0.47 µg | 4,868 | **73,420** | 1,030,000 |
| **Ship rule, as published** | 7.3 µg | 153 | **7,203** | 149,580 |
| Ship rule, LOW damage | 65 µg | 8.2 | **1,028** | 31,987 |
| NASA's fit stretched to this shield, same energy | 169 µg | 2.5 | **393** | 16,464 |
| Ship rule at 7 km/s, then same momentum | 5.0 mg | 0.09 | **0.2** | 1,576 |
| NASA's fit stretched to this shield, same momentum | 116 mg | 0.002 | **0.003** | 137 |

- **The largest unknown is how damage grows with speed.** If a wall fails at the same energy, the stopped mass falls with the square of
  speed. If it fails at the same momentum, it falls with speed alone. That choice moves the same rule from 7,203 grains to 0.2. NASA uses
  energy for a single front layer because solid fragments may survive, and momentum for several layers, where the cloud is mostly molten [4].
- **The momentum rows are the hopeful edge, not a forecast.** They leave out the push of the hot cloud, which can exceed that of the grain itself.
- **These rows are not bounds.** They are the choices that can be written down today. The published range on the pages (8.2 to 1.03 million) already
  mixes dust and damage, but holds energy constant throughout, so it does not show this doubt.
- The published count comes out again exactly (7,203.4), so the leg is the same one the pages show.

### The same doubt on today's front

The table above belongs to the earlier front with one layer 2 m ahead. Since the review of 2026-12-27 the ship carries a layer 43 m ahead
(`lab/studies/front-protection`, `results/certainty.json`). On the same leg the harsher damage rule gives about 260 grains, the published
rule 0.107, the milder rule 0.005 and the 7 km/s rule with the same momentum 0.04. The pages show these counts. The finding stays: the
tests end far below cruise speed, and the choice of rule moves the count by a factor of tens of thousands.

## What the pages should say

No page was changed. These are proposals for a later piece.

| Where | Now | Proposed |
| --- | --- | --- |
| Dust impacts, Dust protection, The 0.016 c leg | "the counts are probably too high" | "At test speeds our rule is usually too strict. At cruise nobody knows: the same shield could let through from fewer than one to about 73,000 grains per leg in expected dust." |
| Dust impacts, How sure is this? | "It errs on the safe side" | "It called 15 of 22 walls that held failed, and one of 11 that failed safe." |
| Dust impacts, left view | "At 7 km/s, where shields are tested" | "At 7 km/s, a speed at which shields are tested". This shield never was. |
| Dust impacts, speed control | "beyond any test" from 1,000 km/s | a mark at 10 km/s: "Shield tests end here", and "beyond any test" from about 115 km/s |

In one sentence: **"Shield tests end at 10 km/s. Wayfarer flies 480 times faster, so this shows the size of the problem, not proof that the shield works."**

## Limits of this study

- The report was read from a scan. All rows were read twice, as text and as an image, and each grain's mass was checked against its width
  and density. The odd digit may still be wrong; none changes a conclusion.
- Seven walls carry a damage class of 3 but no hole or detached piece in the description. They count as held. Shots listed twice count once.
- Angled shots are left out, because the rule has no angle.
- The rule assumes grains of 2.5 g/cm³. Tested grains are 1.1 to 8.8 g/cm³; their mass and speed are used, and their width is inferred.
- NASA's fit is stretched to a 2 m gap and treats the carbon shield as aluminium. Both are outside its tests.
- Source 3 could not be opened from here; its speeds come from its abstract in a search listing. Without it the last tested speed is
  9.28 km/s and the line stays the same.
- What would move the line: complete shields tested above 10 km/s, a validated simulation of the cloud at higher speed, or
  tests of the ship's own layers. None can reach cruise speed today.

## Sources

1. E. L. Christiansen, *Meteoroid/Debris Shielding*, NASA/TP-2003-210788 (2003), sections 2 and 4, equations 4-10 to 4-15, forward work, Appendix C.
   [NTRS 20030068423](https://ntrs.nasa.gov/citations/20030068423). Read in the original.
2. A. J. Piekutowski, K. L. Poormon, E. L. Christiansen, B. A. Davis, *Performance of Whipple Shields at Impact Velocities above 9 km/s*, extended abstract
   (2009). [NTRS 20090024821](https://ntrs.nasa.gov/citations/20090024821). Read in the original.
3. The same authors and title, *Int. J. Impact Engineering* 38 (2011) 495.
   [Journal page](https://www.sciencedirect.com/science/article/abs/pii/S0734743X10001673). Seen only as a search listing.
4. *Handbook for Designing MMOD Protection*, JSC-64399 (2009), sections 2.4 and 4.2.
   [NTRS 20090010053](https://ntrs.nasa.gov/citations/20090010053). Read in the original.
5. A. Shu et al., *Rev. Sci. Instrum.* 83, 075108 (2012), as recorded in `lab/studies/dust-protection-system/evidence/physics/REPORT.md`. Not read again.

## Reproduce

    python3 lab/studies/dust-shield-validity/validity.py
    python3 lab/studies/dust-shield-validity/tests/test_validity.py
