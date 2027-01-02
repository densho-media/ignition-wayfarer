class_name WfAirlockPassage
extends RefCounted
## The spacewalk's way through the EVA airlock (package `passage`, PROTOTYPE, SIMULATION_ONLY): suited in the shut chamber, a pressure
## cycle, the outer hatch, hand over hand along one unbroken rail to the equipment station, and the same way back. It exists only for a
## visitor who came through the chamber; every other start of the spacewalk keeps the hatch as it was.

const START := "AIRLOCK"
const HOLDS := ["LOCK_1", "LOCK_2", "LOCK_3"]
const VIEW_FROM_M := 2.1
const VIEW_CLEAR_OF_WALLS_M := 0.14
const VIEW_STEPS := 28
const VIEW_EASES_S := 1.2
const STRAP := Color(0.92, 0.36, 0.14)
const STRAP_RADIUS_M := 0.009
const CLIP_FOLLOWS_BEFORE_THE_END_M := 1.5
const REMINDER_EVERY_S := 6.0

var ops
var spec: Dictionary
var cycle: WfAirlockCycle
var chamber: WfAirlockChamber = null
var suit_room: WfSuitRoom = null
var path: WfHandPath
var been_out := false
var homeward := false
var left_by_the_walk := false
var clip := Vector3.ZERO
var _hatch: CollisionShape3D
var _behind: WfBehindTheHatch = null
var _strap: Array[MeshInstance3D] = []
var _was_inside := false
var _view_from := Transform3D()
var _view_eased := 1.0
var _reminder_s := 0.0

func _init(o) -> void:
	ops = o
	spec = ops.pkg.get("passage", {})

static func arriving() -> bool:
	return not WfSession.airlock.is_empty()

func built() -> bool:
	return chamber != null

func inside() -> bool:
	return built() and ops.rail.on() and path.leads(ops.rail.place())

func open_behind() -> bool:
	return built() and not inside() and cycle.outer >= 1.0

# ---- start, restart and record -------------------------------------------------------------------------------------------------------------------

func start(kept: Dictionary) -> void:
	_build()
	left_by_the_walk = false
	been_out = bool(kept.get("been_out", false))
	homeward = bool(kept.get("homeward", false))
	if not cycle.restore(kept.get("cycle", {})):
		cycle.restore({})
	if kept.has("drone"):
		WfDroneStation.give_back(ops, kept["drone"])
		WfDroneStation.place_as_left(ops, kept["drone"])
	else:
		ops.drone_station.leave_at_the_station()
	var at := clampf(float(kept.get("u", spec["suit_up_u"])), float(spec["suit_up_u"]), ops.rail.far_end())
	if at > _hands_wait_at() and cycle.outer < 1.0:
		at = float(spec["suit_up_u"])
	ops.hold_id = HOLDS[0] if path.leads(at) else ops.world.exit_hold["id"]
	ops.rail.settle_at(at)
	if path.leads(at) or kept.get("tether", false):
		_clip_on(_chamber_ring() if path.leads(at) or not kept.has("clip") else WfEvaPkg.v(kept["clip"]))
	_set_the_view(VIEW_IN_THE_CHAMBER if path.leads(at) else VIEW_AT_THE_STATION)
	ops.cam_dist = 3.0
	_step_solids()
	if _behind != null:
		_behind.look()
	ops._checkpoint()
	if kept.has("u"):
		ops.say("Back where you were: %s." % (_state_words() if inside() else "outside at the rail, the airlock open behind you"))
	else:
		ops.say("Suited in the EVA airlock. The inner hatch shuts behind you, your tether is on the ring beside the outer hatch.")

## The drum and its passages stand beside the hatch wherever the spacewalk starts.
func stand_the_suit_room_outside() -> void:
	if not WfSuitRoomPlan.on() or suit_room != null:
		return
	suit_room = WfSuitRoom.new(false)
	ops.add_child(suit_room)
	suit_room.make_solid(WfEvaWorld.LAYER_WORLD)

