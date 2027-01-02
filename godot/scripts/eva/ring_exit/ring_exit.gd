class_name WfRingExit
extends RefCounted
## The way out of a turning habitat ring to the main airlock and back, and what happens to somebody who lets go on it (package `ring_exit`,
## PROTOTYPE, SIMULATION_ONLY). It borrows the spacewalk's ship, suit, camera and session. It begins below the roof hatch (WfRingExitRoom), at the
## equipment station beside the main airlock, or with its own menu (`--ring-exit`, #exterior-ring-exit). The body follows the rails; every speed, weight and flight comes from the frame rules of the
## walk (WfFrames), and the ring turns with the session clock as everywhere.

enum Stage {CHOOSING, ROOF, RING, WAITING, STEPPING, STILL, FLYING}

const START := "RING_EXIT"
const STICK_MOVES := 0.3
const COVER_SLIDES_S := 4.0
const CLEAR_OF_THE_COVER_M := 1.6
const SWING_S := 1.4
const WALK_CLIP := "eva_mag_walk"
const STAND_CLIP := "eva_mag_stand"
const FLOAT_CLIP := "eva_float"
const VIEW_FROM_M := 3.4
const VIEW_AT_THE_HUB_M := 2.0
const VIEW_FROM_M_UPRIGHT := 4.4
const VIEW_TURNS_PER_S := 4.0
const VIEW_YAW := 0.55
const VIEW_PITCH := 0.16
const VIEW_PITCH_OUTSIDE_THE_FRAME := 0.62
const NEAR_M := 0.05
const CUTS_OPEN_BEFORE_THE_BODY_M := 1.0
const CUTS_OPEN_WITHIN_R_M := 6.0
const CUTS_OPEN_BEHIND_THE_FEET_M := 1.8
const OUTSIDE_AFT_M := 130.0
const OUTSIDE_CUT_M := 9.0               # the picture begins this far aft of the ring's middle, so the radiators do not stand before it
const OUTSIDE_BESIDE_THE_SIGNS_M := Vector2(-16.0, -7.0)   # on a wide screen the ring stands clear of the signs and buttons
const OUTSIDE_UNDER_THE_SIGNS_M := Vector2(0.0, 14.0)
const OUTSIDE_FOV := 46.0
const OUTSIDE_FOV_UPRIGHT := 82.0
const TRAIL_EVERY_S := 0.25
const TRAIL_DOT_M := 0.4
const TRAIL_STILL := Color(0.55, 0.88, 1.0)
const TRAIL_RING := Color(1.0, 0.72, 0.16)
const HITS_BEYOND_RIM_M := 1.0
const PLACES := {"HUB": "at the hub", "SPOKE": "halfway up the spoke", "ROOF_EDGE": "off the roof's edge", "RIM": "at the rim"}

var ops
var spec: Dictionary
var stage := Stage.CHOOSING
var goes := 0                            # +1 out to the airlock, -1 in to the hatch, 0 where the hands stop
var homeward := false
var along_m := 0.0                       # on the stage's own stretch
var swing := 0.0                         # 0 on the boots, 1 on the handrail
var fast := false
var flight: WfRingFlight = null
var flight_from := {}
var from_the_ring := false
var said := ""
var hud: WfRingExitHud = null
var ring_rail: WfRingRail
var still_rail: WfRingRail
var gear: WfRingGear
var _past_the_rings_m := 0.0
var felt_m_s2 := Vector3.ZERO            # in the ring's own axes: x forward, y in the direction of the spin, z towards the hub
var speed_m_s := 0.0                     # in the ship's frame
var _opened := false
var _cover: WfRoofHatch = null
var _cover_goal := 0.0
var _moved_m_s := 0.0
var _angle := 0.0
var _step_s := 0.0
var _step_outward := true
var _step_angle := 0.0
var _view := Basis.IDENTITY
var _view_fresh := true
var _view_yaw := 0.0
var _view_pitch := 0.0
var _trail_still: Array[MeshInstance3D] = []
var _trail_ring: Array[MeshInstance3D] = []
var _on_ring: Node3D
var _body := Transform3D.IDENTITY        # the suit's own frame, ship axes

func _init(o) -> void:
	ops = o
	spec = ops.pkg.get("ring_exit", {})

static func asked_for() -> bool:
	return "--ring-exit" in OS.get_cmdline_user_args() or "--check-ring-exit" in OS.get_cmdline_user_args() or WfWebPage.start_variant() == "ring-exit"

static func came_through_the_roof() -> bool:
	return WfSession.ring_exit.has("outside")

func on() -> bool:
	return _opened

# ---- start and end -------------------------------------------------------------------------------------------------------------------------------

