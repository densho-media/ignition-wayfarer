# Burn Stack: proposed canon write-back (XA-2)

| Kind | Status | Question | Model base | Open author questions |
| --- | --- | --- | --- | --- |
| Write-back proposal | FOR AUTHOR DECISION | Which parts of the Burn Stack work go into which canon workbook, and with what standing? | `model.py`, `results/human_g.json`, `lab/studies/sustained-burn`, `lab/studies/acceleration-couch`, `references/fiction_deltas.toml` rows REQ-H1 to FD-B07 | W1 to W4 below |

Nothing here is written to Drive. The workbooks are not editable from cloud sessions, and every write needs the author's authorization
(AGENTS.md, Drive canon). Each proposed row keeps three things apart, because canon must never present one as another:

1. **Fictional mechanism (to be established).** How a Burnmod works in IGNITION's world. Canon today has only the names, the order,
   the source Wild Zones and the years; the mechanisms are this program's proposal (evidence SPECULATIVE, maturity M2).
2. **Provisional numerical parameter.** A number the model adopts for a mechanism or the crew envelope. Written as PROVISIONAL so later
   work can move it; never LOCKED by this write-back.
3. **Scientific evidence.** What contemporary physiology and physics say about the natural human. Stands without IGNITION lore,
   carries its evidence class and source, and is never relabelled as fiction (or fiction as evidence).

## 1. Fictional mechanisms → Technology `30_BIOTECH_BIOMODS`

Canon already ESTABLISHED (Wild Zones `08_BURN_SOURCE_MAP` A5:G11; Culture `40_BODY_BIOMOD` row 4; Tale `04_TECH_LINEAGE` row 9 LOCKED:
"Crew can exploit strong acceleration without inertia disappearing"): the seven names, their order, source and year. Proposed for
canon (from `model.py` MODS; delta rows in `references/fiction_deltas.toml`):

| Burnmod (canon name, source, year) | Mechanism (proposed) | Real analogue (evidence that the direction is biological) | Cost | Delta row |
| --- | --- | --- | --- | --- |
| Breath (Breath / Lung Mod, Arnhem, ~Y25) | Lung rebuilt in small stiffened compartments, each perfused on its own; a second slow-twitch diaphragm layer; blood sent only to compartments that hold air | Bird lungs; racehorse lung capillaries | About a tenth more resting oxygen; weak cough, lung infection dangerous | FD-B01 |
| Burn Heart (East Africa, ~Y35) | Thicker left ventricle, denser capillary bed, sub-second pressure loop; more than doubles pressure for minutes, holds a raised pressure for days | Giraffe: about twice human pressure for life | Without Vascular Flow it bleeds eyes, gut and brain | FD-B02 |
| Vascular Flow (Vascular Lattice / Flow, Azores, ~Y45) | Muscular lattice in vein walls squeezing in waves, sleeved capillaries, pressure-levelling neck network | Giraffe legs and brain rete mirabile | Cold extremities, slow bleeding control | FD-B03 |
| The Web (Guiana, ~Y60) | Second connective net of silk-like fibres slinging organs to the skeleton, spreading contact load, storing energy like a tendon; carries standing load (no muscle mod) | Spider silk; kangaroo tendon | Less flexibility; abdominal surgery hard | FD-B04 |
| Bone (Bone Mod, Gobi, ~Y75) | Denser bone with a fibre-wound outer layer, thicker discs, cartilage kept wet under pressure | Load-adapted bone in athletes (fibre winding is the engineered step) | 4 to 6 kg body mass; more calcium and protein | FD-B05 |
| Deep Blood (Blood / Metabolic Mod, Mariana, ~Y95; "Deep Blood" is a working name) | Oxygen-binding globins in brain, heart and muscle cells, stronger acid buffering, a commanded low-power rest state | Seal and whale myoglobin | Dense dark muscle; more iron; low-power state dulls judgment | FD-B06 |
| Neural Cradle (~Y120, source OPEN in canon) | Stiffer baffled fluid cushion round the brain, eye that lowers its own pressure under load, neurons that signal on less blood | Woodpecker skull; diving-mammal eye pressure control | Slower reflex eye movement; months of headaches after fitting | FD-B07 |

Couplings (proposed mechanism): Burn Heart without Vascular Flow, Bone without The Web, Breath without Burn Heart and The Web without
Bone each overload another system; every mod raises resting energy use and Deep Blood takes most of it back. Boundary that stays
physics, not fiction: nothing removes the blood column, so 10 G is flown lying down (REQ-S1, THEORY).

