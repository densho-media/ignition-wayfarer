# FDA Phase II: Fiji Lattice Core engineering (working report)

Track F (fiction), with the Track R values reported beside it. Owner brief 2026-12-05 08:21Z. Branch `claude/cloud/fiji-drive-architecture`.
Model `phase2/fda2.py` → `phase2/results/fda2.json` (inputs hash c897c96a6d5aa502). Nothing here changes production geometry, `src/`,
Drive or canon. Every value is PROTOTYPE unless it names a canon row or a register entry. This file grows checkpoint by checkpoint.

<!-- REF -->
**Current reference (0.5 g at loaded departure, lattice 1,000 K / 132 T, FT-14B 6 MJ/kg, Fortress keel, whole-ship coupling):** departure 58,136 t, dry 20,667 t, thrust 285 MN, fusion 3,416 TW, drive 7,398 t, HOT 3,873 t, ship length 626 m, end acceleration at constant thrust 1.36 g, crew dose from the drive 49 mSv per mission.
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

Nominal 131.7 T over 1,617 m3 (field extent 1.29 of the plasma volume, plasma radius optimized for the least stored field) stores 11.16 TJ at 6.9 GPa; at saturation 150 T it is 14.48 TJ at 9.0 GPa.

| Value | Basis | Number |
| --- | --- | --- |
| Constituent fibre | FT-14B | 24 MJ/kg |
| Composite ultimate | x Vf 0.6 x knockdown 0.625 | 9.0 MJ/kg (13.9 GPa) |
| Working allowable | / 1.5 | 6.0 MJ/kg (9.3 GPa) |
| Saturation at ultimate | W_sat / ultimate capacity | factor 1.16 |
| Member efficiency | bending, buckling, off-axis | 0.6 |

| Cage item | Mass |
| --- | --- |
| cage virial floor | 1,860 t |
| cage members extra | 1,240 t |
| joints | 465 t |
| alignment | 93 t |
| maintenance | 124 t |
| thermal isolation | 40 t |
| cage cooling | 1 t |
| fiji lattice | 372 t |
| cryostats | 186 t |
| seed coils | 37 t |
| seed cryocoolers | 90 t |
| field dump | 35 t |
| lattice thermal loop | 19 t |
| **field system total** | **4,561 t** |

Stored-energy failure: 2.7 kt TNT-equivalent at nominal. Quench and loss of cooling route it to the flush dump (hydrogen reserve); the cage is segmented so that a broken member unloads its neighbours inward. Qualification chain: fibre lot, coupon, element, member, joint, subscale coil at full stress, fatigue over the burn count, neutron fluence (register FT-14).

### Exposure of every drive component (II-C, FT-12)

