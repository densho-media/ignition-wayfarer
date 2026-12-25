<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #205, last piece of program #182) |
| Question | Does the whole trainee route, from the Moon through Luna Yard and the ship to the helm, hold on a phone in both orientations, and what happens when the network, the graphics or an impatient thumb interrupts it? |
| Model base | main 550b8e0 (`baseline_ship_detail_2026_12_24`, geometry unchanged) |
| Open owner questions | none; the real phone is #144 |
| Review | the live site: *I want to come aboard* on the start page; results in `references/evidence/apprenticeship_acceptance_205.json` |

# The whole apprenticeship on a phone (#205)

`journey.mjs` walks the route of a built site on an emulated phone (390 x 844 or 844 x 390, touch) and saves numbered pictures at hand, ship, yard
and orbital scale. `faults.mjs` interrupts it: no network at the start, a slow line and Back, a cut download of the engine or of the next view,
lost graphics, and fast double taps on every change of view. All numbers are EMU+SW: they say what works, never how fast a phone is.

```
python3 lab/studies/device-diagnostics/serve.py --site <built site> --port 8765
node journey.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ --shape portrait|landscape [--reduced-motion] [--only web,aboard,helm] --out <folder>
node faults.mjs  --base ... --fault offline_start|slow_and_back|engine_cut|view_cut|graphics_lost|double_taps --out <folder>
```

## What was wrong and is changed

- **The weakest moment was the first one.** *I want to come aboard* opened the Build page at its title: on an upright phone the Moon and the
  invitation lay below the fold, sideways nothing of them was in sight. The link now lands on the scene with its invitation or controls.
- **A visitor could lose their place** by going outside or to the helm: when the ship session wrote its record in the one frame between two scenes,
  the walk reported the middle of the ship as the visitor's place. A scene that has left no longer writes (`check_journey.gd` covers it).
- **A quick second tap undid the first.** *Inside* lies where *Outside* was, so a double tap sent the visitor back out. The buttons of a new view
  answer half a second after it stands.
- **Lost graphics** ended in the engine's browser alert and a dead picture; now the page says what happened and one button goes on from the same place.
  A failed start has a Reload button as well.
- **After a change of view** the touch layer read panels of the scene that was gone (script errors on every change).
- **The helm:** the cleared view kept the note *Press Go to* although that button is hidden; the readings showed cut off behind the destination
  list; the touch welcome spoke of walking; behind it the camera stood inside a girder.
- **Words over words:** *drag to look* lay over the figure or the ship, marker names over the panels, the ship map's caption over *Ring B*,
  room names under the small map's marks, *Turning toward the next stop* over the spacewalk's message sideways; a tooltip appeared on touch (the "loading line" under Exit).
- **3-D views in a page** could stay black on a slow device after scrolling away and back, because they read the oldest of several visibility reports.

## What stays

- The first view in ring A has a wall on its left third, before the program as now: the figure starts beside the berths' end wall.
- The game has no reduced-motion setting of its own and no camera shake or head bob; the pages honour the system's setting.
- A change of view holds the page 0.5 to 0.7 s in software (GFX-7D). A real phone was not measured (#144).
