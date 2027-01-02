class_name WfAirlockCheck
extends WfInspectionCheck
## Headless check of the EVA airlock passage (-- --check-airlock --without-suit-room --tour): a visitor goes by the touch buttons from the trunk through the
## inner hatch, takes the suit apart, puts it together and climbs in (WfSuitView), then goes through the pressure cycle and the outer hatch
## along the rail to the equipment station, takes the drone and stows it, and comes back the same way. On the way: cancelled cycles,
## a checkpoint, a reload from the page store's text, a tow and a coming burn that hold the hatch, and afterwards
## the direct spacewalk as it was. Prints one WF_GODOT_AIRLOCK line and quits.

const NEAR_THE_WAY_M := 0.12
const SUIT_THICKNESS_M := {"foot_l": 0.1, "foot_r": 0.1, "ball_l": 0.07, "ball_r": 0.07, "calf_l": 0.1, "calf_r": 0.1, "pelvis": 0.2, "spine_03": 0.32, "head": 0.18}
const FRAMES_TO_TAKE_HOLD := 10
const WRIST_TO_RAIL_M := 0.14
const FLIGHT_STEP_S := 60.0

var both_open := false
var open_with_air := false
var unclipped_on_the_way := false
var most_off_the_way_m := 0.0
var closest_to_a_wall_m := INF
var least_room_at := {}
var farthest_grip_m := 0.0
var _wrists_of: WfEvaOps = null
var _frames_watched := 0

func _physics_process(dt: float) -> void:
	super(dt)
	var scene := get_tree().current_scene
	if scene is WfEvaOps and scene.airlock != null and scene.airlock.built():
		_watch(scene)

func _watch(ops: WfEvaOps) -> void:
	var cycle := ops.airlock.cycle
	both_open = both_open or cycle.inner > 0.0 and cycle.outer > 0.0
	open_with_air = open_with_air or cycle.outer > 0.0 and not cycle.in_vacuum() or cycle.inner > 0.0 and not cycle.at_cabin_pressure()
	if not ops.airlock.inside() or not ops.rail.settled():
		return
	unclipped_on_the_way = unclipped_on_the_way or not ops.suit.tether_on and cycle.outer > 0.0
	if ops.suit.carried_to != null:
		most_off_the_way_m = maxf(most_off_the_way_m, ops.suit.global_position.distance_to((ops.suit.carried_to as Transform3D).origin))
	closest_to_a_wall_m = minf(closest_to_a_wall_m, _room_beside(ops))
	if _wrists_of != ops:
		_wrists_of = ops
		_frames_watched = 0
	_frames_watched += 1
	if _frames_watched < FRAMES_TO_TAKE_HOLD:
		return
	var grip_m := _nearer_wrist_off_the_rail(ops)
	if grip_m > farthest_grip_m:
		farthest_grip_m = grip_m
		notes["loosest_grip"] = [snappedf(ops.rail.place(), 0.01), _state(ops), snappedf(grip_m, 0.001), Engine.get_physics_frames()]

## The least room between the suit's joints, each with the suit's thickness there, and the nearest wall: less than nothing where it touches.
func _room_beside(ops: WfEvaOps) -> float:
	var chamber := ops.airlock.chamber
	var room := INF
	for joint: String in SUIT_THICKNESS_M:
		var q: Vector3 = ops.suit_rig.bone_world(joint) - chamber.foot
		var r := q.dot(chamber.out)
		var aside := (q - chamber.out * r).length() + float(SUIT_THICKNESS_M[joint])
		var here := INF
		if r < float(chamber.spec["outer_bulkhead_r_m"]):
			here = float(chamber.spec["clear_radius_m"]) - aside
		elif r < float(chamber.spec["shell_r_m"][1]):
			here = float(chamber.spec["outer_opening_radius_m"]) - aside
		least_room_at[joint] = snappedf(minf(float(least_room_at.get(joint, INF)), here), 0.001)
		room = minf(room, here)
	return room

