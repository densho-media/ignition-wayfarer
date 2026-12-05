# FDA Phase V report: Distributed Fiji Crown refinement (Concept D, D2)

Owner brief 2026-12-05 14:14Z. Concept D is the owner-preferred fictional propulsion architecture and D2 "Open technological" the preferred
treatment; A, B, C and Phase II stay as research. Track F development candidate for owner review: not canon, not deployed, nothing squashed.
WSI-1.1 stays the released production ship and is unchanged. Values: `results/fda5.json` (version CP1, inputs hash inside); code `fda5.py`,
geometry `engine5.py`, review file builder `make_review5.py`. Review file: `REVIEW_FDA5_DISTRIBUTED_CROWN.blend` (opens on the D2 district).

## Answer

The refined district keeps four self-contained engines, a common hub and no plasma manifold, inside the 390 m envelope and the Vertex
engine radius (11.43 m of 11.44 m). The preferred blade root is **R3, reduced sweep**: 9 m engine shields and a 25 m chamfer on each HOT
blade's aft-outer corner. It is the only alternative that meets the blade-heat target by geometry alone, so losing the speculative FT-13
curtain is a trip, not blade damage.

Two numbers stay as findings: the **radiation gap is 1,843x** (Phase IV's 1,737x counted photons only; neutrons add about 105x), and the
**calculated drive district is 3,633 t** with R3 and the cradle booked (Phase IV reference 3,112 t kept; 3,152 t with the cradle). The
fictional design district of **1,100 t (stretch 800 t)** is a target with named advances, not a calculation.

## Deliverables

| # | Deliverable | Where |
| --- | --- | --- |
| 1 | Refined D2 engine | `engine5.d5_parts`; blend scenes FDA5_ENGINE, FDA5_ENGINE_CUTAWAY |
| 2 | Refined propulsion district | blend scene FDA5_D2_DISTRICT (opens first) |
| 3 | Developed central hub | `engine5.hub5_parts`; FDA5_DISTRICT_CUTAWAY |
| 4 | Blade-root alternatives and recommendation | below; scenes FDA5_ROOT_R1/R2/R3 (same camera) |
| 5 | Complete review model | `REVIEW_FDA5_DISTRIBUTED_CROWN.blend` |
| 6 | Engine and district cutaways | FDA5_ENGINE_CUTAWAY, FDA5_DISTRICT_CUTAWAY |
| 7 | Mass ledgers (calculated, drawn, fictional) | fda5.json `mass`, `ledger_*`; below |
| 8 | Requirements vs calculation | below; `envelope_*`, `missions_*` |
| 9 | FORTRESS / Burn Stack interfaces | fda5.json `fortress`, `fortress_interfaces`; below |
| 10 | Technology proposals | `register_proposals_p5.toml` (FT-P3-01..06) |
| 11 | Canon amendment (draft only) | `CANON_AMENDMENT_P5.md` |
| 12 | Review page | artifact page, Phase V on top (Phases IV-I kept) |
| 13 | Limitations | below |
| 14 | Commit SHA and validation | final message; validation below |
| 15 | Production integration readiness | below; fda5.json `readiness` |

## What changed in the engine (D2 kept: Vertex assemblies, exposed magnets, lattice)

- Forward shield to 9 m outer radius (R3), with 40 replaceable 3,000 K rim fin segments; crown rim with 32 fin segments.
- FT-13 hydrogen curtain (FT-P3-03 premise): a 0.30 m layer between the burn and the lattice tips, fed by two rings, four axial feed lines
  between the lattice tips and a tap from the injector ring. It is drawn translucent blue and marked SPECULATIVE.
- Field-dump resistor ring behind seed ring S1 and a local fuel-gating block on the D-He3 line: each engine stops its own burn
  (burn-down 0.10 s, 1.4 s ramp, 0.67 TJ dumped locally) without the hub.
- Four FORTRESS pickup pads on the trunnions (525 MN each at 10 g on the calculated ship, 464 MN on the fictional design ship).

## The hub (beyond equipment envelopes)

Three machinery decks around a central access shaft; per engine a three-cylinder seed-field charging bank (0.71 TJ, 2.0 h at 100 MW,
one engine at a time), an isolation valve block, feeder switchgear and a service trunk with an expansion loop and a breakaway coupling;
two hydrogen manifold halves by diagonal pair (N1+N4, N2+N3) with a normally closed cross-tie; supply and return headers with branches
and bellows to the three HOT blade roots; a ring rail with spurs to each collar, a slewing handling boom, a spares rack, the supervisor and
master burn clock, and the robot garage with two crawlers. The MRU rail is extended 42.5 m along the built hull (dorsal, between blades 1
and 2, ray cast on the WSI-1.1 surface) into the garage.

Maintenance: in flight, crawlers and the boom replace rim fins, injector nozzles, armour shoes and valve cartridges; a diagonal pair can be
isolated and serviced while the other flies at 50 % thrust. Seed-ring segments, loops and whole engines are shipyard work (the district
cutaway shows N2 withdrawn as for an exchange).

## Blade root (deliverable 4)

| At the calculated 0.5 g design point | R1 swept (Phase IV) | R2 preserved profile | R3 reduced sweep (preferred) |
| --- | --- | --- | --- |
| Shield outer radius / sweep | 7 m / 55 m | 11 m / none | 9 m / 25 m |
| Blade heat (target 4.6 GW) | 14.6 GW | 39.6 GW | **3.6 GW** |
| HOT radiating area | 84 % (26,498 m2) | 100 % (31,531 m2) | 93 % (29,243 m2) |
| Shields (four engines) | 1,029 t | 2,112 t | 1,510 t |
| Ship at 0.5 g | 20,997 t | 22,253 t | 21,555 t |
| HOT temperature needed | 2,618 K | 2,541 K | 2,570 K |
| With the curtain working | 0.008 GW | 0.021 GW | 0.002 GW |
| On curtain loss | 14.6 GW until shutdown | 39.6 GW | 3.6 GW (within target) |
| Interfaces | blade aft edge re-terminated | guard-tile carriers; shield struts; cage at r 11.74 m, 0.3 m outside the engine envelope | chamfered aft edge; shields on the existing collar |
| Appearance | triangular blades | WSI-1.1 rectangle; full-envelope shield discs; 5,068 m2 of 3,000 K guard tiles | small chamfer; 9 m discs |

R2 cannot work: shielding moves heat, it does not remove it, and its guard tiles would cover about one blade face. R1 fails the target
without the curtain. R3 meets it by geometry, costs +558 t of ship over R1 and keeps 93 % of the radiating area. Recommendation: R3. It
changes the HOT blade outline, a production geometry change that needs the owner.

## Radiation energy ledger (FT-12, FT-13, FT-P3-03 reconciled)

At the calculated design point (1,271 TW fusion): radiated photons 171.5 TW and neutrons 9.5 TW. Open sky takes 79.6 TW (leaves the ship,
never deposited); 101.4 TW is geometrically intercepted; 7.7 TW of that is reflected back out (albedo 0.08, ESTIMATE); transmitted through
the bodies 0 (absorbed further in, counted as deposition); **93.7 TW deposited** against an allowance of 0.05 TW (canon 4e-5) and a rim
rejection capability of 0.01 TW at 3,000 K. Nothing disappears: the only route that conserves energy is to stop 93.7 TW in matter that
leaves the ship. The FT-13 curtain does that: optical depth 7.5, 26 g/cm2, 64 t of hydrogen in the four engines, 0.51 kg/s refresh,
39 neutron mean free paths, about 21 Compton scatters per photon. Its gas pressure (165 GPa at 1 eV) exceeds the 132 T magnetic pressure
(6.9 GPa): no known confinement holds it. That is the fictional premise (FT-P3-03, SPECULATIVE). FT-12 (lattice shadowing) and FT-13
(curtain) are one mechanism in D; the crown becomes a frame for rim tiles.

## Mass (the ledger is authoritative)

- Calculated: 3,633 t (R3, cradle booked). Phase IV reference 3,112 t kept; 3,152 t with the 40 t cradle.
- Drawn (representation estimate): 4,967 t. Not used for any budget.
- Fictional design target (FT-P3-02): 1,100 t; stretch 800 t. Per item: field cage x4 (24 MJ/kg working; stretch 30 MJ/kg), crew shield
  core x2 (the curtain moderates neutrons at the burn), shield ring x4 (rated for a 1.4 s curtain-loss transient), crown x5, nozzle x4,
  structure x3 (4.8 GPa), injection x1.5, services x1.4, hub x1.3, cradle x3.
- No item twice: services in the engines, shared machinery in the hub, the cradle once, FORTRESS and HOT in the ship ledger.
- Closure at ve 23.62 Mm/s (FT-P3-06): the district must weigh at most 748 t at 0.5 g (825 t with MAT2) or 1,132 t at 0.25 g. At canon
  ve nothing closes even at 0.25 g: a massless drive gives 0.0144 c.

## Requirements vs calculation (deliverable 8, one basis: FD-S1 at constant jet power, 8 % mixing loss, mass changing)

| Requirement | Calculated ship (21,606 t, canon ve) | Fictional design ship (18,575 t) | Delta named |
| --- | --- | --- | --- |
| Cruise / 0.5 g | 26.5 MN per engine | 22.8 MN per engine | FT-P3-02, -06 |
| 0.25 g | 13.2 MN | 11.4 MN | none |
| 1.5 g, 6 h | 1,166 t propellant | 815 t | FT-P3-05 (mixing) |
| 3 g, 1 h | 777 t | 543 t | FT-P3-05, FD-S1 |
| 10 g, 60 s | 144 t, 530 MN per engine at 883 km/s | 101 t, 455 MN at 1,087 km/s | FT-P3-05, FORTRESS |
| 0.016 c four-burn full return | 0.0104 c: NOT met | 0.0160 c: met (no reserve) | FT-P3-02 stretch + MAT2 + FT-P3-06 |

## Missions (fictional design ship, reserves recalculated at the final mass)

Reserves: emergency 10 g minute 126 t; emergency + 3 g hour 654 t; high-performance (plus 6 h at 1.5 g) 1,435 t.
Reference four-burn 0.016 c full return: met with no reserve. Standard mission (emergency reserve held): 0.0157 c each burn.
Maximum velocity: 0.016 c out, 0.0154 c back. High-performance: 0.0128 c. One-way 0.016 c with full reserves: met. Not every reserve is
carried on every mission; nothing was removed.

## FORTRESS and the Burn Stack

888 t vs 705 t reconciled: Phase IV used FORTRESS-F 831 t with a rails-as-battens credit (684 t at WSI-1.1); the FORTRESS thread's
topology already uses the rails (705 t). Phase V uses that topology only, scaled by mass, with no second credit: 932 t on the calculated
ship, 724 t on the fictional design ship. Shared interfaces: four pickups per engine on the trunnions, the kept Vertex cradle and thrust
struts, and the WSI thrust ring at x -172.7 that the braced core lands on; no extra structure. 10 g and the Burn Stack stay. The FORTRESS thread's later qualification (FX-S8) gives 923 t
on WSI-1.1 with the farm deck cone, joints and the 0.05 s trip; FORTRESS owns that number and the next FDA ledger pass takes it. Track R
qualifications (FE model, joint stiffness, slosh notch) remain open.

## Engine operations

Individual ignition from the hub store, coordinated by the master clock (thrust matched within 0.5 %, ripple phases spread 90 deg);
isolation by diagonal-pair halves; reduced thrust as a diagonal pair at 50 %; 1 % pair differential gives 7.7 MN m of trim torque;
emergency shutdown local to each engine. Pair-trip interlock above 1.5 g: the tripping engine sends the partner trip with its own gating
command over a direct hardwired link (not through the hub), so the lag is valve actuation only. FORTRESS FX-S8 asked for 0.05 s (at
0.2 s the braced core would thicken by 124 t); the drive adopts it as an interface requirement: peak moment 0.39 GN m (fictional) /
0.45 GN m (calculated) instead of 10.9 / 12.7, ship turn 0.05 deg. It is FICTIONAL and needs dynamic verification with flexible modes. Stray field: the production quadrupole leaves
2.2 uT at the rings with four engines but 251 uT for a diagonal pair; polarity is set at each charge, so a planned pair charges
anti-parallel (37 uT). Adjacent engines pull or push with about 21 MN (static cradle load). Vibration stays a requirement. The district is
not claimed fully fault tolerant: a symmetric runaway needs a common cause through the hub, and a single-engine runaway is survivable.

## Limitations

- Radiation: the FT-13 curtain is SPECULATIVE (pressure 24x the field's); without it the gap is 1,843x. Albedo 0.08 is an estimate.
- Mass: the fictional 1,100 t / 800 t are allocations, not designs; the calculated district is 3,633 t.
- Exposure from a 300,000-ray Monte Carlo on proxy geometry; stray field from point dipoles at 246 m; pair trip from a rigid-body model.
- No structural FE, vibration, or thermal transient model; no plasma model of a four-burn cluster.
- Geometry is PROTOTYPE representation (REP_PROXY level); the MRU rail follows a ray-cast stand-off, not a designed fitting.
- R2's cage reaches r 11.74 m, 0.3 m outside the engine envelope: another reason it is rejected.

## Production integration readiness

| Item | State |
| --- | --- |
| Geometry inside the envelope | READY (R3: r 11.43 of 11.44 m, no length growth) |
| Generator form | READY as a variant: new component module + cluster generator change, then the full pipeline gate |
| Blade-root change (R3 chamfer) | NEEDS OWNER (production HOT outline and thermal ledger) |
| Canon topology (four cores) | NEEDS OWNER + DRIVE: `CANON_AMENDMENT_P5.md` is a draft only |
| Mass | TARGET: adopting 1,100 / 800 t needs FT-P3-02 approved |
| Radiation | OPEN finding; FT-P3-03 premise |
| Structure | OPEN (Track R): FE of cradle, ring, braced core, pair-trip transient |
| Production regression gate | REQUIRED before integration: the full `workflow.py pipeline` on the integration branch. Not run here, because no production file changed in this candidate |

## Validation

Targeted: `fda5.py` regenerates `results/fda5.json`; `register_proposals_p5.toml` parses; engine and hub part lists build meshes; the
review file builds and renders in Blender. Production: no file in `src/`, `data/`, `tests/`, `tools/`, `godot/` or `web/` changed.