func _build() -> void:
	if built():
		return
	var out: Vector3 = ops.world.rail_up
	cycle = WfAirlockCycle.new(spec)
	cycle.reached.connect(_tell_the_state)
	chamber = WfAirlockChamber.beside_the_trunk(spec, cycle, out)
	path = chamber.path
	ops.add_child(chamber)
	if ops.ship != null:
		chamber.take_the_place_of_the_fitting(ops.ship, WfSession.manifest(), true)
	if WfTrial.on("shut-hatch"):
		_behind = WfBehindTheHatch.new(self)
		ops.add_child(_behind)
	_hatch = chamber.make_solid(WfEvaWorld.LAYER_WORLD)
	ops.world.open_the_hatch_way(path.joins_u)
	for i in HOLDS.size():
		var u := float(spec["handholds_u"][i])
		ops.world.holds.append({"id": HOLDS[i], "p": path.point(u), "u": u, "kind": "lock", "label": "airlock handhold %d" % (i + 1)})
	ops.rail.follow(path)
	for i in 2:
		var piece := MeshInstance3D.new()
		var cord := CylinderMesh.new()
		cord.top_radius = STRAP_RADIUS_M
		cord.bottom_radius = STRAP_RADIUS_M
		cord.height = 1.0
		cord.radial_segments = 6
		cord.rings = 1
		piece.mesh = cord
		piece.material_override = ops._m(STRAP)
		piece.visible = false
		ops.add_child(piece)
		_strap.append(piece)

## Free exploration or another restart outside: the chamber stays behind as somebody who went out left it, empty and open.
func leave_open() -> void:
	if built():
		cycle.restore({"kpa": 0.0, "outer": 1.0, "outer_goal": WfAirlockCycle.OPEN, "filling": false})
		been_out = true
		homeward = true
		_step_solids()

## Somebody who started outside comes in through it as well: the hatch opens before them.
func open_for_somebody_outside() -> void:
	if built():
		return
	_build()
	cycle.restore({"kpa": 0.0, "filling": false})
	cycle.open_outer()
	been_out = true
	homeward = true

func record() -> Dictionary:
	if not built() or left_by_the_walk:
		return {}
	var on_the_rail: bool = ops.rail.settled()
	return {"u": ops.rail.place() if on_the_rail else ops.world.exit_hold["p"].x, "cycle": cycle.record(), "tether": ops.suit.tether_on and on_the_rail,
		"clip": [clip.x, clip.y, clip.z], "been_out": been_out, "homeward": homeward, "drone": WfDroneStation.kept(ops)}

func back_to(kept: Dictionary) -> void:
	if not built() or kept.is_empty():
		return
	cycle.restore(kept["cycle"])
	been_out = kept["been_out"]
	homeward = kept["homeward"]
	ops.rail.settle_at(float(kept["u"]))
	if inside():
		_clip_on(_chamber_ring())
	_step_solids()

# ---- what the hands can reach --------------------------------------------------------------------------------------------------------------------

func _hands_wait_at() -> float:
	return float(spec["suit_up_u"]) + float(spec["hands_wait_within_m"])

func hands_clear_of_the_hatch() -> bool:
	return ops.rail.place() <= _hands_wait_at() + 1e-3

## The run of rail that the hands may use now.
func run() -> Array:
	var far: float = ops.rail.far_end()
	if not inside():
		return [float(spec["suit_up_u"]) if open_behind() and fits_through_the_hatch() else path.joins_u, far]
	return [float(spec["suit_up_u"]), far if cycle.outer >= 1.0 and cycle.outer_goal == WfAirlockCycle.OPEN else _hands_wait_at()]

func fits_through_the_hatch() -> bool:
	return ops.drone_parked and not ops.backpack.worn and not ops.docked

func why_not_in() -> String:
	if ops.backpack.worn:
		return "The flight backpack does not fit through the hatch: put it back at the station first (%s)." % ops.key("evaops.backpack")
	if ops.docked:
		return "The drone does not fit through the hatch: stow it at the station first (%s)." % ops.key("evaops.dock")
	return "" if ops.drone_parked else "The drone is still out: bring it back and stow it at the station first (%s)." % ops.key("evaops.dock")

func at_the_end_of(run_now: Array, stick: float) -> void:
	if _reminder_s > 0.0:
		return
	if inside() and stick > 0.0 and ops.rail.place() >= float(run_now[1]) - 1e-3 and cycle.outer < 1.0:
		_reminder_s = REMINDER_EVERY_S
		ops.say("The outer hatch is shut. %s" % _next_words(), false)
	elif not inside() and stick < 0.0 and ops.rail.place() <= path.joins_u + 1e-3 and not fits_through_the_hatch():
		_reminder_s = REMINDER_EVERY_S
		ops.say(why_not_in(), false)

