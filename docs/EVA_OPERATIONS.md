# EVA Operations (EVA-OPS-001)

A playable, physics-based training experience in the interactive Wayfarer. The player flies the canonical suited astronaut
(WAYFARER_EVA_Y155) and the companion drone (WAYFARER_EVA_DRONE) outside the hull. Both exist the whole time, both keep moving under
physics while the other is controlled, and switching control resets nothing. It is a **TRAINING SIMULATION**: FLIGHT_EVA stays HOLD
(S&E 45 O-07), every hold is SIMULATION_ONLY, and nothing here is a flight procedure.

- Scene: `godot/scenes/eva_ops.tscn` (`godot/scripts/eva/`). On the website it is **Explore Exterior** (`/exterior/`, Start opens the
  shared Godot page with `#exterior`; the older `#eva` still works); from the walk **F9** opens it, natively `godot --path godot -- --eva`.
  **F8** goes inside to the walk (Explore Interior); the page's title, Exit link and hash follow the scene (`godot/scripts/web_page.gd`).
  It starts the flight round the ship with the backpack on (owner 2026-12-23); `#exterior-walkway` (`-- --walkway`) starts standing on the
  magnetic training walkway (LOCO-002, [LOCOMOTION.md](LOCOMOTION.md)); `#exterior-hatch` (`-- --hatch`)
  starts in free exploration at the hatch, **F4** (or `#exterior-first-flight`) starts the guided First Flight.
- Package: `data/simulations/wf_eva_ops.json` (contract `wf_eva_ops v1`), written by `src/wayfarer/eva_ops.py` from the canonical EVA
  system (`data/eva_suit.toml`, `data/eva_drone.toml`, `validation/eva_system.py` and its `runtime_layout`), the Bow Shield
  (`forward_shield.py`), the training route (`eva_route.py`), the rig (`wf_sim_rig.json`) and the operations choices in
  `data/eva_ops.toml` (all PROTOTYPE). Godot computes no spacecraft geometry and no nozzle layout.

## Bodies, frames and thrusters

- **Frame.** The ship frame of the rig (`dynamics`, `WfFrameField` SHIP): weightless with the drive off (DRIFT, rig mode EVA, 0 g), or
  the burn presets, which are training only: **BURN_HP** at the rig's HIGH_POWER demonstration bound (1.5 g) and **BURNBROW_11** at
  1.1 g. Under a burn the astronaut stands on the Bow Shield's ram face. Cold gas cannot lift the pair: about 1900 N of weight against about
  18 N of thrust.
- **Bodies.** Each body is a `WfEvaBody` (a `WfFreeBody`: Jolt for contact only, no gravity, no damping). The origin sits at the mass
  centre. Mass is the dry mass plus the gas carried. The inertia tensor comes from `eva_system.drone_inertia` for the drone and a box
  estimate for the suit (PROTOTYPE). Rotation integrates Euler's equations with the gyroscopic term.
- **Nozzles.** The built layout comes from the canonical system check (`references/p1_eva_system.json` `runtime_layout`, Blender to
  Godot axes `(x, z, −y)`). There are four configurations:

  | Configuration | Nozzles | Used when |
  | --- | --- | --- |
  | `drone_free` | 26 × 4 N | the drone flies alone |
  | `drone_near_suit` | 22 × 4 N | the four ventral nozzles are inhibited within 1.5 m of the suit |
  | `docked` | the live drone set, about the pair's mass centre | the drone is on the suit's back; the suit reserve is isolated |
  | `suit_reserve` | 16 × 8 N | the astronaut alone |

- **Allocation.** Per signed pure axis, `eva_ops.py` solves the duty cycles with the canonical NNLS (`eva_system.nnls`). Godot mixes
  them linearly. When any duty would pass 1, all duties scale down together. Failed valves are forced shut. The body receives the
  wrench the duties actually produce, never the one commanded.
- **Gas.** Each step draws ṁ = Σ Fᵢ / ve (ve = Isp·g₀ = 637 m/s cold, 1,912 m/s from the backpack in easy flight) from the body's feeds. A body
  short of gas gets the scaled-down wrench, never a refill. Canted nozzles waste part of every pulse. The drone's free-flight set turns about 0.67 of its valve thrust
  into net force, and delta-v planning uses that figure.
