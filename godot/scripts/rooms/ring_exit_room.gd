class_name WfRingExitRoom
extends RefCounted
## The room under ring A's roof hatch as the way outside: into a suit from behind, the checks, the bay's front shut and the air out, then the
## hatch above. The room itself is the air lock and holds the interlocks of one (WfAirlockCycle): front and hatch are never open together.
## Practice and emergencies only (package `ring_exit`, PROTOTYPE, SIMULATION_ONLY).

enum {FREE, OPENING, CLIMBING_IN, SHUTTING, CHECKING, SEALING, AIR_OUT, HATCH_OPENS, BELOW_THE_HATCH, HATCH_SHUTS, AIR_IN, FRONT_OPENS, UNSEALING, CLIMBING_OUT, HANGING_UP}

const CAME_IN := "from_the_roof"
const RING := 0
const REACH_M := 1.35
const CHEST_ABOVE_DECK_M := 1.3
const HANGS_WITHIN_M := 14.0
const STEPS_IN_FROM_M := 0.72
const CLIMBS_S := 1.8
const FACES_IN_S := 0.35
const LOOKS_AHEAD_OF_THE_HATCH := 0.45

var step_now := FREE
var suit := 0
var checks: WfSuitChecks = null
var suits: Array[WfHangingSuit] = []
var cover: WfRoofHatch
var cycle: WfAirlockCycle

var _host: WfExcursion
var _exit: Dictionary
var _ring: Dictionary
var _centre: Vector3
var _bay: Dictionary
var _back_open := 0.0
var _climbed := 0.0
var _climbs_from: Vector3
var _saw_from_behind := true
var _fetching := false
var _pace: Dictionary

static func of(host: WfExcursion, by_source: Dictionary) -> WfRingExitRoom:
	var package: Dictionary = WfEvaPkg.load_package().get("ring_exit", {})
	return WfRingExitRoom.new(host, package, by_source) if package.has("room") and not WfSuitRoomPlan.plan().is_empty() else null

func _init(host: WfExcursion, package: Dictionary, by_source: Dictionary) -> void:
	_host = host
	_exit = package
	_ring = host.frames[host.ring_ids[RING]]
	_centre = Vector3.RIGHT * float(package["centre_x_m"])
	_pace = WfSuitRoomPlan.plan()["pace"]
	cover = WfRoofHatch.of(package["hatch"], by_source)
	_begin_with_air()
	for bay in host.bay_fronts.bays:
		if bay["id"] == package["room"]["place"]:
			_bay = bay

func _begin_with_air() -> void:
	cycle = WfAirlockCycle.new(WfAirlockVisit.package())
	cycle.inner = 1.0
	cycle.inner_goal = WfAirlockCycle.OPEN

# where things are, index pose ---------------------------------------------------------------------------------------------------------------------

func _deck_at(i: int) -> Vector3:
	return _centre + WfEvaPkg.v(_exit["room"]["stands"][i]["at"])

func _looks(i: int) -> Vector3:
	return WfEvaPkg.v(_exit["room"]["stands"][i]["looks"])

func _behind(i: int) -> Vector3:
	return _deck_at(i) - _looks(i) * STEPS_IN_FROM_M

func _hatch_at() -> Vector3:
	return _centre + WfEvaPkg.v(_exit["hatch"]["p"])

static func _up(at: Vector3) -> Vector3:
	return -Vector3(0.0, at.y, at.z).normalized()

func _stand(i: int) -> Transform3D:
	var up := _up(_deck_at(i))
	return Transform3D(Basis(up.cross(_looks(i)).normalized(), up, _looks(i)), _deck_at(i) - _ring["rest"])

func _in_the_ring() -> bool:
	return _host.move == "WALK" and WfFrames.ring_index(_host.walk_zone) == RING

func _nearest_suit() -> int:
	var here := _host.actor.global_position
	return 0 if here.distance_to(_behind(0)) < here.distance_to(_behind(1)) else 1

# what the walk asks -------------------------------------------------------------------------------------------------------------------------------

func busy() -> bool:
	return step_now != FREE

func page() -> Control:
	return checks if checks != null and checks.visible else null

func place_of_the_suits() -> Vector3:
	return _deck_at(_nearest_suit()) + _up(_deck_at(_nearest_suit())) * CHEST_ABOVE_DECK_M

func place_in_reach() -> Vector3:
	return _deck_at(_nearest_suit())

func use_label() -> String:
	match step_now:
		FREE:
			var at := _host.actor.global_position
			return "Use · climb into the suit" if _in_the_ring() and not _host._training() and not suits.is_empty() and at.distance_to(_host._feet_on(_behind(_nearest_suit()))) < REACH_M else ""
		BELOW_THE_HATCH:
			return "Use · climb out"
		SEALING, AIR_OUT:
			return "Use · stop, air back in"
	return ""

