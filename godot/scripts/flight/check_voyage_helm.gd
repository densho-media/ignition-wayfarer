class_name WfVoyageHelmCheck
extends Node
## #202 headless check of the voyage at the helm (res://scenes/helm.tscn -- --check-voyage-helm): the visitor's own buttons fly it. Moored
## start, outside held under tow, the look ahead that leaves the flight bit for bit as it was, course to Mars, time warp and pause, taking
## the controls and giving them back, the walk and back on the way, arrival, the recovery stop, waiting for a way to open, the question before a voyage ends and the page store.
## Lives on the tree root; prints one WF_GODOT_VOYAGE_HELM line and quits.

const TRAVEL_FRAMES := 420

var fails := []
var notes := {}
var voyage: WfVoyage

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_run()

func expect(held: bool, what: String) -> void:
	if not held:
		fails.append(what)

func _run() -> void:
	WfSession.fly("voyage")
	get_tree().reload_current_scene()
	var helm = await _scene("helm")
	voyage = WfSession.flight
	expect(voyage.phase == "MOORED" and helm.voyage_helm.yard.visible, "the voyage starts moored in the drawn Yard")
	expect(helm.solar.shown.has("MOON") and helm.solar.shown["MOON"]["ang_rad"] > deg_to_rad(10.0), "the Moon stands large beside the Yard")
	expect(helm.touch_state()["actions"][0] == ["helm.onward", "Choose where to go", "primary"], "one big button asks where to go")
	await _press(helm, "helm.throttle_up", false)
	expect(helm.message.contains("Choose where to go first"), "throttle before leaving says what comes first (%s)" % helm.message)
	_clock_that_falls_behind()
	await _look_ahead(helm)
	await _wait_for_an_opening(helm)
	await _decide_at_the_chart_table(helm, "SATURN")
	await _choose(helm, "MARS")
	expect(voyage.planned == "", "a course flown from the helm leaves nothing waiting")
	expect(not helm.voyage_helm.first.visible and helm.view.filming, "under way the button is gone and the camera follows the flight")
	expect(voyage.phase == "TOW" and voyage.target == "MARS", "choosing Mars calls the tugs (%s)" % voyage.phase)
	await _press(helm, "helm.outside", false)
	expect(not "helm.outside" in _offered(helm), "no button offers to go outside under tow")
	expect(WfSession.perspective == "helm" and helm.message.contains("held"), "nobody goes outside under tow")
	await _press(helm, "helm.throttle_up", false)
	expect(voyage.phase == "TOW" and not voyage.thrusting(), "the main engine stays locked at the Yard")
	await _stages_tell_the_flight(helm)
	await _until(func(): return voyage.phase == "BURN", 60.0)
	expect(absf(voyage.clear_since - notes["engine_start_foreseen_s"]) < 0.5, "the engine starts at the second the countdown said (%s, %s)" % [voyage.clear_since, notes["engine_start_foreseen_s"]])
	await _ticks(5)
	_the_corner_shows_where_the_ship_points(helm)
	expect(helm.voyage_helm.stages.final_count.text == "Engine on", "the picture says that the engine is on (%s)" % helm.voyage_helm.stages.final_count.text)
	expect(voyage.phase == "BURN", "the engine lights once the ship is clear (%s)" % voyage.phase)
	await _press(helm, "helm.pause")
	var held_at := voyage.met
	await _ticks(20)
	expect(voyage.met == held_at, "pause stops the mission clock")
	await _press(helm, "helm.pause")
	await _press(helm, "helm.yaw_left", false)
	await _press(helm, "helm.throttle_down")
	expect(voyage.phase == "HAND" and voyage.warp() == 1.0, "steering gives the visitor the controls at normal time")
	await _steer_with_the_thumb(helm)
	await _press(helm, "helm.guide")
	expect(voyage.phase in ["CLEAR", "TURN", "BURN"] and voyage.target == "MARS", "guidance takes over again (%s)" % voyage.phase)
	var hash_store := voyage.save()
	var again := voyage.copy()
	again.restore(JSON.parse_string(JSON.stringify(hash_store, "", true, true)))
	expect(again.state_hash() == voyage.state_hash(), "the page store keeps the voyage bit for bit")
	await _press(helm, "helm.inside")
	var walk = await _scene("interior")
	await _ticks(60)
	notes["walk_line"] = WfSession.flight_line()
	expect(walk.hud_status.text.contains("Flight T+") and WfSession.flight_line().contains("Mars"), "the walk names the voyage (%s)" % WfSession.flight_line())
	WfInput.trigger("exc.helm")
	helm = await _scene("helm")
	expect(WfSession.flight == voyage and voyage.target == "MARS", "the same voyage goes on after the walk")
	for k in 5:
		await _press(helm, "helm.warp_up")
	await _until(func(): return voyage.phase == "PORT", 90.0)
	expect(voyage.phase == "PORT" and voyage.port == "MARS" and voyage.warp() == 1.0, "the ship reaches Mars and time runs normally (%s)" % voyage.phase)
	await _ticks(10)
	expect(helm.voyage_helm.arrival.visible and helm.voyage_helm.arrival_actions()[2][0] == "helm.home", "the arrival is announced and offers the way home")
	expect(helm.solar.shown.has("MARS") and helm.solar.shown["MARS"]["ang_rad"] > deg_to_rad(5.0), "Mars is a large disc from its orbit")
	expect(not helm.voyage_helm.yard.visible, "the Yard stayed behind")
	notes["arrival"] = {"date": voyage.date_text(), "days": voyage.met / 86400.0, "propellant_left_t": voyage.propellant_left_kg() / 1000.0}
	await _choose(helm, "JUPITER")
	for k in 5:
		await _press(helm, "helm.warp_up")
	await _until(func(): return voyage.phase == "BURN", 90.0)
	await _press(helm, "helm.back")
	expect(voyage.phase == "BURN" and helm.message.begins_with("Are you sure"), "going back to the last stop asks first (%s)" % helm.message)
	await _press(helm, "helm.back")
	expect(voyage.port == "MARS" and voyage.phase == "PORT", "back to the last stop (%s)" % voyage.phase)
	await _press(helm, "helm.reset")
	expect(voyage.phase == "PORT" and helm.message.begins_with("Are you sure"), "a new voyage asks first (%s)" % helm.message)
	await _press(helm, "helm.reset")
	expect(voyage.phase == "MOORED" and voyage.met < 1.0, "the second press begins the new voyage")
	print("WF_GODOT_VOYAGE_HELM ", JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}))
	get_tree().quit(0 if fails.is_empty() else 1)

