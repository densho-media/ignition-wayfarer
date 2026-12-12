# Whole-ship dust protection candidate: report (#66, DUST-5)

Status: CANDIDATE, lab variant, not canon. Nothing in `data/`, `src/`, the baseline, the register or Drive changes. Every count below
is an ESTIMATE on the dust-impacts rules (`lab/studies/dust-impacts`, extrapolated hypervelocity rules) from `results/dws.json`
(inputs hash `f14e305bf64a351b`, main 6e76aaf): a ranking on stated rules, not demonstrated protection. Every fictional layer is drawn
and credited zero.

## 1. Result in brief

- **The candidate.** The released Brow with the #51 closure and its four DPA-3 turrets leads bow first; engine first a **Stern Brow**
  (100 bumper segments at x -186, r 1-37.6 m, ports for the four engines and the Lance), a **Brow skirt** (84 segments at x 155,
  r 37-45 m, hung from the Brow rim on 24 struts), four **cowl lips** and **cowl armour rings** (26.6 mm, fixed, aft of the L4) and a
  **Crown-face facing** lead; a **Strike Net** of 236 tiles counts impacts on every face that leads. The #57 Crown girder carries the
  Stern Brow through eight posts on the Crown hub aft face.
- **Mass: 88.8 t installed** (DUST-4 band 10-331 t, NOMINAL 100 t). Armour is 85 % of it (75.1 t); the segments, lips and skirt are
  3.8 t and their supports 3.8 t, because the parts they shadow lie 190-357 m forward and act as their own rear walls.
- **Budget.** The stern meets one combined 0.1 critical events on the reference leg in NOMINAL dust (disc 0.015, armoured cowls and
  Crown faces 0.085). It does not meet it in HIGH dust (11), braking inbound through the Kuiper belt (240) or on the short leg (178).
- **What stays uncovered, named.** The four exhaust bores (78 m², the jet path; about 1 grain per reference leg), the Brow bow first
  beyond its 2 m stand-off (GAP-BOW, 6,714), the side for the 300 s flip (0.35) and 5 m² of cell edges and the Lance annulus. The whole
  ship does not meet 0.1 under any architecture studied.
- **Radiator.** The stern takes 1.45 % of the HOT blades' view (1.34 % net rejection); a uniform annulus takes 3.7 %, a stern disc to
  r 45 m 2.4 %.
- **Fixed, not deployable.** A deployable Stern Brow gains 1.45 % of the HOT view in acceleration only and adds 0.6 t of hinges and a
  stuck-segment failure mode that leaves a sector bare for a 37-day burn. Recommended: fixed segments.

## 2. What the stern sees engine first (survey)

`survey.py` casts 39,728 rays forward (+X, 0.4 m cells, r ≤ 45 m) through the built ship with the #57 members, and records the first
part each grain meets (`results/stern_map.json`, `figures/dws_stern_plan.png`):

| Zone | Area | What a grain meets first | Where |
| --- | --- | --- | --- |
| BULKHEAD | 2,243 m² | V-groove radiator bulkhead, three thin specular foils | x about 6, r 6.1-37 m |
| BROW_AFT | 2,034 m² | Brow aft face, rim girder, stowed turrets | x 170-177, r 37-45 m |
| ENGINE | 1,556 m² | Fiji engines (DFC parts), inside each 11.44 m envelope | x -200 to -183 |
| CROWN | 523 m² | Crown frame, #57 girder, HGA, blade aft edges | x -179.24 to -132 |

The aftmost part outside the engines is the Crown hub aft face (x -179.24). Nothing beyond the engines lies aft of x -186.22.

## 3. Layout

