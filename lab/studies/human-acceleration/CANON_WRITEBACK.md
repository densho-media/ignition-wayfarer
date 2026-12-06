# Burn Stack: canon write-back decision packet (XA-2, issue #15)

| Kind | Status | Question | Model base | Open author questions |
| --- | --- | --- | --- | --- |
| Write-back proposal | FOR AUTHOR DECISION | Which parts of the FORTRESS Burn Stack work go into which canon workbook, in which exact rows, and with what standing? | main aa6e86b: `model.py`, `results/human_g.json`, `lab/studies/sustained-burn`, `lab/studies/human-sensitivity`, `lab/studies/acceleration-couch`, `references/fiction_deltas.toml` rows GAP-H1, FD-B01 to FD-B07, REQ-S1 | W1 to W7 (section 7) |

Nothing here is written to Drive and nothing here is canon. Every proposed row is for the author to enter, or to hand to
`wayfarer-drive-writer` with a written authorization naming file, tab and range. Drive was read on 2026-12-06 (live Sheets, not a
capture). Each row keeps three layers apart, because canon must never present one as another:

- **MECHANISM**: fictional, how a Burnmod works in IGNITION. Canon today holds names, order, source, failure solved and year; the
  mechanisms are this program's proposal (evidence SPECULATIVE, maturity M2, register status PROPOSED).
- **PROVISIONAL**: a number the human-acceleration model adopts. Written as PROVISIONAL so later work can move it; never LOCKED here.
- **EVIDENCE**: what measured physiology and physics say about the unmodified human, with its evidence class and source as read.

## 1. What canon says today (read 2026-12-06)

| Workbook › range | Text (abridged) | Status | Bears on |
| --- | --- | --- | --- |
| TOC `03_DOMAIN_ROUTING` rows 11, 38, 47 | Culture owns social meaning; Technology owns generic biomod mechanisms and progression; Wild Zones owns source provenance; a later biomod-science workbook may supersede mechanism detail | routing | where each row goes |
| Technology `98_DECISION_LOG` row 7 (2026-09-20) | "Biomod mechanism routing": Technology owns the generic mechanism overview | Established | same |
| Technology `30_BIOTECH_BIOMODS` A1:F12 | Era layers only (gene medicine, C.E.C. enhancement, Wild evolution, Seed integration ~Y18–180, classical modules "Burn, Rad, Void, Load, Repair, Frontier" Y60–250, synthetic integration Y180+, nanomedicine, Gene-Jockeys, heritable). **No Burnmod row.** Header A3:F3 = Layer, Mechanism, Era, Status, Owner, Boundary / note; last row 12 | Established | section 3 target |
| Wild Zones `08_BURN_SOURCE_MAP` A4:G12 | Seven modules, sources, failure solved, ~Y25 to ~Y120; full stack ~Y125–150; "mature mechanism belongs to Technology"; "Technology owns coexistence/integration" | ESTABLISHED (Neural Cradle OPEN) | names, mechanisms, couplings |
| Wild Zones `60_OPEN_VARIABLES` WZ-OPEN-05 | Exact Neural Cradle provenance: Iceland Reflex, Tibet Balance, Atacama Sight may contribute; do not silently lock | OPEN | W4 |
| Culture `40_BODY_BIOMOD` row 4 | Burn culture: seven Burnmods "Breath/Lung, Burn Heart, Vascular Flow, Web, Bone, Metabolic/Blood, Neural"; full stack mature before Y155 | Established | names |
| Culture `40_BODY_BIOMOD` row 5 | "The environment defines the body; occupation defines the stack" | Established | W6 |
| Tale `04_TECH_LINEAGE` row 9 | Full Burn Stack: Imani/Wild science lineage → biomod researchers → Laisa; "Crew can exploit strong acceleration without inertia disappearing" | LOCKED | section 5 |
| Tale `12_WAYFARER_CREW` rows 6, 15, 28 | Laisa: medical / biomod specialist; owns "biomods/Burn physiology … crew acceleration and workload limits"; burn-go gate 5 "Can the crew survive it?" with HOLD authority | LOCKED | section 5 |
| Tale `13_FIRST_IGNITION` row 7 | "Real inertia and body limits matter; Burnmods are part of survivability. Use Laisa/crew physiology to make acceleration tangible." | ESTABLISHED | section 5 |
| Tale `27_CREW_PHYSICS_STAGING` STG-006 | Rings stop, aft-down, "up to 1.5g"; no-go: "No invented event clock or 7-day couch confinement" | SCENE OPTION | section 4, 5 |
| Tale `80_OPEN_VARIABLES` WTF-22 | Engineering "1 g preferred, 1.5 g ceiling" | OPEN | section 4 |
| S&E `12_HABITAT_LAYOUT` rows 21, 22 | `full_thrust_route` (0–1.5 g aft-down, BASELINE); `thrust_movement_policy`: couches for ignition, transitions, emergencies, "not … continuous multi-day confinement" (BASELINE). Header A1:H1 = ID, Topic, Value / decision, Unit / mode, Status, Owner / source, Open boundary, Notes; last row 30 | BASELINE | section 4 |
| S&E `38_SURVIVAL_REQUIREMENTS` S23, S25 | Medical autonomy; "High-thrust (up to 1.5g) work/sleep/egress protocol", CRITICAL, clearance/load test OPEN | requirement | section 4 |
| S&E `98_DECISION_LOG` row 59, row 65, row 109 | Burn-go chain (LOCKED doctrine); full-thrust movement doctrine (BASELINE); rescue/high-g care: no routine incapacitated transfer during locked 1.5 g, stabilize at the burn couch, pursue thrust reduction (WORKING, clinical hold). Last row 146 | as given | sections 4, 5 |
| Politics `31_ZONE_BIOPOLITICS` | Biomod law (not read; outside this packet) | — | none |

