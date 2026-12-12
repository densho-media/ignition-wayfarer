# DUST-4: integrated dust protection architecture and decision packet

Issue #65, program #61. Study: a synthesis of DUST-1 (physics, #62), DUST-2 (inventory, #63) and DUST-3 (visual language, #64). Nothing is
promoted; no geometry, parameter, canon, register or Drive value changes. Every number is in `results/architecture.json`, written by
`architecture.py`. Classes: SOURCE, MODEL (read from a DPA result), THEORY, ESTIMATE (a calculation here on the dust-impacts rules, which
are extrapolated 40-480 times above any test: a ranking, not capability), CANDIDATE, FICTIONAL (declared Fiction Delta, zero credit), OPEN.

## Summary

- **The ship needs a passive-first, layered architecture.** Dust at 0.016 c is a mass-in-the-way problem: breaking a grain up removes
  none of its momentum, natural grains are effectively neutral, and the grains that breach (56 µm and up) cannot be tracked. So the
  Science Baseline protection is a stand-off stack wherever the ship leads, plus where and how it flies. Fields, the protective plume,
  the Crown and the Veil stay in the story as declared fiction with zero credit.
- **The missing piece is the stern, and it can be sized.** Engine first, nothing had a stand-off. On the DPA-4 reference leg a stern
  annulus 6.6 m aft of the hull and blade ends (24 t of panels) plus 26 mm of sacrificial armour on the engine fronts (76 t) meet the
  0.1 rule in NOMINAL dust: about **100 t** (LOW 10 t, HIGH 331 t). Monolithic armour on the same disc would be 300 t. The annulus fits
  in the 32.5 m between the hull end and the engine exit plane.
- **Where the ship brakes matters more than what it carries.** The same hardware braking inbound through the Kuiper belt still takes 245
  and 285 breaching grains; closing that needs a 41 m stand-off that does not fit. Flying out of the ecliptic cuts the bow-first Brow
  count from 6,714 to 725 and the inbound stern from 49,529 to 6,391. Leg geometry is the cheapest lever and is a mission rule (K3).
- **The bow stays open.** Bow first the Brow takes 6,714 breaching grains on the reference leg; a plain stand-off would need 43 m, beyond
  the envelope. The canon answer is a far stand-off, the Dustbreak Veil, which is fiction until its cloud is specified (OD-014, Eye 40!E34).
- **"Dust guns" are the Crown role, forward only.** An early push needs little momentum (4.5e-5 of a grain's momentum to miss the Brow at
  1,000 km), so the gate is detection in time, which no source demonstrates for breaching grains. The Crown is therefore a role for
  tracked threats ahead, fiction with zero credit (FD-DUST-D). No stern "gun" is proposed: while braking, the plume fills the volume an
  effector would act in and blinds 12 to 32 degrees around the velocity.
- **Awareness must not depend on the EYE.** With the Brow closure the turrets carry the only optics and the EYE-lance flux counters
  retire. A fixed passive impact-sensor net (Strike Net) on the leading faces measures rate and location in every state, including
  power loss, without being a fifth EYE optic (K5).
- **Cost.** 100 t of stern protection lowers the unadopted four-burn compromise by about 1.3e-4 c (0.0157 to 0.01557 c); the single leg
  carries it (0.5 % of departure mass). Passive layers draw no power; every active watt is Heat Debt against a -1.6 GW root margin.

![Threat to response](figures/a1_threat_response.svg)

## 1. What the three records established

