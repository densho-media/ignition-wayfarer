# EC-1: the reconciled ship in production (#105)

Program #104, piece EC-1. Track F production geometry, CANDIDATE. Nothing here is canon, books a mass, credits protection, or
qualifies a part.

## Summary

- The production generators now build the #79 reconciled candidate behind one table of switches, `[reconciled]` in
  `data/wayfarer_3d.toml`: a closed Bow Shield with the four EYE telescopes on stowed turrets behind its rim, the stern Lance, the
  Stern Shield, Shield Skirt, Engine Armour and Strike Net, the Crown thrust girder, and the rerouted collar:14 legs with collar:15-21
  stiffened. Each released form is one switch value away.
- Geometry against baseline `hardening_reconcile_22`: 678 parts added, 264 removed, 39 changed, all in the expected families
  (section 2); the full pipeline passes (546 unit tests, whole-ship inspection, fingerprint) and is the new baseline
  `ec1_reconciled_105_viewer`. Inspection caught three faults the #79 lab had not screened, fixed here (section 3, I7-I9).
- Habitat rings: every object in the ring bay was identified by component ID and function. The collar:14 legs that crowded ring A
  move to the x 55.51 m nodes (ring A side 0.94 to 1.60 m). The LOW radiator tabs that hang over both rings stay: moved over the farm
  they would lose 16 points of view factor (27.5 % to 43.5 % of their hemisphere blocked, mostly by the propellant tanks and the O7
  He-3 tank), so the move cannot keep heat rejection without about +24 % tab area and a cryo heat-leak check. That is owner decision
  H-TAB (section 4); the camera does not hide them.
- Masses are #79's CANDIDATE figures and are not booked: +233.8 to +302.9 t against the production ledger, mostly the Crown frame (U5).
- Section 7 is the owner's packet: U1-U9 from #79, B2, T4, T6, K9, G1-G4, E1-E7 and H-TAB, separated from the implementation choices
  this change made (section 3).

## 1. Pins

| Input | Value |
| --- | --- |
| main | f89ff92 |
| #79 candidate | merge 43a2523, `lab/variants/reconciled-wayfarer` (#51 acf6d726, #57 4b7f1813, #66 f14e305b, #78 e228e817) |
| Baseline compared | `references/baseline_hardening_reconcile_22` |
| New baseline | `references/baseline_ec1_reconciled_105_viewer`, fingerprint sha256 bdc4e98ab0b27f2b, `wayfarer_3d.toml` sha256 e54bba10498a915f (`results/integration.json`) |
| Parity with #79 | `reconciled.py` reproduces the #79 layout: Stern Shield 100 segments 2,648.3 m² (lab 2,648.0), Skirt 84 segments 2,060.9 m² (2,061.0), Strike Net 236 tiles (max 0.044 m), Crown girder 60 members (max deviation 0), Lance stowed tip x -186.74 m |

## 2. What production builds