Track R ray cast, 80,000 rays from the plasma volume, Te 80 keV. Geometric interception (first-hit share of directions) and species-dependent deposition (share of each emission that the part's layer stack keeps) are separate columns. Open sky (rays that leave without a hit): 30.9 %.

| Component | Tier | First hit | Bremsstrahlung deposited | Neutrons deposited | Synchrotron deposited | Absorbed share of fusion |
| --- | --- | --- | --- | --- | --- | --- |
| Fiji lattice bodies | LATTICE | 0.1547 | 0.1341 | 0.0462 | 0.0031 | 1.61e-02 |
| field-cage hoop bands | HOT | 0.0490 | 0.0425 | 0.0127 | 0.0010 | 5.09e-03 |
| forward end plug | HOT | 0.0556 | 0.0482 | 0.0274 | 0.0011 | 5.87e-03 |
| forward shadow shield | HOT | 0.0935 | 0.0811 | 0.0501 | 0.0019 | 9.91e-03 |
| lattice tip blankets | HOT | 0.2482 | 0.2153 | 0.1217 | 0.0050 | 2.62e-02 |
| magnetic manifold | HOT | 0.0225 | 0.0195 | 0.0067 | 0.0005 | 2.35e-03 |
| nozzle coils | HOT | 0.0002 | 0.0002 | 0.0001 | 0.0000 | 2.09e-05 |
| propulsion channels | HOT | 0.0010 | 0.0009 | 0.0003 | 0.0000 | 1.06e-04 |
| seed coils | CRYO | 0.0220 | 0.0185 | 0.0067 | 0.0011 | 2.24e-03 |
| thrust longerons | HOT | 0.0440 | 0.0289 | 0.0111 | 0.0088 | 3.56e-03 |

Drawn total 7.15 % of fusion power against the Track F 4e-05: the declared FT-12 x FT-13 advance is a factor 1,787. The Track F allocation by tier (proportions of the drawing):

| Tier | Temperature | Drawn share | Proportional heat | Budget | Further shadowing required |
| --- | --- | --- | --- | --- | --- |
| LATTICE | 1000 K | 22.5 % | 30.80 GW | 100.00 MW | x 308 |
| CRYO | 20 K | 3.1 % | 4.27 GW | 0.01 MW | x 427,318 |
| HOT | 2500 K | 74.3 % | 136.56 GW | rest to HOT | - |

Stand-off a shield or part needs to subtend FT-12's 5e-4 of the sky on its own (half-angle where the cap = 5e-4):

| Item | Radius | Distance now | Sky share now | Distance for 5e-4 |
| --- | --- | --- | --- | --- |
| casing aft face | 6.5 m | 29 m | 0.0120 | 145 m |
| habitat rings | 31.5 m | 258 m | 0.0037 | 704 m |
| T-A farm | 34.2 m | 274 m | 0.0039 | 764 m |
| Brow | 45.0 m | 373 m | 0.0036 | 1,005 m |

No drawn hardware reaches 5e-4 by distance alone: FT-12 is a property of the arrangement (shadowing by the shield, the curtain and edge-on blades), not a stand-off. Research problems carried: **RP-SYN** (1 % synchrotron needs a reflecting lattice face of about 0.99), **RP-BOOT** (ignition at partial field), **RP-DOSE** (below).

### Energy and mass-flow ledger (II-D, FT-13)

| Flow | Power |
| --- | --- |
| Fusion | 3,416.422 TW |
| Charged products | 2,955.688 TW |
| Bremsstrahlung | 400.966 TW |
| Synchrotron | 34.164 TW |
| Neutrons | 25.603 TW |
| Curtain (soft X-rays to propellant) | 0.196 TW |
| To hardware (FT-12 x FT-13, 4e-5) | 0.137 TW |
| Escaped photons | 434.806 TW |
| Escaped neutrons | 25.596 TW |
| Plasma into nozzle | 2,955.884 TW |
| Jet | 2,733.137 TW |
| Nozzle losses (leave with the exhaust) | 222.746 TW |

Energy closes to 0.0e+00. Required nozzle efficiency 0.925 (FT-16 PROPOSED). Mass flow 14.83 kg/s = reacted 9.67 (He-3 5.80, D 3.87) + unburned 0.12 + hydrogen 5.03 kg/s; the curtain hydrogen is part of the hydrogen and counted once. The 0.1 deposited share applies only to soft X-rays in curtain sight lines; hard X-rays and neutrons are never credited to it.

### 2,400 K HOT section (II-F, FT-15)

| Quantity | Value |
| --- | --- |
| Drive heat / other committed / design (10 % reserve, S0 excluded) | 136.7 / 3.07 / 153.7 GW |
| Surface / lithium vapour / source walls | 2400 / 2450 / 2500 K |
| Lithium vapour pressure | 4.2 MPa |
| Vapour flow (latent 20 MJ/kg) vs WSI liquid flow | 7,685 vs 12,185 kg/s |
| Planform (WSI) | 49,929 m2 (15,763 m2) |
| Three blades, r 6.5 to 87 m, HOT length (WSI) | 207 m (172 m) |
| Masses: area / transport / machinery / P13 bulkhead | 467 t / 3,112 t / 249 t / 45 t |
| Pumping (liquid return) | 5.8 MW |
| Expansion 300 to 2,450 K: C/C fins / Mo-Re trunks | 3.2 / 12.9 mm/m (2.7 m per trunk run; sliding fin clevises; trunk bellows every 20 m (10 per trunk run)) |
| Frozen start (FDA-RQ-04) | 3.7 TJ at 5 % power: 9 min; keeping HOT above 454 K would take 0.30 GW |
| One blade of three lost | thrust limited to 73 % |
| S0 (conditional, not credited) | 5.1 GW |

Blade trade (three blades kept, D-F; width chosen, PROTOTYPE r 60 m):

| r outer | Span | HOT length | Growth vs WSI |
| --- | --- | --- | --- |
| 37 m | 74 m | 546 m | +373 m |
| 60 m | 120 m | 311 m | +139 m |
| 75 m | 150 m | 243 m | +71 m |
| 87 m | 174 m | 207 m | +34 m |
| 100 m | 200 m | 178 m | +6 m |

Only the radiating area scales as 1/T^4. Transport keeps 0.55 of the WSI per-watt mass (refractory walls at 4 MPa instead of liquid lithium at 300 K sensible heat), so HOT mass is dominated by transport, not fins. The P13 bulkhead becomes a refractory W/C-C stack; L2 (896 K), WARM (490 K) and LOW (320 K) keep their blades and their own budgets, separated from HOT by P13. The blades stay edge-on to the burn (planes through the axis), so only their aft edges and the off-axis plasma see them.

### P21b and the HOT budget without S0 (section 12)

At jet power 2,733 TW the plume-photon share that fills the S0 credit is 60 ppm of jet power (784 ppm at WSI-1.1, scaling as 1/P_jet). S0 (5.1 GW) is not credited; the HOT design carries a 14.0 GW reserve on its own area.

### Operating sequence (II-G)

| State | Lattice | Field | Fusion | Duration | Energy |
| --- | --- | --- | --- | --- | --- |
| Cold | 300 (yard) / coast | 0 | 0 | - | - |
| Seed-field preparation | 300 | 5 T seed (REBCO, 20 K) | 0 | 26 min on L2 | 16.1 GJ electrical |
| Lattice thermal conditioning | 300 -> 650 (activation) | 5 T | 0 | 1.9 h on L2 heaters | 0.07 TJ |
| Field establishment (thermal bootstrap) | 650 -> 1,000 | 5 -> 132 T | low-power burn ~10 TW at partial field | ~10-20 min | 11.16 TJ field from thermal free energy (canon energy rule) + 0.07 TJ sensible |
| HOT thaw at low power | 1,000 (held) | 132 T | <= 5 % of design | ~10 min (FDA-RQ-04: lithium frozen between burns) | ~3 TJ into the HOT hardware |
| Ignition to design power | 1,000 (held +-1 K) | 132 T | -> 3416 TW | thrust ramp >= 60 s (jerk-limited, PSA case T-1) | - |
| Sustained burn | 1,000 +-1 | 132 T | set by feed | days | - |
| Throttle transitions | 1,000 +-1 | held | feed-controlled, <= 2 %/s | - | - |
| Controlled shutdown | 1,000 -> 620 | held (release 550 K) | feed ramp to zero, 60 s | 60 s | - |
| Hot standby | 620 | 132 T frozen (between release 550 K and activation 650 K) | 0 | weeks (coast) | heater power to cover the isolation leak |
| Restart from standby | 620 -> 1,000 | held | bootstrap burn | ~5 min | 0.07 TJ sensible |
| Emergency shutdown (R8) | held | held | 0.3 s detection + 2 s feed ramp; burn-down 0.10 s | 2.3 s | - |
| Loss of lattice cooling (trip) | +0.5 K/s | rises toward 150 T | feed trip <= 0.5 s | saturation in 186 s, quench in 744 s | quench: 11.16 TJ to the flush dump |

Startup options (FDA-RQ-03):

| Option | Time | Mass | Verdict |
| --- | --- | --- | --- |
| S-A L2 electrical charge of the full field | 295.22 h | 0 t | first ignition only: days |
| S-B Dedicated startup store (Li-ion 150 Wh/kg) | 1.00 h | 20,666 t | rejected: the store would weigh as much as the ship |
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

The habitat rings sit aft of the propellant farm, so the farm does not shadow them; the forward shield does it alone. Neutron power 25.6 TW, rings 325 m from the burn: unshielded 1,962,118 Sv/s. The shield is therefore sized for the crew, not only the hardware: attenuation 1e-14 = 3.2 m LiH behind 6 cm W. Mission dose from the drive over 28.7 burn days: neutrons 48.6 mSv, hard photons 0.0003 mSv, against a 50 mSv planning budget (closes). Scatter from the HOT blades and capture gammas in the shield stay OPEN.


## CP3: whole-ship convergence, structure handover, tanks, mass properties, crew profiles

### Coupled convergence (II-I)

Every iteration now carries the whole-ship consequences: thrust → fusion power → core layout → exposure, cage, drive → HOT area and blade length → propellant → T-A farm and LOW growth → ship length → casing and thrust-path mass (stability included) → departure mass. Convergence step < 0.5 %.

| Structure | Departure | Dry | Drive | HOT | Structure | Thrust | Fusion | Ship length shift | Iterations |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Fortress keel | 58,136 t | 20,667 t | 7,398 t | 3,873 t | 2,488 t | 285 MN | 3,416 TW | +67 m | 12 |
| existing H rails | no closure (diverges: stability of the long thrust path) | | | | | | | | |
| Fortress keel + MAT2 | 54,534 t | 19,387 t | 7,092 t | 3,637 t | 2,071 t | 267 MN | 3,201 TW | +52 m | 12 |

Whole-ship closure scan (quick runs, Fortress keel; departure mass by FT-14 working strength, lattice state and departure acceleration):

| FT-14 working | Lattice | 0.136 g | 0.25 g | 0.35 g | 0.5 g |
| --- | --- | --- | --- | --- | --- |
| 3 MJ/kg | 1000 K | 25.1 kt | 38.3 kt | 58.0 kt | no closure |
| 3 MJ/kg | 1100 K | 23.3 kt | 33.5 kt | 47.3 kt | no closure |
| 6 MJ/kg | 1000 K | 21.0 kt | 27.3 kt | 35.0 kt | 53.4 kt |
| 6 MJ/kg | 1100 K | 20.0 kt | 25.1 kt | 31.2 kt | 44.7 kt |
| 9 MJ/kg | 1000 K | 19.9 kt | 24.7 kt | 30.2 kt | 41.9 kt |
| 9 MJ/kg | 1100 K | 19.0 kt | 23.0 kt | 27.6 kt | 36.9 kt |

The Fortress keel (r 10 m) is the lead load path. MAT2 is reported as the alternative and is not promoted (owner rule); the existing H rails at r 5 m are too slender for a path this long.

Thrust path (lead): Fortress keel, r 10 m, length 312 m, root load 399 MN (ultimate 1.4), strength governs, 403 t.

### Propellant, tanks and LOW (T-A)

| Species | Loaded | WSI-1.1 | Volume | Growth |
| --- | --- | --- | --- | --- |
| helium-3 | 14,660 t | 4,124 t | 257,020 m3 | x 3.55 |
| deuterium | 9,789 t | 2,754 t | 61,388 m3 | x 3.55 |
| hydrogen | 13,020 t | 3,663 t | 189,898 m3 | x 3.55 |

T-A keeps its 13 vessels and gains an inner ring of 6 (R 14 m, a 6.45 m; clearances 0.85 m to the outer ring and 1.05 m to the casing); all 19 then stretch to 231 m (WSI 95 m; stretch-only alternative +243 m). Cryocooler input 3.46 MW; LOW grows 32.8 m to restore its one-loop margin. The habitat is unchanged and moves forward with everything forward of HOT.

### Mass properties and attitude

| Item | Mass | x |
| --- | --- | --- |
| rest of ship (WSI bodies less drive, HOT, tankage) | 1,837 t | 110 m |
| Fiji drive | 7,398 t | -163 m |
| HOT section | 3,873 t | -30 m |
| primary structure + thrust path | 2,488 t | 107 m |
| tankage | 5,183 t | 292 m |

Ship x -211 to 415 m: 626 m (WSI-1.1 356 m). CG full 199 m, empty 41 m (travel 159 m). Pitch inertia full 1.83e+12 kg m2. A 0.1 deg thrust misalignment at full thrust makes 199 MN m; thrust-vector control is differential channel flux (T-6), not RCS.

### Acceleration profiles and the crew (II-J)

| Profile | Total burn | Max | Longest burn | Upright work | Couch week |
| --- | --- | --- | --- | --- | --- |
| constant thrust | 28.7 d | 1.36 g | 10.0 d | yes | yes |
| acceleration-limited 0.25 g | 90.6 d | 0.25 g | 22.6 d | yes | yes |
| acceleration-limited 0.5 g | 45.3 d | 0.50 g | 11.3 d | yes | yes |
| acceleration-limited 1.0 g | 29.6 d | 1.00 g | 10.0 d | yes | yes |
| acceleration-limited 1.36 g | 28.7 d | 1.36 g | 10.0 d | yes | yes |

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
