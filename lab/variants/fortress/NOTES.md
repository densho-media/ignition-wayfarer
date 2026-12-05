<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Variant |
| Status | ACTIVE |
| Question | What does the Fortress-F braced core (10 G minute in strength, 1.5 G for days) look like placed inside WSI-1.1? |
| Model base | main c1a7672 (WSI-1.1) |
| Open owner questions | None (Project FORTRESS mandate); WSI-1.1 stays the released ship. |
| Review | project files fortress/REVIEW_FORTRESS.blend (opens on the overview camera) and fortress/renders/ (Workbench, SW) |

# Fortress-F variant (FX-S5)

**Function.** Carry the thrust of a 10 G minute in strength and 1.5 G for days from the drive to the propellant farm, which is about 80 %
of the ship's mass and sits 245 m forward of the drive, without touching the released ship. Its sizes come from
`lab/studies/fortress-wsi` (architecture C: braced unidirectional CFRP core) and `lab/studies/fortress-topology` (T1 rails as battens,
T2 jerk-limited onset): 705 t added, down from 831 t.

**Fixed constraints.** WSI-1.1 layout, rails (six at r 5 m), farm vessels, radiator blades, rings, body casing (r 6.5 m). The drive
follows a jerk-limited thrust profile (FDA R8, fastest onset 1.4 s), so the onset load factor is 1.02, not 1.12.

**Drawn here (`fortress_geometry.py`, results/parts.json).** Six struts of radius 0.6 m (73 mm wall), 20 bays of 12.44 m from the farm
deck aft, 120 nodes, a batten ring and six rail ties at every station (the rails act as battens, T1), one tension stay per bay face,
three bulkheads in each of the 13 farm vessels (four compartments, slosh at least 1.45 times the core mode), six burn stays per locked ring.

**Datum.** The WSI study files (`data/architecture/wsi_1_0.json`) and the saved production ship use different X datums: the built tanks
start 33.25 m further aft. `make_review.py` measures the shift from the built tanks and the ring planes from the built ring hoops, so
the core runs from the farm deck (X 76.0 built) aft to X -172.7, through the drive's thrust ring.

**PROTOTYPE choices** (`PROTO` in fortress_geometry.py): strut circle radius 3.5 m between the rails and a 2.5 m central utility lane,
strut planes between the rail planes, the drawn radii of battens, ties, stays and nodes, the bulkhead thickness, the ring stay stations.

**Unknowns.** The farm deck that takes about 1 GN at 10 G, joint stiffness (a new FE run of this variant), the couch bay, the routing of
the utility lane between struts.

**Design freedom.** Node fitting form, batten section, stay pattern (X or single diagonal), bulkhead dome shape.

## Run

    python3 lab/variants/fortress/fortress_geometry.py
    /snap/bin/blender -b --factory-startup --python lab/variants/fortress/make_review.py              # REVIEW_FORTRESS.blend
    /snap/bin/blender -b --factory-startup --python lab/variants/fortress/make_review.py -- --render runs/fortress_review

The .blend is not in Git; it is copied to the project files.
