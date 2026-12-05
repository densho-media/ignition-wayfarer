# FDA Phase I: Fiji Drive Architecture and Capability Study

Owner brief 2026-12-05 07:09Z. Branch `claude/cloud/fiji-drive-architecture` from main 01e395b. Research only: WSI-1.1 stays the production
reference, and nothing here changes `data/`, `src/`, the geometry, the Drive workbooks or canon.

Code: `fda.py` (standard library; about 10 s) → `results/fda.json`. Every number below comes from that file unless it is marked
IMPORTED (an earlier Wayfarer study), CANON (an owner workbook row), LITERATURE (a recalled published value, not re-read here) or
PROTOTYPE (a choice made here). The model reproduces the released ship to 0.16 t (16,355.9 t).

## Summary

1. **Acceleration is a power, heat and drive-mass problem, not an energy problem.** At a fixed exhaust velocity and the fixed
   four-burn 0.016 c mission, the propellant and the total fusion energy (2.4e21 J, 4,040 t of helium-3 reacted) are the same at every
   acceleration. What grows with acceleration is the drive's power, its absorbed heat and the structure's load. The dry mass that pays for
   them is then multiplied about 3.8 times by the rocket equation and the tankage.
2. **No candidate closes on today's engineering (Track R), even at the current 0.136 g.** The drawn Vertex cluster closes below
   0.001 g. A direct-fusion drive with today's projected specific power closes below 0.0001 g. A pulsed FDP-1-class drive closes
   below 0.003 g. This repeats the Vertex result (no closure on established engineering) with one framework. It is preserved as a
   finding, not a stop.
3. **The canon drive itself has a ceiling.** With its own Track F values (250 t at 209 TW of jet power, absorbed fraction 4e-5, 1,800 K
   HOT radiators), the full-return 0.016 c ship closes up to about **0.71 g** departure at any mass. 0.25 g costs +21 % departure mass,
   and 0.5 g costs +123 % (Fortress keel). **1.0 g and 1.5 g do not close.**
4. **The canon Fiji law, sized honestly, is heavier than the 250 t allowance.** 150 T over the canon plasma volume stores about 1.0 TJ
   at 261 TW. Holding that magnetic pressure needs about 1,000 t of tension structure at 1 MJ/kg (the virial floor), before the lattice,
   shield and nozzles. A Fiji Lattice Core with only the canon law and a radiation advance (F2) closes up to **0.27 g**.
5. **Fiji's real lever is power density, not radiation.** Under the canon B^4 proxy, the stored field energy at a given power falls as
   1/B^2. Going from 5 T to 150 T shrinks the plasma 810,000 times and the virial floor 900 times. Fiji does nothing for photons,
   neutrons or waste heat. The canon absorbed fraction of 4e-5 needs a separate, declared radiation advance: the hardware in sight of the
   burn, times the share of the intercepted energy it keeps, must stay under **1.9e-4 of the sky**.
6. **Preferred direction: the Fiji Lattice Core in the canon topology (one core, a magnetic manifold, four nozzles).** It needs four
   declared advances (FT-12 to FT-15), with a dual-mode surge injector (FD-S1) for high-g manoeuvres. With those advances (candidate F3) the
   ship reproduces WSI-1.1 within 2 % at 0.136 g, flies **0.25 g sustained at +13 % departure mass** and **0.5 g at +45 %**, and caps
   near 1.3-1.4 g.
   - 1.0 g sustained costs three times the ship and 232 GW of drive heat.
   - 1.0 g and 1.5 g should be **surge capabilities** (minutes to an hour, lower exhaust velocity at the same power), not the cruise
     design point.
7. **What acceleration buys.** Inner and outer Solar System trips shorten a lot: a Mars round trip goes from 18.5 to 6.5 days, and
   Neptune from 75 to 30 days. Heliopause and deep-space missions are coast-dominated at 0.016 c: 2,000 AU takes 1,499 days at 0.136 g
   and 1,452 days at 1 g.
8. **Interfaces answered.**
   - R8: the drive follows the 0.3 s + 2 s ramp. Fusion lags the fuel feed by about 0.10 s, which gives **1.40 full-thrust-equivalent
     seconds** against the commanded 1.3. No quench or field dump is part of R8.
   - P21b: at higher thrust the allowed plume-photon share falls as 1/power, from 784 ppm at 0.136 g to 377 ppm at 0.25 g and
     147 ppm at 0.5 g.
   - The HOT reserve without the conditional S0 credit is only 0.22 GW today.

## 1. Historical propulsion research synthesis

