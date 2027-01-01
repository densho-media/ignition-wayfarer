class_name WfSuitRoomVisit
extends WfAirlockVisit
## The walk's way outside through the suit room (WfSuitRoomPlan): from the trunk round the airlock into the drum, into a suit from behind, the
## checks, soles first into the airlock, and from there the same pressure cycle as ever. Every way back in ends in the drum, out of the suit.

enum {TO_THE_ROOM, OPENING, CLIMBING_IN, SHUTTING, CHECKING, SUITED, HOMEWARD, UNSEALING, CLIMBING_OUT, HANGING_UP}

const FACES_IN_S := 0.35
const SUIT_HIDDEN_FROM := 0.72
const SEES_WITHIN_M := 12.0
const LOOKS_AT_A_SUIT_FROM_S := 1.5
const FACES_IT := 0.995

var room: WfSuitRoom = null
var step := TO_THE_ROOM
var suit := 0
var checks: WfSuitChecks = null
var _pace: Dictionary
var _trunk_door := 0.0
var _trunk_door_goal := 0.0
var _back_open := 0.0
var _fetching := false
var _tick_s := 1.0 / 60.0
var _sees_outside_m := 0.0
var _greeted := false

func _init(p_host: WfExcursion, passage: Dictionary) -> void:
	super(p_host, passage)
	_pace = WfSuitRoomPlan.plan()["pace"]
	suit = WfSuitRoomPlan.worn()
	_tick_s = 1.0 / Engine.physics_ticks_per_second

func _physics_process(dt: float) -> void:
	super(dt)
	_trunk_door = move_toward(_trunk_door, _trunk_door_goal, dt / float(_pace["trunk_door_s"]))
	if on_the_way():
		_go_on_with_the_suit(dt)
	elif step != TO_THE_ROOM:
		_leave_everything()

func _process(dt: float) -> void:
	super(dt)
	if room == null:
		return
	room.doors(cycle.inner, _trunk_door)
	_look_no_further_than_the_walls()
	if step == TO_THE_ROOM:
		room.point_out(_nearest_suit() if at_the_suit() else -1)
		_turn_to_the_suits(dt)
	elif step in [OPENING, CLIMBING_IN, SHUTTING, CLIMBING_OUT, HANGING_UP]:
		_face(WfSuitRoomPlan.faces(suit), dt)
	for i in room.suits.size():
		room.suits[i].visible = i != suit or not _wears_it()
		room.suits[i].open_back(_back_open if i == suit else 0.0)

## Whoever floats in would end up facing the bare end wall: the last bit of the way turns the eyes to a suit's open back.
func _turn_to_the_suits(dt: float) -> void:
	if not inside():
		_greeted = false
	elif not _greeted and host.ls > host.line.length() - LOOKS_AT_A_SUIT_FROM_S:
		_face(WfSuitRoomPlan.faces(suit), dt)
		_greeted = at_the_suit() and (-host.look_basis().z).dot(WfSuitRoomPlan.faces(suit)) > FACES_IT

func draw_the_chamber() -> void:
	if chamber != null:
		return
	super()
	room = WfSuitRoom.new(true)
	add_child(room)
	room.open_the_trunk(host.ship, host.manifest)
	_hang_the_suits()

## Between shut walls the rest of the ship behind them is not drawn.
func _look_no_further_than_the_walls() -> void:
	if _sees_outside_m == 0.0:
		_sees_outside_m = host.camera.far
	host.camera.far = SEES_WITHIN_M if on_the_way() and place() != "trunk" else _sees_outside_m

func _hang_the_suits() -> void:
	if _fetching:
		return
	_fetching = true
	if not WfHangingSuit.can_be_built():
		await WfPacks.fetch_optional("eva")
	if WfHangingSuit.can_be_built():
		var model := await WfHangingSuit.build(room)
		if model != null:
			room.hang_up(model)

# ---- where the visitor is ------------------------------------------------------------------------------------------------------------------------

func at_the_suit() -> bool:
	return step == TO_THE_ROOM and super()

func place() -> String:
	if step == TO_THE_ROOM:
		return "suit room" if inside() else "trunk"
	return "EVA airlock" if step in [SUITED, HOMEWARD] and WfSuitRoomPlan.is_in_the_lock(host.line.at(host.ls)[0]) else "suit room"

