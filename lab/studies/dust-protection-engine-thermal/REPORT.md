# Engine survivability and thermal interfaces of the dust protection: report (#78, DUST-7)

Status: STUDY, lab entry, not canon. Nothing in `data/`, `src/`, the baseline, the register, Drive, the interlocks, the verified
21.77 MN rating or the mission changes. Every number is from `results/det.json` (`study.py`, full run, 240,000 column rays and
120,000 per rim and plume source, seeded), on the pinned #66 candidate (DUST-5 `f14e305bf64a351b`), DPA-2 `1d355552535d58b4`,
`fiji_crown` `3940e6e3b638701d` and FDA-5 `1ae0a9913015c93a`. Fluxes and temperatures are bounded screens on an axisymmetric engine
model, not a qualification. Plume, curtain, fields and exhaust get zero protection credit.

Names in this report: **Bow Shield** (the Brow, bow first), **Stern Shield** (DUST-5 Stern Brow, x -186), **Shield Skirt** (Brow
skirt, x 155), **Engine Armour** (DUST-5 cowl armour, cowl lips and Crown-face facing), **Strike Net**, together the **Dust
Protection System**. The EYE turrets are the ship's telescopes.

## 1. Result in brief

- **The Stern Shield sits in the engines' light.** Its plane at x -186 runs through the axial station of every plasma column
  (x -188.4 to -183.1). Light leaving the column between the lattice vanes and hoop bands, which FDA-5 books as leaving the ship, lands
  on it: 0.73 % of each column's light, plus 19 % of each crown rim's and 22 % of each shield rim's (both 3,000 K). With the FT-13
  curtain working (Track F) it absorbs **1.07 GW** and runs at **1,260-1,590 K**, hottest at the engine ports. That is inside C/C
  limits and the 2,400 K ceiling, and 2.1 % of the ship's 4e-5 machinery deposition allowance, but it is a heat load no ledger
  carries yet.
- **No passive stern survives a curtain loss.** With the curtain lost (Track R, the FDA-5 design point until the 1.4 s trip) the
  Stern Shield takes **1.2 TW**; its segments reach the 2,400 K ceiling in **0.5-2.4 ms** and the inner Engine Armour band in under
  2 ms. A curtain-loss trip, which R3 made "a trip, not blade damage" for the HOT blades, would strip the inner Stern Shield and the
  inner Engine Armour. Moving the plane does not help: 10.5 m aft (x -196.5) it absorbs 1.72 GW, 10 m forward (x -176, inside the
  Crown frame) 1.16 GW. No station between the Crown and the exit plane is out of the column's view. In the Science Baseline the curtain
  does not exist and the engine itself does not close (FDA-5 radiation gap 1,843x); no passive part survives its light.
- **The inner edge of the Engine Armour is too hot.** Column light through the 1.85 m crown bore reaches r 4.35-5.0 m of each cowl
  ring: **2,486 K** in WIDE, above the 2,400 K ceiling, in Track F alone. Moving the inner edge out to **r 5.0 m** (the band joins the
  Crown-face facing, which the crown body hides from the column) brings the hottest band to **2,225 K** and widens the WIDE plume margin
  from **7.4 to 18.6 degrees**. Mass neutral (3.7 t moved).
- **The plume must stay quiet.** The exhaust carries 120-136 TW per engine. The cowl inner band leaves room for the plume to radiate at
  most **2.3e-5** of the jet power (first 40 m, r 5.0-6.0 m band), and the WIDE plume's wings beyond the cowl edge may carry at most
  about **1e-6** of it. DPA-2 only says 90 % lies inside the 30 degree display cone; the rest is OPEN. These are requirements, not results.
- **The bores stay open, and the exhaust does not help.** A grain entering a bore meets the lattice end plug (10.9 m² per engine, after
  crossing the burn) or the hydrogen injector ring (7.1 m²): of the DUST-5 bore residual of about 1 grain per reference leg, **0.61**
  falls on the end plugs and **0.40** on the injector rings. Crossing 40 m of exhaust changes a 100 µm grain's velocity by 6e-6 of
  itself; the heat may vaporise it, but the vapour keeps its momentum (no credit). Dust ingestion is 2e-11 of the propellant flow even at
  1 AU: no impurity concern.
- **The supports and the Strike Net need other materials.** The CFRP frame (epoxy ceiling about 450 K) would sit at about 1,590 K:
  a **C/SiC frame** screens at +1.42 t, edge frames +0.25 t, with sliding joints for 0.16 m of rim growth (port centres move 0.10 m
  against a 0.5 m margin). PVDF Strike Net film melts at about 450 K: the stern tiles need a **refractory sensor class**.