- **Easy and real flight** (`eva_easy_flight.gd`, `data/eva_ops.toml [easy_flight]`, PROTOTYPE). M goes round three ways to fly. Forward is
  the middle of the picture in all of them, for the astronaut and for the drone in each of its cameras.
  - **Easy**, on at the start: the stick asks for a speed, up to 2 m/s for the astronaut and 1 m/s for the drone. Without the stick the
    thrusters brake; from 2 m/s that takes about 2.5 s and 2 m. After a push-off you coast until you steer. The top speed is at most 12 % of the
    speed change left in the tanks, so it falls as they empty. Near a surface the
    astronaut slows down in time and glides along it (`nearing_m_s2`, `nearing_s`); at 0.1 m/s rails and surfaces stay in reach.
    The turn stick turns the picture at once, up to 70°/s and slower on a narrow upright screen (`WfStickView`); body and drone follow it on
    their thrusters at up to 40°/s, and stand still against a part of the ship. While the picture turns, the flight follows it with less
    thrust (`thrust_share_while_turning`): turning at full speed costs as much nitrogen as stopping. Nothing but the visitor turns the picture.
  - **Real** (ASSISTED): the thrusters as published. Nothing brakes by itself; held, B stops 2.2 m/s in about 25 s. The flight software adds
    rate damping, attitude hold, brake and position hold.
  - **By hand** (MANUAL): the keys are direct thrust and torque.

  Science Baseline: the backpack's thrusters give this suit about 0.09 m/s². Assumed for easy flight only: thrusters up to twelve times as
  strong (`thruster_strength`), and the backpack heats its nitrogen, which leaves three times as fast (`heated_exhaust_times_rated`,
  technology register FT-19): the same speed change takes a third of the gas, 70 m/s from full tanks instead of 23 m/s. Travel assist flies
  on heated gas too while easy flight is chosen. All ways fire the same valves; nothing is damped unless gas is spent to damp it.
  Thrusters that push against the ship without moving the astronaut close after `in_vain_s` and try again after `rest_s`, or at once
  when the stick asks for another way: held against the hull, forward used to empty the tanks within a minute.
- **What shows the flight** (display only, PROTOTYPE; it reads the simulation and changes nothing in it).
  - `eva_jets.gd` draws the gas at every valve that is open now, as strongly as it blows, on the nozzles of the configuration that flies
    (`eva_body_jets.gd` for the astronaut and the drone). So forward shows jets to the rear, braking shows them ahead, and coasting shows
    none. Other craft use the same class: `lay_out(places, exhausts)` once, then `open[nozzle]` from 0 to 1 every step. Assumed for the eye:
    a real cold-gas jet in a vacuum is hardly visible; here it is drawn as sunlit nitrogen frost, and gentle pushes are drawn stronger than
    they are.
  - `eva_drift_frost.gd` draws flecks of frost that hang still beside the ship, as Apollo and Shuttle crews saw them round their craft. They pass
    as short streaks while the astronaut or the drone moves, coasting included, and fade at rest. How many there are is assumed.
  - The camera falls up to 0.8 m behind a push and comes nearer while braking (`WfEvaEye.gives_way`). With reduced motion neither this nor the
    frost is shown.
- **Contact.** The colliders come from the package, never from the visual mesh:
  - the whole hull body, the Bow Shield's front, aft face and rim, its 412 truss members (as capsules) and the Dust Lance;
  - every tank, radiator blade, ring, engine, shield and main structural member as a capsule, disc, torus or box from the shared
    formulas (`eva_ship.py`, package `ship.solids`, drawn into contact by `eva_solids.gd`); the ring solids turn with the session clock;
  - the airlock fitting, the rail, the station rack and the work site's fixtures.

  `eva_contact_feel.gd` tells what the astronaut touched and how fast, pushes the camera a little (not with reduced motion) and lets arms and
  legs swing on. It changes nothing in the contact.

  Standing exists only when the apparent acceleration presses the body into a surface. Walking is a friction-limited foot force, not
  a set speed. A hand grip holds the body to the ship. The tether is an inextensible line that removes the outward velocity at full
  length.

## Nitrogen

There are six separate inventories, each a `WfN2Tank` with a ledger: contents plus gas used minus reset gas equals the first fill.

| Inventory | Contents |
| --- | --- |
| Suit reserve | 0.695 kg (0.625 kg usable, feed 1.2 MPa) |
| Drone | 1.561 kg in two COPVs (1.405 kg usable) |
| RC-1 cartridges | 0.507 kg usable each; four in the station rack |
| Flight backpack | 11.8 kg in two bottles (10.6 kg usable) |
| Refill drone's load | a full pair of backpack bottles, and its own flight bottle of 2.5 kg |
| Station | exchanges the drone's used bottles for full ones; how much nitrogen the ship can spare is OPEN |

