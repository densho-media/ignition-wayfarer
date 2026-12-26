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
flight and the start page again. It uses the phone of `../apprenticeship-acceptance`, whose `faults.mjs` interrupts the same build.

```
python3 lab/studies/device-diagnostics/serve.py --site <built site> --port 8765
node shift.mjs --base http://127.0.0.1:8765/ignition-wayfarer/ --shape portrait|landscape [--reduced-motion] [--graphics low] --out <folder>
```

The game runs at a fraction of its speed under software rendering, so the times in the result order the steps and never say how long a
visitor takes. The first view, the time to control, frames, memory and bytes come from `../device-diagnostics/drive.mjs`.

## What was wrong and is changed

- **A dead button.** On a phone *Map* did nothing while the engineer spoke, because the ring map steps aside for the card. It is offered when
  it can show something.
- **Words over words.** Upright, *drag to look* was drawn across the engineer's sentences.
- **Two instructions at once.** After a reload outside, the title said *recover the drone* and the message *take control back*.
- **A controller's key on a phone.** In the trunk the prompt named *RB* beside the touch button *Let go*.
- **A false alarm.** Right after its start Chrome can change its certificate verifier and load the page twice; the live check then counted
  every byte double (main run 51908742457). It measures again in that case only.
- The browser now also plays the whole first shift in CI, beside the worker route and the inspection (`web_check.py`, `equivalence-walk`).