func _nearer_wrist_off_the_rail(ops: WfEvaOps) -> float:
	var near := INF
	var out_of_the_picture := ops.suit.global_transform * ops.smooth.picture_of(ops.suit).global_transform.affine_inverse()
	for wrist: Node3D in _wrists(ops):
		for u in range(-10, 11):
			near = minf(near, (out_of_the_picture * wrist.global_position).distance_to(ops.airlock.path.point(ops.rail.place() + u * 0.05)))
	return near

func _wrists(ops: WfEvaOps) -> Array:
	var skeleton: Skeleton3D = ops.suit_rig.model.find_children("*", "Skeleton3D", true, false)[0]
	return ["l", "r"].map(func(side: String) -> Node3D:
		var known := skeleton.get_node_or_null("CHECK_WRIST_" + side)
		if known != null:
			return known
		var wrist := BoneAttachment3D.new()
		wrist.name = "CHECK_WRIST_" + side
		skeleton.add_child(wrist)
		wrist.bone_name = "hand_" + side
		return wrist)

func _expect(held: bool, what: String) -> void:
	if not held:
		fail(what)

func _run() -> void:
	WfSession.fly("voyage")
	var walk = await _scene("excursion")
	if walk == null:
		return _end()
	await _ticks(30)
	await _into_the_chamber(walk)
	await _take_the_suit_apart(walk)
	var ops = await _held_back_by_tugs(walk)
	if ops == null:
		return _end()
	await _cycle_with_changes_of_mind(ops)
	ops = await _reload(ops, "in vacuum")
	if ops == null:
		return _end()
	await _held_back_by_a_burn(ops)
	await _out_to_the_station(ops)
	ops = await _reload(ops, "at the station")
	if ops == null:
		return _end()
	await _take_and_stow_the_drone(ops)
	await _back_through_the_hatch(ops)
	await press_eva(ops, "evaops.interact")
	walk = await _scene("excursion", ops)
	if walk == null:
		return _end()
	await _ticks(30)
	_expect(walk.airlock_visit.inside() and WfSession.airlock.is_empty(), "the suit comes off in the chamber (%s)" % walk.where())
	await _pull(walk, "player.move_back", func(): return walk.line.id == "BOARD")
	_expect(walk.line.id == "BOARD" and walk.where() == "trunk", "the visitor is back in the trunk (%s)" % walk.where())
	await _straight_outside(walk)
	_expect(not both_open, "both hatches were open at once")
	_expect(not open_with_air, "a hatch was open against the wrong pressure")
	_expect(not unclipped_on_the_way, "the tether was off beside the open hatch")
	_expect(most_off_the_way_m < NEAR_THE_WAY_M, "the body strayed %.2f m from the way" % most_off_the_way_m)
	_expect(closest_to_a_wall_m > 0.0, "the suit reached %.2f m from a wall" % closest_to_a_wall_m)
	_expect(farthest_grip_m < WRIST_TO_RAIL_M, "no hand was on the rail (%.2f m off)" % farthest_grip_m)
	_expect(clock_back == 0.0, "the ship clock never runs back")
	notes["way"] = {"off_m": snappedf(most_off_the_way_m, 0.001), "room_m": snappedf(closest_to_a_wall_m, 0.001), "room_at": least_room_at, "grip_m": snappedf(farthest_grip_m, 0.001)}
	_end()

func _into_the_chamber(walk) -> void:
	walk.enter_line("BOARD", float(walk.lines["BOARD"].marks[WfAirlockVisit.LINE_ID]) + 0.8)
	await _ticks(5)
	await press_walk(walk, "Use · into the airlock")
	await _until(func(): return walk.line.id == WfAirlockVisit.LINE_ID, 20.0)
	var in_s := await _pull(walk, "player.move_forward", func(): return walk.airlock_visit.at_the_suit())
	notes["trunk_to_chamber_s"] = snappedf(in_s, 0.1)
	_expect(walk.airlock_visit.at_the_suit() and walk.airlock_visit.hatch_open(), "the visitor floats into the chamber (%s, %.2f)" % [walk.line.id, walk.ls])

