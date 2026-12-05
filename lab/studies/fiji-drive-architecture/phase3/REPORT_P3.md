# FDA Phase III: Compact Fiji Drive and FORTRESS Integration

Owner brief 2026-12-05 10:10Z. Design-led Hard Science Fiction. Branch `claude/cloud/fiji-drive-architecture`. Model `phase3/fda3.py` -> `results/fda3.json` (inputs hash `1d36db8a8e5f2dc7`); review file `REVIEW_FDA3_COMPACT_DRIVE.blend` (builder `make_review3.py`); register proposals `register_proposals_p3.toml` (PROPOSED, not applied). Nothing here changes production geometry, canon or Drive.

Every value carries its class: CANON (owner workbooks), APPROVED Track F working assumption (FT-12..15, FD-S1), PROPOSED (this phase), PROTOTYPE (unsourced geometry and masses), THEORY (physics relations). A Track F number is a fictional capability, not a demonstrated result.

## Summary

- **The WSI-1.1 ship stays the reference.** The three concepts change only the propulsion district aft of the thrust ring (x -168.5 m). Farm, blades, rings, Brow, body and circulation are the approved ship, shown unchanged in every concept scene.
- **Hybrid topology kept:** one Fiji core, a shadow collar, one manifold, four lattice-lined channels, four Vertex-derived assemblies with their magnetic nozzles. The assemblies reuse the production `WF_VERTEX_ENGINE` geometry; their own fusion is replaced by the core.
- **Recommended: Concept A, Crown Core.** It keeps the four big assemblies at the Vertex pitch, so the WSI-1.1 stern image stays. Its drive district is 2,000 t and its stern is 31 m longer than the 390 m envelope. B is shorter (+12 m, 1,643 t), but it puts more hardware in the burn's sight. C shows the most and is easiest to service (+41 m, 2,330 t).
- **Under the approved Track F assumptions** the 0.5 g ship comes to 19,684 t (9,143 t dry, 96.5 MN, 1,158 TW fusion, HOT at 2,546 K). The farm is fixed, so four 0.016 c burns no longer fit: outbound 0.016 c and return 0.0078 c.
- **The fiction that keeps the mission and the shape** is a set of named advances, not growth:
  - FT-P3-06: exhaust velocity raised to the D-He3 ceiling.
  - FT-P3-02: a drive district 2.7 times lighter than Concept A at 0.5 g (1.5 times at 0.25 g).
  - FT-P3-04: a high-beta core.
  - FT-P3-01: a splayed distribution.
  - FT-P3-03: the shadow-crown radiation assembly.
  - FD-S1 for 1.5 to 10 g.
  At the canon exhaust velocity no dry mass can be added at all.
- **10 g for 60 s is designed in.** It costs 131 t of reaction mass at departure through FD-S1 at constant jet power, on a FORTRESS braced core. The crew needs the full Burn Stack on couches (18 g for 60 s); this is a fictional capability, not a medical fact.
- **Radiation stays the largest open gap.** A geometric shield and collar that protect the ship intercept 30% of the burn's radiation (46 TW). The canon heat budget is 46 GW, a gap of 1,000 times after the rim radiators. Fields do not deflect photons or neutrons, and a gas sleeve cannot help (it would need about 2e5 T). The gap is recorded as the FT-12/13 requirement, not hidden.

## 1. Compact spacecraft architecture specification

| Item | WSI-1.1 (approved) | Compact 0.5 g (Concept A, Track F as approved) | Class |
| --- | --- | --- | --- |
| Departure / dry / end | 16,356 / 5,815 / 6,022 t | 19,684 / 9,143 / 9,350 t | THEORY + PROTOTYPE |
| Loaded propellant | 10,541 t | unchanged (farm fixed) | CANON envelope |
| Thrust / jet / fusion | 21.8 MN / 209 TW / 261 TW | 96.5 MN / 927 TW / 1,158 TW | THEORY |
| Acceleration (departure to end) | 0.136 to 0.37 g | 0.50 to 1.05 g sustained; 1.5 / 3 / 10 g through FD-S1 | Track F |
| Exhaust velocity | 19.2 Mm/s | 19.2 Mm/s cruise; 0.88 to 5.9 Mm/s in FD-S1 modes | CANON / FD-S1 |
| HOT blades | 3, 172.3 m, 1,800 K | 3, 172.3 m, 2,546 K (FT-15 extended), aft-tip sweep 40 m | APPROVED FT-15 + PROPOSED |
| Overall length | 387.7 m (envelope 390 m) | 420.5 m | PROTOTYPE |
| Stern diameter | 72.9 m | 70.9 m | PROTOTYPE |

