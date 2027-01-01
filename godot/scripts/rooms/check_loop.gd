class_name WfLoopCheck
extends WfSuitRoomCheck
## Headless check of the whole loop (-- --check-loop --tour), twice through the visitor's own controls. By the touch buttons and the stick: from
## the trunk into the suit room, out, back in through ring A's roof hatch, to the air bay and ring B's chart table, on to the helm. Then by keys
## the other way about: out through the ring exit, along the spoke, in through the airlock. Prints one WF_GODOT_LOOP line and quits.
## With --pictures=DIR and --fixed-fps 60 it keeps a picture of each place, on a phone's screen with --touch.

const STEP_AHEAD_M := 1.0
const WALKS_AT_MOST_S := 240.0
const RIDES_AT_MOST_S := 400.0
const ALONG_A_LINE_AT_MOST_S := 90.0
const COURSE := "MARS"

var only := ""
var pictures_dir := ""
var by_keys := false
var rail := WfExcursionCheck.new()
var most_with_air_out_kpa := 0.0

func _physics_process(dt: float) -> void:
	super(dt)
	var scene := get_tree().current_scene
	if scene is WfExcursion and scene.ring_places != null and scene.ring_places.exit_room.busy():
		var cycle: WfAirlockCycle = scene.ring_places.exit_room.cycle
		both_open = both_open or cycle.inner > 0.0 and cycle.outer > 0.0
		if cycle.outer > 0.0:
			most_with_air_out_kpa = maxf(most_with_air_out_kpa, cycle.kpa)

func _run() -> void:
	for word in OS.get_cmdline_user_args():
		if word.begins_with("--only="):
			only = word.trim_prefix("--only=")
		elif word.begins_with("--pictures="):
			pictures_dir = word.trim_prefix("--pictures=")
	RenderingServer.render_loop_enabled = pictures_dir == ""
	WfSession.fly("voyage")
	var walk = await _scene("excursion")
	if walk == null:
		return _end()
	await _ticks(30)
	if _plays("touch"):
		walk = await _by_touch(walk)
	if only in ["rooms", "keys"]:
		walk = await _start_in_the_exit_room(walk)
	if walk != null and _plays("rooms"):
		walk = await _through_the_rooms(walk)
	if walk != null and _plays("keys"):
		by_keys = true
		await _by_keys(walk)
	_expect(not both_open, "the front and the hatch, or both hatches, were open at once")
	_expect(most_with_air_out_kpa <= float(WfAirlockVisit.package()["vacuum_kpa"]), "the roof hatch opened at %.1f kPa" % most_with_air_out_kpa)
	_expect(clock_back == 0.0, "the ship clock never runs back")
	for part in ["touch", "rooms", "keys"].filter(_plays):
		_expect(notes.has(part + "_s"), "the %s part ran to its end" % part)
	_end()

func _plays(part: String) -> bool:
	return only == "" or only == part

func _start_in_the_exit_room(walk):
	var below := WfEvaPkg.v(_exit(walk)._exit["room"]["under_the_hatch"]) + _exit(walk)._centre
	walk._ring_start(0, {"on": "RING_A", "at": [below.x, below.y, below.z], "heading": [1.0, 0.0, 0.0]})
	await _ticks(30)
	return walk

func _exit(walk) -> WfRingExitRoom:
	return walk.ring_places.exit_room

## Between pictures nothing is drawn, so that a software renderer keeps up.
func _picture(place: String) -> void:
	if pictures_dir == "":
		return
	RenderingServer.render_loop_enabled = true
	for i in 8:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [pictures_dir, place])
	RenderingServer.render_loop_enabled = false

func _look(walk, at: Vector3) -> void:
	var view: Vector2 = walk._look_along(at - (walk.actor.global_position + walk.ref_basis().y * walk.EYE_UP))
	walk.yaw = view.x
	walk.pitch = view.y

