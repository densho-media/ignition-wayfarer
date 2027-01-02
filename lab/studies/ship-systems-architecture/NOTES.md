<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | SUPERSEDED by WSI-1.1 (released d4fbf6e, record lab/studies/wsi-architecture); kept as Track R provenance of the ship-systems numbers |
| Question | ISSA Phases I-VI and the 3D integration: which ship systems are missing, how much power, heat and space they need, and where they fit (WF-F1-C1.1, 9,078 t, 315 m) |
| Model base | ISSA closeout 8b30b71 (WF-F1-C1.1, SSI-1.1 shared with PSA) |
| Salvaged from | claude/cloud/ship-systems-architecture @ 8b30b71 (archived by issue #34; the branch is no longer needed) |
| Open owner questions | none; WSI-1.1 superseded the ISSA numbers and its open items are TODO A entries |
| Review | archive/NOTES.md (working notes); the review files REVIEW_ISSA_PHASE2-6 and REVIEW_I3D_* stay in the project files `review/` |

**Which ship.** This study uses an earlier ship: WF-F1-C1.1, a 315 m ship of 9,078 t that WSI-1.1 replaced. Its results stay as they are. Today's ship is 355.99 m long and departs at 16,356 t (`docs/MODEL.md`, "First Ignition operating point").

# ISSA: integrated ship systems architecture (archive)

ISSA was the ship-systems initiative of the ISSA / PSA / WSI convergence (2026-11-27 to 2026-12-02). WSI-1.1 integrated and superseded
its configuration; `data/architecture/` and `data/systems.toml` cite its scripts, which resolve here as
`archive/<path>` for `work/ship-systems-architecture/<path>`.

`archive/` is the branch workspace at 8b30b71: the phase scripts (`phase2/` to `phase6/`, `integration3d/`), the inventory
`systems.toml`, the radiation transport bench (`radiation/`), the result JSONs and SVG figures. `archive/ARCHIVE_MANIFEST.json` lists every
file with its source commit, path and sha256; the 50 renders (JPEG), the generated `results/issa.html` and logs are listed but not copied.
A few representative renders are in the baseline review package (`references/evidence/baseline-2/`).

The scripts ran inside a checkout of that commit (`work/ship-systems-architecture/` beside the production `src/`); this archive keeps
them as evidence and does not make them runnable against today's main. Their results feed nothing that runs now.