func _take_the_suit_apart(walk) -> void:
	_expect("exc.ops" in walk.touch_state()["actions"].map(func(a): return a[0]), "a touch button takes the suit apart")
	WfInput.trigger("exc.ops")
	await _ticks(5)
	var view: WfSuitView = walk.airlock_visit.suit_view
	if view == null:
		return fail("the suit view did not open")
	await _until(func(): return view.stage.is_node_ready(), 60.0)
	_expect(view.stage.ok and walk.touch_state()["panels"] == [view], "the suit stands in the view and takes touches")
	var place: float = walk.ls
	Input.action_press("player.move_back")
	await _ticks(20)
	Input.action_release("player.move_back")
	_expect(absf(walk.ls - place) < 0.02, "the visitor stays at the suit while the view is open (%.3f to %.3f m)" % [place, walk.ls])
	var pictures := {}
	for row in WfSuitLayers.ALL:
		view.use()
		await _suit_settles(view)
		_expect(view.stage.shows(row["id"]) and view.map.picture.chosen == row["id"], "%s is shown on the suit" % row["name"])
		pictures[view.words.text] = true
		view.use()
		await _suit_settles(view)
		pictures[view.words.text] = true
	_expect(pictures.size() == 2 * WfSuitLayers.count(), "every layer says what it does and what happens without it")
	_expect(view.at_the_end() and WfSuitLayers.ALL.slice(0, -1).all(func(row): return not view.stage.shows(row["id"])), "all layers are off")
	view.ops()
	_expect(not view.off, "a layer goes back on")
	view.put_together()
	await _suit_settles(view)
	_expect(WfSuitLayers.ALL.all(func(row): return view.stage.shows(row["id"]) or row["id"] == WfSuitLayers.BODY), "the suit is together and empty")
	view.leave()
	await _ticks(3)
	_expect(walk.airlock_visit.suit_view == null and walk.use_label() == "Use · suit up", "the view closes and the suit waits")

func _suit_settles(view: WfSuitView) -> void:
	await _until(func(): return view.stage.settled(), 5.0)

func _climb_in_from_the_view(walk) -> void:
	WfInput.trigger("exc.ops")
	await _ticks(5)
	walk.airlock_visit.suit_view.put_together()
	await _ticks(3)
	WfInput.trigger("exc.use")

func _pull(walk, action: String, arrived: Callable) -> float:
	Input.action_press(action)
	var s := await _until(arrived, 60.0)
	Input.action_release(action)
	await _ticks(5)
	return s

func _held_back_by_tugs(walk):
	var voyage: WfVoyage = WfSession.flight
	voyage.command_helm("go", "MARS")
	await _ticks(3)
	await press_walk(walk, "Use · suit up")
	await _ticks(30)
	_expect(WfSession.perspective == "interior" and WfSession.eva_hold() != "", "nobody suits up while tugs pull")
	_fly_until(voyage, "CLEAR")
	await _climb_in_from_the_view(walk)
	var ops = await _scene("exterior", walk)
	if ops == null:
		return null
	await _ticks(10)
	_expect(ops.start_kind == WfAirlockPassage.START and ops.airlock.inside() and ops.drone_parked and ops.suit.tether_on, "suited in the chamber, clipped on, the drone at the station")
	_expect(not ops.airlock.run()[1] > float(ops.pkg["passage"]["joins_u"]), "the shut hatch ends the rail for the hands")
	return ops

func _fly_until(voyage: WfVoyage, phase: String) -> void:
	for i in 20000:
		if voyage.phase == phase:
			return
		voyage.tick(FLIGHT_STEP_S)
	fail("the voyage did not come to %s (%s)" % [phase, voyage.phase])

func _state(ops: WfEvaOps) -> String:
	return ops.airlock.cycle.state()