# one press, by finger or by key -------------------------------------------------------------------------------------------------------------------

func _press(scene, label: String, id := "exc.use") -> bool:
	var offers: Array = scene.touch_state().get("actions", []) + scene.touch_state().get("utility", []) + scene.touch_state().get("menu", [])
	if not offers.any(func(act): return act[0] == id and (label == "" or act[1] in [label, WfExcursion.on_a_button(label)])):
		fail("nothing offers '%s' (%s)" % [label, offers.map(func(act): return act[1])])
		return false
	if by_keys:
		await key(id)
	else:
		WfInput.trigger(id)
		await _ticks(3)
	return true

func _hold(id: String, down: bool) -> void:
	if by_keys and down:
		Input.action_press(id)
	elif by_keys:
		Input.action_release(id)
	else:
		WfInput.set_virtual(id, 1.0 if down else 0.0)

func _go_until(arrived: Callable, at_most_s := RIDES_AT_MOST_S, id := "player.move_forward") -> bool:
	_hold(id, true)
	var s := await _until(arrived, at_most_s)
	_hold(id, false)
	await _ticks(10)
	return s >= 0.0

## Forward leads to the tour's next stop, so the other way along a line is Back, as for a visitor.
func _along(walk, way: float, arrived: Callable) -> bool:
	return await _go_until(arrived, ALONG_A_LINE_AT_MOST_S, "player.move_forward" if walk.forward_sign() == way else "player.move_back")

# on foot and through the tubes --------------------------------------------------------------------------------------------------------------------

func _walk_to(walk, goal: Vector3, arrived: Callable) -> bool:
	var way: Array = WfDeckWay.round_the_ring(walk, WfFrames.ring_index(walk.walk_zone), walk.actor.global_position, goal).slice(1)
	_hold("player.move_forward", true)
	for i in int(WALKS_AT_MOST_S * 60.0):
		if arrived.call():
			break
		while way.size() > 1 and _over_the_deck(walk, way[0]).length() < STEP_AHEAD_M:
			way.pop_front()
		walk.yaw = walk._look_along(_over_the_deck(walk, way[0])).x
		await get_tree().physics_frame
	_hold("player.move_forward", false)
	await _ticks(20)
	if not arrived.call():
		fail("did not walk there: %.1f m left at %s" % [_over_the_deck(walk, goal).length(), walk._vec(walk.actor.global_position)])
	return arrived.call()

func _over_the_deck(walk, to: Vector3) -> Vector3:
	var up: Vector3 = walk.loco.deck_up()
	return (to - walk.actor.global_position).slide(up)

func _up_to_the_trunk(walk, k: int) -> bool:
	while walk.use_label() != WfExcursion.LADDER_LABEL:
		if not await _walk_to(walk, WfDeckWay.ladder_foot(walk, k), func(): return walk.use_label() == WfExcursion.LADDER_LABEL or walk._walk_target() == "sight"):
			return false
		await _look_at_the_room_first(walk)
	await _press(walk, WfExcursion.LADDER_LABEL)
	var tube: WfLine = walk.lines["ACCESS_" + "AB"[k]]
	walk.yaw = walk._look_along(-tube.tangent(walk.ls)).x
	await _along(walk, -1.0, func(): return absf(walk.ls - float(tube.marks["hold"])) < 1e-6 and absf(walk.lv) < 1e-9)
	await _press(walk, "Use · stop the drum")
	await _until(func(): return walk.drum[k]["mode"] == "DESPUN" and walk.closures[walk._port_gate(k)]["value"] >= 1.0, 60.0)
	rail.h = walk
	rail.face(-tube.tangent(walk.ls))
	var out := await _along(walk, -1.0, func(): return walk.line.id == "BOARD")
	_expect(out, "ring %s leads up to the trunk (%s at %.2f, drum %s, gate %.2f)" % ["AB"[k], walk.line.id, walk.ls, walk.drum[k]["mode"], walk.closures[walk._port_gate(k)]["value"]])
	return out

