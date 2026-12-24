# Do the science pages agree with the ship and with physics?

## Result

The physics on the pages is sound. The arithmetic for speed, energy, rocket flight, spin gravity and fusion energy matches closed forms and
published values. What needs correcting is smaller and falls into four groups.

- **Five wrong numbers.** The largest is on Dust protection, where the TNT comparison is 1,000 times too small. One of them is in a model:
  the Energy budget page shows about half the real neutron share for the hottest fuel.
- **Four places where two ships are mixed.** Today's ship leaves at 16,356 t with a 19.20 Mm/s exhaust. Fiji Drive, the flight to Mars,
  the start-up page and one of the dust counts still use an earlier ship.
- **Seven sentences that say more than is known**, mostly by treating the energy of a grain as if it were the damage.
- **One model limit.** The shield rule behind the dust counts is stricter than NASA's tests at 7 km/s: it stops 39 times less mass. The counts
  are therefore probably pessimistic, but nothing tests them at cruise speed.

Nothing was changed on the pages. Each entry names the file, the correction and who should make it.

## What to say where

- **Speed.** 0.016 c, 4,797 km/s, is the ship's target. Today's ship reaches it on paper because its exhaust speed is assumed. The four-engine
  drive study closes a full return at 0.0157 c.
- **Relative speed.** Dust between the stars moves at about 26 km/s. Met head-on or from behind, that changes the energy of a hit at cruise
  by 1 %. Counting grains only along the ship's path misses 0.01 % of them in a burn to 0.016 c, but about 20 % in a flight that peaks at 81 km/s, so the dust
  model must not be reused unchanged for the flight to Mars.
- **Energy is known, damage is not.** The energy of a grain is exact. A 1 microgram grain carries 11.5 kJ, as much as a 1 t car at 17 km/h, with a
  millionth of the car's momentum. What the hit does to a wall is extrapolated: shields are tested to about 10 km/s, and the fastest laboratory dust
  reaches 115 km/s.
- **Gravity follows the radius.** At 4 turns a minute the floor (28 m from the axis) gives 0.50 g, a standing head 0.47 g, half way up a spoke 0.25 g,
  the axis nothing. Walking 1 m/s with the spin adds 0.09 g, against it takes 0.08 g away.

## Register of corrections

