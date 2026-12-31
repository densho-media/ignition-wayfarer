class_name WfInspectionCheck
extends Node
## WF-7 (#91) headless check (-- --check-inspection): one inspection across both perspectives of the ship session, driven through the
## touch buttons the visitor has (each press first finds its button in the scene's touch_state, then sends the button's action) and a
## desktop key for some steps. Walk: at the trunk work station select the inspection, through the suit room into a suit and the airlock. Out through the pressure cycle to the station, take the drone.
## Exterior: hand over hand to the rail anchor, hand control to the drone and release it, let it fly itself to the selected fixture (a
## stick takes over on the way), observe it, take control back, recover the drone by its docking autopilot with a trip inside on the way,
## go inside holding the hatch. Walk again: re-entered at the airlock, the result logged at the work station. It asserts that the
## observed fixture is the selected one with a manifest component ID, every step is stamped in order on one ship clock that never runs
## back, the result survives the session store's JSON round trip, and the drone gas used is counted. Lives on the tree root (the scene
## changes under it). Prints one WF_GODOT_INSPECTION line and quits.

var fails: Array = []
var notes := {}
var t0 := 0
var clock_min := 0.0
var clock_back := 0.0
# the EVA scene reads these while this is its `check` (scripted goto of the drone; nothing else is overridden)
var drives_input := true
var t_in := Vector3.ZERO
var r_in := Vector3.ZERO
var brake := false
var suit_goal = null
var suit_face := Vector3.ZERO
var suit_vmax := 0.2
var suit_up := Vector3.UP
var drone_goal = null
var drone_face := Vector3.ZERO
var drone_vmax := 0.3
var drone_up := Vector3.UP

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	t0 = Time.get_ticks_msec()
	_run()

func tick(_dt: float) -> void:
	pass

func _physics_process(_dt: float) -> void:
	clock_back = maxf(clock_back, clock_min - WfSession.clock_s)
	clock_min = maxf(clock_min, WfSession.clock_s)