## Pictures of 0.4 s with Godot's 8 physics steps each at 100,000x, then a clock that hardly moves.
func _clock_that_falls_behind() -> void:
	var clock := WfClockReached.new()
	for picture in 8:
		clock.look(picture * 8.0 / 60.0 * 1e5, 1e5, [], picture * 400000)
	expect(clock.note(1e5) == " (this device reaches 33,000×)", "time lost between pictures is counted (%s)" % clock.note(1e5))
	expect(clock.note(1.0) == " (this device reaches 0.3×)", "a slow device never reaches 0x (%s)" % clock.note(1.0))
	clock.share = 0.0
	expect(clock.note(1.0) == " (this device reaches less than 0.1×)", "a clock that stands is told (%s)" % clock.note(1.0))
	clock.look(0.0, 1e5, ["another"], 0)
	expect(clock.note(1e5) == "", "another setting is measured anew")

func _look_ahead(helm) -> void:
	await _press(helm, "helm.go")
	helm.voyage_helm.desk.choose("NEPTUNE")
	var before := voyage.state_hash()
	var met := voyage.met
	helm.voyage_helm.desk.look_wanted.emit("NEPTUNE")
	await _ticks(TRAVEL_FRAMES)
	var neptune: Dictionary = helm.solar.shown.get("NEPTUNE", {"ang_rad": 0.0})
	expect(neptune["ang_rad"] > deg_to_rad(4.0), "the look ahead reaches Neptune (%.2f deg)" % rad_to_deg(neptune["ang_rad"]))
	expect(not helm.ship.visible and helm.hud.text.contains("has not moved"), "the look ahead says it is one and hides the ship")
	expect(voyage.state_hash() == before and voyage.met == met, "the look ahead leaves the flight as it was")
	await _press(helm, "helm.preview")
	expect(helm.ship.visible and not WfSession.flight_held, "the ship is back after the look ahead")