func _comes_to(ops: WfEvaOps, state: String, max_s := 30.0) -> float:
	var s := await _until(func(): return _state(ops) == state, max_s)
	_expect(s >= 0.0, "the airlock did not come to %s (%s)" % [state, _state(ops)])
	return s

func _cycle_with_changes_of_mind(ops: WfEvaOps) -> void:
	await _comes_to(ops, "CABIN")
	await press_eva(ops, "evaops.interact")
	await _ticks(120)
	var half: float = ops.airlock.cycle.kpa
	_expect(half < ops.airlock.cycle.cabin_kpa() - 5.0 and _state(ops) == "VENTING", "the air goes out (%.0f kPa)" % half)
	WfInput.trigger("evaops.exit")
	await _ticks(3)
	_expect(WfSession.perspective == "exterior", "the inner hatch stays locked at %.0f kPa" % half)
	await press_eva(ops, "evaops.interact")
	await _comes_to(ops, "CABIN")
	await press_eva(ops, "evaops.interact")
	notes["vent_s"] = snappedf(await _comes_to(ops, "VACUUM"), 0.1)
	await press_eva(ops, "evaops.interact")
	await _ticks(60)
	await press_eva(ops, "evaops.interact")
	_expect(_state(ops) == "OUTER_CLOSING", "the opening hatch shuts again on Cancel (%s)" % _state(ops))
	await _comes_to(ops, "VACUUM")
	await press_eva(ops, "evaops.go")
	await _ticks(120)
	_expect(_state(ops) == "FILLING", "the air comes back on Repressurise (%s)" % _state(ops))
	WfInput.trigger("evaops.checkpoint")
	await _ticks(5)
	_expect(_state(ops) == "VACUUM" and ops.airlock.inside() and ops.drone_parked, "the checkpoint brings back the chamber in vacuum (%s)" % _state(ops))

## What the page store gives back after a reload: the session's record as text, and the spacewalk opened again from it.
func _reload(ops: WfEvaOps, where: String):
	WfSession.publish()
	var u := ops.rail.place()
	var was := _state(ops)
	var hold := ops.hold_id
	WfSession.airlock = JSON.parse_string(JSON.stringify(WfSession.airlock))
	get_tree().root.remove_child(ops)
	WfSession.publish()
	get_tree().root.add_child(ops)
	get_tree().current_scene = ops
	WfSession.airlock = JSON.parse_string(JSON.stringify(WfSession.airlock))
	var record: Dictionary = WfSession.airlock.duplicate(true)
	ops.airlock.left_by_the_walk = true
	WfSession.perspective = ""
	get_tree().change_scene_to_file(WfSession.SCENES["exterior"])
	await _ticks(1)
	WfSession.airlock = record
	var again = await _scene("exterior", ops)
	if again == null:
		return null
	await _ticks(20)
	_expect(_state(again) == was and absf(again.rail.place() - u) < 0.05 and again.hold_id == hold and again.drone_parked,
		"after a reload %s the visitor goes on where they were (%s, %.2f m off, %s)" % [where, _state(again), absf(again.rail.place() - u), again.hold_id])
	return again

func _held_back_by_a_burn(ops: WfEvaOps) -> void:
	var voyage: WfVoyage = WfSession.flight
	while not voyage.starts_a_burn_within(WfSession.EVA_CLEAR_OF_BURNS_S) and voyage.phase == "CLEAR":
		voyage.tick(FLIGHT_STEP_S)
	_expect(WfSession.eva_hold() != "", "a burn comes (%s)" % voyage.phase)
	await press_eva(ops, "evaops.interact")
	await _ticks(10)
	_expect(_state(ops) == "VACUUM", "the outer hatch stays shut before a burn (%s)" % _state(ops))
	notes["burn_hold"] = ops.messages[-1]["t"]
	WfSession.fly("voyage")