Mass ledger of the compact ship (t):

| Item | t |
| --- | ---: |
| wsi dry | 5,815 |
| minus lumped drive | -250 |
| drive district | 1,999 |
| fortress f net | 831 |
| hot upgrade ft15 | 698 |
| surge injection system | 50 |
| propellant wsi | 10,541 |
| **departure** | **19,684** |

## 2. WSI-1.1 spatial and dimensional constraints

- Propulsion district, as available today: x -200.0 to -168.5 m (production frame); length 31.5 m; radius 37 m; envelope 135,589 m3; clear central bay r 12.56 m.
- nothing outside r 37 m (radiator and Brow-shadow keepout K-BROW) without an owner proposal.
- aft of the thrust ring only; forward of it the HOT blades start at the root (x -166.5 prod).
- plume cones 15 deg (K-PLUME) clear of every blade and assembly.
- the four assemblies keep the owner nozzle order N1..N4 = +Y+Z, -Y+Z, +Y-Z, -Y-Z (canon one core -> four nozzles).
- Finding F3-01: The WSI ledger carries the whole drive as a 250 t lumped package; the drawn Vertex cluster has a drawn-volume mass of 4 x 1,242 t that is not in the ledger (finding F3-01).
- Finding F3-02: MRU rails stop at WSI x -92.7: the drive district has no in-flight carriage today (finding F3-02).
- Fixed in every concept: farm x 76.0 to 171.1, rings x 60.4, HOT x -166.5 to 5.8, Brow x 175.0.

## 3. Three hybrid propulsion concepts

|  | A Crown Core | B Integrated Barrel | C Open Lattice Crown |
| --- | --- | --- | --- |
| Idea | One Fiji Lattice Core on the axis just aft of the thrust ring, closed aft by a shadow crown (collar) with four channel ports; the four full-size Vertex assemblies keep their 24 m pitch and move aft into the collar's shadow; each takes its channel at the nose, where the target launcher was, and mixes it with reaction mass in the former burn chamber | A shorter core (Fiji saturation state) forward, four 0.8-scale Vertex-derived assemblies pulled in close aft of it inside one armoured drive barrel; short straight channels from the manifold | The core as an open lantern (lattice vanes, hoop bands and seed rings visible, no sleeve) forward of four full-size assemblies carried aft on canted thrust pylons; distribution arcs as coil trains |
| Drive district | 2,000 t | 1,643 t | 2,330 t |
|   core field system | 660 | 611 | 660 |
|   forward shield | 357 | 312 | 391 |
|   aft collar | 376 | 135 | 542 |
|   distribution | 220 | 142 | 239 |
|   assemblies | 326 | 222 | 326 |
|   pylons | 0 | 0 | 112 |
|   barrel | 0 | 161 | 0 |
|   service | 60 | 60 | 60 |
| Lattice state | 1000 K, 132 T, beta 0.9 | 1100 K, 150 T, beta 0.9 | 1000 K, 132 T, beta 0.9 |
| Stored field core / channels / nozzles | 1.62 / 0.39 / 0.23 TJ | 1.50 / 0.25 / 0.12 TJ | 1.62 / 0.43 / 0.23 TJ |
| Assemblies: pitch, scale, cant | 24.0 m, 1.0, 2.0 deg | 15.5 m, 0.8, 4.0 deg | 26.0 m, 1.0, 3.0 deg |
| Channel length | 25.0 m | 16.1 m | 27.1 m |
| Overall length (envelope 390 m) | 420.5 m (+30.5) | 402.2 m (+12.2) | 430.5 m (+40.5) |
| Stern diameter | 70.9 m | 49.3 m | 74.9 m |
| Burn radiation on hardware | 29.7% (46 TW) | 43.5% (68 TW) | 20.1% (31 TW) |
| Gap to the 4e-5 heat budget | 1,000 x | 1,468 x | 677 x |
| Forward shield (crew core / heat ring) | r 4.2 / 8 m, 357 t | r 3.3 / 8 m, 312 t | r 4.7 / 8 m, 391 t |
| HOT blade sweep / area given up | 40 m / 11.6% | 30 m / 8.7% | 55 m / 16.0% |

