# How much of the drive's energy goes to neutrons: 2.9 % or 5.5 %?

## Result

Both numbers describe the same thing: the energy that neutrons carry when they are born, divided by all the fusion energy of one target burn.
Both come out again when the burn is rerun: 2.87 % and 5.55 %. Only the reaction rates differ. **5.5 % is the better estimate.** The 2.9 %
rests on a rate table used far outside its range.

- **Neutron heat about doubles.** At the same fusion power, neutrons put 312 GW into each engine instead of 162 GW, if they all leave the
  target. That is 116 times the engine's radiator share instead of 60 times.
- **Total heat does not change.** It stays at about 5,930 GW, 2,200 times the radiator share, because X-rays carry most of it and give up a
  little as neutrons gain. The drive's heat problem is no better and no worse.
- **Neither number is "neutron heat in the engine".** The fuel is so dense that only about 5 % of the neutron energy can leave without first
  hitting the target's own nuclei. How much finally reaches the engine is not known.

## Where each number comes from

| | 2.9 % | 5.5 % |
| --- | --- | --- |
| Exact value | 2.869 % | 5.547 % |
| Shown on | Fusion drive: ignition, losses, unwanted reactions, ledger | Fusion drive: unwanted reactions, beside the other |
| Code | `ledger.burn()` in `lab/studies/fusion-ignition`, same arithmetic as `vertex_radiation.burn()` | the same burn with `ledger.cross_section_reactivity()` |
| Stored as | `ledger.design.shares.neutron` in `fusion_ignition.json` | `ledger.design.dd_from_cross_sections.neutron_share` in the same file |
| D-D and D-T rates above 100 keV | held at their 100 keV value | calculated from the measured cross sections |
| Numerator | neutron energy at birth, 45.0 MJ | neutron energy at birth, 80.6 MJ |
| Denominator | fusion energy of one pulse, 1,567 MJ | fusion energy of one pulse, 1,453 MJ |

Everything else is identical: a 6.63 mg target of equal numbers of deuterium and helium-3 nuclei, an areal density of 96.7 g/cm², a start at
70 keV, and every charged product stopped in the fuel. The driver's 67 MJ is in neither denominator; including it would give 2.75 % and 5.30 %.

## Why they differ

The published rate fits for D-D and D-T end at 100 keV. This target does not stay near there. Its ions peak at **630 keV**, and 95 % of the
fusion energy is released above 100 keV. At 500 keV the real D-D rate is about 3.9 times the held one.

The two changes pull in opposite directions:

| Rates taken from cross sections | Neutron share |
| --- | --- |
| none | 2.87 % |
| D-T only | 2.54 % |
| D-D only | 6.59 % |
| D-D and D-T | 5.55 % |

More D-D makes more neutrons and more tritium. D-T gets slower when it is this hot, so less of the tritium burns: 60 % instead of 83 %. About
three quarters of the neutron energy still comes from that tritium, as 14.1 MeV neutrons.

## The heat on a common basis

One engine, with the published C1 nozzle, in which 63 % of the X-rays and neutrons strike the engine. Its radiator share is 2.70 GW.

| Basis | Rates | Neutron heat | Total heat | Neutrons over budget | Total over budget |
| --- | --- | --- | --- | --- | --- |
| same target, same pulse rate | 2.9 % | 162 GW | 5,940 GW | 60× | 2,200× |
| | 5.5 % | 290 GW | 5,500 GW | 107× | 2,037× |
| **same fusion power** | 2.9 % | 162 GW | 5,940 GW | 60× | 2,200× |
| | 5.5 % | 312 GW | 5,934 GW | 116× | 2,198× |
| same thrust | 2.9 % | 162 GW | 5,940 GW | 60× | 2,200× |
| | 5.5 % | 315 GW | 5,990 GW | 117× | 2,218× |

Use the same fusion power to compare. On the same target the total appears to fall by 7 %, but only because that pulse releases 7 % less energy.
The same energy per pulse needs a target 8 % heavier (7.16 mg). Squeezing the original target harder does not help: it levels off near 1.50 GJ.

An older engine study has 87 % of the neutrons absorbed instead of 63 %. Then the two neutron figures at the same fusion power are 223 GW and 431 GW.

