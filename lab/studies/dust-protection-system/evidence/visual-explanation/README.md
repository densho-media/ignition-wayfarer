# DUST-3: visual language and educational storytelling (issue #64, program #61)

Supporting record for the later DUST synthesis (#65), not a published lab entry. This folder is the only thing the piece owns: it
edits no entry root, index, TODO, data, generator, website page or film asset (#59), and it chooses no protection mechanism. It
proposes how to *show* dust protection; the architecture (DUST-4), the candidate geometry (DUST-5) and the page (DUST-6) decide
what is shown.

**Evidence pin.** Every number in the figures is read by `figures.py` from result files at **main 3eeb8ab** (DPA-6 merged) with
`git show`, never retyped; `figures/sources.json` records the blob of each input. Model views reuse renders already committed by the
Brow closure candidate and the DPA-5 film (edition 2); nothing was rendered for this piece.

| Input | What it gives the story |
| --- | --- |
| `lab/studies/dust-impacts/results/dust.json` | speeds, grain masses, impact regimes, the largest grain the 2 m stand-off stops |
| `lab/studies/directional-protection/results/dpa1.json` | ship proportions for the schematic (Brow, blades, rings, engines, Lance) |
| `lab/studies/mission-replay/results/dpa4.json` | reference leg phases and expected breaching grains (NOMINAL, LOW, HIGH) |
| `lab/studies/dpa-integration/results/dpa6.json` | standing of every DPA piece (candidate, not production) |
| Brow closure `closure_brow.png`; DPA-5 stills `flip_top.jpg`, `braking_stern.jpg` | the model views (F5) |

Run: `python3 lab/studies/dust-protection-system/evidence/visual-explanation/figures.py` (under 1 s, Pillow and git only).

## 1. The packet

| Figure | What it is for |
| --- | --- |
| [storyboard.svg](figures/storyboard.svg) | the twelve-frame journey, each frame with its claim label (start here) |
| [f1_speed_ladder.svg](figures/f1_speed_ladder.svg) | familiar speeds to 0.016 c on one log axis; what an impact does at each speed; energy per kilogram |
| [f2_tiny_grain.svg](figures/f2_tiny_grain.svg) | grain energy at cruise as an equal-energy car; the largest grain one stand-off stops at 7 km/s, 68 km/s and 0.016 c, drawn to scale |
| [f3_layers.svg](figures/f3_layers.svg) | the five protection roles: what each acts on, what it cannot do, its standing, who owns the open item |
| [f4_phases.svg](figures/f4_phases.svg) | whole-ship schematic for acceleration, coast, flip, braking: travel, thrust, leading face, layers, exposure against the 0.1 rule |
| [f5_model_views.png](figures/f5_model_views.png) | the same role language as callouts on model renders of the candidate geometry |
| [f6_motion.svg](figures/f6_motion.svg) | a 24 s CSS motion sample: bow first, flip, engine first; a still frame under `prefers-reduced-motion` |

![Storyboard](figures/storyboard.svg)

## 2. Storyboard

The order moves from what a visitor already knows to what nobody knows yet. Each frame has one idea, one picture and one label.

| # | Frame | Picture | Says | Label | Feeds |
| --- | --- | --- | --- | --- | --- |
| 1 | A grain of sand | a 0.1 mm grain on a millimetre ruler | this is the size we mean | MEASURED | DUST-6 opener |
| 2 | How fast is fast | F1 ladder: car, airliner, station debris, Giotto, 0.016 c | each step is ten times faster; cruise is 4,797 km/s | MEASURED (0.016 c CANON) | F1 |
| 3 | Speed squared | F2 left: a 1 µg grain carries the energy of a 1 t car at 17 km/h; a 1 mg grain, 546 km/h | energy grows with v² | THEORY | F2 |
| 4 | Beyond any test | regime bands: tested, extrapolated, untested above ~1,000 km/s | no laboratory has made this impact | EXTRAPOLATION | F1 |
| 5 | Same shield, smaller grain | F2 right, spheres to scale: 3.4 g → 36 mg → 7.3 µg | the 2 m stand-off stops less as speed rises | EXTRAPOLATION, CANDIDATE stack | F2 |
| 6 | Where the dust is | three regions, dashed | densities and envelopes come from DUST-1 | PLACEHOLDER | DUST-1 |
| 7 | Two kinds of matter | a straight neutral path, a bent charged path | fields turn charged matter only; vaporised is not removed | THEORY | F3 |
| 8 | Five roles | the role key | one colour and one shape per role; fiction is dashed | MODEL, FICTIONAL | F3 |
| 9 | Bow first | F5 panel 1: closed Brow, deployed turret, Lance | acceleration and coast: the Brow leads | MODEL, CANDIDATE | F4, F5 |
| 10 | The flip | F5 panel 2 | 300 s broadside, engines off: the side has no stand-off | MODEL, OPEN | F4, F5 |
| 11 | Engine first | F5 panel 3 | braking: the engines lead; the plume umbrella is drawn, never counted | FICTIONAL, OPEN | F4, F5, F6 |
| 12 | What is still open | expected breaching grains against 0.1 | the counts and their owners: nothing here closes yet | OPEN, PLACEHOLDER | F4, DUST-4 |

Frames 6 and 12 are placeholders by design: their values and wording wait for DUST-1 (hazard evidence), DUST-2 (inventory, emergency
awareness after the 24 EYE-lance dust counters were removed by the closure) and DUST-4 (architecture and decisions).

## 3. Visual language

**Roles, not gadgets.** Every protective element is drawn in the colour and shape of its role, so a visitor can read a new view
without a legend after frame 8. Colours are existing site tokens (`docs/WEB_IDENTITY.md`); the shape carries the role when colour
cannot.

| Role | Token | Shape | Motion (DUST-6) | Never |
| --- | --- | --- | --- | --- |
| Passive interception | `--fn-SHIELD` #E7C876 | filled square, solid surfaces | none: it is mass, it just stands there | glow or pulse |
| Environmental sensing | `--fn-SENSORS_COMMS` #59E7EF | eye, outward arcs | a single slow sweep when a window opens | a target reticle or a lock-on |
| Charged matter | `--wf-violet` #8C83C5 | arc with a plus sign; curved paths | charged residue bends; neutral grains pass straight through it | a force field that stops everything |
| Neutral material | `--fn-STRUCTURE` #C5C5C8 | solid dot; straight paths | straight lines only | bending in a field |
| Fictional active mitigation | `--wf-plasma` #D99AC9 | diamond, **always dashed** | drawn only on request, with its label | a counter, a kill tally, a success animation |

**Direction of travel.** One rule across every view, matching the DPA-5 film: a yellow arrow is the velocity, a green arrow the thrust
on the ship, and the face that meets the dust gets a red line. Dust is drawn as short streaks moving against the velocity in the ship
frame. The flip turns the ship, never the arrow.

**Scale.** Familiar comparisons come first (a ruler, a car, the speed ladder); every log axis says so; objects drawn to scale say so
(F2: 1 mm = 9 px); schematic views say "schematic"; time compression is stated on every frame as the film does.

**Functional aesthetic.** The look is instrument-like: dark panels, hairlines, real model renders, restrained colour. Nothing glows
unless it emits (the plumes), nothing moves unless it moves in the model, and nothing is drawn as hitting, firing or destroying. The
Crown close-in mitigation appears only as a named role with OD-021, never as an effector with a range, rate or energy.

## 4. Audience journey and information hierarchy

| Step | Visitor question | Answer on screen | Depth behind a disclosure |
| --- | --- | --- | --- |
| Arrive | "Why is dust a problem?" | frames 1-3: one sentence and one picture each | the ½ m v² line, the grain masses |
| Understand | "Can't a shield stop it?" | frames 4-5 | regimes and their sources, the impact rules, the stack thicknesses (PROTOTYPE) |
| Distinguish | "What can a field do?" | frames 7-8 | neutral vs charged, vaporised vs removed |
| See it on the ship | "Where does it hit?" | frames 9-11 and the motion sample | phase table, leading faces, the DPA-4 replay link |
| Judge | "So is the ship safe?" | frame 12: the counts against 0.1, and "not yet" | LOW/NOMINAL/HIGH, the open items and their owners |

Hierarchy on each WOS page (`docs/WOS.md` sections 6 and 7): one picture, one sentence, one claim chip, one primary action ("Next").
Numbers sit behind the picture, sources behind the numbers. A first-time visitor can stop at any step and leave with a true statement.

## 5. Claim labels

Every value, picture and caption carries one label. Labels are text chips; colour and border style only reinforce them.

| Label | Means | Chip | Example |
| --- | --- | --- | --- |
| MEASURED | observed or tested | solid green | Giotto at 68 km/s; light-gas-gun tests to ~10 km/s |
| THEORY | follows from physics | solid blue | ½ m v²; fields do not deflect neutral grains |
| EXTRAPOLATION | physics carried beyond tests | dotted blue | impact rules above ~10 km/s |
| MODEL | read from the model or its renders | solid light | ship proportions, the reference leg |
| CANDIDATE | a lab candidate, not production | solid amber | Brow closure, turrets, stern Lance, 5 mm stack |
| FICTIONAL | declared Fiction Delta, zero credit | dashed pink | FD-DPA-P plume umbrella |
| OPEN | not known; shown as OPEN, never a number | ○ hollow grey | field strength OD-018, stack OD-014 |
| PLACEHOLDER | waiting for another piece | dashed grey | frames 6 and 12 |

The page also keeps the WOS data class (SPEC, NOM, SIM, SCENARIO, EXAMPLE) and the track (RESEARCH or FICTIONAL) of each value; the
claim label adds the evidence standing the visitor needs to trust a picture. It maps to the evidence classes of
`references/fiction_deltas.toml` (MEASURED, THEORY, EXTRAPOLATION, CANON; FICTIONAL rows are SPECULATIVE there) and adds MODEL,
CANDIDATE, OPEN and PLACEHOLDER for presentation.

## 6. Interaction and accessibility (spec for DUST-6)

- One shell module (Engineering), every layout profile: the storyboard is a vertical sequence on compact and terminal, a two-column
  stage with a step rail on the workstation. Same frames, same controls.
- Keyboard: Next and Back buttons, the step rail as a tab list, the phase scrubber as a slider with arrow-key steps; no hover-only
  information; focus ring per `docs/WEB_IDENTITY.md`.
- Every figure has a title and a description (the SVGs here do), and every chart has its numbers as a table behind a disclosure.
- Colour never carries meaning alone: role shapes, claim chip text, line styles (dashed = fiction).
- Contrast at least 7:1 for body text, 4.5:1 for small labels on `--surface-1`; the figures use only the identity palette.
- Text stays HTML, not baked into images, except in the model-view plate (F5), whose callouts DUST-6 should redraw as HTML over the
  render.

## 7. Animation approach

- Restrained: motion only where something moves in the model (the flip, the L4 carriage, the turret, the plume); one moving idea at
  a time; never decorative loops behind text.
- Opt-in for anything longer than a few seconds: a play button, not autoplay. The F6 sample autoplays only because it is a sample.
- `prefers-reduced-motion`: a still frame with the same caption (F6 demonstrates it); the scrubber stays usable.
- Cheap: CSS transforms on SVG, or the existing DPA-4 replay rows and model views. No new render campaign, no WebGL scene for this
  story, and the DPA-5 film is linked, not re-cut (#59 owns it).
- Honest timing: every compressed timeline states its factor; the flip is 300 s, the burns are weeks.

## 8. Placeholders and hand-offs

| Item | Placeholder here | Filled by |
| --- | --- | --- |
| dust environment by region, rates and envelopes | frame 6 | DUST-1 (#62) |
| what the ship has today, emergency awareness without the EYE-lance counters | frame 8 sensing card, frame 12 | DUST-2 (#63) |
| the chosen layered architecture, threat-to-response map, phase matrix | role cards, frames 9-12 | DUST-4 (#65) |
| candidate geometry and deployment states | F5 uses DPA renders | DUST-5 (#66) |
| the page, interaction and model-derived sequence | sections 4-7 | DUST-6 (#67) |

## 9. Limits

- No physics, performance or mechanism is new here; every number traces to the pinned result files, and the four everyday speeds
  are common knowledge. The plume umbrella (FD-DPA-P), the Lance field (OD-018), the stack (OD-014) and Crown mitigation (OD-021) stay
  OPEN with zero Science Baseline credit.
- The schematic (F4, F6) uses DPA-1 proportions, not geometry; F5 renders show candidate geometry, not production.
- Exposure counts are the DPA-4 reference leg (NOMINAL, bare prototype 5 mm faces, no plume or field credit); they are not a
  survival or qualification statement.
- The film stills in F5 show illustrative plumes and dust streaks, as the film states.

## 10. Questions for synthesis (DUST-4)

1. Keep five roles, or fold "neutral material" into a property of the threat (it is not a layer)? The packet keeps it, because
   the visitor needs a picture of what no field can touch.
2. Should the fictional mitigation ever be animated before DUST-4 decides its standing? The packet says only on request, dashed.
3. Which counts lead frame 12: NOMINAL only, or the LOW-HIGH range? The packet shows NOMINAL with the range as a band.