- **Status.** LOW PROPELLANT means that less gas is left than 1.25 times what the way back to the hatch takes (`[rules] return_margin`).
  The HUD shows NOMINAL, LOW PROPELLANT, RESERVE ONLY (the drone is away), EMERGENCY ONLY (at or below the 30 % emergency
  floor; the thrusters stay live) and MANEUVERING UNAVAILABLE. Below the readout it shows Δv and both inventories side by side.
- **Docked.** The pair flies on the drone's gas through the dock line. The suit reserve stays isolated, as in the canonical system.
  Docking creates no gas.
- **RC-1 cartridge** (PROTOTYPE accessory, `data/eva_ops.toml [cartridge]`): a shortened drone COPV on a keel adapter.
  - It seats in the suit's empty dock channel on the canonical latch bolts and probe.
  - It feeds the suit's thrusters through a 1.4 MPa regulator, which wins over the reserve's 1.2 MPa at the check valves. The
    cartridge is spent first and the reserve last.
  - It never refills a vessel: no canonical line transfers gas between tanks.
  - Arm B grips it by its lug. The canonical suit and drone are unchanged.
- **Gauge** (`gas_gauge.gd`). While the astronaut flies, the bottles on their back stand on the screen as they are: how full, in per cent
  and kilograms, what the thrusters take at this moment in g/s, and a mark for what the way home needs. Blue turns amber below 40 % and red
  below 15 %. The bottles on the backpack itself carry the same level strip (`gas_bottle.gd`). Small touch screens show the short form.
- **Refill drone** (`refill_drone.gd`, `data/eva_ops.toml [refill]`, PROTOTYPE). With the backpack worn, Q or "Call drone" brings the
  companion drone from the station with a full pair of bottles.
  - It flies the tour's lanes on its own thrusters (`lane_flight.gd`), at the fastest cruise its nitrogen covers, first on a flight bottle
    and then on its own vessels. Time runs faster while the visitor floats and waits.
  - Beside the visitor it takes the used bottles and gives the full ones: both pairs change places, nothing is pumped, and the backpack's
    valves stay shut for 6 s. A pushed stick makes the drone wait. It takes the used pair home, where 20 s of loading make it ready again.
  - It refuses while the bottles are still full, while it is under way and during a ride. The ledger counts the nitrogen the station hands over.
- **Training.** F5 is a labelled training reset: every vessel is refilled and the rack restocked, and the ledger counts it. Stage 7 of
  First Flight vents the reserve to its emergency level and counts the vented gas as used. Operational rules (F3) allow no reset, only
  DRIFT, and keep the ram face and the keep-outs enforced.

## The drone

The drone has six modes: MANUAL, HOLD, FOLLOW (a station beside the astronaut), RETURN TO ASTRONAUT (docking), RETURN TO SHIP (the
station socket) and RESCUE.

- **Docking.** The drone flies to an approach gate 0.50 m behind the suit, then straight in. Capture requires ≤ 20 mm, ≤ 0.03 m/s and
  ≤ 2°. Capture conserves momentum and merges mass and inertia about the pair's mass centre. Release separates the pair with the
  tongue spring at 0.05 m/s.
- **Manipulators.** The arms deploy in 2 s. The arm B gripper picks up, carries, releases and re-grips a cartridge, which keeps the
  drone's velocity when released.
- **Transit.** Transits fly at the economy speed of 0.3 m/s. The drone never builds more speed than its gas can take off twice, with
  the nozzle losses included. A ray look-ahead puts in a detour waypoint before the Bow Shield, the truss or the hull.
- **Rescue state machine.** The astronaut presses Q to request it. The drone then:
  1. Checks its gas, the cartridges and the astronaut's speed.
  2. Chooses one of two plans:
     - **FETCH**: fly to the station, acquire an RC-1 with arm B, carry it to the astronaut and seat it in the empty channel.
     - **SHARE**: dock, so the pair flies on the drone's gas.

  The rescue succeeds only when the astronaut's available Δv has actually risen. Failure cases, each with its reason:
  - the drone is docked;
  - more than three valves have failed;
  - the astronaut moves faster than 0.8 m/s;
  - the station is empty and the drone's gas is too low to share;
  - the gas check fails;
  - the route is obstructed for 45 s;
  - the drone's gas runs out on the way.

  The fetch slows to an economy cruise (down to 0.15 m/s) until it needs at most half the gas left, so the drone can still dock.

## Transport drone