| Line of work | Where | Result kept |
| --- | --- | --- |
| Canon Fiji / Lattice Drive (Drive workbook) | `13j9_...` 04, 05, 20, 35 | D-3He, 1 core → 4 nozzles (LOCKED); B_eff = 5 T × A_B(T), A_max 30, 150 T (WORKING); η 0.8, absorbed fraction 1e-4 → 4e-5 (B01); 160 TW calibration over 34.9 m³; P1 absorbed heat and P6 magnet virial OPEN FUNDAMENTAL |
| Fiji Drive v2-v4 (2026-11-02/03) | `lab/variants/fiji-drive` (SUPERSEDED) | continuous core intercepts its own light: about 0.08 TW, not 261 TW; pulsed 5-10 TW; neutral share 0.10-0.34 |
| FDP-1 pulsed drive | `lab/variants/fdp1`, `lab/studies/four-burn-mission` | 0.016 c × 4 closes only at 0.0069 g and 20.8 kt (speculative tier); 1 g short by 89× |
| Vertex T00-T06, Engine 1.1-1.8 | main, `docs/MODEL.md` | 264-part cluster; structure, magnet, plasma and radiation studies; 1.5: photons must be ≤ 0.59 % of yield, radiator 854× |
| Vertex 1.6 / 1.6A (Fiji-assisted) | `src/wayfarer/vertex_fiji*.py` | NEGATIVE / BOUNDED: Fiji liner 23×, plain W 18×; magnetization bounded near 3.5 T; lattices in sight of the burn fail face flux by 1,700-7,400× |
| Vertex 1.6B, 1.7, 1.8, 2.0-2.11 | `lab/studies/vertex-closure` (PARKED) | no closure on established physics; best ledgers need declared speculative items; gate failed (no closure below 8.1 kt) |
| EXT-01 external pulse, accelerator fusion | `lab/studies/external-pulse`, `accelerator-fusion` | no concept closes; accelerator route rejected (Coulomb scattering, space charge) |
| Compact engine C1-C4, thermal, source, pulse | `lab/studies/vertex-compact-engine` (PARKED) | topology and burn position, not field strength, set interception (ENG-065); moved burn 4 m aft: 0.94 MN at 1,155× heat |
| Fusion Engineering (fusion-ignition) | `lab/studies/fusion-ignition` | pulsed target: 85 % of the yield leaves as X-rays; 64 % of directions hit hardware; coupled thrust 0.74 MN vs 21.8 |
| Selective fusion | `lab/studies/selective-fusion` | spin polarisation and hot-ion operation help, but do not remove the photon floor |
| FORTRESS propulsion and envelopes | `lab/studies/fortress-*` | acceleration doctrine: cruise ≤ 1.5 G, surge 3 G ≤ 1 h, 10 G for 60 s; FD-S1 surge injector (M2); 3 G sustained = 22× drive power (gap GAP-S1) |
| ISSA, PSA, WSI-1.1 | `lab/studies/wsi-architecture` | 16,355.9 t; 21.8 MN thrust-bounded structure; HOT 1,800 K; S0 conditional on P21b; MAT2 −304.8 t |

**Not repeated here:** the plasma, magnet, nozzle and radiation transport studies above. This study takes their bounded results as
inputs. It asks what the whole ship needs from any drive at each acceleration.

### 1.1 Discrepancies between lore, canon and the prototype

| Item | Finding | Action |
| --- | --- | --- |
| **0.16 c vs 0.016 c** | Every current owner row gives 0.016 c: S&E 02_SHIP_INPUTS `target_speed_c` LOCKED, S&E 50_MISSION LOCKED GOAL, Timeline T056 "roughly 0.016c" (Locked), Fiji 35 LOCKED, Eye `wayfarer_beta` LOCKED. 0.16c appears only as a legacy or retired marker: TOC 04_OVERLAPS (legacy TXT files: provenance only), TOC 01 row 12 ("T056 corrected from ~0.16c to ~0.016c", 2026-09-27), S&E 15 rows 188 and 205 ("do not reintroduce 0.16c"), and our livery readback (no active string). | No change. The one stale item is Tale 80_OPEN_VARIABLES **WTF-11** "Speed synchronization": it is still OPEN, although the Timeline was fixed. Proposed for the owner: close WTF-11 as resolved (a Drive edit, not made). Physics note: four 0.16 c burns at the D-3He fuel limit (ve about 0.079 c, 23,800 km/s) would need a mass ratio of about 3,000 (relativity ignored), against 2.7 today: not a fusion-rocket mission. |
| Design load | S&E 07 `design_thrust` 29.42 MN (1.5 g at 2,000 t, DERIVED) and the LOCKED 0 → 1.5 g ramp "stay the design load case" (S&E 15 row 240). WSI-1.1 is thrust-bounded at 21.8 MN, with 1.5 g as a separate equipment envelope. | Recorded. The primary structure's along-thrust ultimate at departure is 0.19 g (21.8 MN × 1.4 / 16,356 t), and its stability limit is 0.27 g. Any acceleration scenario above today's is a PSA re-closure. |
| First Ignition profile | Canon BASELINE: a linear 0 → 1.5 g ramp to 0.016 c in 7.55 d over 6.97 AU (1.5-2 kt ship). The flown WSI-1.1 operating point is power-limited: 36.9 d over 49 AU at 0.136-0.174 g. | Already recorded by B01 and pass 7. This study keeps both and adds the scenarios. |
| Drive mass | The WSI-1.1 ledger carries the drive as the HISTORICAL 250 t allowance. The drawn Vertex cluster is 6,403 t (FPS V1.1). The canon field law needs about 1 kt of field structure alone at 1 MJ/kg (section 3). | The 250 t holds only with the advances FT-14 / FT-12 / FT-13 (section 12). |
| Directed efficiency | η 0.8 needs at least 80 % of the fusion power in charged form. At 100 keV, 1:1 D-3He radiates 20.5 % (bremsstrahlung 18.5 %, D-D neutrons 1.0 %, synchrotron 1 %), which leaves 79.5 % charged; at the canon 2.5:1 He-3:D it radiates 34.6 %. | η 0.8 needs hot-ion operation (13.5 % radiated at Ti 150 / Te 80 keV) or intercepted energy returned to the exhaust (FT-13). It is not free. |
| Topology | Canon LOCKED: 1 core → 4 nozzles. The Vertex reference is four independent engines (REC-1..5 open). | The preferred direction returns to the canon topology (section 11). |

## 2. Current Fiji technology specification

**Canon (Fiji workbook, read 2026-12-05).**