## 2. Provisional numerical parameters → S&E (crew envelope) and `30_BIOTECH_BIOMODS` (per-mod values)

All PROVISIONAL; each traces to the model line given.

| Parameter | Value | Where it lives |
| --- | --- | --- |
| Crew acceleration envelope (ship requirement) | 3 G sustained for days; 10 G emergency for up to an hour, on couches aligned with thrust | `model.py` TARGETS; REQ-H1, REQ-S1 |
| Full stack, lying, operational | 18 G for 60 s; 8.5 G for 1 h; 5.8 G for a day; 5.2 G for 7 days | `results/human_g.json` headline couch:stack |
| Full stack, upright, operational | 10.5 G for 60 s; 3.6 G for a day; 2.9 G for 7 days | headline upright:stack |
| Full stack, working week (sustainable / operational / passenger) | 3.32 / 4.04 / 5.16 G | `sustained-burn/results/sustained.json` limits.stack |
| Degraded stack (Burn Heart at half; Breath failed), sustainable | 2.53 G; 1.57 G | limits.stack_heart_half, stack_no_breath |
| Burn Heart pressure at the heart | 243 mmHg for minutes (natural reflex at most 143) | deltas FD-B02 |
| Deep Blood brain oxygen reserve | 95 s without flow (natural 5.5 s), about 55 mL O2 per kg | deltas FD-B06 |
| Breath compartment depth | about 2 cm | deltas FD-B01 |
| Bone working threshold | 3.6 G (natural 1.2 G) | deltas FD-B05 |

## 3. Scientific evidence → S&E (Science Baseline of the crew envelope)

Never written as fiction; each keeps its class and its source as read (`model.py` ANCHORS, `checked` and `read` fields).

| Row | Statement | Class | Source |
| --- | --- | --- | --- |
| SB-H1 | The blood column costs 23.4 mmHg per G upright and 4.7 mmHg per G lying down (heart to eye) | THEORY | rho g h |
| SB-H2 | Relaxed people lose vision near 4.2 Gz at rapid onset and consciousness from 4.7 Gz, never earlier than 5 s; 9 Gz for 15 s with anti-G suit and straining | FITTED | Whinnery and Forster 2013; FAA/CAMI table; centrifuge standard |
| SB-H3 | Lying (+Gx) voluntary endurance: 12 G for 1 min, 10 G 2 min, 8 G 5.6 min, 6 G 18 min, 4 G up to an hour, 2 G for 24 h; saturation 86 % at +6 Gx after 2 min | FITTED | NASA SP-3006 (1973) fig. 4-25 after Chambers 1963; Bondurant 1958; Clark 1960; Pollock et al. 2021 |
| SB-H4 | Heart, vessels, organs, skeleton, metabolism and brain under load for days: no human data above 2 G beyond one day | ESTIMATE | scaled from endurance exercise, pressure injury, animal centrifuge work |
| GAP-H1 | A natural human works at about 1.8 G for 7 days lying and 1.3 G upright; 9.6 G for a minute only on a couch. The working week holds 1.25 G sustainably | EXTRAPOLATION | `results/human_g.json`; `sustained-burn` |

## 4. Tale: the Laisa-guided treatment (story text, proposed)

Dr. Laisa Tawake (medical and biomod specialist, Tale LOCKED) fits every crew member's own model and from it sets a couch trim, a
bladder schedule and an alarm threshold; she reaches a couched patient from the couch's inner side and head end without unstrapping
them (`acceleration-couch` stack_and_medical; couch geometry PR #9). This is story text built on sections 1 and 2; it adds no number.

## Questions for the author

- **W1** Adopt the seven mechanisms as canon mechanism text in `30_BIOTECH_BIOMODS`, or keep them as this program's proposal?
- **W2** Adopt the crew envelope (3 G sustained, 10 G emergency on couches) as an S&E requirement, PROVISIONAL?
- **W3** Keep "Deep Blood" as the short name of the Blood / Metabolic Mod?
- **W4** Name the Neural Cradle's source Wild Zone (OPEN in canon)?

On a yes, the exact rows go to the author for entry (or to `wayfarer-drive-writer` with a written authorization naming file, tab and
range), and the delta rows in `references/fiction_deltas.toml` change from PROPOSED to the adopted standing in a protected pull request.
