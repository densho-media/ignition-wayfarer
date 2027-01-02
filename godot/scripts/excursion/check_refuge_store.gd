class_name WfRefugeStoreCheck
extends RefCounted
## The refuge and the storeroom (#452, -- --check-refuge-store --with-refuge-store [--touch] [--only=weightless|thrust]): into both rooms, round them and out again, on and
## back, weightless and under thrust, by the visitor's own keys or, with --touch, by fingers on the stick and the buttons; the storeroom's hatch
## shut from inside and opened again. Prints one WF_GODOT_REFUGE_STORE line and quits.

const UNDER_THRUST := "thrust"
const STATES := ["weightless", UNDER_THRUST]
const WINDOW := Vector2i(1280, 720)
const WAY_S := 90.0
const HATCH_S := 15.0
const BODY_SETTLES_TICKS := 3
const STEP_ALLOWED_M := 0.08
const STICK_AT := Vector2(0.15, 0.7)
const STICK_PUSH_PX := 80.0
const FINGER_ON_THE_STICK := 0
const FINGER_ON_A_BUTTON := 1

var h: WfExcursion
var visit: WfRefugeStoreVisit
var by_touch := false
var fails: Array = []
var notes := {}
var _strayed_m := 0.0

func run(host: WfExcursion) -> void:
	h = host
	visit = h.refuge_store
	by_touch = WfInput.compact()
	h.get_tree().root.size = WINDOW
	WfInput.touch_intro_done = true
	await _ticks(30)
	if visit == null:
		fails.append("the visit is not there")
	else:
		_begins_where_the_switch_says()
		for state in STATES.filter(_is_asked_for):
			var under_thrust: bool = state == UNDER_THRUST
			for line_id in WfRefugeStoreVisit.ROOMS:
				await _in_and_back_out(line_id, under_thrust)
				await _round_and_out(line_id, under_thrust)
			if under_thrust:
				await _up_the_ladder_past_both_ports()
				_nothing_is_saved_under_thrust()
			else:
				_the_storeroom_is_saved_as_its_port()
		notes["finished"] = true
	print("WF_GODOT_REFUGE_STORE " + JSON.stringify({"result": "PASS" if fails.is_empty() and notes.has("finished") else "FAIL", "by": "touch" if by_touch else "keys", "fails": fails, "notes": notes}))
	h.get_tree().quit(0 if fails.is_empty() else 1)

func _begins_where_the_switch_says() -> void:
	notes["begins"] = "%s %.2f" % [h.line.id if h.move == "LINE" else h.move, h.ls]
	if WfTrial.on(WfRefugeStorePlan.STARTS_UNDER_THRUST):
		if h.move != "LINE" or h.line.id != WfRefugeStoreVisit.LADDER or not visit.under_thrust():
			fails.append("the walk does not begin on the ladder under thrust: %s" % notes["begins"])
	elif WfTrial.on(WfRefugeStorePlan.STARTS_BESIDE_THEM):
		if h.move != "LINE" or h.line.id != "BOARD" or visit.port_in_reach() != "REFUGE":
			fails.append("the walk does not begin beside the refuge: %s" % notes["begins"])
	elif h.move != "WALK":
		fails.append("the walk does not begin in the ring: %s" % notes["begins"])

func _is_asked_for(state: String) -> bool:
	return not STATES.any(func(other): return "--only=" + other in OS.get_cmdline_user_args()) or "--only=" + state in OS.get_cmdline_user_args()

# ---- the visits --------------------------------------------------------------------------------------------------------------------------------

func _enter(line_id: String, under_thrust: bool, what: String) -> bool:
	if under_thrust:
		visit.start_under_thrust()
		await _ticks(5)
		h.enter_line(WfRefugeStoreVisit.LADDER, float(h.line.marks[line_id]))
	else:
		visit.lay_the_ways(false)
		h._trunk_at("BOARD", float(h.lines["BOARD"].marks[line_id]) + WfRefugeStoreVisit.BEGINS_BEFORE_THE_REFUGE_M)
	await _put_the_body_there()
	await _ticks(20)
	var here := WfFrames.from_vec(h.actor.global_position)
	var weight_g := h.field.g_of(h.field.eval(here, WfFrames.v3(0, 0, 0)))
	print("refuge and store: %s" % what)
	notes[what + " weight_g"] = snappedf(weight_g, 0.001)
	if (weight_g > 0.01) != under_thrust:
		fails.append("%s: the weight is %.3f g" % [what, weight_g])
	h.max_jump = 0.0
	_strayed_m = 0.0
	await _press_use()
	if not await _until(func(): return h.move == "LINE" and h.line.id == line_id, WAY_S):
		return _failed("%s: Use does not lead to the port: '%s'" % [what, h.use_label()])
	await _hold("player.move_forward", visit.in_a_room, WAY_S)
	if not visit.in_a_room():
		return _failed("%s: stands at s %.2f of %.2f before the room: '%s'" % [what, h.ls, h.line.length(), visit.step_text()])
	return true