func start() -> void:
	if gear == null:
		_build()
	_opened = true
	ops.drone_station.leave_at_the_station()
	ops.suit.tether_on = false
	ops.suit.held = true
	ops.suit.freeze = true
	ops.hud.shown = false
	ops.pointer.visible = false
	gear.on_ring.visible = true
	gear.still.visible = true
	_cover.open(0.0)
	_cover_goal = 0.0
	choose()

## Outside through the hatch in the ring's roof, or where a reload left the visitor on the way.
func come_out(kept: Dictionary) -> void:
	start()
	if kept.is_empty():
		_cover.open(1.0)
		way_out()
		return
	_begin(Stage[kept["stage"]], float(kept["along_m"]), 0.0 if kept["stage"] == "ROOF" else 1.0)
	homeward = bool(kept["homeward"])
	tell("Still on your way in." if homeward else "Still on your way out.")

func can_go_in() -> bool:
	return not spec.is_empty() and not on() and ops.active == "suit" and ops.suit.held and ops.hold_id == spec["ends_at"] and ops.airlock.fits_through_the_hatch() \
		and not ops.scenario.running and not WfInspection.active() and WfAssignments.under_way() == ""

func go_in_from_the_airlock() -> void:
	start()
	way_in()

## Where the visitor hangs, for the session; letting go is practice and is not kept.
func record() -> Dictionary:
	match stage:
		Stage.ROOF, Stage.RING, Stage.STILL:
			return {"stage": Stage.keys()[stage], "along_m": along_m, "homeward": homeward}
		Stage.WAITING, Stage.STEPPING:
			return {"stage": "STILL", "along_m": 0.0, "homeward": homeward} if homeward else {"stage": "RING", "along_m": ring_rail.long_m, "homeward": false}
	return {}

func _build() -> void:
	ring_rail = WfRingRail.new(spec["ring"])
	still_rail = WfRingRail.new(spec["still"])
	_past_the_rings_m = still_rail.first_beyond(float(spec["let_go"]["rim_r_m"]))
	gear = WfRingGear.new(spec, ring_rail, still_rail)
	_cover = WfRoofHatch.of(spec["hatch"], _parts_by_source())
	_on_ring = ops.rings[spec["rotor"]]["node"] if ops.rings.has(spec["rotor"]) else _bare_ring()
	_on_ring.add_child(gear.on_ring)
	ops.add_child(gear.still)
	hud = WfRingExitHud.new()
	ops.add_child(hud)
	hud.setup(self)

func _parts_by_source() -> Dictionary:
	var hatch: Dictionary = spec["hatch"]
	var parts := {}
	if ops.ship == null:
		return parts
	for record in WfSession.manifest()["nodes"]:
		if record.get("source_name", "") in [hatch["cover"], hatch["wheel"]]:
			parts[record["source_name"]] = ops.ship.find_child(record["node"], true, false)
	return parts

func _bare_ring() -> Node3D:
	var pivot := Node3D.new()
	pivot.position = Vector3.RIGHT * _centre_x()
	ops.add_child(pivot)
	return pivot

func choose() -> void:
	stage = Stage.CHOOSING
	_normal_time()
	flight = null
	_clear_the_trail()
	along_m = 0.0
	swing = 0.0
	goes = 0
	hud.open_the_menu()

func way_out() -> void:
	_begin(Stage.ROOF, 0.0, 0.0)
	homeward = false
	tell("Clipped on twice. Follow the yellow line to the spoke and up it to the hub.")

func way_in() -> void:
	_begin(Stage.STILL, still_rail.long_m, 1.0)
	homeward = true
	tell("From the main airlock back along the blue rail to the hub, then out along the spoke.")

func _begin(at: Stage, place_m: float, hangs: float) -> void:
	stage = at
	along_m = place_m
	swing = hangs
	goes = 0
	flight = null
	_clear_the_trail()
	_view_fresh = true
	_view_yaw = 0.0
	_view_pitch = 0.0
	hud.close_the_menu()

func let_go_at(id: String) -> void:
	for place in spec["let_go"]["places"]:
		if place["id"] == id:
			flight_from = place
	_begin(Stage.FLYING, 0.0, 1.0)
	_turn()
	flight = WfRingFlight.new(place_on_ring(flight_from), _centre_x(), _angle, _rate(), spec["let_go"], _roof_x())
	from_the_ring = false
	tell("You let go %s. Nothing pulls you: you fly straight on with %.1f m/s." % [PLACES[id], flight.speed_m_s])

## Where the place that was let go of is now: it goes on round with the ring.
func the_place_now() -> Vector3:
	return ring_frame(_let_go_angle + _rate() * flight.t) * place_on_ring(flight_from)

func _roof_x() -> Vector2:
	for disc in ops.pkg["ship"]["solids"]["discs"]:
		if disc["rotor"] == spec["rotor"]:
			return Vector2(float(disc["x"][0]), float(disc["x"][1]))
	return Vector2.ZERO

