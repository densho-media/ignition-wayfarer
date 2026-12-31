class_name WfFirstShiftCheck
extends WfJourneyCheck
## #251 headless check (-- --check-first-shift --shift): the whole first shift by the visitor's own buttons and movement, from the engineer
## on ring A over the ladder, the drum, the drill and the inspection outside to the helm and free flight, with a reload on the way and the
## fixture recognised from the Yard's record (--yard-scan). With --straight-through: every lesson skipped by Outside, Helm and Skip.
## Prints one WF_GODOT_FIRST_SHIFT line and quits.

const DESTINATION := "MARS"
const MOST_MINUTES := 30.0
const TOW_WATCHED_S := 60.0
const FLOAT_FROM_X_M := 73.4

var began_s := 0.0
var rail := WfExcursionCheck.new()

func _run() -> void:
	RenderingServer.render_loop_enabled = false
	var walk = await _scene("excursion")
	if walk == null:
		return _end()
	await _ticks(30)
	began_s = float(WfSession.first_shift.get("begun_s", 0.0))
	_expect(WfFirstShift.under_way() and walk.worker != null and walk.tour == null, "the shift begins on the page's request")
	_expect(walk.move == "WALK" and walk.walk_zone == "RING_A", "the shift begins on ring A's deck")
	if "--straight-through" in OS.get_cmdline_user_args():
		await _straight_through(walk)
	else:
		await _guided(walk)
	_expect(notes.has("ends") or not fails.is_empty(), "the shift was followed to its end")
	_end()

func _straight_through(walk) -> void:
	WfInput.trigger("exc.eva")
	var ops = await _scene("exterior", walk)
	if ops == null:
		return
	await _ticks(30)
	_expect(WfInspection.active() and WfInspection.done("suit"), "the inspection comes along when the visitor skips outside")
	await press_eva(ops, "evaops.helm")
	var helm = await _helm(ops)
	if helm == null:
		return
	await _set_course(helm)
	await _ticks(5)
	await press_helm(helm, "helm.onward")
	await _ends_in_free_flight(helm)

func _guided(walk) -> void:
	walk = await _on_ring_a(walk)
	if walk != null:
		walk = await _through_the_trunk(walk)
	if walk != null:
		walk = await _inspection_outside(walk)
	if walk == null:
		return
	var helm = await _to_the_helm(walk)
	if helm == null:
		return
	_expect(helm.message.contains("last part of your first shift"), "the helm says what is left (%s)" % helm.message)
	await _set_course(helm)
	await _until(func(): return false, TOW_WATCHED_S)
	await press_helm(helm, "helm.onward")
	await _ends_in_free_flight(helm)

func _on_ring_a(walk):
	var lesson := WfMentorCheck.new().beside(walk)
	if walk.mentor == null or walk.mentor.engineer == null:
		fail("the engineer is not on ring A")
		return null
	await lesson.weigh()
	fails.append_array(lesson.fails + lesson.walker.fails)
	notes["weight"] = lesson.notes.get("weight", {})
	return walk if walk.move == "LINE" else null

func _through_the_trunk(walk):
	rail.h = walk
	walk.cmd_override = INF
	var hold: float = walk.line.marks["hold"]
	WfInput.set_virtual("player.move_forward", 1.0)
	await _until(func(): return absf(walk.ls - hold) < 1e-6 and absf(walk.lv) < 1e-9, 240.0)
	WfInput.set_virtual("player.move_forward", 0.0)
	WfInput.trigger("exc.use")
	await _until(func(): return walk.drum[0]["mode"] == "DESPUN" and walk.closures[walk._port_gate(0)]["value"] >= 1.0, 30.0)
	rail.face(-walk.line.tangent(walk.ls))
	WfInput.set_virtual("player.move_forward", 1.0)
	await _until(func(): return walk.line.id == "BOARD", 60.0)
	WfInput.set_virtual("player.move_forward", 0.0)
	await _ticks(30)
	if walk.line.id != "BOARD":
		fail("the trunk was not reached (%s at %.2f)" % [walk.line.id, walk.ls])
		return null
	var board: WfLine = walk.line
	await rail.line_to(board.nearest_s(Vector3(FLOAT_FROM_X_M, 0, 0)))
	rail.face(-board.tangent(walk.ls))
	WfInput.trigger("exc.jump")
	await _ticks(90)
	_expect(walk.move == "FLOAT", "the visitor floats free (%s)" % walk.move)
	for reach in 12:
		WfInput.trigger("exc.use")
		await _ticks(10)
		if walk.actor.grip != null:
			break
	WfInput.trigger("exc.use")
	await _until(func(): return walk.move == "LINE", 10.0)
	await _ticks(240)
	await rail.line_to(board.nearest_s(Vector3(walk.worker.station_x, 0, 0)))
	await press_walk(walk, "Use · work station")
	_expect(walk.worker.complete(), "the drill in the trunk is complete (%s left)" % walk.worker.next_step())
	return await _reloaded(walk)

