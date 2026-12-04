# WSI-1.1 release closeout (owner brief 2026-12-04 06:28Z)

Track F / PROTOTYPE. A fictional development reference, not canon and not certification: a passing pipeline is a software result, not
physical validation. Branch `claude/cloud/wayfarer-systems-integration`; the exact release-candidate commit is in section 12.

## 0. Final release gate (owner 2026-12-04 11:09Z)

The owner accepted the release candidate (f143b3a) and the ISSA, PSA and WSI initiatives as the foundation of the new fictional Wayfarer.
The accepted Track F / PROTOTYPE reference:

| Quantity | Value |
| --- | --- |
| Departure mass | 16,355.9 t |
| Dry mass | 5,814.6 t |
| Loaded propellant | 10,541.3 t |
| Body length | 355.99 m |
| Overall hardware envelope | about 390 x 90 x 90 m |
| Installed thrust | 21.8 MN |
| Maximum reference velocity | 0.016 c |
| Design occupancy | 12 |

Declared canon deviations and scientific limitations are kept.

Gate decisions:
- **T1-B and FT-11:** the fictional production reference, with their requirements, assumptions, degraded modes and the T1-A fallback.
- **MAT2:** a future development candidate. The latest PSA re-closure supersedes the older 226 t / 610 t estimates in the handover;
  the historical studies are kept.
- **R9:** accepted. The 72 h survival requirement and the common modes are kept, and no guaranteed crew survival is claimed after
  hub-spine destruction. The collar string stays a future alternative. IVA suits and casualty transfer continue independently.
- **Viewer:** 11.76 MB accepted under the 12 MB budget. A separate future GFX initiative is registered (TODO W, GFX-9).
- **Bounded corrections at the gate:**
  - browser renderer memory (section 10);
  - P28 accommodation, the PSA record and P21b (section 6);
  - study dependency tracking (section 8).
- **Not started:** WSI-1.2 and the propulsion redesign.

## 1. Owner decisions implemented

| Decision | Owner 2026-12-04 | Implemented as |
| --- | --- | --- |
| L1 length | APPROVED | DEV-12 kept and marked approved (`data/architecture/deviations.toml`); dimensions in section 2 |
| T1 LOW | T1-B APPROVED | farm insulation re-specified (section 3); ledger, bodies, spec `fuel_storage.mli` / `cooling`, register FT-11 |
| M1 MAT2 | development candidate only | record in section 4; WSI-1.1 keeps the WSI-1.0 materials (CFRP-HM rails, Al-Li, Ti) |
| R9-OD1 | APPROVED (also on the PSA thread 05:46Z) | DC-5 is the one catastrophic class; R9-D sleeve 2.25 t and separation items 2-5 booked (section 5) |
| R9-OD2 | APPROVED | R9-A crush stops 2.5 t, compatibility checked (section 5) |
| R9-OD3 | CONDITIONAL | no collar string; hub common mode stays in the problem register; ring-local survival checked (section 5) |
| R9-OD4 | APPROVED as concept | IVA suit family defined, ring B escape route checked (section 5) |
| P13, P21b, P28 | records | section 6 |
| GFX viewer budget | optimise, no budget raise | section 7 |

## 2. Final WSI-1.1 configuration

| Quantity | Value | Note |
| --- | --- | --- |
| Departure mass | 16,355.9 t | 16,379.1 t converged, then T1-B -23.2 t (dry -8.5 t at the same delta-v) |
| Dry mass | 5,814.6 t | |
| Propellant | 10,334.4 t usable, 10,541.3 t loaded | residual reserve 206.9 t unchanged; vessel fill -0.14 % (vessels keep the converged volume) |
| End of mission | 6,021.5 t | |
| Thrust | 21.8 MN (unchanged) | departure 0.136 g, end 0.369 g; burns 36.9 / 28.7 / 22.4 / 17.4 d |
| Body length | 355.99 m | nozzle exit to shield face (`ship.length`) |
| Body + Lance | 367.99 m | DEV-12, approved working dimension |
| Overall hardware | 387.7 m | body + Lance + Vertex cluster to the engine backs (DEV-10, `vertex_cluster.check`) |
| Outermost hardware envelope | about 389.7 m x 90.0 m | runtime export: magnetic-nozzle structure at X -199.7 to the Lance tip at +190.0, radius 45.0 m (Brow rim). The plume visualisation reaching X -254 is illustrative, not hardware. Nothing deploys beyond this in flight |
| Occupancy | 12 | |
| Radiators | three physical blades (30/150/270) | S0 aft HOT section, LOW/WARM/HOT zones unchanged |
| Propellant architecture | T-A, 13 vessels | |
| Structure | PSA P4_WSI11i2_robust_byp, 1,764.3 t | verification record P4_WSI11i2h_byp@23b015f (section 2.1) |