- **Recommended passive set (R1): +2.6 t, 91.4 t installed** (DUST-5 88.8 t): C/SiC frame and edge frames, Engine Armour inner edge to
  r 5.0 m, a two-foil shield between the Engine Armour and each L4 cryostat, refractory Strike Net sensors on the stern. Optional
  injector-ring guard +1.37 t (removes 0.40 of the bore residual). Recorded with the explicit gates in section 8.
- **Telescopes.** One reconciled EYE turret state table (section 7): one turret stays FORWARD and latched through acceleration and
  coast (Brow closure rule B3 over the DPA-3 "stowed in acceleration" default), and the DUST-5 flip and power-loss snapshots get their
  correct labels. No interlock changes.

## 2. What the engines throw at the stern (view screen)

Each engine is read from `fiji_crown.py` and `vertex_engine.py`: shield (r 9.0 m aft face at engine x -13.26), shield and crown rims with
fin tips (3,000 K), seed rings S1/S2, the 24-vane lattice, root longerons, three hoop bands, the lattice end plug and aft ring, the crown
(r 1.85-6.5 m), the injector ring, the dump ring, loops L1-L4 with their armour shoes, the eight cage longerons; the other three engines
are solid envelopes. Engine poses are DPA-2 NARROW and WIDE (only L4 moves, 0.99 m forward). The Stern Shield is the DUST-5 plane
(r 1.0-37.6 m, ports r 11.94 m), the Engine Armour the DUST-5 rings (r 4.35-11.44 m, lips to 12.44 m at x -199.8) and the Crown-face
facing (r 2.15-4.35 m at x -191.3).

First landing of the light (WIDE, x -186; share of each source):

| Source (per engine) | Power, Track F | Stern Shield | Engine Armour | Lattice, bands, plug | Leaves aft | Forward |
| --- | --- | --- | --- | --- | --- | --- |
| Plasma column, photons through the curtain | 23.7 GW (Track R 42.9 TW) | 0.73 % | 1.2 % | 63 % | 7.6 % | 4.8 % |
| Crown rim, 3,000 K | 0.16 GW | 19.3 % | 1.3 % (lips) | | 36.7 % | 22.3 % |
| Shield rim, 3,000 K | 0.29 GW | 22.0 % | under 0.1 % | | 19.5 % | 37.9 % |
| Plume line source (unit) | OPEN | 2.6 % | 8.1 % (+1.2 % lips) | | 49.9 % | 28.4 % |

Power: FDA-5 radiation ledger at its design point (1,271 TW fusion; 171.5 TW photons, 9.5 TW neutrons); per engine a quarter. Track F
transmits e^-7.5 = 5.5e-4 of the photons through the FT-13 curtain (SPECULATIVE premise); neutrons (39 mean free paths) are left out.
At the 0.25 g point every engine number scales by 0.48. The rims radiate 0.46 GW per engine from their drawn envelopes, 1.8 GW for the
ship, below the 0.01 TW capability FDA-5 states: recorded, not resolved.

Stern Shield, WIDE, x -186 (distance from the nearest engine axis; both faces; blade load 943 K included):

| Band (m) | 11.94-12.5 | 12.5-13.5 | 13.5-15 | 15-18 | 18-22 | 22-28 |
| --- | --- | --- | --- | --- | --- | --- |
| Area (m²) | 173 | 313 | 447 | 879 | 634 | 201 |
| Flux, Track F (kW/m²) | 635 | 589 | 493 | 404 | 257 | 193 |
| Temperature, Track F (K) | 1,590 | 1,564 | 1,506 | 1,444 | 1,322 | 1,257 |
| Time to 2,400 K on curtain loss (ms) | 0.47 | 0.56 | 0.77 | 1.0 | 1.9 | 2.4 |

Engine Armour, WIDE (distance from its own engine axis):

| Band (m) | 4.35-5.0 | 5.0-6.0 | 6.0-7.5 | 7.5-9.0 | 9.0-10.5 | 10.5-11.44 | lip |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Temperature, Track F (K) | **2,486** | 2,225 | 1,813 | 1,300 | 754 | 417 | 1,183 |
| Time to 2,400 K on curtain loss | already above | 2.3 ms | 18 ms | 0.13 s | 1.7 s | 48 s | 0.24 s |