## The page store gives the record back as text and the walk starts as after a reload.
func _reloaded(walk):
	WfSession.publish()
	for part in ["first_shift", "worker", "inspection", "walk", "habitat"]:
		WfSession.set(part, JSON.parse_string(JSON.stringify(WfSession.get(part))))
	var before := WfSession.first_shift.duplicate(true)
	WfSession.perspective = ""
	WfSession._locator = Callable()
	WfSession._index.clear()
	WfSession._scan = {}
	get_tree().change_scene_to_file(WfSession.SCENES["interior"])
	walk = await _scene("excursion", walk)
	if walk == null:
		return null
	await _ticks(60)
	_expect(WfSession.first_shift == before and walk.worker != null and walk.worker.complete(), "a reload goes on with the shift")
	_expect(walk.move == "LINE" and walk.worker.station_in_reach(), "a reload keeps the place at the work station (%s)" % walk.where())
	return walk

func _inspection_outside(walk):
	rail.h = walk
	await press_walk(walk, "Use · select inspection")
	_expect(WfInspection.target().get("yard_scan", "") == _scan_given(), "the fixture carries what the visitor saw at the Yard (%s)" % WfInspection.target())
	_expect(WfFirstShift.side_line() == WfAirlockVisit.LINE_ID, "the shift leads to the airlock")
	await rail.line_to(float(walk.lines["BOARD"].marks[WfAirlockVisit.LINE_ID]))
	await press_walk(walk, "Use · into the airlock")
	walk.cmd_override = INF
	Input.action_press("player.move_forward")
	await _until(func(): return walk.airlock_visit.at_the_suit(), 60.0)
	Input.action_release("player.move_forward")
	await _ticks(5)
	await press_walk(walk, "Use · suit up")
	var ops = await _scene("exterior", walk)
	if ops == null:
		return null
	await _out_of_the_airlock(ops)
	await press_eva(ops, "evaops.go")
	await _until(func(): return ops.hold_id == ops.pkg["first_flight"]["surface_goal"], 60.0)
	await _ticks(10)
	await press_eva(ops, "evaops.drone")
	await press_eva(ops, "evaops.dock")
	await _ticks(90)
	await press_eva(ops, "evaops.go")
	await _until(func(): return ops.dops.mode == WfDroneOps.Mode.HOLD, 240.0)
	await press_eva(ops, "evaops.interact")
	var said: String = ops.messages[-1]["t"]
	notes["observed"] = said
	_expect(WfInspection.done("observe"), "the drone observes the fixture")
	_expect(_scan_given() == "" or said.contains("Luna Yard"), "the fixture is recognised from the Yard (%s)" % said)
	await press_eva(ops, "evaops.astronaut")
	await press_eva(ops, "evaops.dock")
	await _until(func(): return ops.docked, 240.0)
	await _ticks(5)
	await press_eva(ops, "evaops.go")
	await _until(func(): return ops.hold_id == ops.world.exit_hold["id"] and ops.rail.moving == 0 and ops.rail.goal_x == null, 60.0)
	await press_eva(ops, "evaops.exit")
	walk = await _scene("excursion", ops)
	if walk == null:
		return null
	await _ticks(30)
	_expect(WfInspection.complete(), "the inspection is complete back inside (next %s)" % WfInspection.next_step())
	return walk