### Concept A: Crown Core

**Function and arrangement.** One Fiji Lattice Core on the axis just aft of the thrust ring, closed aft by a shadow crown (collar) with four channel ports; the four full-size Vertex assemblies keep their 24 m pitch and move aft into the collar's shadow; each takes its channel at the nose, where the target launcher was, and mixes it with reaction mass in the former burn chamber

**Vertex reuse.**

- Direct: L1-L4 magnetic nozzle loops, joints and segments; cage hoops and longerons (nozzle reaction structure); lithium supply/return and armour panels; cryo feeds and coil leads; exchange rail, trunnions, handling posts, status lamps; cluster frame and cross-fire baffle (moved aft with the assemblies).
- Adapted: C1/C2 compression coils -> flux-receiver (throat) coils; LiH shield and shadow -> core-facing shadow collar; thrust structure -> FORTRESS nozzle pickup.
- Reinterpreted: burn chamber -> FD-S1 mixing and exhaust-conditioning chamber; target launcher bore -> channel receiver: the core plasma enters where the targets did; driver optics -> reaction-mass injector head and gating optics.
- Replaced: per-engine fusion (target, fuel, sabot, pulse pods): fusion happens only in the central core.

**Thrust load path.** The thrust runs from the assemblies through the FORTRESS pickups (four struts, drawn) to the braced core at the thrust ring; at 10 g each assembly carries 483 MN.
**Thermal and radiation.** The rim radiators run at 3,000 K, 2,061 m2 rejecting 8.0 GW. The blade aft tips are swept 40 m into the collar's umbra. The crew is shielded by 3.16 m of LiH.
**Maintenance.** Each assembly keeps its own exchange rail and trunnions; the core is reached from the drive service bay at the thrust ring through a removable shield sector; the channels unbolt at the collar ports. Needs a drive-district MRU extension (none today, F3-02).
**Fiction.** FT-P3-01 splayed magnetic channels (~60 deg, wall loss <= 5e-6 of the jet); FT-P3-03 shadow crown with hot-faced rims.
**Appearance.** Stern radius 35.4 m (inside the r 37 m keepout); overall length 420.5 m; the assemblies sit 32.8 m aft of their WSI-1.1 station.
**Advantages.** the four big assemblies keep their pitch, size and look: the WSI-1.1 stern image stays; reuses the most production geometry; the core is visible between ring and crown; the shadow crown is a strong new element.
**Limitations.** the stern grows aft by the core length (local adjustment, within the brief); the shadow crown is large and in sight of the burn; splayed channels turn the plasma flow ~60 deg outward (a fictional distribution requirement).

### Concept B: Integrated Barrel

**Function and arrangement.** A shorter core (Fiji saturation state) forward, four 0.8-scale Vertex-derived assemblies pulled in close aft of it inside one armoured drive barrel; short straight channels from the manifold

**Vertex reuse.**

- Direct: L1-L4 nozzle loops (scaled 0.8); lithium armour panels; cryo and leads.
- Adapted: C1/C2 -> throat coils; cage hoops -> barrel frames.
- Reinterpreted: burn chamber -> mixing chamber; launcher -> injector.
- Replaced: per-engine fusion; individual cage longerons (the barrel carries them); cross-fire baffle (inside the barrel).

**Thrust load path.** The thrust runs from the assemblies through the FORTRESS pickups (four struts, drawn) to the braced core at the thrust ring; at 10 g each assembly carries 483 MN.
**Thermal and radiation.** The rim radiators run at 3,000 K, 1,257 m2 rejecting 4.9 GW. The blade aft tips are swept 30 m into the collar's umbra. The crew is shielded by 3.17 m of LiH.
**Maintenance.** One barrel: access through four service doors between the assemblies; whole-assembly exchange needs the barrel opened. Tightest.
**Fiction.** FT-P3-01 (straight channels, easiest); operation at the Fiji saturation plateau (no amplification margin).
**Appearance.** Stern radius 24.7 m (inside the r 37 m keepout); overall length 402.2 m; the assemblies sit 21.0 m aft of their WSI-1.1 station.
**Advantages.** shortest channels and least stored field in the distribution; the barrel and aft collar keep the assemblies out of the core's sight; smallest district.
**Limitations.** assemblies smaller, close together and partly hidden: the four-engine image weakens; the saturation state removes the Fiji margin (heat-controlled law at its plateau); tightest maintenance access.