func _down_from_the_trunk(walk, k: int) -> bool:
	var tube := "ACCESS_" + "AB"[k]
	var board: WfLine = walk.lines["BOARD"]
	rail.h = walk
	var way := signf(float(board.marks["RING_B"] if k == 1 else board.length()) - walk.ls)
	rail.face(board.tangent(walk.ls) * way)
	if k == 1:
		await _along(walk, way, walk.ring_b_in_reach)
		await _press(walk, WfExcursion.RING_B_LABEL)
		await _until(func(): return walk.line.id == tube, 60.0)
	else:
		await _along(walk, way, func(): return walk.line.id == tube)
	var at_the_drum := func(): return absf(walk.ls - float(walk.line.marks["hold"])) < 1e-6 and absf(walk.lv) < 1e-9
	rail.face(walk.line.tangent(walk.ls))
	await _along(walk, 1.0, func(): return at_the_drum.call() or walk.use_label() == "Use · open gate")
	if walk.use_label() == "Use · open gate":
		await _press(walk, "Use · open gate")
		await _ticks(200)
	await _along(walk, 1.0, at_the_drum)
	await _press(walk, "Use · turn the drum")
	await _until(func(): return walk.drum[k]["mode"] == "SYNCED", 60.0)
	rail.face(walk.line.tangent(walk.ls))
	var down := await _along(walk, 1.0, func(): return walk.move == "WALK")
	_expect(down, "the tube leads down to ring %s (%s at %.2f)" % ["AB"[k], walk.line.id, walk.ls])
	return down

func _along_the_trunk_to(walk, side_line: String) -> void:
	var board: WfLine = walk.lines["BOARD"]
	rail.h = walk
	var way := signf(float(board.marks[side_line]) - walk.ls)
	rail.face(board.tangent(walk.ls) * way)
	var visit: Node3D = walk.helm_visit if side_line == WfHelmVisit.LINE_ID else walk.airlock_visit
	_expect(await _along(walk, way, visit.in_reach), "the trunk leads to %s (%.2f of %.2f)" % [side_line, walk.ls, float(board.marks[side_line])])

# the loop by touch --------------------------------------------------------------------------------------------------------------------------------

func _by_touch(walk):
	var began := WfSession.clock_s
	walk._trunk_at("BOARD", float(walk.lines["BOARD"].marks[WfAirlockVisit.LINE_ID]) + 0.8)
	await _ticks(5)
	var ops = await _out_through_the_suit_room(walk)
	if ops == null:
		return null
	_expect(ops.ring_exit.can_go_in(), "the way to the ring exit begins at the station (%s)" % ops.hold_id)
	walk = await _in_through_the_roof(ops)
	notes["touch_s"] = snappedf(WfSession.clock_s - began, 0.1)
	return walk

func _through_the_rooms(walk):
	var began := WfSession.clock_s
	if not await _see_the_air_bay(walk):
		return null
	if not await _up_to_the_trunk(walk, 0) or not await _down_from_the_trunk(walk, 1):
		return null
	await _choose_a_course(walk)
	if not await _up_to_the_trunk(walk, 1):
		return null
	walk = await _fly_it_from_the_helm(walk)
	notes["rooms_s"] = snappedf(WfSession.clock_s - began, 0.1)
	return walk

