# FDA Phase II: Fiji Lattice Core engineering (working report)

Track F (fiction), with the Track R values reported beside it. Owner brief 2026-12-05 08:21Z. Branch `claude/cloud/fiji-drive-architecture`.
Model `phase2/fda2.py` → `phase2/results/fda2.json` (inputs hash 0901054d38a35fcd). Nothing here changes production geometry, `src/`,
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
