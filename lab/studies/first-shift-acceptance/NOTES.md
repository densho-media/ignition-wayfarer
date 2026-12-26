<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #254, last piece of program #240) |
| Question | Does the complete first shift, from the Moon to free flight, hold on a phone in one unbroken visit with the same fixture, a fault and its repair, and how does it compare with the apprenticeship accepted in #205? |
| Model base | main 2de64e9 (`baseline_open_corridors_2026_12_25`, geometry unchanged); compared with b878d8f (#205) |
| Open owner questions | none; the real phone is #144 |
| Review | the live site: *Visit Luna Yard* on the start page; results in `references/evidence/first_shift_acceptance_254.json` |

# The complete first shift on a phone (#254)

`shift.mjs` plays the shift by touch in one browser session, as a visitor would: Discover, the Moon, joining, Luna Yard in 3D, a set with a
crack, the repair and second scan, the airlock, the start page, ring A with one of the engineer's lessons begun and left, the inspection of
the very fixture seen at the Yard, a reload of the page in the middle of it, the way back, the helm, the tow in two cameras, its skip, free
flight and the start page again. `--straight-to-the-helm` skips the inspection instead. It uses the phone of `../apprenticeship-acceptance`, whose `faults.mjs` interrupts the same build.

```
python3 lab/studies/device-diagnostics/serve.py --site <built site> --port 8765
node shift.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ --shape portrait|landscape [--reduced-motion] [--graphics low] [--straight-to-the-helm] --out <folder>
```

The game runs at a fraction of its speed under software rendering, so the times in the result order the steps and never say how long a
visitor takes. The first view, the time to control, frames, memory and bytes come from `../device-diagnostics/drive.mjs`.

## What was wrong and is changed

- **A dead button.** On a phone *Map* did nothing while the engineer spoke, because the ring map steps aside for the card. It is offered when
  it can show something.
- **Words over words.** Upright, *drag to look* was drawn across the engineer's sentences.
- **Two instructions at once.** After a reload outside, the title said *recover the drone* and the message *take control back*.
- **A controller's key on a phone.** In the trunk the prompt named *RB* beside the touch button *Let go*.
- **Praise for work not done.** The start page spoke of *the ship you inspected* to a visitor who had skipped the inspection.
- **A false alarm.** Right after its start Chrome can change its certificate verifier and load the page twice; the live check then counted
  every byte double (main run 51908742457). It measures again in that case only.
- The browser now also plays the whole first shift in CI, beside the worker route and the inspection (`web_check.py`, `equivalence-walk`).

## Result (EMU+SW)

- The shift holds unbroken upright and, with reduced motion, sideways: fixture 25 cracks and is repaired at the Yard, is the one inspected
  outside and is named with that history, before and after a reload; the nine inspection steps are recorded and the page ends at *First shift
  complete*. No page error, no refused request. Going straight to the helm ends the same way without claiming an inspection.
- All six interruptions of #205 pass in both orientations.
- Against #205: the walk downloads 33.8 instead of 53.2 MB, the spacewalk and the helm 32.7 instead of 52.1 MB. Ship 3D's first look is
  unchanged (3.9 MB, about 4 s).
- From the same camera places a frame costs the same as in #205, inside and outside, and outside takes 14 % fewer draw calls.
- The walk and the spacewalk now begin with a view of the room and of the handrail; in #205 they began facing a bare wall and a dark hull. That
  fuller first view costs about 40 % more per frame here, and control comes later: inside 7.7 to 8.1 instead of 6.2 to 7.3 s cold, outside
  10.3 to 10.5 instead of 5.8 to 6.0 s. Loading without drawing takes 0.7 s less inside, 0.4 s more outside and 0.5 to 1 s more at the
  helm, so most of the wait outside is software drawing. The page's process holds about 40 MB more inside and 140 MB more outside. The server was
  local, so the smaller download saves no time in these figures.

## What stays

- Whether a phone feels the later control outside, its frame rate, heat and memory limit: #144.
- No visitor has been timed over the whole shift. In software the game runs slower than the clock, so `shift.mjs` cannot tell.
