# WF-2: what makes development and CI slow

Issue #86, program #84. Pinned revision: main `4a4dc1f`. CI sample: Web explorer workflow, 40 completed runs from 2026-12-08 16:33Z
to 2026-12-12 15:07Z (25 branch, 13-14 main), 200 runs for cancellations (since 2026-12-02). Raw numbers: `results/ci.json`,
`results/local.json`; method in NOTES.md. Times are medians unless marked; p90 in brackets.

## 1. Answer in short

- **Queue time is not the problem** (2 s median, 7 s worst per job). Nothing waits for a runner.
- **CI wall time is browser time.** A branch push takes 28.6 min [32.5] to a recorded site; a main push is live after 29.2 min and
  finishes its live checks after 45.6 min. The four browser parts run in parallel, but the two slowest (main-play 14.6 min [20.1],
  main-viewer 15.0 min [18.4]) sit on the critical path after a 9.6 min build. In software WebGL the walking checks wait in real
  time: walking 1.5 m took 83.5 s and the controls menu check over 3 min in one main-play log.
- **Local formula feedback is test fan-out.** A leaf formula (`heat_rejection.py`) selects 60 of 64 test modules (its only importer,
  `power_loads.py`, is reached by most of the model), so feedback takes 50 s warm, of which selection is 0.2 s. Its own test module alone answers in 3.7 s.
- **Studies are already fast** (dust-impacts: tests and model 0.9 s warm).
- **Web edits widen to everything**: `web/wos.js` is not placed by the dependency map, so a shell edit runs all 64 test modules (55 s)
  besides the 12-14 s WOS preview.
- **Cancellations cost runner time, not wall time**: 47 of the newest 200 runs were cancelled by a newer push to the same ref
  (15 on main), 1,317 runner-minutes since 2026-12-02 (703 on main).
- **Every CI build calls itself dirty** (`release: 20261212-2e4e90d-dirty` on main), so the published release identity cannot show
  whether the site matches its commit. This is the stale-output gap (section 6).

## 2. Where CI time goes

| Stage | Job or step | Branch | Main |
| --- | --- | --- | --- |
| Queue | any job, created to started | 2 s (max 7) | 2 s (max 7) |
| Unit tests (off the critical path) | `python3 -m unittest discover` | 4.6 min [5.9] | 4.2 min [5.5] |
| Build | Build and export job | 9.6 min [11.7] | 9.2 min [10.2] |
|  | setup (checkout, cached Blender, Godot, three.js, MPFB) | ~0.6 min | ~0.6 min |
|  | vehicle quick pipeline (spec 5-6 s, build 122-163 s, fingerprint 8-10 s) parallel with characters (176-232 s) | 3.2 min | |
|  | export: viewer GLB 111-146 s, parallel with the Godot package 301-378 s | 5.1 min | |
|  | of which in the package: docked export 102-136 s, import 10-13 s, native walk check 79-103 s, native EVA check 96-132 s, Web and Linux export 6-7 s | | |
| Browser | main-play / main-viewer / walk / equivalence (parallel) | 14.6 / 15.0 / 11.4 / 5.4 min | 14.7 / 13.4 / 10.7 / 5.5 min |
| Record | merge the parts, package | 0.4 min | 0.5 min |
| Deployment | deploy to Pages, verify the live release | - | 0.4 + 0.3 min |
| Live browser | main-play / main-viewer / walk against the live URL | - | 14.6 / 14.0 / 13.1 min |
| **Push to site recorded** | | **28.6 min [32.5]** | 28.3 min |
| **Push to live** | | - | **29.2 min [32.6]** |
| **Whole run** | | 28.6 min | 45.6 min [50.1] |
| Runner minutes per run | sum of job durations | 65 | 108 |

Critical path: checkout and caches, then characters (longer than the vehicle), then the Godot package chain (docked export, import,
native walk check, native EVA check, Web export), then the slowest browser part, then record (and on main, deploy, verify and the
slowest live part). The viewer export, the vehicle pipeline, the unit tests and the equivalence part all finish inside that path.
The repository is public on standard GitHub-hosted runners, so runner minutes are not billed (GitHub policy, not measured here); they
still count toward concurrency.

## 3. Local feedback (cloud container, 4 vCPU)

| Edit | Selected tests | Cold | Warm | What dominates |
| --- | --- | --- | --- | --- |
| Formula (`src/wayfarer/heat_rejection.py`) | 60 / 64 | 51.9 s | 50.0-50.1 s | test fan-out; floor ~39 s = the longest module (`test_eva_system` 30 s) + spec validation (~9 s) |
| Shared formula (`spec.py`) | 64 / 64 (widened) | 55.1 s | 54.5-56.5 s | the whole suite |
| Study (`lab/studies/dust-impacts`) | 0 (lab is outside `tests/`) | 1.1 s | 0.9 s | its own 6 tests (0.2 s) and model (0.6 s) |
| Component (`components/drive.py`) | 0; build target 10 collections; inspect drive, hull, route | 0.2 s selection | 0.1 s | the Blender build: MISSING locally; CI whole-ship quick build 122-163 s |
| Web (`web/wos.js`) | 64 / 64 (unplaced, widened) | 71.6 s | 66.7-68.8 s | all tests 55 s + WOS preview 12-14 s; browser check MISSING locally |
| Full suite | `unittest discover` (what CI runs) | 205.8 s | | serial |
| Full suite | `tools/testrun.py` (what `checks --run` runs) | 72.8 s | | 4 workers, spec validated once |