No canon row anywhere gives a Burnmod mechanism, a per-mod number, or a crew acceleration capability in G.

## 2. Reconciliation

**Names.** Three spellings are in use. Proposed: the Wild Zones module names stay canonical, the Culture short forms are accepted
as everyday names, and the model's labels map onto both. Only one model label is new: **Deep Blood**, built from Wild Zones'
own source label "Mariana — Deep" (W3).

| Wild Zones module (canon) | Culture short form | Model label | Source › year |
| --- | --- | --- | --- |
| Breath / Lung Mod | Breath/Lung | Breath | Arnhem › ~Y25 |
| Burn Heart | Burn Heart | Burn Heart | East Africa › ~Y35 |
| Vascular Lattice / Flow | Vascular Flow | Vascular Flow | Azores › ~Y45 |
| The Web | Web | The Web | Guiana › ~Y60 |
| Bone Mod | Bone | Bone | Gobi › ~Y75 |
| Blood / Metabolic Mod | Metabolic/Blood | Deep Blood (working) | Mariana › ~Y95 |
| Neural Cradle | Neural | Neural Cradle | OPEN › ~Y120 |

**Mechanisms against the canon "failure solved" column.** All seven proposed mechanisms answer the failure Wild Zones names; two
extend it, and both extensions are flagged for the author rather than assumed:

- The Web: canon says organ suspension and whole-body load distribution. The model also gives it the standing load (tendon-like
  energy return), because the stack has no muscle mod. Extension, W1.
- Bone Mod: canon says fracture resistance under multidirectional load. The model keeps that (acute limit 34 G) and adds the
  hours-long standing threshold (discs, cartilage). Extension, W1.
- Blood / Metabolic Mod: canon lists oxygen storage, ischemia tolerance, metabolic suppression and CO2 management; the model's
  globins, buffering and commanded low-power rest cover all four.

**Provenance left open.** Neural Cradle stays OPEN (WZ-OPEN-05). The model's three Neural Cradle parts happen to fall one to each
candidate (vestibular / baffled cushion: Tibet Balance; eye-pressure control: Atacama Sight; low-flow signalling and reflex: Iceland
Reflex). That is offered as an option for W4, not a lock. The Tale lineage name "Imani" (04 row 9) is not traced in any workbook read
here and stays as Tale has it.

