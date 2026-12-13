# Reconciled Wayfarer candidate: report (#79, DUST-8)

Status: CANDIDATE, lab variant, not canon. Nothing in `data/`, `src/`, the baseline, the technology register, the fiction deltas, Drive or
the interlocks changes; the predecessor entries are read, never edited. Every number is from `results/reconciled.json` (`reconcile.py`,
inputs hash in the file) and the review file's own checks (`results/clearances.json`, `results/leg_low_contact.json`). Dust counts are
ESTIMATEs on the extrapolated dust-impacts rules; structure is the #74 linear screen; heat is the #78 bounded screen. Zero protection credit
for any field, plume, curtain or fiction layer.

## Summary

- **One configuration.** The accepted candidate directions now stand on one ship: the closed Bow Shield with four EYE turrets and the stern
  Lance (#51), the Crown thrust girder at the released station and the rerouted collar legs (#57), and the Dust Protection System: Stern
  Shield, Shield Skirt, Engine Armour and Strike Net (#66). The review file `REVIEW_RWC.blend` opens on it (frame 2), with production on
  frame 1, the owner-gated items on frame 3 and the eight protection states on frames 10-80.
- **Five changes were forced, not chosen.** Each answers a retained constraint that the earlier pieces broke: collar:15-21 stiffened
  (the accepted leg reroute alone drops the stability margin to lambda 1.95, below the 21.77 MN rating; x1.10 gives 2.65), the Engine Armour
  inner edge moved from r 4.35 to 5.0 m (2,486 K against the 2,400 K ceiling; now 2,225 K), a C/SiC stern frame (CFRP at about 1,590 K),
  refractory stern sensors (PVDF melts near 450 K), and the EYE turret table that the accepted B3 rule needs (F1 latched forward in
  acceleration and coast; power loss ends stowed).
- **Mass: +234 to +303 t against the production ledger** (1.6 % of the 18,811 t departure at the drawn nominal). The Crown frame is most of
  it (+141 to +193 t over the 13.7 t cradle row it replaces); the Dust Protection System is 90.5 t; the closure -0.8 to +15.6 t. The #59 film
  disclosed at most 18 t. The single 0.016 c leg still closes (about +104 t of propellant of 10,542 t on board); the four-burn return, already
  short at 0.0157 c, falls to about 0.0153 c.
- **Structure and heat.** At the verified 21.77 MN the reconciled frame screens: hull utilisation 0.885, lambda 2.65, f1 0.067 Hz (below
  target, gate G3). The Stern Shield absorbs 1.07 GW in Track F and relays 90 MW onto the HOT blades; neither is in a ledger. No passive stern
  survives an FT-13 curtain loss (0.5-2.4 ms to the ceiling).
- **Not solved, named.** Bow first beyond the 2 m stand-off (6,714 expected critical events per reference leg), the four exhaust bores (1.01),
  inbound and HIGH-dust legs, the plume radiation and wing requirements, the Crown qualification gates and the observation gaps. No piece
  delivered the independent emergency observation that B3 asks for.
- **Presentation.** The Dust Protection System page and the cinematic film are stale in named places; the update path is bounded (a text
  revision; a re-render of 9 of 13 film shots, 1,896 frames, only after the owner decisions below). Owner decisions U1-U9 in section 13.

![Whole ship](figures/rwc_whole_ship.png)

## 1. Pinned sources

| Record | Entry | Pin |
| --- | --- | --- |
| #51 Bow Shield closure | `lab/variants/brow-eye-closure` | inputs `acf6d7262a930491` |
| #57 habitat and Crown bracing | `lab/variants/habitat-crown-bracing` | inputs `4b7f181340080b31` |
| #66 Dust Protection System candidate | `lab/variants/whole-ship-dust-protection` | inputs `f14e305bf64a351b` |
| #74 Crown structural re-verification | `lab/studies/crown-structural-reverification` | merged 3da3404 (results read as committed) |
| #78 engine survivability and thermal interfaces | `lab/studies/dust-protection-engine-thermal` | inputs `e228e817fe626fba` |
| DPA-4 replay, #59 cinematic edition | `lab/studies/mission-replay` | inputs `d9f05f0d9d3053e4`; film provenance JSON |
| #67 page, #77 names | `tools/story_protection.py`, `web/engineering/protection.js` | main 5139a6a |

`reconcile.py` stops if any pinned inputs hash has moved. The review builder runs the #66 builder unchanged in the same process; its
clearance record came out byte for byte identical to the committed one, so every #51, #57 and #66 part in the file is what those entries drew.

## 2. Applied changes

| ID | Change | Basis | Source |
| --- | --- | --- | --- |
| A1 | Bow Shield closure, four EYE turrets, stern Lance | B1, B4 accepted | #51 |
| A2 | Crown girder, A-frames, flank struts at the released station (C) | H1, H3 accepted; #74 evidence | #57 |
| A3 | Twelve ring-side collar:14 legs on the x 55.51 nodes | H2 accepted (legs) | #57 |
| A4 | Collar:15-21 member radius x1.10 (x1.05 is the floor), not drawn | forced: A3 alone gives lambda 1.95, robust limit 19.3 MN < 21.77 MN | #74 |
| A5 | Stern Shield, Shield Skirt, Engine Armour, Strike Net (C37K) | W1-W3, W5 accepted | #66 |
| A6 | Engine Armour inner edge r 4.35 to 5.0 m; the band joins the Crown-face facing (3.68 t moved, mass neutral) | forced: 2,486 K over the 2,400 K ceiling | #78 R1 part |
| A7 | Stern Shield frame and edge frames in C/SiC, sliding joints, flexure posts (+1.67 t) | forced: CFRP limit about 450 K, frame about 1,590 K | #78 R1 part |
| A8 | Refractory Strike Net class on the stern and Engine Armour (mass neutral) | forced: PVDF melts near 450 K | #78 R1 part |
| A9 | Turret table: F1 FORWARD latched, lid closed, in acceleration and coast; power loss to STOWED | B3 accepted; #66 kept every turret stowed | #78 T5 proposal |

A6-A9 are the parts of #78's R1 and T5 that a retained constraint or an accepted direction forces. T1 and T5 remain the owner's to confirm
(U2, U3); nothing beyond them is taken from R1.

## 3. Pending (owner-gated, frame 3 only, outside the ledger)

| ID | Item | Mass | Why not applied |
| --- | --- | --- | --- |
| P1 | Two-foil refractory shield between each Engine Armour ring and its L4 cryostat | 0.9 t | T1 unanswered; matters only if plume light heats the band behind L4 (E2 OPEN) |
| P2 | Injector-ring guard (r 1.95-2.64 m, twelve injector ports) | 1.37 t | T4 unanswered; removes 0.40 of the 1.01 bore residual; throat contact OPEN |
| P3 | LOW radiator tabs 16.44 m forward over the farm (430 m² kept) | 0 | H2 condition: WSI thermal check open (deficit 11.5-52.3 kW against a 0 W one-loop-lost margin) |

## 4. Mass ledger and mission

Against the production ledger (FDA S2, 18,811 t departure):

| Item | Low (t) | High (t) | Class |
| --- | --- | --- | --- |
| Bow Shield closure, turrets, stern Lance (#51) | -0.83 | 15.58 | CANDIDATE band; OPEN removals only lower it |
| Crown frame over the FDA cradle row (#74, C) | 140.75 | 192.52 | THEORY: 154.5 t free radius to 206.2 t drawn radii, less the 13.7 t cradle row |
| Collar-leg reroute (#57) | 2.5 | 2.5 | ESTIMATE |
| Collar:15-21 stiffening (#74) | 0.90 | 1.81 | THEORY |
| Dust Protection System, #66 + forced #78 items | 90.46 | 90.46 | ESTIMATE: 88.79 + 1.67 |
| **Applied** | **233.8** | **302.9** | drawn nominal 302.9 t (drawn radii, x1.10) |
| Pending P1-P3 | | +2.3 | not in the candidate |

| Mission (linear, ESTIMATE) | Production | Reconciled nominal |
| --- | --- | --- |
| Departure share | | 1.6 % |
| Single 0.016 c leg propellant (same burn profile) | 6,439 t | 6,543 t of 10,542 t on board: closes |
| Four-burn return at the released tanks (#23 trade) | 0.0157 c (does not close) | about 0.0153 c |

The single-leg burns lengthen with the mass at the capped thrust; DPA-4 is not re-run here (adoption step 5). Three earlier figures
disagreed: the #59 film disclosed at most 18 t (closure band plus 2.64 t of girder at the #57 screen); the #66 shield sat outside that
disclosure; #74 moved the Crown from a 13.7 t ledger row to a 154-206 t titanium frame. The Crown term decides the total (U5). If a
FICTIONAL frame class were adopted with the FDA divisor 3, the nominal would fall to about 165 t (0.0155 c four-burn); the PSA sizing is
shell-buckling governed, so that divisor would also need a stiffness advance, and only a protected register change can make it.

## 5. Structure at 21.77 MN

| Run (#74, FDA S2, #66 loads on) | Crown (t) | Hull u | Lambda | Robust limit (MN) | f1 (Hz) |
| --- | --- | --- | --- | --- | --- |
| PSA control, rigid district | | 0.931 | 3.81 | 37.7 | 0.091 |
| B released frame | 161.4 | 0.887 | 3.83 | 37.9 | 0.068 |
| C candidate, released legs | 206.2 | 0.885 | 3.84 | 38.0 | 0.067 |
| C candidate, legs rerouted (A3 alone) | 206.2 | 0.885 | **1.95** | **19.3** | 0.067 |
| **Reconciled: C, legs rerouted, collar:15-21 x1.10** | 206.2 | 0.885 | **2.65** | **26.2** | 0.067 |

The reconciled frame holds the rating in the screen; it is not qualified. Gates: G1 engine-out isolation transient, G2 single-member
fail-safety, G3 first mode (the FDA snapshot's engine radius), G4 the LOW tab thermal check, then joints, fittings, thermal stress and
fatigue. #74 carried the #66 masses; the forced +1.67 t C/SiC frame (0.1 % of the 1,860 t structure) is not in its model.

## 6. Thermal and power

| Quantity | #66 | Reconciled |
| --- | --- | --- |
| HOT blade view blocked / net rejection lost | 1.45 % / 1.34 % | unchanged |
| Stern Shield, Track F (FT-13 curtain working) | 1.07 GW absorbed, 1,257-1,590 K | unchanged; frame now C/SiC |
| Relayed onto the HOT blades | 90 MW | unchanged; not booked |
| Hottest Engine Armour band | 2,486 K | 2,225 K |
| WIDE plume margin to the armour edge | 7.4 deg | 18.6 deg |
| Curtain loss (Track R until the 1.4 s trip) | 0.5-2.4 ms to 2,400 K | unchanged: no passive stern survives |
| Plume requirements | | radiated at most 2.3e-5, wings beyond the edge at most about 1e-6 of the jet power (E2, E3) |
| Power | 0 W passive; Strike Net about 35 W | unchanged |

The radiator area is unchanged; the LOW tabs stay where production has them (P3).

## 7. Interfaces and clearances

New parts in the review file against the built ship (BVH, frame 2; `results/clearances.json`):

| Group | Smallest | Nearest | Reading |
| --- | --- | --- | --- |
| Engine Armour plates and facing (A6) | 0.031 m | DFC fuel feed at the facing | as #66: insulated pass-throughs at detail stage |
| Collar legs (A3) | 0.0 m | LOW zone front cell | see below |
| Pending foil and injector guard (P1, P2) | 0.001 m | DFC fuel feed | the guard needs the twelve injector ports |

The rerouted legs meet the LOW blade front where their heads join the collar node in the blade plane. Measured per leg
(`leg_contact.py`, `results/leg_low_contact.json`), the member envelope overlaps the front cell by 0.76 m rerouted and 0.56-0.68 m released:
production already has this interface, and the reroute keeps it in the same place. #57's record shows no contact there (X9); the blade-root
detail is OPEN. Everything else holds as recorded: engine ports (11.94 m against the 11.44 m envelope; C/SiC growth moves the port centres
0.103 m against 0.5 m), Lance port, Shield Skirt aft of the turret swing (6.9 m), turret sweep (0.888 m), ring-A side (0.94 to 1.60 m),
the 390 m envelope (Lance deployed tip at x -200.0).

## 8. Maintenance access

- Stern Shield: one lift per segment; cools to 600 K about 6 s after cut-off; drones and EVA after the engines stop and the HOT blades no
  longer load it. The Crown hub is reached by lifting two HUB segments.
- Engine Armour: cools in about 15 min; leaves aft with each engine, so the engine removal path is unchanged.
- Shield Skirt: from the Bow Shield service routes. Turret heads: the EVA drone at the cradle (B4); the H02 window-cartridge path goes with
  the wells.
- Collar-leg feet: on the existing x 55.51 node fittings, straddling the hull rail and the Bus1/Bus2 runs.

## 9. Observation and protection states

| State | Leads | Turrets (reconciled) | Uncovered | Residual risk |
| --- | --- | --- | --- | --- |
| Stowed | nothing (docking speeds) | all stowed | none | |
| Acceleration | Bow Shield | **F1 forward, latched, lid closed** | GAP-BOW 6,714 | |
| Coast | Bow Shield | **F1 forward, latched, lid closed** | GAP-BOW | |
| Survey | Bow Shield | F1 forward, lid open (budgeted window) | GAP-BOW | |
| Flip | side, then stern | F1/F2 off-axis at the end, lids closed | bores 1.01, stern 0.1 budget, side 0.35 | blind 300 s; E1 |
| Braking | Stern Shield, Engine Armour, bores | F1/F2 off-axis, lids open | bores, stern budget | E1 |
| Engine out | as braking | as braking | as braking | E1 |
| Power loss | as braking | **all stowed, lids closed** | bores, stern budget | blind until power returns; E1 |

Observation: the turrets are primary (B3); the Strike Net counts impacts and is never a view (W5). The independent emergency observation
B3 asks for does not exist yet. Stated as a requirement, not a design: it works with every turret stowed and without ship power, sees the
leading hemisphere, and shares no optics with the turrets. The fiction overlay (frames 110-180) is unchanged from #66: dashed, zero credit.

![States](figures/rwc_states.png)

## 10. Conflicts found, and how they are carried

| ID | Between | Finding | Handling |
| --- | --- | --- | --- |
| X1 | #57 H2 vs #74 | reroute alone: lambda 1.95, limit 19.3 MN | A4 forced companion; U4 |
| X2 | #66 W3 vs the ceiling | Engine Armour inner band 2,486 K | A6; U2 |
| X3 | #66 materials vs #78 | CFRP frame, PVDF tiles out of range | A7, A8; U2 |
| X4 | #66 states vs B3 | turrets stowed in acceleration and coast; power-loss snapshot mislabelled | A9; U3 |
| X5 | FDA ledger vs #57/#74 | 13.7 t cradle row vs a 154-206 t frame | both carried; U5 |
| X6 | #59 disclosure vs this ledger | 18 t (0.10 %) vs about 303 t (1.6 %) | disclosed; U8 |
| X7 | #59, #67 vs the reconciled state | stale geometry, names, counts, poses | section 12; U8 |
| X8 | B3 condition vs every piece | no independent emergency observation | named requirement; U7 |
| X9 | #57 clearance record vs this file | leg heads overlap the LOW blade front, released and rerouted | existing interface; detail OPEN |

## 11. Residual risks

| ID | Risk | Value | Class |
| --- | --- | --- | --- |
| R1 | Bow Shield beyond its 2 m stand-off, bow first | 6,714 per reference leg | ESTIMATE, OPEN |
| R2 | Exhaust bores (end plugs 0.61, injector rings 0.40) | 1.01 per reference leg | ESTIMATE, named |
| R3 | HIGH dust, inbound braking, short legs | stern 27 + 212 inbound (NOMINAL) | ESTIMATE; mission rule K3 only |
| R4 | E1 curtain loss | inner Stern Shield and Engine Armour consumable | THEORY, OPEN |
| R5 | E2, E3 plume radiation and wings | requirements without data | OPEN |
| R6 | Crown not qualified | G1-G4; not single-member fail-safe; f1 0.067 Hz | THEORY |
| R7 | Observation gaps | flip, power loss, along the velocity while braking | CANDIDATE rule |
| R8 | Heat not booked | 1.07 GW stern, 90 MW onto the HOT blades | THEORY |
| R9 | Four-burn return | 0.0157 c before, about 0.0153 c with the candidate | ESTIMATE |

## 12. Presentation handoff

**Dust Protection System page** (`engineering/protection/`, #67). It already uses the approved names. Stale: Engine Armour drawn and
described from r 4.35 m; turrets stowed in acceleration and coast and shown at 28 degrees on power loss; Strike Net described as PVDF tiles
everywhere; no curtain-loss or heat-ledger line; installed mass shows the #66 88.8 t. Update path: give `story_protection.py` a reconciled
`site.py --json` with the same contract (`WF_DUST_PROTECTION_SYSTEM`), plus an E1 row and the turret table; the page code is reused. One
small web change, approved on its own revision (every main push publishes).

**Cinematic film** (`dpa5_cinema_film.mp4`, #59). Geometry: the film predates #66, so every engine-first shot shows the bare stern (no
Stern Shield, Shield Skirt, Engine Armour or Strike Net), and the turrets are stowed in acceleration and coast. The collar legs and the
Crown girder match. Captions: "Brow" (the approved name is Bow Shield; #77 kept the committed films as historical), and an end card that
gives the zero-passive DPA-4 counts ("engine fronts 21, stern disc 61"; the reconciled stern gives 0.015 and 0.085 plus 1.01 in the bores)
and "candidates add at most 18 t (0.10 %)" (about 303 t, 1.6 %). Update path:

- F1, text only: a revised VTT and end card with the names and counts (no render).
- F2, shot-bounded re-render of climb, brow, coast, flip, l4, turrets, brake, brakepass and arrival with the reconciled geometry through
  the existing `make_cinema.py` and DPA-4 rows: 1,896 of 2,496 frames, about 4 h with two processes in the cloud (software render,
  relative only). Only after U1-U4, so it is not rendered on a configuration that then moves.
- F3, a new final cinematic release: separately gated by issue #79; not started.

The #67 page and the #59 assets are not modified here, and no film was rendered.

## 13. Owner decision packet

| ID | Decision | Recommendation |
| --- | --- | --- |
| U1 | Take this reconciled configuration as the single candidate basis for further work, instead of the separate #51, #57 and #66 candidates? | yes |
| U2 | Confirm the forced #78 items A6-A8 (part of T1); keep P1 (foil) waiting for plume data? | yes; P1 waits |
| U3 | Confirm the turret table A9 (T5): F1 latched forward through acceleration and coast, power loss to stowed? | yes |
| U4 | Collar legs: keep the reroute with collar:15-21 at x1.10 (+1.8 t, lambda 2.65; farm-deck check before adoption), or return to the released legs (lambda 3.84, ring-A side 0.94 m)? | reroute with x1.10 |
| U5 | Crown mass basis (C3): book the titanium frame (+141 to +193 t over the cradle row), or open a protected register change for a FICTIONAL frame class with a stiffness advance? | book titanium as the research figure; a fictional class only as its own protected change |
| U6 | Curtain loss (T2, E1): plan the inner Stern Shield and inner Engine Armour as consumables with spares after a trip, and open an engine-side study of a faster trip or inner shading? | yes, both |
| U7 | Open a bounded goal for the independent emergency observation (B3 condition)? | yes |
| U8 | Presentation: F1 caption revision and the page data switch as one small web goal now; F2 re-render only after U1-U4? | yes |
| U9 | Release: this pull request adds only `lab/variants/reconciled-wayfarer/` and its `lab/README.md` row; merge only on revision-specific authorization | as stated |

Still OPEN and not decided here: T4 injector guard (P2), T6 ledger booking, the P3 tab move (G4), K9 register rows, the B2 EYE canon
amendment, the bores (W4), plume data (E2, E3), G1-G3.

## 14. Steps and authorizations for adoption

| Step | Needs |
| --- | --- |
| EYE telescopes from the Bow Shield wells to the turret heads in the owner workbooks (G1, G2) | B2 authorization and the turret optics gate G3 |
| Technology register and fiction deltas: Crown frame class (C3), the K9 rows | protected authorization (K9, W6) |
| Production geometry: forward generator without wells, Crown girder, collar legs and stiffening, Dust Protection System generators | one protected production change with the full pipeline and a new baseline (AGENTS.md step 4) |
| Ledgers: Crown mass, Dust Protection System mass, stern heat, the 90 MW relay | U5 and T6, then a ledger change |
| Mission: DPA-4 re-run with the reconciled mass | its own goal (this record is linear) |
| Qualification gates: G1-G4, E1-E7, plume data, joints | research goals |

## 15. Reproduce

```
python3 lab/variants/reconciled-wayfarer/reconcile.py                                         (~0.1 s; results/reconciled.json)
python3 lab/variants/reconciled-wayfarer/tests/test_reconcile.py                              (~0.1 s)
/snap/bin/blender -b --factory-startup --python src/wayfarer/build/build.py                   (~2 min; the released ship)
/snap/bin/blender -b --factory-startup --python lab/variants/brow-eye-closure/gen_closure.py -- --out runs/brow-closure
/snap/bin/blender -b --factory-startup --python lab/variants/reconciled-wayfarer/make_review.py -- --out runs/rwc/REVIEW_RWC.blend   (~4 min)
/snap/bin/blender -b runs/rwc/REVIEW_RWC.blend --python lab/variants/reconciled-wayfarer/leg_contact.py
/snap/bin/blender -b runs/rwc/REVIEW_RWC.blend --python lab/variants/reconciled-wayfarer/render_review.py -- --out runs/rwc/stills   (~15 min)
python3 lab/variants/reconciled-wayfarer/figures.py runs/rwc/stills
python3 lab/variants/reconciled-wayfarer/reconcile.py                                         (again: it reads the review file's clearances)
```