func _run() -> void:
	# ---- walk 1: the work station, the airlock
	var h = await _scene("excursion")
	if h == null:
		return _end()
	await _ticks(30)
	if h.start_mode != "TRUNK_STATION" or h.worker == null:
		fail("the check did not start at the trunk work station (%s)" % h.start_mode)
		return _end()
	if not await press_walk(h, "Use · select inspection"):
		return _end()
	var tgt := WfInspection.target()
	notes["target"] = tgt
	if tgt.is_empty():
		fail("no inspection target was selected")
		return _end()
	var ex := WfExcursionCheck.new()
	ex.h = h
	await ex.line_to(float(h.lines["BOARD"].marks[WfAirlockVisit.LINE_ID]))
	h.cmd_override = INF                                  # from here the check floats by the visitor's own key
	var c_out := WfSession.clock_s
	# ---- the exterior
	var ops = await suited_up_in_the_suit_room(h)
	if ops == null:
		return _end()
	await _ticks(30)
	notes["exterior_start"] = ops.start_kind
	await _until(func(): return ops.airlock.cycle.state() == "CABIN", 20.0)
	await press_eva(ops, "evaops.interact")
	await _until(func(): return ops.airlock.cycle.state() == "VACUUM", 30.0)
	await press_eva(ops, "evaops.interact")
	await _until(func(): return ops.airlock.cycle.state() == "OUTER_OPEN", 20.0)
	if WfInspection.done("exit"):
		fail("still in the airlock, but going outside was counted")
	await press_eva(ops, "evaops.go")
	await _until(func(): return ops.hold_id == ops.world.exit_hold["id"] and ops.rail.moving == 0 and ops.rail.goal_x == null, 60.0)
	await _ticks(5)
	await press_eva(ops, "evaops.dock")
	await _until(func(): return ops.docked, 60.0)
	if ops.start_kind != WfAirlockPassage.START or not ops.suit.held or ops.hold_id != ops.world.exit_hold["id"] or not ops.docked:
		fail("outside, the astronaut is not at the EVA hatch with the drone docked (%s, held %s, %s, docked %s)" % [ops.start_kind, ops.suit.held, ops.hold_id, ops.docked])
	if not WfInspection.done("exit"):
		fail("going outside was not counted")
	if WfSession.clock_s < c_out:
		fail("the ship clock ran back across the switch (%.2f -> %.2f s)" % [c_out, WfSession.clock_s])
	ops.check = self
	drives_input = false                                   # the check steers through the actions, as a visitor does
	# ---- hand over hand to the handrail anchor: by the touch button, stopped by it, then on by the desktop key held down
	await press_eva(ops, "evaops.go")
	await _ticks(150)
	await press_eva(ops, "evaops.go")
	var x_stopped: float = ops.rail.rail_point().x
	await _ticks(60)
	if absf(ops.rail.rail_point().x - x_stopped) > 0.001 or x_stopped < ops.world.exit_hold["p"].x + 0.3:
		fail("the hands did not start and stop on the rail by the button (%.2f m)" % (x_stopped - ops.world.exit_hold["p"].x))
	Input.action_press("evaops.fwd")
	var t_rail := await _until(func(): return ops.hold_id == ops.pkg["first_flight"]["surface_goal"], 60.0)
	Input.action_release("evaops.fwd")
	await _ticks(10)
	var body_off: float = ops.suit.global_position.distance_to((ops.suit.carried_to as Transform3D).origin)
	notes["handrail"] = {"time_s": snappedf(t_rail, 0.1), "moved_m": snappedf(ops.rail.rail_point().x - ops.world.exit_hold["p"].x, 0.01), "body_off_m": snappedf(body_off, 0.001)}
	if not WfInspection.done("handrail") or body_off > 0.02 or not ops.suit.held:
		fail("the astronaut did not reach the handrail anchor (hold %s, body %.3f m off)" % [ops.hold_id, body_off])
		return _end()
	await key("evaops.drone")
	await key("evaops.dock")
	await _ticks(90)
	if not WfInspection.done("handoff"):
		fail("handing control to the drone and releasing it was not counted (active %s, docked %s)" % [ops.active, ops.docked])
		return _end()
	# ---- the drone flies behind the Bow Shield by itself; the stick takes over, a change of control does not stop it
	var gas0: float = ops.drone_gas.usable()
	var stand := WfEvaPkg.v(tgt["standoff"])
	await press_eva(ops, "evaops.go")
	await _until(func(): return ops.drone.linear_velocity.length() > 0.5, 60.0)
	Input.action_press("evaops.left")
	await _ticks(6)
	Input.action_release("evaops.left")
	if ops.dops.mode != WfDroneOps.Mode.MANUAL:
		fail("the stick did not take the drone's controls over (%s)" % ops.dops.name())
	await key("evaops.go")
	await press_eva(ops, "evaops.astronaut")
	await press_eva(ops, "evaops.drone")
	if ops.dops.mode != WfDroneOps.Mode.TO_SITE:
		fail("changing control to the astronaut and back stopped the drone's flight (%s)" % ops.dops.name())
	var t_fly := await _until(func(): return ops.dops.mode == WfDroneOps.Mode.HOLD, 240.0)
	notes["flight"] = {"time_s": snappedf(t_fly, 0.1), "miss_m": snappedf(ops.drone.global_position.distance_to(stand), 0.01),
		"gas_kg": snappedf(gas0 - ops.drone_gas.usable(), 0.0001), "contact_m_s": snappedf(ops.drone.max_contact_speed, 0.001)}
	if t_fly < 0.0 or ops.drone.global_position.distance_to(stand) > 0.15:
		fail("the drone did not reach the fixture's stand-off (%.2f m off)" % ops.drone.global_position.distance_to(stand))
	await key("evaops.interact")
	var res := WfInspection.result()
	notes["result"] = res
	if not WfInspection.done("observe") or res.get("target", "") != tgt["id"]:
		fail("the drone did not observe the selected component (%s, said '%s')" % [res.get("target", ""), ops.messages[-1]["t"] if not ops.messages.is_empty() else ""])
		return _end()
	if str(res.get("component_id", "")) != str(tgt["component"]):
		fail("the observation does not name the panel fixtures it looks at (%s)" % res.get("component_id", ""))
	await press_eva(ops, "evaops.astronaut")
	if not WfInspection.done("return"):
		fail("taking control back was not counted")
	# ---- the recovery, interrupted: inside and out again in the middle of the drone's way back
	await press_eva(ops, "evaops.dock")
	await _until(func(): return ops.drone.global_position.distance_to(ops.suit.global_position) < 40.0, 120.0)
	var left_at: Vector3 = ops.drone.global_position
	var left_kg: float = ops.drone_gas.usable()
	var left_hold: String = ops.hold_id
	await press_eva(ops, "evaops.exit")
	h = await _scene("excursion", ops)
	if h == null:
		return _end()
	await _ticks(30)
	if WfInspection.done("recover") or h.start_mode != "EVA_AIRLOCK":
		fail("going inside with the drone still out was counted as its recovery (start %s)" % h.start_mode)
	WfSession.inspection = JSON.parse_string(JSON.stringify(WfSession.inspection))        # as a reload restores it
	await key("exc.eva")
	ops = await _scene("exterior")
	if ops == null:
		return _end()
	ops.check = self
	await _ticks(30)
	notes["interrupted"] = {"drone_moved_m": snappedf(ops.drone.global_position.distance_to(left_at), 0.01),
		"gas_change_kg": snappedf(ops.drone_gas.usable() - left_kg, 0.0001), "hold": ops.hold_id}
	if ops.docked or ops.drone.global_position.distance_to(left_at) > 0.5 or ops.drone_gas.usable() > left_kg + 1e-4 or ops.hold_id != left_hold:
		fail("outside again, suit and drone are not where they were left (docked %s, %s)" % [ops.docked, notes["interrupted"]])
	await press_eva(ops, "evaops.dock")                    # the drone docks on the suit by its own autopilot
	var t_dock := await _until(func(): return ops.docked, 240.0)
	await _ticks(5)
	notes["recover"] = {"time_s": snappedf(t_dock, 0.1), "drone_gas_used_kg": WfInspection.state().get("drone_gas_used_kg", -1.0)}
	if not WfInspection.done("recover"):
		fail("the drone was not recovered onto the suit (docked %s, mode %s)" % [ops.docked, ops.dops.name()])
		return _end()
	if float(WfInspection.state().get("drone_gas_used_kg", 0.0)) <= 0.0:
		fail("the flight used no drone gas")
	if not ops.suit.held:
		fail("the astronaut let go of the rail during the drone flight")
	await press_eva(ops, "evaops.go")
	await _until(func(): return ops.hold_id == ops.world.exit_hold["id"] and ops.rail.moving == 0 and ops.rail.goal_x == null, 60.0)
	if ops.hold_id != ops.world.exit_hold["id"]:
		fail("the astronaut did not come back to the hatch along the rail (%s)" % ops.hold_id)
	var c_in := WfSession.clock_s
	await press_eva(ops, "evaops.exit")                    # Inside
	# ---- walk 2: back in at the airlock
	h = await _scene("excursion", ops)
	if h == null:
		return _end()
	await _ticks(30)
	notes["reentry_start"] = h.start_mode
	if h.start_mode != "EVA_AIRLOCK" or not WfInspection.complete():
		fail("re-entry was not counted at the airlock (start %s, next %s)" % [h.start_mode, WfInspection.next_step()])
	if WfSession.clock_s < c_in:
		fail("the ship clock ran back across re-entry")
	# the result survives the page's session store (a reload restores it from this JSON)
	var back = JSON.parse_string(JSON.stringify(WfSession.inspection))
	var kept: Dictionary = WfSession.inspection
	WfSession.inspection = {"target": {"id": "WORK_FIX_00"}, "steps": {"select": 1.0, "suit": 2.0, "exit": 3.0, "handoff": 4.0}}
	if WfInspection.next_step() != "observe" or WfInspection.done_count() != 5:
		fail("an inspection kept from before the handrail step does not go on where it was (%s)" % WfInspection.next_step())
	WfSession.inspection = kept
	if not back is Dictionary or str((back.get("result", {}) as Dictionary).get("target", "")) != tgt["id"] or (back.get("steps", {}) as Dictionary).size() != WfInspection.STEPS.size():
		fail("the inspection does not survive the session store's round trip")
	# every step in order on one clock
	var st: Dictionary = WfInspection.state().get("steps", {})
	var prev := -1.0
	var times := []
	for s in WfInspection.STEPS:
		var t := float(st.get(s, -1.0))
		times.append([s, t])
		if t < prev:
			fail("step %s at %.2f s comes before the previous step (%.2f s)" % [s, t, prev])
		prev = t
	notes["steps"] = times
	notes["switches"] = WfSession.switches.duplicate()
	if clock_back > 0.0:
		fail("the ship clock ran back by %.3f s" % clock_back)
	# out of the airlock by the visitor's own key, then the work station keeps the record
	Input.action_press("player.move_back")
	await _until(func(): return h.line.id == "BOARD", 60.0)
	Input.action_release("player.move_back")
	ex = WfExcursionCheck.new()
	ex.h = h
	await ex.line_to(h.lines["BOARD"].nearest_s(Vector3(h.worker.station_x, 0, 0)))
	if await press_walk(h, "Use · work station"):
		notes["station_log"] = h.refusal
		if not h.refusal.contains("INSPECTION LOG") or not h.refusal.contains(str(res.get("component_id", "?"))):
			fail("the work station does not show the inspection's result ('%s')" % h.refusal)
	notes["max_jump_m"] = snappedf(h.max_jump, 0.0001)
	if h.max_jump > WfExcursionCheck.MAX_JUMP_M:
		fail("the walker's body jumped %.3f m, %s" % [h.max_jump, h.max_jump_at])
	_end()