### Concept C: Open Lattice Crown

**Function and arrangement.** The core as an open lantern (lattice vanes, hoop bands and seed rings visible, no sleeve) forward of four full-size assemblies carried aft on canted thrust pylons; distribution arcs as coil trains

**Vertex reuse.**

- Direct: complete assemblies at full scale; L1-L4 loops; cage hoops and longerons; lithium, cryo, service hardware.
- Adapted: C1/C2 -> throat coils; trunnions -> pylon heads.
- Reinterpreted: burn chamber -> mixing chamber; launcher -> injector.
- Replaced: per-engine fusion; cluster hub and baffle (open lattice instead).

**Thrust load path.** The thrust runs from the assemblies through the FORTRESS pickups (four struts, drawn) to the braced core at the thrust ring; at 10 g each assembly carries 483 MN.
**Thermal and radiation.** The rim radiators run at 3,000 K, 2,614 m2 rejecting 10.2 GW. The blade aft tips are swept 55 m into the collar's umbra. The crew is shielded by 3.16 m of LiH.
**Maintenance.** Everything open: lattice vanes and hoop bands replaceable from outside by drones and the MRU; pylons give free access to each assembly. Best access.
**Fiction.** FT-P3-01 long arcs; FT-P3-03 (smallest: the standoff does most of the work); open-cage stability without shroud.
**Appearance.** Stern radius 37.4 m (outside the r 37 m keepout); overall length 430.5 m; the assemblies sit 42.8 m aft of their WSI-1.1 station.
**Advantages.** most expressive: the Fiji core is visible as a lantern of lattice vanes and cage hoops; the assemblies sit in the aft collar's shadow: least hardware in sight of the burn; best maintenance access.
**Limitations.** the ship grows aft (assemblies behind the core); pylons carry the full emergency thrust in bending-free struts only if canted along the load; open core needs the largest forward shield ring.

## 4-7. Views (review file and renders)

`REVIEW_FDA3_COMPACT_DRIVE.blend` opens on Concept A and contains these scenes:

- One scene per concept, on the approved ship without its Vertex cluster.
- One section scene per concept, with a 110-degree wedge cut from the core district.
- `FDA3_COMPARE_STERNS`: the three sterns next to the approved Vertex stern, at the same scale.
- `FDA3_COMPARE_SHIPS`: WSI-1.1, A, B, C and the Phase II research configuration (764 m, not selected), side by side at the same scale.
- `WSI_1_1_APPROVED`, unchanged.

Renders are in `phase3/renders/` (also in the project files):

- `fda3_<K>_aft3q`, `_side`, `_rear` and `_stern_side` for each concept
- `fda3_<K>_section` (core cutaways)
- `fda3_compare_sterns`
- `fda3_compare_ships`

Colours: lattice violet, cage hoops and channel coils blue, channels copper, shadow collar dark bronze, collar rim radiators orange, forward shield grey-black (crew grade) with a copper heat ring, FORTRESS pickups structure brown. The pink marks show the HOT blade area that is given up.

## 8. Variable-performance propulsion (FD-S1 at constant jet power)

