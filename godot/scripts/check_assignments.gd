class_name WfAssignmentsCheck
extends WfJourneyCheck
## #252 headless check (-- --check-assignments --tour): a visitor on their own voyage does all five short assignments by the panel's and the
## scenes' own buttons, then all five again in another order, with a new start, a reload and an early end between them. Each time the practice
## ship begins alike, and afterwards the own visit, its flight and its clock are what they were. Prints one WF_GODOT_ASSIGNMENTS line and quits.

const ORDER := ["ball", "cooling", "drone", "air", "fixture"]
const ANOTHER_ORDER := ["fixture", "air", "ball", "drone", "cooling"]
const BACK := "End, back to your visit"
const TAKES_AT_MOST_S := 420.0
const WARMS_UP_WITHIN_S := 30.0
const OWN_PARTS := ["worker", "inspection", "airlock", "practice", "first_shift", "on_shift", "flight_kind"]

var scene: Node
var own := {}
var seen := {}
var touch: Node

func _run() -> void:
	RenderingServer.render_loop_enabled = false
	get_tree().root.size = Vector2i(1280, 720)
	touch = WfInput.touch
	WfSession.fly("voyage")
	voyage = WfSession.flight
	scene = await _scene("excursion")
	if scene == null:
		return _end()
	await _ticks(30)
	await _on_a_voyage_of_their_own()
	for id in ORDER:
		await _whole(id)
	await _end_it()
	await _cut_short_and_reloaded()
	for id in ANOTHER_ORDER:
		await _whole(id)
	await _end_it()
	_expect(WfSession.assignments == {"done": {"ball": 2, "cooling": 2, "drone": 2, "air": 2, "fixture": 2}}, "only the ticks remain (%s)" % str(WfSession.assignments).left(200))
	notes["seen"] = seen
	notes["ends"] = true
	_end()

func _on_a_voyage_of_their_own() -> void:
	for checkpoint in scene.tour.checkpoints:
		if checkpoint["id"] == SEEN:
			checkpoint["done_s"] = WfSession.clock_s
	scene.mentor.kept["done"]["weight"] = true
	voyage.command_helm("go", "MARS")
	_fly_until("CLEAR")
	scene = await _by_way_of_the_helm(scene, {"on": "RAIL", "s": scene.lines["BOARD"].length() * 0.5})

func _whole(id: String) -> void:
	if fails.size() > 5:
		return
	await _begin(id)
	var began_s := WfSession.clock_s
	await call("_do_" + id)
	await _until(WfAssignments.finished, WARMS_UP_WITHIN_S)
	_expect(WfAssignments.finished(), "%s comes to its end" % id)
	_expect(WfSession.clock_s - began_s < TAKES_AT_MOST_S, "%s is short (%.0f s)" % [id, WfSession.clock_s - began_s])
	seen.get_or_add(id, []).append([WfAssignments.words(), roundi(WfSession.clock_s - began_s)])
	if touch.mode != "assignment":
		WfInput.trigger(WfAssignments.PANEL)
		await _ticks(3)
	_expect(touch.mode == "assignment" and touch.panel_body.text == WfAssignments.words(), "the panel tells what %s brought about (%s)" % [id, touch.mode])
	await _pick("Why?")
	_expect(touch.panel_body.text.contains(WfAssignments.of(id)["why"]), "the reason is there for whoever asks")

func _begin(id: String) -> void:
	if touch.mode == "":
		WfInput.trigger(WfAssignments.PANEL)
		await _ticks(3)
	if touch.mode in ["assignment", "reason"]:
		await _pick("Another one")
	var group: String = WfAssignments.of(id).get("group", "")
	if group != "" and touch.mode == "assignments":
		await _pick("Distance and speed")
	elif group == "" and touch.mode != "assignments":
		await _pick("More assignments")
	var before := scene
	WfSession.keeping.emit()
	var own_now := WfSession.visit()
	var is_new: bool = not WfSession.assignments.has("free")
	await _pick(WfAssignments.of(id)["title"])
	scene = await _any_scene(WfAssignments.of(id)["perspective"], before)
	await _ticks(20)
	if is_new:
		own = WfSession.assignments["free"].duplicate(true)
		_expect(_differences(own_now, own).is_empty(), "the own visit is set aside as it was (%s)" % [_differences(own_now, own)])
	_expect(WfAssignments.running(id) and WfSession.assignments["free"] == own, "%s begins and the own visit waits" % id)
	_expect(WfSession.clock_s < 5.0 and WfSession.worker.is_empty() and WfSession.flight.phase == "MOORED" and not WfSession.on_shift, "%s begins on a fresh practice ship" % id)
	var offered := _offered(scene)
	_expect(offered.has(WfAssignments.PANEL) and not WfAssignments.LEADS_AWAY.any(func(away): return away in offered), "%s offers its panel and no way off (%s)" % [id, offered])