NARROW gives the same picture (Stern Shield 1.05 GW, 1,282-1,534 K; Engine Armour inner band 2,546 K).

## 3. Station alternatives for the Stern Shield

| Station | Absorbed, Track F | Hottest band | Curtain loss | Dust and fit |
| --- | --- | --- | --- | --- |
| **x -186 (DUST-5, C37K)** | 1.07 GW | 1,590 K | segments to 2,400 K in 0.5-2.4 ms | as DUST-5: 6.76 m stand-off from the Crown hub |
| x -196.5 (aft, 3.5 m before the envelope end) | 1.72 GW | 1,716 K | 0.2-1.1 ms | longer stand-off; posts 17 m instead of 6.7 m; nearer the plume (5.9 % of a unit plume) |
| x -176 (forward, behind the shield rims) | 1.16 GW | 1,559 K | 0.5-1.7 ms | inside the #57 Crown frame volume (as DUST-4 U); the Crown parts lose their stand-off |

The shadow shields shade only the region close to each engine; light that passes outside the 9 m shield and the 7.9 m crown rim reaches
every plane at r above about 16 m. The DUST-5 station is the least bad of the three: keep it.

## 4. Exhaust, plume and bores

- **Plume radiation (requirement).** A unit plume line source along the first 40 m behind L4 puts 8.1 % of its light on the Engine
  Armour and 2.6 % on the Stern Shield. With the Track F load already present, the r 5.0-6.0 m armour band reaches 2,400 K once the plume
  radiates **2.3e-5** of the jet power (WIDE, 120 TW per engine), the r 6.0-7.5 m band at 7.8e-5. The r 4.35-5.0 m band has no room
  at all. Real exhaust radiation (bremsstrahlung, line emission of injected hydrogen and impurities, recombination) is OPEN.
- **Plume halo (requirement).** Exhaust leaving the L4 plane at r 3.0 m reaches the armour's inner edge beyond **60.1 degrees** in NARROW
  and **37.4 degrees** in WIDE, only 7.4 degrees outside the 30 degree cone that holds 90 % of the jet power (DPA-2 D6, display rule). The
  30.5 m² edge band can take about **1e-6** of the jet power at the ceiling. Measured electric-thruster plumes keep wings far outside
  their 90 % angle (Hall-type 90 % angles 62-72 degrees), and detachment from a magnetic nozzle is unsolved: the wing distribution is a
  named gate, not an assumption. With the inner edge at r 5.0 m the angles become 68.8 and 48.6 degrees.
- **What a grain in a bore meets** (ray survey along +X inside r 2.95 m of each engine axis, WIDE): lattice end plug 10.9 m² (the grain
  first crosses the whole burn column), injector ring 7.1 m², Crown-face facing 5.6 m², crown 3.7 m². The DUST-5 bore residual (1.01 per
  reference leg, NOMINAL) splits about 0.61 end plugs, 0.40 injector rings. A hit on an injector ring is a hydrogen feed breach at the
  throat; a hit on the end plug arrives as vapour and plasma after the burn column.
- **The exhaust as a shield (zero credit).** Exhaust density about 7.8e-10 kg/m³ at 27 Mm/s relative speed. A 100 µm grain crossing
  40 m gains 28 m/s (6e-6 of its speed) and about 0.5 J of heat against 0.013 J to vaporise it. Grains up to about a millimetre may turn
  to vapour, and the vapour carries the same momentum and energy into the bore. Vaporisation is not removal.
- **Ingestion.** 9e-12 kg/s per bore at 1 AU (zodiacal), 1e-12 at the Kuiper-belt peak, 8e-16 interstellar: 2e-11 or less of the
  0.49 kg/s propellant flow. Dust is not an impurity problem for the burn.

## 5. Engine Armour, fuel feed, cryostat and service

- **Inner edge.** Section 2: r 4.35-5.0 m runs at 2,486 K in Track F. Recommended: inner edge to r 5.0 m and the band added to the
  Crown-face facing (19.1 m² per engine, same areal mass, 8.5 m deeper behind the exit plane, shadowed from the column by the crown).
- **Fuel feed.** DUST-5 left 0.03 m between the Crown-face facing and the fuel feed at the crown; the injector ring and its twelve
  feeds pass the facing plane. The facing needs insulated pass-throughs for each injector feed; the optional injector-ring guard
  (r 1.95-2.64 m, 7.1 m² per engine, 1.37 t) needs twelve injector ports and takes the 16 MW per engine of column light the ring takes
  now (about 2,100 K, ESTIMATE). Exhaust contact at the throat is OPEN.
