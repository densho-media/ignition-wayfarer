# Playing Wayfarer on a phone (owner 2026-12-30)

**The owner's words, in short.** The controls on the phone are not intuitive and it is hard to steer, flying the astronaut above all. There is a lot of
text on the screen: show it only when it is needed and only where it is needed, and no buttons that do not matter at that moment. Test every
playable experience, find what is wrong and fix it, one thread for each experience.

**State.** Research done, nothing fixed yet. The drawn menus and the trainings' consoles are on `main` (b31506f); every thread starts from there.

## How to test in the cloud

Play in native Godot with injected touch events: the simulation runs 6 to 8 times faster than real time, a picture costs 2 to 6 s. A browser on an
emulated phone shows the same layout and the same flight, at about 1 frame a second here: use it once at the end, never for feel. Neither shows
real thumbs, real frame rate, heat or the browser's bars. That needs the owner's phone.

    work/phone-playtest/setup.sh                      # once per container, about 10 min: Godot, Blender's module (bpy, the version CI pins), the ship
    work/phone-playtest/stage.sh                      # after every edit, about 12 s
    work/phone-playtest/play.sh work/phone-playtest/jobs/astronaut.gd 390x844 res://scenes/eva_ops.tscn --part=first     # first | open | target | button
    work/phone-playtest/play.sh work/phone-playtest/jobs/drone.gd 390x844 res://scenes/eva_ops.tscn --hatch
    work/phone-playtest/play.sh work/phone-playtest/jobs/any.gd 860x386 res://scenes/excursion.tscn --dark-bus --taps=Ops

Each run makes its own folder in `$PLAY/out` with `sheet.png`, `run.json` and `log.txt`, and starts as a first visit. Two runs at once need a `STAGE` each.
Scenes: `eva_ops.tscn` (spacewalk; `--hatch`, `--walkway`, `--first-flight`), `helm.tscn` (`--training`), `excursion.tscn` (the walk; `--tour`, `--shift`,
`--deadship`, `--shared-air`, `--borrowed-air`, `--dark-bus`). Sizes: 390x844 upright, 860x386 sideways.

A job is a script with `func play(p)`: `p.thumb(p.LEFT | p.RIGHT, Vector2(x, y))` until `p.lift(finger)`; `p.thumb_for(finger, to, s)`; `p.swipe(by_px)`;
`p.tap_button("words or action id")`; `p.hold_button("Brake", s)`; `p.wait(s)`; `p.snap(name)`; `p.film(every_s)`; `p.watched = {"v": callable}` (sampled every
0.1 s); `p.look(name)`: buttons, words, share of the screen covered, targets under 44 px, overlaps; `p.fly_to(target, me, within_m, limit_s)`, a simple
pilot who sees the screen 0.3 s late: use it to compare before and after, not as a person.

The browser build: `webbuild.py`, then `browser_phone.py 390x844 '#exterior' 40`. The crew, the engineer's lessons and the suit show placeholders,
because `extensions.blender.org` is refused by the network settings; allowing it and `files2.makehumancommunity.org` would bring them back.

## What was measured (`main` before any fix, software rendering, visitor's seconds)

Flying the astronaut (files under `godot/scripts/`):

1. The start leads nowhere: the first stop is behind you. 15 s of full stick forward give 4.7 m, a bump into the hull and a quarter of the gas gone.
   `eva/eva_ops.gd` (start view), `eva/eva_tour.gd`.
2. The turn stick is dead while holding the rail (4 s, 0.0 degrees), and nothing says why. `eva/eva_ops.gd`.
3. The view swings by itself near the ship (up to 88 degrees), and flying follows the view. `eva/eva_ops.gd` (`_turn_past_obstacles`, `_fly`).
4. Turning is slow and late: 0.65 s before the first 2 degrees, 25 degrees in 3 s, 9 more after letting go, 16 s to turn round.
   `eva/eva_control.gd` (`rate_max`), `eva/eva_easy_flight.gd`.
5. Stopping from 2.5 m/s takes 5.7 s and 6.7 m. The `easy_flight` values in `data/simulations/wf_eva_ops.json`, written by `src/wayfarer/eva_ops.py`.
6. To the first stop by hand: 100 s and 72 % of the gas sideways, never within 150 s upright (simple pilot). "Fly there" takes 23 s, 4.5 of them standing.
7. Text while flying goes from 12 to 42 words after 3 s of stick, with 8 buttons and 38 % of the screen covered. `eva/eva_hud.gd`, `eva/eva_flight_pointer.gd`.
8. The words speak of keys on a phone. `eva/eva_ops.gd` (`greet`, `say`).
9. Upright, the astronaut stands at the left edge, partly cut off. The camera in `eva/eva_ops.gd`.
10. Buttons fade to a quarter after 4 s without a touch, while a beginner is reading. `controls/resting_controls.gd`.

| At the start | Buttons | Words beside those on buttons | Screen covered |
| --- | --- | --- | --- |
| Helm | 12 | 39 | 45 % |
| Drone, undocked, upright | 12 | 59 | 50 % |
| Scrubber, upright | 8 | 102 | 50 % |
| Borrowed Air, upright | 9 | 79 | 46 % |
| Walk, sideways | 9 | 32 | 31 % |

No touch target was under 44 px.

## The threads

Each starts from `main` on its own branch, runs `setup.sh` first, plays its experience from the first second to its goal upright and sideways, writes down what
is hard or in the way with a number or a picture, fixes it, and plays it again the same way. It reports before and after. It never lands on `main` without
the owner's word.

| Thread | Branch | Owns (`godot/scripts/`) |
| --- | --- | --- |
| Astronaut and drone (one thread, they share files) | `claude/play-spacewalk` | `eva/*`, `airlock/*`, `inspection.gd`, `src/wayfarer/eva_ops.py` and its JSON |
| Helm and voyage | `claude/play-helm` | `flight/*` |
| Walk | `claude/play-walk` | `excursion/*` |
| Trainings | `claude/play-trainings` | `deadship/*`; the goal text on the walk's screen goes through the walk thread |

`controls/*`, `menus/*`, `assignments.gd`, `docs/IMPLEMENTATION.md` and `TODO.md` belong to all of them: a thread reports what it needs there and one
thread, the spacewalk's, changes them.

Rules for all, from the owner's words:

- At any moment the screen shows the one next thing to do, in a few words, and only the buttons that do something now. The rest is one press away.
- A text leaves once it has been read or done, and comes back when it says something new.
- Text never covers what the visitor steers by. On a phone it speaks of thumbs, never of keys.
- The stick moves you where it points on the screen, at once, and letting go stops you. The view never turns by itself while a thumb steers.
- Physics stays honest (AGENTS.md): assistance may spend gas and time, it may not cheat inertia.
- When done, the kit's useful part moves into `tools/` or is deleted with this folder.