**Conflicts found (reported, no winner chosen).**

- **C1 Chronology.** Technology 30 row 8 dates classical biomod modules (Burn among them) Y60–250; Wild Zones 08 dates Breath ~Y25,
  Burn Heart ~Y35, Vascular ~Y45. TOC row 2 says Timeline wins on dates. Either row 8 means occupational adoption rather than first
  fitting, or one side needs a correction (W5).
- **C2 Crew envelope versus ship envelope.** The earlier FORTRESS draft (branch claude/project-thread-492erk, bba94e7) proposed
  "3 G sustained, 10 G emergency for up to an hour" as an S&E *ship requirement*. That conflicts with S&E's 1.5 g design envelope
  (12 rows 21–22, 98 row 65), Tale WTF-22 ("1.5 g ceiling") and the no-multi-day-confinement rule. This packet withdraws it: the
  crew numbers go to S&E as a **crew capability reference**, and the ship envelope is untouched (section 4).
- **C3 "10 G for up to an hour".** The model gives a full-stack crew on a couch about 23 min of work at 10 G (operate 1,374 s,
  conscious 1,614 s, survive 4,023 s; natural: 45 s, 138 s, 334 s). An hour is survival, not work. The proposed emergency case is
  10 G for 60 s, which the stack works through with margin and a natural crew does not (88 % of sensitivity samples).

## 3. Technology `30_BIOTECH_BIOMODS`: proposed rows (MECHANISM, with PROVISIONAL values in the note)

Append after row 12, one blank row, then rows 14 to 22, columns A:F (Layer, Mechanism, Era, Status, Owner, Boundary / note). Status
"Working" = proposed mechanism, not Established.