### 2.1 Reconciliation (brief section 2)

- **Structure line and R3.** The 1,764.3 t is the PSA package structure line: FE members 1,664.5 t plus generic joints 99.8 t. It
  excludes the R3 explicit fittings. Those are a separate ledger row of +110 t ("PSA R3 explicit fittings over the generic joints").
  PSA and WSI agreed not to double-count them with the generic joints. With the other structure rows, the known structure is:

  | Row | Mass |
  | --- | --- |
  | Structure line (FE members + generic joints) | 1,764.3 t |
  | R3 explicit fittings | +110 t |
  | SH-01..10 hardening members | +27.7 t |
  | SH-03 shelter path | +10.4 t |
  | R9-A stops | +2.5 t |
  | R9-D sleeve | +2.25 t |
  | Casing and ring structures (non-FE) | 47.2 t |

- **Convergence.** The criterion is a departure step under 0.5 % between the WSI point and the PSA closure. The last step it2 → it3
  was +55 t (0.34 %), so it passes. T1-B then moves departure by -23.2 t (0.14 %), also under the criterion, so nothing is re-sized.
- **One configuration.** Vessel geometry and tank capacities come from the it3 point. The installed mass is the ledger (sum of rows =
  departure within 0.03 t; bodies + structure = departure within 1 t, test_architecture). The structure is the it2 closure promoted
  with it3.
- **PSA correction (23b015f).** The hardened re-closure P4_WSI11i2h_byp is 1,756.5 t with SH members inside (lambda 2.97-3.19, f1
  0.106/0.158 Hz). It needs collar:18-20 at 1.5 x radius (+2.2 t) for the SH-03 lateral mode.
  - The booked line (1,764.3 + 27.7 + 10.4) bounds it by about 33 t.
  - Production draws the it2 sections and carries SH-03 as a mass row. The collar fix and the hardened sizes enter production with the
    next structure promotion (TODO A).

## 3. T1-B thermal and insulation assessment

Script `wsi/t1b.py` → `results/wsi11/t1b.json`; applied by `wsi/t1b_apply.py`.

**Model.** The cryogenic load has two stages:

- a 20 K shield round all 13 vessels;
- a 3 K stage on the six helium-3 vessels.

Each stage's lift is heat leak plus a small nuclear term. One third of the leak is support conduction (support factor 1.5), which no
blanket reduces. Rejection into LOW is input + lift, and input = lift x 60 W/W at 20 K or x 1,500 W/W at 3 K. So an ingress cut reaches
LOW multiplied by its stage's (W/W + 1), and the nuclear term and the 0.3 MW avionics do not shrink.

**A uniform 13 % ingress cut is not enough.** It leaves the one-loop-lost case 19 kW short.

**Design.**

- 20 K blanket: 40 conventional MLI layers (1.8 kg/m²) become 50 IMLI-class layers (1.5 kg/m²). The 20 K leak falls to x 0.867.
- 3 K stage: a 10-layer inner blanket between the shield and each helium-3 vessel, plus support intercepts at the shield. The 3 K leak
  falls to x 0.694.
- Total heat ingress falls 13.9 %.

| | Before | After |
| --- | --- | --- |
| Leak into 20 K / 3 K stages | 12,501 W / 404 W | 10,835 W / 281 W |
| Cryocooler electrical input (L2 bus) | 1,471 kW | 1,186 kW (-285 kW) |
| LOW rejection from the coolers | 1,484 kW | 1,197 kW (-19.3 %) |
| Both loops, nominal margin | +62 kW | +349 kW |
| One LOW loop lost, nominal margin | **-197 kW** | **+90 kW** (5.7 % of the one-loop capacity) |
| Both loops, full 125 % recovery | -309 kW | +50 kW (fits) |
| One loop lost, recovery | coolers capped, no surge | 7.5 % surge: re-cool at 30 % of the full rate, no boil-off |
| Helium-3 hold, both heads of a station lost (0.1 % of the vessel boiled) | 1.0 d | 1.5 d |
| Helium-3 hold, one head lost (station at 62.5 %) | 2.8 d | 3.9 d |
| Hydrogen / deuterium hold, both heads lost | 4.4 / 5.0 d | 5.1 / 5.8 d |

**Mass.**

