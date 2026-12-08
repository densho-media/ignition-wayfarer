# R9 input package: WSI to PSA (spine severance, utilities in the spine corridor)

Revision 2 (WSI-1.1 CP1, 2026-12-03 evening): H6a rows corrected to the three-blade geometry (the first issue carried the
pre-correction az 90/210/330, r 6.52 entry) and the S0 section added; PSA damage-class answers in section 6.

Owner brief 2026-12-03 15:02Z (PSA Phase IV, section 5): investigate R9-A to R9-D with WSI; WSI stays the owner of the integrated
configuration. This package is data and a proposal only. It changes no geometry, no canon and no shared WSI configuration.
Source: the hardened WSI-1.0 build on `claude/cloud/wayfarer-systems-integration` (CP3), `data/architecture/wsi_1_0.json`,
`wsi_1_0_structure.json` (FE WSI10K_it0), `hub_services.toml`, `structure_hardening.toml`. Numbers: `r9_inputs.py` ->
`results/r9_inputs.json`. Evidence class: FE values are PSA's (THEORY, first-order); everything else is ESTIMATE unless named.

## 0. Frames

| Frame | Relation | Example |
| --- | --- | --- |
| PSA X | identical to the WSI frame and the structure JSON (drive end at -144.75) | spine -87.25 to 118.5, datum 93.6 |
| Production X | WSI X - 26.21725 m (ship length 341.93 m) | datum 93.6 = production 67.38 (ring A hub frame, cone apex) |

The PSA span "X -87 to +109" is production -113.5 to +82.8. Production stations below are given in brackets.

## 1. The spine corridor splits into two zones of very different exposure

**Zone S-AFT, X -87.25 to 93.6 [prod -113.5 to 67.4], 180.9 m.** Nothing but the spine shell is in or on the spine.
- Its axial force rises only with its own weight: 0.0019 MN at the aft end to 0.17 MN at the datum (full state), 2.48 t per 4 m bay.
  No equipment hangs on it. Its role there is the axial datum and the tie stiffening of the cage.
- No utility uses the spine bore or its surface. Every route runs at r 4.6 m or more, in separate azimuth sectors:

| Function | WSI id | r (m) | Azimuth (deg) | X (WSI) | Independent route? |
| --- | --- | --- | --- | --- | --- |
| HVDC sector buses 1-3 | UR-BUS | 5.0 | 30 / 150 / 270 | -92 to 93.1 (risers) | yes: three sectors, 8.7 m apart |
| Data A / B | UR-DATA | 4.6 | 0 / 180 | -140 to 160 | yes: opposite sides, 9.2 m apart |
| L2 NaK transport loops (6) | UR-NAK | 5.8 | 10/50/130/170/250/290 | -81.6 to 40.4 | yes: paired per blade |
| H6a hot trunks (4 per blade, one column) | UR-H6A | 6.13-9.67 (outside hull) | 13.75 / 133.75 / 253.75 (blade -16.25 deg) | -111.6 to 39.0 | yes: one column per blade, 120 deg apart |
| H6a section S0 branch and manifolds | UR-H6A-S0 | 6.5-37 (blade roots) | 30 / 150 / 270 | -133.25 to -111.6 | yes: per blade |
| MRU twin rails | UR-MRU | 4.6 | 255 / 285 | -92.7 to 92.0 | one lane (single function) |
| MRU flight / yard swept tubes | K-MRU-F / -Y | lane 2.9 r 0.55 / lane 3.6 r 0.85 | about 270 | -92.7 to 92.0 | inner edge 2.35 m from the axis |
| Drone crawler track DS-13 | drone_fleet | 6.15 (hull) | 110 | prod -157.5 to 68.4 | outside the hull |