func ops_label() -> String:
	if step_now == BELOW_THE_HATCH:
		return "Shut the hatch"
	return "Take the suit apart" if step_now == FREE and use_label() != "" else ""

func use() -> String:
	if page() != null:
		checks.go_on()
		return "suit check"
	match use_label():
		"Use · climb into the suit":
			_climb_in()
			return "suit up"
		"Use · climb out":
			return _leave()
		"Use · stop, air back in":
			_let_the_air_in()
			return "air back in"
	return ""

func ops() -> String:
	match ops_label():
		"Shut the hatch":
			_let_the_air_in()
			return "shut the hatch"
		"Take the suit apart":
			_host.airlock_visit.take_the_suit_apart(use)
			return "take the suit apart"
	return ""

func step_text() -> String:
	match step_now:
		CLIMBING_IN: return "Feet first, then duck your head."
		SEALING: return "The front of the room comes down behind you. This room is the air lock now."
		AIR_OUT: return "The air goes out: %d kPa." % roundi(cycle.kpa)
		HATCH_OPENS: return "The hatch in the roof slides aside."
		BELOW_THE_HATCH: return "Up through the roof. The ring still turns: hold on, clipped twice."
		HATCH_SHUTS: return "The hatch slides shut above you."
		AIR_IN: return "The air comes back: %d of %d kPa." % [roundi(cycle.kpa), roundi(cycle.cabin_kpa())]
		FRONT_OPENS: return "The front goes up."
		UNSEALING, CLIMBING_OUT: return "The stand holds the suit. Out the way you came in."
	return ""

# every tick ---------------------------------------------------------------------------------------------------------------------------------------

func step(dt: float) -> void:
	if suits.is_empty() and _in_the_ring() and _host.actor.global_position.distance_to(_deck_at(0)) < HANGS_WITHIN_M:
		_hang_the_suits()
	if step_now == FREE:
		return
	if not _in_the_ring():
		_leave_everything()
		return
	cycle.step(dt)
	if cycle.inner_goal == WfAirlockCycle.SHUT:
		cycle.inner = 1.0 - float(_bay["shut"])
	cover.open(cycle.outer)
	_go_on(dt)
	_show_the_suits()

func _go_on(dt: float) -> void:
	var swing := dt / float(_pace["back_hatch_s"])
	match step_now:
		OPENING:
			_back_open = move_toward(_back_open, 1.0, swing)
			if _back_open >= 1.0:
				_climbs_from = _host.actor.global_position
				_climbed = 0.0
				step_now = CLIMBING_IN
		CLIMBING_IN:
			_climbed = move_toward(_climbed, 1.0, dt / CLIMBS_S)
			_move_the_body(_climbs_from.lerp(_host._feet_on(_behind(suit)), clampf(_climbed * 2.0, 0.0, 1.0)).lerp(_host._feet_on(_deck_at(suit)), clampf(_climbed * 2.0 - 1.0, 0.0, 1.0)))
			_face(_looks(suit), dt)
			if _climbed >= 1.0:
				step_now = SHUTTING
		SHUTTING:
			_back_open = move_toward(_back_open, 0.0, swing)
			if _back_open <= 0.0:
				step_now = CHECKING
				_show_the_checks()
		CHECKING:
			checks.step(dt)
		SEALING:
			if float(_bay["shut"]) >= WfBayFronts.LATCHED:
				cycle.vent()
				step_now = AIR_OUT
		AIR_OUT:
			if cycle.in_vacuum() and cycle.open_outer() == "":
				step_now = HATCH_OPENS
		HATCH_OPENS:
			_face(_towards_the_hatch(), dt)
			if cycle.outer >= 1.0:
				step_now = BELOW_THE_HATCH
		HATCH_SHUTS:
			_face(_towards_the_hatch(), dt)
			if cycle.outer <= 0.0:
				step_now = AIR_IN
		AIR_IN:
			_face(_looks(suit), dt)
			if cycle.at_cabin_pressure() and cycle.open_inner() == "":
				_host.bay_fronts.seal(_bay, false)
				step_now = FRONT_OPENS
		FRONT_OPENS:
			_face(_looks(suit), dt)
			if float(_bay["shut"]) <= 0.0:
				step_now = UNSEALING
		UNSEALING:
			_back_open = move_toward(_back_open, 1.0, swing)
			if _back_open >= 1.0:
				_climbed = 1.0
				step_now = CLIMBING_OUT
		CLIMBING_OUT:
			_climbed = move_toward(_climbed, 0.0, dt / CLIMBS_S)
			_move_the_body(_host._feet_on(_behind(suit)).lerp(_host._feet_on(_deck_at(suit)), _climbed))
			if _climbed <= 0.0:
				step_now = HANGING_UP
		HANGING_UP:
			_back_open = move_toward(_back_open, 0.0, swing)
			if _back_open <= 0.0:
				_stand_free()

