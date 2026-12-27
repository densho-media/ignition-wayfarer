# Wayfarer baseline record (Baseline consolidation 2, issue #34)

The authoritative state of G.U. WAYFARER 001 on `main`, what is production, what is a candidate and what is history, and which goal
owns each open item. Recorded 2026-12-08 against main `1b79fbf`; the consolidation itself changes no geometry, parameter, canon or
Drive row. `docs/MODEL.md` describes the model in detail; TODO.md holds the open work; this file is the index between them.

## 1. Production configuration

| Item | Value | Source |
| --- | --- | --- |
| Revision | main `1b79fbf` (the #24 squash) plus this consolidation, which touches no model input | `git log` |
| Geometry baseline | `references/baseline_hardening_reconcile_22` (accepted with #22); a fresh build of `1b79fbf` diffs 0 changed, 0 added, 0 removed against it | `references/baselines.json`; run `runs/b34-quick` (local) |
| Architecture | WSI-1.1, released d4fbf6e (2026-12-04), Track F / PROTOTYPE fiction development reference | `lab/studies/wsi-architecture/REPORT.md` |
| Propulsion | Distributed Fiji Crown, configuration FICTIONAL_PRODUCTION (`WF-DFC 1.0.0`), released by #21 (d5869fd): four Fiji engines, hub district 1,100 t, 0.25 g sizing | `data/architecture/fiji_crown.json`; `lab/studies/fiji-drive-architecture` |
| Primary structure | the PSA hardened record `P4_WSI11i2h_byp` as drawn (SH-03 collar fix), verified at 21.77 MN: lambda 2.97, f1 0.106 Hz, bypass >= 1.50; released by #22 (72f6af6); outer beams, engine frame and heavier walls for 46.1 MN added by OF-1 (`data/architecture/outer_frame.json`) | `lab/studies/hardening-reconcile`, `references/evidence/hardening_reconcile_22.json` |
| Crew systems | production acceleration couch (#6, b0e426c) on the burn stations (#24, 1b79fbf); burn care and habitability (#18, 23a3805); Burn Stack canon (#17, c25ba40) | docs/MODEL.md |
| Ship figures | body 355.988 m drawn (render label), 13 m body diameter, three HOT blades 172.3 x 30.5 m, 4,978 m2 net hot area each; departure 18,811 t, dry 8,269 t (FICTIONAL_PRODUCTION ledger); design crew 12 | preview labels; `fiji_crown.json` ship |
| Mission | 0.016 c intended maximum; release compromise four-burn full return at 0.0157 c with no emergency reserve left | `fiji_crown.json` missions; docs/MODEL.md "Distributed Fiji Crown" |

Accepted assumptions that the production rests on (owner decisions, each recorded in its source): WSI-1.1 as the common baseline
(2026-12-04); Concept D, treatment D2 and root R3 for the drive (2026-12-05); the 0.25 g sizing of the 1,100 t district (FT-P3-02,
PROPOSED in the register); the structure calculated for the full 46.1 MN with three outer beams (OF-1, `lab/studies/outer-frame`; the burns of the mission replay stay at 21.77 MN); the 341.93 m /
~374 m length envelope as a working prototype (2026-12-03, DEV-10); crew 12 by design, 6 for the story only (2026-11-08); ship first,
story adjusts later (2026-11-09). The four-engine canon amendment, the register revisions and the 0.0157 c compromise are not adopted.

## 2. Production, candidates, history

| Class | What | Where |
| --- | --- | --- |
| Production | the configuration in section 1 | `data/`, `src/`, the geometry baseline |
| Model candidate | MAT2-F structure (recommended option B on #23, not adopted); LIGHTWEIGHT_DEVELOPMENT (800 t + MAT2, never the baseline); Fortress-F braced core (conditionally qualified research configuration) | lab/studies/mat2-integration, `fiji_crown.json`, lab/variants/fortress |
| Model candidate (directional protection) | program #45: L4 exhaust poses (DPA-2), deployable EYE turrets and stern Lance (DPA-3), the 0.016 c replay and film (DPA-4, DPA-5), the Bow Shield closure behind the turrets (DPA-6); none selected for production | lab/variants/fiji-exhaust-modes, eye-lance-modes, brow-eye-closure; lab/studies/directional-protection, mission-replay, dpa-integration |
| Model candidate (story) | First Ignition endings A1-A5 (CANDIDATE, author decision) | lab/studies/first-ignition-d/DECISION_PACKET.md, #25 |
| History | ISSA (8b30b71), PSA (d6c7861), the WSI convergence and WSI-MAT2 it0; FDP-1, the four-burn tiers, the FDP-1 problem map and Breakthrough Lab (SUPERSEDED by the Fiji Crown, decision D2 below); the Vertex studies (PARKED); the earlier variants | `lab/README.md` |

## 3. Open items and their owners

| Item | Owner |
| --- | --- |
| MAT2-F adoption: option A keep / B adopt at 21.8 MN as its own protected goal (recommended) / C defer | #23 (decision packet; owner decision open) |
| SR-22-1 joints, fatigue and creep of the outer frame at 46.1 MN, SR-22-2 f1 with the Fiji district, SR-22-3 pickups, R3 flange ends and the explicit-fittings shortfall | successor goals of #22 (TODO A) |
| First Ignition canon (A1-A5) and the 6.0 vs 6.35 y conflict | #25 (author decision pending; not a dependency of #34) |
| Canon amendment (four engines), register revisions FT-P3-02/03, FT-15, FT-P6-D, the 0.0157 c compromise, FT-15 ceiling, radiation gap 1,843x, field dump | owner; TODO A "Distributed Fiji Crown: open items after the release" (each needs its own authorized goal) |
| Directional protection integration: Bow Shield closure B1-B5, options I1-I5 (EYE canon move, L4 mechanism, stern Lance, Fiction Delta rows), passive stern protection | #51 decision packet (lab/studies/dpa-integration); TODO H05, XR-2 |
| WSI-1.1 engineering gaps (WSI-P09, P13/P15, P17, P18, P19, P21b, P28, D2 seats, T1-B) | TODO A |
| Site ship thumbnails still show the pre-WSI-1.1 ship (01a58ff) | TODO O, WOS-UX follow-ups |
| "Candidate" wording left in `fiji_crown.json` status and the public Fiji Crown heading | TODO A (next FDA data revision) |
| FORTRESS carried-forward research XR-1..4, experiences XE-1..4, couch XP-2, burn care XP-3 | TODO X (each starts only as an authorized goal) |

## 4. Research archive and reproducibility

Every branch-only result that a kept study, a data file or a register row cites is now in `lab/`, with a manifest that records each
file's source commit, path and sha256 and whether it was copied:

| Archive | From | Use |
| --- | --- | --- |
| `lab/studies/primary-structural-architecture/frozen/` + `pins/` | PSA d6c7861; WSI 53c7a74, 5a4d7c1, 90b3dfd, 2bc640a; ISSA 8b30b71 | runs the PSA tools unchanged for mat2-evidence, hardening-reconcile and mat2-integration (`psa_env.py`, `run.py`) |
| `lab/studies/wsi-architecture/archive/` | WSI 6067e91; WSI-MAT2 6c392f9 | the `wsi/` scripts and records that data/architecture and docs cite; the WSI-MAT2 it0 point and Luna Yard industrial draft |
| `lab/studies/ship-systems-architecture/archive/` | ISSA 8b30b71 | the ISSA scripts, inventory and results that `data/systems.toml` and the technology register cite |
| `lab/studies/fiji-drive-architecture/pins/` | FDA f02bb7a, a262613, f786957 | the exact `fda3.json` / `fda5.json` states that first-ignition, first-ignition-d, fortress-qualification and the register cite |

Verified on a clone that holds only this branch (no development branches, no fetched pins): the PSA-dependent scripts reproduce
their committed results (section 6), and `lab/studies/vertex-closure/vertex-2-8` reads dust-impacts from main instead of its deleted
branch. Documented exceptions, none of them actionable work: the mat2-evidence control closure `P4_CUR_WSI11h_byp` was never committed
(its results are; the archived chain rebuilds it); `wsi/p27_structure.py` is on no branch; Breakthrough Lab's `compute.py` needs T00
commit 030fc14 and `fdp1-requirements/check.py` its record branch 8e13aa, both deleted before #34; `.blend` review files stay in the
project files by rule. The branch retirement inventory is in `lab/README.md` "Branches".

## 5. Decisions for the owner (on the consolidation pull request)

- **D1 Branch deletion.** Every remote branch in the inventory can be deleted without losing anything a kept result needs. Recommended:
  delete them all except `main` once this pull request is on `main`; deleting is the owner's action and is not done here.
- **D2 Lab status.** fdp1, four-burn-mission, fdp1-requirements and breakthrough-lab are marked SUPERSEDED by the Fiji Crown in this pull
  request (their Engineering pages say so once deployed). Recommended: keep. The alternative is to leave them ACTIVE with their stale owner
  questions, or to mark them PARKED.

## 6. Verification and review package

Verification for this record: the full build of `1b79fbf` against the geometry baseline (0 changes); the PSA archive reruns
(`r3_mass` on the MAT2 closure: totals within 2e-8 t of the committed file; `fe_fda CUR S1`: every number identical; `diff_hardening`: identical member diff;
`verify_fe 72f6af6 prod`: members 1,650.99 t identical, lambda and f1 within 2e-10, bypass 1.75 / 1.50 / 1.54; it checks out the named
commit, so it needs main's history); the vertex-2-8 tests (8 OK); the unit tests (538 OK, 1 skipped).

Review images, all repository-backed (`references/evidence/baseline-2/`, `lab/studies/*/figures`), are listed with their configuration,
commit, view and limits in `references/evidence/baseline-2/README.md`.