func _pick(text: String) -> void:
	var fresh: Array = touch.panel_buttons.get_children().filter(func(b): return not b.is_queued_for_deletion())
	var found := fresh.filter(func(b): return b.text.trim_prefix("✓ ") == text)
	if found.is_empty():
		fail("the panel has no button %s (%s)" % [text, fresh.map(func(b): return b.text)])
		return
	found[0].pressed.emit()
	await _ticks(3)

func _offered(place: Node) -> Array:
	var state := WfAssignments.on_screen(place.touch_state())
	return ["utility", "menu"].reduce(func(ids, row): return ids + state.get(row, []).map(func(b): return b[0]), [])

func _any_scene(perspective: String, before):
	return await _helm(before) if perspective == "helm" else await _scene("excursion" if perspective == "interior" else "exterior", before)

func _end_it() -> void:
	if touch.mode == "":
		WfInput.trigger(WfAssignments.PANEL)
		await _ticks(3)
	var before := scene
	await _pick(BACK)
	scene = await _any_scene(own["perspective"], before)
	var after := WfSession.visit()
	_expect(_differences(own, after).is_empty(), "the own visit comes back as it was (%s)" % [_differences(own, after)])
	_expect(WfAssignments.under_way() == "" and scene.tour != null and scene.tour.kept()["done"].has(SEEN), "the own habitat tour goes on")
	_expect(WfSession.flight.phase == "CLEAR" and scene.move == "LINE", "aboard the own ship under way, at the own place (%s, %s)" % [WfSession.flight.phase, scene.move])
	_expect(scene.mentor.kept["done"].keys() == ["weight"], "the engineer remembers what was shown on the own ship and nothing else (%s)" % scene.mentor.kept["done"])
	await _ticks(30)
	var later := WfSession.visit()
	WfSession.take_up_visit(own)
	_expect(WfSession.visit() == own, "taken up again, the visit is the same to the last bit")
	WfSession.take_up_visit(later)
	voyage = WfSession.flight

func _differences(was: Dictionary, now: Dictionary) -> Array:
	var differing := OWN_PARTS.filter(func(part): return was[part] != now[part])
	if was["habitat"]["tour"] != now["habitat"]["tour"]:
		differing.append("tour")
	for taught in ["done", "met", "life"]:
		if was["habitat"]["engineer"].get(taught) != now["habitat"]["engineer"].get(taught):
			differing.append("engineer: " + taught)
	if absf(now["clock_s"] - was["clock_s"]) > 5.0:
		differing.append("clock_s")
	if absf(now["flight_days"] - was["flight_days"]) * 86400.0 > 5.0:
		differing.append("flight")
	return differing

## The ball dropped, the start asked for again, the page reloaded in the middle, and the end chosen before the result.
func _cut_short_and_reloaded() -> void:
	await _begin("ball")
	await _drop_the_ball()
	var before := scene
	WfInput.trigger("exc.reset")
	scene = await _scene("excursion", before)
	await _ticks(20)
	_expect(WfAssignments.running("ball") and not WfAssignments.finished() and scene.mentor.lesson().fall == null, "the reset key starts the assignment again (%s, %s)" % [WfAssignments.finished(), scene.mentor.record()])
	before = scene
	WfSession.publish()
	WfSession.assignments = JSON.parse_string(JSON.stringify(WfSession.assignments, "", true, true))
	WfSession.perspective = ""
	WfSession._locator = Callable()
	WfSession._index.clear()
	WfSession._scan = {}
	get_tree().change_scene_to_file(WfSession.SCENES["interior"])
	scene = await _scene("excursion", before)
	await _ticks(20)
	_expect(WfAssignments.running("ball") and scene.mentor.topic == "weight", "a reload goes on with the assignment")
	WfInput.trigger("exc.eva")
	await _ticks(5)
	_expect(touch.mode == "assignment" and WfSession.perspective == "interior", "the way outside asks first")
	await _end_it()
	_expect(WfAssignments.times_done("ball") == 1, "an assignment ended early does not count")