| Row | A Layer | B Mechanism | C Era | D Status | E Owner | F Boundary / note |
| --- | --- | --- | --- | --- | --- | --- |
| 14 | Burn Stack (integration) | Seven Burnmods form one acceleration body: each answers one endurance limit (breathing, heart, vessels, organ suspension, skeleton, oxygen/metabolism, brain and eye), and the stack only works as a stack: Burn Heart without Vascular Flow, Bone without The Web, Breath without Burn Heart and The Web without Bone each overload the partner's system. Every mod raises resting energy use; the Blood / Metabolic Mod takes most of it back. Nothing removes the blood column: high emergency loads are flown lying down. | ~Y25–150 (full stack ~Y125–150 per Wild Zones 08) | Working | Technology (integration); Wild Zones 08 (provenance) | Proposal from the Wayfarer FORTRESS human-acceleration model (repo lab/studies/human-acceleration, fiction-delta FD-B01..B07, SPECULATIVE, M2). No numbers are canon. Physics boundary (THEORY): blood column 23.4 mmHg per G upright, 4.7 lying. |
| 15 | Breath / Lung Mod | Lung rebuilt in small stiffened compartments, each with its own blood supply and valves; a second slow-twitch diaphragm layer; blood sent only to compartments that still hold air. Analogue: bird lungs, racehorse lung capillaries. Cost: about a tenth more resting oxygen use; weak cough, lung infections dangerous. | ~Y25 | Working | Technology | PROVISIONAL: compartments about 2 cm deep (cuts the 156 mmHg lung column at 10 G to about 16). Failure solved per Wild Zones 08 row 5. |
| 16 | Burn Heart | Thicker left ventricle with a denser capillary bed and a sub-second pressure loop; more than doubles pressure for minutes, holds a raised pressure for days. Analogue: giraffe. Cost: without Vascular Flow it bleeds eyes, gut and brain. | ~Y35 | Working | Technology | PROVISIONAL: 243 mmHg mean at the heart for minutes (natural reflex at most about 143). 10 G upright would need about 255, so 10 G is flown lying down. |
| 17 | Vascular Lattice / Flow | Muscular lattice in vein walls squeezing in waves, sleeved capillaries, a pressure-levelling network in the neck arteries. Analogue: giraffe legs and rete mirabile. Cost: cold extremities at rest, slow bleeding control. | ~Y45 | Working | Technology | Fits the canon failure "cerebral/vital-organ perfusion under high g". No standalone number. |
| 18 | The Web | A second connective net of silk-like fibres slings organs to the skeleton, spreads contact load through the skin and returns energy like a tendon, so standing costs less muscle (the stack has no muscle mod). Analogue: spider silk, kangaroo tendon. Cost: less flexibility; abdominal surgery difficult. | ~Y60 | Working | Technology | The standing-load role extends the canon failure (organ suspension, load distribution); author decision W1. |
| 19 | Bone Mod | Denser bone with a fibre-wound outer layer, thicker discs, cartilage kept wet under pressure. Analogue: load-adapted athlete bone (fibre winding is the engineered step). Cost: 4–6 kg body mass, more calcium and protein. | ~Y75 | Working | Technology | PROVISIONAL: hours-long working threshold 3.6 G (natural 1.2 G); acute limit 34 G. Hours-long standing extends the canon failure (fracture resistance); W1. |
| 20 | Blood / Metabolic Mod ("Deep Blood", working) | Oxygen-binding globins inside brain, heart and muscle cells, stronger CO2/acid buffering, a commanded low-power rest state. Analogue: seal and whale myoglobin. Cost: dense dark muscle, more iron, the low-power state dulls judgment. | ~Y95 | Working | Technology | PROVISIONAL: 95 s of consciousness without blood flow (natural about 5.5 s), about 55 mL O2 per kg brain, below seal-myoglobin loading. Short name W3. |
| 21 | Neural Cradle | Stiffer baffled fluid cushion round the brain, an eye that lowers its own inner pressure under load, neurons that keep signalling on less blood. Analogue: woodpecker skull, diving-mammal eye. Cost: slower reflex eye movements; months of headaches after fitting. | ~Y120 | Working | Technology; provenance OPEN (Wild Zones WZ-OPEN-05) | Source not locked here; option for W4: one part per candidate (Tibet Balance, Atacama Sight, Iceland Reflex). |
| 22 | Burn Stack upkeep | A fitted stack degrades with missed upkeep, illness or damage; a failed mod is the body without it. Losing one of a coupled pair can be worse than losing both (a working Burn Heart over-pressures natural vessels when Vascular Flow fails), so physicians may damp the partner. Stack maintenance is mission-critical on long burns. | Y155 practice | Working | Technology (mechanism); Tale (use) | PROVISIONAL (sustained-burn model, 7 days): full stack sustainable 3.32 G; Burn Heart at half 2.53 G; Breath failed 1.57 G; natural 1.25 G. |

Technology `98_DECISION_LOG` row 35 (Date, Decision, Status, Effect, Source):
`<entry date>` | Burn Stack mechanisms (classical seven) | Working | Adds 30_BIOTECH_BIOMODS rows 14–22: proposed mechanism, cost and analogue per Burnmod, couplings and upkeep; numbers PROVISIONAL; Wild Zones 08 keeps names, order, sources and dates | Wayfarer FORTRESS human-acceleration study (repo lab/studies/human-acceleration/CANON_WRITEBACK.md); Wild Zones 08_BURN_SOURCE_MAP

## 4. S&E: crew acceleration capability (PROVISIONAL) and its Science Baseline (EVIDENCE)

The ship's operating envelope is not changed: 1.5 g design envelope, couches for ignition, transitions, emergencies and high-risk
phases, no multi-day confinement. The new rows say what the crew's bodies can take inside it, so Laisa's gate 5 has a reference.

`12_HABITAT_LAYOUT` rows 31 to 33 (ID, Topic, Value / decision, Unit / mode, Status, Owner / source, Open boundary, Notes):