| Mode | Mass case | a (g) | Thrust (MN) | ve (km/s) | Flow (kg/s) | Duration | Propellant (t) | dv (km/s) | Per assembly (MN) | Throat B (T) | Exhaust loss (TW) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cruise | departure | 0.50 | 97 | 19,201 | 5.0 | burns | - | - | 24 | 2.9 | 0 |
| cruise | end of mission | 1.05 | 97 | 19,201 | 5.0 | burns | - | - | 24 | 2.9 | 0 |
| ordinary 1.5 g | departure | 1.50 | 290 | 5,888 | 49.2 | 6.0 h | 1,062 | 327 | 72 | 5.1 | 74 |
| ordinary 1.5 g | end of mission | 1.50 | 138 | 12,397 | 11.1 | 6.0 h | 240 | 322 | 34 | 3.5 | 74 |
| surge 3 g | departure | 3.00 | 579 | 2,944 | 196.7 | 1.0 h | 708 | 108 | 145 | 7.2 | 74 |
| surge 3 g | end of mission | 3.00 | 275 | 6,198 | 44.4 | 1.0 h | 160 | 107 | 69 | 4.9 | 74 |
| emergency 10 g | departure | 10.00 | 1930 | 883 | 2,185.5 | 60 s | 131 | 6 | 483 | 13.1 | 74 |
| emergency 10 g | end of mission | 10.00 | 917 | 1,860 | 493.1 | 60 s | 30 | 6 | 229 | 9.0 | 74 |

Fusion power (1,158 TW), neutron power and absorbed heat (46 GW) are the same in every mode. The mixing loss (eta_mix 0.92) leaves in the exhaust. The wall may keep only what the injected hydrogen can absorb regeneratively.
Transient storage: an optional 1.5x fusion overdrive for 60 s adds 1.39 TJ of heat. That needs 69 t of lithium latent store (or 772 t of graphite), and recovery takes 281 s on the HOT reserve. 10 g does not need it, and the store is finite.

## 9. FORTRESS integration

- Reconciliation: 831 t (fortress-wsi at 16356 t, added on top of the rails) -> 1000 t at 19684 t -> 831 t net once the rails serve as the core's battens and stays.
- Parts at the compact mass: braced core 884 t, tank compartments 82 t, equipment mounts 30 t, burn stays 3.8 t. The existing rails serve as battens and stays: credit 169 t.
- MAT2 option: net 732 t; WSI-1.2m it0 (WSI thread, f6bc71f): 15,036.5 t vs 16,209.7 t on the same loop; not converged.
- Latest FORTRESS figure (branch 492erk, 45e8b61, informational): 705 t on the WSI-1.1 base, down from 831 t. Two levers: the rails serve as battens, and a jerk-limited smoothstep onset over 20 s (DLF 1.02 instead of 1.12, about 67 t). The model above keeps the 831 t record. The drive can follow that ramp: it reaches full thrust in 1.4 s (R8), and surge thrust follows the FD-S1 injection flow.
- First Ignition (FORTRESS C1.7, 9bacfda, reviewed by FDA): a power runaway held at lattice saturation, (150/132)^4 = 1.67x. Shutdown fails only if the fuel gating and the field dump fail together (common cause in the hot lattice district). HOT 2,808 K, below the 3,000 K ceiling.
- Fortress-S (3 g for days) stays a named requirement: 8 PW, 320 GW absorbed, 4,127 K on the same blades. Beamed power at departure is a possible later Track R topic.
- No second structure. The braced core replaces the WSI-1.1 longerons' role in the thrust path. Nozzle pickups land on the core node at the thrust ring. Tanks are compartmented and burn stays lock the rings.

## 10. Burn Stack and high-acceleration operation

| Regime | Natural upright | Natural couch | Burn Stack upright | Burn Stack couch |
| --- | --- | --- | --- | --- |
| cruise 0.5 g (days) | 1.28 g ok | 1.84 g ok | 2.85 g ok | 5.16 g ok |
| ordinary 1.5 g (days) | 1.28 g NO | 1.84 g ok | 2.85 g ok | 5.16 g ok |
| surge 3 g (1 h) | 2.11 g NO | 4.11 g ok | 8.14 g ok | 8.49 g ok |
| emergency 10 g (60 s) | 3.89 g NO | 9.6 g NO | 10.47 g ok | 18.01 g ok |

- Cruise to 0.5 g: unmodified crew, ordinary work upright (limit 1.28 g for a week).
- Ordinary 1.5 g for days: crew on couches (natural 1.84 g a week lying) or Burn Stack upright (2.85 g); rings stopped and locked, burn stays set.
- Surge 3 g for an hour: natural crew on couches (4.1 g for an hour); upright work needs the Burn Stack (8.1 g).
- Emergency 10 g for 60 s: beyond the natural couch limit (9.6 g for 60 s): the Burn Stack crew on couches (18 g). This is a fictional capability, not a medical fact.
- Onset: the ship ramps 0.5 g/s (20 s to 10 g), the structure carries the DLF (FORTRESS-F); the crew is in couches before the ramp (emergency procedure: 60 s warning at 1.5 g, couch, lock, ramp).