| Switch | Value | Effect (families in the geometry diff) |
| --- | --- | --- |
| `eye_mount` | TURRET (released WELL) | `WF_FORWARD_SHIELD`: wells, windows, shells, eyelids, lids, baffles, cartridge rings, coamings, EYE lances and the outer-Eye `Alt_Eye*` truss removed (264); base truss `Truss_Node_*`, `Truss_Spoke_*` back (52); skin, disruptor layer, bumper plates and the M8 Brow aft panels close. `WF_EYE`: `EYE_Facet_0j` (same `WF.EYE.FACET.0j`, owner facet Fj) is the turret head; `EYE_Aperture_0j`, `EYE_Pylon_0j`, `EYE_Arm_0j`, `EYE_Lid_0j`; `IF_EYE_FACET_0j` and rig `WF_SIM_EYE_FACET_Fj` at the window, boresight -X stowed |
| `crown_frame` | GIRDER (released STRUTS) | `WF_PROPULSION_CLUSTER` `CL_STRUCTURE_structure`: 16 thrust struts and flank ties out, 60 girder, A-frame and flank members in (`reconciled.crown_frame`) |
| `collar_legs` | REROUTED (released RELEASED) | `WF_STRUCTURE` `Arch_collar_14..21`, fittings and sleeves: 12 legs rerouted, 183 members x1.10, +4.38 t drawn (#79: 2.5 + 1.81 t) |
| `dust_protection` | true | `WF_SHIELDING`: `SB_*` Stern Shield 100 segments in one object per ring band, and frame, `SK_*` Skirt 84 segments per band, hoops, 24 struts, ribs, `EA_N*` Engine Armour 64 plates, 40 facing plates, 4 lips in one object per engine and kind, `SN_*` 236 Strike Net tiles in one object per face, `Stern_Lance_Stage_1..4`, `Stern_Lance_Tip` |
| `low_tabs` | RELEASED | unchanged (section 4) |

## 3. Implementation choices made here (not owner decisions)

| ID | Choice | Why |
| --- | --- | --- |
| I1 | One `[reconciled]` table with released values named beside each switch | reversible, reviewable, no released section edited |
| I2 | Turrets drawn in the #79 rest pose (stowed, lids closed); deployed poses not animated | the turret table A9 is U3 |
| I3 | The released `vertex_cluster.frame` kept for the Vertex evidence; the ship draws `reconciled.crown_frame` | re-running Vertex evidence is out of scope; the evidence stays pinned to the released strut frame |
| I4 | New display materials (`ProtectionPanel`, `ProtectionFrame`, `EngineArmour`, `StrikeNetRefractory`, `SternLance`, `EyeLid`) unbound in PMDS | a PMDS binding names a physical material: owner territory |
| I5 | Collar stiffening drawn, not only reported | the hardened member radii are what the structure screen reads |
| I6 | Fractal-shield keep-out with no wells: radius 0 | no opening to keep out |
| I8 | Engine Armour plates and lips face the flight axis instead of the 2° canted engine axis | on the canted axis the lip's edge reached x -200.37 m, 0.36 m aft of the nozzle exit (-200.01 m), lengthening the approved 389.7 m hardware envelope; the dust arrives along the flight axis, so the flat ring faces it squarely |
| I9 | Crown girder landings on the thrust ring use the released strut foot (pulled inboard of the node fitting) | three A-frames landed on nodes 01, 05 and 09 under the aft RCS pods; whole-ship inspection found the clash, which #57 and #79 did not screen |
| I10 | Protection drawn as one object per shield ring band, armour item and Strike Net face, the panel cells merged into spans (2 m arc steps) | per-segment and per-tile objects with 0.25 m cells pushed Explore Ship's viewer to 13.16 MB against its 12 MB budget; merged it is 11.91 MB (main 11.8 MB). Segment and tile counts stay properties; areas are unchanged |
| I7 | Each turret takes its facet's `eye.facet_map` quadrant: F3 at 315°, F4 at 225° | #79 and DPA-3 list F1-F4 as 45/135/225/315, which swaps F3 and F4 against the BASELINE facet map; whole-ship inspection caught it |

## 4. Habitat ring bay (owner requirement)

Rings A x 62.06-66.06 m, B x 68.06-72.06 m, r 24.49-30 m. Survey of the saved ship (`owner_views.py --survey`, 1,058 objects in x
55-79 m, r 24-40 m), everything that is not the rings' own fit-out:

| Position | Component | Function | Action |
| --- | --- | --- | --- |
| Overhead | `Arch_LOW_Tab_{30,150,270}_{A,B}` (RAD-LOWTAB) | LOW radiator forward tip extensions, x 60.16-73.21 m, r 31.51-37 m, 1.51 m above the ring outer surface | kept; owner decision H-TAB |
| Overhead | `Arch_collar_14` chords | TD-F bypass collar, the Bow Shield's load path round the rotor bay | kept (load path) |
| Overhead | `Fuel_Transfer_*_Ext` | propellant trunks past the rings | kept |
| Aft | `Radiator_Zone_LOW_n` cells and supports | LOW blade front, 1.90 m from ring A | kept (radiator area) |
| Aft | collar:14 ring-side legs | collar feet on the hull beside ring A, 0.94 m | rerouted to x 55.51 m: 1.60 m |
| Forward | `Arch_deck_15` farm thrust deck | farm deck, 1.94 m from ring B | kept |
| Forward | `Fuel_Tank_O1..O9`, skirts, valves | tank farm from x 76 m | kept |

**H-TAB, the LOW tab ray cast** (`tab_view.py`, `results/tab_view.json`, MODEL class, 3,000 cosine-weighted rays per face):

| Station | Blocked share of the tab hemisphere | Main blockers |
| --- | --- | --- |
| Released, over the rings | 27.5 % | rings 14.5 %, farm deck 7.3 %, fuel lines 2.6 %, tanks 2.0 % |
| Farm, +16.44 m (#57 H2) | 43.5 % | tanks 25.4 %, O7 He-3 tank 7.6 %, deck 7.6 % |
| +25 to +75 m | about 41.5 % | tanks, O7 about 8.6 % |

No farm station keeps the released rejection. Moving the tabs radially past r 37.6 m leaves the Stern Shield's shadow; laying them over
the LOW zone blocks the LOW blade. Options for the owner: (a) keep them over the rings (released, this change); (b) move them over the
farm with about +24 % tab area (about 534 m² face) and a cryo heat-leak check on O7 (gate G4); (c) an outward band, which needs the
Stern Shield extended to shadow it.

## 5. Mass and heat (CANDIDATE, not booked)

| Item | Low (t) | High (t) |
| --- | --- | --- |
| Closure, turrets, Lance (#51) | -0.83 | 15.58 |
| Crown frame over the cradle row (#74) | 140.75 | 192.52 |
| Collar legs (#57) | 2.5 | 2.5 |
| Collar:15-21 stiffening (#74) | 0.90 | 1.81 |
| Dust Protection System (#66 + #78) | 90.46 | 90.46 |
| **Total** | **233.8** | **302.9** |

The drawn collar change is +4.38 t (2.5 + 1.81 in #79). The 1.07 GW stern load and the 90 MW relay onto the HOT blades (E5) are not in a
ledger. The mission effect is #79's linear estimate and is not copied into mission data.

## 6. Checks

| Check | Result |
| --- | --- |
| Unit tests (owner numbers, invariants) | 546 run, all pass |
| Full pipeline | PASS, FULL (whole-ship inspection, fingerprint, COAST and HIGH_POWER previews); new inspection bound: the EC-1 protection stays inside r 45 m plus its frame tube, inside the existing hardware length (cluster aft end -200.01 m to Lance tip) and clear of the rotor sweeps |
| 21.77 MN | no thrust, engine or rating parameter changed |
| 389.7 m hardware envelope | unchanged: inspection bounds the protection inside the cluster aft end and the Lance tip (I8); stern Lance stowed tip x -186.74 m, inside the Stern Shield |
| Component identity | every removed ID belonged to the wells; `WF.EYE.FACET.01-04` and their interfaces and rig anchors kept |
| Routes, interior, EVA | no route, ring or interior file changed; EVA keep-outs follow the EYE anchors |

## 7. Owner decision packet

| ID | Decision | Recommendation |
| --- | --- | --- |
| U1 | Take the reconciled configuration as the single candidate basis | yes (this change builds it) |
| U2 | Confirm the forced #78 items A6-A8; keep P1 waiting for plume data | yes |
| U3 | Confirm turret table A9 (F1 latched forward in acceleration and coast, power loss to stowed) | yes; then the deployed poses get drawn |
| U4 | Collar legs rerouted with collar:15-21 x1.10, or released legs | rerouted (built) |
| U5 | Crown mass basis: titanium frame booked, or a protected FICTIONAL frame class | book titanium as the research figure |
| U6 | Inner Stern Shield and Engine Armour as consumables after a trip; engine-side study | yes |
| U7 | Independent emergency observation goal | yes |
| U8 | Presentation: captions and page data now, film later | handled by EC-2 (#106) and the media piece |
| U9 | Release this change | merge only on revision-specific authorization |
| B2 | Move the EYE telescopes from the wells to the turret heads in the owner workbooks | needed before the Drive canon matches the model |
| T4 | Injector-ring guard P2 (1.37 t) | wait for throat contact data |
| T6 | Book the Dust Protection System and Crown masses in the ledger | after U5 |
| K9 | Technology register rows for the fiction items | its own protected change |
| G1-G3 | Engine-out transient, single-member fail-safety, first mode; turret optics, FOV, pointing, mass | research goals |
| G4 / H-TAB | LOW tabs: (a) keep, (b) farm with +24 % area and an O7 cryo check, (c) outward band with a larger Stern Shield | (a) now; (b) as a sized follow-up if the rings must be clear overhead |
| E1-E7 | Curtain loss, plume radiation and wings, bores, ledgers, joints and cryostat, structure | research goals; nothing here credits protection |

## 8. Discrepancy inventory for EC-2 (#106)

| Where | What is stale once this lands |
| --- | --- |
| Overview and module thumbnails (`web/thumbs/`, committed, `git_revision` pinned) | show the released ship: wells, no stern protection, struts |
| Explore viewer (`viewer/model/wayfarer.glb`) | regenerated from main by CI, so it shows EC-1; pick labels for the new families need names |
| Dust Protection System page (`engineering/protection/`, #67) | still says lab variant; production now carries the parts as CANDIDATE |
| Mission page and film (#59) | turrets and Lance on the earlier candidates; film re-render belongs to the media piece |
| Engineering pages naming EYE wells, eyelids and EYE lances | the closed Bow Shield retires them while `eye_mount` is TURRET |
| Hero cameras and look renders | framed for the wells (`CAM_HERO_*` notes) |

## 9. Reproduce

```
python3 tools/workflow.py pipeline --expect EYE_ IF_EYE SB_ SK_ SN_ EA_ Stern_Lance CL_ Truss_ Alt_Eye Bumper_ Disruptor_Layer Shield_Skin Prod_BROW_AFT Arch_collar Arch_Casing_Sleeves Arch_Node_Fittings WF_SIM_EYE
/snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python lab/studies/production-integration/owner_views.py -- --out <dir>
/snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python lab/studies/production-integration/tab_view.py
```
