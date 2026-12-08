# Brow displacement investigation (Phase III closeout, owner 2026-12-03 §3)

Configuration: WSI-1.0, snapshot `work/wayfarer-systems-integration/results/final/psa_input_WSI-1.0.json` read from commit
90b3dfd (source 9c94eaf, frame wsi-research, production spec pinned at 6b863dd). Structure WSI10K_it0 with deck_shift 0.65 m and
MRU lane caps. The lead (WSI-0.1 at 2bc640a) is used as a comparison. Script `phase3/brow3.py`; results in `results/p3_brow/`.

## 1. Datum and what "412 mm" was

- **Datum.** The FE model is free-free with inertia relief, so a displacement only means something relative to a datum.
  - `handoff3` reported, for each X band, the largest |u − u(nozzle pickup 0)| over **all** nodes in that band.
  - `brow3` uses the mean of the four nozzle pickups (the thrust plane) as the datum.
- **The 412 mm is not the Brow.** It is the forward guide plane of the propellant farm at X 190.28 (`guide:20-tr` nodes, r ≈ 34 m),
  which dishes aft.
  - In WSI-1.0 the farm is 3.6 m longer, so its forward end moved from the "farm" band (X < 190) into the "Brow" band (190–200).
  - The lead shows the same dishing: 437 mm in its "farm" band.
  - It is a binning artefact of the zone table, not a change at the Brow.

## 2. Profile and districts (steady thrust at departure; axial shortening relative to the thrust plane)

| District | WSI-1.0 | Lead |
| --- | --- | --- |
| Thrust plane to thrust ring | 2 mm | 2 mm |
| Cage (ring to forward end frame, X 93.6) | 86 mm | 87 mm |
| Rotor bay and deck (frame to deck forward layer X 109.2) | 90 mm | 87 mm |
| Farm (deck to farm forward end) | 16 mm | 27 mm |
| Farm end to Brow structure (keel end) | −33 mm (forward) | −41 mm |
| **Brow structure relative to the thrust plane** | **≈ 160 mm aft** | **≈ 162 mm aft** |
| Brow equipment relative to its structure nodes (mount and local) | 2.5 mm | 1.8 mm |
| Brow lateral (all nodes in the band) | 18 mm | 27 mm |
| Brow tilt relative to the thrust plane | 0.041° | — |
| Farm guide plane dishing (local, relative to its station median) | 197 mm | ≈ 210 mm |

- Global compression of the push path, from the nozzles to the farm, makes up the whole Brow motion.
  - The cage and the rotor-bay/deck districts each carry about half of it.
  - About 10 300 t sits ahead of the deck, and that is what produces the compression.
- The Brow mount and the Brow equipment add almost nothing (2–3 mm).
- The "farm end → Brow" step is negative: the Brow structure sits about 33 mm forward of the farm-end guide average, because that
  average includes the dished guide plane.

### Other cases (WSI-1.0)

- **Depletion states.** Steady Brow lateral is 18 / 23 / 35 / 49 / 100 mm at left 1 / 0.75 / 0.5 / 0.25 / 0. Tilt is 0.037–0.041°.
- **Engine-out (3 of 4, quasi-static).**
  - Axial shortening is about 3/4 of nominal.
  - Tilt is 0.30–0.33°.
  - Lateral is 119 mm at departure and 560 mm dry. That lateral figure is the maximum over band nodes and includes a rigid
    rotation share.
  - It is a transient until the gimbals re-trim (seconds), not a steady state.
- **Startup and shutdown.** Peak = quasi-static × dynamic amplification. A step gives at most 2.0, so the Brow peak relative to
  the thrust plane is ≤ 0.32 m. `p3_dyn` measured elastic peaks of 0.25–0.30 m for a 2 s ramp.
  - The shutdown profile is to be derived in IV.4, not assumed. A longer ramp is not automatically better: in Phase III the 30 s
    ramp was worse.
- **Thermal** (`thermal3`, lead): hot-sector Brow bow 27 mm. A uniform +60 K soak grows the ship 147 mm, axial and slow.

