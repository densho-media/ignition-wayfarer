# FDA Phase II: Fiji Lattice Core engineering (working report)

Track F (fiction), with the Track R values reported beside it. Owner brief 2026-12-05 08:21Z. Branch `claude/cloud/fiji-drive-architecture`.
Model `phase2/fda2.py` → `phase2/results/fda2.json` (inputs hash 3571f875854950bf). Nothing here changes production geometry, `src/`,
Drive or canon. Every value is PROTOTYPE unless it names a canon row or a register entry. This file grows checkpoint by checkpoint.

<!-- REF -->
**Current reference (0.5 g at loaded departure, lattice 1,000 K / 132 T, FT-14B 6 MJ/kg, Fortress keel, whole-ship coupling):** departure 61,173 t, dry 21,747 t, thrust 299 MN, fusion 3,587 TW, drive 7,678 t, HOT 4,059 t, ship length 764 m, end acceleration at constant thrust 1.35 g, crew dose from the drive 47 mSv per mission.
<!-- /REF -->

## CP1: owner decisions, reconciliation, operating point, core architecture, requirements

### Owner decisions implemented

| Decision | Where it lives |
| --- | --- |
| D1: 0.5 g at fully loaded departure is the sizing requirement; constant 0.5 g is a separate profile; 0.25 g is the alternative; 1.0-1.5 g are prospective surge | `fda2.py` P['a0_g'], `profiles()`; section O of the JSON |
| D2: 1 Fiji Lattice Core → common plasma → magnetic manifold → 4 channels → 4 nozzles; Vertex stays the WSI-1.1 reference | `layout()`; no Vertex scaling anywhere |
| D3: FT-12..15 APPROVED as working Track F assumptions (not validation) | `data/technology_register.toml` 1.5, with limitations, required properties, dependents and failure consequences |
| Card 2026-12-05 08:52Z: stronger field cage | FT-14 at 6 MJ/kg working (revision FT-14B, previous 3 MJ/kg kept in the entry) |
| D4: 0.016 c; 0.16 c retired; WTF-11 resolved | TODO and NOTES record WTF-11 as a resolved synchronization issue. The Drive row is not edited in this phase |
| D5: heat-controlled amplification law kept | see "Fiji law" below; REC-1..5 stay research requirements |

### Fiji law (D5)

The Fiji lattice is a Track F material whose field is set by temperature: B = 5 T seed x A_B(T), 132 T at 1,000 K and 150 T at the 1,100 K
saturation. This is **not** conventional magnetization. Ordinary ferromagnets saturate near 2-2.5 T, and the atomic bound is about 3.5 T
(Vertex 1.6/1.6A). Fiji therefore stays a declared fictional law, and REC-1..5 remain research requirements. Nominal operation is
1,000 K (132 T). 150 T is the saturation limit, never the nominal value.

| State | B | dlnB/dT | Power per K | Plasma volume | Field energy | Margin to saturation / quench |
| --- | --- | --- | --- | --- | --- | --- |
| 1,000 K nominal | 131.7 T | 0.0025/K | 1.0 %/K | 1036 m3 | 9.57 TJ | 100 K / 400 K |
| 1,100 K saturation | 150.0 T | ~0 | ~0 | 616 m3 | 8.22 TJ | 0 K / 300 K |

At 1,000 K the burn power moves about 1 %/K, so the lattice has to be held within about ±1 K, or the feed must follow the temperature.
At saturation the field no longer depends on temperature (a stiff operating point), but there is no margin above it: the cage must take
the saturation field at ultimate (factor 1.16). The B⁴ volume proxy (V ∝ P/B⁴) is good to an order of magnitude only. It assumes fixed
beta and fixed confinement quality and holds for comparing the two states, not for absolute plasma physics. Loss of lattice cooling
raises T toward saturation (field up 14 %, stored energy up 30 %), so it trips the feed (transient T-5).

### Reconciliation of Phase I (II-A)

Phase I point: 23,674 t departure, 116 MN, 1,393 TW (kept in `results/fda.json` and REPORT.md as history).