# ---- every step ----------------------------------------------------------------------------------------------------------------------------------

func step(dt: float) -> void:
	if not built():
		return
	_reminder_s = maxf(0.0, _reminder_s - dt)
	cycle.step(dt)
	if suit_room != null:
		suit_room.doors(cycle.inner, 0.0)
	_step_solids()
	if ops.rail.settled():
		_lead_the_tether()
	if ops.hold_id == ops.world.exit_hold["id"] and ops.rail.moving == 0 and ops.suit.held and not been_out:
		been_out = true
		homeward = true
		ops.say("Outside at the equipment station, on the same rail all the way. The drone waits in its socket beside you.")

func _step_solids() -> void:
	_hatch.disabled = cycle.outer > 0.0
	var collar: PhysicsBody3D = ops.world.get_node("HULL_COLLAR")
	if inside() != _collar_ignored:
		_collar_ignored = inside()
		if _collar_ignored:
			ops.suit.add_collision_exception_with(collar)
		else:
			ops.suit.remove_collision_exception_with(collar)

var _collar_ignored := false

func _chamber_ring() -> Vector3:
	return chamber.at(float(spec["tether_anchor_r_m"]), 0.98)

func _clip_on(at: Vector3) -> void:
	ops.suit.tether_on = true
	ops.suit.tether_anchor = at
	clip = at

## The strap is clipped on before the hatch opens, goes ahead of its end to the anchor in hand and back to the chamber's ring on the way in.
func _lead_the_tether() -> void:
	if inside():
		if not ops.suit.tether_on or clip != _chamber_ring():
			_clip_on(_chamber_ring())
		return
	if not ops.suit.tether_on or ops.suit.tether_anchor != clip:
		return
	if ops.suit.global_position.distance_to(clip) > ops.suit.tether_len - CLIP_FOLLOWS_BEFORE_THE_END_M:
		_clip_on(ops.rail.rail_point())
		ops.say("You clip the tether on again here before it runs out.")
	elif clip != _chamber_ring() and ops.hold_id == ops.world.exit_hold["id"]:
		_clip_on(_chamber_ring())

func _tell_the_state(state: String) -> void:
	match state:
		"CABIN":
			ops.say("Cabin pressure. %s" % ("Your stand waits in the suit room." if WfSuitRoomPlan.on() else "The suit can come off." if been_out else "You can start again or take the suit off."))
			homeward = false
		"VACUUM":
			ops.say("Vacuum: nothing stirs any more. The outer hatch can open.")
		"OUTER_OPEN":
			ops.say("The outer hatch is open. The rail runs out to the station without a gap.")
		"FILLING":
			ops.say("Air comes in: the wall tags stream away from the outer hatch.")
		"VENTING":
			ops.say("Air goes out: watch the wall tags and the gauge.")
		"OUTER_CLOSING":
			ops.say("The outer hatch shuts.")
	if inside() and ops.rail.settled() and state in ["CABIN", "VACUUM"]:
		ops._checkpoint()

# ---- the two buttons -----------------------------------------------------------------------------------------------------------------------------

func _inward() -> String:
	return "To the suit room" if WfSuitRoomPlan.on() else "Suit off"

func use_label() -> String:
	if not inside():
		return ""
	match cycle.state():
		"CABIN":
			return _inward() if been_out else "Depressurise"
		"VENTING", "FILLING", "OUTER_OPENING", "OUTER_CLOSING":
			return "Cancel"
		"VACUUM":
			return "Open hatch"
		"OUTER_OPEN":
			return "Shut hatch" if hands_clear_of_the_hatch() else ""
	return ""

func other_label() -> String:
	if not inside():
		return ""
	match cycle.state():
		"CABIN":
			return "Depressurise" if been_out else _inward()
		"VACUUM":
			return "Repressurise"
	return ""

func use() -> bool:
	return _do(use_label())

func use_other() -> bool:
	return _do(other_label())