| Item | Value | Status |
| --- | --- | --- |
| Field law | B_eff = B_seed × A_B(T), bounded by saturation and quench | LOCKED |
| Seed field | 5 T (NASA 2019 DFD point design) | BASELINE |
| Amplification | A_B = 1 + 29 S(x), smoothstep between 650 K and 1,100 K; A_max 30 | WORKING |
| Temperatures | release 550 K, activation 650 K, operating 1,000 K (A_B 26.3, 132 T), saturation 1,100 K (150 T, 9.0 GPa), quench 1,400 K | WORKING |
| Energy | Fiji creates no energy; field energy is charged and discharged | LOCKED |
| Heat | heat only controls the lattice state; the lattice is not a heat sink | LOCKED |
| Radiation | fields shape charged plasma only; Fiji has no neutral-radiation property | LOCKED PHYSICS |
| Optical gating | light locally conditions the lattice as a trim layer; it creates no field and carries no thrust energy | WORKING |
| Topology | 1 core → common plasma → 1 manifold → 4 channels → 4 magnetic nozzles | LOCKED |
| Scale | 160 TW needs about 34.9 m³ of plasma at A_B 30 (B^4 proxy, order of magnitude) | WORKING |

**What follows from the canon law (DERIVED, at the WSI-1.1 power of 261 TW):**

- Plasma about 57 m³ (r ≈ 1.5 m, about 8 m long). Stored field energy about 1.0 TJ at a field extent of twice the plasma volume.
  The virial floor is about 1,000 t at 1 MJ/kg.
- **Amplification sweep.**

  | A_B | B | Plasma | Field energy | Virial floor |
  | --- | --- | --- | --- | --- |
  | 1 | 5 T | 4.6e7 m³ | 9.2e14 J | 920 kt |
  | 10 | 50 T | 4,600 m³ | 9.2e12 J | 9.2 kt |
  | 30 | 150 T | 57 m³ | 1.0e12 J | 1.0 kt |

  This is why the drive needs Fiji at all: without amplification no field structure of any material closes.
- **Startup.**
  - The seed field (5 T) stores about 1.1 GJ, which L2 (10.5 MWe) charges in about 2 minutes.
  - Taking the lattice to 1,000 K needs about 0.18 TJ of preheat (510 t at 500 J/kg K), about 5 h of L2.
  - If the amplified field energy (1 TJ) has to be supplied as well, a full start takes about a day.
  - A planned ignition can afford this; an emergency restart cannot (requirement FDA-RQ-03: a dedicated startup source, or a hot
    standby that keeps the lattice above its 550 K release temperature).
- **Shutdown.**
  - At canon field and β 0.5 the core density is about 5.6e22 m⁻³ and the fuel burns down in **0.10 s**, so fusion follows the feed.
  - The lattice holds its field as it cools (release 550 K, below activation 650 K), so a plasma stop does not collapse the field.
  - Quench (above 1,400 K) is the failure, for example on loss of lattice cooling. It is a field and structural event, not a nuclear one
    (canon shutdown law).
- **Saturation and stabilisation.** Above 1,100 K the field does not grow, and a hot excursion moves the lattice toward quench. The
  operating point of 1,000 K sits 100 K below saturation: a control band, not a margin to spend.

**Fiji does:** it raises the field per unit of coil (canon law), and so it shrinks the plasma and the field energy at a given power.
It holds the field through cool-down, and it trims flux between the channels through optical gating.

**Fiji does not:** it creates no energy, thrust or reaction mass. It does not deflect photons or neutrons, reduce bremsstrahlung or
D-D neutrons, act as a heat sink or carry structural load (150 T is 9 GPa of magnetic pressure, carried by structure). It does not
work above quench or without its seed.

**Research conflicts kept open (not resolved here):**

- Vertex 1.6 / 1.6A: bulk magnetization is bounded near 3.5 T (the atomic moment bound). The canon 150 T reads as a field multiplier,
  which is a second extraordinary property (REC-1..5, owner decision open).
- Every lattice in sight of the burn fails its face flux. Only a lattice in the shield shadow survives.

This study keeps the canon law as written (Track F) and does not give Fiji any new property.

## 3. Scientific limitations and fictional technology requirements

| Limit | Kind | Value | Consequence |
| --- | --- | --- | --- |
| P_jet = F ve / 2 | established physics | 209 TW at 21.8 MN and 19,201 km/s | power and heat scale with acceleration and mass at fixed ve |
| exhaust velocity ceiling | established physics | √(2 η ε × reacted share): 21,300 km/s at burnup 0.8, 23,800 km/s with an all-fuel exhaust (η 0.8) | canon ve is 81 % of the all-fuel limit; 65 % of the exhaust mass must be reacted fuel |
| mission energy | established physics | 2.4e21 J fusion, 4,040 t He-3 reacted, at every acceleration | He-3 supply is a fuel-economy question (unchanged) |
| radiated share | established physics | ≥ 20.5 % at 100 keV 1:1; 13.5 % hot-ion; 34.6 % at 2.5:1 | fields do not touch it |
| interception floor | established physics (geometry) | absorbed = radiated × solid angle × deposited share; canon 4e-5 needs Ω × d ≤ 1.9e-4 | Vertex compact 0.13 (3,300× canon), FDP-1 stand-off 0.004 (100×), open cage 4e-4 (10×) |
| virial floor | established physics | M ≥ W_B / (σ/ρ): about 1.0 kt at 150 T and 1 MJ/kg | the 250 t drive allowance needs about 3 MJ/kg and a confined field |
| radiator | established physics | σT⁴: 0.97 MW/m² planform at 1,800 K (WSI); ×3.16 at 2,400 K | heat mass falls as T⁴ |
| D-3He ignition with gain, burnup 0.8, recovery 0.95 | today's technology | not demonstrated | canon WORKING / hypothetical, kept |
| drive specific power | today's technology | about 1 kW/kg projected (DFD class, LITERATURE recalled) against 0.84 GW/kg in canon | 10⁶ gap: the largest declared advance of the ship (FORTRESS already names it) |
| radiators at 1,800 K for years | today's technology | not demonstrated (FT-01, FT-02, FT-06) | Track F |