func on_the_rail_to_it() -> String:
	return "To the door of the suit room."

func hatch_open() -> bool:
	match step:
		TO_THE_ROOM, OPENING:
			return _trunk_door >= 1.0
		SUITED, HOMEWARD:
			return super()
	return true

func leads_to_the_trunk() -> bool:
	return step == TO_THE_ROOM

func leave_for_the_trunk() -> void:
	_trunk_door_goal = 0.0

func page() -> WfTrainingConsole:
	return checks if checks != null and checks.visible else null

func in_the_airlock() -> bool:
	return step == SUITED and host.ls > host.line.length() - 0.02

func _at_the_stand() -> bool:
	return step == SUITED and host.ls < 0.02

func _wears_it() -> bool:
	match step:
		CLIMBING_IN:
			return host.ls > host.line.length() * SUIT_HIDDEN_FROM
		CLIMBING_OUT:
			return host.ls < host.line.length() * (1.0 - SUIT_HIDDEN_FROM)
		TO_THE_ROOM, OPENING, HANGING_UP:
			return false
	return true

## The suit whose back the visitor looks at.
func _nearest_suit() -> int:
	var look := -host.look_basis().z
	var best := 0
	for i in WfSuitRoomPlan.plan()["stands"].size():
		if WfSuitRoomPlan.faces(i).dot(look) > WfSuitRoomPlan.faces(best).dot(look):
			best = i
	return best

# ---- what a press does ---------------------------------------------------------------------------------------------------------------------------

func _into_the_suit() -> String:
	return "Use · climb into the suit"

func use_label() -> String:
	if in_reach():
		return "Use · into the suit room"
	if at_the_suit():
		return _into_the_suit()
	if in_the_airlock() and not suiting:
		return "Use · shut the hatch"
	return "Use · climb out" if _at_the_stand() else ""

func use() -> String:
	if suit_view != null:
		return super()
	if page() != null:
		checks.go_on()
		return "suit check"
	match use_label():
		"Use · into the suit room":
			draw_the_chamber()
			_trunk_door_goal = 1.0
			host.branch_line = LINE_ID
			host.branch_to = float(host.line.marks[LINE_ID])
			return "branch AIRLOCK"
		"Use · climb into the suit":
			suit = _nearest_suit()
			WfSuitRoomPlan.wear(suit)
			step = OPENING
			host.branch_to = host.ls
			return "suit up"
		"Use · shut the hatch":
			return _suit_up()
		"Use · climb out":
			_climb_out()
			return "climb out"
	return ""

func step_text() -> String:
	var on := host.key("player.move_forward")
	var use_key := host.key("exc.use")
	match step:
		TO_THE_ROOM:
			if at_the_suit() and host.map_goal.is_elsewhere_inside():
				return "Hold %s: back to the trunk, then on to: %s." % [host.key("player.move_back"), WfShipPlaces.title_in_full(WfMapGoal.place())]
			if at_the_suit():
				return "Six suits hang with their backs open to you. Look at one and press %s to climb in%s." % [use_key, _look_first()]
			return "Hold %s: float round the airlock into the suit room." % on if hatch_open() else "The door to the suit room opens."
		SUITED:
			if in_the_airlock():
				return "The hatch to the suit room shuts." if suiting else "The EVA airlock. Press %s: the hatch behind you shuts." % use_key
			return "Hold %s: float into the airlock, soles first." % on if hatch_open() else "The hatch to the airlock opens."
		HOMEWARD:
			if hatch_open() and host.map_goal.is_elsewhere_inside():
				return "You float back to your stand."
			return "Hold %s: float back to your stand." % on if hatch_open() else "The hatch to the suit room opens."
		CLIMBING_IN:
			return "Feet first, then duck your head."
		UNSEALING, CLIMBING_OUT:
			return "The stand holds the suit. Out the way you came in."
	return ""

# ---- in and out of the suit ----------------------------------------------------------------------------------------------------------------------