func _in_and_back_out(line_id: String, under_thrust: bool) -> void:
	var what := _named(line_id, under_thrust, "in and back out")
	if not await _enter(line_id, under_thrust, what):
		return
	var middle := h.line.length() * 0.5
	await _hold("player.move_forward", func(): return h.ls > middle, WAY_S)
	if h.where() != WfRefugeStoreVisit.ROOMS[line_id]:
		fails.append("%s: the middle of the room counts as '%s'" % [what, h.where()])
	await _leave("player.move_back", under_thrust, what)

func _round_and_out(line_id: String, under_thrust: bool) -> void:
	var what := _named(line_id, under_thrust, "round and out")
	if not await _enter(line_id, under_thrust, what):
		return
	if line_id == "STORE":
		await _reaches_the_shut_hatch_from_both_ends(what)
		await _shut_in_and_open_again(what)
	await _leave("player.move_forward", under_thrust, what)

func _reaches_the_shut_hatch_from_both_ends(what: String) -> void:
	var came_to := h.ls
	var stops := WfRefugeStorePlan.hatch_stops_m(visit.under_thrust())
	for waits_at: float in [stops[0][1], stops[1][0]]:
		h.enter_line("STORE", waits_at)
		await _put_the_body_there()
		if not visit.hatch_in_reach():
			fails.append("%s: the hatch is out of reach at s %.2f" % [what, waits_at])
	h.enter_line("STORE", came_to)
	await _put_the_body_there()
	h.max_jump = 0.0

func _shut_in_and_open_again(what: String) -> void:
	await _hold("player.move_forward", visit.hatch_in_reach, WAY_S)
	await _hold("player.move_forward", func(): return h.ls > float(WfRefugeStorePlan.hatch_stops_m(visit.under_thrust())[0][1]) + 0.3, WAY_S)
	await _press_use()
	if not await _until(func(): return h.closures[WfRefugeStoreVisit.HATCH]["value"] <= 0.0, HATCH_S):
		fails.append("%s: the hatch does not shut: '%s'" % [what, h.use_label()])
	await _hold("player.move_back", func(): return h.move == "LINE" and h.line.id != "STORE", HATCH_S)
	if h.line.id != "STORE":
		fails.append("%s: the visitor passes the shut hatch" % what)
		return
	notes[what + " waits_at_s"] = snappedf(h.ls, 0.01)
	if h.use_label() != "Use · open the hatch":
		fails.append("%s: before the shut hatch Use says '%s'" % [what, h.use_label()])
	await _press_use()
	if not await _until(visit.storeroom_is_open, HATCH_S):
		fails.append("%s: the hatch does not open again" % what)

func _leave(action: String, under_thrust: bool, what: String) -> void:
	var room_line := h.line.id
	await _hold(action, func(): return h.line.id != room_line, WAY_S)
	var home := WfRefugeStoreVisit.LADDER if under_thrust else "BOARD"
	if h.line.id != home:
		fails.append("%s: stuck at s %.2f of %.2f: '%s'" % [what, h.ls, h.line.length(), visit.step_text()])
	notes[what + " largest_step_m"] = snappedf(h.max_jump, 0.001)
	notes[what + " strayed_m"] = snappedf(_strayed_m, 0.001)
	if _strayed_m > STEP_ALLOWED_M:
		fails.append("%s: the body strays %.2f m from its way" % [what, _strayed_m])
	if h.max_jump > STEP_ALLOWED_M:
		fails.append("%s: the body jumped %.2f m: %s" % [what, h.max_jump, h.max_jump_at])
	if room_line == "STORE" and not await _until(func(): return h.closures[WfRefugeStoreVisit.HATCH]["value"] <= 0.0, HATCH_S):
		fails.append("%s: the hatch stays open behind the visitor" % what)

