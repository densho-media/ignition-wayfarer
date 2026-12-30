class_name WfSuitRoomCheck
extends WfAirlockCheck
## Headless check of the way outside through the suit room (-- --check-suit-room --with-suit-room --tour): from the trunk into the drum by the
## touch buttons, into a suit and out again, into it once more, the three checks by Use and by the drawn places, held back by tugs, soles first
## into the airlock, the pressure cycle and out to the station, back the same way to the stand and out of the suit. Then a reload in the room,
## a direct spacewalk that ends in the room, and the whole way in once more by keys. Prints one WF_GODOT_SUIT_ROOM line and quits.

const EYE_CLEAR_OF_WALLS_M := 0.12
const LAST_NOTE := "direct_return"

var least_room_round_the_eye_m := INF
var _least_at := {}
var _free: Array = []

func _physics_process(dt: float) -> void:
	super(dt)
	var scene := get_tree().current_scene
	if scene is WfExcursion and scene.airlock_visit is WfSuitRoomVisit and scene.airlock_visit.on_the_way() and is_instance_valid(scene.actor):
		_watch_the_eye(scene)
		var cycle: WfAirlockCycle = scene.airlock_visit.cycle
		open_with_air = open_with_air or cycle.inner > 0.0 and not cycle.at_cabin_pressure()

func _watch_the_eye(walk: WfExcursion) -> void:
	if _free.is_empty():
		_free = _spaces()
	var eye: Vector3 = walk.actor.global_position + (walk.line.at(walk.ls)[1] as Vector3) * 0.2
	if Vector2(eye.y, eye.z).length() < 1.6:
		return
	var clear := -INF
	for space in _free:
		clear = maxf(clear, float(space[2]) - eye.distance_to(Geometry3D.get_closest_point_to_segment(eye, space[0], space[1])))
	if clear < least_room_round_the_eye_m:
		least_room_round_the_eye_m = clear
		_least_at = {"at": [snappedf(eye.x, 0.01), snappedf(eye.y, 0.01), snappedf(eye.z, 0.01)], "step": walk.airlock_visit.step, "s": snappedf(walk.ls, 0.01)}

func _spaces() -> Array:
	var plan := WfSuitRoomPlan.plan()
	var hatch := WfSuitRoomPlan.hatch()
	var lock := WfAirlockVisit.package()
	var out := WfEvaPkg.v(WfEvaPkg.load_package()["ship"]["route"]["rail_up"]).normalized()
	var foot := Vector3.RIGHT * float(lock["x"])
	var found := [[hatch, hatch + Vector3.RIGHT * float(plan["drum"]["clear_height_m"]), float(plan["drum"]["clear_radius_m"])],
		[hatch, WfSuitRoomPlan.junction(), float(plan["lock_passage"]["clear_m"]) * 0.5],
		[foot + out * float(lock["inner_bulkhead_r_m"]), foot + out * float(lock["outer_bulkhead_r_m"]), float(lock["clear_radius_m"])]]
	var bends: Array = plan["trunk_passage"]["points_m"].map(func(at): return WfSuitRoomPlan.point(at))
	bends.push_front(Vector3(bends[0].x, 0.0, 0.0))
	for i in bends.size() - 1:
		found.append([bends[i], bends[i + 1], float(plan["trunk_passage"]["clear_m"]) * 0.5])
	return found

func _run() -> void:
	WfSession.fly("voyage")
	var walk = await _scene("excursion")
	if walk == null:
		return _end()
	await _ticks(30)
	_expect(walk.airlock_visit is WfSuitRoomVisit, "the suit room is switched on")
	await _into_the_room(walk)
	await _in_and_out_again(walk)
	await _into_the_suit(walk)
	await _checked_by_hand(walk)
	var ops = await _through_the_passage(walk)
	if ops == null:
		return _end()
	await _comes_to(ops, "CABIN")
	await press_eva(ops, "evaops.interact")
	await _comes_to(ops, "VACUUM")
	await press_eva(ops, "evaops.interact")
	await _out_to_the_station_when_open(ops)
	await _back_through_the_hatch(ops)
	_expect(ops.airlock.use_label() == "To the suit room", "the airlock leads to the suit room (%s)" % ops.airlock.use_label())
	await press_eva(ops, "evaops.interact")
	walk = await _scene("excursion", ops)
	if walk == null:
		return _end()
	await _home_to_the_stand(walk)
	walk = await _reload_in_the_room(walk)
	if walk == null:
		return _end()
	walk = await _straight_out_and_in(walk)
	if walk == null:
		return _end()
	await _again_by_keys(walk)
	_expect(not both_open, "both hatches of the airlock were open at once")
	_expect(not open_with_air, "a hatch was open against the wrong pressure")
	_expect(least_room_round_the_eye_m > EYE_CLEAR_OF_WALLS_M, "the eye came %.2f m near a wall" % least_room_round_the_eye_m)
	_expect(clock_back == 0.0, "the ship clock never runs back")
	notes["eye"] = {"room_m": snappedf(least_room_round_the_eye_m, 0.01), "where": _least_at}
	_expect(notes.has("by_keys_s"), "the check ran to its end")
	_end()