Emergency procedure: ALERT: Burn Watch, rings to lock (spin-down already part of every burn: the rings are stopped in any burn) -> CREW: couches in the refuge and the rings' couch bays, restraint, Burnmod readiness check -> FORTRESS: burn stays tensioned, tank compartments isolated, mounts at 10 g limit -> DRIVE: FD-S1 injectors primed (hydrogen manifold pressurised), nozzle field to emergency current -> RAMP: 0.5 g/s to 10 g, hold <= 60 s, ramp down; recovery before the next event.

## 11. Reverse-sizing assessment

| a (g) | Departure (t) | Thrust (MN) | Fusion (TW) | Spec. jet power (GW/kg) | Field beta 0.5 / 0.9 (TJ) | Cage FT-14B beta 0.9 (t) | Drive (t) | HOT T needed (K) | Four-burn v (c) | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.136 | 19,052 | 25 | 304 | 0.22 | 1.8 / 0.7 | 283 | 1,618 | 1,898 | 0.0125 | heat closes on FT-15 as approved (HOT <= 2,400 K) |
| 0.25 | 19,186 | 47 | 564 | 0.40 | 2.8 / 1.0 | 415 | 1,751 | 2,161 | 0.0124 | heat closes on FT-15 as approved (HOT <= 2,400 K) |
| 0.5 | 19,684 | 97 | 1,158 | 0.83 | 4.8 / 1.6 | 660 | 1,999 | 2,546 | 0.0119 | heat closes with FT-15 extended to 2546 K (below the FD-S2b 2,600 K) |
| 1 | 21,240 | 208 | 2,500 | 1.79 | 8.7 / 2.7 | 1,106 | 2,453 | 3,060 | 0.0107 | not a sustained mode: no blade temperature closes (flown as surge or emergency through FD-S1) |
| 1.5 | 21,615 | 318 | 3,816 | 2.73 | 12.2 / 3.6 | 1,479 | 2,829 | 3,393 | 0.0104 | not a sustained mode: no blade temperature closes (flown as surge or emergency through FD-S1) |
| 3 | 22,630 | 666 | 7,990 | 5.71 | 22.4 / 6.1 | 2,488 | 3,843 | 4,071 | 0.0098 | not a sustained mode: no blade temperature closes (flown as surge or emergency through FD-S1) |
| 10 | 26,970 | 2645 | 31,740 | 22.67 | 72.8 / 16.7 | 6,806 | 8,184 | 5,736 | 0.0077 | not a sustained mode: no blade temperature closes (flown as surge or emergency through FD-S1) |

The owner table (40 to 1,604 MN at 16,356 t) is recalculated at each ship's own mass. Sustained power closes on the blades only up to about 1 g (≤ 3,000 K); everything above that is flown through FD-S1. Sustained 3 g stays the FORTRESS-S extended capability (FD-S2), not established.