So in S-AFT a spine cut is a structural damage class only, as long as the penetrator's damage radius stays below about 2.3 m
(the MRU flight tube). The nearest powered or fluid utility is data at r 4.6 m. Inside that radius the event costs the axial datum
and the spine's share of cage stiffness, but no crew path, no pressure boundary, no power, data, thermal or life-support line.
PSA should define the damage radius per class, because that radius decides whether S-AFT stays "structure only".

**Zone S-HUB, X 93.6 to 109.25 [prod 67.38 to 83.03], 15.65 m.** Everything the crew depends on shares the spine here.
- Primary load: the hub span carries 16.9 MN compression at full state (FE). Farm deck load enters at 107.65 (9.8 MN) and 109.25
  (6.4 MN), goes through the spine into the cone apex at 93.6, then out to the bypass collar.
- Crew transit: the crew trunk is the spine bore (r <= 0.85 m) from prod 67.63, continuing past the PSA spine end to 108.48.
  Ring A crew port at prod 67.95-69.30, ring B crew port at prod 74.25-75.70. The storm shelter at prod 80.18-82.98 (outer r 3.09 m)
  is integral with the spine hub. Forward of that, still inside the trunk, are the docking ports (prod 104.03-106.83) and the
  EVA airlock (prod 106.78-108.98).
  **Independent route: none.** The rotor bay leaves only two stationary paths through it: the hub core (r < 1.45 m) and the bypass
  collar (r 33-35 m). The collar is not pressurised.
- Pressure boundaries: the trunk wall, both crew-port vestibules, the shelter shell, and the airlock and dock trunk nodes forward.
- Utilities (hub_services.toml, production frame). Risers come down from the rail-zone buses at prod 66.92-67.22, at az 30/150/270.
  The aft manifold is at 66.92-67.42 and the forward manifold at 79.50-80.15. Six flat trays run 0.16 x 0.065 m on the spine collars,
  r 0.985-1.05 m, prod 67.42-79.50, all within 1.05 m of the axis:

| Tray | Az | Carries |
| --- | --- | --- |
| T077 | 77 (56 at port A) | HVDC bus 1, data A, potable water A |
| T103 | 103 (124 at port A) | ECLSS-A air supply/return, coolant A; exits at the ring A fluid spoke |
| T197 | 197 (176 at port B) | HVDC bus 2, data B, potable water B |
| T223 | 223 (244 at port B) | ECLSS-B air supply/return, coolant B; exits at the ring B fluid spoke |
| T317 | 317 | HVDC bus 3, refuge bus to the storm shelter |
| T343 | 343 | survival bridge and L3 source tie, spare |

  Forward data risers FA (az 0) and FB (az 174) run at prod 79.55-79.95. The ring rotary interfaces sit on the hub bearings
  (FE nodes 97.3 / 103.3 [prod 71.08 / 77.08]). HUB-ECLSS (1.2 t) is at X 100.3 [prod 74.08].
  **Independent route: none.** The A, B and C strings are separate cables and ducts but lie on one 1.05 m circle. Any event that cuts
  the spine in S-HUB is common-mode for all three buses, both data strings, both ECLSS strings, the refuge bus and the survival bridge.

## 2. Masses on the spine nodes, per propellant state

Nothing on the spine holds propellant, so the lumped masses are state-independent. The state changes only the acceleration at
constant thrust (21.77 MN) and the farm deck reaction, which comes from PSA's own FE per state.

| Node X (WSI) [prod] | What | Lumped mass (t) | Source |
| --- | --- | --- | --- |
| -87.25 to 92.75, every 4 m | spine shell only | 2.48 per bay (112.3 aft of the datum) | AL6061, r 0.95, t 38.5 mm |
| 97.3 [71.08] | ring A on its hub bearing (habitat 45 + LSS 27.5 + water 80 + CIRC 20.1 + rim 12.4 + fittings) | 198.7 | FE dN / a(full) |
| 100.3 [74.08] | hub: ECLSS unit, couplings, hub services (3.95 t), trunk outfit | 25.8 | FE dN / a(full) |
| 103.3 [77.08] | ring B on its hub bearing | 199.1 | FE dN / a(full) |
| 107.65 [81.43] | deck 15 inner reaction plus storm shelter (refuge water 20 t) | farm-dependent | PSA FE per state |
| 109.25 [83.03] | deck 16 inner reaction | farm-dependent | PSA FE per state |