func _wait_for_an_opening(helm) -> void:
	await _press(helm, "helm.go")
	var desk: WfVoyageDesk = helm.voyage_helm.desk
	var shut: Array = desk.plans.keys().filter(func(id): return desk.plans[id].get("opens_in_days", 0) > 0)
	expect(not shut.is_empty(), "the Sun stands before one of the destinations on the first day")
	if shut.is_empty():
		desk.close()
		return
	desk.choose(shut[0])
	var opens: float = voyage.met + desk.plans[shut[0]]["opens_in_days"] * WfVoyage.DAY_S
	desk._go.pressed.emit()
	await _ticks(3)
	helm.clock_reached.share = 0.25
	expect(helm.hud_text().contains("Waiting") and helm.hud_text().contains("this device reaches"), "waiting tells the speed the clock really reaches (%s)" % helm.hud_text())
	await _until(func(): return desk.visible, 120.0)
	await _ticks(5)
	expect(voyage.met >= opens - 1.0 and voyage.warp() == 1.0 and voyage.phase == "MOORED", "time runs to the day the way opens and stops there")
	expect(desk.visible and voyage.estimate(shut[0])["ok"], "then the way to %s is open" % shut[0])
	desk.close()

func _decide_at_the_chart_table(helm, id: String) -> void:
	var before := voyage.state_hash()
	await _press(helm, "helm.table")
	var table: WfChartTable = helm.voyage_helm.table
	expect(table.visible and not helm.ship.visible and not helm.texts.visible, "the chart table opens and the ship leaves the picture")
	table.choose(id)
	var plan: Dictionary = table.plans[id]
	var asked := voyage.estimate(id)
	expect(plan["days"] == asked["days"] and plan["propellant_t"] == asked["propellant_t"], "the table shows the voyage's own estimate")
	expect(table._gauges.readings().size() == WfCourseGauges.ROWS and plan["light_s"] > 3600.0 and plan["heat_w"] > 0.0, "time, fuel, heat and the message home are told")
	WfInput.touch.state = helm.touch_state()
	for button in [table.keep, table.chart.places[id]]:
		expect(WfInput.touch._gui_at((button as Button).get_global_rect().get_center()), "a finger at the chart table reaches %s" % (button as Button).name)
	await _press(helm, "helm.throttle_up", false)
	table.keep.pressed.emit()
	await _ticks(3)
	expect(voyage.phase == "MOORED" and voyage.target == "" and voyage.state_hash() == before, "deciding a course leaves the flight as it was")
	expect(not table.visible and helm.ship.visible, "the ship is back after the chart table")
	expect(helm.voyage_helm.first.is_visible_in_tree() and helm.voyage_helm.first.text.contains(voyage.destinations[id]["name"]), "the helm offers the course from the table (%s)" % helm.voyage_helm.first.text)
	var kept := voyage.copy()
	kept.restore(JSON.parse_string(JSON.stringify(voyage.save(), "", true, true)))
	expect(kept.planned == id, "the page store keeps the waiting course")
	var flown := voyage.copy()
	flown.command_helm("go", flown.planned)
	expect(flown.target == id and flown.planned == "", "flying it takes the course")
	await _press(helm, "helm.go")
	expect(helm.voyage_helm.desk.chosen == id, "the helm's own chart opens on the waiting course")
	helm.voyage_helm.desk.close()

