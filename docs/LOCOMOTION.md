# Character locomotion (LOCO-001 Interior, LOCO-002 Exterior)

The two browser experiences put a real character on a physics body. **Physics owns the movement; the animation follows it.** No clip
moves a body: the walk, run and magnetic-walk clips were authored with root motion, and `WfCharacterRig`
(`godot/scripts/characters/character_rig.gd`) removes the Root bone's translation at load, keeps the travel it carried as the clip's
speed and plays the clip at *measured floor speed / clip speed*, so a planted foot keeps its place. A missing model is shown as a red
"CHARACTER MISSING" or "SUIT MODEL MISSING" label and reported to the page (`model: false`), never replaced silently.

Everything here is PROTOTYPE or SIMULATION_ONLY. FLIGHT_EVA stays HOLD. The engineering geometry and the baseline are unchanged.

## Explore Interior: ring A in spin gravity

- **Start.** `#interior` (and natively `godot --path godot`) starts on ring A's deck at the mouth of the landing well, Wayfarer
  undocked in COAST, both rings at 4 rpm, ring A's drum synchronized and open (the state the full excursion arrives in). The full
  station excursion is `#interior-excursion` (`-- --excursion`, and always for `--check-excursion`); its own check is unchanged.
- **In a room** (`#interior-room-a1` to `a3`, `-- --room=A1`): the tour, starting in the middle of that room of ring A; Ship 3D's cut-away
  links here from each room it shows.
