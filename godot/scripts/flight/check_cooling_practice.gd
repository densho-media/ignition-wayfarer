class_name WfCoolingPracticeCheck
extends Node
## #249 headless check of the cooling practice at the helm (res://scenes/helm.tscn -- --check-cooling-practice), flown with the visitor's own
## buttons: the nominal flight, the heat after a blade stops, the engine easing itself, the slower arrival, a wrong and the right blade, the
## repair, the arrival it names against the arrival it flies, leaving the helm in the middle, starting again, and the ship's own flight bit
## for bit as it was. Lives on the tree root; prints one WF_GODOT_COOLING_PRACTICE line and quits.

const SHORT_S := 5.0
const FLOWN_WITHIN_S := 30.0
const SAME_ARRIVAL_WITHIN_S := 60.0

var fails := []
var notes := {}
var own: WfVoyage
var own_hash := ""
var own_met := 0.0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_run()

func expect(held: bool, what: String) -> void:
	if not held:
		fails.append(what)

func _run() -> void:
	get_tree().root.size = Vector2i(1280, 720)
	WfInput.touch_intro_done = true
	WfSession.fly("voyage")
	WfSession.practice = {}
	get_tree().reload_current_scene()
	var helm = await _scene("helm")
	own = WfSession.flight
	expect(helm.voyage_helm.practice.is_visible_in_tree() and helm.voyage_helm.practice in helm.touch_state()["panels"], "moored, a button offers the practice")
	helm.voyage_helm.practice.pressed.emit()
	await _ticks(3)
	expect(helm.practice != null, "the button begins the practice")
	own_hash = own.state_hash()
	own_met = own.met
	await _nominal(helm)
	await _automatic_protection(helm)
	await _slower(helm)
	helm = await _interrupted(helm)
	await _find_the_blade(helm)
	await _repaired(helm)
	await _start_again_and_end(helm)
	print("WF_GODOT_COOLING_PRACTICE ", JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}))
	get_tree().quit(0 if fails.is_empty() else 1)

func _nominal(helm) -> void:
	var flight: WfCoolingVoyage = helm.practice.voyage
	expect(helm.model == flight and helm.solar.model == flight and flight != own, "the helm shows the practice flight")
	expect(helm.practice.beat == "cruise" and flight.phase == "BURN" and flight.engine_share() == 1.0, "it begins under full engine (%s)" % flight.phase)
	var ears := WfHelmSounds.new(helm)
	ears.listen(0.1)
	expect(ears.voices.any(func(sound): return sound["id"] == "engine") and ears.events.is_empty(), "the practice engine is heard")
	expect(ears.guidance != "" and ears.guidance == helm.practice.card.words, "the engineer's words can be read aloud")
	expect(flight.drive_heat_w() < flight.limit_w() and flight.loop_k_now() < float(flight.heat["sheet_K"]), "three blades carry the full engine's heat")
	await _until(func(): return helm.practice.kept["arrivals"].has("planned"), FLOWN_WITHIN_S)
	expect(helm.practice.kept["arrivals"].has("planned"), "the planned arrival is flown out")
	var before := flight.met
	await _press(helm, "helm.warp_up", false)
	expect(helm.practice.beat == "cruise" and flight.met > before, "the flight's other keys do nothing in the practice")

func _automatic_protection(helm) -> void:
	var flight: WfCoolingVoyage = helm.practice.voyage
	await _press(helm, "helm.use")
	expect(helm.practice.beat == "fault" and flight.engine_share() == 1.0, "a blade stops while the engine runs")
	await _ticks(60)
	expect(flight.loop_k_now() > float(flight.heat["sheet_K"]), "the lithium gets hotter (%.0f K)" % flight.loop_k_now())
	await _until(func(): return helm.practice.beat == "choice", FLOWN_WITHIN_S)
	expect(flight.protected and absf(flight.engine_share() - flight.engine_allowed()) < 1e-9, "left alone, the engine eases itself to what the cooling allows")
	expect(flight.loop_k_now() <= float(flight.heat["highest_K"]), "before the lithium is too hot (%.0f K)" % flight.loop_k_now())
	notes["engine_allowed"] = flight.engine_allowed()

func _slower(helm) -> void:
	await _until(func(): return helm.practice.kept["arrivals"].has("slowed"), FLOWN_WITHIN_S)
	expect(helm.practice.later_s("slowed") > 3600.0, "two blades cost hours (%.0f s)" % helm.practice.later_s("slowed"))
	await _press(helm, "helm.ops")
	expect(helm.practice.beat == "result" and not helm.practice.repaired() and helm.practice.card_now()["ops"].contains("drone"), "flying on slower shows its price and still offers the drone")
	await _press(helm, "helm.ops")
	expect(helm.practice.beat == "out" and not helm.practice.voyage.thrusting(), "the drone flies only with the engine off")