static func place_on_ring(place: Dictionary) -> Vector3:
	var a := deg_to_rad(float(place["deg"]))
	return Vector3(float(place["u_m"]), float(place["r_m"]) * sin(a), -float(place["r_m"]) * cos(a))

## The spacewalk goes on from the main airlock's own rail.
func leave_to_the_spacewalk() -> void:
	close()
	ops.start_kind = "HATCH"
	ops.hold_id = spec["ends_at"]
	ops.rail.settle_at(ops.world.hold_by_id(ops.hold_id)["p"].x)
	ops._view_from_outside_the_hatch()
	ops.say("At the main airlock. This is the spacewalk's own rail.")

func close() -> void:
	WfSession.ring_exit = {}
	_cover.open(0.0)
	_normal_time()
	_clear_the_trail()
	_opened = false
	stage = Stage.CHOOSING
	hud.close_the_menu()
	hud.visible = false
	gear.show_straps(Vector3.ZERO, [])
	gear.on_ring.visible = false
	gear.still.visible = false
	ops.suit.freeze = false
	ops.suit_rig.transform = Transform3D.IDENTITY
	ops.hud.shown = true
	ops.pointer.visible = true
	ops.cam.fov = ops.ASTRONAUT_FOV_DEG
	ops.cam.near = NEAR_M

func tell(words: String) -> void:
	said = words
	if ops.check != null or "--check-ring-exit" in OS.get_cmdline_user_args():
		print("WF_RING_EXIT_SAY ", words)

# ---- frames ----------------------------------------------------------------------------------------------------------------------------------------

func _centre_x() -> float:
	return float(spec["centre_x_m"])

func _rate() -> float:
	return float(ops.rings[spec["rotor"]]["rad_per_s"]) if ops.rings.has(spec["rotor"]) else float(spec["rate_rad_s"])

func _turn() -> void:
	_angle = fposmod(_rate() * WfSession.drawn_clock_s(), TAU)
	ops._turn_rings()
	if not ops.rings.has(spec["rotor"]):
		_on_ring.basis = Basis(Vector3.RIGHT, _angle)

func ring_frame(angle: float) -> Transform3D:
	return Transform3D(Basis(Vector3.RIGHT, angle), Vector3.RIGHT * _centre_x())

func spoke_deg_now() -> float:
	return rad_to_deg(_angle) + float(spec["spoke_deg"])

## How far the spoke still has to turn before the step fits, in seconds: the hands come to rest on the hoop beside the handrail's foot.
func step_waits_s() -> float:
	var turns_while_stepping := rad_to_deg(_rate()) * float(spec["step"]["takes_s"]) * 0.5
	return fposmod(float(spec["step"]["lands_deg"]) - turns_while_stepping - spoke_deg_now(), 360.0) / rad_to_deg(_rate())

func radius_m() -> float:
	return Vector2(_body_middle().y, _body_middle().z).length()

func _body_middle() -> Vector3:
	return _body * ops.com_suit

# ---- every frame -----------------------------------------------------------------------------------------------------------------------------------

func step(dt: float) -> void:
	_turn()
	var stick := _stick()
	match stage:
		Stage.CHOOSING:
			_body = _on_the_ring(_standing(0.0))
		Stage.ROOF:
			_walk(stick, dt)
		Stage.RING:
			_climb(stick, dt)
		Stage.WAITING:
			_wait(stick, dt)
		Stage.STEPPING:
			_step_over(dt)
		Stage.STILL:
			_follow(stick, dt)
		Stage.FLYING:
			_fly(dt)
	if stage == Stage.ROOF and not homeward and along_m > CLEAR_OF_THE_COVER_M:
		_cover_goal = 0.0
	_cover.open(move_toward(_cover.share, _cover_goal, dt / COVER_SLIDES_S))
	_feel()
	ops.place_suit(_body)
	ops.suit.hold_anchor = ops.suit.global_position
	_animate(dt)
	_show_straps()
	_place_the_camera(dt)
	hud.refresh()

func _stick() -> float:
	if ops.check != null and ops.check.drives_input:
		return ops.check.t_in.z
	return WfInput.strength("evaops.fwd") - WfInput.strength("evaops.back")

## Forward is always on towards the end the visitor set out for.
func _wants(stick: float) -> float:
	if absf(stick) > STICK_MOVES:
		goes = 0
		return clampf(stick, -1.0, 1.0) * (-1.0 if homeward else 1.0)
	return float(goes)

func _roof_long_m() -> float:
	return WfEvaPkg.v(spec["roof"][0]).distance_to(WfEvaPkg.v(spec["roof"][1]))