<!-- register -->
| Id | Kind | Shown now | Finding | Fix | Where | Next |
| --- | --- | --- | --- | --- | --- | --- |
| SC-01 | WRONG NUMBER | Every kilogram carries 11.5 TJ, 2.75 t of TNT (Dust protection) | 1,000 times too small. 11.5 TJ is 2,750 t of TNT; the study behind the page has it right, the page divides kilograms by a million and prints tonnes. | Divide by 1e3 and print 2,750 t (or 2.75 kt). | `tools/story_protection.py` | #198 |
| SC-02 | WRONG NUMBER | the approved 16,356 t ship at 21.8 MN (0.5 g) (Fusion drive) | 21.8 MN on 16,356 t is 0.14 g. 0.5 g belongs to an earlier, lighter ship and is typed into the sentence. | Take the acceleration from operating_point.burn() and write the study's result file again. | `lab/studies/fusion-ignition/ledger.py` | #198 |
| SC-03 | WRONG NUMBER | Neutron share 2.2 % at 1:1 fuel and 200 keV (Energy budget) | Above 100 keV the D-D rate is held at the end of its published fit, so the neutron share falls as the fuel gets hotter. From the cross sections it is 4.1 % at 200 keV and 3.5 % at 130 keV (shown 2.7 %). The reference point at 100 keV is right. The engine studies corrected this earlier; this page did not follow. | Use the existing vertex_source.sv(..., 'corrected') for the 130, 160 and 200 keV columns, write fusion.json again, and say on the page that D-He3 is held at 190 keV. | `lab/studies/selective-fusion/model.py` | #198 |
| SC-04 | WRONG NUMBER | about 0.49 g at the feet (Walk inside) | The feet stand at 28 m and carry 0.50 g. 0.49 g is the value at the body's centre, as docs/LOCOMOTION.md says. | Write 0.50 g at the feet, 0.47 g at the head. This also shows that spin gravity falls with radius. | `web/interior/index.html` | owner of the walk page |
| SC-05 | WRONG NUMBER | Most grains between the stars are about 0.3 µm across, marked as measured (Dust protection) | 0.3 µm is the radius of the mean grain Ulysses caught, 3e-16 kg. Across it is 0.6 µm, and about 8 times heavier than the 3.5e-17 kg the page's table gives. The Dust impacts page uses the right mass. Smaller grains are more common but are kept out of the inner Solar System. | Say that the average interstellar grain caught inside the Solar System is about 0.6 µm across, and use 3e-16 kg in the grain table of the physics record. | `tools/story_protection.py` | #198 |
| SC-06 | TWO SHIPS | today's ship uses 21.8 MN of it, at 23.62 Mm/s (Fiji Drive) | Today's ship is 16,356 t with a 19.20 Mm/s exhaust. 23.62 Mm/s belongs to the 18,811 t Fiji design. At the same thrust the jet power differs by 23 %: 209 against 257 TW. | Name both ships in the sentence and give each its own exhaust speed. | `tools/story_fiji.py` | #198 |
| SC-07 | TWO SHIPS | The flight to Mars flies 18,811 t at 23.62 Mm/s and starts at 0.118 g | The published ship starts at 0.136 g, 15 % more. The flight is right for its own ship: its speed change, frames and Sun gravity check out. | Either write the scenario again from today's ship through lab/studies/flight-state, or label it as the Fiji design wherever it is flown. Do not edit the numbers by hand. | `data/simulations/wf_flight_v1.json` | owner of the flight scenario, with #198 |
| SC-08 | TWO SHIPS | Ignition at the mission point, 71.6 TW of fusion per engine (What breaks at start-up) | Today's operating point is 65.3 TW per engine. 71.6 TW is the engine study's earlier ship, 10 % more. The conclusion (thousands of times too much heat) is unchanged. | Call it the engine study's design point, or run the study again at 65.3 TW. The Fusion drive page already says that the study ran at 71.6 TW. | `lab/studies/ignition-failures/model.py` | #198 |
| SC-09 | TWO SHIPS | about 6,714 grains per leg (Dust protection), 7,203 on The 0.016 c leg, and a third count on Dust impacts | The same dust model on three flights: the 18,811 t ship, today's 16,356 t ship, and an earlier plan with four burns of 117 days. The spread between them is far below the model's own band of 8 to 1,027,200, but the reader cannot see why they differ. | Use today's leg (results/leg_today.json) in all three, or name the flight beside each count, as Dust impacts already does. | `tools/story_protection.py` | #198 |
| SC-10 | WORDING | The shield that stops grains of 3.42 g in a laboratory test stops only 7.28 µg at that speed (Dust impacts) | No such test was made. Both numbers are model output, and the model's own band at 7 km/s is 0.16 to 31 g. The fall by 470,000 follows from assuming that the stopped energy stays the same up to a speed 480 times beyond shield tests. | Say 'our model stops about 3 g at the speed of shield tests, and about 7 µg at cruise', marked as extrapolation. | `tools/story.py` | #198 |
| SC-11 | WORDING | A 0.18 mm grain hits like a 1 t car at 48 km/h (Dust protection) | Only the energy is equal. The car has about 360,000 times the momentum, so the grain does not push the ship; it makes a small deep hole. How deep is extrapolated: the smallest grain through a bare 5 mm wall is 37 to 80 µm wide, depending on the crater rule. | Say 'carries the energy of', add that it pushes hundreds of thousands of times less, and keep energy (known) apart from damage (extrapolated). | `tools/story_protection.py` | #198 |
| SC-12 | WORDING | Wayfarer cruises at 0.016 c (Dust protection) | 0.016 c is the target. Today's ship reaches it only with an assumed exhaust speed, and the four-engine drive study closes a full return at 0.0157 c. The hazard hardly changes: 0.0157 c carries 3.7 % less energy per grain. | Say 'Wayfarer's target speed is 0.016 c' once per page, before the first number that uses it. | `tools/story_protection.py` | #198 |
| SC-13 | WORDING | 28 m from hub to floor (Science) | 28 m is measured from the axis the ring turns about, which is what sets the gravity. The hub's wall is not at the axis. | Write 'from the axis to the floor'. | `tools/story_how.py` | #198 |
| SC-14 | WORDING | 3 g for days needs 6.9 times the drive power (Three ships); Human limits says 22 times | Both are right. 6.9 counts from a 0.5 g research ship, 22 from today's 0.14 g ship. Three ships does not say which. | Name the ship the factor starts from, and give 22 for today's ship. | `tools/story_fortress.py` | #198 |
| SC-15 | WORDING | sized for its own drive: 0.19 g full (Three ships); 0.14 g elsewhere | 0.19 g is what the full ship's structure allows (30.1 MN). The drive gives 0.14 g (21.8 MN). | Write 'its drive gives 0.14 g; its structure allows 0.19 g when full'. | `tools/story_fortress.py` | #198 |
| SC-16 | WORDING | 1000 K hotter after 29.5 ms (Fusion drive); 34 ms on What breaks at start-up | One study, two heat loads: 34 ms counts the burn's heat, 29.5 ms adds the heat of the driver that fires the fuel. | Use one of them on both pages, or name what is counted. | `tools/story_ignite.py` | #198 |
| SC-17 | MODEL LIMIT | The shield rule behind every dust count (Dust impacts, Dust protection, The 0.016 c leg) | Checked against a double wall NASA has tested at 7 km/s, the rule stops 39 times less mass (0.0098 g against 0.38 g, or 3.4 times in width). Even its most generous case stops 4 times less. If NASA's fit is stretched to the ship's 2 m spacing the gap is 23 times. A more tolerant rule would lower the dust counts; by how much was not calculated. Nothing tests either rule at cruise speed. | Keep the rule, because it errs on the safe side, but say so beside the counts. Do not tune it to one test. A better rule is a study of its own. | `lab/studies/dust-impacts/imports/vertex_2_6_874dca7/protect.py` | #198 for the wording; a separate study for the rule |
<!-- end register -->

