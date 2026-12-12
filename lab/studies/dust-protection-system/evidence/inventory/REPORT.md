# DUST-2: whole-ship protection inventory and interface audit

Issue #63, program #61 (DUST). A supporting evidence record for the future study entry `lab/studies/dust-protection-system/`; the
DUST synthesis (#65) owns that entry, its NOTES and its index row, so this folder has no lab header. Research only: no geometry, parameter,
canon, register, Drive or website change, no new calculation of efficacy, and **no protection credit of any kind**. Model base: main 3eeb8ab.

Everything below is in `inventory.json`, written by `inventory.py` (standard library, under 1 s). It reads, never recomputes: canon
statuses from `data/wayfarer_3d.toml` and numbers from the DPA result files, each pinned by the `inputs_hash` it carries (a changed result
refuses to build). Tables for the synthesis: `elements.csv`, `states.csv`, `interfaces.csv`, `gaps.csv`. Diagram: `architecture.svg`.
Lab test: `tests/test_inventory.py` (outside CI).

**Two records, never mixed.** RELEASED is the production ship on main. CANDIDATE is the DPA lab set: L4 carriages (DPA-2), EYE turrets
and stern Lance (DPA-3), the Brow closure (DPA-6), and the proposed protective plume FD-DPA-P. Nothing in CANDIDATE is adopted (DPA-6
recommends I1: keep everything a lab candidate). **Classes** as in the DPA program: SOURCE (canon via the parameter file), MODEL (read from
a DPA result), CANDIDATE, OPEN, SPECULATIVE.

## 1. Answer

- **The ship already has a layered forward defence, and only a forward one.** Nineteen elements in all. Bow first, a grain meets, in
  the canon engagement order (`forward_defense.order`, BASELINE): Eye/Seraph avoidance, the Dustbreak Veil, the disruptor layer with its
  bumper plates, the forward Dust Lance and its charged-matter field, the recessed EYE and regenerative Brow, and the protected shadow. The
  Aegis Crown acts beside that chain, close in. Every one of these layers trails the ship when it brakes engine first.
- **Engine first, nothing has a stand-off, in either record.** The DPA candidate adds a stern Lance, a wide plume pose and the proposed
  plume umbrella, all of which act only on charged matter or are credited zero. Passive stern protection (DPA-1 D5), the only element that
  could carry the Science Baseline in braking, does not exist yet. On the DPA-4 reference leg the leading stern takes about **21 (engine
  fronts) and 61 (stern disc)** expected breaching grains, inbound through the Kuiper belt **17,239 and 49,529**, against the 0.1 rule.
- **The Brow is not closed either.** Bow first, grains above about 7 µg defeat the 2 m stand-off at cruise: **6,714** expected breaching
  grains on the reference leg (the dust-impacts gap, unchanged by DPA).
- **Observation and protection pull against each other everywhere.** Every open EYE window takes hits (10.6 grains above 100 J per hour
  at 5 AU for four windows, NOMINAL); turret heads deployed for survey stand outside the Brow shadow; no sensor in either record sees along
  the velocity while braking under thrust (the plume cone blinds 32 degrees around it in WIDE); the Veil may sit in the EYE view (OPEN).
- **The candidate removes the ship's only modelled dust-flux sensing and its only passive forward view.** The Brow closure retires the
  wells (and their passive view through open eyelids) and the 24 local EYE lances, whose tips carry the impact-plasma counters that cue the
  lids. Stowed turrets are blind 70 degrees forward; at power loss the candidate ship is blind. **No element in either record senses dust
  independently of the EYE**: the survival terminals, star trackers and hazard alarms carry attitude, communication and crew alarm only.
- **Coordination is sound, efficacy is not shown.** The candidate coordinates every mechanism through one `PROTECTION_STATE`, never through
  shared hardware, with engines-off motion, latched-before-burn and fail-safe rules. That is an interlock architecture; it proves no
  protection.

![Architecture](architecture.svg)

## 2. Inventory

Standing: PRODUCTION (released), CANDIDATE (DPA lab), PROPOSED_FD, OPEN (needed, does not exist), RETIRES (production, removed by the
candidate). Canon status is the parameter file's own. Full rows: `elements.csv`.

| ID | Element | Acts on | Released | Candidate | Canon status (SOURCE) | Gates |
| --- | --- | --- | --- | --- | --- | --- |
| E01 | EYE/Seraph cue and avoidance | information, resolvable objects | PRODUCTION | PRODUCTION (turret-cued) | order BASELINE | H04/AG-015 cases OPEN |
| E02 | Dustbreak Veil | neutral grains, far ahead | PRODUCTION | same | WORKING; parameters OPEN | Eye 40!E34; bow first only |
| E03 | Aegis Dustbreak Crown | tracked neutral threats; seeds E02 | PRODUCTION | same, cued by a deployed turret | WORKING; engagement LOCKED; open OPEN | OD-021, OD-022 |
| E04 | Disruptor layer | neutral grains, 2 m stand-off | PRODUCTION | same | WORKING; stack OPEN | OD-014; fails above ~7 µg at cruise |
| E05 | Bumper facing plates | neutral grains, first contact | PRODUCTION | 242 to 246 plates | PROTOTYPE | no impact rating |
| E06 | Regenerative Brow | the layer's cloud | PRODUCTION | same | WORKING; escalation BASELINE; repair OPEN | OD-014, OD-019 |
| E07 | Forward Dust Lance | axis first contact | PRODUCTION | same | WORKING | OD-017 |
| E08 | Forward diversion field | charged/ionised only | PRODUCTION | same | WORKING; boundary LOCKED; field OPEN | OD-018, zero credit |
| E09 | Recessed EYE wells | protects optics; 4 open ports | PRODUCTION | RETIRES | WORKING | G1/G2, OD-020 |
| E10 | Local EYE dust lances (24) | charged matter; flux counters | PRODUCTION | RETIRES | PROTOTYPE; field OPEN | OD-018 |
| E11 | Deployable EYE turrets | information | absent | CANDIDATE | none | G3, B2, B3 |
| E12 | Brow closure | removes the 4 ports | absent | CANDIDATE | none | B1-B5, G5 |
| E13 | Protected shadow, attitude | geometry | PRODUCTION | same | order BASELINE | OD-015; none engine first |
| E14 | Fiji L4 carriage | plume shape only | fixed pose | CANDIDATE | none | pin share, field solve, I3 |
| E15 | Protective plume FD-DPA-P | claimed charged residue | absent | PROPOSED_FD | none (row not registered) | zero credit, I5 |
| E16 | Stern Dust Lance and field | charged matter | absent | CANDIDATE | none | OD-018, #57, I4 |
| E17 | Passive stern protection | neutral grains | absent | OPEN | none | D5, unsized |
| E18 | Emergency awareness | attitude, comms, alarm; no dust | PRODUCTION | same | survival rows PROTOTYPE | no dust sensing |
| E19 | Repair escalation | after the fact | PRODUCTION | turret heads need a service item | escalation BASELINE; repair OPEN | OD-019, B4 |

Ship areas: the Brow and its rim (E02-E10, E12, E19), the Brow aft face (E11), the four engine ends and the cluster hub aft face (E14, E16,
E17), everything aft of the Brow (E13), hull, refuge and sector bulkheads (E18).

## 3. Flight states

The DPA-4 protection modes, with the face that leads. Condensed here; every element and both records are in `states.csv`.

| State | Leads | Released: what acts | Candidate: what changes | Residual (MODEL, NOMINAL, reference leg unless noted) |
| --- | --- | --- | --- | --- |
| Stowed, docked, EVA | none | fields off, lids closed | turrets stowed, Lance stowed, L4 narrow | none at docking speeds |
| Acceleration | Brow | full forward chain; wells open | ≥1 turret deployed and latched before the burn (B3) | Brow gap (6,714 grains over the leg) |
| Coast | Brow | full forward chain; wells open | turrets stowed: blind 70° forward | as above |
| Coast survey | Brow | wells open | turret FORWARD, lid open; heads outside the shadow | windows 10.6/h at 5 AU; 0.64 hits over the leg |
| Flip (300 s, engines off) | whole side | nothing on the side; wells watch the turning velocity | L4 to WIDE (190 s), stern Lance deploys, turrets swing out at the end: no forward watch | 0.35 (reference), 1,639 inbound |
| Braking | engine fronts, stern disc | nothing with a stand-off; wells closed | L4 WIDE, stern Lance FIELD_ON, turrets OFF_AXIS, plume drawn | 21.3 and 61.2; inbound 17,239 and 49,529; cowls 155 inbound at 5 mm |
| Off-axis observation | either | wells bow first only | turret OFF_AXIS (145° polar), or a narrow-mode pause | never along the velocity under thrust |
| Engine out (diagonal pair) | stern | as braking | lit pair WIDE, safed pair latched; 30° cone | under the 21.77 MN cap the pair keeps the flow: braking time unchanged (DPA-4) |
| Power loss | whatever leads | fields decay; eyelids give a passive view | turrets spring-stow (blind), L4 latched, Lance braked, fields decay | 5 h unlit; engine fronts 21.7 |

**Legacy well removal and local EYE lance retirement.** Both are CANDIDATE only (E09, E10 retire with E12). With them go the passive
forward view, the four open ram-face ports (open share 1.52 % to 0.42 %) and the 24 flux counters. DPA-4 and the film still carry a `wells`
channel; it retires with the closure (interface `PROTECTION_STATE`).

**Permissible interlocks (CANDIDATE, from DPA-2/DPA-3).** L4 carriages, turret arms and the stern Lance move only with the engines off;
L4 thrust only with all eight pins confirmed, no mixed pose except a deliberate diagonal pair (a mixed pose makes a 16.6 MN m couple);
turrets latched at 0 or 180 degrees before any burn (the gimbal may slew under thrust), lid open only latched deployed, at most two
deployed outside budgeted survey windows, stowed for docking, EVA and engaged Crown sectors; the Lance field only deployed and latched,
never DOCKED or EVA, Lance stowed for engine removal. Fail-safe: L4 latched, turrets spring-stow with lids closed, Lance braked, fields
decay. The flip is the only reconfiguration window, so **no switching under thrust is assumed anywhere** (program constraint).

## 4. Interfaces

Full rows: `interfaces.csv`.

| Interface | Producer | Carries | Rule | Open conflict |
| --- | --- | --- | --- | --- |
| `PROTECTION_STATE` | DPA-3, DPA-4 | attitude, velocity, thrust, dust vectors; mode | by state, never shared hardware | legacy `wells` channel |
| `DFC_L4_CARRIAGE` | DPA-2 | position, plume mode, latch | zero-thrust motion, one pose | pin load share; armour flux ×1.11 |
| `EYE_TURRET_0j` | DPA-3 | mode, pointing, lid | engines-off swing, latched before burn | turrets carry the only optics (B3) |
| `STERN_LANCE` | DPA-3 | extension, field | engines-off, never DOCKED/EVA | 0.01 m envelope margin; #57 aft shift |
| `BROW_CLOSURE` | DPA-6 | which Brow parts exist | wells, lances, H02 path, outer truss go together | retires owner-accepted H02 path; G1/G2 |
| `FIELD_STATES` | parameter file | field on per configuration | on in COAST, LOW_THRUST, HIGH_POWER, FIRST_IGNITION | configurations are not the DPA-4 modes: flip and braking map by judgement |
| `CROWN_CUE` | E01 | track, sector, engage | ≤4 sectors, inside r 45 m | cue source moves to a deployed turret (G4) |
| `EYE_OPTICS` | LOCKED facets | 4 × 2.5 m | no fifth sensor | candidate moves them (G1, B2) |
| `DEFENSE_POWER_HEAT` | parameter file | Crown 10-20 MW, field services OPEN | warm ~450 K loop, never the hot blades | OD-022; no power line for the stern Lance field |
| `PLUME_EXCLUSION_CONE` | DPA-2/3 | 12°, 32°, 30° blind cones | display half-angles only (D6) | no view along the braking velocity |
| `ENGINE_REMOVAL` | released cluster | passage at r 24 m per engine | stern Lance stowed | passive stern protection must keep it |
| `BROW_SERVICE` | crawler, drones, EVA | plate and panel exchange | no ram-face work under drive | turret-head service item (B4) |

## 5. Coverage gaps

Numbers are MODEL values read from the files named in `gaps.csv`; nothing is credited to any field, plume, Crown, Veil or avoidance.

| Gap | States | Face | Record | Figure | Decision it waits on |
| --- | --- | --- | --- | --- | --- |
| GAP-BOW | acceleration, coast | Brow | both | 6,714 over the reference leg | OD-014; HIGH dust as risk or gate |
| GAP-FLIP | flip | whole side | both | 0.35 reference; 1,639 inbound | flip timing, OD-015 |
| GAP-STERN | braking, engine out | engine fronts, stern disc | both | 21.3 / 61.2; inbound 17,239 / 49,529; a delta would have to remove 99.998 % (DPA-1, unthrottled leg) | D5, FD-DPA-P, OD-018 |
| GAP-COWL | braking | stowed turret cowls | candidate | 155 inbound at 5 mm | cowl band, D5 |
| GAP-WINDOW | survey, acceleration | open windows, deployed heads | both | 10.6 windows and 2.0 heads per hour at 5 AU | OD-020 lid duty, survey budget |
| GAP-VELOCITY | braking | observation along the velocity | both | 32° blind cone (WIDE) | engines-off look windows |
| GAP-AWARE | flip, power loss, coast | independent awareness | candidate | stowed turrets blind 70° forward, 40.5 % of the sky | B3, G4, DUST-4 |
| GAP-POWER | power loss | every active element | both | 5 h unlit; engine fronts 21.7 | OD-018 stored energy, OD-022 |
| GAP-VEIL-STERN | braking, flip | stand-off cloud, close-in defence | both | none recorded (OPEN) | DUST-4 |
| GAP-MISSION | braking | mission budget | candidate | wide braking ≈ 379 t; MAT2 margin 52 t; DPA adds 9.7-15.5 t | four-burn vs single leg kept apart |
| GAP-CANON-ORDER | all | engagement chain | candidate | the BASELINE order names the recessed EYE | B2 owner-workbook change |

## 6. Protection versus observation

- A window that looks takes hits: the same 2.5 m apertures in wells or turret heads, so the bow-first window rate is unchanged by the
  closure; a deployed head and arm add exposed body outside the shadow (2.0 grains above failure per hour at 5 mm, 5 AU).
- The wider the plume (the candidate's protective pose), the wider the blind cone: 12° narrow, 32° wide.
- Crown engagement needs a cue, and in the candidate the cue needs a deployed turret; deployed turrets must stow in engaged sectors.
- The Veil may interfere with the EYE (OPEN, Eye 40!E34).
- The released wells trade sky coverage (11 %) for protection; deployed turrets see 71.7 % (66.4 % with wide plumes) but stand in the
  stream.

## 7. For the synthesis (#65)

Facts it can use without re-deriving: the element list, the two records, the canon order, the interlock set, the interface rows and the
gap matrix above, each traceable to a pinned file. Open decisions it inherits (none decided here): FD-DPA-P, D5, OD-014/015/017/018/019/
020/021/022, B1-B5, I1-I5, G1-G5, H04/AG-015. Questions this audit raises, not answers: whether any element can take a stern role
(GAP-VEIL-STERN); whether an independent, passive dust-flux and forward-view capability is needed once the wells and EYE lances retire
(GAP-AWARE); and how the parameter-file field states should map onto the DPA-4 flip and braking modes (`FIELD_STATES`).

## 8. Boundaries

No overlap with #57 (structure, Crown thrust transfer) or #59 (film): neither their files nor their geometry are touched. No real-world
weapon engineering: the Crown and Veil appear only by role, canon status and gate. The 0.016 c target, the 21.77 MN verified rating, the
2,400 K ceiling, the 390 m envelope and the single-leg versus four-burn distinction are carried as the sources state them.

## Sources (all at main 3eeb8ab)

- `data/wayfarer_3d.toml` `[forward_defense]`, `[forward_shield.bumper_facing]`, `[forward_shield.eye_lances]`; docs/MODEL.md forward-defense,
  EYE, Crown, survival-envelope rows; TODO H02-H05.
- DPA-1 `lab/studies/directional-protection/results/dpa1.json` (1fff304ea7bbaf74); DPA-2 `lab/variants/fiji-exhaust-modes/results/dpa2.json`
  (1d355552535d58b4); DPA-3 `lab/variants/eye-lance-modes/results/dpa3.json` (de25c79a27ecd07e); DPA-4
  `lab/studies/mission-replay/results/dpa4.json` (d9f05f0d9d3053e4); DPA-6 `lab/studies/dpa-integration/results/dpa6.json`
  (93ab42dc438b92fc); Brow closure `lab/variants/brow-eye-closure/results/closure.json` (acf6d7262a930491); their REPORTs.
- `lab/studies/dust-impacts/NOTES.md` (the 2 m stand-off limit at cruise).
