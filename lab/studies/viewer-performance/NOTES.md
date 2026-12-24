<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #193, piece of program #182) |
| Question | Where does Ship 3D (`web/viewer/`) spend its time when it is turned, zoomed, restyled or left alone, and what removes that work without changing the picture, the picks or the labels? |
| Model base | main 7e61177 (site built with `web --no-play`) |
| Open owner questions | none; real-device frame times wait for #145 |
| Review | the live viewer; numbers in `references/evidence/gfx_viewer_193.json` |

# Viewer performance: fewer draw submissions, less idle work (#193)

## Finding

The viewer drew each of its 6,513 meshes on its own, 6,419 draws in the whole-ship view and 12,922 in the engine style, and
walked all of them in every frame. The 425 materials hold only 201 different looks, and only the drive's effects ever move.

| Before → after (SW, 640×400, medians of 3) | Draw submissions | Submit, ms | Frame, ms |
| --- | --- | --- | --- |
| Whole ship, turning | 6,419 → 229 | 29.9 → 6.4 | 437.7 → 439.6 |
| Close to the rings, turning | 2,824 → 127 | 23.4 → 4.2 | 1,226.1 → 1,118.9 |
| Zoom, 700 m to 12 m | 3,828 → 165 | 23.2 → 4.5 | 883.1 → 915.3 |
| Subsystem style | 6,461 → 2 | 34.1 → 3.1 | 334.4 → 366.3 |
| Engine style | 12,922 → 2 | 67.9 → 2.8 | 729.4 → 742.5 |
| Hybrid style | 6,462 → 3 | 40.8 → 3 | 348.9 → 274.8 |

The submit time is the processor's share of a frame, which the change targets. The frame time here is software pixel work, so solid
views stay about the same; what a real graphics chip gains is unmeasured (#145). Of 825 rays none picks a different part, captions
stand in the same places, and at most 0.13 % of pixels differ visibly. A pointer moving over a still page no longer redraws it
(22 → 3 frames in 6 s). The price is 21 MB more GPU buffer in the standard view (56 → 77 MB) and
a ready time about 0.15 s later (2.24 → 2.38 s, overlapping spreads).

## What was compared

| Option | Result |
| --- | --- |
| One submission per look, vertices already in place (`web/viewer/batch.js`) | adopted: a part keeps its mesh, ID, visibility and pick; parts out of view are left out one by one |
| The same with a matrix looked up per part | rejected: saves the 21 MB, but the lookup made software frames slower |
| Instancing of shared geometry | not built: 4,166 of 6,513 geometries are unique, so thousands of draws would remain |
| Adaptive detail | not built: needs generated detail levels in the shared export, outside #193 |
| Scheduling | hover no longer wakes the page; the draw-on-demand rule (#37) stays |

A running engine in a ghost or hologram style, and two hologram blendings at once, still draw part by part: their layers count
nearest first across all parts.

## Run it

Serve a built site, then `node bench.mjs <viewer url> <out> [width] [height] [cpu slowdown]` for each version, `python3 compare.py
<before> <after>` for the pair, and `node checks.mjs <viewer url> <out> [on|off]` for idle, disposal, hiding and captions (`off`
runs without the multi-draw extension).