An open platform that carries the astronaut to a place outside the ship (`data/eva_ops.toml [transport]`, PROTOTYPE, SIMULATION_ONLY; no
IGNITION owner row defines it). The map's button "Ride the transport drone" (`ride_to`) or the "Call transport drone" key calls it; the key
goes to the next stop.

- **Science Baseline.** Cold-gas thrusters, and foot restraints like those that held astronauts on the Shuttle's and the ISS's robot arms.
  The deck is 3.4 × 1.7 m, 650 kg dry with 192 kg of nitrogen; 24 thrusters of 200 N give the loaded drone about 0.6 m/s². The masses are estimates.
- **The ride** (`transport_drone.gd`). It leaves its cradle on the oxygen and helium-3 tank 16 m forward of the hatch, comes under the
  boots, locks them and flies at up to 4 m/s, then lets go, backs off and waits; with little nitrogen left it goes home and fills up. A push
  on the stick calls it off before the boots lock; during the ride the same key stops it where it is. Time runs ×8 while it comes, ×3 on the ride.
- **Ways** (`transport_lanes.gd`, `eva_tour.transport_ways`). The tour's lanes, joined to its own way between the tanks. A ball of 2.1 m
  round drone and rider keeps clear in every attitude; bends become curves that are tested the same way. It passes the free astronaut at 3.4 m.
- **Flight** (`transport_flight.gd`). One mass held on its curve, no faster than 60 % of its thrust can bend or stop it. Every change of
  speed, course and attitude burns its nitrogen. A ride is flown ahead in 0.1 s steps first and refused unless 1.2 times its nitrogen, with the way home, is on board.
- **With the refill drone.** A call never waits for it to fly home. One on its way to the astronaut turns back and brings full bottles to where
  the ride ends; only a change of bottles that has begun is finished first.
- **Refusals.** While the ship thrusts, inside the airlock, during a task, while the companion drone is out, and where it does not fit. The map
  then stays open and keeps the reason over the button.
- **For repairs, later.** The bed behind the rider (1.7 × 2.0 m, 400 kg, four latches) is empty: no repair part or mission exists yet, and
  the flight does not count a load there.

## The flight round the ship

The default start (`#exterior`; `eva_tour.gd`, SIMULATION_ONLY, PROTOTYPE): ten stops round the whole ship, from the tanks to the Bow
Shield, the docking port, the rings, the radiators, the engines, the Stern Shield and back to the hatch. Any order counts, a stop counts
within 9 m, and the player may fly anywhere.

- **At a stop.** Each stop's place (`at`) and view (`look`) are set by hand in `data/eva_ops.toml [[tour.stop]]`. The astronaut arrives,
  turns until the part fills the picture and holds; a card names the part in one line and offers the next stop. The same ten views as
  still pictures: `res://scenes/eva_ops.tscn -- --stop-stills=<dir>` (a display that renders).
- **Light.** The backpack carries two work lights on its front corners. The engine armour still glows from the last burn, dimmed
  (`engine_glow.gd`, places and colours from the package's `engines`). The sun casts shadows within 45 m of the camera.
  The outside is lit from starboard, the hatch's side (`_light_on_the_hatch_side`, the hero look mirrored, with a stronger fill for the
  rings and radiators), so a spacewalk begins in sunlight. This light is chosen for the picture and does not follow the drawn Sun.
- **Flight backpack** (`data/eva_ops.toml [backpack]`, `eva_backpack.gd`). An MMU-class unit worn instead of the docked drone, put on and
  back at the station rack. Science Baseline: NASA's Manned Maneuvering Unit of 1984, 148 kg loaded, 11.8 kg of nitrogen, 24 thrusters of
  7.5 N. With this suit it gives 23.2 m/s (`dv_m_s`); the test compares the same formula with NASA's published figure for a 340 kg
  shuttle astronaut. Worn, only its own gas flows, the suit reserve stays isolated and the drone waits at the station. No IGNITION owner
  row defines it.