func _out_through_the_suit_room(walk):
	await _picture("trunk")
	await _press(walk, "Use · into the suit room")
	await _until(func(): return walk.line.id == WfAirlockVisit.LINE_ID, 20.0)
	await _go_until(func(): return _visit(walk).at_the_suit(), 60.0)
	await _until(func(): return _visit(walk).room.suits.size() == 6, 20.0)
	await _ticks(120)
	await _picture("suit_room")
	await _take_the_suit_apart(walk)
	await _press(walk, "Use · climb into the suit")
	await _until(func(): return _visit(walk).page() != null, 40.0)
	await _pass_the_checks(_visit(walk).checks)
	await _go_until(func(): return _visit(walk).in_the_airlock(), 60.0)
	await _press(walk, "Use · shut the hatch")
	var ops = await _scene("exterior", walk)
	if ops == null:
		return null
	for state in ["CABIN", "VACUUM"]:
		await _comes_to(ops, state)
		await _press(ops, "", "evaops.interact")
	await _comes_to(ops, "OUTER_OPEN")
	await _press(ops, "", "evaops.go")
	await _until(func(): return ops.hold_id == ops.world.exit_hold["id"] and ops.rail.moving == 0 and ops.rail.goal_x == null, 90.0)
	await _ticks(10)
	await _picture("outside")
	return ops

func _take_the_suit_apart(walk) -> void:
	await _press(walk, "", "exc.ops")
	_visit(walk).suit_view.look_at_layer(0)
	for layers in 3:
		_visit(walk).suit_view.take_off()
		await _ticks(40)
	await _picture("suit_opened")
	_visit(walk).suit_view.leave()
	await _ticks(5)

func _pass_the_checks(checks: WfSuitChecks) -> void:
	for passes in 2:
		if by_keys:
			await key("exc.use")
		else:
			(checks.map.places()[-1] as WfMenuPlace).pressed.emit()
		await _ticks(5)
		await _picture("checks_%d" % passes)
		if passes == 0:
			_expect(await _until(checks.ready_to_go, 30.0) >= 0.0, "the suit passes its checks")

func _in_through_the_roof(ops):
	await _press(ops, "To the ring exit", "evaops.next")
	_expect(ops.ring_exit.on() and not ops.ring_exit.hud.menu.visible, "the way in begins without a menu")
	await _picture("to_the_ring_exit")
	await _picture_letting_go(ops.ring_exit)
	await _press(ops, "Go in", "evaops.go")
	await _press(ops, "", "evaops.fast")
	await _picture_the_way_in(ops.ring_exit)
	_expect(await _until(ops.ring_exit.at_the_roof_hatch, RIDES_AT_MOST_S) >= 0.0, "back on the roof with the hatch open (%s)" % ops.ring_exit.probe())
	await _picture("roof_hatch")
	await _press(ops, "Into the ring", "evaops.interact")
	var walk = await _scene("excursion", ops)
	if walk == null:
		return null
	await _ticks(10)
	_expect(_exit(walk).busy() and walk.move == "WALK" and walk.walk_zone == "RING_A", "suited below the hatch of ring A (%s, step %d)" % [walk.where(), _exit(walk).step_now])
	_expect(walk.bay_fronts.here().get("id", "") == _exit(walk)._exit["room"]["place"], "in the exit room (%s)" % walk.bay_fronts.here().get("id", ""))
	_expect(not walk.hud_goal.visible and walk.hud_prompt.visible, "only what this moment needs is shown")
	await _picture("back_in_the_exit_room")
	var s := await _until(func(): return not _exit(walk).busy(), 90.0)
	notes["hatch_to_free_s"] = snappedf(s, 0.1)
	_expect(s >= 0.0 and float(_exit(walk)._bay["shut"]) == 0.0 and _exit(walk).suits.size() == 2, "out of the suit, the front is up (step %d)" % _exit(walk).step_now)
	await _ticks(10)
	_expect(walk.hud_goal.visible or walk._reads_a_prompt() and (walk.hud_prompt.visible or WfInput.compact()), "neither the signs nor the prompt of this place are back")
	_look(walk, _exit(walk)._stand(1).origin + walk.ref_basis().y * 1.4)
	await _picture("ring_exit_room")
	return walk

func _picture_letting_go(way: WfRingExit) -> void:
	if pictures_dir == "":
		return
	way.let_go_at("ROOF_EDGE")
	await _ticks(150)
	await _picture("letting_go")
	way.way_in()
	await _ticks(5)