| Item | Phase I | Finding | Phase II |
| --- | --- | --- | --- |
| Sizing versus operation | a0 = 0.5 g at loaded departure; thrust constant over all four burns, so 1.36 g at the end | correct as a sizing rule; it is one operating profile, not "0.5 g operation" | drive sized at 0.5 g departure; constant-thrust and acceleration-limited (0.25/0.5/1.0 g caps) profiles both flown (section O) |
| Usable and loaded propellant | 14,958 t usable reported as "propellant" | loaded = usable + 2.0 % residual = 15,258 t; departure mass already included it | both reported; tankage on loaded, the rocket equation on usable |
| Mission energy | "the total fusion energy of a mission does not depend on acceleration" (2.4e21 J, 4,040 t He-3) | true per kilogram of ship only. At fixed ve and delta-v the mass ratio is fixed, so propellant and energy scale with the coupled ship: F3 at 0.5 g needs 3.45e+21 J and 5,852 t of He-3 reacted (+45 %) | absolute energy and species inventory recomputed at every convergence step; Phase I summary item 1 corrected |
| Directed efficiency 0.8 | kept at 0.8 with the 100 keV 1:1 split (79.5 % charged) | inconsistent: jet power cannot exceed the charged share times the nozzle efficiency; 0.8 > 0.795 x eta_nozzle for any eta_nozzle <= 1 | energy ledger with the hot-ion regime (Ti 150 / Te 80 keV, 86.5 % charged) and nozzle efficiency 0.925 (proposed FT-16); curtain energy credited only through the nozzle |
| Species inventory | one tankage fraction per loaded tonne | species shares of usable propellant are fixed by ve: He-3 0.391, D 0.261, H 0.347 by mass; He-3 at 3 K (58.7 kg/m3) is half the volume | T-A vessels sized per species (section N) |
| Absorbed fusion heat | 55.7 GW = 4e-5 of fusion, one sink | the heat lands at three temperatures (2,500 K tip blankets and armour, the 1,000 K lattice, the 20 K seed coils); only the first can go to HOT | three thermal tiers with their own budgets (section F); the 4e-5 stays the Track F target, the drawn geometry is reported beside it |
| Other HOT loads | 4.90 GW = HOT capacity - drive heat (it included the 1.83 GW reserve and the S0 credit) | committed non-drive HOT loads are 3.07 GW (capacity - drive - reserve); the reserve is a margin, S0 a conditional capacity | HOT sized for drive + committed loads + a 10 % reserve on its own area, with S0 excluded and reported separately (section G) |
| Startup and shutdown energy | about 1.0 TJ field energy (150 T, 261 TW, extent 2) | not resized: the F3 core at 0.5 g holds several TJ, at 132 T (1,000 K) more than at 150 T | resized from the drawn field region at both field states (sections B, H) |
| Drive and radiator mass ownership | drive = virial x (1 + lattice share) + shield + nozzles; HOT mass = k x heat x (1800/2400)^4 for every HOT row | the virial floor is not a cage; only radiating area scales as 1/T^4, transport and pumps scale with heat and length | component-owned drive (section C), FT-14 cage build-up (section E), HOT split into area, transport and machinery terms (section G) |
| Structural mass | marginal 1.72 or 0.235 t per MN above 21.8 MN | imported marginal rates, not a load path | thrust-path sizing from the four pickups to the T-A farm for the existing rails, the Fortress keel and MAT2 (section K) |
| S0 radiator credit | inside the HOT capacity (1.61 GW) | conditional on WSI-P21b; not verified | excluded from the HOT budget; P21b recomputed at the F3 point and S0 reported as conditional (section G) |

### Closure at CP1 (drive coupling only; the whole-ship scan in CP3 supersedes it)

| FT-14 working | Lattice | 0.136 g | 0.25 g | 0.35 g | 0.5 g |
| --- | --- | --- | --- | --- | --- |
| 3 MJ/kg | 1000 K | 24.1 kt | 35.4 kt | 51.5 kt | 105.5 kt |
| 3 MJ/kg | 1100 K | 22.6 kt | 31.5 kt | 43.2 kt | 76.3 kt |
| 6 MJ/kg | 1000 K | 20.2 kt | 25.7 kt | 32.1 kt | 46.6 kt |
| 6 MJ/kg | 1100 K | 19.3 kt | 24.0 kt | 29.2 kt | 40.3 kt |
| 9 MJ/kg | 1000 K | 19.1 kt | 23.3 kt | 27.9 kt | 37.5 kt |
| 9 MJ/kg | 1100 K | 18.4 kt | 22.1 kt | 26.0 kt | 33.7 kt |

Phase I's +45 % (23.7 kt) was optimistic. Once the cage, shield, tiers, HOT transport and thrust path are owned by real components, the
0.5 g ship closes at about 105 kt with the approved 3 MJ/kg and at about 47 kt with 6 MJ/kg (owner choice 08:52Z).