**Closure limits (largest departure acceleration that closes at any mass, full return 0.016 c, constant thrust):**

| Candidate | Track | Existing layout | Fortress keel | Keel + MAT2 |
| --- | --- | --- | --- | --- |
| F0 Vertex reference (canon allowance 250 t, 4e-5) | F | 0.712 g | 0.742 g | 0.747 g |
| R0 Vertex as drawn (6,403 t, 854× heat) | R | 0.001 g | 0.001 g | 0.001 g |
| R1 Steady D-3He DFD, today's projections | R | < 0.0001 g | | |
| F1 Fiji Lattice Core, canon law only, open cage | F | 0.082 g | 0.083 g | 0.083 g |
| F2 F1 + radiation management (FT-12, FT-13) | F | 0.262 g | 0.266 g | 0.267 g |
| F2x F2 with absorbed fraction 1e-5 | F | 0.318 g | 0.324 g | 0.326 g |
| **F3 F2 + field structure 3 MJ/kg and HOT 2,400 K (FT-14, FT-15)** | F | **1.28 g** | **1.39 g** | **1.40 g** |
| F4 four Fiji cores, one per nozzle | F | 0.200 g | 0.202 g | 0.203 g |
| F5 pulsed magneto-inertial, Fiji nozzle | F | 0.003 g | 0.003 g | 0.003 g |

**What 1 g and 1.5 g need (requirement map, generic drive, Fortress keel):** the minimum drive specific jet power for a ship no
heavier than 1.25× or 2× WSI-1.1.

| a0 | absorbed fraction | HOT | ≤ 1.25× (20.4 kt) | ≤ 2× (32.7 kt) |
| --- | --- | --- | --- | --- |
| 0.25 g | 4e-5 | 1,800 K | 0.69 GW/kg | 0.23 GW/kg |
| 0.5 g | 4e-5 | 2,400 K | 0.77 GW/kg | 0.38 GW/kg |
| 1.0 g | 4e-5 | 1,800 K | none | none |
| 1.0 g | 4e-5 | 2,400 K | 3.7 GW/kg | 1.06 GW/kg |
| 1.0 g | 1e-5 | 2,400 K | 1.21 GW/kg | 0.67 GW/kg |
| 1.5 g | 4e-5 | 2,400 K | none | 2.7 GW/kg |
| 1.5 g | 1e-5 | 2,400 K | 2.1 GW/kg | 1.08 GW/kg |
| 1.5 g | 2.5e-6 | 2,400 K | 1.6 GW/kg | 0.94 GW/kg |

Canon today is 0.84 GW/kg at 4e-5 and 1,800 K. A sustained 1.5 g full-return ship needs roughly **twice the canon specific power, a
four-times cleaner drive and 2,400 K radiators, all at once**.

## 4. Current WSI-1.1 propulsion operating point

| Quantity | Value |
| --- | --- |
| Thrust | 21.77 MN (power cap), 5.44 MN per nozzle (canon 4 × 25 %) |
| Exhaust velocity | 19,201 km/s (0.064 c), Isp 1.96 million s |
| Mass flow | 1.134 kg/s, of which 0.74 kg/s reacted D-3He (0.44 kg/s He-3) |
| Jet / fusion power | 209.0 TW / 261.3 TW (η 0.8) |
| Absorbed heat | 10.45 GW (4e-5) into H6a / HOT, against 15.35 GW HOT capacity including the conditional S0 credit 1.61 GW |
| HOT reserve | 1.83 GW with S0, **0.22 GW without it** (brief: S0 not credited as established) |
| Acceleration | 0.136 g at departure, 0.174 at the end of burn 1, 0.369 g at the end of burn 4 |
| Burns | 36.9 / 28.7 / 22.4 / 17.4 d; the first covers 49 AU |
| Specific jet power (allowance) | 0.84 GW/kg (209 TW on the 250 t row) |
| Structure | thrust-bounded at 21.8 MN; ultimate 0.19 g and stability 0.27 g at departure mass |
| Relativistic correction to the jet power | 0.2 % (neglected) |

## 5. Acceleration-capability comparison

Profiles: the drive is sized at departure thrust. The thrust stays constant until the acceleration reaches the 1.5 G cruise cap of the
FORTRESS doctrine, then the drive throttles to hold it. "Average" is the burn's delta-v over its time.

**F3 (preferred, Fortress keel, current materials):**

| a0 | Departure | Thrust | Fusion | Burns (days) | Acceleration start → end per burn | Max |
| --- | --- | --- | --- | --- | --- | --- |
| 0.136 g | 16,616 t | 22.1 MN | 265 TW | 36.9 / 28.7 / 22.4 / 17.4 | 0.14 → 0.37 | 0.37 g |
| 0.25 g | 18,445 t | 45.2 MN | 543 TW | 20.0 / 15.6 / 12.2 / 9.5 | 0.25 → 0.68 | 0.68 g |
| 0.5 g | 23,674 t | 116 MN | 1,393 TW | 10.0 / 7.8 / 6.1 / 4.7 | 0.50 → 1.36 | 1.36 g |
| 1.0 g | 49,205 t | 483 MN | 5,791 TW | 5.0 / 4.0 / 3.8 / 3.8 | 1.00 → 1.50 (cap) | 1.50 g |
| 1.5 g | does not close | | | | | |

