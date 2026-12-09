# WSI — Wayfarer Systems Integration (joint ISSA–PSA), Phase I

| Field | Value |
| --- | --- |
| Kind | integration study (work in progress) |
| Status | ACTIVE — WSI-1.0 closeout, owner review (owner brief 2026-12-02 15:31Z) |
| Question | Does one coupled ISSA + PSA spacecraft (Track F1) converge, and which structure and propellant layout close it? |
| Model base | ISSA WF-F1-C1.1 (8b30b71, SSI-1.1, register v1.2) + PSA Phase II c3138d8 / Phase III.0 1beb693; main 11f1e94 read only |
| Owner questions | collected in CP4 |

STUDY / PROTOTYPE, Track F working configuration, noncanon. Production geometry, `data/` parameters and Drive are unchanged.

## Ownership (one integration session)
This thread owns the joint configuration `results/wsi_config.json`, the coupled loop and the propellant candidates. PSA runs its
structural analyses in `work/primary-structural-architecture/phase3/` on its own branch, reads only the WSI config, and its results
are merged here. No other session edits shared geometry, configuration or mass.

## Run order
    python3 work/wayfarer-systems-integration/wsi/foundation.py     # CP1: wsi_config.json (WSI-0.1), wsi_cp1.json
Closeout (WSI-1.0; the PSA closure runs land in work/primary-structural-architecture/results/p3_closure/WSI10*.json):
    python3 work/wayfarer-systems-integration/wsi/reproduce.py                  # the 2bc640a lead rebuilt (exact)
    python3 work/wayfarer-systems-integration/wsi/final.py [start.json] [prefix]  # coupled resize -> results/final/final_loop.json, final_point.json
    python3 work/wayfarer-systems-integration/wsi/members.py --final <tag> wsi_members_final.json   # bypass members + checks
    python3 work/wayfarer-systems-integration/wsi/dynamics.py <tag>             # WSI-P08 / I-08 / spin scan -> results/final/dynamics.json
    python3 work/wayfarer-systems-integration/wsi/systems.py; he3.py; profiles.py   # D7/D8, D6, D4 at the final point
    python3 work/wayfarer-systems-integration/wsi/closeout.py                   # WSI-1.0 wsi_config.json, wsi_cp1.json, wsi_closeout.json
    /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python work/wayfarer-systems-integration/wsi/make_review_wsi.py -- --render
    python3 work/wayfarer-systems-integration/wsi/build_page.py                 # wsi.html (closeout section first) + wsi_register.json
Final tag WSI10K_it0 (loops: WSI10 from the lead, WSI10F + D6-D8 rows, WSI10G deck clear of the ring sweep, WSI10H MRU lane caps, WSI10J to 2 t, WSI10K radiator correction).
    python3 work/wayfarer-systems-integration/wsi/blades.py    # radiator angular reference, layout and re-verification -> results/final/radiators.json

## CP1 — shared foundation
- Config WSI-0.1 holds every §5 category once: coordinates, dimensions, topology (PSA H hub, 6 paired rails), materials, propellant
  and tanks (T-A), equipment and mounts (SSI-1.1), load cases (SSI + PSA LC ids), thermal interfaces, utility routes, maintenance
  envelopes, keep-outs, technology dependencies, structure (PSA by family), mission.
