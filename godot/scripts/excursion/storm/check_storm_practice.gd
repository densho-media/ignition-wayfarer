class_name WfStormPracticeCheck
extends WfJourneyCheck
## The storm practice (#457, -- --check-storm-practice --with-storm-practice [--touch] [--only=<start>]) from every start: out of the visitor's own
## walk into the practice, by the visitor's own keys or fingers to the refuge in real distances, the door, the storm, the doses and back.
## The doses are added up a second time here from the noted stays. Prints one WF_GODOT_STORM_PRACTICE line and quits.

const WINDOW := Vector2i(1280, 720)
const LATE_START := "storm-ring-b"
const FROM_THE_TRUNK := "storm-ring-a"
const CUT_SHORT := "storm-spine"
const WAY_AT_MOST_S := 700.0
const DOOR_AND_STORM_S := 30.0
const STUCK_AFTER_S := 40.0
const STICK_AT := Vector2(0.15, 0.7)
const STICK_PUSH_PX := 80.0
const SAME_DOSE_SHARE := 1e-6
const PRESSES := ["Use · climb ladder", "Use · stop the drum", "Use · open gate", "Use · into the refuge", "Use · climb out", "Use · shut the hatch"]
const PICTURES := "--pictures="

var touch: Node
var scene: Node
var by_touch := false
var _held := ""
var _met := {}
var _walked_m := 0.0
var _pictures := ""

func _run() -> void:
	get_tree().root.size = WINDOW if _pictures_in() == "" else get_tree().root.size
	WfInput.touch_intro_done = true
	by_touch = WfInput.compact()
	touch = WfInput.touch
	_pictures = _pictures_in()
	RenderingServer.render_loop_enabled = false
	scene = await _scene("excursion")
	if scene == null:
		return _end()
	await _ticks(60)
	for start in WfStormPractice.STARTS.filter(_is_asked_for):
		print("storm practice: from ", start["id"])
		if not await _whole_practice(start):
			break
	notes["finished"] = true
	_end()

func _pictures_in() -> String:
	return "".join(Array(OS.get_cmdline_user_args()).filter(func(argument): return argument.begins_with(PICTURES))).trim_prefix(PICTURES)

func _is_asked_for(start: Dictionary) -> bool:
	var only := Array(OS.get_cmdline_user_args()).filter(func(argument): return argument.begins_with("--only="))
	return only.is_empty() or "--only=" + start["id"] in only