func _move_the_body(to: Vector3) -> void:
	_host._stand_at(to)

func _towards_the_hatch() -> Vector3:
	return (_up(_deck_at(suit)) + (_looks(suit) * LOOKS_AHEAD_OF_THE_HATCH)).normalized()

func _face(direction: Vector3, dt: float) -> void:
	_host._look_rest_s = 0.0
	var view := _host._look_along(direction)
	var share := 1.0 - exp(-dt / FACES_IN_S)
	_host.yaw = lerp_angle(_host.yaw, view.x, share)
	_host.pitch = lerpf(_host.pitch, view.y, share)

# into the suit and out ----------------------------------------------------------------------------------------------------------------------------

func _climb_in() -> void:
	suit = _nearest_suit()
	_see_through_the_visor()
	step_now = OPENING

func _see_through_the_visor() -> void:
	_saw_from_behind = _host.view_out
	_host.view_out = false

func _show_the_checks() -> void:
	if checks == null:
		checks = WfSuitChecks.new()
		checks.leads_to = "Shut the room"
		checks.stand_over(_host.layer)
		checks.released.connect(_seal_the_room)
		checks.climbs_out.connect(_climb_out)
		checks.left_by_key.connect(_climb_out)
	checks.back_open = 0.0
	checks.begin_for(suit, float(_pace["check_s"]))

func _seal_the_room() -> void:
	if WfSession.eva_hold() != "":
		_host.say(WfSession.eva_hold())
		_climb_out()
		return
	checks.close()
	cycle.shut_inner()
	_host.bay_fronts.seal(_bay, true)
	step_now = SEALING

func _climb_out() -> void:
	if checks != null:
		checks.close()
	step_now = UNSEALING

func _let_the_air_in() -> void:
	if step_now == BELOW_THE_HATCH:
		cycle.shut_outer(true)
		step_now = HATCH_SHUTS
	else:
		cycle.fill()
		step_now = AIR_IN

func _leave() -> String:
	if WfSession.eva_hold() != "":
		_host.say(WfSession.eva_hold())
		return "held inside"
	WfSession.ring_exit = {"suit": suit, "outside": {}}
	WfSession.switch("exterior")
	return "climb out"

func _stand_free() -> void:
	step_now = FREE
	_host.view_out = _saw_from_behind
	_begin_with_air()
	_show_the_suits()

## Somebody who starts anew somewhere else finds the room as it always stands: air in it, front up, hatch shut, both suits on their stands.
func _leave_everything() -> void:
	if checks != null:
		checks.close()
	_back_open = 0.0
	cover.open(0.0)
	_host.bay_fronts.seal(_bay, false)
	_stand_free()

## The walk opens again. Whoever came down through the roof hatch stands suited below it; everybody else left the suit behind.
func arrive() -> void:
	if not bool(WfSession.walk.get(CAME_IN, false)):
		if busy():
			_leave_everything()
		return
	WfSession.walk.erase(CAME_IN)
	suit = int(WfSession.ring_exit.get("suit", 0))
	WfSession.ring_exit = {}
	_move_the_body(_host._feet_on(_deck_at(suit)))
	if not busy():
		_see_through_the_visor()
	_back_open = 0.0
	cycle.restore({"kpa": 0.0, "outer": 1.0, "outer_goal": WfAirlockCycle.OPEN, "filling": false})
	cycle.shut_outer(true)
	cover.open(1.0)
	_host.bay_fronts.seal(_bay, true)
	_host.bay_fronts.set_shut(_bay, WfBayFronts.LATCHED)
	step_now = HATCH_SHUTS
	_face(_towards_the_hatch(), INF)
	_show_the_suits()

# the suits on their stands ------------------------------------------------------------------------------------------------------------------------

func _hang_the_suits() -> void:
	if _fetching:
		return
	_fetching = true
	if not WfHangingSuit.can_be_built():
		await WfPacks.fetch_optional("eva")
	if not WfHangingSuit.can_be_built():
		return
	var first := await WfHangingSuit.build(_host)
	if first == null:
		return
	var hung: Array[WfHangingSuit] = [first, first.another()]
	for i in hung.size():
		hung[i].transform = _stand(i)
		(_ring["node"] as Node3D).add_child(hung[i])
	suits = hung
	_show_the_suits()

func _worn() -> bool:
	return step_now in [SHUTTING, CHECKING, SEALING, AIR_OUT, HATCH_OPENS, BELOW_THE_HATCH, HATCH_SHUTS, AIR_IN, FRONT_OPENS, UNSEALING] \
		or step_now in [CLIMBING_IN, CLIMBING_OUT] and _climbed > 0.7

func _show_the_suits() -> void:
	for i in suits.size():
		suits[i].visible = i != suit or not _worn()
		suits[i].open_back(_back_open if i == suit else 0.0)