- **L4 cryostat.** The Engine Armour faces the L4 cryostat across 0.16 m (NARROW) or 1.15 m (WIDE). In Track F the armour behind L4 is
  shaded by the coil and sits near 750 K: about 0.13 MW onto each jacket, 0.3 kW to the cold mass (MLI pass 2e-3, ESTIMATE). If plume
  light ever brings that band to the ceiling, the jacket takes **13.8 MW** and the cold mass about 28 kW per engine. Recommended: a
  two-foil refractory radiation shield on the armour's forward face (about 0.9 t for the four engines, ESTIMATE).
- **Service.** A Stern Shield segment cools to 600 K within about 6 s of losing its heat sources, the Engine Armour within about
  15 min. Drones and EVA approach after the engines are off and the HOT blades no longer load the stern. Segments still lift off one at
  a time; the armour still leaves aft with each engine; nothing changes the removal path.

## 6. Stern Shield supports, thermal distortion and the Strike Net

- **Frame material.** DUST-5 screened CFRP tubes. At 1,260-1,590 K that is not tenable (epoxy about 450 K, polyimide about 590 K).
  A C/SiC frame (E 90 GPa, 2,000 kg/m³, ESTIMATE) on the same stiffness rule: 2.14 t to 3.56 t (+1.42 t); edge frames 0.98 t to
  1.23 t (+0.25 t). Whole-ship load paths and structural mass stay with #74.
- **Growth.** From 200 K to 1,590 K the C/SiC frame grows 0.157 m at r 37.6 m; C/C segments grow 0.052 m: slotted or sliding joints at
  every segment and at the hoops. The port centres move 0.103 m outward against the engines (on the Crown, cooler); the port margin is
  0.5 m. The eight posts need flexure feet at the Crown hub. One thermal cycle per burn: few cycles over a mission; joint fatigue OPEN.
- **Radiator.** The Stern Shield re-radiates what it absorbs. Its forward face sees the HOT blades with F 0.167 (DUST-5), so about
  **90 MW** of engine light returns onto the HOT blades: 2.5 % of R3's 3.6 GW curtain-loss target and 45,000 times its 0.002 GW
  curtain-working figure. It belongs in the HOT ledger. The blade view itself (1.45 %) is unchanged.
- **Strike Net.** PVDF film tiles melt near 450 K. On the Stern Shield (1,260-1,590 K) and the Engine Armour they cannot work. Use a
  refractory sensor class: acoustic-emission transducers on the shaded side of the edge frames and impact-plasma grids, logging rate and
  location only. Bow Shield and Shield Skirt tiles are not affected by the engines (their own temperatures are not studied here).

## 7. Telescope (EYE turret) state table, reconciled

Sources compared: DUST-4 REPORT section 6, DUST-5 REPORT section 5 and `states.json`, DPA-3 REPORT section 5, Brow closure rule B3.
Interlocks kept unchanged: the arm moves only with the engines off; latched at 0 or 180 degrees before any burn; lid open only with the
arm latched deployed; fail-stowed and fail-closed on power or command loss; at most two turrets deployed outside budgeted survey
windows; no switching under thrust.

| State | DUST-4 | DUST-5 | Finding | Proposed |
| --- | --- | --- | --- | --- |
| Stowed (docked, EVA) | stowed | all stowed | consistent | all STOWED, lids closed |
| Acceleration | a turret deployed and latched before the burn | all stowed | conflict: DPA-3 lists STOWED for acceleration, B3 needs one deployed | **F1 FORWARD, deployed and latched before the burn (engines off)**, lid closed except budgeted windows |
| Coast | not stated | all stowed | gap: M1 needs a cue that stowed turrets cannot give | F1 stays FORWARD latched, lid closed; Strike Net logs |
| Coast survey | one turret forward, lid open | F1 FORWARD, lid open | consistent | as is |
| Flip | turrets swing | table: broadside; track: F1/F2 OFF_AXIS, engine first | label only: the track shows the end of the flip | F1 leaves FORWARD at the start; F1/F2 OFF_AXIS last, lids closed until the burn |
| Braking, engine out | not stated / as braking | F1/F2 OFF_AXIS, lids open | consistent | as is; never along the velocity under thrust |
| Power loss | spring-stow, blind | F1/F2 shown DEPLOYING at 28 degrees | label: the snapshot is the POWER_LOSS retract | POWER_LOSS to STOWED, lids closed; Strike Net on battery, rate and location only |
| Turret or sensor loss | stows, lid closes | not shown | consistent | failed turret STOWED or FAULT_HELD; another may deploy engines off |

