# FDA Phase IV: Distributed Fiji Crown (Concept D)

| Field | Value |
| --- | --- |
| Kind | variant study (work in progress, task `fiji-drive-architecture`) |
| Status | ACTIVE, CP1 committed |
| Question | Can four self-contained Fiji engines in the Vertex positions give WSI-1.1 its envelope inside the original propulsion district, and what does distribution cost and buy against the single Crown Core (A)? |
| Model base | WSI-1.1 (main c1a7672 production frame), Phase III `fda3.json` (Concept A as the owner saw it), Phase I/II physics unchanged |
| Designation | "Distributed Fiji Crown" is an architectural designation for this study, not canon. Canon topology stays one core, four nozzles (LOCKED) |
| Owner questions | D vs canon one-core topology; adopted design mass vs calculated mass; blade-root sweep; FT-P3 reassessment (CP3) |

Brief: owner 2026-12-05 12:26Z. Files: `fda4.py` writes `results/fda4.json` (`results/summary_cp1.txt` is the console summary).

## Function, fixed constraints, unknowns, freedom

- Function: four engines, each with its own fusion region, Fiji lattice, seed rings, field control, reaction-mass injection, local shadow
  crown, magnetic nozzle, lithium and cryogenic loops, pickups and monitoring; a central hub for propellant, power, ignition charging,
  synchronisation, supervision, thermal headers, thrust transfer, maintenance and isolation. No plasma leaves an engine except as exhaust.
- Fixed: ship 390 x 90 x 90 m, farm, blades, rings, Brow, body; Vertex positions (pitch 24 m, 2 deg cant, azimuth 45/135/225/315),
  stations (front x -167.84, collar -177.74, aft -200.02), r 11.44 per engine, central bay r 12.56; equal assumptions with A.
- Unknowns: FT-12/13 closure of the radiation gap (not resolved), the real seed-ring and lattice end-coil design, nozzle vectoring
  authority (3 deg PROTOTYPE), hub machinery sizes (PROTOTYPE).
- Freedom: shield and crown gaps, shield and crown radii, nozzle loop spacing inside the Vertex length, hub layout, visual treatment.

## CP1 results (equal assumptions, A's design power 1,158 TW, 19,684 t)

- Engine: plasma a 1.40 m, length 5.3 m per engine (A: 2.05 m, 9.9 m), x -188.4..-183.1. Crew-grade shield core r 3.29 m (ship cone
  seen from 24 m off axis), heat-grade ring to r 7.0 m, HOT aft-root sweep 55 m (A: r 8.0, 40 m). Local shadow crown r 6.5 m.
  Loops L1-L4 keep their radii; L4 keeps the exit station; L1-L3 move 3.5-7.5 m aft (nozzle 8.0 m long, crown to exit). All inside r 11.44.
- Length: D stays in the 390 m envelope (A +30.5 m, C +41 m).
- Field: four small cores store 2.68 TJ vs A's 1.62 TJ (x1.66: gap and fringe volume scale with surface, lattice surface 308 vs 184 m2).
  D needs no plasma-transport channels (A 0.39 TJ). Total magnetic energy 2.92 vs 2.24 TJ (x1.30).
- Drive district: D 3,112 t vs A 2,000 t at equal power (x1.56). The shields and crowns (4 x 403 t) dominate: two engines sit 6.2 m from
  a blade plane (four engines against three blades), so the blade rule needs bigger shields and a longer sweep than A.
- Radiation: 50.9 % of the radiated power meets hardware in sight (A 29.7 %): own shield 23 %, own crown 22 %, neighbours 4.2 %
  (adjacent 3.7 %, diagonal 0.5 %), hub 2.2 %, blades 0.007 %. Gap 1,716x the 4e-5 budget (A 1,000x). Not resolved.
- Closed ships (fixed point, fixed tanks): 0.5 g D 20,977 t vs A 19,684 t; 0.25 g D 20,164 t vs A 19,162 t.
- F4 reconciliation: Phase I F4 0.202 g = F2 basis with two PROTOTYPE penalties (x1.25 mass, x1.5 absorbed); F3 1.388 g is a different
  basis (stretch structure, 2,400 K HOT). Rebased on the Phase IV D/A factors (x1.56 mass, x1.72 in sight): 0.165 g on the F2 basis,
  0.848 g on the F3 basis (F3 one core 1.388 g). Same basis, the four-core penalty is real but not the 6.9x the raw numbers suggest.
- F3-01: drawn Vertex 1,242 t per engine (structure 316, nozzle 348, shielding 423); calculated Track F engine 779 t (at D's 0.5 g design power); the same items
  at today's materials 2,199 t. The drawn mass is a representation estimate, the ledger owns the mass; nothing adopted.
- Seed-field charge at 100 MW: 1.9 h per engine (sequential), A 4.5 h for its single core.
- Closure (D-He3 ceiling, FT-P3-06): the district must weigh <= 723 t at 0.5 g (D today 3,219 t, x4.5) or <= 1,213 t at 0.25 g (x2.3).

## Decisions taken here (PROTOTYPE, reversible)

- Shield gap 2.0 m and crown gap 2.0 m from the placement scan (`placement_scan` in the JSON).
- Crown radius: the smallest that keeps the own nozzle loops in its umbra (own loops 0.0 %).
- Shield radius and sweep: the Phase III cost rule (shield mass + blade area lost at 3x the HOT areal mass), unchanged.