func _visit(walk) -> WfSuitRoomVisit:
	return walk.airlock_visit

func _into_the_room(walk) -> void:
	walk.enter_line("BOARD", float(walk.lines["BOARD"].marks[WfAirlockVisit.LINE_ID]) + 0.8)
	await _ticks(5)
	await press_walk(walk, "Use · into the suit room")
	await _until(func(): return walk.line.id == WfAirlockVisit.LINE_ID, 20.0)
	notes["trunk_to_room_s"] = snappedf(await _pull(walk, "player.move_forward", func(): return _visit(walk).at_the_suit()), 0.1)
	_expect(_visit(walk).at_the_suit(), "the visitor floats into the suit room (%s, %.2f)" % [walk.line.id, walk.ls])
	await _until(func(): return _visit(walk).room.suits.size() == 6, 20.0)
	_expect(_visit(walk).room.suits.size() == 6, "six suits hang in the room (%d)" % _visit(walk).room.suits.size())
	if _visit(walk).room.suits.size() == 6:
		notes["suit_triangles"] = _visit(walk).room.suits[0].triangles()

func _climbs_into(walk, suit: int) -> void:
	walk.yaw = walk._look_along(WfSuitRoomPlan.faces(suit)).x
	walk.pitch = 0.0
	await _ticks(3)
	await press_walk(walk, "Use · climb into the suit")
	var s := await _until(func(): return _visit(walk).page() != null, 40.0)
	notes["climb_in_s"] = snappedf(s, 0.1)
	_expect(s >= 0.0 and _visit(walk).suit == suit, "the visitor is in suit %d and the back is shut (step %d)" % [suit + 1, _visit(walk).step])

func _in_and_out_again(walk) -> void:
	await _climbs_into(walk, 3)
	_place(walk, "Climb out").pressed.emit()
	await _until(func(): return _visit(walk).at_the_suit(), 40.0)
	_expect(_visit(walk).at_the_suit() and _visit(walk).page() == null, "climbing out again leads back into the room (step %d)" % _visit(walk).step)
	_expect(_visit(walk).cycle.inner == 0.0, "nothing of the airlock moved")

func _climbs_in_from_the_view_of_the_layers(walk) -> void:
	walk.yaw = walk._look_along(WfSuitRoomPlan.faces(1)).x
	await _ticks(3)
	_expect("exc.ops" in walk.touch_state()["actions"].map(func(a): return a[0]), "a touch button takes the suit apart")
	WfInput.trigger("exc.ops")
	await _ticks(5)
	var view: WfSuitView = _visit(walk).suit_view
	if view == null:
		return fail("the suit does not come apart in the suit room")
	view.put_together()
	await _ticks(3)
	WfInput.trigger("exc.use")
	await _until(func(): return _visit(walk).page() != null, 40.0)
	_expect(_visit(walk).suit_view == null and _visit(walk).suit == 1 and _visit(walk).page() != null, "from the layers straight into suit 2 (step %d)" % _visit(walk).step)

func _into_the_suit(walk) -> void:
	await _climbs_in_from_the_view_of_the_layers(walk)

func _place(walk, words: String) -> WfMenuPlace:
	for place: WfMenuPlace in _visit(walk).checks.map.places():
		if place.name_shown() == words:
			return place
	fail("the checks offer no '%s'" % words)
	return WfMenuPlace.new()

func _checked_by_hand(walk) -> void:
	var checks := _visit(walk).checks
	_expect(walk.touch_state().get("panels", []) == [checks], "a finger reaches the places of the checks")
	_place(walk, WfSuitChecks.CHECKS[1]["name"]).pressed.emit()
	_expect(checks.passed.is_empty() and checks.words.text.contains(WfSuitChecks.CHECKS[1]["why"]), "a press on a check says why")
	_place(walk, "Check the suit").pressed.emit()
	await _ticks(5)
	_expect(checks.testing() and checks.go_on_label() == "", "nobody floats off while a check runs")
	notes["checks_s"] = snappedf(await _until(checks.ready_to_go, 30.0), 0.1)
	_place(walk, "To the airlock").pressed.emit()
	await _ticks(5)
	_expect(_visit(walk).step == WfSuitRoomVisit.SUITED and walk.ls == 0.0 and _visit(walk).page() == null, "the stand lets go")

