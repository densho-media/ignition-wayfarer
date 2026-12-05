# FDA Phase II: Fiji Lattice Core engineering (working report)

Track F (fiction), with the Track R values reported beside it. Owner brief 2026-12-05 08:21Z. Branch `claude/cloud/fiji-drive-architecture`.
Model `phase2/fda2.py` → `phase2/results/fda2.json` (inputs hash 7db8cb17d9313c81). Nothing here changes production geometry, `src/`,
Drive or canon. Every value is PROTOTYPE unless it names a canon row or a register entry. This file grows checkpoint by checkpoint.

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

### Closure (departure mass, Fortress-keel quick runs, by FT-14 working strength, lattice state and departure acceleration)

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

### Phase II reference (0.5 g departure, 1,000 K, FT-14 6 MJ/kg, Fortress keel)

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

Nominal 131.7 T over 1,387 m3 (field extent 1.34 of the plasma volume, plasma radius optimized for the least stored field) stores 9.57 TJ at 6.9 GPa; at saturation 150 T it is 12.42 TJ at 9.0 GPa.

| Value | Basis | Number |
| --- | --- | --- |
| Constituent fibre | FT-14B | 24 MJ/kg |
| Composite ultimate | x Vf 0.6 x knockdown 0.625 | 9.0 MJ/kg (13.9 GPa) |
| Working allowable | / 1.5 | 6.0 MJ/kg (9.3 GPa) |
| Saturation at ultimate | W_sat / ultimate capacity | factor 1.16 |
| Member efficiency | bending, buckling, off-axis | 0.6 |

| Cage item | Mass |
| --- | --- |
| cage virial floor | 1,595 t |
| cage members extra | 1,064 t |
| joints | 399 t |
| alignment | 80 t |
| maintenance | 106 t |
| thermal isolation | 35 t |
| cage cooling | 1 t |
| fiji lattice | 319 t |
| cryostats | 160 t |
| seed coils | 32 t |
| seed cryocoolers | 84 t |
| field dump | 30 t |
| lattice thermal loop | 19 t |
| **field system total** | **3,923 t** |

Stored-energy failure: 2.3 kt TNT-equivalent at nominal. Quench and loss of cooling route it to the flush dump (hydrogen reserve); the cage is segmented so that a broken member unloads its neighbours inward. Qualification chain: fibre lot, coupon, element, member, joint, subscale coil at full stress, fatigue over the burn count, neutron fluence (register FT-14).

### Exposure of every drive component (II-C, FT-12)