| State | Ship (t) | Axial accel (g) | Aft-span tension at datum (MN) | Ring A / hub / ring B node loads (MN) |
| --- | --- | --- | --- | --- |
| 1.0 (full) | 13,790.9 | 0.161 | 0.18 | 0.31 / 0.04 / 0.31 |
| 0.5 | 9,403.9 | 0.236 | 0.26 | 0.46 / 0.06 / 0.46 |
| 0.0 (empty) | 5,016.9 | 0.443 | 0.49 | 0.86 / 0.11 / 0.86 |

The hardening adds +3.95 t of hub services (in the 100.3 node row above) and 6.4 t of shelter end bulkheads (deck 15). The SH-01 Ti
frame (3.2 t class) sits at prod 66.20, just aft of the datum. The P4 robust members and fittings change no spine-node mass.

## 3. Spine axial thermal travel against the cage

The datum at X 93.6 is fixed; the ties slide. The cage's axial length is set by the CFRP-HM rails (alpha -0.5 ppm/K), so relative
travel is essentially the spine's free expansion: 24.1 ppm/K relative, 4.36 mm/K at the aft end (180.9 m from the datum), and
0.60 mm/K at the forward end (24.9 m).

The spine has **no thermal owner row** (OPEN). The band below is an ESTIMATE: 293 K integration, 200 K cold soak (heaters off,
shadowed body), 340 K (LOW-loop zone plus margin). Positive means the spine point moves +X against the cage.

| Station X (WSI) [prod] | Cold 200 K (mm) | Hot 340 K (mm) |
| --- | --- | --- |
| -87.25 [-113.47] aft end | +405 | -205 |
| -39.25 [-65.47] | +298 | -151 |
| 8.75 [-17.47] | +190 | -96 |
| 56.75 [30.53] | +83 | -42 |
| 92.75 [66.53] | +2 | -1 |
| 118.5 [92.28] forward end | -55 | +28 |

The tie-by-tie list is in results/r9_inputs.json.

Under burn, the aft span carries at most 0.49 MN tension, which gives under 3 mm of elastic stretch. The cage, however, shortens up to
415 mm over its axial span at full thrust (FE DEFLECTION check). At the aft ties that shortening adds to the thermal travel, so PSA
should take the tie-station displacements from its FE. A tie slide stroke of about ±0.6 m at the aft end covers both effects to
first order. If R9-A makes the ties carry axial load (distributed spine-to-cage transfer), each new axial tie must accommodate the
thermal travel above. A pinned tie at -87.25 would see about 0.6 m of thermal mismatch across the band. That argues for a
compliant or temperature-controlled spine (a thermal owner row) rather than rigid axial ties.

## 4. WSI view on separation and isolation (proposal, not applied; candidates for WSI-1.1)

1. **S-AFT: keep as is.** The existing sector separation already gives independence at r >= 4.6 m. Ask PSA to state the damage
   radius per R9 class. If any class exceeds about 2.3 m, add the MRU lane and data A/B as affected functions.
2. **S-HUB power and data, second path through the collar.** Route one complete string (bus 2 plus data B; the cables only) over the
   bypass collar, the only other stationary path through the rotor bay. It runs at r 33-35 m, about 32 m from the spine, and enters
   ring B's coupling from the forward manifold side. This is about 90 m of cable against about 12 m on the spine. First-order mass
   is about 1-2 t for a 1 MW-class HVDC pair and fibre (ESTIMATE). Fluids stay on the spine because each ring already carries its
   own life support (life_support_garden_medical per ring). The cost is a collar penetration pair and a second slip ring path on ring B.