func _picture_the_way_in(way: WfRingExit) -> void:
	if pictures_dir == "":
		return
	for picture in [["along_the_tanks", WfRingExit.Stage.STILL], ["waiting_for_the_spoke", WfRingExit.Stage.WAITING], ["along_the_spoke", WfRingExit.Stage.RING]]:
		await _until(func(): return way.stage == picture[1], RIDES_AT_MOST_S)
		await _until(func(): return way.stage != picture[1] or way.stage == WfRingExit.Stage.WAITING or way.along_m < way.ring_rail.long_m * 0.6, 12.0)
		await _picture(picture[0])

func _see_the_air_bay(walk) -> bool:
	var points: WfMachinePoints = walk.learning
	var fan := points.machines.find_custom(func(q): return q["machine"].bay == "Prod_RA_AIR_Fan") + points.stations.size()
	if not await _walk_to(walk, points.centre(fan), func(): return walk._learning_in_reach() == fan and walk._walk_target() == ""):
		return false
	_look(walk, points.centre(fan))
	await _picture("air_bay_room")
	await _press(walk, "")
	_expect(points.open == fan and points.page().visible, "the air unit opens its panel")
	_expect(not walk.hud_status.is_visible_in_tree() or walk.hud_status.modulate.a == 0.0, "the status line steps aside at a machine")
	await _picture("air_bay")
	points.sheet.left.emit()
	await _ticks(10)
	return true

func _look_at_the_room_first(walk) -> void:
	if walk._walk_target() == "sight":
		await _press(walk, "Look closer")
		await _press(walk, "Next stop")

func _choose_a_course(walk) -> void:
	var table: WfNavigationTable = walk.ring_places.navigation
	if not await _walk_to(walk, table.place_in_reach(), func(): return walk._walk_target() == WfRingPlaces.WALK_TARGET):
		return
	_look(walk, table.place_in_reach() + walk.ref_basis().y * 0.8)
	await _picture("navigation_room")
	_expect(WfInput.uses_touch_labels() or walk._prompt_text().contains("choose a course"), "the signs say what a press does at the table (%s)" % walk._prompt_text())
	await _press(walk, "Use · choose a course")
	_expect(table.busy() and walk.touch_state()["panels"] == [table.table], "the chart table opens")
	table.table.choose(COURSE)
	await _ticks(5)
	await _picture("chart_table")
	table.table.keep.pressed.emit()
	await _until(func(): return not table.busy(), 5.0)
	_expect(WfSession.flight.planned == COURSE and not table.busy(), "the course waits at the helm (%s)" % WfSession.flight.planned)

func _fly_it_from_the_helm(walk):
	await _along_the_trunk_to(walk, WfHelmVisit.LINE_ID)
	await _press(walk, "Use · into the helm room")
	await _until(walk.helm_visit.on_the_way, 30.0)
	await _go_until(walk.helm_visit.seated, 60.0)
	await _press(walk, "Use · fly the ship")
	var helm = await _helm(walk)
	if helm == null:
		return null
	var offers: String = helm.voyage_helm.first.text
	_expect(offers == "Fly to %s" % WfSession.flight.destinations[COURSE]["name"], "the helm offers the chosen course (%s)" % offers)
	await _picture("helm")
	await _press_at_the_helm("helm.inside")
	walk = await _scene("excursion", helm)
	await _ticks(20)
	return walk

func _helm(old) -> Node:
	for i in 60 * 120:
		await get_tree().physics_frame
		var scene := get_tree().current_scene
		if scene != null and scene != old and scene.scene_file_path == WfSession.SCENES["helm"] and scene.is_node_ready() and WfSession.perspective == "helm":
			await _ticks(5)
			return scene
	fail("the helm did not open")
	return null

func _press_at_the_helm(id: String) -> void:
	WfInput.trigger(id)
	await _ticks(3)

# and back by keys ---------------------------------------------------------------------------------------------------------------------------------

