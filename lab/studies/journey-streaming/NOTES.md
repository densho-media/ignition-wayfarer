<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #204, piece of program #182) |
| Question | Where does a visit that goes from the walk to the spacewalk, back and to the helm wait, stand still or hold memory, and what removes that without changing the picture or the kept visit? |
| Model base | main c248723 (`baseline_ship_detail_2026_12_24`, geometry unchanged) |
| Open owner questions | none; real phones wait for #144 |
| Review | the live walk (`interior/`, then Outside); numbers in `references/evidence/gfx_journey_streaming_204.json` |

# Streaming and stalls across the connected journey (#204)

`journey_bench.mjs` opens the walk of a built site cold on an emulated phone (844x390, shaped network), then goes outside, inside, to the helm and
inside by the touch buttons, and records for every leg the download, the time to the first answer and to the ready scene, the longest frame, the
settled frame's processor time and the memory. Compare two sites on one machine, alternating; EMU+SW, never a phone's own time.

## What was found and changed (medians of three pairs, before → after)

- **The first step outside** downloaded 10.5 MB at the press: now fetched ahead into the browser's cache while the visitor looks around, 0 MB at
  the press, ready after 4.3 → 3.5 s.
- **No answer to a press** until the new scene stood: now a small panel in the next frame, and while a download runs the scene goes on, with *Stay here*.
- **23.7 MB held for nothing:** the ship pack's file stayed in the page after its scene was loaded; array buffers held in the walk 38.5 → 14.8 MB.
- **Script time per frame in the walk** (native) 2.3 → 1.7 ms, longest frame 7 to 11 → 3 to 4 ms: every input read searched the whole action
  list, the engineer's card laid its text out in up to four font sizes every frame, closed doors were set again every tick, and the
  search for the nearest part read all 5,950 parts in one frame every 2 s.
- **Repeated entry** was already clean: six rounds change neither memory, node count nor orphans, before or after.

## What was left, with its reason

- A scene change still holds the page for 0.5 to 0.7 s, the first spacewalk 1.5 s (software): the scene is built in one step on the engine's only thread.
- The suit's scene is loaded again on each trip outside (about 170 ms): keeping it would hold its textures while the visitor is inside.
- In software a frame lasts about 0.25 s, so the frame in which the answer appears makes the later changes 0.3 to 0.5 s longer here; on a phone it is one frame.
- One frame of about 80 ms some 14 s after returning inside occurs before and after the change; its cause was not found.