func _walk(stick: float, dt: float) -> void:
	var wants := _wants(stick)
	if wants > 0.0 and along_m >= _roof_long_m():
		swing = 1e-3
		stage = Stage.RING
		along_m = 0.0
		_body = _on_the_ring(_standing(1.0))
		tell("Up the spoke. You get lighter with every metre, and the push to the side counts for more.")
		return
	var was := along_m
	along_m = clampf(along_m + wants * float(ops.pkg["rules"]["walk_speed_m_s"]) * dt, 0.0, _roof_long_m())
	_moved_m_s = (along_m - was) / dt
	_body = _on_the_ring(_standing(along_m / _roof_long_m()))
	if wants < 0.0 and along_m <= 0.0 and homeward:
		_cover_goal = 1.0
		_arrive("The hatch in the roof slides aside. Down you go, feet first: the floor pulls you.")

func _climb(stick: float, dt: float) -> void:
	var wants := _wants(stick)
	if along_m <= 0.0 and (wants < 0.0 or swing < 1.0):
		_swing(wants >= 0.0, dt)
		return
	var was := along_m
	along_m = clampf(along_m + wants * float(ops.pkg["rules"]["rail_pace_m_s"]) * dt, 0.0, ring_rail.long_m)
	_moved_m_s = (along_m - was) / dt
	_body = _on_the_ring(_hanging(ring_rail, along_m))
	if along_m >= ring_rail.long_m and wants > 0.0:
		_wait_for_the_step(true)

func _swing(onto_the_rail: bool, dt: float) -> void:
	_moved_m_s = 0.0
	swing = move_toward(swing, 1.0 if onto_the_rail else 0.0, dt / SWING_S)
	_body = _on_the_ring(_standing(1.0).interpolate_with(_hanging(ring_rail, 0.0), smoothstep(0.0, 1.0, swing)))
	if swing <= 0.0:
		stage = Stage.ROOF
		along_m = _roof_long_m()

func _wait_for_the_step(outward: bool) -> void:
	stage = Stage.WAITING
	_step_outward = outward
	_moved_m_s = 0.0
	tell("The blue hoop stands still. You step over when its handrail comes round." if outward else "The spoke comes round. You step onto it as it passes.")

func _wait(stick: float, dt: float) -> void:
	var waits := step_waits_s()
	_body = _on_the_ring(_hanging(ring_rail, ring_rail.long_m)) if _step_outward else _hanging(still_rail, 0.0)
	if absf(stick) > STICK_MOVES and _wants(stick) * (1.0 if _step_outward else -1.0) < 0.0:
		stage = Stage.RING if _step_outward else Stage.STILL
		along_m = ring_rail.long_m if _step_outward else 0.0
		return
	if waits <= dt or waits > TAU / _rate() - dt:
		stage = Stage.STEPPING
		_step_s = 0.0
		_step_angle = _angle

## The arms take the ring's speed off, or put it on, evenly over the step; the body stays within their reach of both rails.
func _step_over(dt: float) -> void:
	var takes := float(spec["step"]["takes_s"])
	_step_s = minf(_step_s + dt, takes)
	var on_the_drum := _hanging(ring_rail, ring_rail.long_m)
	var on_the_hoop := _hanging(still_rail, 0.0)
	var share := smoothstep(0.0, 1.0, _step_s / takes)
	var turned := _rate() * (_step_s - _step_s * _step_s / (2.0 * takes)) if _step_outward else _rate() * _step_s * _step_s / (2.0 * takes)
	var carried := ring_frame(_step_angle + turned + (0.0 if _step_outward else _rate() * takes * 0.5)) * on_the_drum
	var stays := on_the_hoop if _step_outward else Transform3D(Basis(Vector3.RIGHT, turned), Vector3.ZERO) * on_the_hoop
	_body = carried.interpolate_with(stays, share if _step_outward else 1.0 - share)
	if _step_s < takes:
		return
	_view_fresh = true
	if _step_outward:
		stage = Stage.STILL
		along_m = 0.0
		tell("You stand still now, and both rings turn past you. Follow the blue rail out between them.")
	else:
		stage = Stage.RING
		along_m = ring_rail.long_m
		tell("The ring has you again. Down the spoke, feet first: every metre you get heavier.")

func _follow(stick: float, dt: float) -> void:
	var wants := _wants(stick)
	var was := along_m
	along_m = clampf(along_m + wants * float(ops.pkg["rules"]["rail_pace_m_s"]) * dt, 0.0, still_rail.long_m)
	_moved_m_s = (along_m - was) / dt
	_body = _hanging(still_rail, along_m)
	if not homeward and was < _past_the_rings_m and along_m >= _past_the_rings_m:
		tell("Past the rings. Forward along the outside of the ship, then down between the tanks.")
	Engine.time_scale = float(spec["fast_forward"]) if fast and wants != 0.0 and _far_from_the_ends() else 1.0
	if along_m <= 0.0 and wants < 0.0:
		_wait_for_the_step(false)
	elif along_m >= still_rail.long_m and wants > 0.0 and not homeward:
		_arrive("At the main airlock. Out of a turning ring without stopping it.")