| ID | Topic | Value / decision | Unit / mode | Status | Owner / source | Open boundary | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| crew_accel_capability | Crew acceleration capability reference (not a ship envelope) | Working week (8 h sleep lying, 8 h couch watch at 65°, 2 h on the feet, 6 h half-reclined): natural crew sustainable 1.25 G, operational 1.46 G, lying passenger 1.85 G; full Burn Stack sustainable 3.32 G, operational 4.04 G, passenger 5.16 G | G, 7 days | PROVISIONAL | Technology 30 (stack); Wayfarer repo lab/studies/sustained-burn | Individual variation, repeated exposure, sleep, injury, Burnmod upkeep not modelled | Inside the 1.5 g envelope a natural crew can lie through the week (98 % of sensitivity samples) but not keep working through its end with margin; Burnmods are part of survivability (Tale 13 row 7). |
| crew_emergency_case | Emergency acceleration case for burn couches | 10 G for 60 s lying on a couch aligned with thrust: full Burn Stack works through it (about 23 min of work at 10 G); natural crew conscious but not working past about 45 s | G, s, couch | PROVISIONAL | Technology 30 (stack); repo lab/studies/human-acceleration | Structure, drive and heat envelopes decide whether the ship can fly it; no ship capability implied | 10 G cannot be flown upright: the heart-to-eye column needs about 255 mmHg. |
| crew_burn_rules | Crew rules under thrust | Nobody stands above the stack's upright working limit (about 2.9 G for a week, 3.6 G for a day); above the natural working limit the burn-go medical gate (Tale 12, gate 5) holds unless the stack status of every crew member is known; each crew member carries a fitted model that sets couch trim, bladder schedule and alarm threshold | operations | PROPOSED | Tale 12 (Laisa); repo lab/studies/acceleration-couch | Exact g-bands for nonessential movement stay OPEN (row 22) | Complements thrust_movement_policy; does not change the 1.5 g route requirement. |

Science Baseline (EVIDENCE) for the same rows, to go into S&E `15_MODEL_INTERFACES` row 245 (Interface ID, issue, answer, unit,
status, owner, prototype allowance, do not assume, notes):

`OWN-CREW-ACCEL-<date>` | Crew acceleration evidence behind 12 crew_accel_capability | Natural human (MEASURED or FITTED): relaxed vision loss near 4.2 Gz rapid onset, consciousness from 4.7 Gz never earlier than 5 s; 9 Gz 15 s with anti-G suit and straining; lying voluntary endurance 12 G 1 min, 10 G 2 min, 8 G 5.6 min, 6 G 18 min, 4 G up to 1 h, 2 G 24 h; SpO2 86 % at +6 Gx after 2 min. Heart, vessels, organs, skeleton, metabolism, brain beyond a day: ESTIMATE (no human data above 2 G beyond a day) | G, time | EVIDENCE (classes as given) | Whinnery and Forster 2013 (search excerpt); FAA/CAMI table (search); NASA SP-3006 fig. 4-25 after Chambers 1963 (read); Bondurant 1958, Clark 1960 (secondary); Pollock et al. 2021 (search) | Model values may move; DTIC originals unread (TODO XR-4) | A fictional Burnmod value is never evidence; a passing simulation is not validation | Full anchor ledger: repo lab/studies/human-acceleration/model.py ANCHORS

S&E `98_DECISION_LOG` row 147: `<date> — Crew acceleration capability reference` | Adds 12 crew_accel_capability, crew_emergency_case, crew_burn_rules and 15 OWN-CREW-ACCEL; ship envelope unchanged at 1.5 g | PROVISIONAL / no ship change | | Wayfarer repo XA-2 packet | `<date>` | none | Supersedes nothing; the FORTRESS draft "3 G sustained / 10 G for up to an hour" as a ship requirement is withdrawn.

## 5. Tale: the Laisa-guided treatment (story text; no number)

Tale already locks the frame: Laisa owns Burn physiology and crew acceleration limits and holds gate 5. Proposed additions:

Tale `13_FIRST_IGNITION`, new beat after row 7 (Beat, Established fact, Narrative treatment, Owner, Status):

