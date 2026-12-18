<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #124, piece of program #114; the evidence behind the production change in `godot/scripts/controls/wf_quality.gd`) |
| Question | Issue #124: can the Godot experiences adapt graphics quality with stable thresholds and a bounded resolution, keep text legible and the player's own choice, and stay as fast to load and as light in memory as the #122 build? |
| Model base | main acc819e (#122); geometry baseline `baseline_ech_low_tabs_111` (quick pipeline diff 0); Godot 4.7.2 |
| Salvaged from | `lab/studies/runtime-decision` section 6 (the #120 rule), `lab/studies/geometry-lod` (#126: the 4 px LOD threshold), `lab/studies/device-diagnostics` (#118: drive.mjs, serve.py) |
| Open owner questions | the reference phone (#85 D1) for the HW rows; whether desktops should default to Auto once HW records exist |
| Review | REPORT.md; data `results/` |

# Adaptive graphics quality (#124)

| File | Does |
| --- | --- |
| `ladder_fixture.gd` | feeds seeded synthetic frame-time traces (seven device models, DPR 2 and 3, 30 min each) to the production rule and to the MOB-001 rule it replaced; writes `results/fixture.json` |
| `settings_check.gd` | cycles every Graphics setting through the WfInput autoload on a desktop and a DPR 3 phone, reads the root viewport, checks storage apart from the controls and that a pinned setting is never saved |
| `transitions.mjs` | emulated phone: the walk, then Outside and Inside repeated, holding each perspective; frame p50/p95 from `requestAnimationFrame`, Chromium PSS, the quality rung, a still per leg |
| `analyze.py` | before (main) and after (branch) records into `references/evidence/gfx_adaptive_quality_124.json` |

Runs: `godot-4 --headless --path godot --script $PWD/lab/studies/adaptive-quality/ladder_fixture.gd -- <out>`;
`godot-4 --headless --path <play project> --script $PWD/lab/studies/adaptive-quality/settings_check.gd [-- --graphics=low]`;
`node lab/studies/adaptive-quality/transitions.mjs --base <served site> --out <dir>`; routes with `device-diagnostics/drive.mjs`.

## Function, fixed constraints, freedom

- Function: choose the 3-D render scale and mesh LOD threshold per device and moment, with the player's setting on top.
- Fixed: geometry, IDs, materials, lights, MSAA, the 2-D interface and every input; no renderer or CI change; the #122 packs.
- Unknown: every real-device frame time and the thresholds a real phone needs (HW PENDING).
- Freedom: the rung list, the window rule, the device defaults, the bounds in CSS pixels.

## Decisions

- One mechanism replaces the MOB-001 touch scale (WEB_GRAPHICS section 8: generalize, never add a second one).
- The #120 rule as written (10 s windows, p95 over 50 ms twice down, under 28 ms twice up) plus a doubling bar on a rung that failed
  right after a step up; frame time from the engine's own frame clock.
- The cheapest visible step first: the 4 px LOD threshold (#126: within 1.5 of 255 of full detail) before any loss of pixels.
- Auto by default on touch-first devices only. A desktop keeps High unless the player picks Auto: SW cannot show a desktop benefit,
  and the browser checks' desktop stills must not drift with a software frame rate.
- Storage apart from the controls (`user://wayfarer_graphics.cfg`, localStorage `wayfarer-graphics`); `-- --graphics=<setting>` pins it
  for a measured run so a benchmark never changes quality underneath itself.