func _do(what: String) -> bool:
	var refused := ""
	match what:
		"":
			return false
		"Suit off", "To the suit room":
			go_inside()
		"Depressurise":
			refused = WfSession.eva_hold()
			if refused == "":
				been_out = false
				refused = cycle.vent()
		"Repressurise":
			refused = cycle.fill()
		"Open hatch":
			refused = WfSession.eva_hold()
			if refused == "":
				refused = cycle.open_outer()
		"Shut hatch":
			cycle.shut_outer(homeward)
		"Cancel":
			_reverse()
	if refused != "":
		ops.say(refused, false)
	return true

func _reverse() -> void:
	match cycle.state():
		"VENTING":
			cycle.fill()
		"FILLING":
			if WfSession.eva_hold() != "":
				ops.say(WfSession.eva_hold(), false)
			else:
				cycle.vent()
		"OUTER_OPENING":
			cycle.shut_outer()
		"OUTER_CLOSING":
			if WfSession.eva_hold() != "":
				ops.say(WfSession.eva_hold(), false)
			else:
				cycle.open_outer()

## Back into the walk through the inner hatch, only at cabin pressure; the walk opens it.
func go_inside() -> bool:
	if not cycle.at_cabin_pressure() or cycle.inner > 0.0:
		ops.say("The inner hatch stays locked until the chamber has cabin pressure (%.0f of %.0f kPa)." % [cycle.kpa, cycle.cabin_kpa()], false)
		return false
	WfInspection.on_exterior_exit(ops)
	WfSession.walk = {"on": WfAirlockVisit.LINE_ID, "suited": WfSuitRoomPlan.on()}
	leave_the_record_behind()
	WfSession.switch("interior")
	return true

## In from anywhere outside at once. With a suit room the walk opens there, out of the suit; without one, where the visitor left it.
func leave_for_inside() -> void:
	leave_the_record_behind()
	if WfSuitRoomPlan.on():
		WfSession.walk = {"on": WfAirlockVisit.LINE_ID}

func leave_the_record_behind() -> void:
	left_by_the_walk = true
	WfSession.airlock = {}

const NOT_ON_THE_WAY := ["evaops.grab", "evaops.push", "evaops.boots", "evaops.tether", "evaops.backpack", "evaops.frame", "evaops.scenario",
	"evaops.helm", "evaops.drone", "evaops.dock", "evaops.next", "evaops.speed", "evaops.fast"]

## True when the passage dealt with the action itself.
func takes(id: String) -> bool:
	if not inside():
		return false
	if id == "evaops.interact":
		return use()
	if id == "evaops.go":
		return use_other()
	if id == "evaops.exit":
		go_inside()
		return true
	if id in NOT_ON_THE_WAY:
		ops.say("Not in the airlock: keep hold of the rail here. %s" % _next_words(), false)
		return true
	return false

func rail_goal() -> String:
	if inside():
		if cycle.state() != "OUTER_OPEN":
			return ""
		return HOLDS[0] if homeward else str(ops.world.exit_hold["id"])
	if not open_behind() or not ops.suit.held or ops.backpack.worn:
		return ""
	if WfInspection.active() and WfInspection.next_step() not in ["exit", "reenter"]:
		return ""
	if ops.hold_id != ops.world.exit_hold["id"] and ops.rail.goal_x == null and (ops.rail.place() > path.joins_u + 1e-3 or not fits_through_the_hatch()):
		return ops.world.exit_hold["id"]
	return HOLDS[0] if fits_through_the_hatch() else ""

func belongs_in_the_chamber(item: Node) -> bool:
	return chamber.is_ancestor_of(item) or ops.suit_vis.is_ancestor_of(item) or item is MeshInstance3D and item in _strap

func go_label() -> String:
	if other_label() != "":
		return other_label()
	return "To the airlock" if ops.rail.goal_x == null and rail_goal() == HOLDS[0] else ""

# ---- words ---------------------------------------------------------------------------------------------------------------------------------------

func _state_words() -> String:
	return {"CABIN": "in the airlock at cabin pressure", "VENTING": "in the airlock, the air is going out", "VACUUM": "in the airlock, in vacuum",
		"OUTER_OPEN": "in the airlock, the outer hatch is open", "FILLING": "in the airlock, the air is coming in"}.get(cycle.state(), "in the airlock")

