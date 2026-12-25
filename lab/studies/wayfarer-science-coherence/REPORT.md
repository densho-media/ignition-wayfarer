# Do the science pages agree with the ship and with physics?

## Result

The physics on the pages is sound. The arithmetic for speed, energy, rocket flight, spin gravity and fusion energy matches closed forms and
published values. The study found 17 corrections (#190). Fifteen are settled in the pages and the studies behind them (#198, #248), and every page now shows the same value, unit and status for the same quantity: see "Same value on every page". Two entries are open.

- **Two model limits are open.** The shield rule behind the dust counts is stricter than NASA's tests at 7 km/s: it stops 39 times less mass, so
  the counts are probably too high, but nothing tests them at cruise speed. The engine ledger holds its D-D rate above 100 keV and so gives
  2.9 % of the energy to neutrons, where the cross sections give 5.5 %. The pages say both; correcting either is a study of its own.

## Settled in #248

- **Gravity in the ring.** Every page and the game now work out ω²r/g₀ from the ship's ring rate and floor radius: 0.501 g at the floor, 28 m from
  the axis, shown as 0.50 g. A weight read on the visitor's body is a different place and says so: their middle is about 27.2 m out and carries
  0.49 g. Both are right.
- **Two ships in the flight to Mars.** The flight study (#88, `data/simulations/wf_flight_v1.json`) flew the Fiji drive ledger `FICTIONAL_PRODUCTION`, inputs `3940e6e3`:
  18,811 t at departure, 9 days, 81 km/s at most. The visitor's flight at the helm (#202, `wf_voyage_v1.json`) flies today's ship, the WSI-1.1 ledger: 16,356 t,
  about 5 days, 281 km/s at most. The study's numbers are unchanged and labelled historical; two lessons use them and name both ships. FLT-1 to
  FLT-3 check the study against its own ship, FLT-4 and FLT-5 the helm against today's.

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
| SC-17 | MODEL LIMIT | The shield rule behind every dust count (Dust impacts, Dust protection, The 0.016 c leg) | Checked against a double wall NASA has tested at 7 km/s, the rule stops 39 times less mass (0.0098 g against 0.38 g, or 3.4 times in width). Even its most generous case stops 4 times less. If NASA's fit is stretched to the ship's 2 m spacing the gap is 23 times. A more tolerant rule would lower the dust counts; by how much was not calculated. Nothing tests either rule at cruise speed. | The pages now say beside the counts that the rule is stricter than the test. Do not tune it to one test. A better rule is a study of its own. | `lab/studies/dust-impacts/imports/vertex_2_6_874dca7/protect.py` | a separate study for the rule |
| SC-18 | MODEL LIMIT | 2.9 % of the target burn's energy in neutrons (Fusion drive) | The target burn runs up to about 150 keV, but its D-D rate is held at the 100 keV end of the published fit. With rates from the cross sections the neutron share is 5.5 %, the X-ray share 84 % instead of 85 % and the yield 7 % lower. The page now gives both neutron shares. The heat, nozzle and pulse results downstream still rest on the lower one; the conclusion (far too much heat) only gets firmer. | Run the drive ledger and the engine studies that read it again with vertex_source.sv(..., 'corrected'). That recalibrates the target, so it is a study of its own. | `lab/studies/fusion-ignition/ledger.py` | a separate study for the engine ledger |
<!-- end register -->

## Same value on every page

`views.py` reads the built site. It takes each number out of the sentence that shows it and compares it with its owner, to the digits
shown. It also checks that a row shared by several "How sure is this?" tables has the same value, range and status in each.

<!-- views -->
| Quantity | Owner | Unit | Shown on |
| --- | --- | --- | --- |
| Target speed | 4797 | km/s | dust 4,797, protection 4,797, protection 0.016, fusion-ignition 0.016 |
| Energy of 1 kg of dust at the target speed | 11.5 | TJ | protection 11.5, protection 2,750, protection 11.5, dust 11.5, dust 2.75 |
| Spin gravity at the ring floor | 0.501 | g | start 0.50, ship-state 0.50, walk-inside 0.50, engineering 0.50 |
| From the axis to the ring floor | 28 | m | start 28, start 28, ship-state 28, walk-inside 28 |
| Departure mass of today's ship | 16,356 | t | fiji-drive 16,356, mission 16,356, fusion-ignition 16,356 |
| Exhaust speed of today's ship | 19,201 | km/s | fiji-drive 19.20, fiji-drive 19,201, fusion-ignition 19,201 |
| Thrust of today's ship | 21.77 | MN | fiji-drive 21.8, fusion-ignition 21.8, first-ignition 21.8, human-g 21.8 |
| Acceleration of today's ship at departure | 0.1357 | g | fusion-ignition 0.14, fortress 0.14, human-g 0.14, mission 0.136, ignition 0.14, first-ignition 0.14 |
| Drive power for 3 g, over today's | 22.1 | times | fortress 22, human-g 22 |
| Jet power of today's ship | 209 | TW | fusion 209, fusion 209, fusion-ignition 209.0 |
| Fusion power per engine of today's ship | 65.32 | TW | ignition 65.32, ignition 65.3, fusion-ignition 65.3 |
| Heat over radiators at start-up, from the burn | 6720 | times | ignition 6,720, ignition 6,720 |
| The same at today's power | 6132 | times | ignition 6,132, ignition 6,132 |
| Start-up with the driver's heat: time to 1000 K hotter | 29.47 | ms | ignition 29, fusion-ignition 29.5 |
| Neutron share, steady burn at 100 keV and 1:1 fuel | 3.345 | % | fusion 3.3, fusion 3.3, fusion-ignition 3.3 |
| Neutron share, steady burn at 200 keV and 1:1 fuel | 4.108 | % | fusion 4.1 |
| Grains past the Bow Shield, one leg of today's ship | 7203 | grains | dust 7,203, protection 7,203, mission 7,203 |
| Shield rule: mass stopped, NASA's test over ours | 39.15 | times | dust 39, protection 39, mission 39 |
<!-- end views -->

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
| FUS-6 | Neutron share of the Energy budget page at 1:1 fuel and 200 keV, against rates from the cross sections | 0.04108 | 0.04108 | fraction | none | cross sections about 5 %; D-³He is held at 190 keV in both | FITTED | bosch_hale |
| FUS-7 | The same share at the page's reference point, 100 keV | 0.03345 | 0.03345 | fraction | none | inside the range of the fit | FITTED | bosch_hale |
| IGN-1 | Length of the 0 to 1.5 g First Ignition ramp to 0.016 c | 7.548 | 7.548 | d | none | exact for a linear ramp | THEORY | mechanics |
| IGN-2 | Last day the runaway ship can still stop | 39.37 | 39.37 | d | none | exact for the assumed 1.67 times power, which is fiction | SPECULATIVE | mechanics |
| IGN-3 | Fusion power per engine at the ship's operating point, against the start-up page's "Today's power" | 65.32 | 65.32 | TW | none | a design value; the page also names the 71.6 TW the engine was studied at | CANON | mechanics |
| FUS-8 | Neutron share of the Fusion drive's target burn, D-D rates from the cross sections against rates held at 100 keV | 0.05547 | 0.02869 | fraction | -48 % (does not agree) | the target peaks near 150 keV; the page gives both values | FITTED | bosch_hale |
| GRV-1 | Spin gravity at the floor, 28 m from the axis at 4 turns a minute | 0.501 | 0.501 | g | none | exact for a rigid ring | THEORY | mechanics |
| GRV-2 | Spin gravity at a standing person's head, 26.2 m from the axis | 0.4688 | 0.4688 | g | none | proportional to radius: 6.4 % less than at the feet | THEORY | mechanics |
| GRV-3 | Spin gravity half way up a spoke, 14 m from the axis | 0.2505 | 0.2505 | g | none | half the floor value; zero at the axis | THEORY | mechanics |
| GRV-4 | Load at the floor when walking 1 m/s with the spin | 0.59 | 0.59 | g | none | against the spin 0.42 g; Coriolis changes the load by 17 % either way | THEORY | mechanics |
| PRP-1 | Mass ratio of one burn to 0.016 c | 1.284 | 1.284 | ratio | none | exact for the assumed exhaust speed | THEORY | mechanics |
| PRP-2 | Length of the first burn at constant thrust | 36.91 | 36.91 | d | none | exact for the assumed thrust and exhaust speed | THEORY | mechanics |
| PRP-3 | Distance flown in the first burn | 49 | 49 | AU | none | solar gravity ignored, under 1 % | THEORY | mechanics |
| PRP-4 | Jet power at today's thrust | 209 | 209 | TW | none | exact; P = F v / 2 | THEORY | mechanics |
| PRP-5 | Acceleration of today's ship at departure | 0.1357 | 0.1357 | g | none | exact; 0.17 g at the end of the burn | THEORY | mechanics |
| PRP-6 | Pressure of a 132 T field | 6.933 | 6.901 | GPa | -0.45 % | exact; the drive study rounds the field to 131.7 T | THEORY | si |
| FLT-1 | Exhaust speed of the earlier Mars flight study, against the ledger of its own ship | 23.62 | 23.62 | Mm/s | none | an assumed design value of an earlier ship, not of today's | CANON | mechanics |
| FLT-2 | Acceleration of that flight at ignition, against the ledger of its own 18,811 t ship | 0.118 | 0.118 | g | none | exact for that ship; today's starts at 0.136 g | CANON | mechanics |
| FLT-3 | Speed change bought by the Earth to Mars flight's propellant | 162.6 | 162.6 | km/s | none | integration error of the flight below 1e-6 | THEORY | mechanics |
| FLT-4 | Departure mass of the ship at the helm, against today's ship | 16,356 | 16,356 | t | none | one ledger (WSI-1.1) | CANON | mechanics |
| FLT-5 | Acceleration at the helm at departure, against today's ship | 0.1357 | 0.1357 | g | none | exact for the assumed thrust | CANON | mechanics |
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