Burn medicine | Every crew member flies with a body Laisa has measured. Her fitted model of each person sets their couch trim, bladder
schedule and alarm threshold, and tells her who may stand, for how long, as the load climbs. | Show care as engineering: Laisa reads
pressures and breathing reserve off the couch sensors, folds a rail down to reach an arm or the airway without unstrapping anyone,
and at gate 5 says HOLD when a body, not the ship, is the limit. A stack that is drifting out of upkeep is a slow second countdown
beside the thermal one; when a partner mod fails, she may damp the other on purpose. No 7-day couch confinement (STG-006); a
casualty is stabilized at the couch and the remedy is less thrust, not a transfer (S&E 98 row 109). | Tale of Wayfarer / Technology /
Wayfarer | WORKING

Tale `21_CHARACTER_ARCS` row 6 (Laisa), column D: append "Under thrust her care starts as a gate (who can take this burn) and
becomes upkeep (keeping six different bodies working for days)."

Tale `98_DECISION_LOG` row 40 (Date, Decision, Status, Scope, Rationale, Follow-up): `<date>` | Laisa-guided Burn medicine beat |
WORKING | 13_FIRST_IGNITION; 21 | Makes acceleration tangible through the LOCKED medical role and gate 5 without inventing numbers |
Which crew carry which Burnmods (W6); Burn culture names and mechanisms per Technology 30.

## 6. Evidence, maturity and dependencies

| Item | Layer | Evidence class | Maturity | Register | Depends on |
| --- | --- | --- | --- | --- | --- |
| Seven mechanisms, couplings, costs | MECHANISM | SPECULATIVE | M2 | FD-B01..B07 PROPOSED | Wild Zones 08 names/sources (CANON) |
| Per-mod numbers (243 mmHg, 2 cm, 95 s, 3.6 G) | PROVISIONAL | SPECULATIVE (chosen inside an animal analogue) | M2 | FD-B01/02/05/06 | model.py deltas() |
| Stack envelope (5.16/4.04/3.32 G week; 18 G 1 min lying) | PROVISIONAL | EXTRAPOLATION on SPECULATIVE inputs | M2 | GAP-H1 closed_by FD-B* | six ESTIMATE clocks; bands in human-sensitivity (stack lying 1 h 8.6 G, 7.7–9.6) |
| Natural envelope (1.25/1.46/1.85 G week; 9.6 G 1 min lying) | EVIDENCE + model | FITTED (breath), ESTIMATE (other six) | M2 | SB-H1..H4 | XR-4 originals unread |
| 10 G lying only | physics | THEORY | M3 | REQ-S1 PROPOSED | rho g h |
| Laisa treatment | story | CANON frame (Tale 12 LOCKED), proposed beat | — | — | sections 3–4 |

Unresolved assumptions: one median adult; no recovery, repeated-exposure or injury data beyond a day; Burnmod upkeep modelled as a
straight fade; the 7-day numbers are extrapolations no human has tested. If XA-1 (First Ignition, issue #14) adopts a candidate above
1.5 G, the crew rows still hold, but the ship envelope rows are that decision's, not this packet's.

## 7. Author decisions

- **W1** Adopt the seven mechanisms (rows 14–22) into Technology 30 as Working, including the two extensions (The Web carries standing
  load; Bone covers hours-long standing)?
- **W2** Add the crew capability reference to S&E 12 and 15 as PROVISIONAL, with the ship envelope unchanged at 1.5 g?
- **W3** Keep "Deep Blood" as the everyday name of the Blood / Metabolic Mod (from "Mariana — Deep")?
- **W4** Neural Cradle provenance: keep OPEN, or adopt the composite (Tibet Balance, Atacama Sight, Iceland Reflex) in Wild Zones 08?
- **W5** C1 chronology: does Technology 30 row 8 (Y60–250) mean occupational adoption, or should it or Wild Zones 08 be corrected?
- **W6** Which of the six carry which Burnmods (Seraph none, as a Robocrat; the five humans open with bodies, Q49)?
- **W7** Add the Laisa Burn medicine beat to Tale 13 and the arc line to Tale 21?

On a yes, the register rows FD-B01..B07 and REQ-S1 in `references/fiction_deltas.toml` change from PROPOSED to the adopted standing in a
protected pull request (that file needs the `authorized` label).