func _choose(helm, id: String) -> void:
	await _press(helm, "helm.go")
	expect(helm.voyage_helm.desk.visible, "the list of destinations opens")
	helm.voyage_helm.desk.choose(id)
	WfInput.touch.state = helm.touch_state()
	for button in [helm.voyage_helm.desk._go, helm.voyage_helm.desk._rows[id]["button"]]:
		expect(WfInput.touch._gui_at((button as Button).get_global_rect().get_center()), "a finger on \"%s\" reaches it" % (button as Button).text)
	(helm.voyage_helm.desk._go as Button).pressed.emit()
	await _ticks(3)
	expect(voyage.target == id, "%s is the course (%s)" % [id, helm.message])

func _steer_with_the_thumb(helm) -> void:
	await _press(helm, "helm.guide")
	(helm.touch_state()["local"]["helm.steer"] as Callable).call()
	await _ticks(3)
	var bow := _bow()
	expect(voyage.phase == "HAND" and helm.touch_state()["move"] == "2d", "Steer puts the bow under the left thumb")
	expect(not helm.touch_state()["actions"].any(func(entry): return entry[0].begins_with("helm.yaw")), "no buttons stand for what the thumb does")
	WfInput.touch.stick = Vector2.RIGHT
	await _ticks(120)
	var to_the_right := bow.cross(_bow()).z < 0.0
	var turned_deg := rad_to_deg(bow.angle_to(_bow()))
	expect(turned_deg > 5.0 and to_the_right, "the stick to the right turns the bow to the right (%.1f degrees)" % turned_deg)
	WfInput.touch.stick = Vector2.ZERO
	await _ticks(180)
	bow = _bow()
	await _ticks(60)
	expect(rad_to_deg(bow.angle_to(_bow())) < 0.05 and voyage.warp() == 1.0, "letting go holds the course at normal time")

func _bow() -> Vector3:
	return WfHelmCamera._vector(voyage.bow())

func _the_corner_shows_where_the_ship_points(helm) -> void:
	var heading: WfHeading = helm.heading()
	var told := heading.words()
	expect(heading.goal_name == "Mars" and told[0] == "Bow points at Mars", "the corner says what the bow looks at (%s)" % told[0])
	var drawn: Vector3 = heading.ship_to_ecliptic * Vector3.RIGHT
	expect(drawn.angle_to(_bow()) < 0.001, "the small ship points where the flight's bow points")
	expect((heading.ship_to_ecliptic * Vector3.UP).z > 0.0, "the small ship's upper side is toward the north of the orbits")
	WfInput.touch.state = helm.touch_state()
	for half in [helm.corner_map.map_button, helm.corner_map.picture]:
		expect(WfInput.touch._gui_at((half as Button).get_global_rect().get_center()), "a finger reaches \"%s\"" % (half as Button).accessibility_name)

func _stages_tell_the_flight(helm) -> void:
	var stages: WfFlightStages = helm.voyage_helm.stages
	await _until(func(): return stages.rehearsal.done, 20.0)
	await _ticks(2)
	expect(stages.visible and stages._title.text.begins_with("Stage 1 of 7"), "the strip begins with the tow (%s)" % stages._title.text)
	expect(stages._countdown.text.begins_with("Tugs let go in"), "a countdown runs to the release (%s)" % stages._countdown.text)
	notes["engine_start_foreseen_s"] = stages.rehearsal.begin_of("BURN", voyage.met)
	WfInput.touch.state = helm.touch_state()
	expect(WfInput.touch._gui_at(stages.pace.get_global_rect().get_center()), "a finger reaches the time slider")
	stages.pace.value = 4
	await _ticks(3)
	expect(voyage.warp_i == 4 and voyage.warp() > 100.0, "the slider lets time run faster (%s)" % voyage.warp())

func _offered(helm) -> Array:
	var state: Dictionary = helm.touch_state()
	return (["actions", "left", "time", "menu"].reduce(func(all, group): return all + state.get(group, []), [state["close"]] if "close" in state else [])).map(func(entry): return entry[0]) + (["helm.warp_up", "helm.warp_down", "helm.pause"] if helm.voyage_helm.stages.visible else [])

func _press(helm, id: String, must_have_button := true) -> void:
	if must_have_button:
		expect(id in _offered(helm), "a touch button offers %s (%s)" % [id, voyage.phase if voyage != null else ""])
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