func _go_on_with_the_suit(dt: float) -> void:
	var swing := dt / float(_pace["back_hatch_s"])
	match step:
		OPENING:
			_back_open = move_toward(_back_open, 1.0, swing)
			if _back_open >= 1.0:
				_carried_along(WfSuitRoomPlan.climb_way(suit, _tick_s), CLIMBING_IN)
		CLIMBING_IN:
			if _has_arrived():
				step = SHUTTING
		SHUTTING:
			_back_open = move_toward(_back_open, 0.0, swing)
			if _back_open <= 0.0:
				step = CHECKING
				_show_the_checks()
		CHECKING:
			checks.step(dt)
		HOMEWARD:
			if _has_arrived():
				cycle.shut_inner()
				_climb_out()
			elif host.map_goal.is_elsewhere_inside():
				host.branch_to = host.line.length()
		UNSEALING:
			_back_open = move_toward(_back_open, 1.0, swing)
			if _back_open >= 1.0:
				_carried_along(WfSuitRoomPlan.climb_out_way(suit, _tick_s), CLIMBING_OUT)
		CLIMBING_OUT:
			if _has_arrived():
				step = HANGING_UP
		HANGING_UP:
			_back_open = move_toward(_back_open, 0.0, swing)
			if _back_open <= 0.0:
				_stand_in_the_room()

func _has_arrived() -> bool:
	return host.ls >= host.line.length() - 1e-3 and absf(host.lv) < 1e-6

func _take(way: WfLine, then: int, at_s := 0.0) -> void:
	step = then
	host.branch_to = -1.0
	host.lines[LINE_ID] = way
	host.enter_line(LINE_ID, at_s)

## The hands know the way: nobody has to hold a key while climbing.
func _carried_along(way: WfLine, then: int) -> void:
	_take(way, then)
	host.branch_to = way.length()

func _show_the_checks() -> void:
	if checks == null:
		checks = WfSuitChecks.new()
		checks.stand_over(host.layer)
		checks.released.connect(_float_off)
		checks.climbs_out.connect(_climb_out)
		checks.left_by_key.connect(_climb_out)
	checks.back_open = 0.0
	checks.begin_for(suit, float(_pace["check_s"]))

func _float_off() -> void:
	var refused := cycle.open_inner()
	if refused != "":
		host.say(refused)
		return
	checks.close()
	_take(WfSuitRoomPlan.suited_way(suit, _tick_s), SUITED)

func _climb_out() -> void:
	if checks != null:
		checks.close()
	cycle.shut_inner()
	step = UNSEALING
	host.branch_to = host.ls

func _trunk_way() -> WfLine:
	var board: WfLine = host.lines["BOARD"]
	return WfSuitRoomPlan.trunk_way(board.at(float(board.marks[LINE_ID]))[0], _tick_s)

func _stand_in_the_room() -> void:
	var way := _trunk_way()
	_take(way, TO_THE_ROOM, way.length())

## Somebody who starts anew somewhere else leaves the suit where it hangs.
func _leave_everything() -> void:
	if checks != null:
		checks.close()
	step = TO_THE_ROOM
	_back_open = 0.0
	cycle.shut_inner()
	host.branch_to = -1.0
	host.lines[LINE_ID] = _trunk_way()

## Suited in the airlock after a spacewalk that came back through it; otherwise in the middle of the room.
func arrive(_at_s: float) -> float:
	draw_the_chamber()
	suiting = false
	suit = WfSuitRoomPlan.worn()
	_back_open = 0.0
	_trunk_door = 1.0
	_trunk_door_goal = 1.0
	if checks != null:
		checks.close()
	if bool(WfSession.walk.get("suited", false)):
		cycle.open_inner()
		_take(WfSuitRoomPlan.home_way(suit, _tick_s), HOMEWARD)
		_face(host.line.tangent(0.0), INF)
	else:
		host.arrival = WfViewCarry.new()
		cycle.shut_inner()
		_stand_in_the_room()
		_face(WfSuitRoomPlan.faces(suit), INF)
	return host.ls

func _face(direction: Vector3, dt: float) -> void:
	host._look_rest_s = 0.0
	var view := host._look_along(direction)
	var share := 1.0 - exp(-dt / FACES_IN_S)
	host.yaw = lerp_angle(host.yaw, view.x, share)
	host.pitch = lerpf(host.pitch, view.y, share)
