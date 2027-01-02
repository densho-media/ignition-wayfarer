<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | SUPERSEDED by fiji-drive-architecture (the Distributed Fiji Crown, production since d5869fd, 2026-12-08); the Vertex drive it tested is PARKED (vertex-closure, vertex-compact-engine) |
| Question | Which declared breakthroughs, and how few, make the Vertex drive close? |
| Model base | main 279a612; T00 calculators and results at 030fc14 (claude/project-thread-9rsgog, Feasibility Gate 2), T05 results at f497778 (claude/project-thread-ctwplp, Gate 2), as versioned read-only imports |
| Branch | claude/project-thread-oul6bx, 2026-11-10 |
| Open owner questions | none here (history; nothing was selected). compute.py needs a checkout of the T00 commit 030fc14, whose branch (claude/project-thread-9rsgog) was deleted before issue #34; the imported files and MANIFEST.json stay here. |
| Review | GitHub Pages /engineering/breakthrough-lab/ after a squash; preview screenshots in the project files review/engineering2_2026-11-10/ |

**Which ship.** This study uses an earlier ship: the ship before WSI-1.1, 289.5 m long and 4,426 t at departure (1,629 t at the end of the mission). Its results stay as they are. Today's ship is 355.99 m long and departs at 16,356 t (`docs/MODEL.md`, "First Ignition operating point").

# breakthrough-lab: notes

Owner brief 2026-11-10 ("WAYFARER: Engineering 2.0 & Breakthrough Lab"): science-grounded speculative engineering. Calculate the ship
with hard science, find what stops it, declare the smallest precisely defined breakthroughs that would remove those limits, and
recalculate their consequences with the same method. Research only: no canon, `data/`, generator, Drive, lore or production geometry
change; T00 and T05 branches are read, never written.

## Function

The engineering record behind the website's Engineering 2.0 section (tools/story.py, tools/story_lab.py):

- `registry/weakest_links.toml`: the Weakest Links register (WL-001..WL-009). Its numbers are JSON pointers into the imported results,
  so the register restates no result. Ranking by four yes/no questions (lab.py `tier`, `ranked`), no weighted score.
- `registry/breakthroughs.toml`: the breakthrough registry (BT-001..BT-008; BT-008 is the Vertex 1.5 research requirement SR-1, a gap with no lever). Level A/B/C is the PMDS and Atlas scale; evidence,
  development status and canon status are separate fields. Each computed breakthrough is a bounded parameter table (`levels`) over
  calculator inputs it declares (`modifies`), with a validity `limit`.
- `registry/scenarios.toml`: Layer A, the scientific reference (Vertex V3/V4 layout with every research target at its present-evidence
  value), the grid and the named scenarios.
- `imports/`: `import_research.py` copies named result files from one pinned commit of each research branch (git show), with a
  manifest of hashes. A later push to either branch changes nothing here.
- `compute.py`: solves every combination of the grid levers with the T00 calculators at the pinned commit (FDP-1 through the Atlas
  adapter; the gate's coupled solver for closure coils and the A1 axis fix). Writes `results/scenarios.json` with provenance.
- `site.py --json`: validates everything (any error stops the site build) and gives the website its record.

## Fixed constraints

- No number is invented: every value on the pages is a calculator output or an imported result. JavaScript only looks up cases.
- A level beyond a breakthrough's limit is OUT_OF_RANGE; a value between table points is NOT_COMPUTED; a finite-launcher case whose
  unconstrained twin does not close is NOT_COMPUTED (inferred, labelled), never filled.
- The scientific reference uses FDP-1's optimistic engineering tier where no lever is declared. That is a stated leniency.
- Switching a breakthrough on in the website never changes its canon status.

## Unknowns

- D-3He ignition and the reachable compression coupling (1D implosion, gate section 7).
- Lateral plasma flow toward the moved field zero (MHD, D-21, not authorised).
- The spine stiffness criterion; with T05's 0.2 Hz cantilever basis the coupled ship diverges.
- Target survival at launch, fill at the pulse rate, the target wall as exhaust mass (outside FDP-1).

## Design freedom

Which levels to tabulate, which breakthroughs to declare (consolidated BT-006 driver hardware from the T06 package; BT-007 structure has
no lever yet), and how the website presents them.

## Findings

See REPORT.md. In short: the scientific reference does not close (loop gain 3.1 even with targets that always arrive); 9 of the 111
computed cases close, and every one needs compression coupling of at least 0.5, the ideal-model nozzle (0.791) and a launcher far
beyond any surviving target. The coupled check (coil hardware and the A1 axis fix, booked as Gate 2 corrects it) more than doubles each
closing ship, and with a launcher-limited pulse rate (V4 at 12 km/s) it diverges. Gate 2 adds that A1 is geometrically blocked and
the best analytical target gain is 440 against 703, so no closing case is a defensible ship.

## Decisions

- 2026-11-10: research imports pinned at T00 43fac75 and T05 c45ab4a (both feasibility-gate finals). Re-import on purpose only.
- 2026-11-10: re-pinned to Gate 2 (T00 030fc14, T05 f497778). The calculators and the gate 1 files are byte-identical; Gate 2 results
  enter the register (A1 geometrically blocked, best gain 440 against 703, spine 0.04-0.10 Hz, nozzle band 0.67-0.82) and the coupled
  check books the A1 loss as Gate 2 corrects it (eta_T x momentum factor squared, 0.967); BT-003's limit is Gate 2's 0.82.
- 2026-11-10: grid of five levers solved as a full product at the unconstrained launcher; launcher levels only on closing cases; named
  scenarios always solved; coupled check on every closing case, a finite launcher entering as its uncoupled rate cap held fixed.
- 2026-11-10: tests stay in the lab (not CI, as the other lab entries); the site build validates the registries and fails on error.
- 2026-11-15 (owner brief "Post-Vertex 1.5 Architecture Decision"): SR-1, the Vertex 1.5 photon-production / thermal closure gap, is
  registered as BT-008: Level C, CALCULATED, PROPOSED, NON_CANON, with no lever (`modifies = []`) and no capability assigned to any
  technology (Fiji included). Threshold: photons at most 0.59 % of the yield with cold parts shielded (0.046 % as drawn); modelled
  12.5-84.8 %; gap 21-144x. SR-2, SR-3 and SR-4 stay engineering alternatives inside BT-008's text, not separate breakthroughs. The
  attenuation evidence stays bracketed (Compton-only to full absorption); Geant4/OpenMC transport is deferred by the owner. The scenario
  grid was recomputed only because the registry hash changed: every result is identical (timings aside).
