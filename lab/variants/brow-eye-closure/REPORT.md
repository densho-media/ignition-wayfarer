# DPA-6: the EYE turrets replace the Brow telescopes, and the Brow closes

Issue #51, program #45. Variant, CANDIDATE: nothing here is canon, nothing in `src/`, `data/` or the geometry baseline changes.
Classes: MODEL (read from the released model or its generator), SOURCE, THEORY, CANDIDATE (this variant's choice), OPEN.

## Summary

- **What the author asked.** The deployable EYE turrets of DPA-3 replace the telescopes in the four Brow wells; they do not sit beside
  them. The wells and the hardware that serves only them go, and the Brow's protective surface and backing close where they were.
- **How the candidate is made.** The production forward generator is run twice on the released spec: as released, and with the pure
  module answering that the Brow has no EYE wells. Every consequence is the generator's own geometry. The diff is the part list:
  **288 parts out, 52 parts in, 11 parts replaced, 586 unchanged**, plus the four LOCKED EYE facets and their apertures, which move to the
  turret heads.
- **What goes:** the four wells, windows, baffles and cartridge rings, eight eyelid leaves with their frames, rails and drives, eight
  port-lid leaves, four coamings and four hexagonal EYE shells; the 24 EYE dust lances with their tips, frames and housings; the H02
  window-cartridge service path (24 parts, 4 raceways, 265 m); the outer-Eye alternate truss (80 members, 20 facet frames, 8 collar posts).
- **What closes:** the skin and the disruptor layer without the four holes; the four Eye cells and the 24 lance-panel cells as standard
  bumper plates (242 to 246 plates); the base 12-spoke truss (12 members, 404 m) with 40 node gussets. The open share of the ram face
  falls from **1.52 % to 0.42 %** (only the Crown ports and the Lance hole remain). 179 m2 of projected surface is closed again.
- **Fit.** The built-ship provenance check finds every replaced part in the vehicle. No restored part comes closer to the rest of the ship
  than the released parts it replaces did (worst 0.05 m, the unchanged skin edge at the Crown rim markings). The DPA-3 turret sweep repeated
  on the closed Brow: **0.888 m** minimum, at the stowed end, now to a restored truss-node gusset (DPA-3: 0.90 m to an alternate spoke
  that is gone). Pylon gap 0.428 m, unchanged.
- **Mass.** The optics are counted once, in the turret heads. Against the production ship the closure with the DPA-3 turrets and Lance
  adds **-0.8 to +15.6 t** (CANDIDATE bands) before the OPEN removals (EYE lances, windows, drives, rails, service path, 252 m net of
  truss members), each of which only lowers it. Against DPA-3 as reviewed (turrets added, wells kept, optics carried twice) it saves
  **7.9 to 34.5 t**.
- **What the ship loses.** The wells were the only passive forward view: with them gone the ship is blind forward when the turrets are
  stowed (flip, power loss), and bow-first observation and Crown cueing need a turret deployed and latched before each burn. The window
  hit rate bow first is unchanged (same 2.5 m apertures); the deployed head and arm add exposed body. Nothing is credited to a field or
  plume.
- **Why it stays a candidate.** The EYE facets are LOCKED canon placed in the Brow and the wells are PHYSICS_LOCKED protected recesses in
  the owner workbooks (gates G1, G2); turret optics mass, field of view and pointing are OPEN (G3). Owner decisions B1-B5 in section 8.

![Brow](figures/closure_brow.png)

## 1. Method (MODEL)

`gen_closure.py` loads the released spec, runs `components/forward.py:forward_shield` as released (BASELINE), resets Blender, and runs it
again with two answers of `forward_shield.py` replaced in memory: `wells(s)` returns no well and `alternate(s)` returns no outer-Eye truss
(CANDIDATE). Objects are matched by name and compared by a world-space vertex hash (1 mm). `analyze_closure.py` then checks the result on
the built vehicle (`assets/wayfarer/WF_WAYFARER_001.blend`, 5,817 objects): the replaced parts are found by name (also inside the linked
collection instance), excluded, and the candidate parts are appended. `closure.py` turns both files into the ledger and runs the same
patch on the pure module for the tiling, port and truss counts. The patch is undone after use; the tests check that the production
module still answers four wells.

## 2. Part inventory

| Kind | Parts | Disposition | Function | Canon status |
| --- | --- | --- | --- | --- |
| `eye_facet`, aperture | 4 + 4 | OPTICS MOVED | the released EYE telescopes (GEN_WF_EYE) | LOCKED |
| `eye_well` | 4 | WELL | protected aperture recess | WORKING |
| `eye_window`, `eye_baffle`, `eye_cartridge_ring` | 4, 12, 4 | WELL | window cartridge, baffles, retaining ring | WORKING / OPEN |
| `eye_shutter` (+ frame, rail, drive) | 8 (+4, 8, 8) | WELL | eyelid leaves at the well mouth (FD-E03) | WORKING / OPEN |
| `eye_lid` (+ frame) | 8 (+4) | WELL | port lids aft of the layer | OPEN |
| `eye_port_coaming`, `eye_shell` | 4, 4 | WELL | port coaming; hexagonal shell plate | OPEN / PROTOTYPE |
| `eye_lance` (+ tip, frame, housing, panel) | 24 (+24, 24, 4, 4) | EYE LANCE | six charged-matter lances round each port | OPEN (OD-018) |
| `eye_service`, `eye_raceway` | 24, 4 | SERVICE PATH | H02 carrier guide, hand-off station, sled, rails, hull station | OPEN |
| `shield_truss` (alternate), `eye_facet_frame`, `disruptor_post` | 80, 20, 8 | OUTER-EYE TRUSS | collars, split spokes, branches, arcs, facet frames, collar posts | OPEN |

Restored or replaced (CANDIDATE, all generator output): `Shield_Skin` (no well holes), `Disruptor_Layer_01` (no EYE ports), eight
`Bumper_Plates_*` sectors and `Bumper_Sockets` (plates in the Eye and lance-panel cells), 12 base `Truss_Spoke_*` members and 40
`Truss_Node_*` gussets. Kept: Crown ports, frames, covers, shutters and carriages; the central Dust Lance with its root and spine column;
rim guards, clamps and the hub plate; the survival lasercom, RF and star trackers that share the `eye_survival_interface` reference
(they are aft of the Brow and unrelated).

The m8_forward detail pack leaves a gap in the aft-face cladding round each outer-Eye collar; it is production detail and stays as built
in the review file (visible as a missing panel patch in the aft view). Its own rule fills the gaps once the wells are gone: 2,328 to 2,364
elements, its check clean. That is part of the production footprint (section 7), not of this candidate.

## 3. Closure

| Item | Before | After | Class |
| --- | --- | --- | --- |
| EYE wells, ports, eyelids, lids | 4 each | 0 | MODEL |
| Bumper plates (incl. 24 lance-panel cells) | 242 | 246 | MODEL |
| EYE lances, service parts | 24, 24 | 0, 0 | MODEL |
| Truss | 12 spokes with 12 members replaced by 104 alternate members | base 12-spoke truss | MODEL |
| Disruptor posts | 68 (8 at collars) | 60 at the base nodes | MODEL |
| Open share of the projected shield disc | 1.52 % | 0.42 % (Crown ports, Lance hole) | MODEL (diagnostic) |
| Projected area closed again | | skin holes 38.5, layer ports 70.2, plate ports 70.2: 178.8 m2 | MODEL |

![F1 well](figures/closure_f1.png)
![Aft face](figures/closure_aft.png)

## 4. Fit on the built ship (MODEL)

| Check | Result |
| --- | --- |
| Replaced parts found in the vehicle | 299 of 299 generator parts (the 32 empties are frames, no mesh); none missing |
| Restored parts against the retained ship (outside the forward generator) | worst 0.05 m, `Shield_Skin` to `Prod_CROWN_RIM_markings`, equal to the released skin; restored gussets 0.37 m from the aft cladding |
| DPA-3 turret sweep, hinge 0-180 deg, four azimuths | 0.888 m at the stowed end, to `Truss_Node_02_aft_Housing` (the restored 45 deg spoke's housing gusset); deployed 1.965 m to the rim |
| Turret pylon | 0.428 m to the Crown housing ribs, unchanged |

The restored truss puts a spoke on each turret azimuth (the base spokes stand at 15 + 30 k degrees); the stowed head still clears its
housing gusset by 0.89 m. Inside the forward generator the restored truss is the released r4-era arrangement, so no new internal clash
is introduced; member sizing and FEA stay OPEN for both trusses (14!G26).

## 5. Mass ledger (CANDIDATE bands; OPEN never becomes a number)

| Item | Value | Basis |
| --- | --- | --- |
| Optics | 4 heads, 2-6 t each, moved, counted once | DPA-3; telescope mass OPEN in canon |
| DPA-3 turrets and stern Lance added | 9.7 to 15.5 t | DPA-3 `mass_loads.total_t` |
| Closure surfaces | +3.6 to +7.2 t | 178.8 m2 at 20-40 kg/m2 (DPA-3 cowl class); OD-014 OPEN |
| Eyelid and port-lid leaves removed | -7.0 to -14.1 t | 176 m2 at 40-80 kg/m2 (DPA-3 lid class) |
| Truss members | -252 m net (656 out, 404 in) | 2.5 t per 10 kg/m; linear mass OPEN |
| H02 service path | -265 m | linear masses OPEN (eye_release_evidence) |
| EYE lances, windows, baffles, rings, drives, rails | removed | masses OPEN (OD-018, OD-020) |
| **Net against production** | **-0.8 to +15.6 t**, before the OPEN removals | |
| **Net against DPA-3 as reviewed** | **-7.9 to -34.5 t** (closure - lids - second set of optics) | |

At the DPA-1 sensitivity (-1.28e-6 c per tonne) the upper band costs the unadopted four-burn compromise 2e-5 c.

## 6. Observation and exposure

| Observer | Visible sky | Blind | Source |
| --- | --- | --- | --- |
| Brow wells (retired here) | 11.1 % | 68 deg aft | DPA-3 |
| Four turrets deployed, engines off | 71.7 % | none | DPA-3 |
| Four turrets deployed, WIDE plumes | 66.4 % | 32 deg aft (plume cone) | DPA-3 |
| Four turrets stowed | 40.5 % | 70 deg forward | DPA-3 |

Gaps the closure creates or keeps (no protection credit anywhere):

- Stowed turrets are blind 70 degrees forward. Bow-first observation and Crown/AVA cueing need at least one turret deployed and latched
  before a burn (the DPA-3 interlock allows a latched arm under thrust; the gimbal may slew).
- No turret sees along the velocity while braking (inside the exclusion cone): unchanged from DPA-3.
- The flip has no forward watch until the turrets swing out at its end (the wells used to watch the turning velocity): an observation gap
  of the assumed 300 s flip.
- Power loss stows every turret and closes the lids: the ship is blind until power returns. The wells kept a passive view through open
  eyelids; the closure removes that fallback.
- Exposure (THEORY): a well aperture and a turret window present the same 2.5 m clear aperture (4 x 4.9 m2), so the bow-first window
  rate is the same; a deployed head ring and arm add 28.5 m2 of exposed body (DPA-3: 2.0 grains per hour above failure at 5 mm, 0.038 at
  20 mm, NOMINAL, 5 AU). The ram face loses its four EYE ports.

## 7. Adoption footprint and gates

A production adoption is one protected-path change with the full pipeline and a new geometry baseline. It would touch:

| File | Change |
| --- | --- |
| `data/wayfarer_3d.toml`, `data/source_map.toml` | retire `forward_defense.eye_wells`, `eye_layout`, `eye_shell`, `eye_lances`, `forward_shield.eye_hardware`; move the EYE facet rows to the turrets (protected paths) |
| `src/wayfarer/components/recipes.py` | EYE facets and `IF_EYE_FACET_0j` on the turret heads |
| `src/wayfarer/components/forward.py`, `forward_shield.py` | wells, eyelids, lids, baffles, EYE lances, H02 path, outer-Eye truss |
| a new turret generator | DPA-3 turrets and the stern Lance from `lab/variants/eye-lance-modes` into `components/` |
| `eye_release_evidence.py`, `eye_truss_study.py`, `eye_placement.py` | FWD-V2 well studies become history or turret evidence |
| `validation/inspect.py`, `forward_inspect.py`, `owner_targets.py` and their tests | facet-map and well checks rewritten for turrets |
| `detail/pack_m8_forward.py` | cladding gaps close (2,328 to 2,364 elements, check clean) |
| `sim_rig.py`, `representation.py`, `forward_explorer.py`, `hero_cameras.py`, `preview.py`, `drone_fleet.py` | eyelid states, EYE_F1_JAMMED pose, EYE_WELL camera, drone service of the wells |
| `references/baseline_*` | new geometry baseline (protected path) |

| Gate | Kind | State |
| --- | --- | --- |
| G1 | SOURCE | EYE facets are LOCKED (eye_architecture) and placed in the Brow wells (facet map 14_HULL_SERVICE!A11; Drive FD-B07 keeps r4 WORKING). Moving the telescopes is an owner-workbook canon change. |
| G2 | SOURCE | The wells are PHYSICS_LOCKED protected recesses (Eye 40!A20, OD-020) in the forward-shield rationale. |
| G3 | PHYSICAL | Turret optics mass, field of view, pointing and jitter OPEN; arm first mode 5.4 Hz against an OPEN attitude bandwidth; plume glare and radiation on the heads OPEN. |
| G4 | PHYSICAL | The flip and power-loss blind intervals; Crown/AVA cueing needs a deployed turret (H04, AG-015). |
| G5 | RELEASE | Full pipeline, new baseline, runtime export and protected-path authorization; none is authorized in #51. |

## 8. Owner decisions

- **B1.** Accept the closure as the target Brow: wells, eyelids, lids, windows, baffles, EYE lances, H02 service path and the outer-Eye
  truss removed; skin, layer, plates and the base 12-spoke truss restored, as generated here? Recommended: accept as the candidate direction.
- **B2.** Authorize the canon change that moves the four EYE telescopes from the Brow wells to the turret heads (G1, G2) through the owner
  workbooks? Recommended: yes, once the turret optics gate G3 is bounded.
- **B3.** Accept the observation rule that replaces the wells: at least one turret deployed and latched before every burn and for every
  Crown engagement, with a blind flip and power-loss interval? Recommended: accept; a stowed forward sensor can be studied later if needed.
- **B4.** Drop the H02 window-cartridge path with the wells and open a turret-head service item (EVA drone at the cradle)? Recommended: yes.
- **B5.** Keep this a lab candidate until B1-B4 are answered, then promote it in one separate protected-path production change with the
  full pipeline? Recommended: yes.

## 9. Views

| View | File |
| --- | --- |
| Brow three-quarter front, before / after stowed / after deployed | `figures/closure_brow.png` |
| F1 well cell close-up | `figures/closure_f1.png` |
| Brow aft face, F1 sector (truss, collar, raceway, turret) | `figures/closure_aft.png` |
| Whole ship | `figures/closure_ship.png` |
| Review file (cameras `CAM_CLOSE_BROW`, `_F1`, `_AFT`, `_SHIP`; frames 1, 10, 20) | `REVIEW_BROW_CLOSURE.blend`, project files `dpa6/` |

![Ship](figures/closure_ship.png)

## Sources

- `components/forward.py`, `components/recipes.py`, `forward_shield.py`, `eye_release_evidence.py`, `detail/pack_m8_forward.py` (run, not edited).
- DPA-3 `lab/variants/eye-lance-modes` (REPORT, `results/dpa3.json`); DPA-1 `lab/studies/directional-protection`.
- `data/wayfarer_3d.toml` `[forward_defense]`, `[forward_shield]`; TODO H02-H04, FSE; `references/evidence/forward_shield_eye.json`.
- The built vehicle (`assets/`, generated) for every MODEL clearance.
