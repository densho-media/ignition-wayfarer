# Proposed canon amendment, final draft (FDA Phase VI; release closeout issue #21)

Decision-ready proposal. Not applied: it needs separate owner authorization, then a Drive edit routed by the TOC and made by the author or
by `wayfarer-drive-writer` under a written authorization naming file, tab and range. No lore, Drive or locked parameter is changed by
this release. Reconciled on 2026-12-07 with the Burn Stack write-back (issue #17, FD-B01..B07 and REQ-S1 now CANON), the burn-care and
habitability results (#18), the First Ignition mission packet (#14 / PR #16) and the register on main (version 1.7).

**Current canon (LOCKED):** one Fiji fusion core feeding four magnetic nozzles (one core, one common region, one manifold, four flux
channels, four nozzles, no physical plasma pipe).

**Proposed:** G.U. WAYFARER 001 is propelled by four self-contained Fiji engines (the Distributed Fiji Crown), served by one central
propulsion hub.

1. **Engines.** Four independently controllable D-He3 Fiji engines. Each has its own fusion region, Fiji lattice, seed rings, radiation
   management, field dumps, reaction-mass machinery and magnetic nozzle. No plasma passes between components; there is no plasma manifold.
2. **Hub.** One hub carries the propellant split into two isolated diagonal halves, the seed-field charging banks, switchgear,
   synchronisation, thermal headers, isolation and robotic maintenance.
3. **Operation.** Four engines, or either diagonal pair, are balanced sets. An engine trip trips its diagonal partner within 0.05 s over a
   direct engine-to-engine link (FX-RQ-01), and each engine keeps its own absolute trip reference (FX-RQ-02).
4. **Accelerations, kept apart by standing** (none of these is a qualified or demonstrated capability):
   - *Modelled sizing:* the 1,100 t production district is sized at 0.25 g (economy).
   - *Provisional target:* 0.5 g sustained (ordinary), the owner design point; the 1,100 t district reaches it only above its sizing point.
   - *Intended, conditional:* 1.5 g performance, 3 g surge for about 1 h and 10 g emergency for about 60 s, excluding ramps. 1.5 g is the
     locked existing ship envelope (S&E `02_SHIP_INPUTS` A3:H4, maximum 1.5 g). 3 g and 10 g stay conditional on Fortress-F (FORTRESS
     FX-S8) and on the Burn Stack crew requirement REQ-S1 (canon since 2026-12-07: 10 g is flown lying down; 10 g for 60 s is a
     conditional Fortress-F emergency case, not a WSI-1.1 ship capability). Sustained operation above the HOT rating is limited to FD-S1
     (constant jet power).
   - *Velocity:* 0.016 c stays the intended maximum and canon reference (S&E `02_SHIP_INPUTS` A2:H2, LOCKED).
5. **Polarity.** Four engines charge as a quadrupole; a diagonal pair charges anti-parallel, so no balanced set carries a net dipole.
6. **Placement.** The four production engine positions at the stern (pitch 24 m, azimuth 45/135/225/315 deg, cant 2 deg); ship about
   390 m. The propellant farm, habitat, Brow and three radiator blades are unchanged, except the R3 chamfer of the HOT blades' aft-outer
   corner (25 m, about 92.7 % of the HOT cell area kept; the physical radiator area in canon is unchanged).
7. **Mass.** The fictional production district is 1,100 t (Track F, FT-P3-02, PROPOSED). The research value (3,725 t) stays published
   beside it. The 800 t MAT2 district is a conditional development candidate and is not proposed for canon.
8. **Register.** Depends on FT-12..15 (FT-15 keeps 2,400 K; the higher-temperature requirements are recorded), FT-P3-02..06 and FT-P6-D
   (proposed). FT-P3-01 is withdrawn for this topology.
9. **Not claimed.** The four-burn 0.016 c full return does not close at the fixed tanks with FORTRESS at 923 t: the release compromise is
   the 0.0157 c four-burn full return (see the release section of `REPORT_P6.md` for its reserve consequence). Closing 0.016 c would need
   FORTRESS at most about 734 t at WSI-1.1, or ve 24.07 Mm/s (above the 23.77 Mm/s ceiling). The radiation gap (1,843x) is a Track F
   requirement, not a solved problem.

## Affected sources and proposed write-back

Ranges come from `data/source_map.toml` as last inspected; Drive was not read for this release, so each row's expected current contents
must be read and confirmed at write time. Proposed text is the replacement where one exists.

| Owner workbook › tab › range | Standing today | Proposed write-back |
| --- | --- | --- |
| Fiji / Lattice Drive Science Model › `25_MAGNETIC_MANIFOLD` A2:E16 (`manifold_topology`) | LOCKED: 1 core → common region → 1 manifold → 4 flux channels → 4 nozzles; plasma pipes 0; share 0.25 | Supersede with the four-engine chain: 4 self-contained Fiji engines, each core → own lattice → own magnetic nozzle; 0 plasma manifolds; 0 plasma pipes; nominal share per engine 0.25; one service hub (propellant, seed-field banks, switchgear, headers). Keep the old rows marked SUPERSEDED with the date. |
| S&E Model › `06_PROPULSION_ARCHITECTURE` A6:E11 (`propulsion`) | LOCKED | Engine count 4, core count 4, manifold 0, nozzles 4 (one per engine); "Fiji/Lattice" wording kept. |
| Fiji model › `25_MAGNETIC_MANIFOLD` A38:D42 (`manifold_failure_modes`) | BASELINE | Replace manifold imbalance and flux-channel collapse with: engine trip → diagonal partner trip in 0.05 s (FX-RQ-01); per-engine absolute trip reference (FX-RQ-02); segmented quench and field-energy recovery (FT-P6-D). |
| S&E › `06_PROPULSION_ARCHITECTURE` A48:E48 (`nozzle_quadrant_map`) | WORKING | Keep N1..N4 quadrant naming for the four engines (diagonal pairs N1/N4, N2/N3). |
| S&E › `07_PRIMARY_STRUCTURE` A18:H18 and `40_THERMAL` A20:F20 (radiator blades) | BASELINE / WORKING | Note the R3 25 m chamfer of each HOT blade's aft-outer corner; no change to the physical radiator area. |
| S&E › `02_SHIP_INPUTS` A2:H4 (`target_speed`, `first_ignition_accel`) | LOCKED / BASELINE | No change. Note beside it that the four-engine production candidate reaches 0.0157 c on the four-burn full return at fixed tanks. |
| Technology › drive and propulsion rows (routed by the TOC) | — | Maintenance concept (robotic hub, engine removal passage) and operating modes (section 4 above), as Working. |

### Wider impact inventory (for the later, separately authorized canon and experience work)

Added from the owner-side live Drive review on PR #35 (2026-12-07); not re-read here. Nothing below is changed by this release, and no
Drive or story write is authorized. Each row is marked G (generic Fiji/Lattice physics, which the amendment keeps) or W
(Wayfarer-specific architecture, which the amendment would change).

| Owner workbook › tab › row | Kind | What it says today | Impact |
| --- | --- | --- | --- |
| Fiji model › `04_ROOT_TRUTHS` row 9 (ROOT-05) | W | the old single-core topology | Restate per engine: each engine has its own core, lattice and nozzle; any generic lattice truth in the row stays (G). |
| Fiji model › `04_ROOT_TRUTHS` row 12 (ROOT-08) | W | the old central control hierarchy | Restate as hub coordination with per-engine protection (FX-RQ-01 partner trip, FX-RQ-02 local trip reference). |
| Tale › `13_FIRST_IGNITION` row 10 | W | LOCKS the one-core control fight in the First Ignition story | Story input only: the four-engine control situation (common-mode hub reference, partner trip) goes to the First Ignition decision (#25); the story is not rewritten here. |
| Tale › `30_UNIFIED_JOURNEY` row 11 (UJ-009) | W | plans a manifold explainer | The explainer would become a four-engine crown and hub explainer in the later journey work (XD-1); no manifold remains to explain. |
| Fiji model › `25_MAGNETIC_MANIFOLD` beyond A2:E16 and A38:D42, and S&E `15_MODEL_INTERFACES` rows citing the manifold (for example C71, A75) | W | manifold, flux-channel and branch interfaces | List and supersede with the per-engine interfaces when the amendment is written. |
| Fiji model generic lattice, field and D-He3 rows | G | Fiji/Lattice physics | Unchanged: the amendment changes how many engines and how they connect, not the physics of one engine. |

Left intact by intent: Timeline T056 (already "roughly 0.016 c"; Tale WTF-11 appears stale and is a separate story item), the Y155/Y161
dates and the six-person story manifest. S&E `12_HABITAT_LAYOUT` rows 31-33 and Technology `30_BIOTECH_BIOMODS` rows 14-22 hold the
adopted Burn Stack boundaries this proposal relies on (section 4).

Discrepancies flagged, not rewritten: `data/wayfarer_3d.toml` `[propulsion]` still carries the LOCKED one-core chain (`core_count = 1`,
`manifold_count = 1`) while the production candidate draws four engines; it stays until this amendment is written. The First Ignition
story beats (#14, #25) assume the candidate's 0.05 s partner trip and FORTRESS interfaces; they are an input to that later work, not
changed here.
