# Habitat district separation and Crown thrust bracing: report (#57)

Status: CANDIDATE, lab variant, not canon. Nothing in `data/`, `src/`, the baseline or Drive changes. Every number below is a screening
value from `results/hcb.json` (inputs hash `4b7f181340080b31`, main 3eeb8ab); none is a verified capacity. RESEARCH-class structure
(Ti-6Al-4V, Al-Li, today's allowables) on the FICTIONAL Fiji Crown configuration.

## 1. Result in brief

- **Crown (CT): recommended for adoption study.** A 2 m thrust girder plus per-engine A-frames and flank struts, all aft of the
  radiator zone, halves the four-engine load on the hull interface (hull utilisation 0.63 to 0.31 at the verified 21.77 MN), cuts the
  thrust-ring bending moment by a third (1.19 to 0.79 MNm) and raises the hull's strength limit from 29.0 to 33.7 MN (+16 %). It
  costs +6.0 t of Crown structure at 21.77 MN (98.6 to 104.6 t) and +2.6 t at 46.1 MN.
- **The engine-out case still governs, and 43.4-46.1 MN still does not close.** With one engine tripped the hull side reaches 1.25
  (43.4 MN) and 1.32 (46.1 MN) with the candidate, against 1.46 and 1.54 without it. Those ratings need the hull upgrade the earlier
  mat2 work sized (+129 to +147 t) or a Fortress-class aft structure; the bracing reduces that gap but does not replace it.
- **Crown aft shift: not recommended.** At 2 m the ring moment falls a further 32 % (0.79 to 0.54 MNm) and HOT-blade plume deposition
  14 % (3.64 to 3.12 GW), but hull utilisation hardly moves (0.65 to 0.64), the first local mode drops (1.33 to 1.15 Hz) and the DPA-3
  stern Lance, which sits 0.01 m inside the envelope, would stand 1.99 m outside it. 4 and 6 m also break the 390 m envelope.
- **Habitat (HD): partly recommended.** Rerouting the twelve ring-side collar legs to the existing x 55.51 body nodes is cheap and
  clean: the ring-A side opens from 0.94 to 1.60 m and the collar sector gets stiffer (end displacement under axial load 369 to 295 mm).
  Moving the six LOW radiator tabs off the rotor bay frees the rings' outer upper side completely and leaves 4.54 m to the first tab,
  with the same 430 m² of tab face, but it puts the tabs 0.23-0.70 m from the farm deck and the cryogenic He-3 tank O7: that move
  waits for a thermal check (H2).

## 2. What crowds the rings (survey, built ship, main 3eeb8ab)

The sketch's red and cyan marks were mapped to real objects (`survey.py`, 5,869 evaluated objects, `runs/hcb/objects.json`):

| Mark | Object | What it does | Where | Treatment |
| --- | --- | --- | --- | --- |
| red, upper transition | `Arch_LOW_Tab_{30,150,270}_{A,B}` | LOW radiator tabs (WSI RAD-LOWTAB), two single-face panels per blade, hung from the collar truss | x 60.16-73.21, r 31.51-37.00, over both rings | HD: move forward, same area and planes |
| red | `Arch_collar_14` | bypass collar over the rings: two-chord girder per sector (r 33.95/35.95) and four radial legs per sector | legs x 59.51/60.36 from r 5.0 to the chord node | HD: legs land 4.85 m aft; chords kept |
| red | `Fuel_Transfer_*_Ext` | propellant trunks from the tank farm to the aft body | ride along the collar, x 58.9-76.7, to r 32.58 | kept (route fixed) |
| red | `Arch_Node_Fittings`, `Arch_rail_14`, `Arch_EL_Bus*` | collar node fittings, hull rail, power and data buses | hull surface r 4.4-5.6 | kept; new leg feet straddle them |
| cyan, aft side | LOW zone front (`Radiator_Zone_LOW_*`) and the collar legs | the aft axial side of ring A | 1.90 m (LOW front), 0.94 m (legs) | legs moved: 1.60 m |
| cyan, forward side | `Arch_deck_15` (farm aft face) | tank-farm deck | 1.94 m from ring B | kept (moving it costs length) |

The ring gap (2.0 m), ring radii (24.49-30.00 m), bearings and the ring-to-collar-chord gap (3.19 m) are unchanged by every option.
Opening the axial sides by length would spend the same 2.28 m of envelope that the Crown shift needs; it was not taken.

## 3. Habitat candidate (HD)

| Gap | Released | Candidate |
| --- | --- | --- |
| Ring A aft face to LOW zone front | 1.90 m | 1.90 m |
| Ring A aft face to nearest collar leg | 0.94 m | 1.60 m |
| Ring outer surface to LOW tab | 1.51 m (tabs over both rings) | no tab over the rings |
| Ring B forward face to nearest tab | (tabs over the ring) | 4.54 m |
| Ring B forward face to farm deck | 1.94 m | 1.94 m |

- Tabs: 430.0 m² face kept exactly (6 tabs, r 31.51-37.00, ±1 m off the blade plane); new span x 76.60-89.65 over the farm's aft end.
  The LOW loop's one-loop-lost margin is 0 W today, so area cannot be traded for space. Clearances at the new station
  (`results/clearances.json`): farm deck `Arch_deck_15_t3` 0.39-0.70 m, collar:15 0.93 m, He-3 tank `Fuel_Tank_O7_He3` 0.23 m at
  the tab's forward end. A 320 K panel that close to a cryogenic tank is a heat-leak and view-factor question (H2).
- Legs: the twelve ring-side legs (Al-Li r 0.757 m, t 42 mm) keep their chord heads and land on the existing x 55.51 nodes: the
  triangle base grows from 0.85 to 4.85 m. Local sector FE (az 150, Al-Li 455 MPa allowable, `collar_sector` in the results): under
  the axial case the governing utilisation falls 0.55 to 0.52 and the free-end displacement 369 to 295 mm; the couple case is
  unchanged (0.02). Each leg grows 0.40 m (about +2.5 t of Al-Li for twelve). The feet sit beside the hull rail and the Bus1/Bus2 runs
  (0.004 m at the fitting, `ends_*` in the clearances): the foot fittings must straddle the busway, as the existing x 55.51 fittings do.
- Not touched: the fuel trunks, the cryocoolers (x 71.46-73.86), the collar chords, the rings and everything inside them.

## 4. Crown candidate (CT)

Members (`results/hcb.json`, `crown[].members`; 60 new members at the released station):

| Family | Count | Radius | Path |
| --- | --- | --- | --- |
| A-frame | 16 | 0.80 m | cradle side (loc 150/210) to one thrust-ring node and one aft-ring node per engine |
| Flank strut | 8 | 0.60 m | cradle loc 90/270 to an aft-ring node on the engine's own side |
| Aft ring | 12 | 0.36 m | new ring 2 m aft of the production thrust ring, same 12 node azimuths |
| Posts, diagonals | 12 + 12 | 0.30 m | close the girder between the two rings |

The production thrust struts (8) and flank ties (8) go; the 24 hub struts, spokes, chords and the four cradles stay and are resized
with the rest. Every member ends aft of RADIATOR_AFT (x -166.49) with its radius, and no member crosses the HGA_1/HGA_2/OPT sweeps
(tested in `tests/test_variant.py`). Removal passages (r 5.92) are not entered.

### Load cases (thrust T split over four engines, DLF 1.25, inertia relief)

| Case | What |
| --- | --- |
| LC1 | four engines |
| LC2 | diagonal pair N1+N4 only (two-engine operation) |
| LC3 | N1 tripped, three engines at T/4 each (engine-out) |
| LC4 | LC1 with 1° TVC tangential |
| LC5 | LC1 plus 13.94 MN radial inward per engine (Vertex NOMINAL field, a placeholder envelope for the OPEN Fiji value) |

### Results at the released station (dx 0)

| | Released frame (B) | Candidate (C) |
| --- | --- | --- |
| Crown structure at 21.77 / 43.4 / 46.1 MN | 98.6 / 181.1 / 192.6 t | 104.6 / 184.1 / 195.2 t |
| Hull utilisation, LC1 four engines, 21.77 MN | 0.63 | 0.31 |
| Hull utilisation, worst case (LC3), 21.77 MN | 0.75 (`HULL_ThrustRing_04`) | 0.65 (`HULL_Trans_L_08`) |
| Hull utilisation, worst case, 43.4 / 46.1 MN | 1.46 / 1.54 | 1.25 / 1.32 |
| Hull strength limit (worst case at util 1) | 29.0 MN | 33.7 MN |
| Thrust-ring moment, LC1 / LC3, 21.77 MN | 1.19 / 1.91 MNm | 0.79 / 1.21 MNm |
| Thrust-ring hoop force, LC1, 21.77 MN | 8.13 MN | 2.05 MN |
| Peak/mean axial load at the hull nodes, LC1 | 2.80 | 3.27 |
| Max engine displacement, LC1 / LC3, 21.77 MN | 288 / 474 mm | 340 / 520 mm |
| First local mode (Rayleigh, Crown on rigid body) | 1.27 Hz | 1.33 Hz |
| Radial-to-axial force ratio, primary members | 2.32 | 2.44 |

Reading: the girder takes the ring out of bending and hoop (the hull ring was the governing member of the released frame), so the
four-engine and TVC cases fall to about half. Engine-out (LC3) is a moment the hull's longerons must carry whatever the Crown does, so
it falls only 13 % and becomes governing in the trans longerons. The load reaches fewer hull nodes harder (peak/mean 2.80 to 3.27):
the A-frames feed the thrust-ring nodes beside each engine; the hull node fittings are therefore the next detail to size. The engines
sit softer (288 to 340 mm under four-engine ultimate) because the stiff direct struts are replaced by longer A-frames; the first
local mode still rises slightly. The radial share of the primary members stays high (2.4): with the cradles at r 24 and the body at
r 5.5, any member reaching the body is steep, and only a shift aft lowers it (section 5).

The Crown structure masses (99-195 t) are well above the FDA ledger's thrust structure and cradles (~50 t for four engines). That is
the DLF, engine-out and field cases of this screen, not the bracing: the difference between the two designs is +6.0 t (21.77 MN) and
+2.6 t (46.1 MN). It is listed as a ledger finding for the owner (H4), not changed.

## 5. Fixed versus aft-shifted Crown

All with the candidate bracing (C) except the B row at 4 m; screening at 21.77 MN unless stated.

| Shift | Overall length (envelope margin) | Stern Lance margin | Crown t | Hull util LC1 / worst | Ring M LC1 | First mode | Radial/axial | CG shift | HOT-blade plume deposition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 m | 387.72 m (+2.28) | +0.01 | 104.6 | 0.31 / 0.65 | 0.79 MNm | 1.33 Hz | 2.44 | 0 | 3.64 GW |
| 2 m | 389.72 m (+0.28) | -1.99 | 101.4 | 0.34 / 0.64 | 0.54 MNm | 1.15 Hz | 1.96 | -0.12 m | 3.12 GW |
| 4 m | 391.72 m (-1.72) | -3.99 | 106.0 | 0.34 / 0.64 | 0.46 MNm | 1.01 Hz | 1.64 | -0.23 m | 2.71 GW |
| 6 m | 393.72 m (-3.72) | -5.99 | 112.0 | 0.34 / 0.64 | 0.41 MNm | 0.88 Hz | 1.42 | -0.35 m | 2.37 GW |
| 4 m, released frame (B) | as above | as above | 100.6 | 0.41 / 0.66 | 0.96 MNm | 0.98 Hz | 1.57 | -0.23 m | 2.71 GW |

At 46.1 MN the worst hull utilisation is 1.32 (0 m), 1.30 (2 m), 1.29 (4 m), 1.29 (6 m): the shift does not close the higher rating.
Each metre of shift adds about 0.8 t of trunk, header and service runs (PROTOTYPE, four engines); the four-burn sensitivity
(-1.28e-6 c/t) makes every listed mass change negligible for the mission (< 2e-5 c). HOT-blade plume deposition is already below the
4.63 GW allowance at 0 m; its reduction with distance is a margin, not a need. Removal passages, the L4 carriage travel (0.99 m, hoop
limit 1.09 m) and the 10°/30° plume cones move with the cluster; the stern Lance root and its 0.01 m margin do not, which is why the
shift conflicts with DPA-3 and DPA-6's hand-off. The shift is shown in the review file (frame 20) for judgement, not proposed.

## 6. Thermal and radiator boundaries

No member enters the inter-blade space forward of RADIATOR_AFT (x -166.49): a member there would see the 1800 K HOT blades and sit
near 1,270-1,500 K, beyond titanium. That excludes the "forward landing" the sketch's red diagonals might suggest; the triangulation
is made aft of that line instead, by the aft ring. The LOW tabs stay at 320 K and keep area, planes and radii; only their station
moves (H2). No radiator area, view factor or boundary is changed by CT.

## 7. Clearances in the review file

`results/clearances.json` measures every new part against the visible built ship (BVH, 3 m search): `min_clearance_m` along the
member span with 1.2 m end fittings excluded, `ends_*` including them.

- Crown, both stations: no built part within 3 m of any member span. At the end fittings the A-frame and girder feet touch hardware
  mounted on the thrust ring: `CL_INSTRUMENTATION_sensor`, `CL_SERVICE_service` and the aft RCS pod `Ext_RCS_Aft_3` (az 270) and
  `Ext_RCS_Aft_1`. The production hub struts touch the same sensor bracket, so this is the existing thrust-ring congestion; the node
  fittings need detailing around the RCS pods (successor work).
- Habitat: tabs 0.23-1.18 m (He-3 tank O7, farm deck, collar:15), legs clear along the span; leg heads meet the LOW front cell at the
  chord node (the designed joint) and feet the hull busway (section 3).

## 8. Limits of this screen

- Linear static beam FE (`src/wayfarer/fe_frame.py`), Crown on a hull stub fixed at the trans tops and the spine (PSA pickups
  included); no whole-ship stability, no damaged-bypass case, no joint, fatigue or thermal-stress analysis. Passing here is not
  structural verification; the verified rating stays 21.77 MN (#22 SR-22-1).
- The bypass collar change is checked in one sector only; the PSA archive cannot move nodes generically (the harden4 `[[repoint]]`
  route is SH-01-specific), so the whole-ship lambda and lambda_damaged with the inclined legs are OPEN.
- The Fiji field load is OPEN; LC5 uses the Vertex nominal value only to show sensitivity (it is not governing).
- Masses are fully stressed walls with drawn radii; no node, fitting or secondary mass.

## 9. Owner decisions

- **H1.** Take the Crown thrust girder with A-frames (CT) at the released station into a whole-ship PSA re-verification goal (it would
  then go to production geometry through the normal loop)? Recommended.
- **H2.** Move the LOW tabs forward over the farm (HD tabs) subject to a WSI thermal check of the He-3 tank and deck view, or keep
  them over the rings and take only the leg reroute? Recommended: leg reroute now, tab move only after the thermal check.
- **H3.** Keep the Crown at its released station (recommended), or open a DPA-3/DPA-6 change to move the stern Lance so that a 2 m
  shift fits? Shifts beyond 2.28 m need an envelope decision as well.
- **H4.** Open a successor goal for the 43.4-46.1 MN ratings: hull longeron and node upgrade with the girder, and a reconciliation of
  the FDA thrust-structure ledger (~50 t) with the screened Crown mass (~100 t at 21.77 MN).
- **H5.** Release: this pull request adds only `lab/variants/habitat-crown-bracing/` and its `lab/README.md` row; it changes no
  production geometry. It merges only on your revision-specific authorization.
