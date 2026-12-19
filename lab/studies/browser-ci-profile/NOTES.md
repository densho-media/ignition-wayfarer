<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | B4a (#125, program #113): where do the main-viewer, main-play and walk browser checks spend their time, which waits are redundant, and does a faster schedule keep regression detection? |
| Model base | main 0e4d3e6; CI runs 2026-12-12 16:00Z to 2026-12-15 (Web explorer workflow, 36 runs, 172 browser jobs) |
| Open owner questions | None here. #123 applied the schedule (REPORT section 10); #147 moved the real-time parts to Mesa lavapipe and split equivalence (section 11); frames on demand for the real-time parts stays an owner decision. |

# browser-ci-profile: notes

**Function.** Profile and experiment only. No edit to `.github/`, `tools/web_check.py`, any test gate or the live deployment
(issue #125 out of scope). Findings, projections and the hand-off to #123 are in [REPORT.md](REPORT.md).

**Fixed constraints.** Program #113: free tools and included capacity only, every check and protected gate kept, targets never a
reason to weaken verification. Builds on #86 (`lab/studies/iteration-cost`) and #94 (`lab/studies/connected-experience`).

**Evidence classes.**
- CI: measured on GitHub `ubuntu-24.04` runners, Google Chrome 158 with SwiftShader software WebGL (EMU+SW, relative only as device
  performance, but the true cost of the CI schedule).
- LOCAL: this cloud container (4 vCPU Xeon 2.3 GHz, Chrome for Testing 158), SwiftShader. Relative only.
- PROJECTION: a local ratio applied to CI medians. Not a measurement.
- HW: none. No physical device was available.

**Scripts** (standard library plus `gh`; nothing in `src/`, `tools/`, CI or the site reads them):
- `ci_profile.py` reads the Actions API and the browser job logs (GET only) and times every check from the log timestamps.
- `experiment.py` imports `tools/web_check.py` unchanged, patches it in memory only, records where each check spends its time
  (waits, frames, screenshots, input, fixed sleeps) and runs one part under a variant.
- `summarize.py` collects the local `profile.json` files and computes the projection.

**Decisions.** Variants change only what the browser renders (device pixel ratio), never a check, a timeout, a step or a gate.
Regression probes edit a hard-linked copy of a built site in `/tmp`, never the repository or the published site.