| Item | Change |
| --- | --- |
| 20 K blanket | -15.4 t |
| 3 K inner blanket | +8.1 t |
| Support intercepts (0.5 t per helium-3 vessel) | +3.0 t |
| Cooler heads, re-sized at 0.012 t/kW installed | -4.3 t |
| **Net** | **-8.5 t dry** |

At the same delta-v the departure falls 23.2 t and the usable propellant falls 14.7 t.

**Volume and installation.**

- The blanket grows from 16 to 20 mm, and the inner blanket adds 4 mm. The vessel envelope grows 8 mm radially. That takes 16 mm of the
  1.0 m inter-vessel access gap. It is not drawn: it is below the proxy geometry's resolution.
- The blankets are made as quilted IMLI panels. They are laid over the shell before the 20 K shield, with seams staggered and support
  penetrations booted.

**Degraded-mode requirements** (recorded, not only a nominal zero):

- One LOW loop lost: at least 5 % of the one-loop capacity in hand (met, 5.7 %).
- Both loops: the full 125 % re-cool fits (met).
- One loop lost: re-cool at the reduced rate (30 %), with no boil-off.
- A head swap (ORU) inside the helium-3 hold time: 1.5 days with both heads of a station lost.

**Register.** FT-11 (IMLI-class insulation at scale). If the areal mass is not reached, the insulation weighs 33.9 t more. If the
per-layer performance is not reached, the +90 kW margin goes first and T1-A is the fallback.

## 4. MAT2 material-development record

Source: PSA REPORT_PHASE4 IV.1 and IV.6 and the complete-mass table (PSA branch 23b015f). MAT2 is **not** in WSI-1.1. WSI-1.1 keeps the
WSI-1.0 materials (CFRP-HM rails, Al-Li 2195 frames, deck, collar and keel, Ti-6Al-4V hub and fittings).

- **Members that change.** CFRP-HM replaces Al-Li in the common thrust deck (399 → 248 t on WSI-1.0), the farm collar (130 → 97 t)
  and the keel. The rails are CFRP-HM already.
  - Frames and the bypass-zone diagonals, frames and modframes stay Al-Li 2195. The 6061/5083 zone alloys gave +308.6 t and were
    dropped.
  - About 500 t of CFRP-HM is needed, about 300 t of it HM fibre.
- **Laminate.** PAN HM fibre (M55J/M60J class, fibre modulus 540-590 GPa) in a cyanate-ester matrix (Tg about 250 °C).
  - PSA allowable: a 70 % 0° tube at E 260 GPa and Fc 450 MPa (B-basis assumption).
  - Coupon UD compression is only 0.8-0.9 GPa.
- **Joints.** Hybrid bonded and bolted stepped Ti sleeves. Ti is chosen because it has no galvanic issue with carbon. The CTE shear is
  20.8 MPa (IV.2). The explicit-fitting correction (+110-147 t) applies equally to both material sets.
- **Compression and buckling.**
  - The members are stiffness-sized: f1 is 37 % higher (0.138 vs 0.106 Hz on byp4), and lambda is 2.78 vs 2.84.
  - Damage tolerance is equal or better: 46-event sweep 17 N / 17 R / 9 C / 1 shutdown-only / 2 CAT.
  - If B-basis compression falls below about 350 MPa, the rails lose about 20 % of their strength margin, and mass grows under 5 %.
- **Thermal.** The CTE is about -0.5e-6/K, against 22e-6/K for Al-Li. That removes the rail/deck mismatch (SC-08). The remaining CTE
  interfaces are the Ti/Al nodes and the tank skirts, which already slide. T_max 400 K is respected inside the casing (250-330 K).
- **Radiation.** Organic matrices degrade at about 1e7-1e8 Gy. The cage sits behind the shadow shield, but the dose budget from the
  shield owner is OPEN. Outboard members get an Al/polyethylene skin.
- **Manufacturing.**
  - Automated fibre placement with out-of-autoclave cure of 4 m x r 0.58 m rail cassettes is within today's process size.
  - HM fibre is a niche product (10²-10³ t/yr). It must be imported from Earth (Track R), or made on a lunar-orbit HM line from imported
    precursor (an industrial delta, not a property delta).
  - The allowables need a coupon → element → cassette test sequence.
- **Fictional advancement needed.** None for closure. MAT2 needs only qualification and supply.
- **Mass (historical, WSI-1.0).**
  - Complete known structure: about 1,484 t vs about 1,710 t (-226 t), giving about -610 t departure at the 2.69 ratio.
  - Superseded for the handover by the WSI-1.1 re-closure below (owner gate 2026-12-04); kept as the study history.