Cold and warm differ by under 5 %: bytecode is not the cost; test work and spec validation are.

## 4. Invalidation dependencies

- `tools/checks.py` follows the import graph, cuts at the spec loader and widens on shared modules and unplaced files. The cut works
  for `spec.py` consumers, but `heat_rejection.py` is imported by `power_loads.py`, and every selected test but its own reaches it
  through `power_loads.py`, so a leaf-looking formula selects 60 modules. The selection is correct, not loose; it is the dependency shape.
- `web/wos.js` (and other files under `web/`) are not placed, so a shell edit selects every test even though no Python test reads it.
  The browser check is what actually covers it.
- In CI every push to `claude/**`, `local/**` or `main` that touches anything outside `docs/`, `work/`, TODO, README, AGENTS or CLAUDE
  rebuilds everything: the vehicle, the characters, the Godot package and all browser parts. No stage is reused between runs except
  the downloaded tools. The Godot package already carries an `input_key` over its inputs (`tools/web_play.py`), but nothing reuses a
  package whose key is unchanged.
- `concurrency: cancel-in-progress` per ref cancels a running main deploy when a newer commit lands; the site then deploys only the
  newest commit, which is correct but discards the earlier run's minutes.

## 5. Improvements, ranked

| | Change | Gain | Risk | Path |
| --- | --- | --- | --- | --- |
| **A (best safe)** | Two-tier local feedback: `checks --run` first runs the changed modules' own test files (`test_<module>`), prints that verdict, then the full selection as today | formula first signal 50 s → ~4 s (measured: `test_heat_rejection` alone 3.7 s); the full selection still runs | none to the gate: the same tests run, only the order changes | `tools/checks.py`, no CI or gate edit |
| B | CI Unit tests job uses `tools/testrun.py` instead of serial `unittest discover` | 206 s → 73 s locally (same tests, same pass/fail); ~3 runner-min per run; not on the critical path | low | `.github/` is protected: needs an authorized pull request |
| C | Run the walking browser checks (main-play, walk) on frames on demand, as the equivalence part already does (46 → 4-5 min) | ESTIMATE ~8-10 min off each of those parts; the wall time falls only ~0-4 min while main-viewer (three.js, 13-15 min) stays real-time | changes what the check proves about real-time behaviour; owner decision | `tools/web_check.py`; owner question in NOTES |
| D | Run the native walk and EVA checks concurrently in two copies of the package workspace | ESTIMATE 1.3-1.7 min off the build (the shorter of the two, 79-103 s) | the two Godot runs share `user://` state; separate copies needed | `tools/web_play.py` |
| E | Reuse the Godot package between runs when its `input_key` is unchanged | ESTIMATE up to 5-6 min on pushes that change no package input; needs the stale-output test first | stale package if the key misses an input | cache step in `.github/` (protected) plus `tools/web_play.py` |
| F | Place `web/**` in the dependency map (no Python tests; browser check only) | web edit 68 s → ~13 s locally | a Python test that reads a web file would be missed: check before placing | `tools/checks.py` |

A is the best safe incremental improvement: it touches no gate, removes the largest local wait for the commonest edit, and is easy to
revert. C saves the most runner time but needs the owner because it changes what a check proves, and it shortens the wall time only together
with a faster main-viewer part (or a split of it into two parallel parts, a workflow edit).

## 6. Stale-output test

Two gaps, one test each:

1. **Clean-tree identity.** After the build and export, `git status --porcelain --untracked-files=no` must list nothing, or only files
   on a declared generated list; otherwise the step fails and names the files. Today every CI release is `-dirty`, so `git_revision`
   in `release.json` (which the live verify job compares) cannot prove the site matches the commit. Which tracked file the build
   rewrites is MISSING here (it needs a build); candidates are the `references/p1_*.json` reports that screens write.
2. **Input key completeness** (a precondition for E). For each declared input of the Godot package (staged project, shell, `web_play.py`,
   pinned Godot), changing one byte must change `input_key`, and a reused package must carry the same key as a fresh one. A unit test
   with a small fixture project, no Godot needed.

## 7. Targets

| Target (aspirational) | Measured now | Verdict | What would close it |
| --- | --- | --- | --- |
| Formula edit 5 s | 50 s warm (60 modules); own test 3.7 s | MISS (10x) | A gives a 4 s first signal |
| Study 15 s | 0.9-1.1 s (dust-impacts tests + model) | MET | publishing the study page through `tools/story.py`: MISSING |
| Component 30 s | selection 0.2 s; targeted Blender build MISSING; CI whole-ship quick build 122-163 s | UNKNOWN locally, MISS in CI | measure `pipeline --quick --target auto` on a workstation with Blender |
| Integration 2 min | CI Build and export 9.2-9.6 min [11.7]; push to built 9.3-9.6 min | MISS (~4.7x) | D, E; the characters (3-4 min) and the Godot package (5-6 min) dominate |
| Full verification 10 min | branch 28.6 min [32.5]; main to live 29.2 min, all live checks 45.6 min | MISS (~2.9x) | C with a faster or split main-viewer part, then D and E; ESTIMATE ~15-20 min with all of them, so 10 min needs fewer real-time browser waits, not only parallelism |

## 8. Missing measurements

- Local Blender: targeted component build, quick and full pipeline (no Blender in this container; no production rebuild for timing).
- Local browser check on a built site.
- `tools/story.py` time to publish a study page.
- The file(s) that make CI builds `-dirty`.
- Real-hardware timings: none; all CI numbers are GitHub-hosted runners with software WebGL.