func _out_to_the_station(ops: WfEvaOps) -> void:
	await press_eva(ops, "evaops.interact")
	await _comes_to(ops, "OUTER_OPEN")
	await press_eva(ops, "evaops.go")
	var s := await _until(func(): return ops.hold_id == ops.world.exit_hold["id"] and ops.rail.moving == 0 and ops.rail.goal_x == null, 90.0)
	notes["chamber_to_station_s"] = snappedf(s, 0.1)
	await _ticks(10)
	_expect(s > 0.0 and not ops.airlock.inside() and ops.suit.held, "hand over hand out to the station (%s, %.2f)" % [ops.hold_id, ops.rail.place()])

func _take_and_stow_the_drone(ops: WfEvaOps) -> void:
	await press_eva(ops, "evaops.dock")
	notes["take_s"] = snappedf(await _until(func(): return ops.docked, 90.0), 0.1)
	_expect(ops.docked, "the drone docks from its socket (%s)" % ops.dops.name())
	await _off_the_strut_again(ops)
	Input.action_press("evaops.back")
	await _ticks(400)
	Input.action_release("evaops.back")
	_expect(not ops.airlock.inside(), "nobody goes in with the drone on the back (%.2f)" % ops.rail.place())
	await press_eva(ops, "evaops.go")
	await _until(func(): return ops.hold_id == ops.world.exit_hold["id"] and ops.rail.moving == 0 and ops.rail.goal_x == null, 30.0)
	await press_eva(ops, "evaops.dock")
	notes["stow_s"] = snappedf(await _until(func(): return ops.drone_parked, 120.0), 0.1)
	await _ticks(600)
	_expect(ops.drone_parked and ops.drone.global_position.distance_to(ops.world.station["socket"]) < 0.02, "the drone is back in its socket (%s)" % ops.dops.name())

func _off_the_strut_again(ops: WfEvaOps) -> void:
	Input.action_press("evaops.fwd")
	var stopped := await _until(func(): return str(ops.messages[-1]["t"]).begins_with("Something stands"), 60.0)
	await _ticks(60)
	Input.action_release("evaops.fwd")
	var at := ops.rail.place()
	_expect(stopped > 0.0 and ops.rail.hand_speed_m_s == 0.0, "the strut stops the hands (%.2f, %.2f m/s)" % [at, ops.rail.hand_speed_m_s])
	Input.action_press("evaops.back")
	await _ticks(180)
	Input.action_release("evaops.back")
	notes["strut"] = {"at": snappedf(at, 0.01), "back_m": snappedf(at - ops.rail.place(), 0.01)}
	_expect(at - ops.rail.place() > 0.3, "the way back from the strut is free (%.2f m)" % (at - ops.rail.place()))

func _back_through_the_hatch(ops: WfEvaOps) -> void:
	await press_eva(ops, "evaops.go")
	var s := await _until(func(): return ops.hold_id == WfAirlockPassage.HOLDS[0] and ops.rail.moving == 0 and ops.rail.goal_x == null, 90.0)
	notes["station_to_chamber_s"] = snappedf(s, 0.1)
	_expect(s > 0.0, "hand over hand back to the first handhold (%s, %.2f)" % [ops.hold_id, ops.rail.place()])
	await press_eva(ops, "evaops.interact")
	notes["shut_and_fill_s"] = snappedf(await _comes_to(ops, "CABIN"), 0.1)

func _straight_outside(walk) -> void:
	WfInput.trigger("exc.eva")
	var ops = await _scene("exterior", walk)
	if ops == null:
		return
	await _ticks(30)
	_expect(ops.start_kind == "TOUR" and not ops.airlock.inside() and ops.backpack.worn and ops.suit.held and ops.hold_id == ops.world.exit_hold["id"],
		"the direct spacewalk opens as before (%s)" % ops.start_kind)
	WfInput.trigger("evaops.exit")
	walk = await _scene("excursion", ops)

func _end() -> void:
	print("WF_GODOT_AIRLOCK " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"clock_s": snappedf(WfSession.clock_s, 0.01), "wall_s": snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1)}))
	get_tree().quit(0 if fails.is_empty() else 1)