const SLOWS_BEFORE_THE_END_M := 3.0

func _far_from_the_ends() -> bool:
	return along_m > SLOWS_BEFORE_THE_END_M and along_m < still_rail.long_m - SLOWS_BEFORE_THE_END_M

var arrived := false

func _arrive(words: String) -> void:
	_normal_time()
	goes = 0
	if not arrived:
		arrived = true
		tell(words)

func _normal_time() -> void:
	Engine.time_scale = 1.0

func _fly(dt: float) -> void:
	flight.step(dt, _hits)
	_moved_m_s = 0.0
	var upright := ring_frame(_angle_at_let_go()) * _hanging(ring_rail, 0.0)
	var attitude := flight.turned(flight.t) * upright.basis
	_body = Transform3D(attitude, flight.place(flight.t) - attitude * ops.com_suit)
	while _trail_still.size() * TRAIL_EVERY_S <= flight.t:
		var when := _trail_still.size() * TRAIL_EVERY_S
		_trail_still.append(_dot(ops, flight.place(when), TRAIL_STILL))
		_trail_ring.append(_dot(_on_ring, flight.seen_from_the_ring(when, _centre_x(), _angle_at_let_go(), _rate()), TRAIL_RING))
	for dot in _trail_still:
		dot.visible = not from_the_ring
	for dot in _trail_ring:
		dot.visible = from_the_ring
	if flight.ends != WfRingFlight.Ends.FLIES and not _told_the_end:
		_told_the_end = true
		tell(how_it_ended())

var _told_the_end := false
var _let_go_angle := 0.0

func _angle_at_let_go() -> float:
	return _let_go_angle

func _hits(from: Vector3, to: Vector3) -> bool:
	if Vector2(to.y, to.z).length() < float(spec["let_go"]["rim_r_m"]) + HITS_BEYOND_RIM_M:
		return false
	return not ops.ray(from, to).is_empty()

func how_it_ended() -> String:
	match flight.ends:
		WfRingFlight.Ends.ROOF:
			return "The roof comes at you with %.1f m/s after %.1f s." % [flight.meets_with_m_s, flight.t]
		WfRingFlight.Ends.FRAME:
			return "You meet the ship's frame with %.1f m/s after %.1f s." % [flight.meets_with_m_s, flight.t]
		WfRingFlight.Ends.STOPS:
			return "%s, %.0f m from where you let go. The still hoop is near enough to fly back to." % [STOPPED_BY[flight.aid["id"]], flight.flown_m(flight.t)]
	var gone := "Out of the Bow Shield's shadow after %.1f s." % flight.left_the_shade_s
	if flight.aid.is_empty():
		return gone + " Nobody flies back to a rim that turns away under them."
	if flight.enough(flight.aid):
		var needs := flight.pushes_for_s()
		return gone + " The %s would need %.0f s and %.0f m to stop you." % [AID_NAMES[flight.aid["id"]], needs, 0.5 * flight.speed_m_s * needs]
	return gone + " %s empty and you still fly at %.1f m/s." % [RUNS_EMPTY[flight.aid["id"]], flight.speed_m_s - float(flight.aid["dv_m_s"])]

const RUNS_EMPTY := {"JETS": "The suit jets are", "DRONE": "The drone is", "BACKPACK": "The backpack is"}
const AID_NAMES := {"JETS": "suit jets", "DRONE": "drone", "BACKPACK": "backpack"}
const STOPPED_BY := {"JETS": "The suit jets stop you", "DRONE": "The drone stops you", "BACKPACK": "The backpack stops you"}

func _dot(under: Node3D, at: Vector3, ink: Color) -> MeshInstance3D:
	var dot := MeshInstance3D.new()
	var shape := SphereMesh.new()
	shape.radius = TRAIL_DOT_M
	shape.height = 2.0 * TRAIL_DOT_M
	shape.radial_segments = 8
	shape.rings = 4
	dot.mesh = shape
	dot.material_override = WfWeightLesson._glow(ink)
	dot.position = at
	under.add_child(dot)
	return dot

func _clear_the_trail() -> void:
	for dot in _trail_still + _trail_ring:
		dot.queue_free()
	_trail_still.clear()
	_trail_ring.clear()
	_told_the_end = false
	arrived = false
	_let_go_angle = fposmod(_rate() * WfSession.drawn_clock_s(), TAU)

func use_aid(id: String) -> void:
	if flight.ends != WfRingFlight.Ends.FLIES:
		let_go_at(flight_from["id"])
	for aid in spec["aids"]:
		if aid["id"] == id:
			flight.use(aid)
			tell("%s against the flight: %.2f m/s off every second." % [WfTrainingConsole.sentence(AID_NAMES[id]), float(aid["push_m_s2"])])