**Operating classes (FORTRESS doctrine, kept):**

- **Sustained:** the cruise burns above, up to 1.5 G.
- **Temporary high thrust (surge, FD-S1):** the same jet power into more reaction mass. On WSI-1.1 today:

  | Surge | Exhaust velocity | Propellant | Delta-v | Thrust |
  | --- | --- | --- | --- | --- |
  | 0.5 g for 1 h | 5,210 km/s | 55 t (0.34 %) | 17.7 km/s | 80 MN |
  | 1.0 g for 10 min | 2,610 km/s | 37 t | 5.9 km/s | 160 MN |
  | 1.5 g for 10 min | 1,740 km/s | 83 t | 8.8 km/s | 241 MN |
  | 3 g for 10 min | 870 km/s | 329 t | 17.7 km/s | |
  | 10 g for 60 s | 260 km/s | 365 t | 5.9 km/s | |

- **Emergency manoeuvre:** 10 G for 60 s, once per cooling cycle (doctrine).
- **Structural survival:** a separate envelope. Today 0.19 g ultimate along the thrust at departure. A 1 g surge needs 7.4× the WSI
  design thrust, and 10 G needs 74×. A Fortress keel carries 10 G for about a tenth of the dry mass (fortress-architecture). That is a
  structure decision, not a drive one.

## 6. Propulsion architecture alternatives (common framework)

Same definitions for every row: thrust F, exhaust velocity ve, jet power F ve / 2, fusion power jet / η, absorbed heat f_abs × fusion,
the drive mass model, the HOT radiator mass per watt from the WSI ledger (46.7 t/GW at 1,800 K), the WSI fixed mass, tankage per
loaded tonne (0.138) and residual (2.0 %).

| | F0 Vertex ref | R0 Vertex drawn | R1 DFD today | F1 Fiji, canon only | F2 Fiji + radiation | F3 Fiji stretch | F4 four Fiji cores | F5 pulsed Fiji |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ve | 19,201 km/s | 19,201 | 19,201 | 19,201 | 19,201 | 19,201 | 19,201 | 19,201 |
| Absorbed fraction | 4e-5 | 3.4e-2 | 0.25 | 4.1e-4 | 4e-5 | 4e-5 | 6e-5 | 1.7e-2 |
| Drive at 261 TW | 250 t | 6,403 t | 2.1e8 t | about 2.1 kt | 2.1 kt | 0.8 kt | 2.6 kt | 10 kt |
| Field | canon | 25-30 T coils | 5 T | 150 T canon | 150 T | 150 T | 150 T | stand-off loops |
| Magnet stored energy | OPEN | 286 GJ (IMPORTED) | | 1.0 TJ | 1.0 TJ | 0.5 TJ | 1.0 TJ | |
| Structural interface | thrust ring | 4 mounts | | 1 thrust ring | 1 thrust ring | 1 thrust ring | 4 collars | stand-off truss |
| Maintenance | ORU cluster | per engine | | lattice sector exchange | same + curtain injectors | same | per core | driver lines |
| Startup | OPEN | pulse bank | | seed + lattice preheat, about a day | same | same | staggered | driver charge |
| Shutdown | OPEN | | | 0.1 s burn-down, field held | same | same | per core | per pulse |
| Lifetime | OPEN | REBCO neutron fluence reached in 2-23 s (1.6) | | lattice cycling (1.6 PROTOTYPE) | same | same | | final optics |
| Closure limit | 0.71 g | 0.001 g | 0 | 0.08 g | 0.26 g | 1.28-1.39 g | 0.20 g | 0.003 g |
| Track | F | R | R | F | F | F | F | F (R base) |

Notes:

- F4 breaks the LOCKED one-core topology and puts more hardware in sight of each burn.
- F5 is limited by its X-ray share. Neither beats F2/F3.
- Exhaust velocity is not a free lever: at 0.25 g the best ve in the sweep is at the 21,000 km/s edge (82.7 kt for F2, against 121 kt at
  19,201). Below about 18,000 km/s no F2 case closes. Raising ve toward the fuel limit helps a little and then stops at about 21,300 km/s
  (burnup 0.8). ve is not raised in the preferred direction (no basis for a higher reacted share).

## 7. Coupled spacecraft mass and performance comparison

Fortress keel, current materials. "HOT area" is the multiple of today's HOT radiator planform; at 2,400 K (F3) the same area rejects
3.16 times more. "CG shift" is the first-order change of the bodies' centre of mass from the added drive and HOT mass (PROTOTYPE
centroids: drive X −170 m, HOT X −47 m).

