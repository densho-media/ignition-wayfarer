# Mobile visitor journey: design study (#158, program #155)

| Kind | Status | Question | Model base | Open owner questions |
| --- | --- | --- | --- | --- |
| design study | ACTIVE | How should a phone visitor move from wonder (Discover) to exploration (Explore) to evidence (Science)? | main 489608d site, current `web/thumbs/` pictures | O1–O4 below |

Static study only: nothing in `web/`, `tools/` or CI reads this folder, and no production file changes. The shared shell (#159) and the
Discover, Explore and Science pieces (#162, #161, #160) implement from it.

## Files

| File | What it is |
| --- | --- |
| `figures/board-1-discover.jpg` | Discover opening and the scroll sequence (four phone frames) |
| `figures/board-2-explore.jpg` | Explore at rest, with the Bow Shield sheet, and the thumb-reach zones |
| `figures/board-3-science.jpg` | Science: questions, one question, its evidence, Ship state as rows |
| `figures/board-4-landscape.jpg` | Compact landscape 844 × 390: Explore with a docked sheet, a simulation split |
| `figures/board-5-tokens-states.jpg` | Type scale, spacing, colour roles, visual states, gestures and alternatives |
| `figures/01-…15-*.jpg` | Each phone frame alone at 390 × 844 (landscape 844 × 390) CSS px |
| `figures/before-*.jpg` | The five current phone views the owner reported (built site at 489608d, 390 × 844) |
| `study.py`, `study.css` | Generate `study.html` (icons from `tools/wos.py` `ICONS`, pictures from `web/thumbs/`) |
| `render.js`, `before.js` | Playwright renders of the study and of the current site |

Reproduce: `python3 work/wayfarer-mobile-design/study.py && node work/wayfarer-mobile-design/render.js`. For the before views,
`python3 tools/wos.py --out runs/wos-preview`, serve that folder on port 8811, then `node work/wayfarer-mobile-design/before.js`.

## What the current phone views get wrong

Overview: a 3:1 band gives the ship 130 px, then a guidance box and cards. Explore: three tab rows of chrome and a block of buttons
leave the canvas a third of the screen. Simulations: a second tab row stacked under the ship line and a long paragraph before the
stage. Engineering: a "What this shows" box repeated on every page. Status: a four-column table crushed to one word per line. The
ship line carries a permanent advisories count (12) on every page.

## Decisions

- **Three destinations**, a bottom bar on a phone, a left rail in short landscape, the existing top line on a workstation:
  Discover (`/`), Explore (`explore/`, `viewer/`, `interior/`, `exterior/`, `play/`), Science (`simulations/`, every simulation,
  `engineering/…`, `status/`, `status/benchmark/`). Every URL stays where it is; only the grouping in `tools/wos.py` `MODULES` changes.
  `g` + o/e/m/n/t keep working (o → Discover, e → Explore, m/n/t → their Science pages).
- **No stacked navigation.** The section tab row goes on a phone. Explore switches views with one segmented control on the canvas;
  Science is a question list whose pages open with a back arrow and a title. One header row per page, never two.
- **No persistent alert counts.** The COAST, rings and cabin chips and the advisories count leave the ship line; they live in
  Science › Ship state. The scenario chip stays on the page that runs one.
- **Ship first.** Discover opens on a full-bleed model picture with the name, one line, one amber action ("Explore the ship") and
  "How we know" into Science. Scrolling gives three chapters (drive, habitat, inside the hull), each a picture, one sentence, its
  evidence marks and one link, then the hand-over to Science and to IGNITION. No hero card, guidance box or tour.
- **Explore is the canvas.** Top: mark, MODEL chip, Help. Right edge: Parts list and Reset view. Bottom: the Ship / Systems / Cutaway
  switch, Walk inside (primary) and Go outside. A tapped part opens a sheet (peek 120 px, half 372 px, full to 64 px below the top)
  with its function eyebrow, name, one sentence, at most two values with marks, and one action into Science. Engines load only on
  Walk inside / Go outside, as now.
- **Science runs question → answer → evidence.** A question page: picture with "Run it", the question, the one-line answer, then
  "What we know, and how" as rows, each led by an evidence mark. The simulation keeps a sticky stage (about 300 px of 844), controls
  below it, and three disclosures: the numbers, sources and studies, fiction in this answer. Ship state is rows (name, value, class,
  status), never a table at 390 px.
- **Five evidence marks**, glyph + word, never colour alone: ● Established physics (cyan), ◐ Modeled result (cyan, dashed),
  ◇ Design target (ink), ○ Unresolved (warn), ✦ Fictional assumption (violet). They sit beside, not instead of, the data classes
  (SPEC, NOM, SIM, SCENARIO, EXAMPLE) and the canon statuses (BASELINE, DERIVED, LOCKED, WORKING, OPEN). Proposed source mapping
  for #160: MEASURED and THEORY → established physics; FITTED, ESTIMATE and simulation output → modeled result; SPEC choices →
  design target; OPEN, HOLD and unresolved problems → unresolved; EXTRAPOLATION, SPECULATIVE and Track F register entries →
  fictional assumption.

## Tokens (PROTOTYPE until #159 lands)

| Role | Token | Value | Contrast on `--surface-1` #0C1118 |
| --- | --- | --- | --- |
| Page, space | `--space` | #05070B | — |
| Text | `--ink` | #E6EDF5 | 16.0:1 |
| Secondary text | `--muted` | #9BA9B9 | 7.9:1 |
| Action fill (label #14100A on it 9.5:1, pressed #C9852A 6.2:1) | `--amber` | #F2A93B | 9.5:1 |
| Links, text actions | `--amber-ink` | #FFC56E | 12.1:1 |
| Science detail | `--cyan` | #74D7E8 | 11.4:1 |
| Fiction | `--violet` | #B9A9F2 | 9.0:1 |
| Open, unresolved | `--warn` | #E9B85A | 10.3:1 |
| Control edges (secondary buttons, switch, tools) | `--control-edge` | #5A6E88 | 3.6:1 (WCAG 1.4.11 needs 3:1) |

Type is the system font (no download): display 34/38 600, title 24/30 600, body 17/25, label 13/16 600 caps, data 15/20 mono 500,
note 14/20. Running text never below 16 px on a phone. Spacing on a 4 px grid (4, 8, 12, 16, 24, 32, 48), page gutter 16 px plus
the safe-area insets, targets 48 px (44 minimum), the primary button 52 px.

## Interaction rules for implementation

1. One primary (amber, filled) action per screen; everything else is secondary (outlined) or a text link.
2. The primary action and the destinations sit in the bottom 42 % of a 390 × 844 screen; the top line holds only the mark, the
   title or back arrow, and Help.
3. Every view state that the Back button should undo is a URL: a Discover chapter anchor, an Explore view or part (`#part=`),
   a Science question, an open sheet. Browser Back closes an open sheet before it leaves the page.
4. Gestures always have a visible or keyboard alternative (board 5): drag/arrow keys and Reset, pinch/+−, tap/Parts list,
   sheet drag/handle button cycles and Close, swipe/back arrow. No long press, hover-only or multi-finger-only control.
5. `prefers-reduced-motion`: no auto-turn, camera cuts instead of fly-to, sheets snap; parallax and scroll-linked motion are off.
6. Focus is the 2 px ignition ring with 3 px offset on every control; the sheet traps focus while full and returns it to the part
   or Parts list on close; the bottom bar is a `nav` landmark with `aria-current`.
7. Landscape (height under 500 px): destinations in a 76 px left rail, sheets dock right at most 45 % of the width, simulations
   split stage left and controls right. Same controls as portrait.
8. Guidance is one hint line on the canvas until the first touch, and one dismissible line elsewhere at most; it is never repeated
   on every page.
9. Pictures keep their class chip (MODEL, SIM, SCHEMATIC, ILLUSTRATIVE); values come from `wos.json`; an unknown shows OPEN.
10. Budgets stay as they are: start page 96 kB raw code, 160 kB pictures, engines on demand. The study adds no font, library or
    request.

## Open choices to settle before #159

- **O1 Amber action next to amber warn.** `--amber` #F2A93B and `--warn` #E9B85A are close hues. Recommendation: keep both, because
  the action is always a filled shape and warn is always an outlined chip with the ○ glyph; the alternative is to move warn
  towards yellow, which changes every status chip on the site.
- **O2 What happens to the First Ignition identity and the lunar scene.** The approved WEB-005 orange and plasma pink and the lunar
  backdrop do not fit "near-black space, amber actions, cyan science". Recommendation: retire the pink accent and the lunar scene
  from the shell (function colours, including the pink drive, stay), keep the ignition-white focus ring. This replaces part of an
  owner-approved identity, so it is flagged rather than assumed.
- **O3 Ship 3D beside First look.** The study makes First look the Explore canvas with Ship / Systems / Cutaway. Recommendation for
  #161: keep the full viewer at `viewer/` and reach it from Parts list → "All tools", not as a second canvas.
- **O4 Where "About IGNITION" goes.** No universe page exists and the program adds no canon. Recommendation: the link opens the
  existing "About this project" text in the Help sheet until the owner provides a destination.

Design freedom left to the pieces: chapter order and wording on Discover (#162), the question list and its grouping (#160), the
part list contents (#161). Not decided here: a left-handed mirror of the Explore tools (not proposed), final Discover crops (#156).

## Verification and limits

Rendered in Playwright Chromium at 390 × 844 and 844 × 390 CSS px; contrast ratios computed with the WCAG 2.1 formula. The
figures are a static study: the canvas is a model picture standing in for the live viewer, the ship is rotated in CSS for the portrait
frames, and no screen was tested on a physical phone. Values shown come from the built `wos.json` and the Dust page at 489608d.