- **Habitat Tour** (the default start since 2026-12-23, owner; also `#interior-tour`, `-- --tour`; `tour.gd`, SIMULATION_ONLY): the whole
  pressurized, life-supported habitat on foot and by ladder, no suit. From ring A's deck: twelve checkpoints round ring A (its
  three sectors and a full lap), up ring A's crew tube, along the trunk, up into ring B (its deck, three sectors, a full lap) and back
  on ring A. A checkpoint ticks within 3 m in its zone, in any order; the next one is amber, the pointer (`tour_pointer.gd`) shows it on
  screen or at the edge with the distance, N picks the next open one and 7 hides the beacons.
  On the way to ring B the hands slow down within 2 m of its opening and stop there until Forward is let go; the openings to ring A and
  ring B wear a blue and a violet band. M opens the map, the same one in every experience ([below](#the-map)). `--check-excursion --tour` (CI's walk check)
  also asserts the tour's state at the end of the round trip, the way back to ring A and the map's hold.
- **Words on the screen.** One goal line (where to), one prompt (what to do now, by what is in view, with its key); a passing message
  stands over the prompt. While the walk greets, goal line, status and ring map wait. The step list is folded into Map (M). Rooms go by their names (`rooms.gd`, from each compartment's function);
  the trainings keep the compartment codes, because their texts use them.
- **First shift** (`#interior-shift`, `-- --shift`, `first_shift.gd`, #251): the part aboard of the optional shift from Luna to free flight: the
  engineer's weight lesson, the climb into the trunk (`worker.gd`, WF-6), the inspection outside, the helm. The marker and the rail lead on;
  Outside and Helm skip ahead at any time. The worker, inspection and locomotion checks start its walk without the shift's record.
- **Short assignments** (`assignments.gd`, #252): the falling ball (`#interior-assignment-ball`) and the garden ring's air unit
  (`#interior-assignment-air`) begin the engineer's lesson at once, on a practice ship and without tour or drill; the Home key or **?** lists
  all five. **Task** gives the reason, a new start and the way back to the visit that was set aside.
- **Gravity.** Only the ring frame's field (`WfFrameField` RING_A, COAST): centrifugal ω²r plus Coriolis −2ω×v, about 0.49 g at the
  body centre (r 27.2 m; 0.50 g at the floor, r 28 m). There is no gravity setting.
- **Body.** `WfCrewBody` (`human_iva`, 75 kg capsule) as before. The feet are a friction-limited contact (μ 0.6 × the support load):
  `walk_speed` sets the request, the contact decides what the feet achieve. A **jump** is one impulse m·dv along the body's up, taken
  only from a standing contact (`jump()`); afterwards the body is ballistic in the rotating frame until a floor contact. In the air the
  feet do nothing, so a second press does nothing (no double jump).
- **Controller** (`scripts/excursion/locomotion.gd`, `WfLocomotion`). States GROUND, TAKEOFF (the jump clip's crouch; the impulse at
  its end), AIR, LAND. W/A/S/D relative to the camera; S alone backpedals at 0.6 m/s with the walk clip reversed; the heading turns
  toward the request at up to 360°/s. The view, the camera and the model use the deck's radial up (toward the spin axis), not the
  apparent field, which a moving body's Coriolis part tilts.
- **Solid objects.** `src/wayfarer/walk_obstacles.py` gives the rig a collision box for every fitting of the rooms that rises above 0.20 m,
  from the same records the meshes are generated from (fit-out, landing, detail packs, corridor handrails), so moving an object moves
  what stops the walker. They sit on a layer of their own (`WfExcursion.OBSTACLE_LAYER`): the walking body and the camera meet them, the
  body on a ladder does not. Door frames get a sloped lead-in (`DOOR_FUNNEL_M`), so a shoulder slides through instead of catching.
- **Body width.** On a deck the capsule is 0.30 m in radius (it narrows for the rails, and widens once clear of the ladder's foot).
  `arm_clearance.gd` turns an arm in, or holds its forward swing back, where a wall or a shelf is close, and the figure leans only as
  far as its shoulders have room.
- **Camera** (`follow_camera.gd`). Third person (C toggles first person), over the shoulder with more room. A ball of 0.20 m is swept
  from the body to the camera's place, so it stops 20 cm in front of every surface. Everybody and everything that physics moves is drawn between
  two physics steps, the camera with them ([A smooth picture](SMOOTH_PICTURE.md)). Where the place behind the view is blocked it slides round
  the body to the nearest bearing with room, instead of falling back to the eyes. A room opens with a wider view for 2 s.
  In front of something to work (`thing_to_see`, the chart table for one) it picks a place from which the body does not hide it and looks between the two.
  `see_through.gd` fades pipes, rails and shelves that stand between camera and figure, and
  leaves out a figure, the visitor's own or a crew member's, whose body the camera is within 0.38 m of, as a whole and never in stripes.
- **Between the rings** (`way_cameras.gd`). In third person the gate, the transfer drum and the tube's bends are shown by chosen cameras
  instead of the free one, in both directions. Gate and bends: from the side, in the plane of the bends, cut open 0.5 m in front of the
  body, so the camera never turns on the way. Drum: along the ship's axis, cut open at the drum's middle, so the drum is seen gaining or
  losing speed against the ring's tubes; the picture then turns along with the ring. Looking round leans the view up to 34° and it returns.
  First person is unchanged.
- **Undocking and docking** (`way_cameras.gd`). From the request until the change is over, the view is outside: the station leaves or
  returns and both rings start or stop. A step brings the visitor back inside.
- **On a phone** one text stands at a time: a passing message, else the step to do now, else the next place. It fades 5 s after it last said
  something new; Map brings it back. The buttons are those that do something here and now; the view, another place first, Outside, Helm, the film
  sets and docking are behind More. The big amber button is the next step: a ladder at hand, or ring B's opening, is a plain button while the
  tour or a training leads elsewhere, and an open door that shuts by itself has none. A question of the engineer's keeps the buttons from
  fading. The ring map there is 112 px, shows ring and share walked in its middle, beside an open
  bay the bay's name instead of the share, and steps aside off the decks. The trainings keep their
  larger map. The ring map first appears in a ring.
- **Once round the ring** the tour's marker leads the shorter way to what has not been walked yet, with the metres still to go.
- **Training reset (R).** Back to the landing, standing still; labelled and counted. Only on ring A's deck.
- **Run** (LOCO-003). Run held runs in any direction but straight back. On a touch screen the pace follows the
  stick: up to 1.0 m/s at 60 % of its travel, then on to the run of 2.4 m/s at the rim, without a step. The view never turns to the engineer
  while a thumb steers. A Jump button shows while walking.
- **Doors** (LOCO-003). A ring door opens by itself for a visitor who walks up to it and shuts behind them (`automatic_doors.gd`; not in
  the trainings). Use opens or closes the corridor or sector door in reach: one opened by hand stays open, one shut by hand stays shut
  until the visitor has left it; the leaf slides aft into its pocket over 1.5 s and the
  doorway's collider is solid until it is fully open. The leaves are found through the manifest's `source_name` (the package names
  nodes by export id): looked up by source name directly they were never found, so Use only dropped an invisible wall and the shut
  leaf stayed where it was, which read as walking through a closed door.
- **Living rooms** (`godot/scripts/rooms/`, only when the package holds `wf_living_rooms.json`). Use pours the soup, runs the shower, turns
  the long table between spin and thrust, and starts the washers. Drops fly the same straight way as the weight lesson's
  (`WfSpinFall`). The table waits while a person stands in its swing; the washers stop when the berths door opens.
  `WfRoomsOfBothRings` opens them for each ring that has some; in ring B the shower water lands on the other side.
  `--check-living-rooms` walks to all of them.
- **Forward on the rails.** Forward leads to the tour's next checkpoint and Back away from it; on a ladder Forward goes on the way the
  climb began. The way is decided when the key goes down and kept until it is released (`forward_sign`, `_line_cmd`), so a bend or the
  drum cannot turn the body round. While the body moves, the view turns along the path unless the visitor has just turned it. Without a
  tour the view decides, as before, once per key press.
- **Ladder.** Use at the landing-well foot takes the crew-tube ladder. The camera looks along the tube with the ladder in view; the gravity
  dial (`gravity_dial.gd`) shows the measured field at the body and its distance from the axis (both for the distance shown, in steps of 0.1 m), from 0.49 g at 27 m towards 0 g at the axis; toward the top the hands move faster
  and the body swings more loosely. After one whole climb the dial offers to skip the rest of any later one (Jump key, or a tap). The
  climb clip's speed is its vertical travel (0.36 m/s). The ring has one deck: there are no stairs (owner, 2026-11-12: ladder only).

| `data/characters.toml [locomotion]` (PROTOTYPE) | value | reason |
| --- | --- | --- |
| player | newcomer | the trainee |
| walk / run / backpedal | 1.0 / 2.4 / 0.6 m/s | Froude number v²/(g·leg): a walk at 0.5 g stays below about 0.25, the run at about 1.2 |
| jump dv | 1.4 m/s | a moderate standing jump; rises dv²/2g ≈ 0.20 m at 0.5 g |
| turn rate | 360 °/s | |
| camera distance / height | 2.4 / 0.55 m | fits the 2.1 m corridors |

New newcomer clips (`human_system.py`, 30 fps, contact slip 0.0 mm): `run` (2.4 m/s, 128 steps/min, root motion), `jump` (0.33 s
crouch and extension), `fall` (loop), `land` (0.6 s), `step` (turning in place). The suit carries them as unsuited shared actions.

**Check** `-- --check-locomotion` (`check_locomotion.gd`, WF_GODOT_LOCOMOTION, runtime-export check `locomotion`, and the web
package's native reference), measured on 2026-11-08:

| check | result |
| --- | --- |
| start, model, every clip | ring A deck, newcomer loaded, 8 clips |
| field at the body | 0.486 g |
| walk request 1.0 m/s | 1.00 m/s, walk clip at rate 0.82 (authored 1.21 m/s) |
| run request 2.4 m/s (Shift) | 2.40 m/s, run clip at rate 1.00 |
| jump 1.4 m/s | rose 0.202 m (rotating-frame ballistics 0.203 m), landed after 0.85 s, 57 mm Coriolis drift; a second press in the air refused |
| camera, 12 views all round in the corridor (2026-12-24) | never nearer than 0.20 m to a surface, the figure in view in all 12 |
| training reset, body jump | back at the landing; at most 0.035 m beyond the body's own motion per step |
| doors (LOCO-003) | a door opens by itself in time for a walking visitor and shuts behind them; one shut by hand blocks; Use slides its leaf open (every opened leaf moved) |
| ladder (LOCO-003, 2026-11-12) | Use at the foot keeps the trainee on the rungs; forward climbs 1.75 m in 4 s (climb clip); back returns to the deck, standing |

**Check** `-- --check-lap [--ring=B]` (`check_lap.gd`, WF_GODOT_LAP): a lap through every room of a ring, up against the furniture on both
sides, with the visible figure. It fails when a limb is more than 4 cm (a stepping foot 10 cm) inside a drawn object of any length or behind a collision
surface, when the body gets stuck, or when the camera comes closer to a surface than its own ball.

**Check** `-- --check-return` (`check_return.gd`, WF_GODOT_RETURN): the walk starts at kept places every 2 m round both rings; it fails
where the visitor does not end up standing there. A body more than 0.3 m beyond the deck is put back to where it last stood.

**Check** `-- --check-forward --tour` (`check_forward.gd`, WF_GODOT_FORWARD): the whole tour with the Forward key alone on the rails, never
turning the view there and pressing Use where the body rests, then both drums and tube bends in both directions from four starting views.

### The engineer on ring A

The systems engineer comes round the ring to the landing well on the default start (`habitat_mentor.gd`, #200, SIMULATION_ONLY) and offers two
things to try. Nothing waits for the engineer: the greeting can be declined, a lesson left by walking off and taken up again, and the levers
worked alone with the engineer on the headset. Use and Ops do everything; the card (`mentor_card.gd`) is the only text.

| Lesson | What the visitor does | What it runs on |
| --- | --- | --- |
| weight (`weight_lesson.gd`) | has a ball dropped from 1.45 m: it lands 31 cm beside the mark; walks with and against the spin; climbs past the yellow rings at 21, 14 and 7 m | `WfSpinFall`, exact free flight without air drag; the measured support load of the visitor's own body |
| air and heat (`life_lesson.gd`) | stops and restarts the CO₂ unit and the cabin cooling, then follows the heat outside, where the surfaces that give it off are coloured by temperature (`heat_view.gd`: ring rims and bow faces, radiator sheets, long blades; no light an eye would see) | a training copy of `WfRingServices` for six people, time-lapsed on `WfServiceLog`, whose clock stops at the limit itself; the ring's real services keep running |

- **Places** come from `src/wayfarer/habitat_mentor.py` (`wf_habitat_mentor.json` in the package): the standing places and levers are placed
  against the fit-out's own records, PROTOTYPE.
- **The figure** (`deck_person.gd`) hangs on ring A's pivot and walks the corridor lane, opens doors ahead, and waits when the visitor falls
  behind. The decks are flat, so their radius runs from 28.0 to 28.152 m; the feet follow the circuit's line, not one radius.
- **Coming back.** What the engineer is in the middle of (place, way, lesson, whom they lead) stays in the session with the ship's time. When the
  walk opens again or is reloaded, `come_back()` puts them where the time away took them before the first picture, and the round they left
  stands still meanwhile. A page opened anew while the engineer is off the round starts with the `engineer` pack, so they are there from the
  first picture. The training copy of the air and heat goes on where it stood.
- **Seeing it.** The view turns to the engineer when they set off and the walk's marker stays on them; it turns to a lever the visitor
  steps up to, and shows the lever close by for 2.4 s while it moves. During a lesson Use belongs to the engineer: no learning point or
  ladder is offered beside it.
- **Certainty.** The card marks physics, ship design and what is open (the area the ring's own heat-rejecting surfaces need).
- **Limits.** The lessons are on ring A only. Without the engineer's pack the walk is unchanged. The visitor's own hand doesn't visibly take the lever.

**Check** `-- --check-mentor [--only=weight|life] [--shots=DIR]` (`check_mentor.gd`, WF_GODOT_MENTOR, in the web package's native checks):

| check | result (2026-12-25) |
| --- | --- |
| ball against a separate step-by-step free flight | within 1.4 mm; falls 0.79 s, lands 0.31 m beside the mark |
| weight at the body's centre: standing, with, against the spin | 0.486, 0.570, 0.410 g (0.501 g at the floor) |
| weight in the tube at 21, 14, 7 m | 0.376, 0.250, 0.125 g |
| CO₂ limit after the stop; heat limit after the stop | 9.6 h; 17 min |
| the engineer's hand on the ball and under the lamp | 0.0 m off |
| leading: widest gap, distance on arrival | 6.0 m, 4.0 m |

### The crew's rounds in both rings

Four crew roles work, maintain and rest in the rings (#244, SIMULATION_ONLY, PROTOTYPE): the engineer and a grower in ring A, a fabricator
and a medic in ring B. They are roles, never named persons. Each goes round three duties in about 190 s and starts again.

| Role | Duties | Hands on |
| --- | --- | --- |
| engineer | air unit, water unit, workshop filter, flywheel, cabin door, bowl rack | handle and wrench, handle, filter frame, flywheel's bearing, door pull, bowls |
| grower | upper trays, table, berths, folding counter, long table, cutting board, soup pot | seedlings, seated rest, blanket, towels, seated meal, board, ladle |
| medic of ring A | treatment bed, medicine cabinet, wall bars, wash basin, long table | straps, cabinet doors, bars, tap water, seated meal |
| fabricator | glove box, parts bins, wash-room door | glove ports, bin labels, door pull |
| medic | treatment couch, resource board, table | straps, air and water columns, seated rest |

- **One document.** `src/wayfarer/crew_routines.py` writes `wf_crew_routines.json`: standing places, ways and hand contacts read off the
  fit-out's own elements. Duties in the opened bays come from `rest_places.py` and `living_bays.py` by their id. Run alone, it prints what stands in the way of a round; `tests/test_crew_routines.py` holds that empty.
- **Worked out, not simulated.** `crew_shift.gd` gives place, duty and way for any moment from the person's own time: the ship's clock less
  the time they stood still for the visitor (kept in `WfSession.habitat`). Nobody is stepped while out of sight, and an interruption only
  stops that time, so the round goes on from the same place (rule from #283).
- **When the rings stop.** Everybody leaves the bays at once and waits in the corridor or in a furnished sector until the rings turn again, so that
  the fronts can latch (`WfRingCrew._leave_the_bay`).
- **Figures only for whom one can see.** `ring_crew.gd` draws a figure within 24 m in the visitor's own ring; beyond that the ring's ceiling
  hides the deck. The two crew models (1.1 MB each) load after the walk has opened. The role's colour replaces the blue of the shared
  outfit in the shader (`crew_dress.gdshader`), without another model.
- **Beside somebody.** Use talks (what they do, why), shows the hands at work close by for 6.5 s, then walks along to the next duty; Ops
  lets them carry on. They hold doors open, wait for a visitor who falls behind and stop before one who stands in the way. While
  somebody talks, Use belongs to the talk and no other hint is shown. The ring map has a dot in each person's colour.
- **The engineer's lessons** interrupt the same round. A visitor who doesn't answer the greeting within 45 s isn't waited for; beside the
  engineer at work, "What can I try?" offers the lessons.
- **Limits.** The figures aren't solid. The glove box, filter, blanket and seedlings don't move under the hands; the wrench does. Crew
  don't react to the trainings' failures, change rings or meet each other.

**Check** `-- --check-crew-routines [--ring=A|B] [--shots=DIR]` (`check_crew_routines.gd`, WF_GODOT_CREW_ROUNDS, in the web package's native checks):

| check | result (2026-12-25, native in the cloud) |
| --- | --- |
| the same moment 40 rounds later | within 0.01 mm |
| a body swept along every way against the walk's own surfaces, doors apart | touches nothing |
| settled hands against what they should touch, every duty | within 12 mm |
| talk, watch the hands, walk along, let go | the round goes on from where it stood still |
| all rounds with nobody in sight | about 0.03 ms a frame, no figure processed |

## Movement design (LOCO-003): why the first walk read as a robot

The owner found the trainee robotic (2026-11-12). The first clips moved the legs correctly but left out what the eye reads as a
person, and the runtime switched clips by speed thresholds. What was changed, and the reason for each:

| finding | change | source |
| --- | --- | --- |
| The pelvis travelled as a rigid block: no rotation, no drop, no side shift | walk and run carry the gait determinants: pelvic rotation ±4° (run ±6°), pelvic list ±4° (swing hip drops in single support), lateral shift over the stance foot 2.0 cm (run 1.0 cm) | Saunders, Inman & Eberhart, *J Bone Joint Surg* 35-A (1953), the six determinants of gait |
| Flat feet planted and lifted like stamps | heel strike rolling down about the heel (10° toes up), flat foot, heel rise about the ball to 22° at toe-off (run 8° / 28°); the source holds a foot still only while flat, so contact slip stays 0.0 mm | Perry & Burnfield, *Gait Analysis* (2010), ankle rockers |
| The arms swung a quarter cycle late (a sine against the legs' cosine) | each arm swings with the opposite leg, further forward than back; the elbow bends as the arm comes forward; the thorax turns against the pelvis (4.5°, run 8°); the head keeps facing ahead | Perry & Burnfield; Collins et al., *Proc R Soc B* 276 (2009), arm swing |
| The pelvis dipped 9 cm in double support (knees bent, a crouching walk) | the flat foot passes under the hip at 25 % of the walk cycle, so the leading heel and the trailing toe are equally far from it: 2.7 cm of vertical travel, in the range of normal walking; the run rides higher with less tuck | inverted-pendulum walking, Kuo, *Science* 309 (2005) |
| Walk and run were swapped at 1.28 m/s with a crossfade: two cycles of different length crossfaded scissor the legs, and the run played in slow motion just above the switch | an AnimationTree blends idle, walk and run by floor speed (walk→run over 1.3–1.9 m/s, around the Froude 0.5 walk-run change of 1.5 m/s at 0.50 g) with one shared gait phase that advances by distance over the blended stride, so the feet of both cycles strike together | the dynamic similarity of gaits, Alexander, *Physiol Rev* 69 (1989); Kram, Domingo & Ferris, *J Exp Biol* 200 (1997) for reduced gravity |
| The body stayed bolt upright while speeding up, braking and turning | the model leans about its soles into its horizontal acceleration, tan θ = a / g with g the deck's support load, × 0.7, at most 12°, smoothed over 0.15 s: at 0.5 g the same push leans twice as far as on Earth, which is physics the visitor can see | |

The values are PROTOTYPE display values (`GAIT` in `src/wayfarer/human_system.py`, `[locomotion]` in `data/characters.toml`),
within normal adult ranges, not motion capture. The EVA suit keeps the plain clip player; its one walk pose for the suit fit uses
the new walk.

### Longer steps, planted feet, a head that looks

The clips are timed for 0.3 to 0.65 g: slower and longer steps than on Earth (walk 96, run 128 steps/min) and a softer landing. On top of
them `WfBodyMotion` (`scripts/characters/body_motion.gd`, one SkeletonModifier3D on the character's skeleton) adds what depends on the moment:

- **Look.** The head, neck and chest turn toward where the player looks, the head first.
- **Feet.** Standing still or turning on the spot, each foot holds its place on the deck (two-bone leg IK, the pelvis lowering to reach)
  and steps only when the body has turned or moved too far from it. A walk starts from the gait phase nearest to standing.
- **Hands.** The climb and pull clips follow the rungs passed, not time, with the fingers closed.
- **Free fall.** The body tucks, pushes off, drifts and catches (`weightless`), and the limbs trail behind accelerations with a damped spring;
  the spacewalk suit uses the same reaction to its thrusters.

The motion is authored, not recorded: a CC0 motion library (Quaternius UAL) can still replace the clips through the existing solver, but its
archive must be downloaded by hand (docs/CHARACTERS.md, Dependencies).

## Worker shift: from spin gravity into free fall (WF-6, #90)

The default ring A start is also a generic worker's shift route (`scripts/excursion/worker.gd`, `WfWorker`; any of the twelve, no named
crew). The goal panel names the next step and what the body feels there; the checklist (desktop) and the page record
(`wayfarerWalk.worker`) list seven steps: climb the crew tube, cross the transfer drum, reach the trunk, let go, catch a handhold,
recover onto the rail, check in at the work station. Everything is the walk's existing physics; SIMULATION_ONLY.

- **Apparent gravity.** The panel shows the field at rest at the body (`WfFrameField`, ω²r in the ring frame, the ship's acceleration
  in the SHIP frame) with the radius and the spin, and, while the body moves in the ring frame, the Coriolis part (2ω×v; about 0.04 g
  on the ladder at 0.5 m/s). Climbing the 28 m tube takes it from 0.50 g at the deck through 0.25 g half way to about 0.03 g in the
  synchronized drum; the despun drum and the trunk are free fall. The measured profile (per metre of radius) is kept for the shift.
- **Let go** (Space; touch button "Let go" on the trunk's line, inside Wayfarer, drive off, no operating change running). A push
  through the centre of mass along the view, 0.4 m/s (PROTOTYPE; DYN-024's 1.0 m/s test push is not a habit in a 1.6 m bore), plus
  the line speed. From then on `WfCrewBody` is a free body in the SHIP frame: no field, no input changes its motion (the move keys
  say so), the trunk wall and the three pressure-hatch frames (r 0.55–0.80 m, now in the rig's `stages.trunk.hatch_frames`) stop it.
  The view keeps the trunk's reference; the body model shows the free body's own attitude.
- **Catch** (E; touch "Catch rail"): the nearest of the trunk's marked handholds (rig `stages.trunk.handholds`, the handrails and
  the refuge and storeroom port rails) within reach (0.75 m) closes the hand: the grip joint stops the body and the hand takes m·v
  (30 N·s at 0.4 m/s). Holding, Space pushes off again.
- **Recover** (E holding a rail; touch "Back to the rail"): the hands draw the body onto the trunk's line at the line's pace, as from
  the ladder foot, and hand over hand resumes.
- **The way.** On the deck the tour's marker leads round the ring to the landing room's ladder (`deck_way.gd`), and says when the place is
  behind the visitor. The other two ladders of each ring carry a "Hatch shut" plate: only the landing sector has a crew tube.
- **Work station** (PROTOTYPE placement): a panel with a screen, a lamp and hand loops beside the storeroom port (`Crew_Store_Port`, its two
  port rails are the holds). Hand over hand, the figure stops there by itself.
  Used only while holding on (stopped on the rail, or gripping a rail within 0.6 m): in free fall a press would push the worker away.
  Its check-in shows the ship time, the mode, the rings' rpm, both drums and the worker's measured gravity profile.
- **Ending** (`ending.gd`, the habitat tour has the same): once the visitor stands still after the last step, the view draws back from the
  rings to the whole ship and a card offers what is next (the inspection or the spacewalk, the helm). Ops or the first step leads back.
- **Continuity.** The steps, the profile and the last catch live in the session (`WfSession.worker`, kept in the page's session
  store), so Outside and back, or a reload, resume them; the rings' phase on the ring start is the session clock times their rate, so
  the spin outside continues across a switch. The walk itself restarts at the ring A landing.

**Check** `-- --check-worker` (`check_worker.gd`, WF_GODOT_WORKER, runtime-export check `worker`, and on the web package natively in
`web_play.build`): the whole route through the touch actions (the buttons' InputEventAction, the stick's virtual hold) and the desktop
keys bound to them: the deck at 0.50 g, the climb with a Coriolis push, the profile equal to ω²r/g₀ within 2 %, the trunk in free
fall, a let-go at 0.40 m/s that keeps its velocity for a second (no field, the move keys add nothing), the catch to rest, a second
push and catch, the recovery onto the line within 0.05 m, the work station, the session holding the steps and a fresh worker
resuming them, the rings' phase on the session clock, and no step moving the body beyond its own velocity.


## Inspection by suit and drone (WF-7, #91)

After the shift check-in, the work station offers one inspection task outside (`scripts/inspection.gd`, `WfInspection`), carried by
the ship session (`WfSession.inspection`, kept in the page's session store) across the walk and EVA Operations. Nine steps, each
stamped with the one session clock: select, suit up, go outside, reach the handrail anchor, hand control to the drone, observe, take
control back, recover the drone, re-enter. SIMULATION_ONLY (FLIGHT_EVA is HOLD, 45 O-07); the task, the suit-up point and the finding
are PROTOTYPE. A shift saved before the handrail step existed keeps its place: a later step on record counts the earlier ones as done.

- **Target.** Panel fixture 25 of the Bow Shield, seen from behind, on the export node `Brow_Panel_Fixtures_02`. `eva_ops.py` picks the
  fixture and a clear way of 74 m to it behind the shield (package `brow_inspection`, `data/eva_ops.toml`); the drone holds 1.6 m aft of
  it. The shield's rim and truss hide about a third of the set from outside, which is why the look is from behind.
- **Walk.** Use at the work station after check-in selects it ("Use · select inspection"). The suit rack is the trunk's EVA airlock
  connector (`Crew_Connector_Airlock_EVA`, yellow tag), worked held on the rail at the trunk's forward node, within 3.5 m of it along
  the trunk (PROTOTYPE): Use suits up, Use again goes outside.
- **Outside.** EVA Operations opens at the hatch hold (rail anchor ANC_AFT_03) with the drone docked on the suit; the card names the next
  step, the controls that do it and the target's range. The rail comes first: Along the rail (or the stick) takes the suit hand over hand
  to anchor 8 (ANC_AFT_04), prone with the chest to the hull, where the docking approach on the back is clear. Drone hands the stick over,
  Undock releases it, Fly there sends it along the clear way, and any stick input takes over. On arrival the view changes to the drone's
  own camera. Use observes within 2.5 m and 20°. Only the selected fixture counts; the result names it by manifest component ID, the
  range, the angle off the nose, the ship time and a visual finding. Astronaut takes control back, Dock sends the drone home on its
  docking autopilot, and Inside re-enters; re-entry counts with the drone docked by its flight and the astronaut holding the hatch. The
  drone gas used is counted.
- **Interrupted.** Going inside or reloading keeps where suit and drone are, the hold and the gas; the recovery goes on from there. A
  training reset puts the drone back on the suit, which does not count as a recovery.
- **Back in.** The walk opens at the trunk's forward node by the EVA airlock (COAST, rings phased by the session clock), the suit comes
  off, and the work station's Use shows the inspection log with the clock times out and in. A reload keeps all of it.
- **Limits.** The passage from the trunk's EVA connector to the hatch hold outside is not modelled. One inspection per session; no fleet, no adopted drone counts.

**Check** `-- --check-inspection` (`check_inspection.gd`, WF_GODOT_INSPECTION, runtime-export check `inspection`, and natively on the
web package in `web_play.build`): starts at the work station (the route itself is the worker check's), presses each step's touch button
after finding it in the scene's touch controls (some steps by the desktop key), takes the rail by touch
and by key, sends the drone to the fixture through its own thrusters and gas, takes over by the stick on the way, goes inside and back out
during the recovery, and asserts the selected fixture is the one observed and named by its component ID, the nine steps are in order
on a clock that never runs back, the drone touched nothing, used gas and docked again, the astronaut kept hold of the rail, the result survives the
session store's JSON round trip, and the work station shows it after re-entry.

## Explore Exterior: magnetic boots in drift

- **Start.** `#exterior-walkway` (`-- --walkway`) starts on the **magnetic walkway** (below) in DRIFT (no field at all): standing, both boots attached, the
  drone docked, the tether clipped to rail anchor ANC_AFT_00. The default `#exterior` is the flight round the ship
  ([EVA_OPERATIONS.md](EVA_OPERATIONS.md), owner 2026-12-23). `#exterior-hatch` (`-- --hatch`, the EVA check) is the old start at the
  airlock hold; `#exterior-first-flight` starts the guided First Flight. Backspace resets to the start you came from.
- **Boots** (`scripts/eva/mag_boots.gd`, `WfMagBoots`; `data/eva_ops.toml [mag_boots]`). Each boot has its own state: OFF, SEEK (pad
  on, attaches when its sole is within 20 mm of the plate, closing below 0.30 m/s and within 25° of it), ATTACHED, SWING (lifted by the
  gait). The pad pull is a **bounded force**, 200 N per attached boot, added to the body like a field (`WfEvaBody`), never a joint. The
  feet's grip is that load times the sole friction 0.5, so a shear beyond it slides the boots (`slipping`), and a pull beyond it
  separates them: a boot more than 30 mm off the plate has broken away. The plate's contact takes the pull (no rebound).
- **Gait.** Driven by distance walked over the eva_mag_walk clip's stride (0.6 m), stance fraction 0.62. A boot lifts only while the
  other is attached; a stepping boot that would land off the plate stops the walk at the yellow edge. Walking speed is the clip's
  0.24 m/s. W/S walk, A/D side step, J/L turn.
- **Release.** V switches both pads off (the body keeps its velocity; with no field nothing moves it); Space releases and pushes off the
  plate with the legs (0.30 m/s, the same push as at a hold). From then on everything is the existing EVA physics: thrusters and gas,
  holds, tether, drone, rescue. V again re-arms the pads; drifting slowly back onto the plate they catch.
- **The walkway.** A ferritic steel plate bonded to the hull collar (the collar skin is not magnetic): 12.2 to 2.6 m aft of the EVA hatch, 12.8–24° round
  the hull from the rail line, 3 mm. It clears the airlock fitting, ends before the hardened frame at the hatch and lies outside every
  keep-out (`tests/test_eva_ops.py MagneticWalkway`). The runtime draws it (grey plate, yellow edge band); it is not in the engineering model.
- **Suit clips** (`eva_suit.py`, `[mag_gait]` in `data/eva_suit.toml`): eva_mag_stand, eva_mag_walk (root motion, 0.24 m/s, 0.30 m
  steps, 45 mm lift), eva_mag_attach, eva_mag_release, eva_float. Pressure coverage and suit mobility pass for all of them
  (`workflow.py eva`: largest knee angle 54.6° in the walk against the 105° limit). On the walkway the suit plays stand or walk at
  floor speed / clip speed, attach and release once at each boot event, and floats otherwise.
  The drone glTF is exported docked in the suit frame; the runtime undoes that pose so the docked drone sits on the suit's back.

| `[mag_boots]` (PROTOTYPE) | value |
| --- | --- |
| attach force per boot | 200 N |
| sole friction | 0.5 (holds up to 0.116 g of shear on the suit with the drone docked) |
| capture gap / speed / angle | 20 mm / 0.30 m/s / 25° |
| break-away gap | 30 mm |

**Checks** (`eva_check.gd`, 10 added to the 34; 44 of 44 PASS on 2026-11-08): attached at the start in drift; holds 3 s with no
gas and no rotation (the uprighting moment follows the plate's smooth normal, not the faceted hull contact); walks 0.24 m/s with at least one boot down and 7 lifts in 8 s, no gas; stops at the walkway's edge 0.24 m short of its end; the
suit's own up-thrust (about 6 N) leaves both boots on; half the friction limit moves the body 0 m, twice the limit slides it 0.79 m;
V releases and the body then flies away on thrust; Space pushes off at 0.300 m/s with the tether still clipped; drifting back at
0.08 m/s the boots catch and stop it; on the bare collar beside the plate nothing attaches.

## The map

One map serves the walk, the spacewalk and the helm (`scripts/ship_map/`, `excursion/ship_map.gd`): the whole ship as a see-through hologram from
the exterior's ship solids (`ship_hologram.gd`), with both rings, crew tubes, trunk, helm and suit room in their own colours, and you on it.

- **Small map.** It stands in the corner in all three (`corner_map.gd`) with the key that opens it and the Controls button under it. On a phone a
  tap on it opens the map. It is drawn eight times a second. The trainings keep their ring map (`map.gd`), which shows their readings.
- **While flying.** At the helm the corner holds two maps side by side (`flight/flight_corner.gd`): the solar map, and smaller beside it the
  ship as it stands in space (`ship_stance.gd`). Both are seen from the same side, so the ship points the way its arrow points on the map. A ring is the
  plane of the planets' orbits, the line up from it points north of that plane (the charts' convention, since space has no up), and the Sun and
  the goal stand where they are on the ship's sky. One line says what the bow or the engine points at (`heading.gd`). The solar map opens the chart
  table, the ship opens the map of the ship.
- **Open map.** Ship, Habitat, Ring A, Ring B or You choose what it shows (`ship_view.gd`), one more button the side it is seen from: slanted, from
  the side, from above, from the bow. Drag turns it, wheel or pinch zooms. The body stands still meanwhile and the ship's clock runs on.
- **Places.** `ship_places.gd` lists every place inside and outside; names appear as the zoom makes room for them.
- **The way there.** A tap on a place shows the way from the body and its length, also across the hull: the metres to the suits, then those in
  flight (`ship_plan.gd`). "Take me there" keeps the place in the session (`map_goal.gd`). The walk leads along decks, ladder, tube and trunk to the
  suit room (`walk_goal.gd`), the spacewalk from the hatch to the flight backpack and on to the stop, or back to the hatch and in
  through the airlock (`flight_goal.gd`, `way_in.gd`). The helm hands the way over to the walk. N puts it away.
- **What a scene adds** is one guide (`map_guide_walk.gd`, `map_guide_flight.gd`, `map_guide_helm.gd`): where you are, the stops, the way.

## Controls and conflicts (WfInput)

The keys below are the **suggested** inputs (CTRL-001, docs/MODEL.md "Player controls"): a first visit starts with them and names
them; the Controls menu changes any key or runs the step-by-step setup again.

| context | key | action | note |
| --- | --- | --- | --- |
| excursion | W/A/S/D | walk (camera-relative, *setup*) (camera-relative) | `player.move_*` |
| excursion | Shift | run (*setup*) | `exc.run`, held, pad L3; touch: the stick at its rim |
| excursion | Space | jump (*setup*) | `exc.jump`, pad RB: pad A is `ui.confirm`; touch: Jump button |
| everywhere | M | the map | `exc.map`; the spacewalk and the helm share it |
| everywhere | C / E / N / 7 | camera, use, next place, pointer on or off | `exc.view`, `exc.use`, `exc.next`, `exc.guide`, shared like M |
| excursion | R | training reset | `exc.reset` |
| evaops | W/A/S/D | walk on the boots, thrust when flying | `evaops.fwd/back/left/right` share the excursion moves |
| evaops | J / L | turn on the walkway, yaw when flying (*setup*) | `evaops.yaw_left/right` |
| evaops | V | magnetic boots on / off (*setup*) | `evaops.boots`, new; V was free |
| evaops | Space | push off a hold, or off the walkway | `evaops.push`, one key for both |
| evaops | Backspace | training reset, or the First Flight stage again | R is "thrust up" in EVA, and F5 reloads a browser page |

Controls (the bottom-left button or F10) changes every row. E stays Use in both scenes.

## Web package

`workflow.py play-characters --out DIR` builds the player (character loop without the in-vehicle fit) and the Y155 instructor suit and
drone (suit build, drone, system, glTF export) from a clean checkout; `workflow.py web --characters DIR` copies them into the play
package's `generated/characters/`. CI runs both (`.github/workflows/web-explorer.yml`), and the web build runs the locomotion,
excursion and EVA checks natively on the same package before exporting Web. `tools/web_check.py` checks in the browser that each
experience starts where it should with its model loaded, that W walks (with the walk clip), that Space jumps and lands, and that the
boots walk, release and hand over to thrust.

## Open

- Every value in both tables, the walkway and the boot pad are PROTOTYPE: no owner row defines crew locomotion speeds, suit boots or
  a magnetic walkway. FLIGHT_EVA HOLD.
- The LOCO-003 gait and lean values (above) await the owner's hands-on review.
- Foot placement while walking: the stance follows the clip, not the surface, so a foot on a facet edge can
  float up to the 8 mm chord sag of the 64-sided colliders.
- The suit has no run or jump of its own (it uses the unsuited shared actions under the burn presets); a suited hop needs suit mobility data.
- Touch controls for Explore Exterior.
