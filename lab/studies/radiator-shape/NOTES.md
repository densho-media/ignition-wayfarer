<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE; answer: keep the flat blades |
| Question | Would curved or almost straight radiators between the three outer beams cool and weigh better than the three flat blades? |
| Model base | main 5786e6d |
| Open owner questions | None. |
| Review | Results below; owner note 89 (2026-12-27) |

# Radiator shape (owner note 89)

A curved surface that joins neighbouring outer beams closes a tube around the main beam. `shapes.py` traces heat rays in 3D through
each shape at the blades' 1,800 K section (the Monte Carlo tool of `graded-thermal-blade`) and writes `results/shapes.json`.

| Shape | Heat to space per m² | Cooling, flat = 1 | Panel area, flat = 1 | Panel mass for the same cooling | Main beam stands in |
| --- | --- | --- | --- | --- | --- |
| Flat blades (today) | 0.922 | 1.00 | 1.00 | 1.00 | 1,168 K |
| Curved, closest 10 m | 0.960 | 1.14 | 2.20 | 1.36 | 1,800 K |
| Shallow, closest 13 m | 0.981 | 1.14 | 2.14 | 1.33 | 1,800 K |
| Almost straight, 16 m | 0.994 | 1.14 | 2.11 | 1.31 | 1,800 K |
| Straight, 18.5 m | 0.998 | 1.13 | 2.10 | 1.31 | 1,800 K |

- A flat blade glows on both faces. A closed shape glows usefully on its outer face only, so it needs about twice the panel area. The
  table already credits it with panels at 0.71 of the mass per area, because one face needs no coolant tubes.
- The closed shape turns the main beam's surroundings into an oven at panel temperature. Through 20 foils about 11.5 MW leak in, instead
  of 1.8 MW, and the casing, tanks' feed lines and crew route run through that space.
- 10 m is the deepest curve whose panels do not cross near the outer beams.

The owner's conditions were: cools at least as well (met), beams within their material limits (worse), ship mass not higher (missed by 31 to
36 % of the panel mass), looks better. The mass condition fails for every shape, also the almost straight one, so the flat blades stay with the
three outer beams along their edges (`lab/studies/outer-frame`).

Not calculated: coolant pumping, panel bending and dust hits on the larger area. They would not help the closed shapes.
Finding on the shared tool: `radmc.cylinder` has its first group on the side facing the axis. `graded-thermal-blade/ship.py` passes them the
other way round, so its casing absorbs instead of re-radiating; the published space share changes from 0.932 to 0.922.
