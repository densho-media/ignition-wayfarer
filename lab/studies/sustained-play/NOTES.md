<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #320, last piece of program #260) |
| Question | Does the game made smaller and faster by program #260 hold through 23 to 25 minutes of play, in a hidden tab and through interruptions, and how does it compare with the pinned start of the program? |
| Model base | main dbc79f3 (`baseline_open_corridors_2026_12_25`, geometry unchanged); compared with 550b8e0 (pinned) and e3e8487 (same features, before the program) |
| Open owner questions | none; the real phone is #144 |
| Review | the live site; results in `references/evidence/gfx_acceptance_320.json`, pictures in `references/evidence/gfx_acceptance_320/pairs.jpg` |

# Sustained play (#320)

All times come from an emulated phone with software drawing (EMU+SW). They compare builds on one machine and never say how fast a phone is.

| Command (built sites as `<site>`) | Shows |
| --- | --- |
| `node visit.mjs --site <site> --out <json> --step 1 --legs exterior,interior,helm` | one short visit: first touch, each change of view, frames, memory |
| `node start.mjs <address> <json> interior\|helm` | cold and warm start over 150 ms and 60 Mbit/s; the site served by `../device-diagnostics/serve.py` |
| `node sustain.mjs --site <site> --out <json> --minutes 22 [--shape portrait] [--reduced 1] [--sound 1]` | one long visit through all three views |
| `node quiet.mjs <site> <port> <sound 0\|1> interior\|exterior\|helm <json>` | wake-ups and processor time in a real hidden tab, sound before and after |
| `node back.mjs <site> <port> interior\|exterior-hatch <json>` | whether a held stick lets go, and a new hold moves again, after a hidden tab |
| `node routes.mjs`, `node pages.mjs`, `node stills.mjs`, `node programs.mjs` | direct starts, Luna Yard and Ship 3D, paired pictures, shader programs |
| `python3 table.py <folder of visits>` | median, lowest and highest per build; files named `<build>_<round>.json` |

Interruptions come from `../apprenticeship-acceptance/faults.mjs`, the guided shift from `../first-shift-acceptance/shift.mjs`.

## Results

- **Smaller:** all files of the game 66.4 MB, 88.7 pinned (stated start 89.23); without the engine 26.6 MB instead of 48.9.
- **Faster once it runs:** first touch outside after 3.6 s instead of 9.3, at the helm 2.0 s instead of 2.9; pictures at rest 5 to 16 % closer together.
- **The first start is slower than the pinned one:** first touch on a cold start after 9.3 s instead of 6.7 s without a slow link. The looks accepted
  since then need 89 shader programs instead of 50, and the engine compiles variants of each that are never drawn.
- **Long play holds:** three visits of 23 to 25 minutes, no error on today's game. Game memory rises 4 to 7 MB in eight rounds, like the pinned
  game; JavaScript memory stays below 20 MB where the pinned game grew to 35.
- **Quiet when hidden:** 7 to 21 wake-ups per second instead of about 715; sound, clock and controls come back.
- **Shared paint:** solids made in scripts had one-sided paint, the imported ship has two-sided paint, and Godot builds a second set of shaders for
  that difference. With `WfShipPaint` the helm starts with 71 programs instead of 79 and answers 0.7 to 1.3 s earlier on a cold start in each of four pairs. In
  a visit already under way the change is within the spread.