| Part | Layer | Where | Notes |
| --- | --- | --- | --- |
| Stern Brow, 16 HUB + 84 WEB segments | L02 | x -186.0, r 1.0-37.6 m, 3-41 m² each | 0.35 kg/m² C/C bumper on 0.45 kg/m edge frames; one lift each; ports r 11.94 m (engines) and 1.0 m (Lance) |
| Stern Brow frame | L02 | forward face | hub ring r 6.5, five hoops (broken at the ports), four spokes (the only lanes between ports), eight posts to the Crown hub aft face |
| Brow skirt, 84 segments | L02 | x 155, r 37-45 m | 0.6 m overlap with the Stern Brow edge; hung from the Brow rim aft face (x 171.39) on 24 struts between the turret pylons |
| Cowl lips | L02 | x -199.85, r 11.44-12.44 m per engine | close the port margin (the engine axes converge 0.45 m between the cowl and Stern Brow planes); leave aft with the engine |
| Cowl armour | L03 | x -199.8, r 4.35-11.44 m per engine | 26.6 mm C/C on a fixed ring (K8), 16 plates; the inner edge clears the WIDE plume display envelope (4.05 m) |
| Crown-face facing | L03 | x -191.3, r 2.15-4.35 m | facing on the DFC shield aft face; the fuel feed passes through (cut-outs at detail stage) |
| Strike Net | L06 | 236 tiles | 24 Brow face, 12 Brow rim, one per Stern Brow and skirt segment, four per cowl; rate and location, never a warning |

Option comparison (`figures/dws_options.svg`; t, NOMINAL):

| Option | Panels | Supports | Armour | Cowl ring | Net | Hinges | Installed | HOT view blocked |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| U: uniform annulus (DUST-4 D5 as sized) | 25.38 | 13.58 | 75.97 | 6.08 | 0.14 | 0 | 121.1 | 3.73 % |
| C45: Stern Brow to r 45 m | 3.72 | 4.47 | 75.07 | 6.00 | 0.14 | 0 | 89.4 | 2.36 % |
| **C37K: Stern Brow to r 37.6 m + Brow skirt (recommended)** | 3.79 | 3.78 | 75.07 | 6.00 | 0.14 | 0 | **88.8** | 1.45 % |
| D: C37K on hinges | 3.79 | 4.35 | 75.07 | 6.00 | 0.14 | 0.60 | 90.0 | 1.45 % |

U is not buildable as DUST-4 drew it: its 26 mm plate covers the four exhaust bores, and its ring, 6.6 m aft of the blade ends, cuts
through the #57 Crown frame volume. Supports are a screen (CFRP, f ≥ 0.5 Hz, braking load at 0.169 g with FS 1.4 and DLF 1.25):
spokes R 0.40 m, 30.5 m long, 0.52 Hz; hoops R 0.08 m; posts 6.7 m, 6.1 Hz; skirt struts R 0.12 m, 16.4 m, 0.73 Hz.

## 4. The 0.1 criterion: per region or combined

The dust-impacts rule is "≤ 0.1 expected critical events per mission (P ≥ 0.9)". Written per mission, it is one budget for the
whole ship. DUST-4 applied it per region (Brow 0.1, engine fronts 0.1, stern disc 0.1), which lets the stern alone reach 0.2.

| Reading | Disc target | Armour target | Bumper | Armour | Stern events |
| --- | --- | --- | --- | --- | --- |
| Per region (DUST-4) | 0.1 | 0.1 | 0.18 kg/m² (393 µm grain) | 25.3 mm, 71.5 t | 0.2 |
| **Combined stern (this variant)** | 0.015 | 0.085 | 0.35 kg/m² (786 µm grain) | 26.6 mm, 75.1 t | **0.1** |

The combined split is the lightest of twelve tried. Combined costs 3.6 t more. The bores (1.01) and GAP-BOW (6,714) are reported
outside any budget because nothing passive fits there; the whole ship meets 0.1 under neither reading. No efficacy is claimed.

Residuals of the candidate (expected critical events per leg; `results/dws.json`, `residual`):

| Case | Disc | Armoured | Bores |
| --- | --- | --- | --- |
| Reference, LOW | 0.00 | 0.00 | 0.00 |
| Reference, NOMINAL | 0.015 | 0.085 | 1.01 |
| Reference, HIGH | 4.53 | 6.41 | 43.7 |
| Inbound, NOMINAL | 27.5 | 212.5 | 819.5 |
| Short, NOMINAL | 21.1 | 157.0 | 544.0 |

The inbound and short legs stay residuals handled by the mission rule K3 (brake beyond the dust peak), as in DUST-4.