# ---- where the body is ------------------------------------------------------------------------------------------------------------------------------

func _on_the_ring(local: Transform3D) -> Transform3D:
	return ring_frame(_angle) * local

func _standing(share: float) -> Transform3D:
	var a := WfEvaPkg.v(spec["roof"][0])
	var b := WfEvaPkg.v(spec["roof"][1])
	var feet := a.lerp(b, share)
	var up := -Vector3(0, feet.y, feet.z).normalized()
	var way := (b - a) * (-1.0 if homeward else 1.0)
	var ahead := (way - up * way.dot(up)).normalized()
	var to_the_spoke := Vector3.LEFT
	var turns := clampf((share - 0.8) / 0.2, 0.0, 1.0)
	ahead = ahead.slerp(to_the_spoke, smoothstep(0.0, 1.0, turns))
	return Transform3D(Basis(up.cross(ahead).normalized(), up, ahead), feet)

func _hanging(rail: WfRingRail, at_m: float) -> Transform3D:
	return rail.frame(at_m) * ops.rail.clip_to_body.affine_inverse()

## What the body feels in the ring: its weight away from the axis and the push to the side while it moves in or out.
func _feel() -> void:
	var middle := _body_middle()
	var out := Vector3(0, middle.y, middle.z).normalized()
	var sideways := Vector3.RIGHT.cross(out)
	var spin := WfFrames.v3(_rate(), 0, 0)
	var moves := Vector3.ZERO
	match stage:
		Stage.RING:
			moves = ring_frame(_angle).basis * ring_rail.frame(along_m).basis.z * _moved_m_s
		Stage.ROOF:
			moves = -sideways * _moved_m_s
	var share := 1.0
	match stage:
		Stage.STILL, Stage.FLYING:
			share = 0.0
		Stage.WAITING:
			share = 1.0 if _step_outward else 0.0
		Stage.STEPPING:
			share = 1.0 - _step_s / float(spec["step"]["takes_s"]) if _step_outward else _step_s / float(spec["step"]["takes_s"])
	var r := WfFrames.v3(0.0, middle.y, middle.z)
	var pulls := WfFrames.mul(WfFrames.cross(spin, WfFrames.cross(spin, r)), -1.0)
	var pushes := WfFrames.mul(WfFrames.cross(spin, WfFrames.from_vec(moves)), -2.0)
	var felt := WfFrames.to_vec(WfFrames.add(pulls, pushes)) * share
	felt_m_s2 = Vector3(felt.x, felt.dot(sideways) * signf(_rate()), -felt.dot(out))
	speed_m_s = flight.speed_at(flight.t) if stage == Stage.FLYING else (WfFrames.to_vec(WfFrames.cross(spin, r)) * share + moves).length() if share > 0.0 else absf(_moved_m_s)

func weight_g() -> float:
	return -felt_m_s2.z / float(ops.pkg["standard_gravity_m_s2"])

func side_g() -> float:
	return felt_m_s2.y / float(ops.pkg["standard_gravity_m_s2"])

# ---- how it looks ------------------------------------------------------------------------------------------------------------------------------------

func _animate(dt: float) -> void:
	if not ops.suit_model_ok:
		return
	var rig: WfCharacterRig = ops.suit_rig
	var lies := smoothstep(0.0, 1.0, swing) if stage in [Stage.ROOF, Stage.RING] else 0.0 if stage in [Stage.CHOOSING, Stage.FLYING] else 1.0
	rig.transform = Transform3D.IDENTITY.interpolate_with(ops.rail.clip_to_body, lies)
	rig.trail_behind(Vector3.ZERO, Vector3.ZERO, dt)
	if stage == Stage.FLYING:
		rig.play(FLOAT_CLIP, 1.0, 0.4)
	elif lies > 0.0:
		var authored := float(rig.meta["actions"][WfRailGrip.CLIP]["travel_speed_m_s"])
		rig.play(WfRailGrip.CLIP, (-1.0 if _moved_m_s < 0.0 else 1.0) * float(ops.pkg["rules"]["rail_pace_m_s"]) / authored, SWING_S)
		if absf(_moved_m_s) < 1e-4:
			rig.anim.speed_scale = 0.0 if swing >= 1.0 else 0.05
	elif absf(_moved_m_s) > 0.03:
		rig.play(WALK_CLIP, rig.rate_for(WALK_CLIP, absf(_moved_m_s)), 0.2)
	else:
		rig.play(STAND_CLIP, 1.0, 0.3)