func _whole_practice(start: Dictionary) -> bool:
	var id: String = start["id"]
	if id == FROM_THE_TRUNK and not by_touch:
		await _float_in_the_trunk()
	WfSession.keeping.emit()
	var own_walk: Dictionary = WfSession.walk.duplicate(true)
	_trigger_panel()
	await _ticks(5)
	await _picture(id + "-0-missions")
	await _tap("A radiation storm")
	_expect(touch.mode == WfStormPages.STARTS, "%s: the starts open (%s)" % [id, touch.mode])
	await _picture(id + "-1-starts")
	var before := scene
	await _tap(start["title"])
	scene = await _scene("excursion" if start["perspective"] == "interior" else "exterior", before)
	if scene == null:
		return false
	if not await _until(func(): return touch.mode == WfStormPages.WARNING, 30.0) >= 0.0:
		fail("%s: no warning comes (%s)" % [id, touch.mode])
		return false
	var place := WfStormWatch.place_now()
	var away_m := WfDeckWay.length_m(WfStormPages.way_to_the_refuge())
	_expect(place == start["place"], "%s: the warning finds the visitor in %s, not %s" % [id, start["place"], place])
	_expect(WfStormPractice.minutes_left() == 14 and touch.panel_body.text.contains("14 min"), "%s: the warning names the time (%s)" % [id, touch.panel_body.text])
	await _picture(id + "-2-warning")
	await _tap("Finish the work first" if id == LATE_START else "Go now")
	await _ticks(5)
	_expect(touch.mode == "" and WfStormPractice.beat() == WfStormPractice.ON_THE_WAY, "%s: the way begins (%s, %s)" % [id, touch.mode, WfStormPractice.beat()])
	_expect(WfStormPractice.is_late() == (id == LATE_START), "%s: on time or late as chosen" % id)
	await _ticks(60)
	if id == CUT_SHORT and not await _starts_again_and_reloads():
		return false
	await _picture(id + "-3-way")
	var left_h := WfStormPractice.storm().hours_after_light
	_walked_m = 0.0
	_met = {}
	if not await _go_to_the_refuge(id):
		return false
	var took_s := (WfStormPractice.storm().hours_after_light - left_h) * 3600.0
	var inside = scene
	notes[id] = {"away_m": roundi(away_m), "moved_m": roundi(_walked_m), "took_s": roundi(took_s), "met": _met.keys()}
	_expect(_walked_m > 0.6 * away_m, "%s: the way is covered in real distances (%.0f of %.0f m)" % [id, _walked_m, away_m])
	_expect(WfStormWatch.place_now() == "refuge", "%s: the refuge counts as the refuge (%s)" % [id, WfStormWatch.place_now()])
	await _picture(id + "-4-refuge")
	await _press_use(inside)
	await _ticks(5)
	_expect(touch.mode == WfStormPages.KEEP, "%s: before the door shuts the loads are asked for (%s)" % [id, touch.mode])
	await _tap("Air and cooling")
	await _tap("Shut the door")
	_expect(touch.mode == WfStormPages.KEEP and WfStormPractice.beat() == WfStormPractice.ON_THE_WAY, "%s: the door does not shut without air" % id)
	await _picture(id + "-5-keep")
	await _tap("Air and cooling")
	await _tap("Garden lamps")
	await _tap("Kitchen, workshop")
	await _tap("Shut the door")
	_expect(WfStormPractice.beat() == WfStormPractice.SHELTERED, "%s: the door shuts (%s)" % [id, WfStormPractice.beat()])
	await _ticks(140)
	await _picture(id + "-5-the-door")
	await _until(func(): return WfStormPractice.sheltered_h() > 30.0, DOOR_AND_STORM_S)
	await _picture(id + "-6-storm")
	await _until(func(): return touch.mode == "assignment", DOOR_AND_STORM_S)
	_expect(WfAssignments.finished() and absf(WfStormPractice.sheltered_h() - WfStormPractice.lasts_h()) < 1e-6, "%s: the storm passes (%.1f h)" % [id, WfStormPractice.sheltered_h()])
	_the_dose_adds_up(id)
	await _picture(id + "-7-doses")
	before = scene
	await _tap(WfAssignmentsCheck.BACK)
	scene = await _scene("excursion", before)
	if scene == null:
		return false
	await _ticks(60)
	_expect(WfAssignments.under_way() == "" and not WfSession.assignments.has(WfStormPractice.KEPT_AS), "%s: the practice is over" % id)
	WfSession.keeping.emit()
	_expect(WfSession.walk.get("on") == own_walk.get("on"), "%s: back at the own place (%s, %s)" % [id, WfSession.walk, own_walk])
	return fails.size() < 5

## On the way the visitor asks for the start again, and then the page reloads in the middle.
func _starts_again_and_reloads() -> bool:
	await _until(func(): return WfStormPractice.storm().hours_after_light > 5.0 / 3600.0, 10.0)
	_trigger_panel()
	await _ticks(5)
	var before := scene
	await _tap("Start again")
	scene = await _scene("excursion", before)
	if scene == null:
		return false
	_expect(WfStormPractice.beat() == WfStormPractice.WARNING and WfStormPractice.storm().hours_after_light == 0.0, "the practice starts again from its beginning")
	await _until(func(): return touch.mode == WfStormPages.WARNING, 30.0)
	await _tap("Go now")
	await _ticks(120)
	var so_far_h := WfStormPractice.storm().hours_after_light
	before = scene
	WfSession.publish()
	WfSession.assignments = JSON.parse_string(JSON.stringify(WfSession.assignments, "", true, true))
	WfSession.perspective = ""
	WfSession._locator = Callable()
	WfSession._index.clear()
	WfSession._scan = {}
	get_tree().change_scene_to_file(WfSession.SCENES["interior"])
	scene = await _scene("excursion", before)
	if scene == null:
		return false
	await _ticks(20)
	_expect(WfStormPractice.fits(WfStormPractice.state()) and WfStormPractice.beat() == WfStormPractice.ON_THE_WAY and WfStormPractice.storm().hours_after_light >= so_far_h,
		"a reload goes on where the visitor was (%s, %.5f h of %.5f h)" % [WfStormPractice.beat(), WfStormPractice.storm().hours_after_light, so_far_h])
	return true

## A visitor who is elsewhere starts in the middle of the ring; whoever is in the ring already starts where they stand.
func _float_in_the_trunk() -> void:
	scene._trunk_at("BOARD", scene.lines["BOARD"].length() * 0.5)
	for i in 3:
		PhysicsServer3D.body_set_state(scene.actor.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM, Transform3D(scene.actor.global_basis, scene.line.at(scene.ls)[0]))
		await _ticks(1)
	await _ticks(20)