- **WSI-1.1 re-closure (PSA b17226d, after the owner's Phase IV close at 06:57Z).** P4_MAT2_WSI11h_byp@56bcb3c on the it3 handoff
  (sha 303557920b7d): members 1,341.6 t (SH family inside) + joints 110.1 t = 1,451.7 t; lambda 2.81-3.10, f1 0.129 / 0.189 Hz,
  bypass lambda_dmg 1.85 / 1.52 / 1.64, all five checks pass. The SH-03 collar mode needs collar:18-20 at radius x2.0 (+2.3 t).
  - Like for like against the hardened current-material record (1,756.5 t): -304.8 t structure (deck 242 vs 432 t, collar 188 vs 275,
    rail 154 vs 180, keel 25 vs 37), about -820 t departure at first order.
  - Not re-run on MAT2: the 46-event damage sweep and the R9 slide travel. The 500 t of unqualified imported HM CFRP is unchanged.
  - Not taken into WSI-1.1 (owner M1, confirmed at the release gate: approved as a future development candidate).
- **Next step.** MAT2 is evaluated with the future propulsion architecture and its revised structural thrust requirements, inside the
  Fiji Drive initiative (section 11). It needs a WSI re-convergence, and the remaining damage sweep and slide-travel verifications.

## 5. R9 damage tolerance

**Adopted damage classes** (`r9/R9_ASSESSMENT.md`, PSA event sweep on the WSI-1.1 structure):

| Class | Definition | Category | Outcome |
| --- | --- | --- | --- |
| EF | equipment failure (a head, pump, breaker, valve) | equipment failure | redundancy and isolation inside the system (SEP-02, two heads per cryo station, two LOW loops) |
| DC-1 | single spine member or connection | localized structural damage | NOMINAL |
| DC-2 | trunk breach or fire, no spine cut | localized pressure breach | three segments sealed (SEP-01); both rings and the refuge reachable |
| DC-3 | S-AFT full local severance, on-axis sphere <= 4.5 m | controlled degradation | NOMINAL with the R9-A stops (residual lambda 2.31-2.44); safe shutdown, coast |
| DC-4 | spine + rail pair + frame (S4 track) | controlled degradation | NOMINAL with stops |
| SO | events whose outcome is a safe shutdown without continued thrust | shutdown-only | the drive stops, coast survival (0 such events on the WSI-1.1 sweep; 1 on MAT2) |
| DC-5 | S-HUB spine cut, X 93.6-107.65 | **catastrophic, accepted residual risk (R9-OD1)** | rings on local stores 72 h, refuge 72 h, survival comms; no structural survival claimed |
| DC-6 | multi-path destruction | outside every closed case | not assessed |

R9-OD1 does not waive anything for DC-1 to DC-4 or for pressure breaches. Those keep their requirements.

**R9-A crush stops (R9-OD2).**

| Check | Result |
| --- | --- |
| Mass | 144 units at the sliding ties, 2.5 t, in the ledger (spine row) |
| Interface | a crushable stop on the spine collar facing each tie slide; the gap is the local travel envelope; no rate lock |
| Normal loading | the gap (0.30 m) exceeds the worst combined travel, so the stops carry no load in ordinary operation and do not restrain the spine |
| Worst combined travel | 240 mm: controlled thermal 161 mm + PSA FE 54 mm (i2) + manufacturing and assembly tolerance 25 mm |
| Margin | 60 mm |
| Thermal expansion | the spine is held in its controlled band (spine thermal owner), so the gap can be set to the travel envelope |
| Sliding interfaces | the 0.60 m slide stays the free stroke; the stops act only beyond 0.30 m |
| Damage response | engagement 502 kN total (about 11 kN per tie) in the PSA transient; the safe shutdown ends the load |

Requirement: crush-stroke energy absorption of at least the 502 kN x travel case at every station (PROTOTYPE, PSA sizing).

**Ring-local survival (R9-OD3).** No collar string. Per ring, for 72 h with 12 crew:

| Need | Provision |
| --- | --- |
| Emergency power | 138 kWh store against the 1,632 W survival load |
| Life support | ring air train at the survival level; cache of 30 kg O2, 48 kg LiOH, 90 kg water, 22 kg food |
| Pressure isolation | sector hatches and fluid-coupling isolation valves at both manifolds |
| Communications | survival radio and ring safety computer |
| Water and consumables | in the cache above |
| Thermal | the ring soaks its heat in 80 t of rotating water (+2.3 K over 72 h) |

The refuge has its own 72 kWh store. The common modes stay in the problem register, and no independence is claimed:

- the S-HUB spine cut;
- all generation aft;
- one power coupling per ring;
- one crew port per ring;
- the refuge, forward manifold and ring-B coupling within 2.5 m of each other;
- ring heat through the hub coolant;
- one A26 survival mast.

The collar-routed power and data string stays the future resilience alternative. It needs a collar-node redesign.

**IVA suit family and ring B egress (R9-OD4).**

- **Family.** IVA_SUITED: a soft emergency pressure suit with an integrated hood, no PLSS backpack, and an umbilical or bottle breathing
  supply. It is a separate family from the EVA suits, and an IVA suit is never qualified for external work.
- **Functions:**
  - ordinary internal operations where a pressure hazard exists;
  - emergency depressurization;
  - a breathing supply of at least 60 min on its own bottle;
  - bounded vacuum exposure of at least 60 min in an unlit interior at cabin-wall temperature, with passive thermal only;
  - transfer and egress, including equalizing across hatches.
- **Ring B route** (production `human_entry.route`):
  - ring B sector deck → crew tube (24.1 m) → vestibule (2.1-5.2 m) → trunk to the refuge (about 6 m + 6.8 m): about 44 m.
  - Bottlenecks: the ring B spine port, necks and refuge port (0.90 m), the drum chamber crawl (1.10 m), the trunk hatches (1.10 m clear)
    and the trunk (1.6 m).
  - Requirement: the IVA_SUITED passage circle (arms along the body) is at most 0.80 m, which leaves at least 0.10 m at the 0.90 m
    port. The largest EVA_SUITED body (0.909 m on the owner's torso circle) stays blocked there.
  - Transfer time, first order: about 4 min of climbing and translation at 0.2 m/s, plus up to four hatch equalizations of about
    2 min each, so 12-15 min. That is inside the 60 min breathing and vacuum requirements by a factor of 4.
- **Cache.** 12 suits per ring, already booked in the separation cache (120 kg).
- **Registered for human-systems development.** The suit pattern and sizing for the 12 crew, glove dexterity for hatch work, a casualty
  transfer through the 0.90 m port (RESCUE is blocked there for both suit families), and the suit's leak rate and donning time (target
  under 2 min).

## 6. Remaining engineering items

- **WSI-P13 bulkhead.** The three-layer bulkhead stays the provisional Track F architecture.
  - Bounded result: layers at 1,347-1,573 / 1,244-1,454 / 993-1,167 K, passing up to +4.31 MW into L2 (+9.3 % of its load).
  - Layers 2 and 3 exceed their materials' ratings, so refractory layers are a requirement.
  - The coupled radiative equilibrium with the V-groove venting and the material temperatures stay OPEN under Track R
    (`lab/studies/graded-thermal-blade`).
- **WSI-P21b plume photons.** The 784 ppm is a conditional constraint, not evidence that the drive meets it.

  | Element | Value |
  | --- | --- |
  | Power basis | the jet power, 209.3 TW (21.8 MN at the operating exhaust velocity) |
  | Source geometry | a 100 m plume of radius 3 m aft of the nozzles |
  | Spectrum | treated as grey, all absorbed (bounding) |
  | Receiving surface | the S0 aft HOT sheets (X -133.25..-111.6, r 6.9-37.4 m, 3,962 m²), view-factor bound 0.0045 |
  | Absorbed load | 2.0 MW per ppm of jet power radiated; at 784 ppm it cancels the 1.54 GW S0 burn credit |

  **Reconciliation (owner gate).** The owner noted that 209.3 TW x 0.0045 gives about 0.94 MW per ppm, not 2 MW.
  - The 0.0045 is the view factor from a sheet face to the plume.
  - The share of the plume's emission that lands on the sheets is the reverse factor. By reciprocity it is A_sheets x F_sheet→plume /
    A_plume = 3,962 x 0.00447 / 1,885 = 0.94 %. That is 2.10 times the sheet-side factor, because the six sheet faces have more area
    than the 3 m x 100 m plume surface.
  - So 2.0 MW per ppm is the consistent value. No further geometry, surface or absorption factor enters: absorptivity is 1 and grey
    (bounding).
  - It is still an upper bound. The 2-D factor ignores that the plume starts about 70 m aft of S0's aft end, so the real share is far
    lower. The conservative 784 ppm stays.
  - Recorded in `results/wsi11/p21b.json` (`plume.reconciliation`).

  - Uncertainty: the plume photon share of the Track F drive is OPEN (Vertex 1.5 asks for under 0.59 % of yield).
  - The view factor is a bound, and the spectrum and absorptivity are not modelled.
  - Handed to the Fiji Drive initiative.
- **WSI-P28 end-wall collar.**
  - Geometry check: the hub trays (r 0.985-1.05) cross the vestibule end walls and seal guards (r 0.975-1.975). The vestibule turns with
    the drum when it synchronizes, so the sleeves cannot sit in it.
  - Requirement: a stationary collar on the spine (r 0.975-1.07), carrying the tray sleeves, with the drum's rotary seals at r >= 1.07.
  - Crew clearance: the walk round the vestibule at r 1.45 keeps 0.03 m above the collar's outer radius.
  - The axial thermal travel at the collar is in `interfaces.json`.
  - Modelling defect fixed: the clash register CL-12 called the sleeves "stationary on stationary", which they are not. It now names
    the collar and WSI-P28.
  - **Accommodation (owner gate, `wsi/p28.py` → `results/wsi11/p28.json`).** The collar is stationary on the spine, r 0.975-1.07.
    It spans each vestibule from secondary seal plane to secondary seal plane: ring A x 60.46-62.76, ring B x 67.16-68.76. Its two end
    flanges carry the 12 tray sleeves. The rotating drum (end walls, guard rings, chamber shell) starts at r 1.07, where its primary and
    secondary rotary seals run on the collar. Checked against the production geometry:

    | Check | Result |
    | --- | --- |
    | Trays inside the collar | radial margins 10 mm and 20 mm |
    | Spine crew port | inside the primary seal planes with 0.10 m axial margin; it passes through a collar opening |
    | Detoured trays bridging the opening | edges 0.157 m clear of the 0.70 m suited passage |
    | Suited walk | 0.03 m above the collar, with 0.855 m chamber depth for a 0.70 m suit |
    | Axial thermal travel | 2.8 mm (ring A) and 1.9 mm (ring B) |
    | Trays and collar | move together (both on the spine) |

  - **Development limitation.** The collar is not drawn. Drawing it splits the rotating vestibule's inner wall at r 1.07, which moves
    the spine-port faces, the human-entry chamber, the rotation screens and the drum seal stack of the human-entry pack. That is
    vestibule detail work. CL-12 marks the place.
  - No structural, pressure-boundary or seal qualification is claimed.
- **PSA structural record vs production geometry (owner gate).**
  - **Drawn:** production draws the PSA it2 sections with the SH-01..10 hardening geometry (re-points, keep-outs, station frame SH-08,
    panel splits; `structure_hardening.toml`).
  - **Not drawn:** the re-closed hardened member sizes of P4_WSI11i2h_byp@23b015f. Collar groups 18-20 are at their it2 radius, not
    1.5 x.
  - **What follows:** as drawn, the SH-03 lateral collar mode is the PSA's lambda 1.19 case. Lambda 2.97-3.19 holds only for the
    verified record with the collar fix. The booked mass (1,764.3 + 27.7 + 10.4 t) bounds that record by about 33 t, but booking the
    mass does not implement the modification.
  - **Why it is not drawn now:** it means importing the PSA member sizing of all 5,591 members, re-mapping the hardening member indices
    and re-closing the bodies, which is a structure promotion.
  - **Limitation:** recorded as a development limitation (TODO A) for the next structure promotion.

## 7. Viewer optimisation (GFX)

Owner rule: at most 12.00 MB without a budget raise. Result: **11.76 MB** (verify-site), down from 12.89 MB. Measured on the same view and
machine, evidence class SW (Chromium + SwiftShader, 1280 x 800; frame times relative only): `references/evidence/gfx_viewer_wsi11.json`.

| | Before (042d938) | After (RC) |
| --- | --- | --- |
| Viewer download (verify-site) | 12.89 MB | 11.76 MB |
| Transferred on load | 12.91 MB | 11.79 MB |
| GLB / its JSON chunk | 11.05 / 3.09 MB | 10.12 / 2.29 MB |
| Mesh objects / triangles | 5,845 / 1.76 M | unchanged |
| Draw calls / geometries / programs | 5,829 / 3,774 / 10 | unchanged |
| Ready (median of 6) | 2.97 s | 3.06 s (within spread) |
| Frame mean / p95 (SW) | 227 / 807 ms | 231 / 852 ms (within spread) |
| JS heap after GC | 103.6 MB | 112.1 MB; the same build reads 103.4 or 111.4 MB in alternate loads, so not attributed |

- **Changes:**
  - the glTF JSON is slimmed losslessly: shortest float32 numbers, and node extras, mesh names and the default mode dropped (-0.81 MB);
  - `nodes.json` is packed as a status table plus indices, and the viewer unpacks it to the same records (-0.19 MB);
  - 9-bit Draco normals on the browser copy only (-0.13 MB).
- **Rejected after measurement:** Draco compression levels 5, 7 and 10 (all larger), and 8-bit normals (smaller, but not needed).
- **Visual:** 10 of 432,000 model-area pixels differ by more than 30/765 in the whole-ship view; no visible change.
- **Kept:** silhouette, radiators, visibility controls, interior, cutaways, IDs and interaction (web_check main).
- **Not done:** no merging, LOD or instancing.
- **Headroom:** 0.24 MB is left. The next geometry growth needs meshopt, position quantization or selective loading first (TODO W 7A).

## 8. Problem register (changes in this closeout)

| ID | Change |
| --- | --- |
| WSI-1.1 owner decisions | closed (L1, T1-B, M1, R9-OD1..4) |
| T1 LOW deficit | closed by T1-B |
| WSI-P13 | open, Track R |
| WSI-P21b | open, handed to the Fiji Drive initiative |
| WSI-P28 | open requirement, clash text corrected |
| R9 common modes | kept |
| MAT2 | kept as a candidate |
| PSA hardened record | collar fix pending the next structure promotion |
| Lab staleness | closed at the gate: `src/wayfarer/study_inputs.py` fingerprints the operating-point inputs (parameters, every `data/architecture` file, the combining code); a lab result that records an older fingerprint stops the Engineering build (`tools/story.py`), regression test `tests/test_stale_operating_point.py` |

## 9. Final geometry and mass ledger

Geometry is unchanged from the accepted reference 042d938: the full pipeline's geometry diff against `baseline_wsi_1_1_cp3` is 0
changed, 0 added and 0 removed. T1-B changes mass, not drawn geometry. The 8 mm blanket growth is below proxy resolution, and the vessels
keep their converged volume. The runtime export's deployed envelope is 390.0 x 90.0 x 90.0 m (COAST, scene check).

The ledger closes at 16,355.9 t: rows = departure, and bodies + structure = departure (test_architecture). The assembly sequence books the
same ledger on its 28 steps:

| Item | Mass |
| --- | --- |
| Dry | 5,814 t |
| Loaded propellant | 10,541 t |
| **Departure** | **16,356 t** |

Every exported part is placed: 5,669 by selector, 176 by fallback, 0 unplaced. The four Vertex engines (153 parts) had been unplaced since
the cluster replaced the four-nozzle drive; they are now on the drive-core and nozzle steps.

## 10. Validation on the final candidate

All checks ran on the exact squash candidate, commit eb501b6 (2026-12-04), in the cloud container and on the GitHub runner (branch CI
run 47329752000, all jobs green, no deployment from a branch).

| Check | Result |
| --- | --- |
| Unit tests | 527 OK, 1 skipped (local and CI) |
| Full pipeline (run 20261204T120756Z) | PASS: spec, all tests, build, whole-ship inspection (all groups), fingerprint; geometry diff 0 against `baseline_wsi_1_1_cp3` |
| Deterministic regeneration | the rebuilt assets reproduce the accepted fingerprint (0 changed, 0 added, 0 removed, 0 links) |
| Mass and configuration | the assembly sequence books 5,814 t dry + 10,541 t propellant = 16,356 t, equal to the departure mass (closes) |
| Runtime export (Godot) | PASS, 14 checks |
| Both habitat walkthroughs | equivalence 2/2: the walk round both rings and back, and EVA Operations (44 checks), pass in the browser as natively |
| Website build | PASS with the play package and the native Linux build |
| Assembly coverage | 5,669 parts by selector, 176 by subsystem fallback, 0 unplaced |
| Viewer budget | 11.76 MB of 12.00 MB |
| Browser main | main-viewer 61/61; main-play 34/34 in three consecutive runs; CI main-viewer and main-play PASS |
| Touch walk | 8/8 |

- **Skipped unit test.** `test_route_import.test_the_written_import_is_current` skips in every cloud and CI run: it compares the route
  import with the Drive capture, which stays local by the publication rules. No other test or brief check was skipped.
- **`assembly validate` (detail-pack publication).** Not a release check, and it reports FAIL on `main` as well: several detail packs
  were never republished after October changes, or never published. Unchanged by WSI; tracked by the modules process.
- **Limits of this evidence.** Software validation only, not scientific or physical certification. Rendering is SwiftShader (software
  WebGL) in headless Chromium, so frame times are relative (SW class). No real GPU, no Firefox or Safari, and no real phone: the touch
  walk is an emulation. Native runs are Linux only.

### Browser renderer memory

The brief asked for a bounded investigation without raising the 200 MB budget and without retries or added delays.

**Method.** A probe (`memory_probe.py`) read the summed RSS of every renderer process before, during and after each experience:
viewer, Interior, Exterior and the start page between them. It used 30 s of settling at every step, 3 cycles per browser run and 3
complete runs. At the end of each cycle, a garbage collection plus a critical memory-pressure signal served as a diagnostic.

**Results.** Renderer RSS in MB:

| Reading | Run 1 | Run 2 | Run 3 |
| --- | --- | --- | --- |
| Start page | 399 | 394 | 397 |
| Start page after exterior, cycle 1 | 851 | 809 | 844 |
| After GC, cycle 1 | 306 | 326 | 302 |
| After GC, cycle 2 | 309 | 306 | 307 |
| After GC, cycle 3 | 328 | 330 | 341 |

**Findings.**
- **Nothing accumulates.** After a collection the renderer returns below its start-page level in every cycle of every run.
- **What exceeded the limit was unreclaimed garbage.** Without a collection, the start page after a Godot experience read up to
  450 MB above its start level. That memory is the left page's WebAssembly heap and WebGL objects, which V8 frees only when it next
  collects.
- **Why the old check was flaky.** The old check passed or failed depending on whether a collection happened to run within its
  30 s window. The number of spare renderer processes (2 to 6) moved its start reading as well.
- **Lifecycle.** Chrome keeps the same renderer process across same-site navigation. Teardown is correct: the shell's pagehide
  releases the WebGL context, and the viewer disposes its scene.

**The check now.** `web_check` forces one garbage collection, then reads (`HeapProfiler.collectGarbage`). It measures what the page
retains, not what V8 has yet to collect. The budget stays start + 200 MB, with no retry and no added wait.

**Three runs on eb501b6.** Start 585 MB. After the viewer 624-628, after the interior 454-456, after the exterior 482-484, after the
second viewer 466-468. All three pass, with at least 157 MB of margin. The GitHub runner (CI main-play) passed with start 761 and
522-800 after.

## 11a. Blender review model

`REVIEW_WSI_1_1.blend` is in the project files under `review/`. It was made at 042d938 and is still valid: the geometry diff is 0, and
every R9 zone and camera is unchanged. Its script is at 6067e91. Only mass and thermal numbers moved, and the file does not show them.

## 12. Release candidate and main readiness

| Item | State |
| --- | --- |
| Final candidate | eb501b6 on `claude/cloud/wayfarer-systems-integration` |
| Pre-release `main` (rollback point) | e4532dcf3fee4725f5da607938aa3901986fe051 |
| History | `main` is an ancestor of the candidate; nothing on `main` is missing from the branch |
| Development archive | 6067e91 (the full `work/` workspaces). ISSA 8b30b71 and PSA b17226d stay on their branches, and no branch is deleted |
| Deployment | `.github/workflows` deploys only from `main`, after the tests, build and browser checks |

The squash onto `main` is the deployment, and it waits for the owner's explicit authorization.

## 11. Propulsion handover (Fiji Drive initiative)

The released spacecraft is the starting point.

- **Mass growth.** It is about 18 % heavier than the 13,886 t of the original WSI-1.0 drive sizing. At 21.8 MN that gives 0.136 g at
  departure and 37-day first burns.
- **Questions for the initiative:**
  - acceleration capability and human acceleration limits (FORTRESS Human limits);
  - thrust;
  - fusion power and exhaust velocity;
  - energy-conversion efficiency;
  - the Fiji technology assumptions;
  - radiation and waste heat: the photon share against P21b's 784 ppm, and the Vertex 1.5 limit of 0.59 % of yield;
  - the structural thrust envelope (21.8 MN design load, PSA);
  - the propellant inventory;
  - mission duration;
  - the coupled whole-ship performance.
- **Sensitivities:**
  - MAT2 is the leading structural one. Latest PSA re-closure on WSI-1.1: -304.8 t structure against the hardened current-material record,
    about -820 t departure at first order, f1 0.129 / 0.189 Hz against 0.106 / 0.158 Hz. The damage sweep and R9 slide travel are not
    yet re-run on MAT2. This supersedes the older 226 t / 610 t estimates.
  - T1-B / FT-11.
- **Keep:** the 21.8 MN drive for the WSI-1.1 release, and 0.016 c as the maximum reference velocity.