## 5. States

`results/states.json` reads the eight DUST-4 state columns from the DPA-4 replay rows (no new simulation; scenario, phase, mechanism
enums and hazard rate per state). The review file plays them at frames 10-80 with the ship turned to its attitude and the velocity
held at +X in the world (`figures/dws_states.png`, `dws_states.gif`):

| State | Attitude | Leads | Mechanisms (replay) | Uncovered, grains per leg | Fiction drawn (zero credit) |
| --- | --- | --- | --- | --- | --- |
| Stowed | bow first | nothing (docking speeds) | all stowed, latched | none | none |
| Acceleration | bow first | Brow | NARROW plumes latched, turrets stowed | GAP-BOW 6,714 | Veil, Crown cue, forward field |
| Coast | bow first | Brow | engines off | GAP-BOW 6,714 | Veil, Crown cue, forward field |
| Survey | bow first | Brow | one turret out, lid open | GAP-BOW 6,714 | Veil, forward field |
| Flip | broadside | side, then stern | engines off for 300 s; WIDE latched and Lance out for the burn | bores 1.01, stern 0.015, side 0.35 | forward field |
| Braking | engine first | Stern Brow, cowls, Crown face, bores | WIDE latched, Lance out, two turrets off-axis | bores 1.01, stern 0.015 | Lance field, plume umbrella |
| Engine out | engine first | as braking | diagonal pair burns, safed pair latched | bores 1.01, stern 0.015 | Lance field, plume umbrella |
| Power loss | engine first | as braking | fields decay; turrets and Lance on their own safe-state feeds (DPA-3) | bores 1.01, stern 0.015 | none |

Modelled mechanism motion (turret hinge and polar angles, lids, Lance stages, plume display envelopes) is solid geometry from the
DPA-2/3/4 records; speculative protection is dashed pink in its own collection (`VAR_DWS_FICTION`) and appears only from frame 110.
No mode switches under thrust: the plume mode and every pose are set in the engines-off flip and held for the burn. The passive layers
need no power and act in every state, so power loss leaves the stern as it was. Emergency observation (the turrets, B3) and impact
monitoring (the Strike Net) stay separate: the Strike Net measures impacts and is not a view.

## 6. Radiator and heat

Monte Carlo view factors from the HOT blades (cosine-weighted, both faces, other blockers ignored): the Stern Brow intercepts 1.45 %
of their view, 1.34 % of net rejection once its own re-emission is counted. A segment sees the blades with F = 0.167 and settles near
943 K from the blades alone (grey, two-sided), inside C/C limits. Nozzle and plume radiation and backflow onto the cowls and the
stern stay OPEN (DPA-2 noted ×1.11 heating in WIDE). Physical radiator area is unchanged. Strike Net power is about 35 W; the
passive layers add no load to the -1.6 GW root margin.

## 7. Interfaces and clearances

BVH distance from every new part to the nearest visible built mesh at frame 2 (`results/clearances.json`; members sampled along
their surface, 1 m joints at each end excluded):

| Group | Parts | Smallest clearance | Nearest |
| --- | --- | --- | --- |
| Stern Brow segments | 100 | 0.79 m | Lance stage 1 (inside its port) |
| Stern Brow frame | 202 | 0.95 m | Crown cluster frame (posts beside the hub) |
| Brow skirt | 28 (every third) | 0.89 m | arch collar at x 155 |
| Skirt struts | 24 | 1.16 m | Brow shield rim |
| Cowl armour and lips | 100 | 0.03 m | DFC fuel feed (Crown-face facing sits on its face; cut-outs at detail stage) |

- Envelope: the cowl aft face (x -199.9) and the stern (x -186) stay inside the 390 m envelope (aft end x -200).
- Engine removal: the ports (r 11.94 m) exceed the engine envelope (11.44 m) at the Stern Brow plane; the lips and cowl armour leave
  aft with each engine. The drawn port edge steps by one 0.25 m cell; the engine envelope still clears it by more than 0.3 m.