Neutrons per joule of fusion rise by 2.2 times. A limit counted in neutrons, such as magnet life, would be reached in a bit less than half the
time. This study does not rerun those limits.

## What could still move 5.5 %

| Uncertainty | Effect | Status |
| --- | --- | --- |
| D-³He rate held above 190 keV; 84 % of the energy is released there | 5.80 % with cross sections | calculated here; the high-energy part joins the main fit within 3.4 % |
| Time step of the burn | 5.547 % becomes 5.550 % with a step four times smaller | checked |
| Rate integral against the published fit, inside its range | within 1.8 % | checked |
| Neutrons hit the fuel before they leave: 63 mean free paths from centre to edge at the start for 2.45 MeV, 23 for 14.1 MeV | only about 5 % of the neutron energy leaves without a collision | a floor, not an estimate; transport is not modelled |
| New tritium is fast (1 MeV) and is treated as already slowed down | changes how much tritium burns | not calculated |
| Reacting nuclei are hot, so neutrons are born with more than 2.45 or 14.1 MeV | raises the share | not calculated |
| How a real target is compressed, and whether it stays a uniform sphere | could change everything | open |

So 5.5 % is a rounded model result, not a measurement. With the rates alone the model gives 5.5 to 5.8 %; the missing physics has no error bar yet.
Energy that neutrons leave in the fuel is not lost. It heats the plasma and leaves again, mostly as X-rays, so slowing the neutrons down does not remove
the heat.

## Numbers that look the same but are not

| Value | What it is |
| --- | --- |
| 5.54 % | a **steady** plasma at 100 keV if all its tritium burns (`fusion.json`, tritium band). Its match with 5.55 % is a coincidence. |
| 3.3 % | the same steady plasma if half its tritium burns; the reference on the Energy budget page |
| 1 % | an assumption of the engine's design point, not a burn result |

## Recommended display

Nothing is changed by this study. For whoever next edits the Fusion drive page or uses drive heat in a training flight (#249):

1. **Lead with 5.5 %**, as "about 5.5 % of the fusion energy is born in neutrons", labelled as calculated. Name 2.9 % once, as the earlier result
   with rates held at 100 keV. Do not show the two as a range: one replaces the other.
2. **Change the whole ledger, not one number.** X-rays, plasma, yield and thrust move too, and the shares only add up within one run. Until the ledger is
   rerun, keep both values side by side as now, and do not put 5.5 % into a sum with the current 85 % X-rays.
3. **Do not call it heat in the engine.** Say "energy born in neutrons". Where engine heat is shown, say "if all neutrons leave the target".
4. **Lead with the total for cooling decisions:** about 2,200 times the radiator share either way. The neutron choice does not affect it.
5. **Compare at the same fusion power**, and state the basis.

Three published sentences need correcting at the same time:

- `tools/story_ignite.py`, unwanted reactions: the target "has no time to burn its tritium". In the model it burns 83 % of it, or 60 % with the better rates.
- `lab/studies/wayfarer-science-coherence`, SC-18 and FUS-8: the target "runs up to about 150 keV". It peaks at 630 keV.
- The same SC-18 entry: the result "only gets firmer". The neutron part grows; the total heat stays the same at equal fusion power.

## Evidence

`python3 lab/studies/neutron-energy/model.py` reruns everything in about ten seconds and writes `results/neutron_energy.json` and
`results/TABLES.md`. It calls the drive's own burn and pulse code and changes only the rates.

- Reaction rates and cross sections: H.-S. Bosch and G. M. Hale, *Nuclear Fusion* 32 (1992) 611. The main D-³He coefficients were compared with the
  [WarpX source](https://github.com/ECP-WarpX/WarpX/blob/development/Source/Particles/Collision/BinaryCollision/NuclearFusion/BoschHaleFusionCrossSection.H).
  The high-energy D-³He and D-T rows were not compared with a second source; they join the main fits within 3.4 % and 0.8 %.
- Neutron cross sections: ENDF/B-VIII.0, from the [OpenMC data files](https://github.com/openmc-data-storage/ENDF-B-VIII.0-NNDC).
