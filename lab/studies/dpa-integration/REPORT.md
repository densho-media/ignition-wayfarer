# DPA-6: directional protection, whole-ship integration and release review

Issue #51, program #45. Study: a decision packet. Nothing is promoted; no production geometry, parameter, canon, register or Drive row
changes. Every number is in `results/dpa6.json` (written by `integrate.py`, which reads the five program results and the Brow closure);
classes as in the program: MODEL, SOURCE, THEORY, CANDIDATE, OPEN.

## 1. Answer

The program delivered a complete, coordinated candidate: a translating L4 assembly on every Fiji engine (DPA-2), deployable EYE turrets
and a stern Dust Lance (DPA-3), a replayable 0.016 c leg (DPA-4), a captioned film (DPA-5), and now a Brow closed behind the turrets
(this review, `lab/variants/brow-eye-closure`). It is internally consistent: every subsystem has its own actuator, feed, controller and
passive safe state, all are coordinated by one protection state, and every geometry check on the built ship is positive.

**It is not ready for production adoption**, for reasons that are physical and source-bound, not presentational:

1. **Protection does not close.** With zero credit for the plume and the Lance field (FD-DPA-P and OD-018 OPEN), the leading stern still
   takes about 21 (engine fronts) and 61 (stern disc) breaching grains on the reference leg and thousands braking inbound, against the 0.1
   rule. Passive stern protection (D5) remains necessary and unsized.
2. **The protective plume costs the mission.** Flying both braking burns wide lowers the unadopted four-burn compromise from 0.0157 c to
   0.0152 c, the same loss as about **379 t** of dry mass. Even MAT2-F, which would close 0.016 c with a **52 t** margin, could not carry it.
   A four-burn 0.016 c mission with the protective plume does not close on any released or candidate ledger. The single-leg replay is
   unaffected.
