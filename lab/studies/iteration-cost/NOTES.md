<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | WF-2 (#86, program #84): what makes a formula edit, an isolated study, a component change and a web edit slow, from local feedback through CI, and which safe incremental change helps most? |
| Model base | main 4a4dc1f; CI runs 2026-12-08 to 2026-12-12 (Web explorer workflow) |
| Open owner questions | Whether the browser checks that walk in real time may move to frames on demand (REPORT section 5, C). No other decision needed. |

# iteration-cost: notes

**Function.** Measure only. No workflow, gate, tool or production edit, no new run started for timing, and no production asset rebuild
(issue #86 out of scope). The findings and recommendations are in [REPORT.md](REPORT.md).

**Fixed constraints.** The full pipeline stays the pre-commit gate; CI keeps every check (AGENTS.md); program #84 constraints (no paid
services, no relaxed checks).

**How the numbers were taken.**
- `ci.py` reads the GitHub Actions API (GET only): the newest 40 completed Web explorer runs that ended in success or failure (25 branch,
  13-14 main), every job and step, plus the newest 200 runs for cancellations. It also reads three Build and export job logs for the
  vehicle, characters, viewer export and Godot package split. Output: `results/ci.json`.
- `measure.py` times local feedback in the Claude cloud container (4 vCPU, Python 3, no Blender or Godot installed). Each scenario
  passes its edited path to `workflow.py checks` (no file is edited), runs the selected tests with `tools/testrun.py` as `checks --run`
  and the quick pipeline do, then its own feedback command. One cold sample (all `__pycache__` removed) and two warm. Output:
  `results/local.json`.
- Evidence classes: CI numbers are MEASURED on GitHub-hosted ubuntu-24.04 runners. Local numbers are MEASURED in the cloud container,
  comparable with each other and roughly with the 4-core runner, not a workstation figure. Anything not measured is labelled MISSING
  or ESTIMATE in the report.

**Unknowns (MISSING).** Local Blender build times (targeted component build, quick and full pipeline), the local browser check, the
time `tools/story.py` takes to publish a study page, and which tracked file makes every CI build report `-dirty`. All need Blender or
a built site, which this piece does not rebuild.

**Reproduce.**

    python3 lab/studies/iteration-cost/ci.py            # needs gh with read access; writes results/ci.json
    python3 lab/studies/iteration-cost/measure.py       # about 10 min; writes runs/iteration-cost/local.json