- Lance: the 1.0 m port clears stage 1 (0.70 m) and its free lane (0.82 m); the stowed tip (x -186.74) sits in the port.
- Plume: the cowl inner edge (4.35 m) clears the WIDE display envelope at the cowl plane (4.05 m); the Stern Brow stands 13 m
  forward of the exit plane.
- Turrets: the skirt hangs 6.9 m aft of the turret swing; the deployed heads (r up to 50.1 m) look past the skirt and the stern.
- Service: segments lift off individually; the Crown hub is reached by lifting two HUB segments; the skirt from the Brow service
  routes. The first post route (from the #57 aft ring) touched the cluster fuel and power runs and was replaced.
- #57: unchanged; the Stern Brow load joins the Crown hub, which the whole-ship PSA re-verification (#74) must now carry.

## 8. Budgets against #65

| Item | DUST-4 band | This candidate |
| --- | --- | --- |
| Installed mass | LOW 10 t, NOMINAL 100 t, HIGH 331 t | 88.8 t (NOMINAL sizing) |
| Mission share | | 0.47 % of the single-leg departure mass; four-burn cruise change -0.00011 c (0.016 c stands) |
| Power | | 0 W passive; Strike Net about 35 W |
| Heat | | 1.34 % of HOT-blade net rejection; no load on the root margin |

## 9. Carried forward (K1-K9, owner 2026-12-12)

| K | DUST-4 decision | DUST-5 |
| --- | --- | --- |
| K1 | Passive-first layered architecture | built: every credited layer is passive |
| K2 | D5 stern annulus plus engine-front armour | optimized into the Stern Brow, skirt, lips and cowl armour; 88.8 t vs 100 t |
| K3 | Brake beyond the dust peak (mission rule) | kept; inbound and short legs stay residuals |
| K4 | "Dust guns" are the Crown role, forward, zero credit | drawn as the Crown cue, dashed, forward only |
| K5 | Strike Net replaces the retired flux counters | 236 tiles; not an EYE optic |
| K6 | Wide plume selectable per leg, never counted | WIDE drawn in braking, latched, zero credit |
| K7 | NOMINAL design case with the LOW-HIGH band | kept |
| K8 | Engine-front armour on a fixed cowl ring | adopted in the candidate; lips added |
| K9 | Register rows | deferred to its own protected authorization; nothing written |

## 10. Open owner questions

- W1. Take the Stern Brow (r 37.6 m) plus Brow skirt as the DUST-6 basis, with fixed segments?
- W2. Read the 0.1 rule as one combined stern budget (this variant) rather than per region (DUST-4)?
- W3. Confirm the cowl armour and lips on a fixed cowl ring that leaves with each engine (K8).
- W4. Accept the bore residual (about 1 grain per reference leg on the injector ring and lattice ends) as a named uncovered zone, or
  ask for an engine-side study of what the bores can take?
- W5. Confirm the Strike Net as impact monitoring only, kept apart from emergency observation.
- W6. K9 (register rows) stays deferred to its own protected change.

Open, not decided here: support joints and thermal distortion, nozzle and plume heating of the stern, the bore parts' capability,
the foil bulkhead's damage tolerance, Strike Net electronics, whole-ship PSA re-verification with the #57 girder and the Stern Brow.

## 11. Reproduce

```
python3 lab/variants/whole-ship-dust-protection/variant.py                                   (~50 s; results/dws.json, states.json)
/snap/bin/blender -b --factory-startup --python lab/variants/whole-ship-dust-protection/survey.py      (~2 min; stern_map.json)
/snap/bin/blender -b --factory-startup --python lab/variants/whole-ship-dust-protection/make_review.py -- --out runs/dws/REVIEW_DWS.blend
/snap/bin/blender -b runs/dws/REVIEW_DWS.blend --python lab/variants/whole-ship-dust-protection/render_review.py -- --out runs/dws/stills
python3 lab/variants/whole-ship-dust-protection/figures.py runs/dws/stills
python3 lab/variants/whole-ship-dust-protection/tests/test_variant.py
```

The review file needs the built assets and `runs/brow-closure/FWD_CANDIDATE.blend` (`lab/variants/brow-eye-closure/gen_closure.py`).
