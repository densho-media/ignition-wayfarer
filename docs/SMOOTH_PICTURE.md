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