func _through_the_passage(walk):
	notes["room_to_lock_s"] = snappedf(await _pull(walk, "player.move_forward", func(): return _visit(walk).in_the_airlock()), 0.1)
	_expect(_visit(walk).in_the_airlock(), "soles first into the airlock (%.2f of %.2f)" % [walk.ls, walk.line.length()])
	var voyage: WfVoyage = WfSession.flight
	voyage.command_helm("go", "MARS")
	await _ticks(3)
	await press_walk(walk, "Use · shut the hatch")
	await _ticks(30)
	_expect(WfSession.perspective == "interior" and WfSession.eva_hold() != "", "nobody leaves while tugs pull")
	_fly_until(voyage, "CLEAR")
	await press_walk(walk, "Use · shut the hatch")
	var ops = await _scene("exterior", walk)
	if ops == null:
		return null
	await _ticks(10)
	_expect(ops.start_kind == WfAirlockPassage.START and ops.airlock.inside() and ops.suit.tether_on, "suited in the airlock, clipped on")
	_expect(ops.airlock.suit_room != null, "the drum stands beside the airlock outside")
	return ops

func _out_to_the_station_when_open(ops: WfEvaOps) -> void:
	await _comes_to(ops, "OUTER_OPEN")
	await press_eva(ops, "evaops.go")
	var s := await _until(func(): return ops.hold_id == ops.world.exit_hold["id"] and ops.rail.moving == 0 and ops.rail.goal_x == null, 90.0)
	await _ticks(10)
	_expect(s > 0.0 and not ops.airlock.inside(), "out to the station (%s)" % ops.hold_id)

func _home_to_the_stand(walk) -> void:
	await _ticks(10)
	_expect(_visit(walk).step == WfSuitRoomVisit.HOMEWARD and _visit(walk).suit == 1 and walk.ls < 0.05, "back inside in the same suit, still in the airlock (step %d)" % _visit(walk).step)
	notes["lock_to_stand_s"] = snappedf(await _pull(walk, "player.move_forward", func(): return _visit(walk).step != WfSuitRoomVisit.HOMEWARD), 0.1)
	notes["climb_out_s"] = snappedf(await _until(func(): return _visit(walk).at_the_suit(), 40.0), 0.1)
	_expect(_visit(walk).at_the_suit(), "out of the suit in the room (step %d)" % _visit(walk).step)
	_expect(WfWalkPlace.of(walk) == {"on": WfAirlockVisit.LINE_ID}, "the visit keeps the room as the place")

## The page opened again while the visitor stands in the room: the walk is built anew from the stored record.
func _reload_in_the_room(walk):
	WfSession.publish()
	WfSession.walk = JSON.parse_string(JSON.stringify(WfWalkPlace.of(walk)))
	WfSession.habitat = JSON.parse_string(JSON.stringify(WfSession.habitat))
	WfSession.perspective = ""
	get_tree().change_scene_to_file(WfSession.SCENES["interior"])
	var again = await _scene("excursion", walk)
	if again == null:
		return null
	await _ticks(20)
	_expect(_visit(again).at_the_suit() and _visit(again).suit == 1, "after a reload the visitor is in the room (%s, step %d)" % [again.line.id, _visit(again).step])
	return again

func _straight_out_and_in(walk):
	WfInput.trigger("exc.eva")
	var ops = await _scene("exterior", walk)
	if ops == null:
		return null
	await _ticks(30)
	_expect(ops.start_kind == "TOUR" and ops.backpack.worn and ops.hold_id == ops.world.exit_hold["id"], "the direct spacewalk opens as before (%s)" % ops.start_kind)
	WfInput.trigger("evaops.exit")
	walk = await _scene("excursion", ops)
	if walk == null:
		return null
	await _ticks(20)
	_expect(_visit(walk).at_the_suit() and walk.where() != "trunk", "in from outside ends in the suit room, out of the suit (%s, step %d)" % [walk.line.id, _visit(walk).step])
	notes[LAST_NOTE] = walk.where()
	return walk

func _again_by_keys(walk) -> void:
	var began := WfSession.clock_s
	await key("exc.use")
	await _until(func(): return _visit(walk).page() != null, 40.0)
	await key("exc.use")
	await _until(func(): return _visit(walk).checks.ready_to_go(), 30.0)
	await key("exc.use")
	await _ticks(5)
	await _pull(walk, "player.move_forward", func(): return _visit(walk).in_the_airlock())
	await key("exc.use")
	var ops = await _scene("exterior", walk)
	if ops == null:
		return
	notes["by_keys_s"] = snappedf(WfSession.clock_s - began, 0.1)
	await _ticks(10)
	_expect(ops.airlock.inside(), "by keys into the airlock")

func _end() -> void:
	print("WF_GODOT_SUIT_ROOM " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"clock_s": snappedf(WfSession.clock_s, 0.01), "wall_s": snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1)}))
	get_tree().quit(0 if fails.is_empty() else 1)