- Starting points reproduced:
  - S-ISSA C1.1: 9,078.4 t, 315.0 m (exact).
  - S-PSA Phase II H:hub:F1: 12,352 t (PSA's scaled coupling on CP4 stations, no farm resize).
  - S-COMB C1.1 + PSA structure: 13,212 t, 338.3 m, propellant 8,348 t, end accel. 0.456 g. C1.1's one-pass figure was 13,193 t;
    the difference (+19 t) is cryo and radiators re-iterated for the longer farm.
- Joint ledger closes to the coupled departure (13,212.0 t both ways). Two double counts removed: the production 150 t structure
  line (replaced by PSA's 1,222.9 t) and the production tankage rows (329.5 t, inside the re-solved tankage).
- Not yet physically satisfied: PSA global stability lambda 0.71 static / 0.68 follower against 1.95 (CP2).

    python3 work/wayfarer-systems-integration/wsi/coupled.py        # CP2: wsi_cp2.json (loop, ROM, rail materials, propellant, profiles)
    python3 work/wayfarer-systems-integration/wsi/members.py        # CP3: wsi_members.json (PSA TD-A members, checks, deflections)
    /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python work/wayfarer-systems-integration/wsi/make_review_wsi.py -- --render
    python3 work/wayfarer-systems-integration/wsi/remaining.py      # CP4: wsi_remaining.json (C-01, C-11, C-14)
    python3 work/wayfarer-systems-integration/wsi/review.py         # CP4: wsi_cp4.json (PSA closures reconverged, ledger)
    python3 work/wayfarer-systems-integration/wsi/build_page.py     # wsi.html + wsi_register.json

## CP2 — coupled architecture
- Coupling: about 3.9 t of departure per tonne of dry mass (propellant, tankage, cryo, radiators).
- PSA FE on S-COMB (TD-A, 1,157 t): lambda 0.63/1.02 (static/follower) at departure. TD-D is the lightest deck (976 t), TD-F (bypass) the stiffest.
- ROM (planar beam, f1 matched to the FE): the global beam is not the governing mode. The governing modes are local: farm walls and deck, the aft thrust structure, the hub.
- Rails in Track R CFRP-HM carry the stiffness for about 270-350 t less than Al. FT-10 (CNT) is a sensitivity only.
- Propellant: T-A stays. T-B costs +0.8 kt. G is not feasible outside the excluded zone.
- Profiles: 0.016 c 13.2 kt, 0.014 c 10.5 kt, 0.012 c 8.4 kt (ships sized for each).
- PSA audit 13:04Z: with thrust on the nozzle pickups, the lambda-closed HM designs fall to 0.72-0.80. Closure stays OPEN (runs *_noz).
  TVC spillover needs a notch filter or an IMU at the node; the 2x spin sits on the second bending pair.

## CP3 — integrated geometry
- 4,938 members checked. The hub-cone aft legs crossed the MRU lane; PSA omitted them, and the rail end stays at 92.0.
- Departure deflection: 47.8 mm radial (rule 50 mm), 619 mm axial (taken by the slides).
- REVIEW_WSI_CP3.blend has 16 view layers and is regenerated from the JSON (not in Git).

## CP4 — whole spacecraft
- C-01: dedicated 2.4 t shutdown store (Track R). The defense buffer keeps 209 MJ. The transient stays OPEN.
- C-11: He-3 at 3.0 K with the consistent density 61.6 kg/m3 and 8 % ullage allows +0.3 K. The EOS check is pending.
- C-14: LOW +350 m2 at the joint point; re-cool capped at 100 % with one loop lost.
- Full pipeline PASS, geometry diff 0 (runs/20261128T125441Z-pipeline).
- PSA nozzle-thrust closures (a43e132): bypass HM 1,275.9 t FE reaches lambda 1.95, but f1 is 0.091 Hz at departure (target 0.095). Hub HM is 1,413.5 t, f1 0.084.
  The reconverged bypass point is 13,615 t / 340.6 m, +3 % over the sizing point, so loads still have to be re-sized there. f1 closure is OPEN.
- PSA f1 continuation D_byp_ring_HM_nozf1 (a2d08ee): 1,284.9 t FE, lambda 1.95-2.01 and f1 0.0950 Hz at departure, so the structure closes.
  The reconverged point is 13,649 t / 340.8 m, +3.3 % over the sizing point. Still open: the forward end frame:14/diag:14 (local, a few t),
  a re-size at the new point, and TVC robustness (unstable with an aft IMU, 3x delay or damping 0.002).
- PSA lead D_byp_ring_HM_lead (dd6b3dd) closes the end fitting: 1,283.0 t FE, lambda >= 1.99, f1 >= 0.098 Hz, and no member is strength-short.
  The reconverged point is 13,642 t / 340.7 m. Still open: one re-size at the new point, and TVC robustness (notch or node IMU in Phase IV).

## Closeout — WSI-1.0 (owner brief 2026-12-02 15:31Z)
Owner decisions D1 (bypass TD-F), D2 (CFRP-HM / Al-Li / Ti), D3 (T-A, T-B alternative, G negative), D4 (0.016 c maximum), D5 (stiffness), D6
(conditional He-3 H1), D7 (dedicated store) and D8 (LOW growth) are implemented. WSI-0.1 is kept in results/history/.
- Reproduction: the 2bc640a lead D_byp_ring_HM_lead rebuilds exactly (1,283.03 t, lambda 1.99/2.04/2.15, f1 0.098/0.125/0.145 Hz).
- Converged point WSI10J_it1: departure 13,855 t, 341.8 m, installed structure 1,384 t (FE 1,336.5 t), dry 4,926 t, propellant 8,754 t usable
  / 8,929 t loaded, min lambda 2.10, f1 0.095 Hz at departure (governs), max utilisation 0.99, radial deflection 34 mm. Last change +1.8 t.
- Two member clashes found and fixed in the loop: the TD-D aft deck layer reached 0.42 m into the ring sweep (moved 0.65 m forward), and
  diag:14 / collar:14 reached 0.10 m into the MRU yard lane (constant-area radius caps on 14 groups). Together they cost about 47 t of
  structure and 180 t of departure, and f1 governs again.
- He-3 (D6): the +0.3 K band of the earlier H1 is invalid near the critical point (39 % / 28 % expansion); band cut to +-0.15 K, 8 % ullage
  holds; reference EOS check WSI-P09 open (no EOS library in the container).
- Store (D7): 2.96 t (pulse C-rate governs), 120 MJ usable, 7.4 MW; defense buffer untouched; C-01 transient open.
- LOW (D8): one-loop-lost growth is 1,161 m2 of faces (580 m2 planform; the 351 m2 start was planform at the ideal flux), placed by moving the
  LOW/WARM boundary 6.3 m aft; WARM rises to 489 K, above FT-09 451 K: owner chose WSI-D9 option A (489 K) 2026-12-02 20:06Z (register FT-09 revision).
- Open after the closeout: WSI-P08/P10 (GNC hardware, 2x ring-spin crossing), WSI-P09 (He-3 EOS), C-01 transient, RAD-R.
- Next task after owner review: promotion into data/ and the generators (production readiness list in wsi_closeout / the page).

## Radiator geometry correction (owner brief 2026-12-02 20:18Z)
- Root cause: ISSA wrote the blade planes as the literal (90, 210, 330), the storage sectors; production blades sit at
  prototype.radiator_phase_deg + 120 k = 30 / 150 / 270. WSI and PSA (c11) inherited it; the review blend drew 6 planes.
- Rule: one physical component, one authoritative geometry. `wsi/blades.py` is the one angular reference (reads data/wayfarer_3d.toml);
  final, closeout, members, make_review_wsi and PSA c11 read it. The review draws radiators with the production generators
  (revision.radiator / radiator_zones_geometry, extended for an L2 section); simplified WSI plates only in WSI_07B_THERMAL_ENGINEERING.
- Production code (backward compatible, geometry diff 0): radiator_zones.placed() accepts extra forward sections with expansion joints;
  revision.radiator_zones_geometry draws L2; inspect WF_THERMAL asserts blade rotation = plane angle, WF.RADIATOR count, zone cells on planes;
  tests RadiatorPlanes.
- Found while correcting: H6a return trunks inside the 3 m blade truss (-0.37 m) -> four-trunk column on the -z face (WSI-P15, -107.8 MW
  HOT reserve from root shading); LOW tabs through the bypass collar truss (-0.96 m) -> two single-face panels at +-1.0 m (WSI-P16, +7.16 t);
  EXT-TA moved from az 270 (blade root) to 210. HOT front 0.5 m aft for the L2/WARM joint (-44.5 MW). Reactive reserve 243.9 -> 91.6 MW.
- View factors are identical at both angular references (120 deg spacing; casing, rings, Brow axisymmetric).
- Bulkhead stays flat (L2 at 896 K forward); layer temperatures bounded, not solved (WSI-P13).
- Re-closure WSI10K_it0 from WSI10J_it1 (loop 6): departure 13,886 t (+31 t), structure 1,384.8 t, min lambda 2.07, f1 0.095 Hz, util 0.94;
  members 0 interferences (collar/split-tab gap 0.24 m, bulkhead stations clear); dynamics unchanged in kind (2x crossing at 10-20 % left).