## Reference cases

The reference is a closed form or a published value. The other column is what the ship's own formula, data file or study gives. In SPD-4 and
SPD-5 both columns belong to this study: a closed form and a numerical check of it.

<!-- cases -->
| Id | Case | Reference | Ship or page | Unit | Difference | Uncertainty and limits | Evidence | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPD-1 | 0.016 c, the target speed | 4797 | 4797 | km/s | none | exact by definition of the target | CANON | si |
| SPD-2 | Relativistic over classical kinetic energy at 0.016 c | 1 | 1 | ratio | none | exact; classical energy is 0.019 % low | THEORY | mechanics |
| SPD-3 | Energy of an interstellar grain met head-on (26 km/s against the ship) over one at rest | 1.011 | 1.011 | ratio | none | from behind 0.989, so heading moves the energy by 1.1 % either way | THEORY | ulysses |
| SPD-4 | Grains missed by counting along the path only, burn to 0.016 c, 26 km/s cloud | 0.000138 | 0.000138 | fraction | none | isotropic grains and steady acceleration; negligible at cruise speed | THEORY | mechanics |
| SPD-5 | The same share for a flight that peaks at 81 km/s (Earth to Mars) | 0.204 | 0.204 | fraction | none | isotropic grains and steady acceleration; too large to ignore in a slow flight | THEORY | mechanics |
| TGT-1 | Speed today's ship reaches four times on its own propellant (rocket equation) | 0.016 | 0.016 | c | none | closes by sizing at an assumed 19.20 Mm/s exhaust; no drive demonstrates it | CANON | mechanics |
| TGT-2 | Speed the four-engine Fiji study closes on a full return | 0.0157 | 0.0157 | c | none | 1.9 % under the target, 3.7 % less impact energy | SPECULATIVE | mechanics |
| DMG-1 | TNT equivalent of one kilogram of dust at 0.016 c | 2750 | 2750 | t | +0.017 % | exact arithmetic; 11.5 TJ/kg | THEORY | si |
| DMG-2 | Energy of a 1 microgram grain at 0.016 c | 11,504 | 11,504 | J | none | exact arithmetic; 2.75 g of TNT | THEORY | mechanics |
| DMG-3 | Momentum of a 1 t car over that of a 1 microgram grain with the same energy | 1,000,000 | 1,000,000 | ratio | none | exact; equal energy is not equal push | THEORY | mechanics |
| DMG-4 | Smallest grain through a bare 5 mm wall at 0.016 c | 55.58 | 55.58 | µm | none | 37 to 80 µm over the crater coefficients 1e-10 to 1e-11 m3/J; no test above 115 km/s | EXTRAPOLATION | dust_accelerator |
| SHD-1 | Largest grain a tested NASA double wall stops at 7 km/s: NASA's fit against the ship's rule | 0.3831 | 0.009787 | g | -97 % (does not agree) | the fit gives 0.38 g; the ship's band is 0.0006 to 0.088 g, so its rule is stricter than the test everywhere | FITTED | nasa_whipple |
| SHD-2 | Stopped mass at 7 km/s over stopped mass at 0.016 c, the ship's shield | 469,554 | 469,554 | ratio | none | both hold the stopped energy constant, which is untested above about 10 km/s for shields | EXTRAPOLATION | nasa_whipple |
| SHD-3 | Load on the wall behind the layer from a 1 microgram grain at 0.016 c | 1373 | 1373 | J/m² | none | half the energy, 30 degree cloud; 15 to 45 degrees moves it from 6,400 to 460 J/m² | EXTRAPOLATION | mechanics |
| SHD-4 | Mass of a mean interstellar grain, from its 0.3 µm radius | 2.83e-16 | 3e-16 | kg | +6.1 % | density 2,500 kg/m³ assumed | MEASURED | ulysses |
| FUS-1 | Energy of one D-³He reaction, from the atomic masses | 18.35 | 18.35 | MeV | none | better than 0.01 % | MEASURED | masses |
| FUS-2 | Energy per kilogram of D-³He burned | 3.52e+14 | 3.53e+14 | J/kg | +0.31 % | the ship's value is 0.3 % high, inside every use of it | MEASURED | masses |
| FUS-3 | D-³He reactivity at 100 keV | 1.6e-16 | 1.72e-16 | cm³/s | +7.4 % | the two published fits differ by 7 % | FITTED | nrl |
| FUS-4 | D-D reactivity at 100 keV, both branches | 4.5e-17 | 4.93e-17 | cm³/s | +9.5 % | the two published fits differ by 9 % | FITTED | nrl |
| FUS-5 | D-T reactivity at 100 keV | 8.5e-16 | 8.45e-16 | cm³/s | -0.62 % | the two published fits differ by 1 % | FITTED | nrl |
| FUS-6 | Neutron share of the Energy budget page at 1:1 fuel and 200 keV, against rates from the cross sections | 0.04108 | 0.02187 | fraction | -47 % (does not agree) | cross sections about 5 %; D-³He is held at 190 keV in both | FITTED | bosch_hale |
| FUS-7 | The same share at the page's reference point, 100 keV | 0.03345 | 0.03345 | fraction | none | inside the range of the fit | FITTED | bosch_hale |
| IGN-1 | Length of the 0 to 1.5 g First Ignition ramp to 0.016 c | 7.548 | 7.548 | d | none | exact for a linear ramp | THEORY | mechanics |
| IGN-2 | Last day the runaway ship can still stop | 39.37 | 39.37 | d | none | exact for the assumed 1.67 times power, which is fiction | SPECULATIVE | mechanics |
| IGN-3 | Fusion power per engine at the ship's operating point, against the start-up page | 65.32 | 71.58 | TW | +9.6 % (does not agree) | both are design values; the difference is two ships | CANON | mechanics |
| GRV-1 | Spin gravity at the floor, 28 m from the axis at 4 turns a minute | 0.501 | 0.501 | g | none | exact for a rigid ring | THEORY | mechanics |
| GRV-2 | Spin gravity at a standing person's head, 26.2 m from the axis | 0.4688 | 0.4688 | g | none | proportional to radius: 6.4 % less than at the feet | THEORY | mechanics |
| GRV-3 | Spin gravity half way up a spoke, 14 m from the axis | 0.2505 | 0.2505 | g | none | half the floor value; zero at the axis | THEORY | mechanics |
| GRV-4 | Load at the floor when walking 1 m/s with the spin | 0.59 | 0.59 | g | none | against the spin 0.42 g; Coriolis changes the load by 17 % either way | THEORY | mechanics |
| PRP-1 | Mass ratio of one burn to 0.016 c | 1.284 | 1.284 | ratio | none | exact for the assumed exhaust speed | THEORY | mechanics |
| PRP-2 | Length of the first burn at constant thrust | 36.91 | 36.91 | d | none | exact for the assumed thrust and exhaust speed | THEORY | mechanics |
| PRP-3 | Distance flown in the first burn | 49 | 49 | AU | none | solar gravity ignored, under 1 % | THEORY | mechanics |
| PRP-4 | Jet power at today's thrust | 209 | 209 | TW | -0.0058 % | exact; P = F v / 2 | THEORY | mechanics |
| PRP-5 | Acceleration of today's ship at departure | 0.1357 | 0.1357 | g | none | exact; 0.17 g at the end of the burn | THEORY | mechanics |
| PRP-6 | Pressure of a 132 T field | 6.933 | 6.901 | GPa | -0.45 % | exact; the drive study rounds the field to 131.7 T | THEORY | si |
| FLT-1 | Exhaust speed of the flight, against today's ship | 19.2 | 23.62 | Mm/s | +23 % (does not agree) | both are assumed design values; the difference is two ships | CANON | mechanics |
| FLT-2 | Acceleration of the flight at ignition, against today's ship | 0.1357 | 0.118 | g | -13 % (does not agree) | both exact for their masses; the difference is two ships | CANON | mechanics |
| FLT-3 | Speed change bought by the Earth to Mars flight's propellant | 162.6 | 162.6 | km/s | none | integration error of the flight below 1e-6 | THEORY | mechanics |
<!-- end cases -->

