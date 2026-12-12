<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Variant |
| Status | ACTIVE (issue #57 candidate; nothing promoted) |
| Question | Issue #57: can the two counter-rotating habitat rings stand more freely in their bay, and can the Fiji Crown's thrust reach the aft body through credible triangulated bracing, without moving rings, bearings, routes, radiators or the 390 m envelope, and is a modest aft shift of the Crown worth it? |
| Model base | main 3eeb8ab; geometry baseline `references/baseline_hardening_reconcile_22`; inputs hash `4b7f181340080b31` (`results/hcb.json`) |
| Salvaged from | none |
| Open owner questions | H1-H5 in REPORT.md section 9 (adopt the Crown bracing at the released station, the radiator-tab move, the aft shift and the stern Lance, whole-ship re-verification, release) |
| Review | REPORT.md, `figures/hcb_*.png`; review file `REVIEW_HCB.blend` in the project files `hcb_57/` (opens on its own: frame 1 before, 10 after at the released Crown station, 20 after with the Crown 2 m aft) |

# Habitat district separation and Crown thrust bracing (#57)

Result: [REPORT.md](REPORT.md). Data: `results/hcb.json` (habitat gaps, collar sector, Crown FE per design, rating, shift and load case),
`results/clearances.json` (every new part against the built ship). Figures: `figures/`.

## Function, fixed constraints, freedom

- Function (habitat): give the counter-rotating rings A and B visible free space in their bay, above all on the crowded outer upper
  side and on the two outer axial sides, by moving or rerouting what crowds them rather than deleting it.
- Function (Crown): carry the four Fiji engines' thrust from the cradles into the aft body along short, triangulated, mostly axial
  paths that spread the load over the thrust ring instead of bending it.
- Fixed: ring radii, positions, gap and spin; bearings, locks, crew and EVA routes, docking, services, shielding; the bypass collar's
  chords and nodes; the LOW radiator tab area, planes and radii (one-loop-lost margin is 0 W); every radiator boundary (nothing enters
  the zone forward of RADIATOR_AFT, x -166.49, where the HOT blades run at 1800 K); engine removal passages, comms sweeps, the L4
  carriage, the stern Lance and EYE interfaces; the 390 m envelope.
- Freedom: where the LOW tabs hang along the farm (same area, same planes), where the collar's ring-side legs land on the body, the
  Crown bracing topology and its member radii, and the Crown station within the envelope.

## Decisions

- HD (habitat): the six LOW tabs move 16.44 m forward, off the rotor bay and over the farm's aft end (x 76.60-89.65), hung from the
  collar:15/16 truss nodes; the twelve ring-side collar legs keep their heads and land 4.85 m further aft on the existing x 55.51 body
  nodes. Ring radii, chords, trunks, area: unchanged.
- CT (Crown): a 2 m deep thrust girder (production thrust ring plus a new aft ring, posts and diagonals), per engine an A-frame to
  one thrust-ring and one aft-ring node, and two flank struts to the aft ring. The production thrust struts and flank ties go; the
  hub struts, spokes, chords and cradles stay. All members aft of RADIATOR_AFT and clear of the HGA/OPT sweeps.
- Shift: screened at 0, 2, 4 and 6 m. The review frame shows 2 m, the largest shift inside the production 390 m envelope; it breaks
  the DPA-3 stern Lance margin (0.01 m) by 1.99 m. The recommendation is the released station.
- Sizing is screening: fully stressed Ti-6Al-4V walls (outer radii as drawn), FS 1.4 ultimate, buckling knockdown 0.65, DLF 1.25,
  every member at util <= 1 in five load cases. The hull side keeps the production PSA sections and is checked, not resized.

## Unknowns

- The Fiji inter-engine field load (13.94 MN radial per engine is the Vertex NOMINAL value, used as an envelope case; Fiji: OPEN).
- The LOW tab's view of the cryogenic He-3 tank O7 and the farm deck at its new station (0.23-0.70 m): heat leak OPEN.
- Whole-ship PSA stability (lambda, damaged bypass) with the rerouted legs and the girder: not run here.

## Reproduce

    /snap/bin/blender -b --factory-startup --python lab/variants/habitat-crown-bracing/survey.py           (object survey, runs/hcb/objects.json)
    python3 lab/variants/habitat-crown-bracing/variant.py                                                    (~7 min, results/hcb.json)
    python3 lab/variants/habitat-crown-bracing/tests/test_variant.py
    /snap/bin/blender -b --factory-startup --python lab/variants/habitat-crown-bracing/make_review.py -- --out runs/hcb/REVIEW_HCB.blend
    /snap/bin/blender -b runs/hcb/REVIEW_HCB.blend --python lab/variants/habitat-crown-bracing/render_review.py -- --out runs/hcb/stills
    python3 lab/variants/habitat-crown-bracing/figures.py runs/hcb/stills

The review file needs the built assets (`build.py` on main 3eeb8ab).