3. **Feed each ring from its own end.** Ring A takes its services from the aft manifold (1.2 m of tray to port A). Ring B takes them
   from the forward manifold (about 4 m of tray to port B). A cut between the ports then removes neither ring's supply. Today
   T197/T223 run the full 12 m from aft. This needs item 2 or a forward source for ring B.
4. **Sectional isolation of the trunk.** Pressure hatches at the trunk ends of each crew port and at both ends of the shelter, five
   in all: prod about 67.6, 71.5, 76.0, 80.1 and 83.1. A breach then isolates to one segment, and each ring keeps a pressurised refuge
   on its own side. Per-tray isolation sits at both manifolds: breakers for buses 1-3 and the refuge bus, valves for ECLSS, coolant
   and water. The existing hub breakers (EL_Breaker 1-3) are at the aft manifold only.
5. **Storm shelter supply.** The refuge bus (T317) and the survival bridge (T343) both lie in the common-mode zone. Recommend a
   shelter-local energy store sized for the refuge period (OPEN: size; links to the shutdown-store model). Feed the refuge bus from
   both manifolds as well.
6. **Crew transit has no second pressurised route, and none is credible through a rotor bay.** R9-B for crew is therefore: isolation
   hatches (item 4), suited egress from each ring's own side to the forward airlock across the stationary hub (EVA translation
   path OPEN), and ring-local survival (ring consumables and LSS already per ring).
7. **Damage classes stay separate (owner).** Spine cut in S-AFT is a structural class. Spine cut in S-HUB is structural plus crew
   plus utilities. A trunk breach without a spine cut is a pressure class only. Items 2-5 address the S-HUB common mode. None of them
   needs a change to the spine, so PSA's R9-A/C structural options remain independent of them.

## 5. What PSA needs from its own side

- The damage radius per R9 class; it decides whether S-AFT stays structure only.
- Tie-station axial displacements from the FE at the three states (cage shortening plus the thermal band above).
- For R9-A: which ties become axial, and their slide or compliance against about ±0.6 m aft.
- For R9-C (segmented spine): a segment joint in S-AFT is free of utilities. A joint in S-HUB must pass the trunk and six trays
  (hatch plus tray splice), so keep segment joints aft of X 93.6 if possible.
- Whether the hub span's 16.9 MN path (deck to cone) has a second path if the spine is cut between 93.6 and 107.65. Today the
  bypass collar alone would take the farm deck load; that is the governing structural case for S-HUB.

## 6. PSA answers (2026-12-03 17:00Z and 21:00Z, PSA 40cf92e / 4b95640, structure byp4)

- Survivable envelope for an S-AFT spine cut with R9-A stops: on-axis damage sphere <= 4.5 m (NOMINAL, residual lambda 2.31-2.44 on byp4).
  The S-AFT utilities at r >= 4.6 m (data) and the H6a column (r >= 6.13 m) sit outside it; the MRU flight tube (inner edge 2.35 m) is inside.
- Combined spine + rail pair + frame track (S4): NOMINAL with stops on byp4. Without stops, every severance except the aft-most bay is a mechanism.
- R9-A ties: passive crushable stops, gap = local travel envelope, no rate lock; worst engagement 502 kN total (~11 kN per tie), 2-3 t for 144 units.
- FE tie travel (intact thrust): aft end 58 mm (departure) / 43 mm (empty), 17-28 mm at X +81; thermal dominates, so the +-0.6 m stroke stands.
- S-HUB cut (93.6-107.65): CATASTROPHIC with or without stops; the strut transfer (R9-B) is disproportionate (+108 t at lambda 0.08, lambda 0.52
  at +1.9 kt) and crosses the LOW blades and the T-A farm. It goes to the owner as residual risk, with R9-D protection (sleeve 1.5-3 t) and the
  WSI utility separation (section 4 items 2-5).