func _next_words() -> String:
	var use_key: String = ops.key("evaops.interact")
	var go_key: String = ops.key("evaops.go")
	match cycle.state():
		"INNER_CLOSING", "INNER_OPENING", "INNER_OPEN":
			return "The inner hatch is shutting."
		"CABIN":
			if WfSuitRoomPlan.on():
				return "%s opens the way to the suit room; %s lets the air out." % ([use_key, go_key] if been_out else [go_key, use_key])
			return "%s takes the suit off and leads back into the trunk." % use_key if been_out else "%s lets the air out; %s takes the suit off again." % [use_key, go_key]
		"VENTING":
			return "Wait for vacuum. %s brings the air back." % use_key
		"VACUUM":
			return "%s opens the outer hatch; %s brings the air back." % [use_key, go_key]
		"OUTER_OPENING":
			return "The outer hatch opens. %s shuts it again." % use_key
		"OUTER_OPEN":
			if ops.rail.goal_x != null:
				return "Hand over hand along the rail. %s stops, and so does the stick." % go_key
			if not homeward:
				return "%s takes you out along the rail, hand over hand, or move forward yourself. Move back to return." % go_key
			return "%s shuts the outer hatch, then the air comes in." % use_key if hands_clear_of_the_hatch() else "%s takes you in to handhold 1." % go_key
		"OUTER_CLOSING":
			return "The outer hatch shuts%s. %s opens it again." % [", then the air comes in" if cycle.fill_once_shut else "", use_key]
		"FILLING":
			return "Wait for cabin pressure. %s lets the air out again." % use_key
	return ""

func has_a_card() -> bool:
	return inside() or open_behind() and ops.suit.held and not ops.backpack.worn and not WfInspection.active()

func card() -> String:
	if inside():
		return "EVA AIRLOCK · %.0f kPa · %s\n%s" % [cycle.kpa, _hatch_words(), _next_words()]
	var head := "OUTSIDE · the airlock is open behind you\n"
	if ops.rail.goal_x != null:
		return head + "Hand over hand along the rail. %s stops, and so does the stick." % ops.key("evaops.go")
	if ops.hold_id != ops.world.exit_hold["id"]:
		return head + "The station and the hatch are aft along the rail: %s." % ops.key("evaops.go")
	if ops.docked:
		return head + "The drone is on your back. Go where you like; %s stows it again before you go in." % ops.key("evaops.dock")
	if ops.drone_parked:
		return head + "%s takes the drone from its socket. %s leads back in along the rail." % [ops.key("evaops.dock"), ops.key("evaops.go")]
	return head + ("The drone flies to its socket." if ops.drone_station.stowing else "The drone is on its way. Keep hold of the rail.")

func _hatch_words() -> String:
	return {"OUTER_OPEN": "outer hatch open", "OUTER_OPENING": "outer hatch opening", "OUTER_CLOSING": "outer hatch closing",
		"INNER_CLOSING": "inner hatch closing", "VENTING": "air going out", "FILLING": "air coming in", "VACUUM": "vacuum"}.get(cycle.state(), "cabin air")

func touch_state() -> Dictionary:
	var acts := []
	if use_label() != "":
		acts.append(["evaops.interact", use_label(), "primary_game"])
	if other_label() != "":
		acts.append(["evaops.go", other_label(), "game"])
	elif not ops._rail_goal().is_empty():
		acts.append(["evaops.go", ops._go_label(), "primary_game" if not homeward or not hands_clear_of_the_hatch() else "game"])
	return {"move": "2d", "look": true, "actions": acts, "menu": [["evaops.map", "Map"], ["evaops.exit", "Inside"], ["evaops.details", "All readings: %s" % ("on" if ops.hud.shows_details else "off")], ["evaops.camera", "Camera: next view"],
			["evaops.checkpoint", "Back to checkpoint"], ["evaops.reset", "Refill and start again"]],
		"help": ["Left thumb: forward and back move your hands along the rail.", "Right thumb: look around.",
			"The hatches wait for the pressure: the outer one opens only in vacuum, the inner one only at cabin pressure."],
		"probe": ops.touch_probe, "panels": ops.hud.panels()}

# ---- view ----------------------------------------------------------------------------------------------------------------------------------------