3. **Thrust above the verified rating.** DPA-1 to DPA-3 screened 43.4 to 46.1 MN; the primary structure is verified to 21.77 MN (#22). The
   reference replay flies at 21.77 MN. Higher thrust needs Fortress-F or a re-sized structure (#57 compares both cases).
4. **Canon gates.** The Brow closure moves the LOCKED EYE telescopes out of the PHYSICS_LOCKED Brow wells (owner workbooks, G1, G2).

Recommendation: **I1** now (keep everything a lab candidate; #57 and #59 proceed on it), **I2** (Brow closure with the turrets as the
production EYE) after the closure decisions B1-B4 and the owner-workbook canon change, and I3-I5 each as its own protected release.

## 2. What exists, and its standing

| Piece | Result | Standing | Where |
| --- | --- | --- | --- |
| DPA-1 (#46) | architecture X1 + E1 + L1 + passive stern protection; FD-DPA-P declared, zero credit | owner D1-D6 accepted as candidate directions | `lab/studies/directional-protection` |
| DPA-2 (#47) | L4 retracts 0.99 m forward, latched, engines off; narrow and wide display envelopes | R1-R4 candidate directions | `lab/variants/fiji-exhaust-modes` |
| DPA-3 (#48) | four turrets aft of the Brow, stern Lance inside 390 m; no shared single points | Q1-Q4 candidate directions | `lab/variants/eye-lance-modes` |
| DPA-4 (#49) | 157 d rest-to-rest 0.016 c leg at 21.77 MN, seven scenarios, page `engineering/mission/` | P1-P3 candidate directions; published | `lab/studies/mission-replay` |
| DPA-5 (#50) | 99 s captioned film, edition 2 (edition 1 kept at 31ecd9b) | released as evidence; first edition historical | `lab/studies/mission-replay/film` |
| DPA-6 (#51) | Brow closure candidate and this packet | open: B1-B5, I1-I5 | `lab/variants/brow-eye-closure`, this study |

Selection: none of the above is selected for production. Integration: nothing is in `src/` or `data/`. Deployment: the lab pages of
DPA-1 to DPA-5 are public on the Engineering site; DPA-6 publishes only when this pull request is released. Deferred: section 6.

## 3. Interfaces

| Interface | Producer | Consumers | Reconciliation |
| --- | --- | --- | --- |
| `DFC_L4_CARRIAGE` | DPA-2 | DPA-4, DPA-5, #57 | wide thrust 0.94 x narrow at the same flow; no load case rises; L4 share on the pins OPEN; #57 keeps the travel and the removal passages |
| `EYE_TURRET_0j` | DPA-3 | DPA-4, DPA-5, Brow closure, #59 | with the closure the turrets carry the only EYE optics: observation continuity becomes a rule (B3) |
| `STERN_LANCE` | DPA-3 | DPA-4, DPA-5, #57 | an aft shift of the Crown in #57 moves the Lance root and tip; envelope margin 0.01 m |
| `PROTECTION_STATE` | DPA-3 rows, DPA-4 timeline | mission page, film | DPA-4 and the film still carry a `wells` channel (legacy Brow wells); it retires with the closure; both stay dated evidence until #59 |
| `BROW_CLOSURE` | DPA-6 | #57 (outside its Area), #59, H02-H04 | retires the H02 service path that TODO calls owner-accepted |

## 4. Ship budgets

| Budget | Reconciled value | Class | Source |
| --- | --- | --- | --- |
| Mass, Brow closure with turrets and stern Lance | -0.8 to +15.6 t against production, before OPEN removals | CANDIDATE | closure ledger |
| Mass, every DPA mechanism | 20 to 50 t band (L4 struts, pins, drives OPEN) | CANDIDATE | DPA-1 |
| Mass, passive stern protection | OPEN | OPEN | DPA-1 D5 |
| Four-burn speed per tonne | -1.28e-6 c/t; upper bands -2.0e-5 c (closure) and -6.4e-5 c (all mechanisms) | THEORY | DPA-1 |
| Four-burn with both braking burns wide | 0.0157 to 0.0152 c, about 379 t-equivalent | THEORY | DPA-1 |
| MAT2-F (not adopted) | 0.01607 c at the released tanks, 52 t margin | CANDIDATE | mat2-integration |
| Reference leg | 157.2 d, 6,439 t propellant, 0.169 g peak at 21.77 MN | CANDIDATE | DPA-4 |
| Thrust | verified 21.77 MN; candidate 43.4 (wide) and 46.1 MN (narrow) above it | SOURCE / CANDIDATE | #22, DPA-2 |
| Mixed L4 pose | 16.6 MN m couple, forbidden by interlock | THEORY | DPA-2 |
| Turret arm root at 0.306 g | 91.9 kN m; Lance in tension 7.2 kN | THEORY | DPA-3 |
| Brow truss | alternate outer-Eye truss to the base 12-spoke truss; sizing and FEA OPEN for both | MODEL | closure |
| HOT ceiling | 2,400 K, unchanged | SOURCE | FT-15 |
| L4 armour, wide pose | x1.11 flux (inverse-square screen; view factor OPEN) | THEORY | DPA-2 |
| Observation | wells 11 %; turrets 71.7 % deployed, 40.5 % stowed (blind 70 deg forward) | MODEL | DPA-3 |
| Exposure, reference leg | engine fronts 21.3, stern disc 61.2 breaching grains (rule 0.1), zero credit | CANDIDATE | DPA-4 |
| Ram-face open share | 1.52 % to 0.42 % with the closure | MODEL | closure |

## 5. Dependencies (none adopted here)

| Decision | State | Effect on DPA |
| --- | --- | --- |
| MAT2 (#23) | future candidate, option B open | its 52 t margin is below the DPA mechanism band and far below wide braking |
| Fortress-F | lab variant | the only modelled route to the 43.4-46.1 MN candidate thrusts |
| 21.77 MN rating (#22) | SOURCE | the reference leg flies at it; the unthrottled numbers are comparisons |
| OD-014 | OPEN | every closure, cowl and lid tonne is a band |
| OD-018 | OPEN | forward and stern Lance fields credited zero |
| OD-020 | OPEN | window, shutter and baffle solution moves from the wells to the turret heads |
| OD-021, AG-015, H04 | OPEN | Crown and AVA cueing needs a deployed turret |
| #57 | queued after #51 | keeps the L4 travel, the engine removal passages, the stern Lance root and the 0.01 m envelope margin, the plume cones and the turret line of sight |
| #59 | queued after #51 and #57 | second film edition on the reconciled geometry; DPA-5 editions stay as dated evidence |
| #25 First Ignition | author decisions open | not touched |

## 6. Integration options

| Option | What | Evidence | Owner action | Blocked by |
| --- | --- | --- | --- | --- |
| **I1 (recommended now)** | keep every DPA result and the Brow closure as lab candidates | this review | none | nothing; #57 and #59 proceed |
| I2 | Brow closure with the turrets as the production EYE | brow-eye-closure, eye-lance-modes | answer B1-B4; authorize the EYE canon change in the owner workbooks; then a protected-path production goal | turret optics (G3), observation rule (B3) |
| I3 | L4 carriage mechanism, no protection claim | fiji-exhaust-modes | accept the mechanism band and the OPEN pin rating; protected-path goal | pin share, strut and drive mass; #57 |
| I4 | stern Lance | eye-lance-modes | OD-018; the envelope rule | field OPEN; #57 aft shift |
| I5 | register the program's Fiction Delta rows (section 7) | DPA-1 to DPA-4 | authorize the protected-path register change | nothing physical; status PROPOSED |

Production adoption of any option is a separate protected-path change with the full pipeline, a new geometry baseline and the runtime
export; #51 authorizes none of it.

## 7. Fiction Delta and requirement rows (drafted, not written)

`references/fiction_deltas.toml` and `data/technology_register.toml` hold no dust, Lance, plume or EYE row today, so there is nothing to
duplicate. The program proposes four rows in the register's own format; writing them is option I5.

```toml
[[row]]
id = "REQ-DPA1"
kind = "REQUIREMENT"
title = "Protect the leading face in every flight state: bow first in acceleration and coast, engine first in braking"
evidence = "CANON"
where = "lab/studies/directional-protection/model.py"
status = "PROPOSED"

[[row]]
id = "SB-DPA1"
kind = "BASELINE"
title = "A fusion plume vaporises small grains but removes under 1e-5 of their momentum; the vapour still arrives"
evidence = "EXTRAPOLATION"
where = "lab/studies/directional-protection/results/dpa1.json:plume_screen"
maturity = "M2"

[[row]]
id = "GAP-DPA1"
kind = "GAP"
title = "Engine-first braking has no stand-off protection: thousands of breaching grains inbound against the 0.1 rule"
evidence = "ESTIMATE"
where = "lab/studies/directional-protection/results/dpa1.json:dust"
maturity = "M2"

[[row]]
id = "FD-DPA-P"
kind = "DELTA"
title = "Plume-coupled umbrella: in WIDE mode the reconfigured nozzle field turns the ionised residue aside"
evidence = "SPECULATIVE"
where = "lab/variants/fiji-exhaust-modes/results/dpa2.json"
maturity = "M1"
status = "PROPOSED"
```

FD-DPA-P must remove 99 % (outbound) to 99.998 % (inbound) of the breaching grains to meet the rule (DPA-1); its effectiveness is OPEN
and it earns zero Science Baseline credit. The Lance field stays under OD-018 and needs no new row until a model gives it a value.

## 8. Hand-off to #57

#57 reshapes the ring bay and the aft Crown thrust structure. The Brow closure lies outside its Area and needs nothing from it. On its
side #57 must keep: the L4 travel of 0.99 m and the 1.09 m hoop limit; the engine removal passages along each engine axis at r 24 m; the
stern Lance root on the hub aft face and its tip 0.01 m inside the 390 m envelope (an aft Crown shift moves both); the 10 and 30 degree
plume display cones; and the deployed-turret line of sight past rings and radiators (DPA-3 blockers list). If it cannot, it shows the
alternatives and asks.

## 9. Documentation reconciled in this change

- TODO H: new entry H05 for the Brow EYE replacement candidate; H02 notes that the closure would retire its service path; FSE and XR-2
  point at this packet. No duplicate goal: H03 (r24 publication) and H04 (Crown cases) stay as they are.
- `docs/BASELINE.md`: the DPA program appears among the model candidates and its open items with their owners.
- `docs/MODEL.md`: unchanged, because the production model is unchanged; the candidate lives in `lab/`.
- WOS: the two new lab entries publish on the Engineering pages through `tools/story.py` (no new page or navigation); the mission page
  and the film are unchanged and keep working.

## 10. Verification

See the pull request: the full released build, the closure diff and built-ship checks, the lab tests of both entries, the repository
unit tests and the Engineering site build. No geometry gate applies: no file in `src/` or `data/` changes, so the production geometry is
unchanged by construction.
