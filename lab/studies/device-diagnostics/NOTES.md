<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #118, piece of program #114; extended by #145, piece of program #144, whose on-site benchmark is Status › Benchmark) |
| Question | Issue #118: how can the owner measure the unchanged Pages experience on a real phone or computer, repeatably and without telemetry: cold and warm time to control, bytes, frame-time percentiles, memory where the browser exposes it and sustained drift across Explore Interior, Explore Exterior (EVA) and the helm? Issue #145 adds First Look, Auto against pinned Graphics settings, ten-minute runs and the deployed revision in every record. |
| Model base | #145: main 9ae6ccd (local build, geometry diff 0); #118: main 9fc1ba8 (EC-H, #111); geometry baseline `baseline_ech_low_tabs_111` (quick pipeline diff 0); Godot 4.7.2 |
| Salvaged from | `lab/studies/mobile-runtime` (#85: bench protocol, process PSS, touch path) and `lab/studies/connected-experience` (#94) |
| Open owner questions | D1 of #85 (the reference entry phone) still decides which device the HW rows come from |
| Review | REPORT.md, PROCEDURE.md; data `results/` |

# Device diagnostics: an opt-in benchmark harness for phones and desktops (#118)

Result: [REPORT.md](REPORT.md). Procedure for a real device: [PROCEDURE.md](PROCEDURE.md).

| File | Does |
| --- | --- |
| `web/status/benchmark/probe.js` | (owned by the site since #145) the in-page recorder: frame intervals by `requestAnimationFrame`, milestones from the page states the game already publishes (`wayfarerPlay`, `wayfarerSession`, `wayfarerTouch`, `wayfarerControls`), resource timing bytes, the WebAssembly heap (by wrapping `WebAssembly.instantiate*`) and JS heap, device and build facts; `wfDiag.snapshot()` returns one JSON record |
| `harness.js`, `build_bookmarklet.py` | the bookmarklet: on any page of the site it opens the chosen experience full screen in a same-origin frame, installs the probe there, guides the visitor through warm-up and the measured window, and offers Save, Copy or Share of the record; `build_bookmarklet.py` writes `harness.bundle.js` and `bookmarklet.txt` (`--check` reports them stale) |
| `drive.mjs` | the same record with scripted input (`--experience firstlook|interior|exterior|helm`, `--graphics auto|high|medium|low` pins a setting for the visit): launches local Chromium (phone or desktop profile, SwiftShader here) or attaches to a real Chrome over remote debugging (`--cdp`, Android by `adb forward`), runs cold then warm, adds process PSS when local; `--via harness` drives the bookmarklet path instead |
| `benchmark_check.mjs` | drives the on-site benchmark (#145, `status/benchmark/`) in local Chromium: a full run, Cancel, a release without the play package and the ten-minute walk; checks the export, the restored storage and the layout |
| `serve.py` | serves a locally built site the way Pages does (prefix, `max-age=600`, gzip) so cold and warm runs and transferred bytes behave alike |
| `summarize.py` | one table (and JSON) over any folders of records, grouped by evidence class |

Lab code: the build, CI and the site never read it. Since #145 the recorder lives in the site (Status › Benchmark), which is the
owner's capture path; this folder keeps the bookmarklet, the driver and the checks.

## Function, fixed constraints, freedom

- Function: the evidence collector program #114's later pieces (#120 selection, #122 optimisation, #124 quality) compare against.
- Fixed: the public experience stays unchanged (no page, script or package edit); no telemetry, no server, no paid service; the
  owner's device produces the HW numbers, this container only SW and EMU (docs/WEB_GRAPHICS.md 9.1).
- Unknown: every real-device number (no phone here); whether iPhone Safari accepts the 33 kB bookmarklet; whether Playwright's
  attach works against every Android Chrome version.
- Freedom: the probe's signals and the harness protocol.

## Decisions

- Measure through the page states the game already publishes for its browser checks instead of adding any hook to the game. Time to
  control is the first moment the session reports the chosen perspective with no dialog open; on touch devices the dialog state comes
  from `--touch-probe`, an argument the public play page already accepts. Its cost was measured (REPORT section 3).
- The bookmarklet runs the experience in a same-origin iframe so the measuring page stays in the foreground on a phone (a popup's
  opener is throttled in the background); the driver runs it as the top page. Records name which (`settings.frame`).
- Cold and warm are decided from the transfer sizes of the engine and pack, not from what the operator says.
- First Look (#145) is measured through the state its page already publishes (`wayfarerExplore`: ready, draw calls, redraws); control
  is the first drawn ship. The view redraws only while the camera moves, so its record adds `runtime.first_look.draws_measured` and
  its frame percentiles mix idle and drawn frames.
- A Graphics setting is pinned through the `--graphics=` argument the play page already accepts (#124); it is never saved, so a
  measured visit does not change the owner's own choice. Records store the setting that applied (`settings.graphics`) and the engine's
  rung (`runtime.quality`).
- The evidence class is forced to SW when the WebGL renderer is a software one and to EMU for emulated profiles; HW is never assumed
  from a label.