## Third person within the chamber: behind and beside the astronaut, never through a wall.
func look(cam: Camera3D, chest: Vector3, body: Basis, yaw: float, pitch: float, distance_m: float) -> void:
	var back := body * Basis(Vector3.UP, yaw + PI) * Basis(Vector3.RIGHT, pitch) * Vector3(0, 0, minf(distance_m, VIEW_FROM_M))
	var eye := chest
	for i in range(1, VIEW_STEPS + 1):
		var further := chest + back * float(i) / VIEW_STEPS
		if not _free_for_the_view(further) or chamber.open_leaf_stands_between(chest, further):
			break
		eye = further
	eye = ops._in_front_of_obstacles(chest, eye)
	cam.global_transform = Transform3D(Basis.IDENTITY, eye).looking_at(eye - back, body.y)

func _free_for_the_view(at: Vector3) -> bool:
	var r := (at - chamber.foot).dot(chamber.out)
	var aside := (at - chamber.foot - chamber.out * r).length()
	var wall := _m("clear_radius_m") - VIEW_CLEAR_OF_WALLS_M
	if r > _m("outer_bulkhead_r_m") - VIEW_CLEAR_OF_WALLS_M:
		wall = _m("outer_opening_radius_m") - VIEW_CLEAR_OF_WALLS_M if cycle.outer >= 1.0 else 0.0
		if r > float(spec["shell_r_m"][1]) + VIEW_CLEAR_OF_WALLS_M:
			wall = INF
	return r > _m("inner_bulkhead_r_m") + VIEW_CLEAR_OF_WALLS_M and aside < wall

func _m(field: String) -> float:
	return float(spec[field])

func ease_the_view(cam: Camera3D, dt: float) -> void:
	if not built():
		return
	if inside() != _was_inside:
		_was_inside = inside()
		if Vector2(ops.cam_yaw, ops.cam_pitch).is_equal_approx(_view_set):
			_set_the_view(VIEW_IN_THE_CHAMBER if inside() else VIEW_AT_THE_STATION)
		_view_eased = 0.0 if not _view_from.origin.is_zero_approx() and _view_from.origin.distance_to(cam.global_position) < VIEW_FROM_M * 4.0 else 1.0
	_view_eased = minf(1.0, _view_eased + dt / VIEW_EASES_S)
	if _view_eased < 1.0:
		cam.global_transform = _view_from.interpolate_with(cam.global_transform.orthonormalized(), smoothstep(0.0, 1.0, _view_eased))
	_view_from = cam.global_transform.orthonormalized()

func turn_the_view_once_inside() -> void:
	_view_set = Vector2(ops.cam_yaw, ops.cam_pitch)

func _set_the_view(yaw_and_pitch: Vector2) -> void:
	_view_set = yaw_and_pitch
	ops.cam_yaw = yaw_and_pitch.x
	ops.cam_pitch = yaw_and_pitch.y

const VIEW_IN_THE_CHAMBER := Vector2(0.55, -0.12)
const VIEW_AT_THE_STATION := Vector2(0.0, -0.35)
var _view_set := Vector2.INF

func draw_the_strap() -> void:
	if not built():
		return
	var shown: bool = ops.suit.tether_on and ops.suit.tether_anchor == clip
	for piece in _strap:
		piece.visible = shown
	if not shown:
		return
	var waist: Vector3 = ops.smooth.suit_frame() * Vector3(0.12, 1.0, 0.16)
	var rim := chamber.at(float(spec["shell_r_m"][1]) + 0.05, _m("outer_opening_radius_m") - 0.04)
	var over_the_rim := clip == _chamber_ring() and (waist - chamber.foot).dot(chamber.out) > float(spec["shell_r_m"][1])
	_stretch(_strap[0], clip, rim if over_the_rim else waist)
	_strap[1].visible = over_the_rim
	if over_the_rim:
		_stretch(_strap[1], rim, waist)

func _stretch(piece: MeshInstance3D, a: Vector3, b: Vector3) -> void:
	var along := b - a
	if along.length() < 1e-3:
		piece.visible = false
		return
	var y := along.normalized()
	var x := y.cross(Vector3.RIGHT if absf(y.x) < 0.9 else Vector3.UP).normalized()
	piece.global_transform = Transform3D(Basis(x, along, x.cross(y)), (a + b) * 0.5)
