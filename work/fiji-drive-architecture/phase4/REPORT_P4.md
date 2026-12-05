# FDA Phase IV report: Distributed Fiji Crown (Concept D)

Owner brief 2026-12-05 12:26Z. Track F study for owner review: not canon, not deployed, nothing adopted. WSI-1.1 stays the released
production ship; the canon one-core topology stays LOCKED. Values: `results/fda4.json` (version CP3); details: `NOTES_P4.md`.
Review file: `REVIEW_FDA4_DISTRIBUTED_CROWN.blend` (opens on the D2 ship scene; scenes listed in its README_FDA4 text).

## Answer

Four self-contained Fiji engines fit the Vertex positions and the 390 m envelope (A needed +30.5 m, C +41 m). Each engine has its own
fusion column (a 1.40 m, 5.3 m long), Fiji lattice, seed rings, two-grade forward shield, local shadow crown with 3,000 K rim radiators,
injector ring and the Vertex nozzle loops (L1-L3 moved aft, L4 at the Vertex exit). A central hub between them carries propellant
(two manifold halves, one per diagonal pair), power, ignition charging, synchronisation, thermal headers, isolation and a robot garage.

Under the same assumptions as Concept A, D is heavier and hotter:

| At A's design power (1,158 TW) | A Crown Core | D Distributed Fiji Crown |
| --- | --- | --- |
| Length | +30.5 m | in the envelope |
| Core field | 1.62 TJ + 0.39 TJ channels | 2.68 TJ, no channels (x1.66) |
| Drive district | 2,000 t | 3,112 t (x1.56) |
| Radiated power meeting hardware | 29.7 % | 51.5 % |
| Radiation gap vs 4e-5 budget | 1,000x | 1,737x |
| Ship at 0.5 g | 19,684 t | 20,977 t (HOT 2,617 K) |
| Ship at 0.25 g | 19,162 t | 20,164 t |
| Largest single field dump | 1.62 TJ | 0.67 TJ |
| Seed-field charge at 100 MW | 4.5 h | 1.9 h per engine |
| Engine out | no | three engines or diagonal pair |

The cause of the mass penalty is geometric: four engines against three radiator blades put two engines 6.2 m from a blade plane, so the
blade rule forces large shields and crowns (4 x 403 t) and a 55 m HOT blade-root sweep (16 % of HOT area). Cross-fire vanes between
engines were modelled and removed: they would intercept 13.4 % of the radiated power to cut the neighbours' share from 3.7 % to 0.7 %.

## Science reconciliation

- **F4:** Phase I's 0.202 g (four cores) and 1.388 g (F3, one core) sat on different bases. Rebased on Phase IV's D/A factors (mass x1.56,
  in-sight x1.74): 0.165 g on the F2 basis, 0.844 g on the F3 basis. The four-core penalty is real, about x0.6, not x6.9.
- **F3-01:** drawn Vertex 1,242 t per engine; calculated Track F engine 779 t; the same items at today's materials 2,199 t. The ledger owns
  the mass; the drawn figure is a representation estimate.
- **ve ledger (FT-P3-06):** ceiling 23.77 Mm/s (district allowance 843 t); burn-up 0.8 with 95 % recovery 23.62 Mm/s (768 t); unburnt fuel
  exhausted 21.26 Mm/s (no district fits); canon 19.20 Mm/s.
- **Closure:** at the ceiling the district must weigh <= 723 t at 0.5 g (x4.5 lighter than D) or <= 1,213 t at 0.25 g (x2.3).

## Operations

- FD-S1 per engine at constant jet power: 0.5 g 25.7 MN per engine at canon ve; 1.5 g 77 MN at 5,888 km/s; 3 g 154 MN; 10 g 514 MN at
  884 km/s and 582 kg/s per injector ring.
- Propellant with ramps: 10 g for 60 s with 20 s smoothstep ramps 174.2 t (hold only 138.8 t, Phase III 131 t); 3 g for 1 h 730 t;
  1.5 g for 6 h 1,075 t. Reserve for one 10 g minute and one 3 g hour: 904 t.
- Mission with the reserve held: four equal burns 0.0096 c; 0.016 c out leaves 0.0031 c for the return.
- Independent operation: diagonal pair balanced; three engines need 1.6 deg of vectoring; adjacent pair and single engine exceed the
  3 deg authority and throttle to a balanced set. Pair-trip interlock above 1.5 g: the ship turns 0.053 deg instead of 2.61 deg.
- FORTRESS: four pickups of 525 MN at 10 g through cage, collar, trunnions, cradle, struts and thrust ring into the braced core; net 888 t
  for D vs 831 t for A at Phase III topology (the FORTRESS thread's later topology gives 705 t).
- Maintenance (F3-02): MRU rails extended 42.5 m to the hub garage and spurs to each collar; a diagonal pair can be serviced while the
  other flies; full engine replacement is shipyard work.

## Radiation and thermal

FT-12: lattice area x1.67, flux per m2 x0.60. FT-13: curtain column density x0.63 (harder per engine). FT-15: 2,617 K needed at 0.5 g
(A 2,546 K). Crew dose needs 3.16 m LiH-equivalent at the shield core. The 1,737x gap stays a finding.

## Register

`register_proposals_p4.toml`: FT-P3-01 unnecessary in D; -02 recalculated; -03 adapted to eight faces; -04 beta above 0.95 needed for a
105 t allocation (not reachable); -05 kept per engine; -06 ledger.

## Owner decisions

1. D or A. Recommendation: keep A as the reference and D as the in-envelope, fault-tolerant alternative.
2. Topology: D would replace the canon one-core topology; owner's call, not proposed as canon.
3. Treatment if D: D2 "Open technological" (recommended, reads as Vertex) or D1 "Compact mechanical".
4. Blade-root sweep of 55 m, or a shield-only solution.
5. Adopted vs calculated mass (F3-01): the ledger owns the engine mass (recommended).
6. FT-P3 reassessment: withdraw FT-P3-01 for D, keep the rest proposed.

Open: quadrupole-to-dipole field leak in diagonal-pair operation (habitat field check); vibration modes (needs an FE model).
