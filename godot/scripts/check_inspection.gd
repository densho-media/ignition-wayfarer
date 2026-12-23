class_name WfInspectionCheck
extends Node
## WF-7 (#91) headless check (-- --check-inspection): one inspection across both perspectives of the ship session, driven through the
## touch buttons the visitor has (each press first finds its button in the scene's touch_state, then sends the button's action) and a
## desktop key for one step. Walk: at the trunk work station select the inspection, float to the EVA airlock, suit up, go outside.
## Exterior: hand control to the drone and release it, fly it (the check's goto through the drone's own thrusters and gas, as the EVA
## check flies it) to the selected fixture's aft stand-off, observe it, take control back, recover the drone by its docking autopilot,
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
	await ex.line_to(h.lines["BOARD"].nearest_s(Vector3(h.airlock_x - WfInspection.AIRLOCK_REACH_X_M + 0.5, 0, 0)))
	notes["airlock_reach_m"] = snappedf(absf(h.actor.global_position.x - h.airlock_x), 0.01)
	if not await press_walk(h, "Use · suit up"):
		return _end()
	if h.use_label() != "Use · go outside":
		fail("suited at the airlock, Use offers '%s', not go outside" % h.use_label())
		return _end()
	var c_out := WfSession.clock_s
	await key("exc.use")                                  # the desktop key for this one: E goes outside
	# ---- the exterior
	var ops = await _scene("exterior")
	if ops == null:
		return _end()
	await _ticks(30)
	notes["exterior_start"] = ops.start_kind
	if ops.start_kind != "HATCH" or not ops.suit.held or ops.hold_id != ops.world.exit_hold["id"] or not ops.docked:
		fail("outside, the astronaut is not at the EVA hatch with the drone docked (%s, held %s, %s, docked %s)" % [ops.start_kind, ops.suit.held, ops.hold_id, ops.docked])
	if not WfInspection.done("exit"):
		fail("going outside was not counted")
	if WfSession.clock_s < c_out:
		fail("the ship clock ran back across the switch (%.2f -> %.2f s)" % [c_out, WfSession.clock_s])
	ops.check = self
	suit_up = ops.world.rail_up
	drone_up = ops.world.rail_up
	await press_eva(ops, "evaops.drone")
	await press_eva(ops, "evaops.dock")                    # docked under drone control: Undock
	await _ticks(90)
	if not WfInspection.done("handoff"):
		fail("handing control to the drone and releasing it was not counted (active %s, docked %s)" % [ops.active, ops.docked])
		return _end()
	# fly to the selected fixture's aft stand-off, nose forward to it (the protected aft side)
	var gas0: float = ops.drone_gas.usable()
	drone_goal = WfEvaPkg.v(tgt["approach"])
	drone_face = WfEvaPkg.v(tgt["p"]) - WfEvaPkg.v(tgt["standoff"])
	await _until(func(): return ops.drone.global_position.distance_to(drone_goal) < 0.4, 120.0)
	drone_goal = WfEvaPkg.v(tgt["standoff"])
	drone_vmax = 0.3
	var t_fly := await _until(func(): return ops.drone.global_position.distance_to(drone_goal) < 0.1 and ops.drone.linear_velocity.length() < 0.02, 240.0)
	drone_goal = null
	await _until(func(): return ops.drone.angular_velocity.length() < 0.01, 15.0)
	notes["flight"] = {"time_s": snappedf(t_fly, 0.1), "miss_m": snappedf(ops.drone.global_position.distance_to(WfEvaPkg.v(tgt["standoff"])), 0.01),
		"gas_kg": snappedf(gas0 - ops.drone_gas.usable(), 0.0001), "drone_contacts": ops.drone.contacts}
	if t_fly < 0.0:
		fail("the drone did not reach the fixture's stand-off (%.2f m off)" % ops.drone.global_position.distance_to(WfEvaPkg.v(tgt["standoff"])))
	await press_eva(ops, "evaops.interact")
	var res := WfInspection.result()
	notes["result"] = res
	if not WfInspection.done("observe") or res.get("target", "") != tgt["id"]:
		fail("the drone did not observe the selected component (%s, said '%s')" % [res.get("target", ""), ops.messages[-1]["t"] if not ops.messages.is_empty() else ""])
		return _end()
	if not str(res.get("component_id", "")).begins_with(str(tgt["component"])):
		fail("the observation does not name the tank it lies on (%s)" % res.get("component_id", ""))
	await press_eva(ops, "evaops.astronaut")
	if not WfInspection.done("return"):
		fail("taking control back was not counted")
	await press_eva(ops, "evaops.dock")                    # touch recovery: the drone docks on the suit by its own autopilot
	var t_dock := await _until(func(): return ops.docked, 240.0)
	await _ticks(5)
	notes["recover"] = {"time_s": snappedf(t_dock, 0.1), "drone_gas_used_kg": WfInspection.state().get("drone_gas_used_kg", -1.0)}
	if not WfInspection.done("recover"):
		fail("the drone was not recovered onto the suit (docked %s, mode %s)" % [ops.docked, ops.dops.name()])
		return _end()
	if float(WfInspection.state().get("drone_gas_used_kg", 0.0)) <= 0.0:
		fail("the flight used no drone gas")
	if not ops.suit.held or ops.hold_id != ops.world.exit_hold["id"]:
		fail("the astronaut let go of the hatch during the drone flight")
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
	# the work station keeps the record
	ex = WfExcursionCheck.new()
	ex.h = h
	await ex.line_to(h.lines["BOARD"].nearest_s(Vector3(h.worker.station_x, 0, 0)))
	if await press_walk(h, "Use · work station"):
		notes["station_log"] = h.refusal
		if not h.refusal.contains("INSPECTION LOG") or not h.refusal.contains(str(res.get("component_id", "?"))):
			fail("the work station does not show the inspection's result ('%s')" % h.refusal)
	notes["max_jump_m"] = snappedf(h.max_jump, 0.0001)
	if h.max_jump > WfExcursionCheck.MAX_JUMP_M:
		fail("the walker's body jumped %.3f m" % h.max_jump)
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
func press_walk(h, label: String) -> bool:
	var acts: Array = h.touch_state().get("actions", [])
	var found := false
	for a in acts:
		if a[0] == "exc.use" and a[1] == label:
			found = true
	if not found:
		fail("no touch button '%s' (buttons %s)" % [label, acts.map(func(a): return a[1])])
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
