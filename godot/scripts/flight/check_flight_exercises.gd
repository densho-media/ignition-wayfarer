class_name WfFlightExercisesCheck
extends WfAssignmentsCheck
## #253 headless check (-- --check-flight-exercises --tour): a visitor on their own voyage does the five exercises on distance and speed by the
## panel's and the helm's own buttons. In each they change the condition, see another result and keep the first one beside it. A reload in
## the middle, a new start and an early end lie between two rounds; afterwards the own visit and its flight are what they were. Prints one
## WF_GODOT_FLIGHT_EXERCISES line and quits.

const EXERCISES := ["burn", "delay", "sunlight", "return", "dust"]
const IN_ANOTHER_ORDER := ["dust", "sunlight", "burn", "return", "delay"]
const RUN_OVER_WITHIN_S := 40.0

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
	for id in EXERCISES:
		await _whole(id)
	await _end_it()
	await _reloaded_and_cut_short()
	for id in IN_ANOTHER_ORDER:
		await _whole(id)
	await _end_it()
	_expect(WfSession.assignments == {"done": {"burn": 3, "delay": 2, "sunlight": 2, "return": 2, "dust": 2}}, "only the ticks remain (%s)" % str(WfSession.assignments).left(200))
	notes["seen"] = seen
	notes["ends"] = true
	_end()

func _exercise() -> WfFlightExercise:
	return scene.practice as WfFlightExercise

## Sets the condition by the visitor's own button, lets the time-lapse run or skips it, and returns what came of it.
func _try(which: int, to_its_end := false) -> Dictionary:
	var exercise := _exercise()
	if exercise.beat == "result":
		await press_helm(scene, "helm.use")
	while exercise.option != which and fails.size() < 5:
		await press_helm(scene, "helm.ops")
	var before := exercise._tries().size()
	_expect(exercise.beat == "ask" and exercise.card_now()["certainty"] != "", "the condition is set before anything happens")
	await press_helm(scene, "helm.use")
	_expect(exercise.beat == "run" and exercise.card_now()["words"] != "", "something can be seen to happen")
	if to_its_end:
		await _until(func(): return exercise.beat == "result", RUN_OVER_WITHIN_S)
	else:
		await _ticks(30)
		await press_helm(scene, "helm.use")
	_expect(exercise.beat == "result" and exercise._this_try()["option"] == which, "the try comes to its result")
	_expect(exercise._tries().size() == before + 1, "it stands beside the earlier ones")
	_expect(exercise.card_now()["certainty"] != "" and WfAssignments.words() == exercise.card_now()["words"], "with how sure it is, on the card and in the panel")
	return exercise._this_try()

func _do_burn() -> void:
	var exercise := _exercise() as WfBurnExercise
	var ship: Dictionary = exercise.voyage.sc["ship"]
	_expect(exercise.engine_share() == 0.0, "the engine waits for the visitor")
	var short := await _try(0, true)
	var long := await _try(2)
	for did in [short, long]:
		var burned := float(ship["mdot_kg_s"]) * int(exercise.numbers["hours"][did["option"]]) * 3600.0
		_expect(absf(float(did["burned_kg"]) / burned - 1.0) < 1e-6, "the propellant is what the engine uses in that time (%.0f of %.0f kg)" % [did["burned_kg"], burned])
		_expect(absf(float(did["gained_m_s"]) / (-float(ship["ve_m_s"]) * log(1.0 - burned / float(ship["m0_kg"]))) - 1.0) < 1e-3, "the speed follows the rocket equation (%.0f m/s)" % did["gained_m_s"])
	_expect(exercise.engine_share() == 0.0 and exercise.voyage.phase == "HAND", "the engine is off afterwards and the ship coasts")

func _do_delay() -> void:
	var exercise := _exercise() as WfDelayExercise
	var near := await _try(0)
	var far := await _try(4, true)
	_expect(exercise._too_late(near["answer_s"]).is_empty() and exercise._too_late(far["answer_s"]).size() == exercise._faults().size(), "near the Moon the Earth can help, far out it cannot")
	_expect(absf(float(near["answer_s"]) - 2.6) < 0.4, "the Moon answers after about 2.6 s (%.2f)" % near["answer_s"])

func _do_sunlight() -> void:
	var exercise := _exercise() as WfSunlightExercise
	var near := await _try(1)
	var far := await _try(4, true)
	_expect(absf(float(far["share"]) * 9e6 - 1.0) < 1e-3, "3,000 times as far, a nine millionth of the light (%s)" % far["share"])
	_expect(exercise._panel_side_m(far["share"]) > 100.0 * exercise._panel_side_m(near["share"]), "the panels grow with the distance")

func _do_return() -> void:
	var exercise := _exercise() as WfReturnExercise
	await _try(1, true)
	_expect(exercise._result_words().contains("nothing is left"), "the mission's speed closes with nothing left, and the card says so")
	await _try(3)
	_expect(exercise._result_words().contains("no way home") and exercise.card_now()["certainty"].contains("no engine"), "too fast means no way home")

func _do_dust() -> void:
	var exercise := _exercise() as WfDustExercise
	await _try(0)
	_expect(exercise._result_words().contains("rule"), "at a tested speed the rule may be named")
	for untested in [2, 3]:
		await _try(untested, untested == 3)
		_expect(exercise._result_words().contains("Nobody knows") and not exercise._result_words().contains("stops"), "beyond the tests nothing is claimed about the wall")

func _reloaded_and_cut_short() -> void:
	await _begin("burn")
	await _try(0)
	await press_helm(scene, "helm.use")
	await press_helm(scene, "helm.use")
	await _ticks(20)
	_expect(_exercise().beat == "run", "a second burn runs")
	var before := scene
	var tries := _exercise()._tries().duplicate(true)
	WfSession.keeping.emit()
	WfSession.publish()
	WfSession.assignments = JSON.parse_string(JSON.stringify(WfSession.assignments, "", true, true))
	WfSession.practice = JSON.parse_string(JSON.stringify(WfSession.practice, "", true, true))
	WfSession.perspective = ""
	get_tree().change_scene_to_file(WfSession.SCENES["helm"])
	scene = await _helm(before)
	await _ticks(20)
	_expect(WfAssignments.running("burn") and _exercise().beat == "ask", "after a reload the burn cut short can be lit again (%s)" % _exercise().beat)
	_expect(_exercise()._tries().size() == tries.size() and is_equal_approx(_exercise()._this_try()["gained_m_s"], tries[0]["gained_m_s"]), "and the first try is still there")
	WfInput.trigger("helm.inside")
	await _ticks(5)
	_expect(touch.mode == "assignment" and WfSession.perspective == "helm", "the way inside asks first")
	await _pick("Start again")
	scene = await _helm(scene)
	await _ticks(20)
	_expect(_exercise()._tries().is_empty() and not WfAssignments.finished(), "a new start forgets the tries")
	await _end_it()
	_expect(WfAssignments.times_done("burn") == 2, "only a burn with a result counts")

func _end() -> void:
	if not notes.has("ends") and fails.is_empty():
		fail("the exercises were not followed to their end")
	print("WF_GODOT_FLIGHT_EXERCISES " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes,
		"wall_s": snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1)}))
	get_tree().quit(0 if fails.is_empty() else 1)
