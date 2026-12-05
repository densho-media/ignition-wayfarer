# FDA Phase IV: Distributed Fiji Crown (Concept D)

| Field | Value |
| --- | --- |
| Kind | variant study (work in progress, task `fiji-drive-architecture`) |
| Status | ACTIVE, CP3 committed |
| Question | Can four self-contained Fiji engines in the Vertex positions give WSI-1.1 its envelope inside the original propulsion district, and what does distribution cost and buy against the single Crown Core (A)? |
| Model base | WSI-1.1 (main c1a7672 production frame), Phase III `fda3.json` (Concept A as the owner saw it), Phase I/II physics unchanged |
| Designation | "Distributed Fiji Crown" is an architectural designation for this study, not canon. Canon topology stays one core, four nozzles (LOCKED) |
| Owner questions | D vs canon one-core topology; adopted design mass vs calculated mass; blade-root sweep; FT-P3 reassessment (CP3) |

Brief: owner 2026-12-05 12:26Z. Files: `fda4.py` writes `results/fda4.json` (console summaries `results/summary_cp1.txt`, `summary_cp3.txt`);
`engine4.py` adapts the Vertex generator into the D engine and hub (pure); `make_review4.py` builds the review blend;
`register_proposals_p4.toml` reassesses FT-P3-01..06.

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
- Radiation: 51.5 % of the radiated power meets hardware in sight (A 29.7 %): own shield 23.0 %, own crown 21.6 %, adjacent engines
  3.65 %, diagonal 0, hub 3.3 %, blades 0.007 %. Gap 1,737x the 4e-5 budget (A 1,000x). Not resolved. Cross-fire vanes removed: they
  would intercept 13.4 % to cut the neighbours' share from 3.7 % to 0.7 %.
- Closed ships (fixed point, fixed tanks): 0.5 g D 20,977 t vs A 19,684 t; 0.25 g D 20,164 t vs A 19,162 t.
- F4 reconciliation: Phase I F4 0.202 g = F2 basis with two PROTOTYPE penalties (x1.25 mass, x1.5 absorbed); F3 1.388 g is a different
  basis (stretch structure, 2,400 K HOT). Rebased on the Phase IV D/A factors (x1.56 mass, x1.72 in sight): 0.165 g on the F2 basis,
  0.844 g on the F3 basis (F3 one core 1.388 g). Same basis, the four-core penalty is real but not the 6.9x the raw numbers suggest.
- F3-01: drawn Vertex 1,242 t per engine (structure 316, nozzle 348, shielding 423); calculated Track F engine 779 t (at D's 0.5 g design power); the same items
  at today's materials 2,199 t. The drawn mass is a representation estimate, the ledger owns the mass; nothing adopted.
- Seed-field charge at 100 MW: 1.9 h per engine (sequential), A 4.5 h for its single core.
- Closure (D-He3 ceiling, FT-P3-06): the district must weigh <= 723 t at 0.5 g (D today 3,219 t, x4.5) or <= 1,213 t at 0.25 g (x2.3).

## CP3 results (operations, integration, register)

- Modes (FD-S1 per engine, constant jet power): 0.5 g ordinary at canon ve 25.7 MN per engine; 1.5 g 77 MN at ve 5,888 km/s;
  3 g 154 MN at 2,944 km/s; 10 g 514 MN per engine at 884 km/s and 582 kg/s per injector ring.
- 10 g for 60 s with 20 s smoothstep ramps: 174.2 t (hold only 138.8 t; Phase III counted 131 t; linear 0.5 g/s ramps 169.4 t).
  3 g for 1 h 730 t; 1.5 g for 6 h 1,075 t (24 h 3,725 t). Reserve held for one 10 g event plus one 3 g hour: 904 t.
- Mission with that reserve: four equal burns 0.0096 c; 0.016 c outbound leaves 0.0031 c for the return (WSI-1.1 0.016 c all four).
- Independent operation: three engines need 1.6 deg of vectoring (lever 280 m); diagonal pair is balanced; adjacent pair and one engine
  exceed the 3 deg authority, so the opposite engine is throttled to a balanced set. Pair-trip interlock (above 1.5 g a trip drops its
  diagonal partner in 0.2 s): the ship turns 0.053 deg instead of 2.61 deg. Degraded 10 g: three engines 7.5 g (131 t), diagonal pair 5 g (88 t).
- FORTRESS: four pickups, 525 MN each at 10 g; load path engine cage, thrust collar, trunnions, cradle, struts, thrust ring, braced core.
  Net structure 888 t for D vs 831 t for A at Phase III topology (FORTRESS thread's later topology figure 705 t).
- FT-12: lattice area x1.67, flux per m2 x0.60. FT-13: curtain area x1.59, column density x0.63 (harder per engine). FT-15: 2,617 K needed
  at 0.5 g (A 2,546 K). Crew dose needs 3.16 m LiH-equivalent at the shield core. The radiation gap stays a finding.
- Register (`register_proposals_p4.toml`): FT-P3-01 unnecessary in D; -02 recalculated (x4.5 at 0.5 g); -03 adapted to eight faces;
  -04 beta above 0.95 needed for a 105 t allocation (not reachable); -05 kept per engine; -06 ve ledger (ceiling 23.77, 95 % recovery
  23.62, unburnt exhausted 21.26, canon 19.20 Mm/s).
- Maintenance: one diagonal pair can be serviced while the other pair flies; seed-field recharge 1.9 h per engine at 100 MW.
- Open: quadrupole-to-dipole field leak in pair operation (habitat field check), vibration modes (needs an FE model).

## Decisions taken here (PROTOTYPE, reversible)

- Shield gap 2.0 m and crown gap 2.0 m from the placement scan (`placement_scan` in the JSON).
- Crown radius: the smallest that keeps the own nozzle loops in its umbra (own loops 0.0 %).
- Shield radius and sweep: the Phase III cost rule (shield mass + blade area lost at 3x the HOT areal mass), unchanged.