The Strike Net stays impact monitoring, never emergency observation. Still OPEN: the blind 300 s flip until F1/F2 deploy, the blind
interval after power loss (no passive optic remains after the closure), and no look along the velocity while braking.

## 8. Alternatives at system level, recommendation and gates

| Set | Changes | Mass | Heat | Verdict |
| --- | --- | --- | --- | --- |
| R0: DUST-5 as published | none | 88.8 t | Stern Shield 1.07 GW, Engine Armour inner band 2,486 K (over the ceiling), CFRP and PVDF out of range | not consistent |
| **R1: recommended** | C/SiC frame and edge frames; Engine Armour inner edge to r 5.0 m (band to the facing); two-foil shield at each L4; refractory stern sensors | **91.4 t** (+1.42 +0.25 +0.9; band and sensors neutral) | hottest Engine Armour 2,225 K; Stern Shield unchanged; 90 MW onto the HOT blades booked | consistent in Track F; curtain loss still destructive |
| R1 + G: injector-ring guard | facing extended inward over the injector rings | 92.7 t | +16 MW per engine moves from the ring to the guard | removes 0.40 of the 1.01 bore residual; injector ports and throat contact OPEN |
| R2: aft station x -196.5 | Stern Shield 10.5 m aft | about R1 + longer posts | 1.72 GW, 1,716 K | worse; not recommended |
| R3: forward station x -176 | Stern Shield behind the shield rims | about R1 | 1.16 GW | collides with the #57 Crown frame; Crown parts lose their stand-off; not recommended |

Recommendation: R1, keeping the DUST-5 station. Its explicit gates:

| Gate | What must be shown | Today |
| --- | --- | --- |
| E1 curtain loss | the passive stern survives an FT-13 curtain loss, or is accepted as consumable after a trip with spares and a replacement plan | fails: 0.5-2.4 ms to the ceiling against a 1.4 s trip; a trip would need to be 600 to 3,000 times faster |
| E2 plume radiation | the plume radiates at most about 2e-5 of the jet power where the Engine Armour sees it | OPEN |
| E3 plume wings | at most about 1e-6 of the jet power beyond the Engine Armour edge (48.6 degrees WIDE with r 5.0 m) | OPEN; DPA-2 only fixes 90 % inside 30 degrees |
| E4 bores | end plug and injector ring take about 0.6 and 0.4 grains per reference leg | named residual (W4); guard optional |
| E5 ledgers | 1.07 GW on the stern and 90 MW onto the HOT blades in the machinery and HOT ledgers | not booked |
| E6 joints and cryostat | sliding joints, flexure posts, foil shield performance | OPEN |
| E7 structure | the C/SiC frame mass and the stern load in the whole-ship screen | handed to #74 |

## 9. Open owner questions

- T1. Accept R1 (+2.6 t, 91.4 t) as the engine-side revision of the DUST-5 candidate, keeping the x -186 station?
- T2. Curtain loss (E1): accept the inner Stern Shield and inner Engine Armour as consumables after an FT-13 trip, or ask for a
  separate engine-side study of a faster trip or of shading inside the engine?
- T3. Record E2 and E3 (plume radiation and plume wings) as named requirements on the WIDE plume (FD-DPA-P stays zero credit)?
- T4. Injector-ring guard (+1.37 t, 0.40 of the bore residual): include, or keep the bore residual named (W4)?
- T5. Adopt the reconciled EYE turret table: one turret FORWARD and latched through acceleration and coast (B3 over the DPA-3 default)?
- T6. Book the 1.07 GW stern absorption and the 90 MW relayed onto the HOT blades in the thermal ledgers (a separate ledger change)?

## 10. What was not done

No geometry was built or rendered (the cloud session has no built assets; the screen is analytic and reproducible). No structural
verification or structural mass reconciliation (#74). No change to the #66 files, `data/`, `src/`, the register, Drive or the
interlocks. No figures beyond the tables.

## 11. Reproduce

```
python3 lab/studies/dust-protection-engine-thermal/study.py              (~40 s; results/det.json)
python3 lab/studies/dust-protection-engine-thermal/study.py --quick      (~8 s; smaller ray counts, marked quick, for iteration only)
python3 lab/studies/dust-protection-engine-thermal/tests/test_study.py   (~1 s)
```