func _the_dose_adds_up(id: String) -> void:
	var again := WfRadiationStorm.load_package(WfStormPractice.package()["storm"], WfStormPractice.package()["place_in_space"])
	for stay in WfStormPractice.state()["stays"]:
		again.stay(stay[0], stay[1])
	var own := WfStormPractice.own_dose_msv()
	for end in 2:
		_expect(absf(again.got_msv["marrow"][end] - own[end]) <= SAME_DOSE_SHARE * own[end], "%s: the dose is the model's own (%s, %s)" % [id, own, again.got_msv["marrow"]])
	var others := {}
	for place in ["refuge", "ring", "outside"]:
		others[place] = WfStormPractice.dose_at_msv(place).map(func(msv): return snappedf(msv, 0.1))
	notes[id].merge({"own_msv": own.map(func(msv): return snappedf(msv, 0.1)), "others_msv": others, "words": WfAssignments.words()})
	if id == LATE_START:
		_expect(own[1] > others["refuge"][1] and own[1] < others["outside"][1], "%s: late costs dose, not life" % id)
	else:
		_expect(absf(own[1] - others["refuge"][1]) < 0.5, "%s: in time, the dose is the refuge's (%s)" % [id, own])

# ---- the way -----------------------------------------------------------------------------------------------------------------------------------

func _go_to_the_refuge(id: String) -> bool:
	if scene is WfEvaOps and not await _come_in_from_outside(id):
		return false
	var best_at := Engine.get_physics_frames()
	var was: Vector3 = scene.actor.global_position
	var stood_at := was
	for i in int(WAY_AT_MOST_S * 60.0):
		var label: String = scene.use_label()
		if label == "Use · shut the door":
			_hold("")
			await _ticks(30)
			return true
		if label in PRESSES or label.begins_with("Use · open") and label.ends_with("door"):
			_hold("")
			await _ticks(10)
			if scene.use_label() == label:
				await _press_use(scene)
				await _ticks(20)
			was = scene.actor.global_position
		if scene.move == "WALK":
			_look_along_the_deck()
		_hold(_way_out())
		await _ticks(1)
		var now: Vector3 = scene.actor.global_position
		_walked_m += minf(now.distance_to(was), 0.2)
		was = now
		_note_who_is_there()
		if now.distance_to(stood_at) > 0.5:
			stood_at = now
			best_at = Engine.get_physics_frames()
		elif Engine.get_physics_frames() - best_at > STUCK_AFTER_S * 60.0:
			break
	_hold("")
	fail("%s: stuck at %s, line %s s %.2f, '%s', '%s'" % [id, scene.where(), scene.line.id if scene.line != null else "", scene.ls, scene.use_label(), scene.map_goal.waypoint().get("label")])
	return false

## Out of the helm room and from the suits the hands go back the way they came.
func _way_out() -> String:
	return "player.move_back" if scene.move == "LINE" and scene.line.id in [WfHelmVisit.LINE_ID, WfAirlockVisit.LINE_ID] else "player.move_forward"

func _look_along_the_deck() -> void:
	var waypoint: Dictionary = scene.map_goal.waypoint()
	if waypoint.is_empty():
		return
	var along: Vector3 = waypoint["p"] - scene.actor.global_position
	along -= scene.actor.up_now * along.dot(scene.actor.up_now)
	if along.length() < 0.1:
		return
	var seen: Vector3 = scene.ref_basis().inverse() * along.normalized()
	scene.yaw = atan2(-seen.x, -seen.z)
	scene.pitch = 0.0

func _note_who_is_there() -> void:
	var crew: WfStormCrew = WfStormInside.present.crew
	if crew._has_spoken:
		_met["ring crew"] = true
	if crew._floating.any(func(figure): return figure.visible):
		_met["%d in the refuge" % crew._floating.size()] = true