| Record | Facts the architecture rests on |
| --- | --- |
| DUST-1 physics (#62) | 1.15e13 J per kg at cruise; vaporising takes 9e-7 and ionising 4e-6 of a grain's energy and none of its momentum; natural grains have rigidities of 1e6 to 1e11 T m, a 20 u ion about 1 T m; no detection of single 50 µm grains at range; the Kuiper-belt tail slope moves counts about 30x; interstellar gas erosion is uncounted (C9) |
| DUST-2 inventory (#63) | 19 elements, all forward except the DPA candidates; engine first nothing has a stand-off; the closure retires the wells, 24 EYE lances and their flux counters; no element senses dust independently of the EYE; one `PROTECTION_STATE`, engines-off reconfiguration only |
| DUST-3 visual language (#64) | five roles with one colour and shape each, fiction always dashed, neutral matter shown apart from protective layers; claim labels; storyboard frames 6, 8 and 12 wait for this piece |

## 2. Threats and the response to each

| Threat | What it is | Response (layers) | Residual |
| --- | --- | --- | --- |
| T1 gas and fine dust | interstellar gas, grains below about 10 µm: erosion summed over the leg | L01, L06, L12 | gas erosion uncounted (DUST-1 C9) |
| T2 breaching grains | 56 µm (0.23 µg) to about 7 µg at cruise; thousands per leg; untrackable | L01 bow first; L02 and L03 engine first; L04; L12 | bow first above 7 µg; stern beyond the design leg |
| T3 grains beyond the stand-off | about 7 µg to 1 mg; rare; untrackable | L05 (fiction), L09, L12 | GAP-BOW: 6,714 on the reference leg |
| T4 resolvable objects | trackable in time (range OPEN) | L07, L08 (fiction), L09 | forward only; nothing acts along the velocity under thrust |
| T5 charged and ionised matter | impact and plume residue | L10, L11, L14 (all fiction) | credited zero |
| T6 unknowns and faults | sensor loss, power loss, hung flip, damage | L06, L12, L13, L15 | section 6 |

## 3. The layered architecture

| Layer | Role | Standing | Acts on, where | States |
| --- | --- | --- | --- | --- |
| L01 Brow stand-off stack (E04-E06) | passive | Science Baseline (MODEL rules) | every grain, bow first; stops to about 7 µg at 2 m | acceleration, coast |
| **L02 stern annulus** (new) | passive | CANDIDATE | segmented bumper petals over the stern disc outside the plume cones, 6.6 m aft of the hull and blade ends | braking, engine out, power loss |
| **L03 engine-front armour** (new) | passive | CANDIDATE | replaceable plates on the leading engine parts; no stand-off is possible there (the plume) | braking |
| L04 protected shadow, attitude (E13) | passive | Science Baseline | geometry, 0.2 deg | all but the flip |
| L05 Dustbreak Veil (E02) | fiction | FD-DUST-V, zero credit | a far stand-off cloud, bow first only | acceleration, coast |
| **L06 Strike Net** (new) | sensing | CANDIDATE, Science Baseline | fixed PVDF and impact-plasma tiles (the New Horizons SDC principle) on the disruptor layer, Brow rim, stern annulus and cowls; measures, never warns | all, incl. power loss |
| L07 EYE/Seraph (E01, E11) | sensing | Science Baseline | resolvable objects; needs a deployed turret | bow first |
| L08 Crown (E03): the "dust gun" role | fiction | FD-DUST-D, zero credit | tracked threats ahead, close in; seeds the Veil | bow first, cued |
| L09 course and leg geometry | operations | Science Baseline | where braking happens, latitude, flip length | planning |
| L10 forward Lance field (E07, E08) | charged | fiction, zero credit (OD-018) | charged matter only (LOCKED) | per `field_states` |
| L11 stern Lance field (E16) | charged | fiction, zero credit | ionised residue ahead of the stern | braking |
| L12 repair escalation (E19) | passive | Science Baseline; rate OPEN (OD-019) | accumulated damage; no ram-face work under drive | after the fact |
| L13 emergency rules | operations | CANDIDATE | section 6 | faults |
| L14 protective plume FD-DPA-P (E14, E15) | fiction | zero credit | claimed: ionised residue ahead of the stern | braking, selected at the flip |
| L15 protection-state interlocks | operations | CANDIDATE (DPA-2/3) | engines-off reconfiguration, latched before a burn, fail-safe stow | all |

**Interfaces it adds** (to those DUST-2 lists): `STERN_ANNULUS` (mount on the aft structure, which #57's thrust girder now occupies:
DUST-5 must use, not move, it; keep the engine removal passages at r 24 m, the plume cones and the stern Lance lane; radiator view
factor of the blade aft edges OPEN), `ENGINE_FRONT_ARMOUR` (on a fixed cowl ring rather than the moving L4 carriage, K8, so the pin load
share is unchanged), `STRIKE_NET` (self-powered sensor signal, battery-backed logging on the protection bus, reported into
`PROTECTION_STATE` as a rate and a location, never as a warning), `DESIGN_CASE` (sizing in NOMINAL with the LOW-HIGH band, K7).

![Layer placement](figures/a3_layer_placement.svg)

## 4. Passive stern protection (D5), sized

ESTIMATE: the dust-impacts rules (stand-off bumper with a 30 degree cloud and a 1e4 J/m² wall allowance, NOMINAL) on the DPA-4 reference
leg, whose bare-face counts this script reproduces first. Stern disc 4,719 m² (r 45 m less four engine envelopes), engine fronts 1,643 m².

| Dust case | Annulus stand-off | Annulus panels | Engine-front armour | Total panels | Fits before the exit plane (32.5 m) |
| --- | --- | --- | --- | --- | --- |
| LOW | 0.05 m (any thin layer) | 9.5 t | 0.3 mm, 0.8 t | 10 t | yes |
| **NOMINAL (design)** | **6.6 m** | **24.4 t** (0.18 + 5 kg/m²) | **26 mm, 76 t** | **100 t** | **yes** |
| HIGH | 94 m | 55 t | 93 mm, 276 t | 331 t | no |
| Inbound leg, NOMINAL | 41 m | 26 t | 91 mm, 269 t | 295 t | no |
| Same disc, monolithic armour (NOMINAL) | none | 300 t (35 mm) | | | |

Residual expected breaching grains with the NOMINAL hardware (rule 0.1):

| Leg | Engine fronts | Stern disc |
| --- | --- | --- |
| Reference, NOMINAL | 0.10 (21.3 today) | 0.10 (61.2 today) |
| Reference, LOW / HIGH | 0.0 / 7.5 | 0.0 / 41 |
| Shortest leg | 181 | 214 |
| Inbound through the Kuiper belt | 245 (17,239 today) | 285 (49,529 today) |

So D5 closes the stern only where the ship brakes in thin dust; a leg that brakes through the Kuiper-belt dust stays open with any
hardware that fits. Support structure for the annulus is OPEN, the armour is plate only, and plume radiation and backflow onto both are
OPEN (DPA-2's L4 armour flux rises x1.11 in WIDE).

![Residual exposure](figures/a4_residual_exposure.svg)

## 5. Other levers, measured on the same timeline

- **Bow first.** The Brow would need a 43 m stand-off in NOMINAL (10 m in LOW, none under 1 km in HIGH) to meet 0.1 on the reference leg.
  Only the 12 m Lance stands ahead of the Brow inside the envelope, so the bow gap cannot close by moving the disruptor layer; the
  physical form of a far stand-off is the Veil (FD-DUST-V).
- **Out of the ecliptic** (T02 NOMINAL_HILAT: Kuiper-belt dust x0.1, zodiacal x0.3). Reference leg: Brow 6,714 to 725; stern unchanged
  (the reference leg brakes far beyond the belt). Inbound: engine fronts 17,239 to 2,225, stern disc 49,529 to 6,391. The heading is OPEN in
  canon; this is the strongest lever after the braking point.
- **The flip.** At the 300 s assumption the side takes 0.35 grains on the reference leg; if the flip hangs broadside the rate is 4.2 per
  hour there and 19,660 per hour inbound through the Kuiper belt. The flip must be short and happen in thin dust (OD-015).
- **Early deflection (THEORY, not an effector).** To miss the 45 m Brow, a grain detected at range L needs a sideways speed of 45 m × v / L:

| Detection range | Warning | Sideways speed | Share of the grain's momentum |
| --- | --- | --- | --- |
| 1 km | 0.21 ms | 216 km/s | 4.5 % |
| 100 km | 21 ms | 2.2 km/s | 4.5e-4 |
| 1,000 km | 0.21 s | 216 m/s | 4.5e-5 |
| 10,000 km | 2.1 s | 22 m/s | 4.5e-6 |

  The push is small; the detection is the problem. The momentum goes to whatever pushes (ablation vapour, a field source), so a claim
  must name it (DUST-1 section 9 test).

## 6. Operating states and emergencies

![State matrix](figures/a2_state_matrix.svg)

| State | Leads | Acts (credited) | Drawn as fiction | Residual, reference leg (NOMINAL) |
| --- | --- | --- | --- | --- |
| Stowed, docked, EVA | none | passive layers at rest; Strike Net | none | none at docking speeds |
| Acceleration | Brow | L01, L04, L06, L07 (turret deployed and latched before the burn) | Veil, Crown, forward field | Brow 6,714 over the leg (GAP-BOW) |
| Coast | Brow | L01, L04, L06 | Veil, Crown, forward field | as above |
| Coast survey | Brow | as coast, one turret forward, lid open | | windows 0.64 hits over the leg |
| Flip (300 s, engines off) | whole side | L06; reconfiguration: L4 to the chosen pose, stern Lance out, turrets swing | | 0.35; 4.2 per hour if hung |
| Braking | engine fronts, stern disc | **L02, L03**, L04, L06 | plume umbrella (if WIDE selected), stern field | 0.1 and 0.1 with D5 (21 and 61 without) |
| Engine out | stern | as braking; lit pair WIDE, safed pair latched | half the umbrella | as braking (the cap keeps braking time) |
| Power loss | whatever leads | every passive layer unchanged; Strike Net on battery | fields decay (no credit lost) | as braking, 5 h unlit |

**No switching under thrust.** Every pose is chosen in the engines-off flip and held for the 37 to 43 day burn. The plume mode (K6), the
annulus and the armour therefore must serve the whole burn, which is why the credited layers are passive.

| Emergency | Response | Safe state | What stays open |
| --- | --- | --- | --- |
| M1 tracked object ahead, bow first | EYE cue; Crown if cued (fiction); attitude or course change if the warning allows; Strike Net logs | Crown shuttered without a cue | no cue with turrets stowed |
| M2 tracked object while braking | nothing looks along the velocity under thrust; cut the engines only if a look and a course change can follow in time | stay latched | GAP-VELOCITY |
| M3 flip hangs | finish on the attitude reserve | engines off; L4 and Lance complete or latch | 4.2 to 19,660 per hour |
| M4 engine out | diagonal pair lit, safed pair latched | DPA-2 interlocks | half the (uncredited) umbrella |
| M5 power loss | passive layers unchanged; Strike Net on battery | turrets spring-stow, L4 latched, Lance braked | blind forward |
| M6 turret or sensor loss | Strike Net gives rate and location; Crown stays shuttered | turret stows, lid closes | no forward view |
| M7 damage beyond the repair rate | escalation; re-plan the leg (thinner dust, another braking point) | no ram-face work under drive | OD-019 |

## 7. Alternatives compared

| # | Concept | Verdict | Why |
| --- | --- | --- | --- |
| A0 | released forward chain only | not enough | no stand-off engine first: 21 and 61 on the reference leg, thousands inbound |
| **A1** | **passive-first layered (this report)** | **recommended** | the only option whose protection rests on the Science Baseline; fiction stays visible and uncounted |
| A2 | active-heavy (fields and the plume umbrella carry the stern) | rejected as a baseline | zero credit by rule; FD-DPA-P must remove 99 % to 99.998 %; gone at power loss; costs four-burn speed and Heat Debt |
| A3 | detect and deflect fore and aft ("dust guns" everywhere) | rejected | breaching grains cannot be tracked; aft the plume blinds and fills the effector volume |
| A4 | Veil fore and aft | forward only | a cloud ahead of the braking stern sits in the exhaust |
| A5 | operations only | part of A1 | cheapest lever; cannot reach 0.1 bow first |
| A6 | monolithic armour, no stand-off | rejected for the disc | 300 t against 24 t of annulus panels on the same 4,719 m² |

## 8. Budgets reconciled

| Budget | Value | Class |
| --- | --- | --- |
| Passive stern panels (L02 + L03) | 10 / **100** / 331 t (LOW / NOMINAL / HIGH), support structure OPEN | ESTIMATE |
| DPA mechanisms | 20 to 50 t | CANDIDATE (DPA-1) |
| Brow closure with turrets | -0.8 to +15.6 t | CANDIDATE (closure) |
| Crown share | 25 t inside the 100 t forward envelope | SOURCE |
| Strike Net | OPEN (instrument class) | OPEN |
| Four-burn speed | -1.28e-6 c per tonne: -1.3e-5 c (LOW) to -1.28e-4 c (NOMINAL) for D5, on a compromise that is unadopted and already 215 t short | THEORY |
| Wide braking on both four-burn braking burns | about 379 t equivalent (K6 keeps NARROW as the four-burn default) | THEORY (DPA-6) |
| Single leg | D5 adds 0.53 % of the 18,811 t departure mass; burns lengthen by about as much at the verified cap; the propellant margin holds | THEORY |
| Power | passive layers 0 W; defence bands 1.5-3.5 MW proactive to 50-80 MW burst; field services 0.5-2 MW OPEN; stern Lance field has no power line | SOURCE / OPEN |
| Heat | root margin -1.6 GW before defence loads: every active watt is Heat Debt to the warm loop; dust heating itself is small (NOMINAL 34 kW on the Brow disc at 1 AU, HIGH 0.67 MW at the Kuiper-belt peak); plume radiation onto the annulus OPEN; 2,400 K untouched | SOURCE / MODEL / OPEN |
| Envelope | annulus stand-off 6.6 m inside the 32.5 m before the exit plane; 390 m, the stern Lance margin and the removal passages unchanged | MODEL |
| Observation | wells 11 %; turrets 71.7 % deployed, 40.5 % stowed; plume blind cones 12 / 32 deg; Strike Net adds rate and location, not a view | MODEL |
| Thrust | 21.77 MN verified; nothing here needs more | SOURCE |

## 9. Decisions for the author

| # | Decision | Recommended |
| --- | --- | --- |
| K1 | Passive-first layered architecture (A1) as the program direction for DUST-5 and DUST-6 | yes |
| K2 | D5 as a stern annulus plus engine-front armour, sized on the reference leg in NOMINAL dust (about 100 t, CANDIDATE) | yes; inbound braking through the belt stays a residual handled by K3 |
| K3 | Mission rule: brake beyond the Kuiper-belt dust peak and away from the ecliptic where a destination allows; short flip in thin dust | yes; the destination is OPEN in canon |
| K4 | "Dust guns" are the Crown role: forward, close in, cued, fiction with zero credit (FD-DUST-D); no stern effector | yes |
| K5 | Strike Net replaces the retired EYE-lance flux counters; it is not an EYE optic, so not a fifth sensor under the LOCKED four-facet rule | yes; confirm that reading |
| K6 | Wide plume selectable per leg: NARROW default in four-burn accounting, WIDE allowed on the single leg, FD-DPA-P drawn, never counted | yes |
| K7 | Design dust case NOMINAL with the LOW-HIGH band; HIGH a conditional stress test (as dust-impacts, DUST-1 C2/C3) | yes |
| K8 | Engine-front armour on a fixed cowl ring, not the moving L4 carriage | DUST-5 to study |
| K9 | Register GAP-DUST-BOW, FD-DUST-D and FD-DUST-V with the DPA rows of option I5 (section 10) | later, its own protected-path change |

## 10. Science Baseline and proposed Fiction Delta

| Item | Science Baseline | Fiction Delta (proposed, zero credit) |
| --- | --- | --- |
| Stand-off stacks (L01, L02), armour (L03) | Whipple principle, tested to about 10 km/s; extrapolated rules | none |
| Strike Net (L06) | PVDF and impact-plasma detectors fly today (New Horizons SDC, Cassini CDA) | none |
| Leg geometry (L09) | measured dust distributions | none |
| Veil (L05) | a stand-off at kilometres is still a stand-off | FD-DUST-V: cloud density, size and placement that make it work (EXTRAPOLATION, M0) |
| Crown (L08) | ablation recoil exists; early pushes need little momentum (section 5) | FD-DUST-D: detection of small grains at range and an ablation push in time (SPECULATIVE, M0) |
| Lance fields (L10, L11) | fields turn ions, not grains (LOCKED boundary) | OD-018 field, no row until a model gives it a value |
| Protective plume (L14) | the plume vaporises, it does not remove (DPA-1) | FD-DPA-P (DPA-6 draft) |

Drafted rows for the register (not written: a protected path, K9):

```toml
[[row]]
id = "GAP-DUST-BOW"
kind = "GAP"
title = "Bow first the 2 m Brow stand-off lets thousands of grains through on a 0.016 c leg; a plain stand-off would need about 43 m"
evidence = "ESTIMATE"
where = "lab/studies/dust-protection-system/results/architecture.json:brow_standoff"
maturity = "M2"

[[row]]
id = "FD-DUST-D"
kind = "DELTA"
title = "Crown close-in deflection: tracked grains ahead are pushed aside early by ablation recoil"
evidence = "SPECULATIVE"
where = "lab/studies/dust-protection-system/results/architecture.json:deflection"
maturity = "M0"
status = "PROPOSED"

[[row]]
id = "FD-DUST-V"
kind = "DELTA"
title = "Dustbreak Veil: a released cloud kilometres ahead acts as a far stand-off, bow first only"
evidence = "EXTRAPOLATION"
where = "lab/studies/dust-protection-system/results/architecture.json:layers"
maturity = "M0"
status = "PROPOSED"
```

## 11. Visual design principles for DUST-5 and DUST-6

DUST-3's language stands; this piece answers its three questions and adds rules for the new layers.

1. **Five roles, neutral matter apart.** Neutral material stays a property of the threat, drawn as straight grey streaks moving against
   the velocity, never as a layer (DUST-3 Q1, #64 review).
2. **Fiction is dashed, labelled and on request.** The Veil, Crown, Lance fields and the plume umbrella are drawn only when the visitor
   asks, always dashed pink or violet with the FICTIONAL chip, and never with a counter, a kill tally or a success animation (Q2).
3. **Nominal first, with its band.** Counts lead with NOMINAL and carry the LOW-HIGH band beside them, with the conservative assumptions
   named (Q3).
4. **Passive layers look like hardware that takes hits.** The stern annulus as segmented, replaceable petals with visible fasteners and
   service handles, a slightly worn leading face and no glow; engine-front armour as bolted plates on a fixed cowl ring. They read as
   consumables, not as shields with powers.
5. **Sensing is small and fixed.** Strike Net tiles are flush, a few per face, in the sensing colour only on the diagram; on the model
   they are plain instrument tiles.
6. **Direction first.** Velocity yellow, thrust green, the leading face red, in every view; the flip turns the ship, never the arrows.
7. **Gaps are shown, not hidden.** The bow gap and the inbound-braking residual appear as numbers against the 0.1 line in every phase
   view; the page ends on what is still open.

## 12. Open items carried forward

GAP-BOW (OD-014, Veil parameters); gas erosion of the leading faces (DUST-1 C9; sputtering data exist and should be collected); the
Kuiper-belt tail slope (DUST-1 C4); the Pioneer 10/11 and Voyager dust records beyond 5 AU, which DUST-1 did not review; annulus
support structure, plume radiation onto the annulus and the blade-edge view factor (DUST-5); Strike Net mass and coverage (DUST-5);
OD-015 flip timing; OD-018 fields; OD-019 repair rate; OD-020 lid duty; OD-021 Crown; OD-022 defence power and heat; the destination
and heading (canon). Nothing here changes the DPA-6 integration options I1-I5 or the Brow closure decisions B1-B5.

## 13. Sources

The three evidence records under `evidence/` and their pinned inputs; DPA-1 `lab/studies/directional-protection/results/dpa1.json`
(1fff304ea7bbaf74); DPA-4 `lab/studies/mission-replay/results/dpa4.json` (d9f05f0d9d3053e4) and `replay.py` (timeline, faces);
DPA-6 `lab/studies/dpa-integration/results/dpa6.json` (93ab42dc438b92fc); the dust-impacts rules
`lab/studies/dust-impacts/imports/vertex_2_6_874dca7/protect.py`; `data/wayfarer_3d.toml` `[forward_defense]`.