| Case | Departure | Dry | Drive | HOT | Structure | Fusion | Absorbed | HOT area | CG shift | P21b allowed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F0 0.136 g (WSI-1.1) | 16,356 t | 5,815 t | 250 t | 716 t | 1,665 t | 261 TW | 10.5 GW | 1.00 | 0 | 784 ppm |
| F0 0.25 g | 19,778 | 7,031 | 557 | 1,314 | 1,671 | 582 | 23.3 | 1.84 | −9.8 m | 352 |
| F0 0.5 g | 36,467 | 12,964 | 2,053 | 4,233 | 1,701 | 2,146 | 85.8 | 5.91 | −31 m | 95 |
| F2 0.136 g | 29,877 | 10,621 | 3,444 | 1,119 | 1,669 | 477 | 19.1 | 1.56 | −34 m | 429 |
| F2 0.25 g | 121,114 | 43,056 | 21,927 | 6,878 | 1,729 | 3,563 | 142.5 | 9.6 | −62 m | 57 |
| **F3 0.136 g** | **16,616** | 5,907 | 806 | 229 | 1,665 | 265 | 10.6 | 0.32 | −4.8 m | 772 |
| **F3 0.25 g** | **18,445** | 6,557 | 1,124 | 393 | 1,670 | 543 | 21.7 | 0.55 | −11 m | 377 |
| **F3 0.5 g** | **23,674** | 8,416 | 1,998 | 895 | 1,687 | 1,393 | 55.7 | 1.25 | −23 m | 147 |
| F3 1.0 g | 49,205 | 17,493 | 6,116 | 3,491 | 1,773 | 5,791 | 231.6 | 4.87 | −45 m | 35 |

**Propellant and tankage.** The usable propellant is end mass × 1.716 at ve 19,201 km/s: 10.3 kt today, 11.7 kt at F3 0.25 g, 15.0 kt
at F3 0.5 g. Tankage follows at 0.138 per loaded tonne. Cryogenic cooling scales with the tank envelope (T1-B / FT-11): at F3 0.25 g it is
about +13 % on the 1,186 kW cryo input. That uses the LOW one-loop margin (+90 kW), so a LOW growth or T1-A (WARM boundary aft) comes
with it.

**Attitude.** Misalignment and differential-thrust torques scale with thrust (×2.1 at 0.25 g, ×5.3 at 0.5 g). The 5 % differential
channel scales with them; the CMGs do not. Trim authority must sit in the nozzles (Fiji trim sectors and optical gating), as canon
already places it. Inertia grows roughly with mass, and the aft CG shift lengthens the moment arm of the forward masses.

**Mission duration:** section 11.

## 8. Thermal and radiation assessment

- **H6a / HOT.**
  - Today 10.45 GW of drive heat plus 4.9 GW of other HOT loads fill 15.35 GW. Of that, 1.61 GW is the S0 aft sheet, conditional on
    P21b.
  - Without S0 the reserve is 0.22 GW. The current drive point is therefore not robust to losing the S0 credit; that is recorded, not
    fixed.
  - Every acceleration increase at the canon 4e-5 is new HOT area or a hotter HOT. At 0.25 g the F0 drive needs 1.84× today's HOT
    area at 1,800 K, and F3 needs 0.55× at 2,400 K.
- **S0 and P21b.**
  - The S0 sheets take 2.0 MW per ppm of jet power radiated by the plume. The 784 ppm limit protects the 1.54 GW S0 credit.
  - At higher power the absolute limit on the sheets is fixed, so the allowed share falls as 1/P_jet: 377 ppm at 0.25 g, 147 ppm at
    0.5 g and 35 ppm at 1 g (F3).
  - Note: the WSI release record bases P21b on **jet** power (209.3 TW). The WSI thread's note to FDA says fusion power; the release
    record governs. On a fusion-power basis, 784 ppm of jet power is 627 ppm.
  - The drive's plume photon share stays OPEN (Track R: Vertex 1.5 needs < 0.59 % of yield in photons overall).
- **P13 bulkhead.** The three-layer bulkhead's layer temperatures are set by the HOT temperature, not by drive power. A 2,400 K HOT
  section (FT-15) makes layers 2-3 hotter, so a refractory P13 becomes mandatory, not optional. Open under Track R
  (graded-thermal-blade).
- **Neutron and X-ray heating.**
  - At 100 keV and 1:1, D-D neutrons are 1.0 % of fusion power and bremsstrahlung 18.5 %. Both go in straight lines, whatever the
    field.
  - Absorbed heat is radiated share × solid angle × deposited share. The neutron share falls with He-3 enrichment (0.4 % at 2.5:1) but
    the bremsstrahlung rises (33 %).
  - Shield mass grows only with the logarithm of power (attenuation), but its heat grows with power.
- **Direct energy conversion (FT-04, L1).** It converts charged power to electricity. It does not reduce the neutral radiation, and it
  is not in the thrust path.
- **Shutdown transient.** Fusion stops within about 0.1 s of feed stop. The lattice and the nozzle hot structure then return stored heat
  to HOT over minutes, while the H6a pumps keep flowing on the dedicated shutdown store (WSI-D7, 7.4 MW for 30 s). The lattice must stay
  under quench (1,400 K) through the coolant transient. A loss-of-coolant case is the quench driver.
- **FT-11 cryogenic insulation.** It scales with the propellant envelope (above). A hotter HOT does not see the farm (the shield
  shadow).
- **Not credited:** S0 (conditional), any radiator not yet shown, any magnetic effect on neutral radiation.

## 9. Structural and MAT2 sensitivity

- **Structure.** The WSI-1.1 primary structure is sized by layout, stiffness, stability and damage tolerance more than by thrust:
  1,665 t of FE members for 21.8 MN. The added structure for higher thrust is small next to the drive and HOT:
  - 0.235 t per MN above the design load on a Fortress keel;
  - 1.72 t per MN added to the present layout (IMPORTED from fortress-architecture).
  At F3 0.5 g the keel adds 22 t. The structure does not set the ceiling; the drive and the heat do. Higher thrust does need a PSA
  re-closure of the thrust ring, the nozzle pickups and the stability modes (the lambda target 1.95 × operating thrust).