### Phase II reference at CP1 (drive coupling only; superseded by the whole-ship coupling of CP3)

| Quantity | Value |
| --- | --- |
| Departure / end / dry | 48,071 t / 17,698 t / 17,089 t |
| Propellant usable / loaded | 30,373 t / 30,982 t |
| Drive / HOT / structure / tankage | 5,966 t / 3,223 t / 1,889 t / 4,285 t |
| Thrust / jet / fusion | 235 MN / 2,259 TW / 2,823 TW |
| Absorbed (Track F 4e-5) | 113 GW |
| End acceleration, constant thrust | 1.36 g |
| Core | plasma r 3.55 m, length 26.2 m, field extent 1.34, drive length 71.4 m |

Track R beside it: the drawn layout intercepts about 70 % of directions and absorbs 7.3 % of fusion power, 1,820x the 4e-5 target. That
gap is what FT-12/FT-13 declare. It is reported, never hidden.

### Requirements defined

FT-12 (geometry, with LATTICE and CRYO extra shadow factors 253 and 3.2e5 as sub-requirements), FT-13 (soft X-rays only, part of the
reaction mass), FT-14 (constituent → composite → working → member → joint → installed chain, qualification list, stored-energy failure),
FT-15 (2,400 K lithium vapour at 4.2 MPa, refractory P13), FT-16 PROPOSED (hot-ion regime, nozzle efficiency 0.925; the canon 0.8 is
impossible at 100 keV 1:1), FDA-RQ-03 (startup by thermal bootstrap plus 620 K hot standby).

## CP2: cage, exposure, curtain ledger, 2,400 K HOT, operations

### Field cage FT-14 (II-E)

Nominal 131.7 T over 1,682 m3 (field extent 1.28 of the plasma volume, plasma radius optimized for the least stored field) stores 11.61 TJ at 6.9 GPa; at saturation 150 T it is 15.06 TJ at 9.0 GPa.

| Value | Basis | Number |
| --- | --- | --- |
| Constituent fibre | FT-14B | 24 MJ/kg |
| Composite ultimate | x Vf 0.6 x knockdown 0.625 | 9.0 MJ/kg (13.9 GPa) |
| Working allowable | / 1.5 | 6.0 MJ/kg (9.3 GPa) |
| Saturation at ultimate | W_sat / ultimate capacity | factor 1.16 |
| Member efficiency | bending, buckling, off-axis | 0.6 |

| Cage item | Mass |
| --- | --- |
| cage virial floor | 1,934 t |
| cage members extra | 1,290 t |
| joints | 484 t |
| alignment | 97 t |
| maintenance | 129 t |
| thermal isolation | 42 t |
| cage cooling | 1 t |
| fiji lattice | 387 t |
| cryostats | 193 t |
| seed coils | 39 t |
| seed cryocoolers | 90 t |
| field dump | 36 t |
| lattice thermal loop | 19 t |
| **field system total** | **4,740 t** |

Stored-energy failure: 2.8 kt TNT-equivalent at nominal. Quench and loss of cooling route it to the flush dump (hydrogen reserve); the cage is segmented so that a broken member unloads its neighbours inward. Qualification chain: fibre lot, coupon, element, member, joint, subscale coil at full stress, fatigue over the burn count, neutron fluence (register FT-14).

### Exposure of every drive component (II-C, FT-12)