- **Ways.** `eva_tour.py` builds flight lanes round the ship that keep 2.5 m from every solid, 4 m from the radiators and 6 m from the
  turning rings, and the package carries them as a graph. The runtime takes the shortest way through it and straightens it with one
  tube test per stretch (`eva_flight_tube.gd`, #354): the room a sphere needs along the way, against the same solids as the body's contacts.
- **Travel assist** (`fly()`) sets off at once on the backpack's own thrusters at 0.3, 0.5 or 1.0 m/s, turning to the way as it goes, brakes
  into corners and stops at the hoop. It refuses a way the gas cannot cover. Any stick input hands the controls back. Time ×8 is on by itself on long stretches and speeds up a steady coast only; the flight is the same physics at 1/30 s steps and returns to ×1 before the stop.
- **Pointer and map.** The stops' hoops carry no words: a blue mark names the one looked at (`docs/WOS.md`, "What can be used"). A marker at the next waypoint shows name, distance, time and nitrogen, and a second marker shows where you drift.
  The map is the one of every experience ([LOCOMOTION.md](LOCOMOTION.md#the-map)); it opens and closes with one key or button and the
  simulation runs on, with the readings and pointers hidden. A place picked in the walk goes on here: the go key puts the flight backpack
  on at the station, then flies there. A place inside leads back to the hatch and in.

At 0.5 m/s the assisted round trip is about 1,060 m, 38 minutes of simulated time and 9.4 kg of the 10.6 kg of usable nitrogen on cold
gas, about a third of that in easy flight.

## Where a spacewalk starts, and the work site

The hardened bracing frame crosses about 1 m above the EVA hatch, too low to stand there. Every start and return therefore uses the rail
anchor 3.25 m forward of the hatch (`[exit]`, ANC_AFT_03), and the magnetic walkway lies aft of the frame. The tanks also stand between
the hatch and the Bow Shield, so First Flight works at a training site of eight fixtures on propellant tank `Fuel_Tank_I1_D2` beside the
hatch (`[work_site]`, PROTOTYPE, drawn by the runtime only).

The suit-and-drone inspection looks at the ship's real panel fixture 25 (`Brow_Panel_Fixtures_02`). `eva_ops.py` finds a way for the
drone round the tanks and behind the shield (`[brow_inspection]`, package `brow_inspection`): six points, 74 m, checked against every
solid. `eva_drone_way.gd` joins it, flies its long stretches at 1.0 m/s and its corners at 0.35 m/s, and leaves it near the goal; the same
way serves the return. The package also carries the hand-over-hand pace (`[rules] rail_pace_m_s`). The package depends on the suit's and
drone's thruster layout, so rerun `eva_ops.py` after either changes.

**Hand over hand** (`eva_rail_grip.gd`). Held on the rail, the stick or Along the rail swings the body prone and moves it along the rail.
The physics body takes that pose, so the docked drone and its docking approach follow. Letting go swings it upright first. A strut of the
forward frame crosses the rail near x 108 m and stops the hands there; the way back stays free. The speed shown on the rail is the hands'.

**Through the airlock (#243).** In the walk, Use at the forward end of the trunk opens the inner hatch and Use in the chamber puts the suit
on; the spacewalk then starts inside (`airlock/airlock_passage.gd`, start kind `AIRLOCK`), clipped on, with the drone in its socket at the
station. One button at a time leads on: Depressurise, Open hatch, Along the rail. One handrail runs from the chamber over the hatch rim into
the rail outside (package `passage`, `airlock/hand_path.gd`), so the hands never let go. At the station X takes the drone and stows it again;
the hatch is too narrow with it on the back. Back inside, Shut hatch also lets the air in, and Suit off leads into the trunk.

- `airlock/airlock_cycle.gd` holds the interlocks: never both hatches open, the outer one only in vacuum, the inner one only at cabin
  pressure. Every step can be cancelled. A tow or a coming burn holds the suit-up, the depressurising and the outer hatch, never the way in.
- A checkpoint is set at cabin pressure and in vacuum. A reload in the same tab goes on at the same place on the rail, with the same pressure.
- Motion cues: hands on the rail, wall tags that stream while air moves and hang still in vacuum (calm with reduced motion), a gauge, the rim
  light of each hatch and a line of text for every state.
- **One press in** (`ship_map/way_in.gd`). With a place inside picked on the map, "Go inside" within 6 m of the hatch brings the astronaut in the
  way they came out: to the rail, backpack into its frame, drone into its socket, hand over hand into the airlock, hatch, air, suit room, out of
  the suit. About a minute and a half; Stop hands it back at any point. F8 away from the hatch stays the instant shortcut.
- The direct starts (Explore Exterior, the walkway, the hatch, F9) keep the solid fitting until that press opens the hatch for them.
- All of it is PROTOTYPE and SIMULATION_ONLY. The 12 s cycle is a training pace. The SP-11 lock's size, doors and cycle stay OPEN, and the
  chamber is drawn by the runtime, not built in the vehicle.
- Check: `scenes/excursion.tscn -- --check-airlock --without-suit-room --tour` (`check_airlock.gd`, `WF_GODOT_AIRLOCK`).

**Through the suit room (#381, in the ship since #397).** The visit leads through a drum beside the airlock, 2.70 m
across and 2.30 m high, with six suits in a circle (`lab/studies/suit-room/REPORT.md`). Use at the forward end of the trunk opens a passage
round the frame into the room; Use at a suit opens its back and the visitor climbs in; three checks follow (back shut, oxygen flows, suit
stays tight); then the suit floats soles first through a second passage into the airlock, and the pressure cycle above goes on unchanged.
Every way back in, also from the direct starts, ends in the room, out of the suit.

- Numbers and poses: `data/suit_room.toml`. `src/wayfarer/suit_room.py` works out the ways and writes `data/simulations/wf_suit_room.json`;
  rerun it after `eva_ops.py` moves the airlock or the suit's envelopes change.
- Parts: `airlock/suit_room.gd` (the drum), `side_door_chamber.gd` (the airlock with its door on the side), `hanging_suit.gd` (one suit, joined
  and shared by the six stands), `suit_checks.gd` (the console), `excursion/suit_room_visit.gd` (the visit).
- The airlock's old hatch to the trunk stays shut as the second way out. The interlocks count the suit room's door as the inner hatch.
- All of it is PROTOTYPE and drawn by the runtime. The width of the back hatch, the doors, the strength of the drum, the equipment on its
  walls and every suit value stay OPEN, and the checks say so instead of showing figures. `--without-suit-room` opens the airlock as it was.
- Check: `scenes/excursion.tscn -- --check-suit-room --tour` (`check_suit_room.gd`, `WF_GODOT_SUIT_ROOM`).

**The suit taken apart (#394).** At the suit-up point Ops opens the suit of the spacewalk layer by layer: gas jets, backpack, outer shell, air
bladder, cooling garment, body (`scripts/suit/`). Each layer has a drawing of what it does and one of what happens without it; put together
again, its backpack stands open and Climb in suits up. Any suit stand opens it with `WfSuitView.open_over(hud, climb_in)`. The layers are
the parts of `eva_instructor.glb` sorted by their assembly (`suit_layers.gd`), so it is the same suit and no second model. The wearer's
body is not exported: the cooling garment's shape, drawn in by 5 mm, stands for it. Values that `data/eva_suit.toml` keeps OPEN read "open".

**Out of a turning ring (#382, joined to the rooms by #397).** From the hatch in ring A's roof (70.8°) to the main airlock and back while the ring
turns, and what happens to somebody who lets go. Emergency and practice only, SIMULATION_ONLY: in a real rescue the ring stops first.
`src/wayfarer/ring_crossing.py` works out the way, its clearances and the flights from the ship's own solids (`[ring_exit]` in
`data/eva_ops.toml`, package `ring_exit`); angles in the data count from the ring's own zero, the package has the ring as the ship is modelled.

- From inside (`rooms/ring_exit_room.gd`): Use at a suit in ring A's exit room climbs in, the same three checks follow, the bay's front comes down
  and latches, the air goes out and the hatch in the roof slides aside. The room is the air lock, with the interlocks of `airlock_cycle.gd`: front
  and hatch are never open together. Stop lets the air back in at any point.
- From outside: at the station beside the main airlock, "To the ring exit" goes the way back; at the open hatch "Into the ring" leads into the
  exit room, where the air comes back, the front goes up and the visitor climbs out. A tow or a coming burn holds the way out, never the way in.
- With its own menu, for the four places to let go: `#exterior-ring-exit` or `--ring-exit` (start kind `RING_EXIT`, `eva/ring_exit/`).
- The way: 3.6 m over the roof, 21 m up the forward side of the 60° spoke, one step onto a still hoop round the fluid coupling, 102 m of still
  handrail out through the 1.7 m slot between the two rings, forward outside the frame and down between the tanks to ANC_AFT_03. The body's
  middle keeps 0.80 m from everything that turns and 0.77 m from everything still; the suit is 0.43 m deep there.
- No still structure of the ship leads from the hub to the airlock: the spine lies bare only between the counter-turning rings. Both
  handrails and the hoop are therefore PROTOTYPE gear that only the runtime draws. The hatch is the ship's own (`[ring_bays]`, 1.35 m clear).
- The step: the arms take 1.0 m/s off in 1.2 s (125 N), when the spoke comes round to the handrail's foot, at most 15 s of waiting.
- What the body feels is worked out in the ring's own frame (`WfFrames`): 0.44 g at the hatch's radius, 0.04 g at the hoop, and at 0.3 m/s along
  the spoke a push to the side that leans the pull from 4° at the roof to over 20° at the hub.
- Letting go is a straight flight in the ship's frame, seen from outside or from the ring, and each aid only takes speed off along it:

| Let go | Speed | Then | Suit jets 2.67 m/s | Drone 5.12 m/s | Backpack 23.2 m/s |
| --- | --- | --- | --- | --- | --- |
| at the hub, r 2.4 m | 1.0 m/s | the roof after 24 s | stop after 5 m | stops after 7 m | stops after 5 m |
| halfway, r 12 m | 5.0 m/s | the roof after 4.2 s at 8.9 m/s | empty | needs 71 s | needs 52 s |
| off the roof, r 24.5 m | 10.3 m/s | out of the Bow Shield's shadow after 3.7 s, or into the still keel | empty | empty | needs 106 s |
| at the rim, r 30 m | 12.6 m/s | out of the shadow after 2.7 s | empty | empty | needs 129 s |

  Staying beside the rim would take 5.3 m/s² all the time; the strongest aid gives 0.1. That is why nobody gets in through the rim.
- Checks: `scenes/excursion.tscn -- --check-loop --tour` (`rooms/check_loop.gd`, `WF_GODOT_LOOP`) goes the whole loop: by touch from the trunk
  through the suit room out, in through the roof, to the air bay, the chart table and the helm; by keys the other way about. `--only=touch|rooms|keys`
  plays a part; `--pictures=<folder>` with `--fixed-fps 60` keeps a picture of every place, with `--touch` as a phone shows it. `scenes/eva_ops.tscn -- --check-ring-exit` (`WF_GODOT_RING_EXIT`) covers the way and the flights, and `RingExit` in `tests/test_eva_ops.py`.

## Experience

- **Names on the ship.** The rail anchors carry the numbers 1 to 44 from the stern ("yellow anchor 4") and every tank its number and what is
  in it (the package's `tank_names`), drawn by the runtime.
- **The start** shows one card with the keys to begin with; the readings and the key bar appear with the first key, stick or look.
- **Cameras.** Astronaut: over the shoulder, with the astronaut in the left third, or helmet. `WfEvaEye` follows the body, the
  rail, the way of a flight or the turn stick and passes from one to the next without turning the picture; the first move flies where it
  looks. At the hatch and the station, where a strut and the equipment box stand close, it looks over the shoulder from above and farther back. With the hull close behind the camera the astronaut is not drawn, so the way ahead stays in sight. Drone: chase from behind its nose, its own camera (inspection camera, wrist camera with the arms
  out, dock camera on the last metres) or stabilized inspection. C cycles them. Right mouse
  looks around.
- **Small touch screens** show one thing at a time (`eva_hud.gd` `_refresh_compact`): the next step in one line, a message or warning for as
  long as it takes to read, and the nitrogen gauge. The buttons are those that can act now (`eva_ops.gd` `_astronaut_buttons`,
  `_drone_buttons`); everything else, Help too, is under More, and `key()` names an action by the words the screen shows for it.
  `WfFlightCoach` gives a first visitor three lines: fly, turn, let go. The flight round the ship starts with the picture on the first stop's
  way.
- **Hazards.** Each hazard warns at 2 m and again inside it, by name:
  - radiator keep-outs and the ring sweep annulus;
  - the EYE facets and the Dust Lance;
  - the ram face (operational rules only) and the drive plume.
- **EVA — First Flight (F4).** Eight stages that advance on the scene's real state, never on a timer. The yellow pointer shows the way and
  the distance at each, and Backspace starts the present stage again with full tanks:
  1. Preparation.
  2. Surface: tether, then hand over hand along the rail to the next marked anchor.
  3. Free flight to a work fixture on the tank beside the hatch.
  4. Drone deployment.
  5. Drone flight and inspection.
  6. Propellant: back within 3 m on ≤ 0.20 kg.
  7. Resupply: emergency reserve, then a drone fetch or a manual cartridge.
  8. Return: stow, dock and grip the hatch.

  Free exploration has everything open. F6 sets a checkpoint, which stores positions only and never gas.
- **Controls** (WfInput context `evaops`, rebindable with F10):

  | Keys | Action |
  | --- | --- |
  | W/S/A/D/R/F | translate |
  | I/K/J/L/U/O | rotate |
  | Shift | fine control |
  | B | brake |
  | 3 | easy flight, real flight, by hand |
  | , / P | attitude hold / position hold |
  | 1 / 2 | control the astronaut / the drone |
  | G | grab |
  | Space | push off (a hold, or the walkway on the boots) |
  | V | magnetic boots on or off; within 1.5 m of the walkway the thrusters bring you down onto it (easy flight) |
  | T | tether |
  | X | dock or undock |
  | Y | drone mode |
  | Z | arms |
  | 9 | gripper |
  | E | use, seat or inspect |
  | Q | ask the drone for nitrogen; with the backpack on, it brings full bottles |
  | F2 | drift or burn |
  | F3 | operational or training rules |
  | Backspace | First Flight: the present stage again; else full tanks and back to the start |
  | F7 | valve fault |
  | 8 | flight backpack on or off (at the station) |
  | M | map |
  | . | call the transport drone |
  | H | helm |
  | 4 / N | fly to the stop / another stop |
  | full stop | transport drone: ride to the next stop, get off, call it off |
  | 5 / 6 | travel speed / time ×8 |
  | 7 | pointer and stops on or off |

## Checks

- `python3 src/wayfarer/eva_ops.py`: writes the package and prints the Δv parity against the canonical budget (drone 34.9, docked
  5.12, reserve 2.67 m/s). `--check` reports CURRENT or STALE. The `eva` loop's `ops` stage regenerates it.
- `tests/test_eva_ops.py` covers the physical invariants:
  - Δv parity and the canonical nozzle counts;
  - non-negative duties within one valve;
  - finite resupply and the regulator order;
  - burn presets that cold gas cannot fly off.
- `godot --headless --fixed-fps 60 --path godot res://scenes/eva_ops.tscn -- --check-eva-ops` (`eva_check.gd`; runtime-export check
  `eva-ops`; the web build's native reference and the browser equivalence session) runs 87 checks in the real scene (10 of them
  for the magnetic boots: [LOCOMOTION.md](LOCOMOTION.md)). It prints one
  `WF_GODOT_EVA_OPS` line:
  - **Physics:** momentum and angular momentum conserved, F = m a with the rocket equation at the allocation efficiency, Euler
    torque, braking and assistance spend gas, no invisible damping, ship acceleration seen relative, standing and walking under 1.1 g
    without lift-off, and switching control keeps all state.
  - **Gas:** gas = Σ F / ve, consumption scales with thrust, separate inventories, never below the residual, the emergency floor,
    depletion, docking creates no gas, the cartridge feeds first, and a conserved ledger over every vessel.
  - **Drone:** undock and autonomous dock, follow, obstacle avoidance, arms, pickup, release and re-grip, a FETCH rescue that raises
    the astronaut's Δv, and the four refusals.
  - **First Flight:** a complete scripted run, all eight stages through the same actions as the keys (about 370 s simulated, 60 s
    wall).
  - **Backpack and flight round the ship:** worn mass and Δv, thrust and gas, drone actions refused, taken off again; then every leg of the
    tour flown by travel assist at time ×8 on one filling, touching nothing, and the map and stick takeover.
  - **A visitor's flying** (`eva_easy_check.gd`, `EVA_ONLY=easy_flight`): easy and real stops with their gas, forward along the view for
    astronaut and drone, the boots' way down, the line at a contact, the view at a stop, a half-degree turn on the rail, the first goal by
    hand, one stage again and the map's names apart. The checks above fly the real thrusters.
  - **Refill drone** (`eva_refill_check.gd`, `EVA_ONLY=refill`; `EVA_REFILL=TANKS,STICK` picks parts): called at the tanks, the living rings,
    between the radiators and at the stern, and by a drifting visitor, it fills the backpack, touches nothing and is home with nitrogen left.
- `-- --shots=<dir>` (needs a display): stills of the five camera modes.

## Limits and status

- PROTOTYPE throughout: the RC-1 accessory and station rack, the suit inertia box, the assist gains, the hand reach (0.9 m), grab speed,
  push-off, tether length and walking friction.
- The suit glove loads, tether length and keep-outs are OPEN in canon (`eva_suit.toml`).
- The astronaut is the Y155 instructor model with its clips (`WfCharacterRig`); runtime-export and `workflow.py play-characters` export
  it. Without the exported GLBs the astronaut is a proxy labelled SUIT MODEL MISSING and the page reports `model: false`. Without
  the DOCKED ship GLB, the colliders are drawn as grey surfaces.
- The truss is simplified to capsules on the member centre lines.
- The same bodies, gas, allocation, frames and drone are meant for the Brow Games. Their rules (reserve floor, gates) belong to that
  task.
