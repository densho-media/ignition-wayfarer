# How quickly everything answers

From a press to the first change a visitor sees, to full speed, and from letting go to rest (#466).

**Before** is main 7e403b5. **Now** is the game with pictures drawn between two physics steps (#467, [A smooth picture](SMOOTH_PICTURE.md)):
what physics moves is seen one step later at most and reads 0 to 25 ms later here, a view turned outside by stick or key answers 8 ms earlier.
Each cell is milliseconds (drawn pictures / physics steps), at 120 pictures and 60 steps a second.

| What | By | First change, before | now | Full speed, before | now | At rest, before | now |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Walk | gamepad | 58 ms (7 / 3) | 58 ms (7 / 3) | 350 ms (42 / 21) | 358 ms (43 / 21) | 350 ms (42 / 21) | 358 ms (43 / 21) |
| Walk | keys | 58 ms (7 / 3) | 58 ms (7 / 3) | 350 ms (42 / 21) | 358 ms (43 / 21) | 333 ms (40 / 20) | 358 ms (43 / 21) |
| Walk | touch | 58 ms (7 / 3) | 58 ms (7 / 3) | 350 ms (42 / 21) | 358 ms (43 / 21) | 333 ms (40 / 20) | 350 ms (42 / 21) |
| Run | gamepad, keys, touch | 58 ms (7 / 3) | 58 ms (7 / 3) | 717 ms (86 / 43) | 725 ms (87 / 43) | 683 ms (82 / 41) | 700 ms (84 / 42) |
| Turn round | gamepad, keys, touch | 17 ms (2 / 1) | 25 ms (3 / 1) | 17 ms (2 / 1) | 33 ms (4 / 2) | 167 ms (20 / 10) | 183 ms (22 / 11) |
| Jump | gamepad, keys, touch | 17 ms (2 / 1) | 17 ms (2 / 1) | 367 ms (44 / 22) | 383 ms (46 / 23) | 967 ms (116 / 58) | 983 ms (118 / 59) |
| Look round | gamepad | none | none | none | none | none | none |
| Look round | mouse | 8 ms (1 / 0) | 8 ms (1 / 0) | 17 ms (2 / 1) | 17 ms (2 / 1) | 567 ms (68 / 34) | 550 ms (66 / 33) |
| Look round | touch | 8 ms (1 / 0) | 8 ms (1 / 0) | 17 ms (2 / 1) | 17 ms (2 / 1) | 542 ms (65 / 32) | 542 ms (65 / 32) |
| Push off, weightless | gamepad, keys, touch | 8 ms (1 / 0) | 8 ms (1 / 0) | 33 ms (4 / 2) | 50 ms (6 / 3) | none | none |
| Catch a rail, weightless | gamepad, keys, touch | 33 ms (4 / 2) | 42 ms (5 / 2) | none | none | 117 ms (14 / 7) | 125 ms (15 / 7) |
| Spacewalk, fly | gamepad, keys, touch | 33 ms (4 / 2) | 33 ms (4 / 2) | 2333 ms (280 / 140) | 2350 ms (282 / 141) | 2350 ms (282 / 141) | 2358 ms (283 / 141) |
| Spacewalk, look round | mouse | 8 ms (1 / 0) | 8 ms (1 / 0) | 17 ms (2 / 1) | 17 ms (2 / 1) | 25 ms (3 / 1) | 25 ms (3 / 1) |
| Spacewalk, turn the view | gamepad, keys, touch | 17 ms (2 / 1) | 8 ms (1 / 0) | 17 ms (2 / 1) | 17 ms (2 / 1) | 17 ms (2 / 1) | 17 ms (2 / 1) |
| Drone, fly | gamepad, keys, touch | 33 ms (4 / 2) | 33 ms (4 / 2) | 2317 ms (278 / 139) | 2333 ms (280 / 140) | 3617 ms (434 / 217) | 3617 ms (434 / 217) |
| Drone, look round | mouse | 8 ms (1 / 0) | 8 ms (1 / 0) | 17 ms (2 / 1) | 17 ms (2 / 1) | 25 ms (3 / 1) | 25 ms (3 / 1) |
| Drone, turn the view | gamepad, keys, touch | 17 ms (2 / 1) | 8 ms (1 / 0) | 17 ms (2 / 1) | 17 ms (2 / 1) | 17 ms (2 / 1) | 17 ms (2 / 1) |
| Helm, look round | gamepad | none | none | none | none | none | none |
| Helm, look round | mouse, touch | 8 ms (1 / 0) | 8 ms (1 / 0) | 17 ms (2 / 1) | 17 ms (2 / 1) | 25 ms (3 / 1) | 25 ms (3 / 1) |
| Helm, turn the bow | gamepad | none | none | none | none | none | none |
| Helm, turn the bow | keys | 1000 ms (120 / 60) | 1000 ms (120 / 60) | 1000 ms (120 / 60) | 1000 ms (120 / 60) | 10000 ms (1200 / 600) | 10000 ms (1200 / 600) |
| Helm, turn the bow | touch | 17 ms (2 / 1) | 17 ms (2 / 1) | 17 ms (2 / 1) | 17 ms (2 / 1) | 17 ms (2 / 1) | 17 ms (2 / 1) |

## Reading it

- **Seen** means the drawn body, the view or a jet on the screen: a point moves more than 2 px on a 720 px high picture, beyond what it
  sways by itself, or a light grows by 5 %. Words and the touch stick's own knob don't count.
- **Full speed** is 95 % of the steady speed, **at rest** is below 5 % of it. After a tap (push off, catch, jump, the bow by keys) the time
  at rest counts from the press. For the jump, full speed is the feet leaving the deck and at rest is the landing.
- **none**: it never happens. A stick that turns nothing, a push off that floats on, a catch that only brakes.
- The press falls right after a physics step, and at the helm right after a whole second of the ship's clock: the longest wait there is.
- A spacewalker or drone shows its jets first. The body follows.

## Limits of the numbers

Measured by Godot's own clock without drawing (software, no phone, no real screen). The times hold for the game's rules, not for a device:
screen, browser and a slow phone add their own. Real devices belong to #144.

## The check

`response_walk`, `response_weightless`, `response_spacewalk`, `response_drone` and `response_helm` run with the other native checks of the
web build (`tools/web_play.py`). They read the **now** columns here and fail only when an answer is clearly slower: the first change by more
than 50 ms, full speed or rest by more than 100 ms and a quarter, or an answer that is gone. Every other difference is only reported.
These limits are PROTOTYPE: three physics steps, and a change most people would notice.

One part by hand, on a built project, then its lines for this table:

```
godot --headless --fixed-fps 120 --path <project> res://scripts/response/check_response.tscn --quit-after 200000 -- --only=walk > walk.log
python3 tools/response_table.py walk.log
```

A goal that changes an answer puts its new numbers in the **now** columns and leaves **before** as it is.