Track R ray cast, 80,000 rays from the plasma volume, Te 80 keV. Geometric interception (first-hit share of directions) and species-dependent deposition (share of each emission that the part's layer stack keeps) are separate columns. Open sky (rays that leave without a hit): 29.7 %.

| Component | Tier | First hit | Bremsstrahlung deposited | Neutrons deposited | Synchrotron deposited | Absorbed share of fusion |
| --- | --- | --- | --- | --- | --- | --- |
| Fiji lattice bodies | LATTICE | 0.1567 | 0.1358 | 0.0469 | 0.0031 | 1.63e-02 |
| field-cage hoop bands | HOT | 0.0458 | 0.0397 | 0.0119 | 0.0009 | 4.76e-03 |
| forward end plug | HOT | 0.0570 | 0.0494 | 0.0281 | 0.0011 | 6.02e-03 |
| forward shadow shield | HOT | 0.0937 | 0.0813 | 0.0503 | 0.0019 | 9.94e-03 |
| lattice tip blankets | HOT | 0.2609 | 0.2264 | 0.1280 | 0.0052 | 2.76e-02 |
| magnetic manifold | HOT | 0.0233 | 0.0202 | 0.0070 | 0.0005 | 2.43e-03 |
| nozzle coils | HOT | 0.0003 | 0.0003 | 0.0001 | 0.0000 | 3.39e-05 |
| propulsion channels | HOT | 0.0012 | 0.0010 | 0.0003 | 0.0000 | 1.21e-04 |
| seed coils | CRYO | 0.0204 | 0.0172 | 0.0062 | 0.0010 | 2.07e-03 |
| thrust longerons | HOT | 0.0439 | 0.0288 | 0.0111 | 0.0088 | 3.56e-03 |

Drawn total 7.28 % of fusion power against the Track F 4e-05: the declared FT-12 x FT-13 advance is a factor 1,821. The Track F allocation by tier (proportions of the drawing):

| Tier | Temperature | Drawn share | Proportional heat | Budget | Further shadowing required |
| --- | --- | --- | --- | --- | --- |
| LATTICE | 1000 K | 22.4 % | 25.31 GW | 100.00 MW | x 253 |
| CRYO | 20 K | 2.8 % | 3.21 GW | 0.01 MW | x 321,360 |
| HOT | 2500 K | 74.7 % | 112.83 GW | rest to HOT | - |

Stand-off a shield or part needs to subtend FT-12's 5e-4 of the sky on its own (half-angle where the cap = 5e-4):

| Item | Radius | Distance now | Sky share now | Distance for 5e-4 |
| --- | --- | --- | --- | --- |
| casing aft face | 6.5 m | 26 m | 0.0152 | 145 m |
| habitat rings | 31.5 m | 255 m | 0.0038 | 704 m |
| T-A farm | 34.2 m | 270 m | 0.0040 | 764 m |
| Brow | 45.0 m | 369 m | 0.0037 | 1,005 m |

No drawn hardware reaches 5e-4 by distance alone: FT-12 is a property of the arrangement (shadowing by the shield, the curtain and edge-on blades), not a stand-off. Research problems carried: **RP-SYN** (1 % synchrotron needs a reflecting lattice face of about 0.99), **RP-BOOT** (ignition at partial field), **RP-DOSE** (below).

### Energy and mass-flow ledger (II-D, FT-13)

| Flow | Power |
| --- | --- |
| Fusion | 2,823.215 TW |
| Charged products | 2,442.480 TW |
| Bremsstrahlung | 331.345 TW |
| Synchrotron | 28.232 TW |
| Neutrons | 21.158 TW |
| Curtain (soft X-rays to propellant) | 0.162 TW |
| To hardware (FT-12 x FT-13, 4e-5) | 0.113 TW |
| Escaped photons | 359.309 TW |
| Escaped neutrons | 21.151 TW |
| Plasma into nozzle | 2,442.642 TW |
| Jet | 2,258.572 TW |
| Nozzle losses (leave with the exhaust) | 184.070 TW |

Energy closes to 0.0e+00. Required nozzle efficiency 0.925 (FT-16 PROPOSED). Mass flow 12.25 kg/s = reacted 7.99 (He-3 4.79, D 3.20) + unburned 0.10 + hydrogen 4.16 kg/s; the curtain hydrogen is part of the hydrogen and counted once. The 0.1 deposited share applies only to soft X-rays in curtain sight lines; hard X-rays and neutrons are never credited to it.

### 2,400 K HOT section (II-F, FT-15)

| Quantity | Value |
| --- | --- |
| Drive heat / other committed / design (10 % reserve, S0 excluded) | 112.9 / 3.07 / 127.6 GW |
| Surface / lithium vapour / source walls | 2400 / 2450 / 2500 K |
| Lithium vapour pressure | 4.2 MPa |
| Vapour flow (latent 20 MJ/kg) vs WSI liquid flow | 6,380 vs 12,185 kg/s |
| Planform (WSI) | 41,451 m2 (15,763 m2) |
| Three blades, r 6.5 to 60 m, HOT length (WSI) | 258 m (172 m) |
| Masses: area / transport / machinery / P13 bulkhead | 387 t / 2,584 t / 207 t / 45 t |
| Pumping (liquid return) | 4.8 MW |
| Expansion 300 to 2,450 K: C/C fins / Mo-Re trunks | 3.2 / 12.9 mm/m (3.3 m per trunk run; sliding fin clevises; trunk bellows every 20 m (13 per trunk run)) |
| Frozen start (FDA-RQ-04) | 3.0 TJ at 5 % power: 9 min; keeping HOT above 454 K would take 0.25 GW |
| One blade of three lost | thrust limited to 73 % |
| S0 (conditional, not credited) | 5.1 GW |

Blade trade (three blades kept, D-F; width chosen, PROTOTYPE r 60 m):

| r outer | Span | HOT length | Growth vs WSI |
| --- | --- | --- | --- |
| 37 m | 74 m | 453 m | +281 m |
| 50 m | 100 m | 318 m | +145 m |
| 60 m | 120 m | 258 m | +86 m |
| 70 m | 140 m | 218 m | +45 m |
| 87 m | 174 m | 172 m | -1 m |

Only the radiating area scales as 1/T^4. Transport keeps 0.55 of the WSI per-watt mass (refractory walls at 4 MPa instead of liquid lithium at 300 K sensible heat), so HOT mass is dominated by transport, not fins. The P13 bulkhead becomes a refractory W/C-C stack; L2 (896 K), WARM (490 K) and LOW (320 K) keep their blades and their own budgets, separated from HOT by P13. The blades stay edge-on to the burn (planes through the axis), so only their aft edges and the off-axis plasma see them.

### P21b and the HOT budget without S0 (section 12)

At jet power 2,259 TW the plume-photon share that fills the S0 credit is 73 ppm of jet power (784 ppm at WSI-1.1, scaling as 1/P_jet). S0 (5.1 GW) is not credited; the HOT design carries a 11.6 GW reserve on its own area.

### Operating sequence (II-G)

| State | Lattice | Field | Fusion | Duration | Energy |
| --- | --- | --- | --- | --- | --- |
| Cold | 300 (yard) / coast | 0 | 0 | - | - |
| Seed-field preparation | 300 | 5 T seed (REBCO, 20 K) | 0 | 22 min on L2 | 13.8 GJ electrical |
| Lattice thermal conditioning | 300 -> 650 (activation) | 5 T | 0 | 1.6 h on L2 heaters | 0.06 TJ |
| Field establishment (thermal bootstrap) | 650 -> 1,000 | 5 -> 132 T | low-power burn ~10 TW at partial field | ~10-20 min | 9.57 TJ field from thermal free energy (canon energy rule) + 0.06 TJ sensible |
| HOT thaw at low power | 1,000 (held) | 132 T | <= 5 % of design | ~10 min (FDA-RQ-04: lithium frozen between burns) | ~3 TJ into the HOT hardware |
| Ignition to design power | 1,000 (held +-1 K) | 132 T | -> 2823 TW | thrust ramp >= 60 s (jerk-limited, PSA case T-1) | - |
| Sustained burn | 1,000 +-1 | 132 T | set by feed | days | - |
| Throttle transitions | 1,000 +-1 | held | feed-controlled, <= 2 %/s | - | - |
| Controlled shutdown | 1,000 -> 620 | held (release 550 K) | feed ramp to zero, 60 s | 60 s | - |
| Hot standby | 620 | 132 T frozen (between release 550 K and activation 650 K) | 0 | weeks (coast) | heater power to cover the isolation leak |
| Restart from standby | 620 -> 1,000 | held | bootstrap burn | ~5 min | 0.06 TJ sensible |
| Emergency shutdown (R8) | held | held | 0.3 s detection + 2 s feed ramp; burn-down 0.10 s | 2.3 s | - |
| Loss of lattice cooling (trip) | +0.6 K/s | rises toward 150 T | feed trip <= 0.5 s | saturation in 160 s, quench in 638 s | quench: 9.57 TJ to the flush dump |

Startup options (FDA-RQ-03):

| Option | Time | Mass | Verdict |
| --- | --- | --- | --- |
| S-A L2 electrical charge of the full field | 253.23 h | 0 t | first ignition only: days |
| S-B Dedicated startup store (Li-ion 150 Wh/kg) | 1.00 h | 17,726 t | rejected: the store would weigh as much as the ship |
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

### Crew dose behind the drive (RP-DOSE, Track R)

Neutron power 21.2 TW; habitat 439 m from the burn. Unshielded 891,722 Sv/s; behind the hardware shadow shield (1e-4) 321,020 Sv/h. A 50 mSv budget over 28.7 burn days needs attenuation 2.3e-14: by the shield alone about 2.2 m more LiH, +629 t dry (about 3x in departure mass). The propellant farm in the line of sight is a hydrogen shield whose column is not yet computed, so the reference does not include this mass. This is the largest open item after CP2.