Track R ray cast, 80,000 rays from the plasma volume, Te 80 keV. Geometric interception (first-hit share of directions) and species-dependent deposition (share of each emission that the part's layer stack keeps) are separate columns. Open sky (rays that leave without a hit): 31.4 %.

| Component | Tier | First hit | Bremsstrahlung deposited | Neutrons deposited | Synchrotron deposited | Absorbed share of fusion |
| --- | --- | --- | --- | --- | --- | --- |
| Fiji lattice bodies | LATTICE | 0.1556 | 0.1349 | 0.0465 | 0.0031 | 1.62e-02 |
| field-cage hoop bands | HOT | 0.0469 | 0.0406 | 0.0122 | 0.0009 | 4.87e-03 |
| forward end plug | HOT | 0.0533 | 0.0463 | 0.0263 | 0.0011 | 5.64e-03 |
| forward shadow shield | HOT | 0.0921 | 0.0799 | 0.0493 | 0.0018 | 9.76e-03 |
| lattice tip blankets | HOT | 0.2494 | 0.2164 | 0.1223 | 0.0050 | 2.64e-02 |
| magnetic manifold | HOT | 0.0221 | 0.0192 | 0.0066 | 0.0004 | 2.30e-03 |
| nozzle coils | HOT | 0.0003 | 0.0003 | 0.0001 | 0.0000 | 3.13e-05 |
| propulsion channels | HOT | 0.0009 | 0.0008 | 0.0003 | 0.0000 | 9.64e-05 |
| seed coils | CRYO | 0.0210 | 0.0177 | 0.0064 | 0.0010 | 2.14e-03 |
| thrust longerons | HOT | 0.0443 | 0.0291 | 0.0112 | 0.0089 | 3.59e-03 |

Drawn total 7.10 % of fusion power against the Track F 4e-05: the declared FT-12 x FT-13 advance is a factor 1,775. The Track F allocation by tier (proportions of the drawing):

| Tier | Temperature | Drawn share | Proportional heat | Budget | Further shadowing required |
| --- | --- | --- | --- | --- | --- |
| LATTICE | 1000 K | 22.8 % | 32.75 GW | 100.00 MW | x 328 |
| CRYO | 20 K | 3.0 % | 4.32 GW | 0.01 MW | x 431,735 |
| HOT | 2500 K | 74.2 % | 143.36 GW | rest to HOT | - |

Stand-off a shield or part needs to subtend FT-12's 5e-4 of the sky on its own (half-angle where the cap = 5e-4):

| Item | Radius | Distance now | Sky share now | Distance for 5e-4 |
| --- | --- | --- | --- | --- |
| casing aft face | 6.5 m | 30 m | 0.0115 | 145 m |
| habitat rings | 31.5 m | 259 m | 0.0037 | 704 m |
| T-A farm | 34.2 m | 274 m | 0.0038 | 764 m |
| Brow | 45.0 m | 373 m | 0.0036 | 1,005 m |

**The HOT blades are in the burn's sky (RP-BLADE).** A post-convergence ray cast with the blades and casing added (200,000 rays) finds the casing fully shadowed by the shield but the three 2,400 K blades hit by 5.30e-04 of all rays, at grazing incidence through the open sky between the shield rim and the lattice. As drawn that is 222 GW on the blade faces, more than the whole HOT design load (161 GW), and 2.5x the entire FT-12 budget for the blades alone. FT-12 covers it by declaration; the drawing needs a shadow collar or a different blade root before Phase III treats it as closed.


No drawn hardware reaches 5e-4 by distance alone: FT-12 is a property of the arrangement (shadowing by the shield, the curtain and edge-on blades), not a stand-off. Research problems carried: **RP-SYN** (1 % synchrotron needs a reflecting lattice face of about 0.99), **RP-BOOT** (ignition at partial field), **RP-DOSE** (below).

### Energy and mass-flow ledger (II-D, FT-13)

| Flow | Power |
| --- | --- |
| Fusion | 3,586.513 TW |
| Charged products | 3,102.840 TW |
| Bremsstrahlung | 420.929 TW |
| Synchrotron | 35.865 TW |
| Neutrons | 26.878 TW |
| Curtain (soft X-rays to propellant) | 0.206 TW |
| To hardware (FT-12 x FT-13, 4e-5) | 0.143 TW |
| Escaped photons | 456.453 TW |
| Escaped neutrons | 26.870 TW |
| Plasma into nozzle | 3,103.046 TW |
| Jet | 2,869.210 TW |
| Nozzle losses (leave with the exhaust) | 233.836 TW |

Energy closes to 1.4e-16. Required nozzle efficiency 0.925 (FT-16 PROPOSED). Mass flow 15.56 kg/s = reacted 10.16 (He-3 6.09, D 4.07) + unburned 0.13 + hydrogen 5.28 kg/s; the curtain hydrogen is part of the hydrogen and counted once. The 0.1 deposited share applies only to soft X-rays in curtain sight lines; hard X-rays and neutrons are never credited to it.

### 2,400 K HOT section (II-F, FT-15)

| Quantity | Value |
| --- | --- |
| Drive heat / other committed / design (10 % reserve, S0 excluded) | 143.5 / 3.07 / 161.2 GW |
| Surface / lithium vapour / source walls | 2400 / 2450 / 2500 K |
| Lithium vapour pressure | 4.2 MPa |
| Vapour flow (latent 20 MJ/kg) vs WSI liquid flow | 8,059 vs 12,185 kg/s |
| Planform (WSI) | 52,360 m2 (15,763 m2) |
| Three blades, r 6.5 to 87 m, HOT length (WSI) | 217 m (172 m) |
| Masses: area / transport / machinery / P13 bulkhead | 489 t / 3,264 t / 261 t / 45 t |
| Pumping (liquid return) | 6.0 MW |
| Expansion 300 to 2,450 K: C/C fins / Mo-Re trunks | 3.2 / 12.9 mm/m (2.8 m per trunk run; sliding fin clevises; trunk bellows every 20 m (11 per trunk run)) |
| Frozen start (FDA-RQ-04) | 3.9 TJ at 5 % power: 9 min; keeping HOT above 454 K would take 0.32 GW |
| One blade of three lost | thrust limited to 73 % |
| S0 (conditional, not credited) | 5.1 GW |

Blade trade (three blades kept, D-F; width chosen, PROTOTYPE r 60 m):

| r outer | Span | HOT length | Growth vs WSI |
| --- | --- | --- | --- |
| 37 m | 74 m | 572 m | +400 m |
| 60 m | 120 m | 326 m | +154 m |
| 75 m | 150 m | 255 m | +83 m |
| 87 m | 174 m | 217 m | +45 m |
| 100 m | 200 m | 187 m | +14 m |

Only the radiating area scales as 1/T^4. Transport keeps 0.55 of the WSI per-watt mass (refractory walls at 4 MPa instead of liquid lithium at 300 K sensible heat), so HOT mass is dominated by transport, not fins. The P13 bulkhead becomes a refractory W/C-C stack; L2 (896 K), WARM (490 K) and LOW (320 K) keep their blades and their own budgets, separated from HOT by P13. The blades stay edge-on to the burn (planes through the axis), so only their aft edges and the off-axis plasma see them.

### P21b and the HOT budget without S0 (section 12)

At jet power 2,869 TW the plume-photon share that fills the S0 credit is 57 ppm of jet power (784 ppm at WSI-1.1, scaling as 1/P_jet). S0 (5.1 GW) is not credited; the HOT design carries a 14.7 GW reserve on its own area.

### Operating sequence (II-G)

| State | Lattice | Field | Fusion | Duration | Energy |
| --- | --- | --- | --- | --- | --- |
| Cold | 300 (yard) / coast | 0 | 0 | - | - |
| Seed-field preparation | 300 | 5 T seed (REBCO, 20 K) | 0 | 27 min on L2 | 16.7 GJ electrical |
| Lattice thermal conditioning | 300 -> 650 (activation) | 5 T | 0 | 2.0 h on L2 heaters | 0.07 TJ |
| Field establishment (thermal bootstrap) | 650 -> 1,000 | 5 -> 132 T | low-power burn ~10 TW at partial field | ~10-20 min | 11.61 TJ field from thermal free energy (canon energy rule) + 0.07 TJ sensible |
| HOT thaw at low power | 1,000 (held) | 132 T | <= 5 % of design | ~10 min (FDA-RQ-04: lithium frozen between burns) | ~3 TJ into the HOT hardware |
| Ignition to design power | 1,000 (held +-1 K) | 132 T | -> 3587 TW | thrust ramp >= 60 s (jerk-limited, PSA case T-1) | - |
| Sustained burn | 1,000 +-1 | 132 T | set by feed | days | - |
| Throttle transitions | 1,000 +-1 | held | feed-controlled, <= 2 %/s | - | - |
| Controlled shutdown | 1,000 -> 620 | held (release 550 K) | feed ramp to zero, 60 s | 60 s | - |
| Hot standby | 620 | 132 T frozen (between release 550 K and activation 650 K) | 0 | weeks (coast) | heater power to cover the isolation leak |
| Restart from standby | 620 -> 1,000 | held | bootstrap burn | ~5 min | 0.07 TJ sensible |
| Emergency shutdown (R8) | held | held | 0.3 s detection + 2 s feed ramp; burn-down 0.10 s | 2.3 s | - |
| Loss of lattice cooling (trip) | +0.5 K/s | rises toward 150 T | feed trip <= 0.5 s | saturation in 193 s, quench in 774 s | quench: 11.61 TJ to the flush dump |

Startup options (FDA-RQ-03):

| Option | Time | Mass | Verdict |
| --- | --- | --- | --- |
| S-A L2 electrical charge of the full field | 307.05 h | 0 t | first ignition only: days |
| S-B Dedicated startup store (Li-ion 150 Wh/kg) | 1.00 h | 21,494 t | rejected: the store would weigh as much as the ship |
| S-C Hot standby (frozen field) | 0.00 h | 12 t | preferred between burns: no field energy to replace; the cage stays loaded (creep, fatigue, stored-energy hazard) |
| S-D Thermal bootstrap from a low-power burn | 0.30 h | 0 t | preferred for every start with a seed field: the canon energy rule allows thermal free energy; ignition at partial field is RP-BOOT |

S-C between burns, S-D for every start, S-A for the first ignition in the yard (FDA-RQ-03).

R8 reconciliation: the event is a shutdown (emergency thrust reduction), not a startup; the drive delivers 1.40 full-thrust-equivalent seconds against the 1.30 s commanded (fuel burn-down 0.10 s). Thrust-time cases for PSA:

| Case | Event | Profile | Dynamic load factor |
| --- | --- | --- | --- |
| T-1 | Startup thrust ramp | 5 % hold for the HOT thaw (~10 min), then 5 -> 100 % in >= 60 s, jerk-limited (<= 0.02 g/s at 0.5 g) | ~1.0 |
| T-2 | Throttle transition | <= 2 %/s of full thrust | ~1.0 |
| T-3 | Controlled shutdown | 100 -> 0 % in 60 s | ~1.0 |
| T-4 (R8) | Emergency thrust reduction | 0.3 s full, then 2 s linear ramp; drive lag 0.10 s; 1.40 full-thrust-equivalent seconds (command 1.30) | unloading step: structure rebound |
| T-5 | Trip on loss of lattice cooling | feed cut within 0.5 s, thrust gone in ~0.6 s | ~1.8 (sudden unload) |
| T-6 | One channel lost | 25 % of thrust removed at one pickup within 0.1 s; optical gating moves flux to the opposite channel (or cuts it) within 1 s | differential thrust case |
| T-7 | Surge (FD-S1) | same jet power, more reaction mass; 1.0-1.36 g for minutes | ~1.0 (ramped) |

### Crew dose behind the drive (RP-DOSE)

The habitat rings sit aft of the propellant farm, so the farm does not shadow them; the forward shield does it alone. Neutron power 26.9 TW, rings 339 m from the burn: unshielded 1,901,663 Sv/s. The shield is therefore sized for the crew, not only the hardware: attenuation 1e-14 = 3.2 m LiH behind 6 cm W. Mission dose from the drive over 28.7 burn days: neutrons 47.2 mSv, hard photons 0.0003 mSv, against a 50 mSv planning budget (closes). Scatter from the HOT blades and capture gammas in the shield stay OPEN.


## CP3: whole-ship convergence, structure handover, tanks, mass properties, crew profiles

### Coupled convergence (II-I)

Every iteration now carries the whole-ship consequences: thrust → fusion power → core layout → exposure, cage, drive → HOT area and blade length → propellant → T-A farm and LOW growth → ship length → casing and thrust-path mass (stability included) → departure mass. Convergence step < 0.5 %.

| Structure | Departure | Dry | Drive | HOT | Structure | Thrust | Fusion | Ship length shift | Iterations |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Fortress keel | 61,173 t | 21,747 t | 7,678 t | 4,059 t | 2,831 t | 299 MN | 3,587 TW | +80 m | 12 |
| existing H rails | no closure (diverges: stability of the long thrust path) | | | | | | | | |
| Fortress keel + MAT2 | 57,253 t | 20,354 t | 7,327 t | 3,809 t | 2,388 t | 280 MN | 3,358 TW | +63 m | 12 |

Whole-ship closure scan (quick runs, Fortress keel; departure mass by FT-14 working strength, lattice state and departure acceleration):

| FT-14 working | Lattice | 0.136 g | 0.25 g | 0.35 g | 0.5 g |
| --- | --- | --- | --- | --- | --- |
| 3 MJ/kg | 1000 K | 25.7 kt | 39.5 kt | 60.3 kt | no closure |
| 3 MJ/kg | 1100 K | 23.8 kt | 34.5 kt | 49.1 kt | no closure |
| 6 MJ/kg | 1000 K | 21.3 kt | 28.1 kt | 36.2 kt | 55.9 kt |
| 6 MJ/kg | 1100 K | 20.2 kt | 25.8 kt | 32.1 kt | 46.3 kt |
| 9 MJ/kg | 1000 K | 20.0 kt | 25.3 kt | 31.1 kt | 43.6 kt |
| 9 MJ/kg | 1100 K | 19.1 kt | 23.5 kt | 28.2 kt | 38.0 kt |

The Fortress keel (r 10 m) is the lead load path. MAT2 is reported as the alternative and is not promoted (owner rule); the existing H rails at r 5 m are too slender for a path this long.

Thrust path (lead): Fortress keel, r 10 m, length 324 m, root load 418 MN (ultimate 1.4), strength governs, 439 t.

### Propellant, tanks and LOW (T-A)

| Species | Loaded | WSI-1.1 | Volume | Growth |
| --- | --- | --- | --- | --- |
| helium-3 | 15,426 t | 4,124 t | 270,447 m3 | x 3.73 |
| deuterium | 10,301 t | 2,754 t | 64,595 m3 | x 3.73 |
| hydrogen | 13,700 t | 3,663 t | 199,819 m3 | x 3.73 |

T-A keeps the WSI-1.1 arrangement (9 outer vessels a 6.45 m at R 27.75 m, 4 inner a 5.45 m at R 13.5 m, keepout gaps unchanged) and all 13 stretch from 95 m to 356 m. Adding vessels in the gaps would shorten the farm but has to clear the WSI keepouts first (option for Phase III). Cryocooler input 3.62 MW; LOW grows 35.3 m to restore its one-loop margin. The habitat is unchanged and moves forward with everything forward of HOT.

### Mass properties and attitude

| Item | Mass | x |
| --- | --- | --- |
| rest of ship (WSI bodies less drive, HOT, tankage) | 1,837 t | 122 m |
| Fiji drive | 7,678 t | -164 m |
| HOT section | 4,059 t | -25 m |
| primary structure + thrust path | 2,831 t | 175 m |
| tankage | 5,453 t | 367 m |

Ship x -213 to 552 m: 764 m (WSI-1.1 356 m). CG full 258 m, empty 73 m (travel 186 m). Pitch inertia full 2.83e+12 kg m2. A 0.1 deg thrust misalignment at full thrust makes 240 MN m; thrust-vector control is differential channel flux (T-6), not RCS.

### Acceleration profiles and the crew (II-J)

| Profile | Total burn | Max | Longest burn | Upright work | Couch week |
| --- | --- | --- | --- | --- | --- |
| constant thrust | 28.7 d | 1.35 g | 10.1 d | yes | yes |
| acceleration-limited 0.25 g | 90.6 d | 0.25 g | 22.6 d | yes | yes |
| acceleration-limited 0.5 g | 45.3 d | 0.50 g | 11.3 d | yes | yes |
| acceleration-limited 1.0 g | 29.7 d | 1.00 g | 10.1 d | yes | yes |
| acceleration-limited 1.36 g | 28.7 d | 1.35 g | 10.1 d | yes | yes |

Fly acceleration-limited at 1.0 g (ship and crew cap): constant thrust until 1.0 g, then throttled. 0.5 g departure stays the sizing requirement; 1.36 g only as an approved surge. Limits imported from FORTRESS FX-H2 (not independent medical facts).

Missions at the 1.0 g cap (round trip, 0.016 c ceiling, full return reserve):

| Destination | Cruise | Round trip | Propellant used |
| --- | --- | --- | --- |
| Mars (1.5 AU) | 0.0036 c | 9 d | 33 % |
| Jupiter (5.2 AU) | 0.0069 c | 17 d | 58 % |
| Saturn (9.5 AU) | 0.0096 c | 22 d | 76 % |
| Neptune (30 AU) | 0.0160 c | 37 d | 100 % |
| Kuiper belt (50 AU) | 0.0160 c | 51 d | 100 % |
| Heliopause (120 AU) | 0.0160 c | 102 d | 100 % |
| Solar gravitational lens (550 AU) | 0.0160 c | 412 d | 100 % |
| Deep space (2,000 AU) | 0.0160 c | 1459 d | 100 % |

## CP4: parametric assemblies, integrated review model, renders, review page

`phase2/make_review.py` (Blender 5.2) builds `lab/studies/fiji-drive-architecture/REVIEW_FIJI_DRIVE_ARCHITECTURE.blend` from `phase2/results/layout.json`: every drive component once (24 tip blankets, 24 Fiji lattice vanes, 10 hoop bands, 10 seed coils, end plug, shadow shield at its sized radius, 3 manifold coils, 16 channel coils, 12 nozzle coils, 4 longerons, service bay), the thrust ring, casing and Fortress keel, the three HOT blades at r 87 m, P13, L2/WARM/LOW, the WSI habitat rings and Brow as proxies moved forward, and the 13 stretched T-A vessels, in `WORK_FDA2_11..16` groups with the system colours. Field region, plasma, ray sample and clearance volumes (plume keepouts, shield shadow cone) are separate helper collections. Scenes: FDA2_SHIP (opens), FDA2_DRIVE_SECTION (100-degree wedge removed), FDA2_DRIVE_RAYS, WSI_1_1_APPROVED (the built production ship, appended unchanged) and COMPARE. The file is packed and self-contained; production assets and `src/` are untouched.

Maturity: drive core, shield, HOT blades M2 (parametric, dimensioned from the converged model); habitat, Brow, farm M1 proxies (WSI dimensions, positions moved). Renders (Cycles, software, relative only): `phase2/page/img/fda2_ship_3q`, `_side`, `_drive_section`, `_drive_rays`, `_compare` (JPEG; the PNGs stay local).

The 3D ray sample found a problem the 1D accounting missed (RP-BLADE): the blades see the burn at grazing incidence, 5.3e-04 of rays, 222 GW as drawn (`phase2/blade_check.py`).

## Deliverables (brief section 20)

| Deliverable | Where |
| --- | --- |
| 1 Reconciled FDA-F3 reference | Current reference above; CP1 reconciliation table |
| 2 Technology register | `data/technology_register.toml` 1.5: FT-12..15 APPROVED (FT-14B), FT-16 PROPOSED, FDA-RQ-03/04 |
| 3 Fiji operating temperature and field state | CP1 Fiji law (D5): 1,000 K / 132 T nominal, 1,100 K / 150 T saturation |
| 4 Functional Lattice Core architecture | CP2 cage and exposure tables; layout.json; review model |
| 5 Manifold and four-nozzle architecture | layout.json manifold/channels/nozzles; review model; T-6 channel loss |
| 6 Energy and mass-flow ledger | CP2 ledger |
| 7 Field cage mass and interfaces | CP2 cage build-up; FT-14 register |
| 8 FT-15 thermal system | CP2 HOT table, blade trade, frozen start, degraded operation |
| 9 Radiation and S0 accounting | CP2 exposure, tiers, RP-BLADE; P21b without S0 |
| 10 Ignition and shutdown requirements | CP2 operating sequence, startup options, R8, T-1..T-7 |
| 11 PSA structural handover | CP3; sent to the structural-architecture thread |
| 12 MAT2 comparison | CP3 load-path table (alternative, not promoted) |
| 13 Convergence history | `results/fda2.json` structure_runs[*].history; CP3 |
| 14 Propellant and tankage | CP3 T-A and LOW |
| 15 Mission and acceleration profiles | CP3 profiles, missions |
| 16 Parametric Fiji Drive assemblies | `fda2.py` layout()/components() → layout.json; make_review.py |
| 17 Integrated Blender review model | `REVIEW_FIJI_DRIVE_ARCHITECTURE.blend` |
| 18 Renders | `phase2/page/img/` |
| 19 Review page | `phase2/page/` (private artifact, Phase I kept below) |
| 20 Remaining problems and assumptions | RP-BLADE, RP-DOSE, RP-SYN, RP-BOOT; register entries |
| 21 Commit SHA and validation | given in the thread reply with the final commit; unit tests and production-unchanged check below |
| 22 Phase III proposal | below |

## Validation

- Unit tests: `python3 -m unittest discover -s tests`: 527 tests OK (1 skipped), 2026-12-05.
- Production unchanged: against main the branch changes only `data/technology_register.toml` (nothing in src/, tools/, tests/, godot/, web/ or CI reads it), TODO and `work/`; a full build of the approved ship from this branch left every tracked file unchanged. No full pipeline: no generator or geometry infrastructure changed.
- Model checks: energy ledger closes to 0; convergence step < 0.5 % for every closing run; crew dose 47 mSv against 50 mSv.


## Phase III proposal (production integration)

1. Close RP-BLADE first: a shadow collar at the shield rim or blade roots forward of the shield cone; rerun the coupled closure.
2. Shorten the ship: vessels in the T-A keepout gaps where the keepouts allow; recheck LOW and the thrust path.
3. PSA structural pass at the converged loads (Fortress keel lead, MAT2 alternative), dynamics with the 0.1 deg TVC case.
4. Decide the design point with the honest masses: 0.5 g (61 kt) or 0.35 g (about 36 kt) with 0.5-1.36 g surge.
5. Then promote: generators in `src/wayfarer/components/` for the Lattice Core, shield and HOT blades (M3), parameters into `data/wayfarer_3d.toml` with register refs, full pipeline and accept; runtime export for the web viewer.