# The five by the visitor's own buttons ---------------------------------------------------------------------------------------------------------

func _drop_the_ball() -> void:
	var mentor = scene.mentor
	_expect(mentor.topic == "weight", "the engineer begins with the ball at once")
	await _until(func(): return mentor.use_label() != "", 5.0)
	WfInput.trigger("exc.use")
	await _until(func(): return mentor.lessons["weight"].beat == "landed", 5.0)

func _do_ball() -> void:
	await _drop_the_ball()
	await _ticks(3)
	await press_walk(scene, "Use · Done")

func _do_air() -> void:
	var hands := WfMentorCheck.new().beside(scene)
	var lesson: WfLifeLesson = scene.mentor.lessons["life"]
	_expect(scene.mentor.topic == "life", "the engineer begins at the levers at once")
	await _ticks(60)
	await hands._to_lever("air")
	WfInput.trigger("exc.use")
	await _until(func(): return lesson.beat == "air_limit", 30.0)
	WfInput.trigger("exc.use")
	await _until(func(): return lesson.beat == "air_clear", 40.0)
	WfInput.trigger("exc.use")
	await _ticks(120)
	await hands._to_lever("cooling")
	for beat in ["heat_limit", "heat_cool"]:
		WfInput.trigger("exc.use")
		await _until(func(): return lesson.beat == beat, 60.0)
	for page in 3:
		WfInput.trigger("exc.use")
		await _ticks(10)
	fails.append_array(hands.fails + hands.walker.fails)

func _do_fixture() -> void:
	await press_eva(scene, "evaops.go")
	await _until(func(): return scene.hold_id == scene.pkg["first_flight"]["surface_goal"], 60.0)
	await _ticks(10)
	await press_eva(scene, "evaops.drone")
	await press_eva(scene, "evaops.dock")
	await _ticks(90)
	await press_eva(scene, "evaops.go")
	await _until(func(): return scene.dops.mode == WfDroneOps.Mode.HOLD, 240.0)
	await press_eva(scene, "evaops.interact")
	await press_eva(scene, "evaops.astronaut")
	await press_eva(scene, "evaops.dock")
	await _until(func(): return scene.docked, 240.0)

func _do_drone() -> void:
	_expect(not scene.docked and not scene.drone_parked and scene.suit.held, "the drone is loose and the visitor holds the rail")
	var apart_m: float = scene.drone.global_position.distance_to(scene.suit.global_position)
	await _ticks(300)
	_expect(scene.drone.global_position.distance_to(scene.suit.global_position) > apart_m + 0.2, "it drifts away")
	await press_eva(scene, "evaops.dock")
	await _until(func(): return scene.docked, 240.0)

func _do_cooling() -> void:
	var practice: WfCoolingExercise = scene.practice
	_expect(practice != null and practice.beat == "cruise", "the engine burns at once")
	await _until(func(): return practice.kept["arrivals"].has("planned"), 30.0)
	await press_helm(scene, "helm.use")
	await _until(func(): return practice.beat == "choice" and practice.kept["arrivals"].has("slowed"), 60.0)
	await press_helm(scene, "helm.use")
	await _until(func(): return practice.beat == "look", 60.0)
	while practice.blade != int(practice.kept["failed"]):
		await press_helm(scene, "helm.ops")
		await _until(func(): return practice.beat == "look", 30.0)
	await press_helm(scene, "helm.use")
	await press_helm(scene, "helm.use")
	await _until(func(): return practice.beat == "relight", 30.0)
	await press_helm(scene, "helm.use")

func press_helm(helm, id: String) -> void:
	_expect(id in helm.touch_state()["actions"].map(func(b): return b[0]), "the helm offers %s (%s)" % [id, helm.practice.beat])
	WfInput.trigger(id)
	await _ticks(3)

func _end() -> void:
	if not notes.has("ends") and fails.is_empty():
		fail("the assignments were not followed to their end")
	print("WF_GODOT_ASSIGNMENTS " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"wall_s": snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1)}))
	get_tree().quit(0 if fails.is_empty() else 1)