func _show_straps() -> void:
	var turned := ring_frame(_angle)
	var waist := _body_middle()
	match stage:
		Stage.CHOOSING, Stage.ROOF:
			var share := along_m / _roof_long_m()
			gear.show_straps(waist, WfRingGear.clips_at(along_m, _roof_long_m()).map(func(at): return turned * WfRingGear.roof_clip(spec["roof"], at / _roof_long_m())))
		Stage.RING:
			gear.show_straps(waist, WfRingGear.clips_at(along_m, ring_rail.long_m).map(func(at): return turned * ring_rail.frame(at).origin))
		Stage.STILL:
			gear.show_straps(waist, WfRingGear.clips_at(along_m, still_rail.long_m).map(func(at): return still_rail.frame(at).origin))
		Stage.WAITING, Stage.STEPPING:
			var last := turned * ring_rail.frame(ring_rail.long_m).origin
			var first := still_rail.frame(0.0).origin
			var both := stage == Stage.STEPPING
			gear.show_straps(waist, [last, first] if both else [last, turned * ring_rail.frame(ring_rail.long_m - WfRingGear.CLIPS_STEP_M).origin] if _step_outward \
				else [first, still_rail.frame(WfRingGear.CLIPS_STEP_M).origin])
		_:
			gear.show_straps(waist, [])

func _upright_screen() -> bool:
	var size: Vector2 = ops.get_viewport().get_visible_rect().size
	return size.y > size.x

func _place_the_camera(dt: float) -> void:
	var look := WfInput.take_look()
	_view_yaw = wrapf(_view_yaw - look.x, -PI, PI)
	_view_pitch = clampf(_view_pitch - look.y, -1.2, 1.2)
	ops.cam.fov = ops.ASTRONAUT_FOV_DEG
	if stage == Stage.FLYING:
		_look_on_from_afar()
	else:
		_look_over_the_shoulder(dt)

## The picture's up and ahead: climbing goes up the picture, the long rails lead into it.
func _picture_frame() -> Basis:
	var up: Vector3
	var ahead: Vector3
	match stage:
		Stage.CHOOSING, Stage.ROOF:
			up = _body.basis.y
			ahead = _body.basis.z
		Stage.RING, Stage.WAITING when stage == Stage.RING or _step_outward:
			var lies := (ring_frame(_angle) * ring_rail.frame(along_m if stage == Stage.RING else ring_rail.long_m)).basis
			up = -Vector3(0, _body.origin.y, _body.origin.z).normalized()
			ahead = -lies.y
			ahead = (ahead - up * ahead.dot(up)).normalized()
		_:
			var lies := still_rail.frame(along_m if stage == Stage.STILL else 0.0).basis
			up = lies.z.slerp(lies.y, _leads_along_the_ship())
			ahead = -lies.y if up.dot(lies.y) < 0.5 else lies.z * (-1.0 if homeward else 1.0)
			ahead = (ahead - up * ahead.dot(up)).normalized()
	return Basis(up.cross(ahead).normalized(), up, ahead)

func _leads_along_the_ship() -> float:
	return smoothstep(0.2, 0.8, absf(still_rail.frame(along_m).basis.z.x)) if stage == Stage.STILL else 0.0

func _turns_with_the_ring() -> bool:
	return stage in [Stage.CHOOSING, Stage.ROOF, Stage.RING] or stage == Stage.WAITING and _step_outward

func _look_over_the_shoulder(dt: float) -> void:
	var carrier := Basis(Vector3.RIGHT, _angle) if _turns_with_the_ring() else Basis.IDENTITY
	var wanted := (carrier.inverse() * _picture_frame()).orthonormalized()
	_view = wanted if _view_fresh else Basis(_view.get_rotation_quaternion().slerp(wanted.get_rotation_quaternion(), 1.0 - exp(-VIEW_TURNS_PER_S * dt / Engine.time_scale)))
	_view_fresh = false
	var frame := carrier * _view
	var full := VIEW_FROM_M_UPRIGHT if _upright_screen() else VIEW_FROM_M
	var away := lerpf(VIEW_AT_THE_HUB_M, full, smoothstep(5.0, 9.0, radius_m()))
	var yaw := _view_yaw + (VIEW_YAW if stage in [Stage.RING, Stage.WAITING] else 0.0)
	var pitch := clampf(_view_pitch + lerpf(VIEW_PITCH, VIEW_PITCH_OUTSIDE_THE_FRAME, _leads_along_the_ship() * smoothstep(20.0, 30.0, radius_m())), -1.3, 1.3)
	var back := frame * (Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch) * Vector3(0, 0, -away))
	var middle := _body_middle()
	ops.cam.near = away - CUTS_OPEN_BEFORE_THE_BODY_M if radius_m() < CUTS_OPEN_WITHIN_R_M else away - CUTS_OPEN_BEHIND_THE_FEET_M if stage == Stage.STILL else NEAR_M
	ops.cam.global_transform = Transform3D(Basis.IDENTITY, middle + back).looking_at(middle + frame.y * 0.25, frame.y)