- **Nozzle pickups.**
  - Canon one-core: one thrust ring with four nozzle pickups at 25 % each, giving 11.3 MN per pickup at 0.25 g and 29 MN at 0.5 g
    (against 5.4 today).
  - FD-S1 surges load the same pickups: 40 MN each at 1 g.
- **MAT2 (sensitivity only, not adopted).** −304.8 t of structure (PSA b17226d).
  - Re-converged through the whole ship at fixed acceleration it gives **−1,377 t departure** at 0.136 g (F0) and −1,411 t at 0.25 g
    (F3). The multiplier is about 4.5. The rocket equation alone gives 2.72; tankage and the residual give 3.76 at fixed thrust; a
    drive and HOT sized to the lighter ship add the rest.
  - The PSA "about −820 t at first order" (×2.69) and the WSI it0 point (−1,173 t at fixed thrust on one snapshot) are both
    consistent with this.
  - The closure limits barely move (+0.005 g): MAT2 is a mass saving, not a capability lever.
  - Still open before adoption: the 46-event damage sweep, the R9 slide travel, B-basis compression (below about 350 MPa the rails lose
    20 % of their margin), the organic-matrix dose budget near a higher-power drive, and about 500 t of imported HM fibre.

## 10. Human acceleration and operational requirements

Crew limits (IMPORTED, FORTRESS FX-H2; natural body):

| Position | Sustained limit |
| --- | --- |
| Upright, working 8 h a day | 1.47 G |
| Couch | 1.8 G for a week, 2.4 G for a day, 4.1 G for an hour, 9.6 G for a minute |

With the full Burn Stack on couches: 5.2 G for a week, 18 G for a minute.

| Case | Max sustained | Longest burn | Natural, upright work | Natural, couch (week) | Burn Stack |
| --- | --- | --- | --- | --- | --- |
| WSI-1.1 / F3 0.136 g | 0.37 g | 36.9 d | yes | yes | yes |
| F3 0.25 g | 0.68 g | 20.0 d | yes | yes | yes |
| F3 0.5 g | 1.36 g | 10.0 d | yes (thin) | yes | yes |
| F3 1.0 g | 1.50 g (cap) | 5.0 d | **no** (above 1.47) | yes | yes |

- **Direction.** Thrust is +X only. The rings are stopped and locked above 0.1 g (canon). Crew limits hold on couches facing the
  thrust.
- **Structure vs human.** The structure's 0.19 g ultimate at departure is a ship limit. The human limit is far above it. Neither sets
  the other.
- **Proposed operational profiles for the flight experience:**
  - **CRUISE-A** (0.136-0.37 g, weeks): upright work, rings locked, a normal day.
  - **CRUISE-B** (0.25-0.68 g): upright work, shorter burns.
  - **CRUISE-C** (0.5-1.36 g, days): work by day on couches near 1.3 G.
  - **SURGE** (1-3 g, minutes to an hour, FD-S1): couches.
  - **EMERGENCY** (up to 10 g for 60 s, once per cooling cycle): Burn Stack crew on couches only.
  - **R8 TRIP**: the 2.3 s ramp-down after a structure alarm. A visible, felt event; no instant cut-off.

## 11. Mission comparison and the preferred direction

Straight-line distances, rest to rest, four burns (out and back), the same mass and energy definitions for every case, cruise ≤ 0.016 c.
Planetary orbital speeds (tens of km/s) are neglected against thousands. "v" is the speed the mission actually uses: maximum
capability is 0.016 c in every case, but short trips never reach it.

| Destination | WSI-1.1 (0.136 g): v / one way / round trip | F3 0.25 g | F3 0.5 g | F3 1.0 g |
| --- | --- | --- | --- | --- |
| Mars, 1.5 AU | 0.0019 c / 9.4 d / 18.5 d | 6.9 / 13.5 d | 4.8 / 9.4 d | 3.4 / 6.5 d |
| Jupiter, 5.2 AU | 0.0035 c / 17.3 / 33.7 | 12.6 / 24.3 | 8.8 / 16.7 | 6.1 / 11.5 |
| Saturn, 9.5 AU | 0.0048 c / 23.2 / 44.7 | 16.9 / 32.1 | 11.7 / 21.7 | 8.1 / 15.3 |
| Neptune, 30 AU | 0.0088 c / 40.2 / 74.9 | 29.0 / 52.5 | 20.1 / 36.6 | 15.5 / 30.1 |
| Kuiper belt, 50 AU | 0.0117 c / 51.0 / 92.9 | 36.6 / 65.9 | 27.3 / 51.0 | 22.7 / 44.5 |
| Heliopause, 120 AU | 0.016 c / 77.5 / 141.6 | 61.9 / 116.5 | 52.6 / 101.5 | 48.0 / 95.1 |
| Solar gravitational lens, 550 AU | 0.016 c / 233 / 452 | 217 / 427 | 208 / 412 | 203 / 406 |
| Deep space, 2,000 AU | 0.016 c / 756 / 1,499 | 741 / 1,474 | 731 / 1,459 | 727 / 1,452 |

- Missions that do not reach 0.016 c use part of the propellant: Mars 18 % and Neptune 71 % at 0.136 g. The rest is reserve.
- Full return is always held: the propellant is sized for four 0.016 c burns.

**Recommendation (for owner review):**

1. **Architecture.** The Fiji Lattice Core in the canon topology (one core → magnetic manifold → four nozzles, optical gating). It is not
   an enlarged Vertex cluster.
   - The Vertex cluster stays the WSI-1.1 production reference and the Track R record.
   - Four independent engines (F4) and pulsed drives (F5) are rejected for Track F on interception.