## Wait for a perspective's scene to be ready (the session names it), after `old` is gone.
func _scene(which: String, old = null):
	var persp := "interior" if which == "excursion" else "exterior"
	for i in 60 * 120:
		await get_tree().physics_frame
		var cs := get_tree().current_scene
		if cs == null or cs == old or WfSession.perspective != persp:
			continue
		if (which == "excursion" and cs is WfExcursion and cs.actor != null) or (which == "exterior" and cs is WfEvaOps and cs.hud != null):
			return cs
	fail("the %s perspective did not open" % which)
	return null

## The walk's Use button, found by its label in the touch controls, then pressed.
## From the trunk through the suit room into the airlock by the visitor's own actions; null where the way ends early.
func suited_up_in_the_suit_room(walk):
	await press_walk(walk, "Use · into the suit room")
	await _until(func(): return walk.line.id == WfAirlockVisit.LINE_ID, 20.0)
	await _float_on(func(): return walk.airlock_visit.at_the_suit())
	await press_walk(walk, "Use · climb into the suit")
	if await _until(func(): return walk.airlock_visit.page() != null, 40.0) < 0.0:
		fail("the suit does not close behind the visitor (%s)" % walk.where())
		return null
	WfInput.trigger("exc.use")
	await _until(func(): return walk.airlock_visit.checks.ready_to_go(), 30.0)
	WfInput.trigger("exc.use")
	await _ticks(5)
	await _float_on(func(): return walk.airlock_visit.in_the_airlock())
	await press_walk(walk, "Use · shut the hatch")
	return await _scene("exterior", walk)