func _out_of_the_airlock(ops) -> void:
	await _ticks(30)
	for state in ["CABIN", "VACUUM", "OUTER_OPEN"]:
		await _until(func(): return ops.airlock.cycle.state() == state, 30.0)
		await press_eva(ops, "evaops.go" if state == "OUTER_OPEN" else "evaops.interact")
	await _until(func(): return ops.hold_id == ops.world.exit_hold["id"] and ops.rail.moving == 0 and ops.rail.goal_x == null, 60.0)
	await _ticks(5)
	await press_eva(ops, "evaops.dock")
	await _until(func(): return ops.docked, 60.0)

func _to_the_helm(walk) -> Node:
	rail.h = walk
	_expect(WfFirstShift.side_line() == WfHelmVisit.LINE_ID, "after the inspection the shift leads to the helm")
	Input.action_press("player.move_back")
	await _until(func(): return walk.line.id == "BOARD", 60.0)
	Input.action_release("player.move_back")
	await _ticks(30)
	_expect(str(walk.worker.waypoint().get("label", "")) == "Helm room", "the marker shows the helm room")
	await rail.line_to(float(walk.lines["BOARD"].marks[WfHelmVisit.LINE_ID]))
	await press_walk(walk, "Use · into the helm room")
	await _until(walk.helm_visit.on_the_way, 30.0)
	walk.cmd_override = 1.0
	await _until(walk.helm_visit.seated, 60.0)
	walk.cmd_override = 0.0
	await _ticks(10)
	await press_walk(walk, "Use · fly the ship")
	return await _helm(walk)

func _set_course(helm) -> void:
	voyage = WfSession.flight as WfVoyage
	if voyage == null or not voyage.phase in WfVoyage.STANDING:
		fail("the ship does not wait at the Yard (%s)" % WfSession.flight_kind())
		return
	helm.voyage_helm._set_course(DESTINATION)
	await _ticks(5)
	_expect(voyage.phase == "TOW" and WfFirstShift.under_way(), "tugs pull the ship out, the shift goes on (%s)" % voyage.phase)

func _ends_in_free_flight(helm) -> void:
	await _until(func(): return not WfFirstShift.under_way(), 5.0)
	await _ticks(5)
	var minutes := (WfSession.clock_s - began_s) / 60.0
	notes["ends"] = {"phase": voyage.phase if voyage != null else "", "minutes": snappedf(minutes, 0.1), "told": helm.voyage_helm.shift_over.visible}
	_expect(WfSession.first_shift.has("ended_s") and not WfSession.on_shift, "the shift ends")
	_expect(voyage != null and voyage.phase in WfVoyage.UNDER_WAY, "it ends in free flight (%s)" % notes["ends"])
	_expect(helm.voyage_helm.shift_over.visible, "the end is told once")
	_expect(minutes <= MOST_MINUTES, "the shift takes no more than %d minutes (%.1f)" % [MOST_MINUTES, minutes])
	await press_helm(helm, "helm.go")
	await _ticks(3)
	_expect(not helm.voyage_helm.shift_over.visible and helm.voyage_helm.desk.visible, "the words leave as soon as the visitor goes on")
	_expect(clock_back == 0.0, "the ship clock never runs back")

func press_helm(helm, id: String) -> void:
	var state: Dictionary = helm.touch_state()
	var offered := []
	for row in ["actions", "utility", "menu"]:
		offered.append_array(state.get(row, []).map(func(a): return a[0]))
	_expect(id in offered, "the helm offers %s (%s)" % [id, offered])
	state.get("local", {}).get(id, WfInput.trigger.bind(id)).call()
	await _ticks(3)

static func _scan_given() -> String:
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with(WfFirstShift.SCAN_ARGUMENT):
			return argument.split(":")[-1]
	return ""

func _end() -> void:
	print("WF_GODOT_FIRST_SHIFT " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"clock_s": snappedf(WfSession.clock_s, 0.01), "wall_s": snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1)}))
	get_tree().quit(0 if fails.is_empty() else 1)
