# DUST-1: high-velocity dust, real physics and hazard evidence

Issue #62, program #61 (DUST). A supporting evidence record for the future study entry `lab/studies/dust-protection-system/`; the
DUST synthesis (#65) owns that entry, its NOTES and its index row, so this folder has no lab header. Research only: no geometry, parameter,
canon, register, Drive or website change, and **no protection credit of any kind**. Model base: main 3eeb8ab.

Every number in sections 2 to 7 is in `examples.json`, written by `examples.py` (standard library, under 1 s) with a small quantity type
that refuses any arithmetic or conversion between mismatched units. Lab test: `tests/test_examples.py` (outside CI). The claim table for
the educational experience is `claims.csv`.

**Evidence classes** (as AGENTS.md and `references/fiction_deltas.toml`): MEASURED (an instrument counted it), THEORY (conservation laws,
textbook physics), FITTED (a published model fitted to measurements), ESTIMATE (a simple calculation here), EXTRAPOLATION (a model or rule
used outside the range its data cover), SPECULATIVE. Values read from other Wayfarer studies are marked MODEL and name their file.

## 1. Answer

- **Energy, not speed, is the problem, and it is extreme.** At 0.016 c (4,797 km/s) every kilogram of dust carries 1.15e13 J, 2.75
  million times the energy of a kilogram of TNT. A 56 µm grain (0.23 µg) carries 2.6 kJ, enough to breach a bare 5 mm face in the existing
  (extrapolated) model rules; a 1 mm grain carries 15 MJ, a 40 t truck at 99 km/h. The incoming matter carries 119 keV per nucleon, so a silicon atom
  arrives with 3.3 MeV: the energy of an ion beam, about 1e5 to 1e6 times a chemical bond (1-10 eV) per atom. Relativity changes the energy by only 0.02 %: this is a classical
  hypervelocity problem far outside any tested regime, not a relativistic one. (THEORY)
- **Nobody has tested this regime.** The smallest breaching grain carries 470,000 times the energy per kilogram of a 7 km/s Whipple-shield
  test and 76 times the energy of a 1 mm aluminium test sphere. Cruise is 480 times the speed of a light-gas gun and 42 times the
  fastest laboratory dust (115 km/s, sub-micron grains). Every Wayfarer damage rule above about 100 km/s is an EXTRAPOLATION.
- **The hazard is the rare large grain, and that is the least measured part of the environment.** In the NOMINAL case the mean dust energy flux at cruise
  is at most about 5 W/m² (zodiacal cloud at 1 AU); the HIGH stress case reaches about 100 W/m² at the Kuiper-belt peak. Sunlight at 1 AU is
  1,361 W/m², so in NOMINAL bulk heating is not the leading hazard. In the outer solar system the number of grains large enough to breach comes from
  stretching a measured small-grain density (New Horizons SDC, grains above about 1.3 µm) over five decades of mass with an assumed slope.
  The slope alone moves that number by a factor of about 30.
- **Breaking a grain up does not remove it.** Fragmenting, melting, vaporising or ionising a grain uses a few parts per million of its
  kinetic energy and changes none of its momentum: the debris keeps flying at 4,797 km/s toward the same face. Only something outside the
  grain can take momentum away: a bumper, which then receives that momentum and energy itself, or a field acting on charges. A Whipple
  bumper helps only by spreading the same energy over more area and time.
- **Natural grains are effectively neutral.** A grain's natural few-volt charge gives it a magnetic rigidity of 1e6 to 1e11 T m; no field
  bends it. Only ionised residue (about 1 T m for a 20 u ion) can be steered, and producing that residue is itself an impact.
- **The existing DPA work leaves exposure gaps in every flight state, without any credit.** On the DPA-4 reference leg the bow-first Brow
  takes about 6,700 expected breaching grains, the leading stern in braking about 82, the flip and the survey windows about 1; braking
  inbound through the Kuiper belt the stern takes about 67,000. The design rule is 0.1. (MODEL, NOMINAL)
- **Critical comparison.** The existing environment model is sound in structure and traceable, but its NOMINAL interstellar case is not
  a central value (the extrapolated tail makes it about 4 times the Ulysses mass density), its HIGH case rests on a disputed radar flux,
  and no Wayfarer model counts interstellar gas, whose energy flux at cruise (0.018 W/m²) is 40 times that of the interstellar dust.

## 2. Speed and scale (THEORY)

| Quantity at 0.016 c | Value |
| --- | --- |
| Speed | 4,797 km/s |
| Lorentz factor − 1 | 1.28e-4 (relativistic / classical energy = 1.00019) |
| Energy per kg of dust | 1.151e13 J = 2.75e6 kg TNT |
| Energy per nucleon | 119 keV (H 0.12 MeV, C 1.4 MeV, O 1.9 MeV, Si 3.3 MeV, Fe 6.7 MeV per atom) |
| Time to cross the 390 m ship envelope | 81 µs |
| Time to cross the 2.0 m Brow stand-off | 0.42 µs |
| Warning time for a grain 1 km ahead / 1,000 km ahead | 0.21 ms / 0.21 s |

| Grain (2,500 kg/m³ sphere) | Mass | Energy | Momentum | Same energy as |
| --- | --- | --- | --- | --- |
| 0.3 µm interstellar grain | 3.5e-17 kg | 0.41 mJ | 1.7e-10 N s | |
| 1 µm grain | 1.3e-15 kg | 15 mJ | 6.3e-9 N s | a 1 g mass dropped 1.5 m |
| 10 µm zodiacal grain | 1.3e-12 kg | 15 J | 6.3e-6 N s | a 1 kg book dropped 1.5 m |
| 56 µm, smallest grain that breaches 5 mm (model threshold) | 2.3e-10 kg | 2.6 kJ | 1.1e-3 N s | a 1 t car at 8 km/h |
| about 180 µm, near the largest the 2 m Brow stand-off stops (model output) | 7.6e-9 kg | 88 kJ | 3.7e-2 N s | a 1 t car at 48 km/h |
| 1 mm grain | 1.3e-6 kg | 15 MJ | 6.3 N s | a 40 t truck at 99 km/h |

The comparison objects carry the same energy over a metre-wide body for a fraction of a second. A grain delivers it to a spot microns
wide in under a microsecond, so the "same energy" understates what the grain does locally. The breach and stop thresholds in the
table are outputs of the dust-impacts rules applied far above their tested range (section 5): extrapolated model values, not
demonstrated shield performance.

## 3. Dust populations: what is measured and what is extrapolated

| Population | Where | Measured by | Measured mass range | How Wayfarer models it | Class |
| --- | --- | --- | --- | --- | --- |
| Interplanetary (zodiacal) dust | inner solar system, concentrated to the ecliptic | Pioneer 8/9, HEOS-2, Pegasus, lunar microcraters, meteor data [GRUN85] | about 1e-18 to 1e-2 kg at 1 AU | Grün flux at 1 AU, density × r^-1.3 to 30 AU, factor 0.5–2 (T02) | FITTED at 1 AU, EXTRAPOLATION beyond ~5 AU |
| Kuiper-belt dust | 10 to ~100 AU, peaked near 42 AU | New Horizons Student Dust Counter [SDC22, SDC24] | grains above 0.63 µm radius (2.6e-15 kg) only | SDC peak density 3.5e-8 m^-3 ×(1/3, 1, 3); cumulative mass slope 1.0 / 0.83 / 0.70 up to 1e-8 / 1e-6 / 1e-3 kg (T02) | MEASURED number density of small grains; EXTRAPOLATION for every hazard-size grain |
| Interstellar dust (core) | everywhere beyond about 4 AU (smaller grains filtered inside) | Ulysses, Galileo impact-ionisation detectors [KS15, LAN00] | about 1e-18 to 1e-13 kg | power law fitted to the Ulysses mean mass, mass density 1.5 / 2.1 / 6.2e-24 kg/m³ (T02) | MEASURED (2.1 ± 0.6e-24 kg/m³) |
| Interstellar dust (large tail) | everywhere | meteor radar and optical surveys [BAG00, MUS12, FRO20, HAJ19] | contested: no irrefutable detection | NONE / Landgraf upper-bound extrapolation / AMOR radar flux (T02) | EXTRAPOLATION (NOMINAL), SPECULATIVE (HIGH) |
| Interstellar gas | everywhere; ~0.2 H per cm³ | Ulysses, IBEX, Voyager (via T02 source [SF08]) | not dust | not counted in any Wayfarer impact model | MEASURED |

How density and size distributions vary:

- **With distance from the Sun.** The zodiacal cloud thins outward (about r^-1.3 in the Grün-based law). The Kuiper-belt dust rises from
  about 10 AU to a peak near 42 AU, stays high to at least 55 AU and was measured *above* the models there (Doner et al. 2024 [SDC24]).
  The interstellar grains stream through the whole system at about 26 km/s; radiation pressure and the solar wind's magnetic field keep
  the smallest out of the inner few AU and vary their flux with the solar cycle (a factor 4 within eight months in the Ulysses record [KS15b]).
- **With ecliptic latitude.** Zodiacal and Kuiper-belt dust are concentrated near the ecliptic; the interstellar flow is not. Wayfarer's
  heading is OPEN in canon; the existing NOMINAL_HILAT case (×0.3 and ×0.1) is an assumption, not a measurement.
- **With size.** Number falls steeply with mass, mass is carried by the larger grains, and damage by the largest. The cumulative slope
  above the measured range is the dominant unknown (section 8).

Mean energy flux the ship would meet *if it crossed each region at cruise* (T02 model, MODEL; cruise speed everywhere is a scale
illustration, not a flight plan):

| Region | Mass density (NOMINAL) | Mean energy flux at 0.016 c, LOW / NOMINAL / HIGH | Grains above 56 µm per m² per AU, NOMINAL |
| --- | --- | --- | --- |
| Zodiacal cloud, 1 AU | 9.7e-20 kg/m³ | 2.7 / 5.3 / 10.7 W/m² | 4.9 |
| Zodiacal cloud, 5 AU | 1.2e-20 kg/m³ | 0.33 / 0.66 / 1.3 W/m² | 0.60 |
| Kuiper-belt dust peak, 42 AU | 1.3e-20 kg/m³ | 0.039 / 0.71 / 106 W/m² | 0.41 |
| Interstellar dust, beyond 4 AU | 8.2e-24 kg/m³ | 8.3e-5 / 4.5e-4 / 7.1e-3 W/m² | 4.3e-4 |
| Interstellar gas (for comparison) | 3.3e-22 kg/m³ of H | 0.018 W/m² | not dust |

Sunlight at 1 AU is 1,361 W/m². In NOMINAL the mean flux is not what breaks the ship; single grains are. The HIGH stress case at
the Kuiper-belt peak (106 W/m²) comes from unmeasured large grains up to 1 g and is a conditional stress test, not a design case. A 45 m radius face is 6,400 m²: at the 42
AU peak it meets about 2,600 grains above 56 µm per AU in NOMINAL, between 120 (LOW) and 35,000 (HIGH).

## 4. Limits of observation

- **In-situ detectors count grains by the plasma their impacts make.** Ulysses, Galileo and Cassini used impact ionisation; the charge
  grows steeply with speed (roughly v^3.4 in published calibration fits, with deviations up to tenfold between 4 and 20 km/s [GOR06, GAL]).
  Their calibration stops at the accelerator limit, about 100 km/s, for sub-micron grains.
- **Collecting area limits what can be counted.** Spacecraft detectors have areas of 0.01 to 0.1 m² and count the small, numerous grains.
  Grains of 50 µm and larger are rare enough that only very large "detectors" see them: the Earth's atmosphere (meteors), the Moon's
  surface (microcraters) and returned surfaces. **None of the sources reviewed here gives a measured abundance of grains of 50 µm and larger beyond about 5 AU;** the New Horizons
  SDC, the measurement the Kuiper-belt model is normalised to, counts grains above 0.63 µm radius. Earlier outer-solar-system detectors
  (Pioneer 10/11, Voyager) were not reviewed for this record; the synthesis should check them before the statement is widened.
- **Interstellar meteoroids are not confirmed.** A 2019 review finds no irrefutable detection [HAJ19]. The AMOR radar flux used in the
  HIGH case [BAG00] exceeds the optical upper limit of Musci et al. (2012, mass above 2e-7 kg) [MUS12], and the 2020 CMOR candidates
  give a flux an order of magnitude below earlier radar estimates [FRO20].
- **None of the reviewed sources reports detecting an individual sub-millimetre grain at a distance.** A grain 1,000 km ahead arrives in 0.21 s. Whether any
  remote sensing could see a dark 50 µm grain at that range, in time and with a usable position, is OPEN; nothing in the public literature
  demonstrates it. Warning-based protection is therefore unproven at the first step (ESTIMATE on THEORY).

## 5. Impact physics and the limits of passive hypervelocity shielding

| Impact speed | What happens | Evidence |
| --- | --- | --- |
| below about 3 km/s | the grain stays mostly whole and digs a crater | MEASURED (light-gas guns) |
| about 3 to 7 km/s | the grain shatters; the Whipple-shield design range | MEASURED; ballistic-limit equations [CHR03] |
| about 7 to 20 km/s | grain and bumper melt, then vaporise | MEASURED to about 10 km/s; equations extrapolated above |
| about 20 to 100 km/s | the impact makes vapour and plasma | MEASURED for sub-micron grains in dust accelerators [SHU12]; Giotto at 68 km/s [GIO] |
| about 100 to 1,000 km/s | no data | EXTRAPOLATION |
| 4,797 km/s (cruise) | each atom carries MeV; closer to ion implantation and sputtering than to a solid impact | EXTRAPOLATION; nearest theory is for 0.1–0.2 c interstellar probes [HOA17] |

**Why passive shielding works at all, and its limits (THEORY + MEASURED).** A Whipple shield is a thin bumper at a stand-off. The bumper
does not stop the grain: it turns grain and bumper into a cloud of fragments, melt and vapour that keeps nearly all the momentum and
energy but spreads over a cone, so the rear wall receives the same energy over a far larger area and a longer time. It works because a
wall survives a low areal energy that it would not survive at a point. Giotto's 1 mm aluminium bumper with a Kevlar rear sheet 25 cm
behind took Halley's dust at 68 km/s; a single impact of a grain estimated at about 100 mg or more still tilted the spacecraft's spin axis
by about 1° (momentum transferred to the ship, not removed) [GIO].

**Why the extrapolation to cruise is uncertain.**

- The design equations are calibrated by tests to about 7–10 km/s and checked by simulation somewhat above [CHR03]. Cruise is 480 times the
  light-gas-gun speed; the specific energy is 470,000 times a 7 km/s test.
- At MeV per atom the incoming atoms penetrate as individual ions before the grain behaves as a solid, so the depth over which energy is
  deposited, the fraction that leaves as radiation and vapour, and the cloud's spread are all different physics. Hoang et al. (2017)
  describe, at 0.2 c, crater formation by explosive evaporation and erosion of a ~0.5 mm surface layer after sweeping a column of about
  3e17 H per cm² [HOA17]; Wayfarer's 0.016 c lies between their regime and the tested hypervelocity range, and neither literature covers it.
- The existing Wayfarer rules (crater volume k E with k = 1e-11 / 3e-11 / 1e-10 m³/J; a bumper 0.25 grain diameters thick disrupts; a
  30° cloud cone; a wall allowance of 1e4 J/m²) are order-of-magnitude engineering EXTRAPOLATIONS (Vertex T02/2.6, `lab/studies/dust-impacts`).
  They are appropriate for ranking options and must not be read as capability.

## 6. Momentum and energy: what breaking up a grain does and does not do (THEORY)

Take the 56 µm grain (2.3e-10 kg, 2.6 kJ, 1.1e-3 N s):

| Process | Energy it needs | Share of the grain's kinetic energy | Momentum it removes |
| --- | --- | --- | --- |
| Vaporise the grain (about 10 MJ/kg) | 2.3 mJ | 9e-7 | none |
| Singly ionise every atom (about 10 eV per atom) | 11 mJ | 4e-6 | none |
| Fragment it | less than vaporising | less than 1e-6 | none |

- **Momentum is conserved inside the grain.** Fragments, vapour and plasma share the grain's momentum. Without an external force their
  centre of mass keeps moving at 4,797 km/s along the same line. Expansion only spreads the material sideways at its own thermal speed
  (km/s), about one five-thousandth of the forward speed: over 10 m of flight the cloud widens by about 2 mm per km/s of expansion.
- **Energy is conserved too.** Vaporising and ionising move a few parts per million of the kinetic energy into heat and charge; the rest
  still arrives. A vapour that reaches the ship deposits essentially all the grain's energy.
- **So "destroyed" is not "removed".** DPA-1 showed this for the braking plume (it removes less than 1e-5 of the momentum, and its residue
  arrives above the wall allowance; `lab/studies/directional-protection` section 5).
- **What does change the momentum.** Only an external body or field: a bumper, which receives the momentum and energy itself (a sacrificial
  layer, not a disposal), or a field acting on charged material. Any such action must supply a sideways impulse that is a sizeable
  fraction of the grain's own momentum, and its source takes the reaction.
- **Neutral vs charged.** A grain in sunlight sits at a few volts. At +5 V a 0.3 µm grain carries about 500 electrons, a 56 µm grain about
  100,000; their magnetic rigidities are 2e6 and 7e10 T m. For comparison a singly ionised 20 u ion at 4,797 km/s has 0.99 T m and a
  proton 0.05 T m. Intact grains are neutral for every practical purpose; ionised residue is charged matter that a field can in principle
  act on. Canon already records this: the forward Lance acts on charged and ionised debris only; neutral dust is not diverted (LOCKED).
- **Where any real mitigation must account for the energy.** A deflected stream still carries its energy and momentum; whatever deflects it
  takes the reaction. A mitigation claim that does not say which body or field receives the momentum, and where the energy goes, is not
  physics.

## 7. Exposure gaps of the existing DPA work, by flight state (MODEL, no credit)

Expected grains that breach a bare face on one 0.016 c leg (NOMINAL; DPA-4 replay, `lab/studies/mission-replay/results/dpa4.json`,
inputs_hash d9f05f0d9d3053e4). Every active effect (the plume's FD-DPA-P, Lance fields) is credited zero. The design rule is 0.1.

| Flight state | Leading face | Reference leg | Inbound through the Kuiper belt | Shortest leg | What protects it in the model |
| --- | --- | --- | --- | --- | --- |
| Acceleration and coast, bow first | Brow, 2 m stand-off | 6,714 | 3,722 | 3,631 | the Brow stack: stops grains to about 7 µg at cruise |
| Flip (300 s, engines off) | whole side | 0.35 | 1,639 | 1,590 | nothing |
| Braking, engine first | four engine fronts | 21.3 | 17,239 | 11,445 | nothing (D5 passive stern protection unsized) |
| Braking, engine first | rest of the stern disc | 61.2 | 49,529 | 32,881 | nothing |
| Survey windows | open EYE windows (grains above 100 J) | 0.64 | 1,209 | 833 | lids when closed |
| Engine out in braking | as braking | 21.3 / 61.2 | | | as braking (the cap keeps braking time unchanged) |
| Power loss in braking (5 h unlit) | as braking | 21.7 / 62.3 | | | nothing for 5 h, then as braking |
| Drive at the 0.25 g rating (unverified load path) | as above | Brow 8,067; fronts 12.1; disc 34.7 | | | as above |

What the table says:

- **Every state is above the rule.** The bow-first Brow gap is the largest on an outbound leg and is unchanged by DPA. Where the ship
  brakes matters more than how: braking inbound through the Kuiper belt is about 800 times worse at the stern than braking far out.
- **The gaps are counts in an extrapolated environment with extrapolated damage rules.** The LOW to HIGH spread is three to five orders
  of magnitude (dust-impacts: Brow 1.9 to 503,000 on the Vertex mission). These are rankings, not predictions.
- **Degraded states remove nothing because nothing is credited.** If any active effect were ever credited, engine-out (half the plume
  cover), power loss (no field) and the flip (no plume) would become the dominant gaps.

## 8. Critical comparison with the existing studies

| # | Finding | Effect | Class |
| --- | --- | --- | --- |
| C1 | The ISD core of T02 reproduces the Ulysses mass density of Krüger & Strub 2015 (2.1e-24 kg/m³) within 5 % (lab test) | the measured part is used correctly | MEASURED → MODEL |
| C2 | The NOMINAL ISD tail is set at the *upper bound* Landgraf et al. (2000) give; with it the model density is 8.2e-24 kg/m³, about 4× the measured core | NOMINAL is conservative for interstellar dust, not central; it should be described that way | EXTRAPOLATION |
| C3 | The HIGH ISD tail uses the AMOR radar flux [BAG00]; later optical and radar surveys put upper limits or candidates far below it [MUS12, FRO20, HAJ19] | dust-impacts already treats HIGH as a stress test, not a design case; this evidence supports that | SPECULATIVE |
| C4 | Kuiper-belt hazard-size grains rest on one slope extrapolated over five decades of mass from the SDC threshold; slope 0.70 vs 1.00 changes the count about 30× | the largest single uncertainty in the outer-solar-system exposure; SDC's above-model fluxes to 55 AU [SDC24] raise the small-grain density, not the slope | EXTRAPOLATION |
| C5 | The Grün law is fitted at 1 AU; the r^-1.3 radial scaling and the 30 AU cut-off are assumptions | inner and middle solar system counts carry about a factor 2 or more | FITTED / EXTRAPOLATION |
| C6 | Every damage constant is applied 40–480× above the speed of any test | damage is the second-largest uncertainty; the LOW–HIGH constants span a factor 10 in crater volume | EXTRAPOLATION |
| C7 | Grains are treated as at rest; their 5–30 km/s gives at most 0.3–0.4° of aberration at cruise | sound; matters only for attitude-error budgets below 0.5° | THEORY |
| C8 | Relativistic corrections are ignored | sound (0.02 % in energy) | THEORY |
| C9 | No Wayfarer model counts interstellar gas (0.2 H/cm³, 120 keV protons, 0.018 W/m² at cruise, 40× the ISD dust energy flux) | surface erosion and sputtering of every forward face over a long cruise is uncounted; a gap, not a closure | MEASURED density, THEORY consequence |
| C10 | The path is radial in the ecliptic from 1 AU; heading and braking location are OPEN in canon | the exposure can change by orders of magnitude with the leg geometry alone (section 7) | ASSUMPTION |
| C11 | The DPA-1 plume screen and DPA-4 replay give zero credit and say so | consistent with section 6; nothing to correct | MODEL |

None of these changes a published number; they change how the numbers should be described. The synthesis may carry C2, C4, C9 and C10
forward as decisions or OPEN items.

## 9. The most important unresolved assumptions, and the minimum evidence to tell mitigation from fiction

Ranked by how much they move the hazard:

1. **The large-grain tail beyond 5 AU** (C4, C2). Minimum evidence: a measured abundance of grains of tens of µm and larger beyond about 5 AU,
   or a physically derived (not assumed) collisional slope for Kuiper-belt dust tied to observed debris-disc infrared excess. Until then the
   honest range is LOW to JUSTIFIED, not one number.
2. **Damage at MeV per atom** (C6). Minimum evidence: impact or ion-beam experiments with clusters at hundreds to thousands of km/s, or
   validated simulations that reproduce the 7–70 km/s data and the ion-implantation range with one model.
3. **Leg geometry** (C10): heading, latitude and where braking happens. Minimum evidence: a canon destination and route; this is a design
   choice, and it is the cheapest lever in the Science Baseline.
4. **Whether any upstream process can make the residue miss** (the FD-DPA-P class). Minimum evidence: a momentum-closed accounting that
   names the body or field receiving the sideways impulse, the ionised fraction of a real impact or plume residue, and a demonstration that
   a field can divert a dense, highly conducting vapour jet rather than be pushed aside by it.
5. **Detection before impact.** Minimum evidence: a demonstrated remote detection of individual dark grains of 50 µm and larger at
   hundreds of km or more, with position accuracy matching the ship's face. Without it, no warning-based mitigation exists.
6. **Interstellar gas erosion** (C9). Minimum evidence: sputtering yields of candidate face materials under 120 keV protons (published
   ion-beam data exist and could be collected by the synthesis).

**A test for plausibility.** A mitigation claim is physics only if it answers five questions: (a) which external body or field receives the
grain's momentum; (b) how much energy reaches the ship and where the rest goes; (c) what happens to neutral material; (d) when it is
detected and how; (e) what is left in the flip, engine-out and power-loss states. A claim that cannot answer (a) and (b) contradicts
conservation of momentum and energy and is fiction, whatever it is called. A claim that answers them but rests on an unmeasured effect
(ionised fraction, jet diversion, remote detection) is a candidate Fiction Delta, to be declared and credited zero in the Science Baseline.

## 10. Claim table for the educational experience

`claims.csv` holds 18 short claims, each with its evidence class, its source key and the number it uses, phrased for a visitor. Synthesis
and the experience piece may reword them but should keep the class and the source.

## 11. Sources

| Key | Reference | Used for |
| --- | --- | --- |
| GRUN85 | Grün, Zook, Fechtig & Giese 1985, "Collisional balance of the meteoritic complex", Icarus 62, 244–272, doi:10.1016/0019-1035(85)90121-6 | interplanetary flux at 1 AU |
| KS15 | Krüger, Strub et al. 2015, "Sixteen years of Ulysses interstellar dust measurements in the solar system I", ApJ 812, 139, arXiv:1510.06180 | ISD mass density 2.1 ± 0.6e-24 kg/m³, gas-to-dust 193, big grains |
| KS15b | Strub, Krüger & Sterken 2015, Paper II, ApJ 812, 141 | ISD flux variability (×4 in 8 months) |
| LAN00 | Landgraf et al. 2000, J. Geophys. Res. 105, 10343 (via T02) | ISD mass distribution and the extrapolated upper bound |
| FR99 | Frisch et al. 1999, ApJ 525, 492 (via T02) | ISD HIGH core density 6.2e-24 kg/m³ |
| BAG00 | Baggaley 2000, J. Geophys. Res. 105, 10353 (via T02) | AMOR radar interstellar meteoroid flux (HIGH tail) |
| MUS12 | Musci et al. 2012, "An optical survey for mm-sized interstellar meteoroids", ApJ 745, 161, arXiv:1110.5882 | upper limit 2e-4 per km² per h above 2e-7 kg |
| FRO20 | Froncisz, Brown & Weryk 2020, "Possible interstellar meteoroids detected by the Canadian Meteor Orbit Radar", 2020, arXiv:2005.10896 | radar candidates far below earlier fluxes |
| HAJ19 | Hajduková, Sterken & Wiegert 2019, "Interstellar meteoroids", in Meteoroids: Sources of Meteors on Earth and Beyond, CUP, 235–252 | no irrefutable detection of interstellar meteoroids |
| SDC22 | Bernardoni et al. 2022, Planet. Sci. J., New Horizons SDC (via T02) | Kuiper-belt dust peak near 42 AU |
| SDC24 | Doner et al. 2024, "New Horizons Venetia Burney Student Dust Counter observes higher than expected fluxes approaching 60 au", ApJL 961, L38, arXiv:2401.01230 | above-model fluxes to 55 AU |
| SF08 | Slavin & Frisch 2008, A&A 491, 53 (via T02) | local interstellar gas density |
| CHR03 | Christiansen 2003, Meteoroid/Debris Shielding, NASA TP-2003-210788 (NTRS 20030068423) | Whipple shields, ballistic-limit equations and their test range |
| SHU12 | Shu et al. 2012, "3 MV hypervelocity dust accelerator at the Colorado Center for Lunar Dust and Atmospheric Studies", Rev. Sci. Instrum. 83, 075108; IMPACT facility page (0.5–115 km/s, 0.03–2 µm) | fastest laboratory dust |
| GIO | ESA Giotto overview; NSSDC Giotto page; ESA Giotto mission document (PSA) | 68 km/s encounter, 1 mm Al bumper + Kevlar, spin-axis shift about 0.9–1° |
| GOR06 | GORID team 2006, "GEO debris and interplanetary dust: fluxes and charging behavior", arXiv:astro-ph/0609341 | impact-charge calibration fit Q/m ∝ v^3.375 |
| GAL | Göller & Grün 1989 and the Galileo/ISPM iron-particle calibration (IAU Colloq.) | calibration to 67 km/s; deviations from a power law |
| HOA17 | Hoang, Lazarian, Burkhart & Loeb 2017, "The interaction of relativistic spacecrafts with the interstellar medium", ApJ (2017), doi:10.3847/1538-4357/aa5da6, arXiv:1608.05284 | dust and gas damage at 0.1–0.2 c |
| T02 | `lab/studies/dust-impacts/imports/vertex_2_6_874dca7/t02_environment.py` (pinned copy) | the Wayfarer environment model |
| DPA | `lab/studies/directional-protection` (DPA-1), `lab/studies/mission-replay` (DPA-4), `lab/studies/dpa-integration` (DPA-6), `lab/studies/dust-impacts` | exposure, plume screen, interfaces |

Sources marked "via T02" are cited as the T02 model records them; this record did not re-read them. The others were checked against
their abstracts or publisher records on 2026-12-12; numbers taken from a source are the ones in its abstract.

## 12. Reproduce

    python3 lab/studies/dust-protection-system/evidence/physics/examples.py
    python3 lab/studies/dust-protection-system/evidence/physics/tests/test_examples.py

`examples.py` stops if the DPA-4 result's inputs_hash changes, so a re-run cannot silently quote a different replay.