func _come_in_from_outside(id: String) -> bool:
	var ops: WfEvaOps = scene
	_expect(not ops.touch_state().is_empty() and ops.tour.touring, "%s: the spacewalk opens under way" % id)
	WfInput.trigger("evaops.exit")
	await _ticks(10)
	_expect(WfSession.perspective == "exterior" and not ops.way_in.on, "%s: nobody is taken inside from afar" % id)
	var was: Vector3 = ops.suit.global_position
	if not ops.tour.travelling:
		await _press_outside("evaops.go")
	for i in int(WAY_AT_MOST_S * 60.0):
		await _ticks(1)
		_walked_m += ops.suit.global_position.distance_to(was)
		was = ops.suit.global_position
		if ops.flight_goal.can_go_in():
			break
	if not ops.flight_goal.can_go_in():
		fail("%s: the flight does not end at the hatch (%.1f m flown)" % [id, _walked_m])
		return false
	await _picture(id + "-3-hatch")
	await _press_outside("evaops.exit")
	scene = await _scene("excursion", ops)
	if scene == null:
		return false
	_expect(WfStormPractice.beat() == WfStormPractice.ON_THE_WAY, "%s: inside, the practice goes on (%s)" % [id, WfStormPractice.beat()])
	await _ticks(60)
	return true

# ---- the visitor's hands -----------------------------------------------------------------------------------------------------------------------

func _trigger_panel() -> void:
	if touch.mode == "":
		WfInput.trigger(WfAssignments.PANEL)

func _tap(text: String) -> void:
	var shown: Array = touch.panel_buttons.get_children().filter(func(b): return not b.is_queued_for_deletion() and b.text.trim_prefix("✓ ") == text)
	if shown.is_empty():
		fail("the panel %s has no button %s (%s)" % [touch.mode, text, touch.panel_buttons.get_children().map(func(b): return b.text)])
		return
	if by_touch:
		await _ticks(5)
		await _touch_at((shown[0] as Control).get_global_rect().get_center())
	else:
		shown[0].pressed.emit()
	await _ticks(5)

func _press_use(walk) -> void:
	if by_touch:
		await _press_button("exc.use", walk.use_label())
	else:
		_key("exc.use", true)
		await _ticks(2)
		_key("exc.use", false)
	await _ticks(3)

func _press_outside(id: String) -> void:
	if by_touch:
		await _press_button(id, id)
	else:
		_key(id, true)
		await _ticks(2)
		_key(id, false)
	await _ticks(5)

func _press_button(id: String, what: String) -> void:
	await _ticks(10)
	var shown: Array = touch.buttons.filter(func(b): return b.id == id)
	if shown.is_empty():
		fail("no button for '%s' (%s)" % [what, touch.buttons.map(func(b): return b.id)])
		return
	await _touch_at((shown[0].node as Control).get_global_rect().get_center())

func _touch_at(at: Vector2) -> void:
	_finger(1, at, true)
	await _ticks(3)
	_finger(1, at, false)
	await _ticks(2)

func _hold(action: String) -> void:
	if action == _held:
		return
	var let_go := _held
	_held = action
	if by_touch:
		_push_the_stick(let_go, action)
		return
	for turn in [[let_go, false], [action, true]]:
		if turn[0] != "":
			_key(turn[0], turn[1])

func _push_the_stick(from: String, to: String) -> void:
	var toward := {"player.move_forward": Vector2.UP * STICK_PUSH_PX, "player.move_back": Vector2.DOWN * STICK_PUSH_PX, "": Vector2.ZERO}
	var at := Vector2(touch._size()) * STICK_AT
	if from != "":
		_finger(0, at + toward[from], false)
	if to != "":
		_finger(0, at, true)
		var drag := InputEventScreenDrag.new()
		drag.index = 0
		drag.position = get_tree().root.get_final_transform() * (at + toward[to])
		Input.parse_input_event(drag)

func _finger(index: int, at: Vector2, down: bool) -> void:
	var finger := InputEventScreenTouch.new()
	finger.index = index
	finger.position = get_tree().root.get_final_transform() * at
	finger.pressed = down
	Input.parse_input_event(finger)

func _key(action: String, down: bool) -> void:
	var is_key := func(d): return str(d.get("t", "")) == "key"
	if not WfInput.events_of(action).any(is_key):
		WfInput.assign(action, {"t": "key", "k": int(WfInput.action(action)["keys"][0])})
	var event: InputEventKey = WfInput.to_event(WfInput.events_of(action).filter(is_key)[0])
	event.pressed = down
	Input.parse_input_event(event)

func _picture(name_: String) -> void:
	if _pictures == "":
		return
	RenderingServer.render_loop_enabled = true
	await _ticks(20)
	for i in 3:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [_pictures, name_])
	RenderingServer.render_loop_enabled = false

func _end() -> void:
	var passed := fails.is_empty() and notes.has("finished")
	print("WF_GODOT_STORM_PRACTICE " + JSON.stringify({"result": "PASS" if passed else "FAIL", "by": "touch" if by_touch else "keys", "fails": fails, "notes": notes,
		"wall_s": snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1)}))
	get_tree().quit(0 if passed else 1)
