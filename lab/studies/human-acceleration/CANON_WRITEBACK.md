# Burn Stack: canon write-back packet (XA-2, issues #15 and #17)

| Kind | Status | Question | Model base | Open author questions |
| --- | --- | --- | --- | --- |
| Write-back proposal | WRITTEN TO DRIVE 2026-12-07 (all 17 edits of section 4, read back; W1–W7 decided 2026-12-06, issue #17) | Which parts of the FORTRESS Burn Stack work go into which canon workbook, in which exact rows, and with what standing? | main aa6e86b: `model.py`, `results/human_g.json`, `lab/studies/sustained-burn`, `lab/studies/human-sensitivity`, `lab/studies/acceleration-couch`, `references/fiction_deltas.toml` rows GAP-H1, FD-B01 to FD-B07, REQ-S1 | none (WTF-24 and XR-4 stay open, section 6) |

Section 4 was written to Drive on 2026-12-07 under the author's authorization (issue #17), each range checked before and read back after;
the only addition was one empty row appended to S&E 15_MODEL_INTERFACES so D2 could go in row 245 (author decision 2026-12-07). Sections 1 and 2 are the issue #15 reading; section 3 records the
author's W1 to W7 and the 2026-12-06 re-read; section 4 is the final edit list. Every proposed row is for the author to enter, or to hand to
`wayfarer-drive-writer` with a written authorization naming file, tab and range. Drive was read on 2026-12-06 (live Sheets, not a
capture). Each row keeps three layers apart, because canon must never present one as another:

- **MECHANISM**: fictional, how a Burnmod works in IGNITION. Canon today holds names, order, source, failure solved and year; the
  mechanisms are this program's proposal, adopted by the author as Working (evidence SPECULATIVE, maturity M2, register status
  AUTHOR-ADOPTED until written to Technology).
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

## 3. Author direction and the re-read (issue #17, 2026-12-06)