func _by_keys(walk) -> void:
	var began := WfSession.clock_s
	if walk.move == "LINE":
		await _go_until(func(): return walk.line.id == "BOARD", 60.0, "player.move_back")
		if not await _down_from_the_trunk(walk, 0):
			return
	var room := _exit(walk)
	if not await _walk_to(walk, room._behind(1), func(): return room.use_label() != "" and walk._walk_target() == WfRingPlaces.WALK_TARGET):
		return
	var ops = await _out_through_the_roof(walk)
	if ops == null:
		return
	await _press(ops, "Go out", "evaops.go")
	await _until(func(): return ops.ring_exit.stage == WfRingExit.Stage.STILL, RIDES_AT_MOST_S)
	ops = await _reload_on_the_way(ops)
	if ops == null:
		return
	await _press(ops, "Go out", "evaops.go")
	await _press(ops, "", "evaops.fast")
	_expect(await _until(ops.ring_exit.at_the_airlock, RIDES_AT_MOST_S) >= 0.0, "out to the main airlock (%s)" % ops.ring_exit.probe())
	await _press(ops, "Spacewalk", "evaops.interact")
	await _ticks(20)
	await _press(ops, "", "evaops.exit")
	walk = await _scene("excursion", ops)
	if walk == null:
		return
	await _ticks(20)
	_expect(_visit(walk).at_the_suit() and not _exit(walk).busy() and WfSession.ring_exit.is_empty(), "in through the airlock ends in the suit room (%s)" % walk.where())
	notes["keys_s"] = snappedf(WfSession.clock_s - began, 0.1)

func _out_through_the_roof(walk):
	var room := _exit(walk)
	await _press(walk, "Use · climb into the suit")
	_expect(await _until(func(): return room.page() != null, 40.0) >= 0.0, "in the suit, its back shut (step %d)" % room.step_now)
	await _pass_the_checks(room.checks)
	await _ticks(60)
	await _press(walk, "Use · stop, air back in")
	_expect(await _until(func(): return not room.busy(), 60.0) >= 0.0, "a change of mind leads back into the room (step %d)" % room.step_now)
	await _press(walk, "Use · climb into the suit")
	await _until(func(): return room.page() != null, 40.0)
	await _pass_the_checks(room.checks)
	notes["checks_to_open_hatch_s"] = snappedf(await _until(func(): return room.step_now == WfRingExitRoom.BELOW_THE_HATCH, 90.0), 0.1)
	await _picture("below_the_open_hatch")
	await _press(walk, "Use · climb out")
	var ops = await _scene("exterior", walk)
	if ops == null:
		return null
	await _ticks(10)
	_expect(ops.ring_exit.on() and ops.ring_exit.stage == WfRingExit.Stage.ROOF and not ops.ring_exit.hud.menu.visible, "out on the roof (%s)" % ops.ring_exit.probe())
	await _picture("out_on_the_roof")
	return ops

func _reload_on_the_way(ops):
	var was: Dictionary = ops.ring_exit.record()
	WfSession.publish()
	WfSession.ring_exit = JSON.parse_string(JSON.stringify(WfSession.ring_exit))
	WfSession.views.let_go("interior")
	WfSession.perspective = ""
	get_tree().change_scene_to_file(WfSession.SCENES["exterior"])
	var again = await _scene("exterior", ops)
	if again == null:
		return null
	await _ticks(10)
	var now: Dictionary = again.ring_exit.record()
	_expect(now.get("stage") == was["stage"] and absf(float(now.get("along_m", -9.0)) - float(was["along_m"])) < 1.0, "a reload goes on along the way out (%s, was %s)" % [now, was])
	return again

func _end() -> void:
	print("WF_GODOT_LOOP " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"clock_s": snappedf(WfSession.clock_s, 0.01), "wall_s": snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1)}))
	get_tree().quit(0 if fails.is_empty() else 1)