## 3. Local fix for the guide-plane dishing (the actual interface issue)

The guide plane is strength-sized: Al 5083 tubes at minimum gauge (2.2 mm wall, r 0.08–0.16 m).

| Guide radius factor | Dishing | Added mass |
| --- | --- | --- |
| 1.0 (current) | 197 mm | 0 |
| 1.5 | 118 mm | +6.4 t |
| 2.0 | 77 mm | +12.9 t |

- This is a local problem with a local remedy: a deeper guide ring, or more out-of-plane depth.
- It does not call for reinforcing the ship.
- Whether to apply it depends on the slide travel the tank guide needs (next section).

## 4. Function-specific requirements, proposed to WSI (PROTOTYPE until WSI and the owners agree)

| Function | Quantity | Proposed limit | Current (WSI-1.0) | Status |
| --- | --- | --- | --- | --- |
| Forward impact protection (shield on the Brow) | shield to Brow structure, relative | ≤ 10 mm, ≤ 0.05° | 2.5 mm, 0.04° tilt | meets |
| Shield alignment with the velocity vector | Brow tilt, steady | ≤ 0.1° steady; ≤ 0.5° transient | 0.04° / 0.33° engine-out | meets (transient bound to be confirmed with the shield owner) |
| Sensors and observation (Eyes) | pointing jitter and offset | offset calibratable; elastic jitter ≤ 0.01° at > 0.05 Hz | first pair 0.098 Hz, ζ 0.005 | OPEN: needs a modal jitter estimate under TVC (IV.4) |
| Navigation (IMU, star trackers) | relative rotation IMU ↔ tracker | ≤ 0.02° or co-mounted on one rigid plate | not yet placed by WSI | OPEN: request WSI placement |
| Docking interfaces (Brow / forward) | relative motion during docking (coast only) | ≤ 5 mm, coast loads only | coast: negligible | meets (no docking under thrust) |
| Utility connections across Brow, farm and deck | relative axial travel | ≥ ±0.35 m slip/flex (steady 0.16 m × DAF 2) | 0.32 m peak | design rule |
| Thermal expansion interfaces | soak travel | ≥ ±0.15 m axial; guide slides ≥ cryo contraction + dishing | 147 mm soak | design rule |
| Farm forward guide slide | axial travel | cryo contraction (~0.35 m for an 80 m tank at 200 K) + guide dishing (0.20 m) | 0.55 m | WSI/tankage to confirm the slide stroke, or PSA adds +6–13 t local depth |
| Maintenance and structural access | gaps at robot rails and hatches | no closure under coast; ≤ 0.35 m relative under thrust | 0.32 m peak | design rule |

## 5. Conclusion

- **The Brow does not have a 412 mm problem.**
  - It moves about 160 mm aft relative to the thrust plane, which is the elastic shortening of the 330 m push path.
  - The Brow mount adds only 2–3 mm, and the tilt is 0.04°.
- The real local item is the farm forward guide plane, which dishes about 0.2 m. It is solved locally (+6–13 t) or absorbed by the
  slide stroke.
- The quantities the functions actually need are relative motions and rotations, listed in §4. They are proposed to WSI.
- The two OPEN items need IV.4 (jitter) and a WSI placement (navigation).

## 6. WSI agreement (2026-12-03 05:43Z, WSI branch 53f9109)

- WSI accepts all five limits in §4 as PROTOTYPE.
  - The 0.5° shield transient limit still needs the shield owner.
  - Eye jitter stays OPEN until IV.4.
- **Navigation:** the IMU and star trackers co-mount on one plate (≤ 0.02° relative) at the first-bending node, WSI-frame X 88.75.
  WSI places the plate in its next snapshot.
- **Guide slide:** production slide travel is 0.20 m, which is already short of the 0.315 m cryo contraction (DEV-05). WSI selects a
  0.60 m stroke (PROTOTYPE, DEV-05 / WSI-P18), which covers the 0.20 m dishing. **PSA adds no guide-plane depth.**
- WSI's TODO now tracks this as "Brow and guide-plane displacement", not as a Brow failure. **Closed for Phase III.**