func _interrupted(helm) -> Node:
	await _until(func(): return helm.practice.beat == "look", FLOWN_WITHIN_S)
	await _press(helm, "helm.inside")
	await _scene("interior")
	expect(WfSession.flight == own and not WfSession.flight_held, "in the walk the ship's own flight runs")
	expect(WfCoolingExercise.waits(), "the practice waits")
	var kept := _flight_kept()
	var met_kept := kept.met
	WfSession.practice = JSON.parse_string(JSON.stringify(WfSession.practice, "", true, true))
	expect(["numbers", "vectors", "cooling"].all(func(part): return _flight_kept().save()[part] == kept.save()[part]), "the page's store keeps the practice flight bit for bit")
	WfInput.trigger("exc.helm")
	helm = await _scene("helm")
	expect(helm.practice == null and helm.voyage_helm.practice.text.contains("Go on"), "back at the helm the ship's own flight is shown and the practice offered again")
	own_hash = own.state_hash()
	own_met = own.met
	await _press(helm, "helm.practice")
	expect(helm.practice.beat == "look", "the practice goes on where it was left (%s)" % helm.practice.beat)
	expect(helm.practice.voyage.met - met_kept < 60.0 and helm.practice.voyage.met >= met_kept, "from the same moment (%.0f s, %.0f s)" % [met_kept, helm.practice.voyage.met])
	return helm

func _flight_kept() -> WfCoolingVoyage:
	var copy := WfCoolingVoyage.new().prepare(WfCoolingVoyage.load_exercise(), own)
	copy.restore(WfSession.practice["voyage"])
	return copy

func _find_the_blade(helm) -> void:
	var practice: WfCoolingExercise = helm.practice
	var failed := int(practice.kept["failed"])
	expect(practice.blade != failed and practice.blade_k(practice.blade) > practice.blade_k(failed) + 50.0, "the dead blade is clearly colder (%.0f K, %.0f K)" % [practice.blade_k(practice.blade), practice.blade_k(failed)])
	if practice._heat != null:
		for blade in 3:
			expect(practice._heat.cells(blade).size() > 100, "blade %d has its sheets" % (blade + 1))
	await _press(helm, "helm.use")
	expect(practice.beat == "look" and practice.kept["wrong"], "a warm blade is not taken for the dead one")
	while practice.blade != failed:
		await _press(helm, "helm.ops")
		await _until(func(): return practice.beat == "look", FLOWN_WITHIN_S)
	notes["temperatures_k"] = range(3).map(practice.blade_k)
	await _press(helm, "helm.use")
	expect(practice.beat == "found", "the cold blade is found")

func _repaired(helm) -> void:
	var practice: WfCoolingExercise = helm.practice
	var flight := practice.voyage
	await _press(helm, "helm.use")
	expect(flight.engine_allowed() == 1.0 and not flight.thrusting(), "with its pumps running the full engine is allowed, and it waits for the drone")
	await _until(func(): return practice.beat == "relight", FLOWN_WITHIN_S)
	await _press(helm, "helm.use")
	await _until(func(): return practice.beat == "result", FLOWN_WITHIN_S)
	expect(practice.beat == "result" and flight.engine_share() == 1.0, "the full engine runs again (%s, %s)" % [practice.beat, flight.phase])
	await _until(func(): return practice.kept["arrivals"].has("repaired"), FLOWN_WITHIN_S)
	var repaired := practice.later_s("repaired")
	expect(absf(repaired) < 0.1 * practice.later_s("slowed"), "the look outside costs far less than flying on slower (%.0f s of %.0f s)" % [repaired, practice.later_s("slowed")])
	notes["later_s"] = {"slowed": practice.later_s("slowed"), "repaired": repaired}
	await _press(helm, "helm.use")
	await _until(func(): return practice.beat == "arrived", 2.0 * FLOWN_WITHIN_S)
	expect(flight.phase == "PORT" and flight.port == "MARS", "the practice reaches Mars (%s)" % flight.phase)
	expect(absf(flight.t - float(practice.kept["arrivals"]["repaired"])) < SAME_ARRIVAL_WITHIN_S, "at the time the card named (%.0f s off)" % (flight.t - float(practice.kept["arrivals"]["repaired"])))

func _start_again_and_end(helm) -> void:
	await _press(helm, "helm.reset")
	expect(helm.practice.beat == "cruise" and helm.practice.repaired() and helm.practice.voyage.phase == "BURN", "it starts again from the full engine")
	await _press(helm, "helm.use")
	await _ticks(int(SHORT_S))
	await _press(helm, "helm.practice")
	expect(helm.practice == null and helm.model == own and helm.solar.model == own, "ending it gives the helm back to the ship's own flight")
	expect(own.state_hash() == own_hash and own.met - own_met < 1.0, "which is bit for bit as it was")
	expect(not WfCoolingExercise.waits() and int(WfSession.practice["runs"]) == 1, "nothing of the practice is left but its count")

func _press(helm, id: String, must_have_button := true) -> void:
	if must_have_button:
		var state: Dictionary = helm.touch_state()
		var offered: Array = (state.get("actions", []) + state.get("utility", []) + state.get("menu", [])).map(func(entry): return entry[0])
		expect(id in offered, "a touch button offers %s (%s)" % [id, helm.practice.beat if helm.practice != null else "own flight"])
	WfInput.trigger(id)
	await _ticks(3)

func _scene(perspective: String) -> Node:
	for i in 60 * 60:
		await get_tree().physics_frame
		var scene := get_tree().current_scene
		if scene != null and scene.is_node_ready() and WfSession.perspective == perspective and scene.scene_file_path == WfSession.SCENES[perspective] and not scene.is_queued_for_deletion():
			await _ticks(5)
			if get_tree().current_scene == scene:
				return scene
	fails.append("the %s perspective did not open" % perspective)
	return null

func _until(done: Callable, wall_s: float) -> void:
	for i in int(wall_s * 60.0):
		if done.call():
			return
		await get_tree().physics_frame

func _ticks(n: int) -> void:
	for i in n:
		await get_tree().physics_frame