2. **Declared advances** (section 12), all needed together for the canon operating point itself, before any acceleration increase:
   - FT-12 shadowed open lattice;
   - FT-13 propellant curtain;
   - FT-14 high-specific-strength field cage;
   - FT-15 2,400 K HOT section (stretch, needed above about 0.3 g).
3. **Design point to develop next: 0.25 g sustained departure** (0.68 g at the end of the mission).
   - About +13 % departure mass (18.4 kt), twice the thrust (45 MN) and a HOT section at 2,400 K with about half of today's area.
   - It roughly halves the burn days and shortens inner and outer Solar System trips by about 30 %.
   - The crew works upright throughout.
4. **0.5 g as the stretch design point** (+45 % departure mass, 116 MN, 1.36 g at the end).
5. **1.0 g and 1.5 g as surge capability (FD-S1), not sustained.**
   - Sustained 1.0 g costs three times the ship and 232 GW of heat, and 1.5 g does not close on any candidate studied.
   - As a surge they cost tens of tonnes of propellant and a structure built for them (Fortress keel).
6. **Keep 0.016 c** as the maximum reference velocity.

## 12. Proposed technology-register additions (PROPOSED, not applied)

Full entries in `register_proposals.toml`, in the format of `data/technology_register.toml`.

| Id | Name | Why |
| --- | --- | --- |
| FT-12 | Shadowed open Fiji lattice | Puts the field structure where the burn cannot see it: solid angle × deposited share ≤ 1.9e-4 (canon 4e-5). Today's best drawn geometry: 4e-3 (FDP-1) to 0.13 (Vertex compact). |
| FT-13 | Propellant photon curtain | Hydrogen flow between the burn and the remaining sight lines absorbs soft X-rays and carries the energy out as exhaust enthalpy. It is also what makes η 0.8 reachable above the 79.5 % charged ceiling. It cannot stop neutrons or hard X-rays. |
| FT-14 | High-specific-strength field cage | Tension structure at 3 MJ/kg working (CNT-class, beyond FT-10's stiffness-only scope) and the field confined to the core (extent 1). This brings the 150 T cage near the 250 t canon allowance. |
| FT-15 | 2,400 K refractory HOT section | The radiator mass per watt falls ×3.16. Needs a refractory P13 bulkhead and FT-01/02/06 at higher temperature. |
| FDA-RQ-03 | Fiji startup source / hot standby (requirement, not a technology) | 0.2-1 TJ before ignition; L2 needs about a day. |

FD-S1 (surge injector) already exists in `references/fiction_deltas.toml` (M2) and is reused. No property is added to the Fiji material.

## 13. Roadmap for engineering and 3D modelling

| Phase | Content | Gate |
| --- | --- | --- |
| II-A | Owner decisions: the design point (0.25 g recommended), the advances FT-12 to FT-15, the Fiji magnitude conflict (REC-1..5) | owner |
| II-B | Fiji Lattice Core parametric sizing at the chosen point: plasma, cage, manifold, four nozzles; field and virial solver (reuse `vertex_fiji_a` bound-current solver); interception ray screen (reuse the 1.6A screen) | Ω × d ≤ 1.9e-4 shown in geometry |
| II-C | Thermal: HOT 2,400 K section, refractory P13, H6a trunks; P21b re-derived per power; S0 credit decided | HOT ledger closes without S0 |
| II-D | PSA re-closure at the chosen thrust: thrust ring, pickups, stability, R8 history (1.40 s), MAT2 as an option | PSA gates |
| II-E | WSI re-convergence (ship ledger, tanks, cryo, attitude, CG) | < 0.5 % step |
| II-F | Isolated diagnostic geometry: `WORK_fiji-drive-architecture` (core, cage, curtain injectors, nozzles, shadow cones) appended to the WSI-1.1 ship in a review .blend | owner review |
| III | Production propulsion geometry (generators, data) | owner squash |

## 14. Engineering website publication proposal

A new Engineering page "Fiji Drive: what acceleration costs" in the WOS Engineering module (no new navigation), published only after
the owner approves and squashes.

- **Picture first:** the closure-limit chart (candidates × acceleration, Track R and Track F labelled) and the departure mass of the
  ship at 0.136 / 0.25 / 0.5 / 1.0 g.
- **One primary action:** a slider for the departure acceleration that moves the ship mass, the burn days and the heat.
- **Disclosures:** the Fiji law and what it does not do; the interception floor; the requirement map; the mission table; R8 and
  P21b; the sources.
- **Classes:** RESEARCH for R0, R1 and F5; FICTIONAL for F0-F4 with their register ids.
- **Data:** `results/fda.json` through a lab entry `lab/studies/fiji-drive-architecture` and `tools/story.py`. No values in `wos.json`.

Until then the review is the private preview page linked in the thread.

## 15. Commit and validation

- **Commit and SHA:** in the thread message and `NOTES.md`.
- **Validation:**
  - `fda.py` reproduces the WSI-1.1 departure to 0.16 t, thrust, jet and fusion power and the absorbed heat exactly from
    `operating_point`.
  - Surge propellant matches fortress-propulsion (10 G for 60 s: 365 vs 369 t; 3 G for 10 min: 329 vs 332 t, which used rounded
    inputs).
  - Plasma splits match the Fiji v3 range (0.10-0.34).
  - No file in `data/`, `src/`, `tests/`, `tools/`, `web/` or `godot/` changed, so no pipeline check applies (AGENTS: docs and
    work-only changes need nothing). `python3 tools/workflow.py checks` confirms that the change selects no checks.
