# A smooth picture on every screen

The physics takes 60 steps a second. A screen shows 60, 90, 120 or 144 pictures a second, a weak phone perhaps 40. Everything that a
physics step moves is therefore drawn between its last two steps (#467), at the share of the step that has really passed
(`Engine.get_physics_interpolation_fraction()`). The physics itself knows nothing of it.

## What is drawn that way

| Where | What | By |
| --- | --- | --- |
| Walk | the visitor, the camera and the view's upright, both rings and the transfer drums, doors that move, the station, the crew and the engineer's ball | `godot/scripts/smooth/smooth_walk.gd` |
| Spacewalk | the astronaut and all that hangs on them, the drone, gas cartridges, the transport drone, the rail's frame for the camera, the rings | `godot/scripts/smooth/smooth_spacewalk.gd` |
| Ring exit | moves with every picture by itself; it reads the same drawn ring angle | `WfSession.drawn_clock_s()` |

- **Turning the view waits for nothing.** Mouse and finger already turned it with every picture. The turn stick in easy flight and the
  stick that turns the head on a rail now do so too (`smooth_stick_view.gd`). The body still follows the stick in physics steps.
- **Jumps of place do not smear.** A hatch, a saved place or a restart is shown at once. A step that moves something more than
  1 m (60 m/s), or turns it by more than 0.25 rad, counts as a jump (PROTOTYPE: nothing aboard moves that fast by itself).
- **The price is at most one step of delay**, 17 ms, for what the physics moves, and none for the view ([answer times](RESPONSE.md)).
- **The camera's ball is swept twice.** One sweep is exact to about 1.5 mm, which showed as a jerk eight times a second while walking past a wall.

## Why not Godot's own interpolation

- In the walk the body and its walls lie still in the ring's index pose, while the ring, the camera and the figure's stand turn as
  pictures only and change parents on the way through the drum. Godot would blend each of these by itself, and a change of parent or a
  camera set in every picture would need a reset or an exception each time.
- It blends transforms, not causes. Our rings are turned by one angle, and the ship's shading needs that same angle.
- The camera must follow the drawn body at once and turn without delay. With Godot's interpolation every script that places the camera
  would have to ask for the interpolated places anyway.

Godot's jitter fix (`common/physics_jitter_fix`) is off, as its documentation asks of a game that interpolates: it bends the share that
the pictures are placed by.

## The check

`smooth_45`, `smooth_60`, `smooth_90`, `smooth_120` and `smooth_144` run with the other native checks of the web build. They press real keys
and sticks, wait for steady speed and compare each drawn picture with the one before. They fail when one of them moves more than 5 % more or
less than usual, or when a jump of place shows anything on the way.

```
godot --headless --fixed-fps 144 --path <project> res://scripts/smooth/check_smooth.tscn --quit-after 200000 -- --only=walk
```

## Before and after

How far the worst picture is off the usual distance, at steady speed. Before is main d9d2584. Measured by Godot's own clock without drawing
(software, no phone, no real screen); real screens belong to #144.

| Pictures a second | 45 | 60 | 90 | 120 | 144 |
| --- | --- | --- | --- | --- | --- |
| Visitor walking, before | 48 % | 0 % | 100 % | 102 % | 139 % |
| now | 0 % | 0 % | 0 % | 0 % | 0 % |
| Camera behind a walking visitor, before | 11 % | 9 % | 11 % | 15 % | 15 % |
| now | 5 % | 5 % | 5 % | 5 % | 5 % |
| Visitor floating free, before | 51 % | 0 % | 100 % | 102 % | 139 % |
| now | 0 % | 0 % | 0 % | 0 % | 0 % |
| Astronaut flying, and the camera, before | 51 % | 1 % | 100 % | 102 % | 139 % |
| now | 1 % | 1 % | 1 % | 1 % | 1 % |
| Drone flying, and the camera, before | 51 % | 1 % | 100 % | 102 % | 139 % |
| now | 1 % | 1 % | 1 % | 1 % | 1 % |
| View turned by the stick outside, before | 48 % | 0 % | 100 % | 101 % | 137 % |
| now | 0 % | 0 % | 0 % | 0 % | 0 % |
| Rings turning, before | 50 % | 1 % | 100 % | 102 % | 137 % |
| now | 0 % | 0 % | 0 % | 0 % | 0 % |

100 % means a picture that stands still, followed by one that moves twice as far. What is left of the walking camera's 5 % is the camera
keeping its distance to walls that are not quite round. A walking crew member went from 50 % (45) and 141 % (144) to under 1 %, measured once by hand.

## What stayed the same

Every native check was run on main and with the change, and every number it records compared. The physics steps are untouched: forces, gas and
speeds are the same for the same push. Three kinds of numbers move a little, because a check's script presses by the picture or the clock:

- Without the jitter fix a scripted hand presses up to three steps (0.05 s) earlier. The inspection ends at 298.92 s instead of 298.97 s and
  uses 0.001 kg less gas; with the jitter fix switched back on its times are main's again.
- You fly and walk where the picture looks. A script that presses while the view still swings in starts in a slightly different direction:
  the glide from the hatch starts about 3 degrees off and is 13.7 m long instead of 13.0 m, with the same push. Others differ by about a centimetre.
- The cooling practice's temperatures, the voyage's warp hash and everything timed by the clock differ between two runs of main as well.

## What a physics step costs

On the emulated phone: Chromium, 844 x 390, processor slowed four times, drawing switched off, all scripts and the physics engine. Medians of
two to three runs on a cloud machine. Emulation, good for comparing, not a phone's own times.

| | One step, before | now | In a second of play: 60 steps | 45 steps | 30 steps |
| --- | --- | --- | --- | --- | --- |
| Walking on ring A | 15.5 ms | 6.8 ms | 440 ms | 400 ms | 290 ms |
| Flying outside | 3.3 ms | 4.1 ms | 280 ms | 205 ms | 150 ms |

- The walk's step costs less than half, because the rings now turn once for each picture instead of once for each step.
- Outside, single runs lie between 3.1 and 4.1 ms at 60 steps a second. Timed by itself (native, same machine), the new drawing adds 0.05 ms to a step of
  1 ms and 0.03 ms to a picture of 5 ms.
- 45 steps a second would save about a tenth in the walk and a quarter outside, 30 steps about a third and nearly half. A step gets dearer the
  longer it is, so fewer steps save less than their number says.
- Nothing is changed here: 60 steps stay. #475 decides.
