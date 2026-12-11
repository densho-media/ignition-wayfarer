<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Variant |
| Status | ACTIVE (DPA-6 candidate; nothing promoted) |
| Question | DPA-6 (issue #51, program #45): if the DPA-3 deployable EYE turrets replace the telescopes in the four Brow wells instead of duplicating them, what comes out of the Brow, what closes it again, what does it weigh, does everything still fit, and what does the ship lose in observation? |
| Model base | main ba6c184; geometry baseline `references/baseline_hardening_reconcile_22`; DPA-3 `results/dpa3.json` de25c79a27ecd07e |
| Salvaged from | none |
| Open owner questions | B1-B5 in REPORT.md section 8 (accept the closure, move the EYE canon, observation rule, turret service, release) |
| Review | REPORT.md, `figures/closure_*.png`; review file `REVIEW_BROW_CLOSURE.blend` in the project files `dpa6/` (opens on its own: frame 1 before, 10 and 20 after) |

# Brow EYE closure: the turrets replace the Brow telescopes (DPA-6)

Result: [REPORT.md](REPORT.md). Data: `results/closure.json` (ledger), `results/closure_geometry.json` (part diff),
`results/closure_checks.json` (built-ship checks). Figures: `figures/`.

## Function, fixed constraints, freedom

- Function: the author's 2026-12-11 refinement on #51: the direction-switching EYE turrets of DPA-3 replace the obsolete telescopes in
  the Brow; the wells and their hardware go, the protective surface and its backing close again, unrelated apertures stay.
- Fixed: the released ship and everything outside the Brow; the Crown ports, covers and carriages; the central Dust Lance; the DPA-3
  turret geometry and states; the forward generator itself (it is run, not edited); OD-014/018/020 stay OPEN.
- Freedom: none in geometry. The closure is the production generator's own answer to "no EYE wells"; the only CANDIDATE choices are
  the areal-density bands of the mass ledger, taken from DPA-3.

## Decisions

- The candidate is generated, not drawn: `gen_closure.py` runs `components/forward.py` on the released spec twice, once as released and
  once with `forward_shield.wells` returning no well and `forward_shield.alternate` returning no outer-Eye truss. The diff of the two is
  the part list (288 parts out, 52 in, 11 replaced). This keeps the closure consistent with every rule the generator already applies
  (plate tiling, posts at truss nodes, gussets at nodes) and makes a later production promotion a data change, not new geometry.
- Replaced production parts are hidden in the review file, never deleted. The EYE facets and apertures (GEN_WF_EYE) are hidden too: the
  optics move to the turret heads and are counted once.
- Masses with an OPEN linear or areal density are reported as lengths and areas with a sensitivity, never as invented tonnes.
- Renders are Workbench (form and fit), as in DPA-2 and DPA-3.
- Pitfall: the vehicle links the forward shield as a collection instance, so parts must be excluded from a BVH by name, not only when
  `is_instance` is false.

## Reproduce

```
/snap/bin/blender -b --factory-startup --python src/wayfarer/build/build.py                                        # the released ship (~2 min)
/snap/bin/blender -b --factory-startup --python lab/variants/brow-eye-closure/gen_closure.py -- --out runs/brow-closure      # ~20 s
/snap/bin/blender -b --factory-startup --python lab/variants/brow-eye-closure/analyze_closure.py                    # ~1 min
python3 lab/variants/brow-eye-closure/closure.py                                                                    # ~2 s
python3 lab/variants/brow-eye-closure/tests/test_closure.py                                                         # ~10 s
/snap/bin/blender -b --factory-startup --python lab/variants/brow-eye-closure/make_review.py                       # ~2 min
/snap/bin/blender -b runs/brow-closure/REVIEW_BROW_CLOSURE.blend --python lab/variants/brow-eye-closure/render_review.py -- --out runs/brow-closure/stills   # ~5 min
python3 lab/variants/brow-eye-closure/figures.py runs/brow-closure/stills
```