func _look_on_from_afar() -> void:
	var turns := _rate() * flight.t if from_the_ring else 0.0
	var aim := Vector3.RIGHT * _centre_x()
	var up := Vector3.UP.rotated(Vector3.RIGHT, turns)
	var beside := OUTSIDE_UNDER_THE_SIGNS_M if _upright_screen() else OUTSIDE_BESIDE_THE_SIGNS_M
	ops.cam.near = OUTSIDE_AFT_M - OUTSIDE_CUT_M
	ops.cam.fov = OUTSIDE_FOV_UPRIGHT if _upright_screen() else OUTSIDE_FOV
	ops.cam.global_transform = Transform3D(Basis.IDENTITY, aim + Vector3.LEFT * OUTSIDE_AFT_M).looking_at(aim, up).translated_local(Vector3(beside.x, beside.y, 0.0))

# ---- the buttons -------------------------------------------------------------------------------------------------------------------------------------

const PASSES_ON := ["evaops.exit", "evaops.helm"]
const AID_ACTIONS := {"evaops.frame": "JETS", "evaops.help": "DRONE", "evaops.backpack": "BACKPACK"}

func takes(id: String) -> bool:
	if not on():
		return false
	if id in PASSES_ON:
		close()
		return false
	if stage == Stage.CHOOSING:
		return true
	match id:
		"evaops.map":
			choose()
		"evaops.go":
			go()
		"evaops.fast":
			fast = not fast
		"evaops.interact":
			use()
		"evaops.reset":
			if stage == Stage.FLYING:
				let_go_at(flight_from["id"])
		"evaops.camera":
			from_the_ring = not from_the_ring
		_:
			if stage == Stage.FLYING and AID_ACTIONS.has(id):
				use_aid(AID_ACTIONS[id])
	return true

func at_the_airlock() -> bool:
	return arrived and stage == Stage.STILL

func at_the_roof_hatch() -> bool:
	return arrived and stage == Stage.ROOF and _cover.share >= 1.0

func use() -> void:
	if at_the_airlock():
		leave_to_the_spacewalk()
	elif at_the_roof_hatch():
		climb_into_the_ring()

func climb_into_the_ring() -> void:
	var suit := int(WfSession.ring_exit.get("suit", 0))
	var below := WfEvaPkg.v(spec["room"]["under_the_hatch"]) + Vector3.RIGHT * _centre_x()
	close()
	ops.airlock.leave_the_record_behind()
	WfSession.ring_exit = {"suit": suit}
	WfSession.walk = {"on": "RING_A", "at": [below.x, below.y, below.z], "heading": [1.0, 0.0, 0.0], WfRingExitRoom.CAME_IN: true}
	WfSession.switch("interior")

func go() -> void:
	if stage == Stage.FLYING:
		return
	arrived = false
	goes = 0 if goes != 0 else -1 if homeward else 1
	if goes == 0:
		_normal_time()

func buttons() -> Array:
	if stage == Stage.CHOOSING:
		return []
	if stage == Stage.FLYING:
		return [["evaops.reset", "Again", "primary_game"], ["evaops.camera", "From outside" if from_the_ring else "From the ring", "game"],
			["evaops.frame", "Suit jets", "special"], ["evaops.help", "Drone", "special"], ["evaops.backpack", "Backpack", "special"]]
	if at_the_airlock():
		return [["evaops.interact", "Spacewalk", "primary_game"]]
	if at_the_roof_hatch():
		return [["evaops.interact", "Into the ring", "primary_game"]]
	if arrived:
		return []
	var acts := [["evaops.go", "Stop" if goes != 0 else "Go in" if homeward else "Go out", "primary_game"]]
	if stage == Stage.STILL:
		acts.append(["evaops.fast", "Normal time" if fast else "%d× time" % int(spec["fast_forward"]), "game"])
	return acts

func touch_state() -> Dictionary:
	if stage == Stage.CHOOSING:
		return {"move": "", "look": false, "actions": [], "whole_screen": true, "panels": [hud.menu], "probe": probe}
	return {"move": "" if stage == Stage.FLYING else "2d", "look": true, "actions": buttons(), "menu": [["evaops.map", "Map"], ["evaops.exit", "Inside"]], "panels": [], "probe": probe,
		"stick_hint": "in / out"}

func probe() -> Dictionary:
	return {"ring_exit": {"stage": Stage.keys()[stage], "along_m": snappedf(along_m, 0.01), "r_m": snappedf(radius_m(), 0.01), "g": snappedf(weight_g(), 0.001),
		"side_g": snappedf(side_g(), 0.001), "v_m_s": snappedf(speed_m_s, 0.01), "arrived": arrived, "said": said,
		"flight": {} if flight == null else {"t": snappedf(flight.t, 0.01), "ends": WfRingFlight.Ends.keys()[flight.ends]}}}