The author decided W1 to W7 on 2026-12-06 (issue #17): **W1** adopt the seven mechanisms as Working, including The Web's standing
load and Bone's prolonged standing; **W2** add the crew acceleration capability reference as PROVISIONAL, separate from the 1.5 g
ship envelope; **W3** "Deep Blood" is the everyday name of the Blood / Metabolic Mod; **W4** favour the composite Neural Cradle
provenance (Tibet Balance, Atacama Sight, Iceland Reflex), details reconciled to lore; **W5** separate early discoveries from later
occupational adoption if the sources support it, Timeline authoritative on dates; **W6** prefer the full Burn Stack for all five
human crew, reconciling character lore and Seraph's non-biological needs; **W7** add Laisa's Burn medicine beat and arc line.

Drive was read again live on 2026-12-06 for this issue. Every workbook this packet touches was last modified before the packet's own
read (Technology 2026-12-05, Tale 2026-11-25, S&E and Culture 2026-11-11, Wild Zones 2026-10-21), so section 1 still stands. The
re-read added:

| Source › range | Finding | Effect |
| --- | --- | --- |
| Timeline (xlsx `1e7gjilGfkcOLkTKrlIPRrjjk3AMW3v7h`) T035 to T041 | First fittings Breath Y25, Burn Heart Y35, Vascular Y45, Web Y60, Bone Y75, Blood / Metabolic Y95, Neural Cradle Y120 (Working); T042 Full Burn Stack Y125–150 (Locked); global rule G08 "The Full Burn Stack exists before First Ignition" (Locked); G07 "Human bodies adapt to physics; technology does not magically cancel inertia, heat or radiation" (Locked) | Wild Zones 08 dates confirmed |
| Timeline T052, T066, T073 | Y110+ "moves biomods from rare caste markers toward occupational infrastructure"; Y180+ "modular occupational technology"; Y250+ "modular occupational stacks such as Burn, Rad, Void …" | **C1 resolved (W5):** Technology 30 row 8 ("Burn … become occupational technologies", Y60–250) is the adoption era, not first fitting. No correction; a clarifying note only (A2) |
| Timeline T041 | Neural Cradle: "Brain, retinal, intracranial **and neck** protection" | Neural Cradle mechanism gains neck stabilisation (row 21) |
| Timeline T035 to T040 | Mechanism lines (pressure-resistant respiratory architecture and secondary breathing support; reinforced heart and major vessels; active pressure partitioning; fascia suspending organs; skeleton and joints; oxygen storage, ischemia tolerance, metabolism suppression) | All agree with rows 15 to 20; no conflict |
| Wild Zones `03_FOUNDATIONAL_12` rows 07–09 | Iceland — Reflex "Peripheral/neural reaction before full central processing … possible Neural Cradle contribution"; Tibet — Balance "Maintain orientation under complex motion/gravity shifts"; Atacama — Sight "Protect and adapt useful sight … possible Neural Cradle contribution" (all LOCKED) | **W4 reconciled:** Tibet gives the vestibular cushion and head-neck stabilisation, Atacama the eye, Iceland peripheral reflexes that keep protective responses running when the brain is short of blood (the model's "low-flow signalling" is restated this way) |
| Tale `12_WAYFARER_CREW` rows 4–9, `24_CHARACTER_LORE_MATRIX` | Five humans (Rian Osei, Dr. Laisa Tawake, Dr. Lucian Baird, Keiko Nara, Inez Calder) and Seraph, Robocrat; no row gives any crew member's body, Burnmods or fitting history; Laisa's lore lens already lists "biomods/Burn Stack" and "acceleration exams" | **W6:** full stack for the five does not contradict any row; individual fitting histories become a new open variable (E5) rather than invented biography |
| Culture `40_BODY_BIOMOD` row 5 | "The environment defines the body; occupation defines the stack" | W6 framed as an occupational requirement of GU experimental test-flight crew, not a universal rule |
| S&E `12_HABITAT_LAYOUT` rows 5, 29 | Seraph needs no berth, O2 or food; niche, posture and maintenance OPEN | Seraph carries no Burnmods; its acceleration rating and mount are a chassis matter, left OPEN |
| Technology `98_DECISION_LOG` | Last used row is **33**, not 34 | The log row moves from 35 to **34** |
| Timeline T021, T033; Wild Zones 15 row 8 | Imani Rhee (with Elias Venn), Seedseeker researcher ~Y8–60, "Seed Matter integration breakthrough … begins deliberate Seed-derived human biomodding" | The Tale 04 row 9 lineage name "Imani" is traced; no conflict |

## 4. Final Drive edits (for write authorization)

Every edit below is a proposal until the author authorizes it naming file, tab and range. Columns follow each tab's own header. "Expect"
is the current content the writer must find before writing; an empty cell is expected empty. Dates are the decision date, 2026-12-06.

### A. IGNITION — Technology (`1TidF56oR_AcIy_fX_VVIkkQnl173pXOxxIiXh_-aeTs`)

**A1. `30_BIOTECH_BIOMODS!A14:F22`** (expect A13:F22 empty; row 13 stays blank). Header: Layer, Mechanism, Era, Status, Owner, Boundary / note.

| Row | A Layer | B Mechanism | C Era | D Status | E Owner | F Boundary / note |
| --- | --- | --- | --- | --- | --- | --- |
| 14 | Burn Stack (integration) | Seven Burnmods form one acceleration body: each answers one endurance limit (breathing, heart, vessels, organ suspension, skeleton, oxygen/metabolism, brain and eye), and the stack only works as a stack: Burn Heart without Vascular Flow, Bone without The Web, Breath without Burn Heart and The Web without Bone each overload the partner's system. Every mod raises resting energy use; Deep Blood takes most of it back. Nothing removes the blood column: high emergency loads are flown lying down. | First fittings ~Y25–120 (Timeline T035–T041); full stack Y125–150 (Timeline T042); occupational adoption per row 8 | Working | Technology (integration); Wild Zones 08 (provenance) | Author decision 2026-12-06 (W1). From the Wayfarer FORTRESS human-acceleration model (repo lab/studies/human-acceleration; fiction deltas FD-B01..B07, SPECULATIVE, M2). No numbers are canon. Physics boundary (THEORY): blood column 23.4 mmHg per G upright, 4.7 lying. |
| 15 | Breath / Lung Mod | Lung rebuilt in small stiffened compartments, each with its own blood supply and valves; a second slow-twitch diaphragm layer; blood sent only to compartments that still hold air. Analogue: bird lungs, racehorse lung capillaries. Cost: about a tenth more resting oxygen use; weak cough, lung infections dangerous. | ~Y25 | Working | Technology | PROVISIONAL: compartments about 2 cm deep (cuts the 156 mmHg lung column at 10 G to about 16). Failure solved per Wild Zones 08 row 5. |
| 16 | Burn Heart | Thicker left ventricle with a denser capillary bed and a sub-second pressure loop; more than doubles pressure for minutes, holds a raised pressure for days. Analogue: giraffe. Cost: without Vascular Flow it bleeds eyes, gut and brain. | ~Y35 | Working | Technology | PROVISIONAL: 243 mmHg mean at the heart for minutes (natural reflex at most about 143). 10 G upright would need about 255, so 10 G is flown lying down. |
| 17 | Vascular Lattice / Flow | Muscular lattice in vein walls squeezing in waves, sleeved capillaries, a pressure-levelling network in the neck arteries. Analogue: giraffe legs and rete mirabile. Cost: cold extremities at rest, slow bleeding control. | ~Y45 | Working | Technology | Fits the canon failure "cerebral/vital-organ perfusion under high g". No standalone number. |
| 18 | The Web | A second connective net of silk-like fibres slings organs to the skeleton, spreads contact load through the skin and returns energy like a tendon, so standing costs less muscle (the stack has no muscle mod). Analogue: spider silk, kangaroo tendon. Cost: less flexibility; abdominal surgery difficult. | ~Y60 | Working | Technology | The standing-load role extends the canon failure (organ suspension, load distribution); adopted by author decision W1, 2026-12-06. |
| 19 | Bone Mod | Denser bone with a fibre-wound outer layer, thicker discs, cartilage kept wet under pressure. Analogue: load-adapted athlete bone (fibre winding is the engineered step). Cost: 4–6 kg body mass, more calcium and protein. | ~Y75 | Working | Technology | PROVISIONAL: hours-long working threshold 3.6 G (natural 1.2 G); acute limit 34 G. Hours-long standing extends the canon failure (fracture resistance); adopted by author decision W1, 2026-12-06. |
| 20 | Blood / Metabolic Mod ("Deep Blood") | Oxygen-binding globins inside brain, heart and muscle cells, stronger CO2/acid buffering, a commanded low-power rest state. Analogue: seal and whale myoglobin. Cost: dense dark muscle, more iron, the low-power state dulls judgment. | ~Y95 | Working | Technology | PROVISIONAL: 95 s of consciousness without blood flow (natural about 5.5 s), about 55 mL O2 per kg brain, below seal-myoglobin loading. "Deep Blood" is the everyday name (after Mariana — Deep; author decision W3). |
| 21 | Neural Cradle | Stiffer baffled fluid cushion round the brain and inner ear with stabilised head-neck support; an eye that lowers its own inner pressure under load; peripheral reflexes that keep protective responses (breathing, straining, posture) running when the brain is short of blood. Analogue: woodpecker skull, diving-mammal eye. Cost: slower reflex eye movements; months of headaches after fitting. | ~Y120 | Working | Technology; provenance Wild Zones 08 row 11 | Composite provenance favoured (author decision W4): Tibet Balance (cushion, head-neck), Atacama Sight (eye), Iceland Reflex (peripheral reflexes). Timeline T041 includes neck protection. |
| 22 | Burn Stack upkeep | A fitted stack degrades with missed upkeep, illness or damage; a failed mod is the body without it. Losing one of a coupled pair can be worse than losing both (a working Burn Heart over-pressures natural vessels when Vascular Flow fails), so physicians may damp the partner. Stack maintenance is mission-critical on long burns. | Y155 practice | Working | Technology (mechanism); Tale (use) | PROVISIONAL (sustained-burn model, 7 days): full stack sustainable 3.32 G; Burn Heart at half 2.53 G; Breath failed 1.57 G; natural 1.25 G. |

**A2. `30_BIOTECH_BIOMODS!F8`** (expect "Occupation increasingly determines body design."). Replace with: "Occupation increasingly
determines body design. Era = occupational adoption; first Burnmod fittings ~Y25–Y120 (Timeline T035–T041; Wild Zones 08), full Burn
Stack Y125–150 (Timeline T042)."

**A3. `98_DECISION_LOG!A34:E34`** (expect empty; Date, Decision, Status, Effect, Source): 2026-12-06 | Burn Stack mechanisms
(classical seven) | Working | Adds 30_BIOTECH_BIOMODS rows 14–22: mechanism, cost and analogue per Burnmod, couplings and upkeep;
numbers PROVISIONAL; row 8 era clarified as occupational adoption (first fittings per Timeline T035–T042); Wild Zones 08 keeps names,
order, sources and dates | Author decisions W1, W3, W4, W5 (2026-12-06); Wayfarer repo lab/studies/human-acceleration/CANON_WRITEBACK.md; Wild Zones 08; Timeline T035–T042

### B. IGNITION — Wild Zones (`1hQSpadxiCu9aBHtvkyYejHLdEwzyOiENzKOqT3kIOQs`)

**B1. `08_BURN_SOURCE_MAP!C11`** (expect "Source not fully reconciled; likely composite from neurologically relevant WZ research"): "Composite
(WORKING): Tibet — Balance (vestibular cushion, head-neck stabilisation); Atacama — Sight (retina and eye pressure); Iceland — Reflex
(peripheral protective reflexes under low cerebral flow)". **F11** (expect "OPEN"): "WORKING". **G11** (expect "Classical mod is
established; exact current source must be decided. Iceland Reflex, Tibet Balance and Atacama Sight are candidate contributors."):
"Classical mod is established (Timeline T041). Composite provenance favoured by author decision 2026-12-06 (DEC-WZ-020); revisable,
not LOCKED. Mechanism: Technology 30 row 21."

**B2. `60_OPEN_VARIABLES!D9:E9`** (WZ-OPEN-05; expect "OPEN" | "Iceland Reflex, Tibet Balance, Atacama Sight may contribute; do not
silently lock."): "WORKING" | "Composite favoured 2026-12-06 (08 row 11, DEC-WZ-020): Tibet Balance, Atacama Sight, Iceland Reflex.
Revisable; lock only after a dedicated provenance pass."

**B3. `15_WZ_TIMELINE!B18:D18`** (expect "Neural Cradle established; exact current WZ provenance unresolved." | "Composite / open" |
"ESTABLISHED / OPEN"): "Neural Cradle established; composite provenance favoured (Tibet Balance, Atacama Sight, Iceland Reflex)." |
"Composite (Tibet / Atacama / Iceland)" | "ESTABLISHED / WORKING".

**B4. `98_DECISION_LOG!A25:E25`** (expect empty; Date, Decision ID, Decision, Status, Reason / consequence): 2026-12-06 | DEC-WZ-020 |
Neural Cradle provenance: composite of Tibet — Balance, Atacama — Sight and Iceland — Reflex is favoured (author decision W4). |
WORKING | Supersedes the open wording of DEC-WZ-007 without locking it; 03 rows 07–09 already name Iceland and Atacama as possible
contributors and Tibet as the orientation source.

### C. IGNITION — Culture (`17ZHc6GdC8Vio2HdxUSmp_qWTdkg4W8sUsvtYatTYFgI`)

**C1. `40_BODY_BIOMOD!F4`** (expect "Full stack mature before Y155; sport later pushes it beyond survival use."): append " Everyday
name \"Deep Blood\" for the Blood / Metabolic Mod (after Mariana — Deep); module names per Wild Zones 08, mechanisms per Technology 30."

**C2. `98_DECISION_LOG!A28:E28`** (expect empty; Date, Status, Decision, Canon statement, Basis): 2026-12-06 | Established | Deep Blood |
"Deep Blood" is the everyday name of the Blood / Metabolic Burnmod. | Author decision W3 (2026-12-06); Wild Zones 08 row 10.

### D. IGNITION — Wayfarer Science & Engineering Model (`18BQQEMXxu3qEw1jKN68VwC3rkOiVmafiWeoQORYgI0A`)

The ship envelope is not changed: 1.5 g design envelope (rows 21–22), couches for ignition, transitions, emergencies and high-risk
phases, no multi-day confinement. The 10 G case below is a crew reference and the conditional Fortress-F emergency case; it is not a
WSI-1.1 ship capability.

**D1. `12_HABITAT_LAYOUT!A31:H33`** (expect empty; ID, Topic, Value / decision, Unit / mode, Status, Owner / source, Open boundary, Notes):

| ID | Topic | Value / decision | Unit / mode | Status | Owner / source | Open boundary | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| crew_accel_capability | Crew acceleration capability reference (not a ship envelope) | Working week (8 h sleep lying, 8 h couch watch at 65°, 2 h on the feet, 6 h half-reclined): natural crew sustainable 1.25 G, operational 1.46 G, lying passenger 1.85 G; full Burn Stack sustainable 3.32 G, operational 4.04 G, passenger 5.16 G | G, 7 days | PROVISIONAL | Technology 30 rows 14–22 (stack); Wayfarer repo lab/studies/sustained-burn | Individual variation, repeated exposure, sleep, injury, Burnmod upkeep not modelled | Inside the 1.5 g envelope a natural crew can lie through the week (98 % of sensitivity samples) but not keep working through its end with margin; Burnmods are part of survivability (Tale 13 row 7). |
| crew_emergency_case | Crew reference for an emergency acceleration case on burn couches | 10 G for 60 s lying on a couch aligned with thrust: full Burn Stack works through it (about 23 min of work at 10 G); natural crew conscious but not working past about 45 s | G, s, couch | PROVISIONAL | Technology 30 (stack); repo lab/studies/human-acceleration | Structure, drive and heat envelopes decide whether the ship can fly it; 10 G for 60 s is a conditional Fortress-F emergency case, not a ship capability (WSI-1.1) | 10 G cannot be flown upright: the heart-to-eye column needs about 255 mmHg. |
| crew_burn_rules | Crew rules under thrust | Nobody stands above the stack's upright working limit (about 2.9 G for a week, 3.6 G for a day); above the natural working limit the burn-go medical gate (Tale 12, gate 5) holds unless the stack status of every crew member is known; each crew member carries a fitted model that sets couch trim, bladder schedule and alarm threshold. Story crew: the five humans carry the full Burn Stack; Seraph carries none (Robocrat). | operations | PROPOSED | Tale 12 (Laisa); Tale 98 (W6); repo lab/studies/acceleration-couch | Exact g-bands for nonessential movement stay OPEN (row 22); Seraph's chassis acceleration rating, mount and posture under thrust OPEN (rows 5, 29) | Complements thrust_movement_policy; does not change the 1.5 g route requirement. |

**D2. `15_MODEL_INTERFACES!A245:I245`** (expect empty; Interface ID, issue, answer, unit, status, owner, prototype allowance, do not
assume, notes): OWN-CREW-ACCEL-2026-12-06 | Crew acceleration evidence behind 12 crew_accel_capability and crew_emergency_case |
Natural human (MEASURED or FITTED): relaxed vision loss near 4.2 Gz rapid onset, consciousness from 4.7 Gz never earlier than 5 s;
9 Gz 15 s with anti-G suit and straining; lying voluntary endurance 12 G 1 min, 10 G 2 min, 8 G 5.6 min, 6 G 18 min, 4 G up to 1 h,
2 G 24 h; SpO2 86 % at +6 Gx after 2 min. Heart, vessels, organs, skeleton, metabolism, brain beyond a day: ESTIMATE (no human data
above 2 G beyond a day) | G, time | EVIDENCE (classes as given) | Whinnery and Forster 2013 (search excerpt); FAA/CAMI table (search);
NASA SP-3006 fig. 4-25 after Chambers 1963 (read); Bondurant 1958, Clark 1960 (secondary); Pollock et al. 2021 (search) | Model values
may move; DTIC originals unread (Wayfarer TODO XR-4) | A fictional Burnmod value is never evidence; a passing simulation is not
validation; the 10 G case is not a ship capability | Full anchor ledger: repo lab/studies/human-acceleration/model.py ANCHORS

**D3. `98_DECISION_LOG!A147:H147`** (expect empty; Topic, Current Wayfarer model, Status, (blank), Notes, (date), Model action, Notes):
2026-12-06 — Crew acceleration capability reference | Adds 12 crew_accel_capability, crew_emergency_case, crew_burn_rules and 15
OWN-CREW-ACCEL-2026-12-06; ship envelope unchanged at 1.5 g; 10 G for 60 s stays a conditional Fortress-F emergency case, not a
WSI-1.1 capability | PROVISIONAL / no ship change | | Author decision W2 (2026-12-06); Wayfarer repo XA-2 packet | 2026-12-06 | none |
The FORTRESS draft "3 G sustained / 10 G for up to an hour" as a ship requirement is withdrawn.

### E. IGNITION — Tale of Wayfarer (`1HTNQ7shV2A6Pj78HXFi9gf6gMkQy5p65kRC1sebkFbw`)

**E1. `13_FIRST_IGNITION!A19:E19`** (expect empty; Beat, Established fact, Narrative treatment, Owner, Status). Appended rather than
inserted after row 7, so existing row references stay valid; it follows "Acceleration" (row 7):
Burn medicine | Every crew member flies with a body Laisa has measured. Her fitted model of each person sets their couch trim, bladder
schedule and alarm threshold, and tells her who may stand, for how long, as the load climbs. | Follows row 7. Show care as engineering:
Laisa reads pressures and breathing reserve off the couch sensors, folds a rail down to reach an arm or the airway without unstrapping
anyone, and at gate 5 says HOLD when a body, not the ship, is the limit. A stack drifting out of upkeep is a slow second countdown beside
the thermal one; when a partner mod fails she may damp the other on purpose. No 7-day couch confinement (27 STG-006). A casualty is
restrained and stabilized at the couch and Laisa calls for thrust reduction or termination before any transport (S&E 98 row 109;
15 OWN-RES-2026-10-17, A197, HOLD); moving a casualty under thrust is never routine, only the conditional exception the burn-care
screen studies. Seraph needs no Burn care but shares the
couch discipline. | Tale of Wayfarer / Technology / Wayfarer | WORKING

E1 is scene text for First Ignition only. It restates the authoritative HOLD (S&E 98 row 109; 15 A197:A199) and adds no rescue
rule or number. The conditional transfer routes, help times and residual risks under thrust belong to the burn-care screen (issue #18,
PR #28: `src/wayfarer/burn_care.py`, PROTOTYPE values inside that HOLD, not canon). If that work is adopted, its own owner rows carry
it; E1 then needs no change, because it already names transfer as the conditional exception.

**E2. `21_CHARACTER_ARCS!D6`** (expect "Care expands from patients to an ecosystem and community."): append " Under thrust her care
starts as a gate (who can take this burn) and becomes upkeep (keeping five different stacks working for days)."

**E3. `98_DECISION_LOG!A40:F40`** (expect empty; Date, Decision, Status, Scope, Rationale, Follow-up): 2026-12-06 | Laisa-guided Burn
medicine beat and arc line | WORKING | 13_FIRST_IGNITION row 19; 21 row 6 | Makes acceleration tangible through the LOCKED medical
role and gate 5 without inventing numbers (author decision W7) | Mechanisms and names per Technology 30 rows 14–22.

**E4. `98_DECISION_LOG!A41:F41`** (expect empty): 2026-12-06 | Burn Stack of the Wayfarer crew | WORKING | 12_WAYFARER_CREW (five
humans, Seraph) | All five human crew carry the full Burn Stack as an occupational requirement of GU experimental test flight (Culture
40 row 5; Timeline G08); Seraph carries none (Robocrat; S&E 12 rows 5, 29) (author decision W6) | Individual fitting history, age at
fitting and upkeep state per person: WTF-24.

**E5. `80_OPEN_VARIABLES!A27:G27`** (expect empty; ID, Thread, Decision needed, Constraints / locked facts, Current direction, Priority,
Status): WTF-24 | Individual Burn Stacks | Decide each human crew member's Burn Stack history (when and where fitted, any partial or
late mod, upkeep state at First Ignition) and Seraph's acceleration rating as a Robocrat chassis. | All five humans carry the full
stack (98 row 41); Seraph carries none; Timeline G08; no row gives any crew member's body yet. | Let histories follow occupation (Inez
the latest and least practised, Laisa the most self-monitored) only once each background (21 background rows 17 onward) is developed; no numbers in
Tale. | MEDIUM | OPEN

## 5. Evidence, maturity and register standing

| Item | Layer | Evidence class | Maturity | Register | Standing after #17 |
| --- | --- | --- | --- | --- | --- |
| Seven mechanisms, couplings, costs | MECHANISM | SPECULATIVE | M2 | FD-B01..B07 | AUTHOR-ADOPTED (Working); Drive write pending |
| Per-mod numbers (243 mmHg, 2 cm, 95 s, 3.6 G) | PROVISIONAL | SPECULATIVE (inside an animal analogue) | M2 | FD-B01/02/05/06 | PROVISIONAL, never LOCKED |
| Stack envelope (5.16/4.04/3.32 G week) | PROVISIONAL | EXTRAPOLATION on SPECULATIVE inputs | M2 | GAP-H1 closed_by FD-B* | PROVISIONAL (W2) |
| Natural envelope (1.25/1.46/1.85 G week) | EVIDENCE + model | FITTED (breath), ESTIMATE (other six) | M2 | SB-H1..H4 | unchanged |
| 10 G lying only | physics | THEORY | M3 | REQ-S1 | AUTHOR-ADOPTED as a crew requirement; no ship capability |
| Neural Cradle composite provenance | CANON (proposed) | CANON (Wild Zones 03 rows 07–09) | — | FD-B07 | WORKING, not LOCKED |
| Laisa treatment, crew stacks | story | CANON frame (Tale 12 LOCKED) | — | — | WORKING (W6, W7) |

Unresolved assumptions stand as before: one median adult; no recovery, repeated-exposure or injury data beyond a day; Burnmod upkeep
as a straight fade; the 7-day numbers are extrapolations no human has tested. If XA-1 (First Ignition, issue #14) adopts a candidate
above 1.5 G, the crew rows still hold; the ship envelope stays that decision's.

## 6. Remaining gates

1. **Drive write authorization.** No edit in section 4 is written. To write, the author names the files, tabs and ranges (for example
   "A1–A3, B1–B4, C1–C2, D1–D3, E1–E5 as in CANON_WRITEBACK.md at <commit>"); `wayfarer-drive-writer` then checks each "expect",
   writes and reads back. After the write, the register rows move from AUTHOR-ADOPTED to CANON in a second protected change.
2. **Protected register change.** `references/fiction_deltas.toml` is protected: the pull request for issue #17 merges only with the
   author's `authorized` label on its final HEAD.
3. **Open, not blocking:** WTF-24 (individual stacks); XR-4 (unread DTIC originals); Seraph's chassis rating.