func _up_the_ladder_past_both_ports() -> void:
	visit.start_under_thrust()
	await _ticks(20)
	var offered := {}
	var at_the_top := func():
		offered[visit.port_in_reach()] = true
		return h.ls > h.line.length() - 0.05
	await _hold("player.move_forward", at_the_top, WAY_S)
	if not offered.has_all(WfRefugeStoreVisit.ROOMS.keys()):
		fails.append("the ladder offers only %s up to s %.2f" % [offered.keys(), h.ls])
	await _hold("player.move_back", func(): return h.ls < 0.05, WAY_S)
	if h.ls > 0.05:
		fails.append("the way down the ladder ends at s %.2f" % h.ls)

func _nothing_is_saved_under_thrust() -> void:
	if not WfWalkPlace.of(h).is_empty():
		fails.append("a place under thrust would be saved: %s" % WfWalkPlace.of(h))

func _the_storeroom_is_saved_as_its_port() -> void:
	visit.lay_the_ways(false)
	h._trunk_at("STORE", h.lines["STORE"].length() * 0.5)
	var place := WfWalkPlace.of(h)
	if place.get("on") != "RAIL" or absf(float(place["s"]) - float(h.lines["BOARD"].marks["STORE"])) > 1e-6:
		fails.append("leaving the game in the storeroom keeps %s" % place)

func _named(line_id: String, under_thrust: bool, what: String) -> String:
	return "%s %s, %s" % [WfRefugeStoreVisit.ROOMS[line_id], "under thrust" if under_thrust else "weightless", what]

func _failed(why: String) -> bool:
	fails.append(why)
	return false

# ---- the visitor's hands -----------------------------------------------------------------------------------------------------------------------

func _ticks(n: int) -> void:
	for i in n:
		await h.get_tree().physics_frame

func _put_the_body_there() -> void:
	for i in BODY_SETTLES_TICKS:
		PhysicsServer3D.body_set_state(h.actor.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM, Transform3D(h.actor.global_basis, h.line.at(h.ls)[0]))
		await _ticks(1)
	await _ticks(2)

func _until(done: Callable, seconds: float) -> bool:
	for i in int(seconds * Engine.physics_ticks_per_second):
		if done.call():
			return true
		if visit.on_the_way():
			_strayed_m = maxf(_strayed_m, h.actor.global_position.distance_to(h.line.at(h.ls)[0]))
		await h.get_tree().physics_frame
	return done.call()

func _hold(action: String, done: Callable, seconds: float) -> void:
	if by_touch:
		await _hold_the_stick(Vector2.UP if action == "player.move_forward" else Vector2.DOWN, done, seconds)
		return
	_key(action, true)
	await _until(done, seconds)
	_key(action, false)
	await _ticks(20)

func _hold_the_stick(toward: Vector2, done: Callable, seconds: float) -> void:
	var at := Vector2(WfInput.touch._size()) * STICK_AT
	_finger(FINGER_ON_THE_STICK, at, true)
	await _ticks(2)
	var drag := InputEventScreenDrag.new()
	drag.index = FINGER_ON_THE_STICK
	drag.position = _on_the_window(at + toward * STICK_PUSH_PX)
	Input.parse_input_event(drag)
	await _until(done, seconds)
	_finger(FINGER_ON_THE_STICK, at + toward * STICK_PUSH_PX, false)
	await _ticks(20)

func _press_use() -> void:
	if by_touch:
		await _ticks(10)
		var shown: Array = WfInput.touch.buttons.filter(func(b): return b.id == "exc.use")
		if shown.is_empty():
			fails.append("no button for '%s'" % h.use_label())
			return
		var middle: Vector2 = (shown[0].node as Control).get_global_rect().get_center()
		_finger(FINGER_ON_A_BUTTON, middle, true)
		await _ticks(3)
		_finger(FINGER_ON_A_BUTTON, middle, false)
	else:
		_key("exc.use", true)
		await _ticks(2)
		_key("exc.use", false)
	await _ticks(5)

func _finger(index: int, at: Vector2, down: bool) -> void:
	var finger := InputEventScreenTouch.new()
	finger.index = index
	finger.position = _on_the_window(at)
	finger.pressed = down
	Input.parse_input_event(finger)

func _on_the_window(at: Vector2) -> Vector2:
	return h.get_tree().root.get_final_transform() * at

func _key(action: String, down: bool) -> void:
	var event: InputEventKey = WfInput.to_event(_bound_key(action))
	event.pressed = down
	Input.parse_input_event(event)

func _bound_key(action: String) -> Dictionary:
	var is_key := func(d): return str(d.get("t", "")) == "key"
	if not WfInput.events_of(action).any(is_key):
		WfInput.assign(action, {"t": "key", "k": int(WfInput.action(action)["keys"][0])})
	return WfInput.events_of(action).filter(is_key)[0]
