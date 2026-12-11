<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (DPA-6 decision packet; nothing promoted) |
| Question | DPA-6 (issue #51, program #45): do the five directional protection pieces and the Brow closure fit the ship's interfaces and budgets, which separate decisions do they depend on, and what can be integrated, under which owner action? |
| Model base | main ba6c184; DPA-1 1fff304ea7bbaf74, DPA-2 1d355552535d58b4, DPA-3 de25c79a27ecd07e, DPA-4 d9f05f0d9d3053e4 |
| Salvaged from | none |
| Open owner questions | I1-I5 in REPORT.md section 6, with the Brow closure decisions B1-B5 (lab/variants/brow-eye-closure) |
| Review | REPORT.md; the closure figures and review file of lab/variants/brow-eye-closure |

# Directional protection integration review (DPA-6)

Result: [REPORT.md](REPORT.md). Data: `results/dpa6.json`.

## Function, fixed constraints, freedom

- Function: reconcile #46-#50 and the Brow closure with the released ship; deliver the integration decision packet; stop for the owner.
- Fixed: every released value (0.016 c, 21.77 MN verified, 0.25 g sizing, 2,400 K, the unadopted 0.0157 c compromise, the 390 m
  envelope), the five program results as published, MAT2 and FORTRESS as candidates only, the registers and Drive.
- Freedom: none in numbers. `integrate.py` reads; the only new quantity is a ratio of two existing ones (the wide-braking speed loss
  expressed as dry tonnes at DPA-1's sensitivity), labelled THEORY.

## Decisions

- One study for the packet and one variant for the geometry, so the variant can be promoted (or not) on its own.
- Fiction Delta rows are drafted in the register's format in REPORT section 7 and not written: the register is a protected path and
  its change is option I5.

## Reproduce

```
python3 lab/variants/brow-eye-closure/closure.py           # first (see its NOTES for the Blender steps)
python3 lab/studies/dpa-integration/integrate.py           # ~1 s: results/dpa6.json
python3 lab/studies/dpa-integration/tests/test_integrate.py
```