Design scan at the canon exhaust velocity (the owner's 0.5 g against lower ordinary points):

| a (g) | Departure (t) | Dry (t) | Thrust (MN) | HOT T (K) | Four-burn v (c) | Return after 0.016 c out (c) |
| --- | --- | --- | --- | --- | --- | --- |
| 0.136 | 19,023 | 8,482 | 25 | 1,897 | 0.0125 | 0.0091 |
| 0.25 | 19,162 | 8,621 | 47 | 2,161 | 0.0124 | 0.0088 |
| 0.35 | 19,269 | 8,728 | 66 | 2,333 | 0.0123 | 0.0086 |
| 0.5 | 19,684 | 9,143 | 97 | 2,546 | 0.0119 | 0.0078 |

Fictional closure: what the drive district must weigh to keep four 0.016 c burns on the WSI-1.1 farm.

| a (g) | ve case | ve (Mm/s) | Dry budget (t) | Departure (t) | HOT T (K) | Drive allowance (t) | Concept A (t) | Factor |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.136 | canon | 19.20 | 5,815 | 16,356 | 2,400 | -1,078 | 1,579 | none fits |
| 0.136 | 0.90 ceiling | 21.39 | 6,911 | 17,452 | 2,400 | 18 | 1,613 | 89.6 x |
| 0.136 | 0.95 ceiling | 22.58 | 7,512 | 18,053 | 2,400 | 619 | 1,632 | 2.6 x |
| 0.136 | ceiling | 23.77 | 8,117 | 18,658 | 2,400 | 1,224 | 1,652 | 1.3 x |
| 0.25 | canon | 19.20 | 5,815 | 16,356 | 2,400 | -1,078 | 1,696 | none fits |
| 0.25 | 0.90 ceiling | 21.39 | 6,911 | 17,452 | 2,400 | 18 | 1,746 | 97.0 x |
| 0.25 | 0.95 ceiling | 22.58 | 7,512 | 18,053 | 2,400 | 619 | 1,773 | 2.9 x |
| 0.25 | ceiling | 23.77 | 8,117 | 18,658 | 2,400 | 1,224 | 1,801 | 1.5 x |
| 0.5 | canon | 19.20 | 5,815 | 16,356 | 2,439 | -1,140 | 1,906 | none fits |
| 0.5 | 0.90 ceiling | 21.39 | 6,911 | 17,452 | 2,539 | -219 | 1,982 | none fits |
| 0.5 | 0.95 ceiling | 22.58 | 7,512 | 18,053 | 2,592 | 281 | 2,025 | 7.2 x |
| 0.5 | ceiling | 23.77 | 8,117 | 18,658 | 2,644 | 780 | 2,068 | 2.7 x |

The four-burn 0.016 c mission at the WSI-1.1 farm does not admit any added dry mass at the canon exhaust velocity. Only an exhaust-velocity uplift toward the D-He3 ceiling (FT-P3-06) opens a dry-mass budget for FORTRESS and a heavier drive; the drive district must then also become lighter than Concept A by the factor shown (FT-P3-02).

## 12. Thermal and radiation gap assessment

- FT-15 (approved to 2,400 K): the 0.5 g ship needs 2,546 K at the canon absorbed fraction. That is an extension below the FD-S2b 2,600 K bound (PROPOSED). Emissivity stays at its physical bound; the blades keep their area apart from the swept tips.
- FT-12 / FT-13 (approved) set the 4e-5 absorbed fraction. A shield that protects the ship cannot be smaller than the ship's cone seen from the burn. The drawn concepts put 20% to 44% of the radiated power (8.7 TW of it neutrons) on hardware, against a 46 GW budget.
- That 680 to 1,470 times gap is the remaining FT-12/13 requirement. The model cannot close it with a mechanism it has: a gas sleeve fails at 2e+05 T, and fields do not bend photons or neutrons.
- Kept from Phase II: the 7.1 % deposited fraction of the drawn drive, the 0.004 % target, RP-BLADE (now the blade sweep), RP-DOSE (3.16 m LiH), RP-SYN, RP-BOOT and P21b (jet-power basis).
- Transient heat: see section 8. Storage is finite, its recovery is timed, and it is not used to pretend a continuous 10 g burn.

## 13. Fictional technology proposals (PROPOSED, 15-field records in `register_proposals_p3.toml`)

| ID | Name | Class | Required | Factor |
| --- | --- | --- | --- | --- |
| FT-P3-01 | Splayed magnetic distribution | SPECULATIVE future engineering | <= 5.0e-06 of jet power lost to the walls in all four elbows together (a tenth of the absorbed-heat budget) at 391 GJ stored in the channels; 40 T guide field | no contemporary reference at this power (open) |
| FT-P3-02 | Compact drive specific mass | Advanced extrapolation (Track F) on FT-12..15 and FT-P3-04 | at the D-He3 exhaust ceiling (FT-P3-06): 0.5 g needs the district <= 780 t (x2.7 lighter than Concept A), 0.25 g <= 1,224 t (x1.5); at the canon exhaust velocity no drive fits | 2.7 |
| FT-P3-03 | Shadow crown radiation-management assembly | Advanced extrapolation + the declared FT-12/13 gap | forward shield (crew-grade core, heat-grade ring), aft collar (shadow crown) and swept HOT blade roots; hot-faced rims radiating at 3,000 K take 8 GW; the remaining 1000 x is the unresolved FT-12/13 requirement | 1000 |
| FT-P3-04 | High-beta Fiji core | Advanced extrapolation (fusion technology) | beta 0.90 at 0.5 g (field 4.75 TJ at beta 0.5) | 1.80 x beta, 3.2 x power density |
| FT-P3-05 | Mixing efficiency of the surge injector | SPECULATIVE (sub-requirement of FD-S1) | eta_mix >= 0.92 at 10 g and a wall-deposited share <= 9e-05 of jet power (87 GW regen) | ~10 x the largest regen-cooled engines per assembly |
| FT-P3-06 | Cruise exhaust-velocity uplift | Advanced extrapolation of a canon value, bounded by physics (owner decision) | ve at the ceiling (1.24 x canon) opens a dry budget of 8,117 t (WSI-1.1 5,815 t); at canon ve no dry mass may be added | 1.24 |

## 14. Mass and spatial ledgers

See sections 1 and 3, and these mission cases:

| Case | Dry (t) | Departure (t) | Reserve (t) | Four-burn v (c) | Outbound / return (c) | ve needed / ceiling | Farm growth for four burns |
| --- | --- | --- | --- | --- | --- | --- | --- |
| WSI-1.1 (reference) | 5,815 | 16,356 | 0 | 0.0160 | 0.016 / 0.0160 | 0.81 | +0 t propellant, +0 t tanks |
| compact, no surge reserve | 9,143 | 19,684 | 0 | 0.0119 | 0.016 / 0.0078 | 1.08 | +7,490 t propellant, +1,036 t tanks |
| compact, surge reserve held | 9,143 | 19,684 | 839 | 0.0105 | 0.016 / 0.0051 | 1.23 | +10,479 t propellant, +1,450 t tanks |

Farm growth is not authorized (brief section 25) and is not proposed. It is shown only to make the gap visible.

## 15-17. Review model, renders, review page

- Review model: `/mnt/project-files/fda3/REVIEW_FDA3_COMPACT_DRIVE.blend` (packed; not in Git).
- Renders: `phase3/renders/`.
- Review page: the FDA review artifact (Phase III section added; Phase I and II kept as research, Phase II marked as a research configuration not selected).

## 18. Recommended preferred fictional architecture

**Concept A, Crown Core:**

- One high-beta Fiji core sits behind a two-grade forward shield.
- A shadow crown (collar) has its rims radiating at 3,000 K.
- One manifold feeds four lattice-lined channels.
- The four production Vertex assemblies keep their pitch, are reinterpreted as nozzle, mixing and FD-S1 injection machinery, and are carried by FORTRESS pickups.

Ordinary point: 0.25 g sustained, with 0.5 g as the stretch and 1.5 / 3 / 10 g through FD-S1. The mission is kept by FT-P3-06 and FT-P3-02.

Why A rather than the others:

- It keeps the four substantial assemblies the owner asked for.
- It reuses the most production geometry.
- Its 30 m of extra length could be recovered if the reinterpreted chamber section is shortened. That is an owner choice, because the assemblies would read smaller.
- C's open lantern and pylons are the strongest image and the best radiation and maintenance answer. They could be folded into A as its look if the owner prefers expression over length.

## 19. Remaining owner decisions

1. Concept: A (recommended), B or C, or A with C's open lattice look.
2. Length: accept the stern beyond 390 m (A +31 m), or ask for an in-envelope variant with shortened assemblies.
3. Mission: (a) fiction closes four 0.016 c burns (FT-P3-06 ve at the D-He3 ceiling plus FT-P3-02 lighter drive, recommended); (b) mission-dependent profile, outbound 0.016 c and a slower return; (c) farm growth (not recommended, not authorized).
4. Ordinary sustained point: 0.25 g (recommended) or 0.5 g. 1.5 to 10 g go through FD-S1 either way.
5. Technology register: adopt FT-P3-01..06 as Track F working assumptions, or keep them proposed.
6. Radiation: accept the FT-12/13 gap as a declared requirement, with the shadow-crown assembly as its Wayfarer implementation.
7. Findings: F3-01 (the WSI ledger books 250 t for a drawn stern of about 5 kt) and F3-02 (MRU extension into the drive district).

## 20. Commits and validation

See the final thread message for SHAs and validation results.