func _float_on(arrived: Callable) -> void:
	Input.action_press("player.move_forward")
	await _until(arrived, 60.0)
	Input.action_release("player.move_forward")
	await _ticks(5)

func press_walk(h, label: String) -> bool:
	var acts: Array = h.touch_state().get("actions", [])
	var on_the_button := label.trim_prefix("Use · ")
	on_the_button = on_the_button.left(1).to_upper() + on_the_button.substr(1)
	var found := false
	for a in acts:
		if a[0] == "exc.use" and a[1] == on_the_button:
			found = true
	if not found:
		fail("no touch button '%s' (buttons %s)" % [on_the_button, acts.map(func(a): return a[1])])
		return false
	WfInput.trigger("exc.use")
	await _ticks(3)
	return true

## An exterior button: in the action row, the utility row or the More menu of the touch controls, then pressed.
func press_eva(ops, id: String) -> bool:
	var ts: Dictionary = ops.touch_state()
	var all: Array = []
	for k in ["actions", "utility", "menu"]:
		for a in ts.get(k, []):
			all.append(a[0])
	if not id in all:
		fail("no touch button for %s outside (%s)" % [id, all])
		return false
	WfInput.trigger(id)
	await _ticks(3)
	return true

func key(id: String) -> void:
	var evs: Array = WfInput.events_of(id).filter(func(d): return str(d.get("t", "")) == "key")
	if evs.is_empty() and WfInput.essential(id):
		var sug: Array = WfInput.action(id).get("keys", [])
		if not sug.is_empty():
			WfInput.assign(id, {"t": "key", "k": int(sug[0])})
		evs = WfInput.events_of(id).filter(func(d): return str(d.get("t", "")) == "key")
	if evs.is_empty():
		fail("no desktop key is bound to %s" % id)
		return
	notes["key_" + id] = WfInput.describe(evs[0])
	for down in [true, false]:
		var e: InputEventKey = WfInput.to_event(evs[0])
		e.pressed = down
		Input.parse_input_event(e)
		await _ticks(1)
	await _ticks(2)

func _until(cond: Callable, max_s: float) -> float:
	for i in int(max_s * 60.0):
		if cond.call():
			return i / 60.0
		await get_tree().physics_frame
	return -1.0

func _ticks(n: int) -> void:
	for i in n:
		await get_tree().physics_frame

func fail(s: String) -> void:
	fails.append(s)
	push_warning("INSPECTION check: " + s)

func _end() -> void:
	var out := {"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes, "inspection": WfInspection.record(),
		"clock_s": snappedf(WfSession.clock_s, 0.01), "wall_s": snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1),
		"physics_frames": Engine.get_physics_frames()}
	print("WF_GODOT_INSPECTION " + JSON.stringify(out))
	get_tree().quit(0 if fails.is_empty() else 1)