## Sources

<!-- sources -->
| Key | Source | Evidence | How it was checked |
| --- | --- | --- | --- |
| si | [SI defining constants and conventional values: speed of light, standard gravity, IAU 2012 astronomical unit; CODATA 2018 atomic mass and permeability; thermochemical TNT equivalent](https://www.nist.gov/pml/fundamental-physical-constants) | MEASURED | standard values, as already used in src/ and lab/; the NIST site could not be opened from the study's machine |
| masses | [Atomic Mass Evaluation 2020 atomic masses of D, He-3, He-4 and H-1](https://www-nds.iaea.org/amdc/) | MEASURED | standard values; the table itself could not be opened from the study's machine |
| nasa_whipple | [E. L. Christiansen, Meteoroid/Debris Shielding, NASA/TP-2003-210788 (2003), section 4.2, equation 4-10, page 48](https://ntrs.nasa.gov/citations/20030068423) | FITTED | read in the original 2026-12-24; its thin-bumper ratio is printed with two spacing exponents, 1/2 and 1/3, and 1/3 is used because only it reproduces the curves of figures 4-5 and 4-6 |
| nrl | [NRL Plasma Formulary, Maxwellian fusion reactivities, as reproduced in Table 1 of a University of Wisconsin report (UWFDM-1268)](https://fti.neep.wisc.edu/fti.neep.wisc.edu/pdf/fdm1268.pdf) | FITTED | 50 and 100 keV rows read in a search extract 2026-12-24, two significant digits; the formulary could not be opened from the study's machine |
| bosch_hale | [H.-S. Bosch and G. M. Hale, Improved formulas for fusion cross-sections and thermal reactivities, Nuclear Fusion 32 (1992) 611](https://doi.org/10.1088/0029-5515/32/4/I07) | FITTED | the ship's code carries its coefficients; reactivity fit valid to 100 keV for D-D and D-T and to 190 keV for D-He3 |
| ulysses | [H. Krueger, P. Strub, E. Gruen and V. J. Sterken, Sixteen Years of Ulysses Interstellar Dust Measurements in the Solar System, I, Astrophysical Journal 812 (2015) 139](https://arxiv.org/abs/1510.06180) | MEASURED | mean mass, radius and 26 km/s read in search extracts of the preprints 2026-12-24 |
| dust_accelerator | [IMPACT dust accelerator, University of Colorado: grains of 0.03 to 2 micrometres at 0.5 to 115 km/s](https://impact.colorado.edu/dustaccelerator.html) | MEASURED | read in a search extract 2026-12-24 |
| mechanics | Classical and special-relativistic mechanics, the rocket equation, rotating frames | THEORY | closed forms written out in cases.py |
<!-- end sources -->

## Remaining limits

- No source gives shield tests anywhere near 0.016 c. DMG-4 and SHD-1 to SHD-3 stay extrapolations whatever is corrected.
- D-³He reaction rates are held at 190 keV above that temperature, in the ship's code and here, because the published fit ends there.
- The dust counts were compared between pages, not recalculated.
- Energy per kilogram of D-³He is 0.3 % higher in the ship's data than the atomic masses give. The effect is far below every other
  uncertainty, so it is noted here and not in the register.
