extends Node
## The refuge's four panels as a visitor uses them, without the walk (scenes/refuge_machines_check.tscn): every lever, every story to its end, every
## part, and the way out, by the keys or, with --touch, by a finger. --upright holds the window like a phone, --shots=DIR saves a picture of each state.
## The signs hang on boxes, because the room is not in the ship yet. Prints one WF_GODOT_REFUGE_MACHINES line and quits.

const SIDEWAYS := Vector2i(1280, 720)
const PHONE_SIDEWAYS := Vector2i(844, 390)
const PHONE_UPRIGHT := Vector2i(390, 844)
const WAIT_AT_MOST_FRAMES := 4000
const SAME := 1e-9
const FRAMES_BEFORE_A_SHOT := 4

var panels: WfRefugePanels
var fails: Array = []
var notes := {}
var _shots := ""

func _ready() -> void:
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--shots="):
			_shots = argument.trim_prefix("--shots=")
	RenderingServer.render_loop_enabled = false     # drawn only for a picture; waits are counted in frames, so a run with pictures needs --fixed-fps
	var has_touch := "--touch" in OS.get_cmdline_user_args()
	get_tree().root.size = PHONE_UPRIGHT if "--upright" in OS.get_cmdline_user_args() else PHONE_SIDEWAYS if has_touch else SIDEWAYS
	var layer := CanvasLayer.new()
	add_child(layer)
	panels = WfRefugePanels.new(layer, WfLiveRing.new())
	await _frames(5)
	_expect(panels.machines.all(func(machine): return machine.runs()), "a machine stands still before its first panel")
	var began := Time.get_ticks_usec()
	_expect(panels.load_once(), "a model does not reproduce its reference")
	notes["loaded_ms"] = (Time.get_ticks_usec() - began) / 1000
	if fails.is_empty():
		for story in [_wall, _air, _power, _watch]:
			await story.call()
		await _signs()
	print("WF_GODOT_REFUGE_MACHINES " + JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails, "notes": notes}))
	panels = null
	get_tree().quit(0 if fails.is_empty() else 1)

func _sheet() -> WfRefugeSheet:
	return panels.sheet

func _open(index: int) -> WfRefugeMachine:
	panels.open(index)
	await _frames(3)
	_expect(_sheet().visible and _sheet().machine == panels.machines[index], "the panel of %s does not open" % panels.machines[index].name)
	return panels.machines[index]

func _wall() -> void:
	var wall := await _open(0)
	var inside := WfRadiationStorm.load_package(WfRefugeStormWatch.STORM, WfRefugeStormWatch.PLACES[0])
	for end in 2:
		var whole: float = inside.storm["msv"]["refuge"]["marrow"].reduce(func(sum, burst): return sum + burst[end], 0.0)
		_expect(absf(whole - wall.now()["msv"][end]) <= SAME * whole, "the full wall is not the refuge of the storm model")
	var told := []
	for row in wall.stay.wall_rows.size():
		_expect(not wall.said() in told, "the wall says the same with less water")
		told.append(wall.said())
		await _shot("wall_%d" % row)
		await _press_main()
	_expect(wall.now()["filled"] == 1.0, "the wall is not filled again")
	await _take_apart(wall)

func _air() -> void:
	var air := await _open(1)
	await _shot("air_0_runs")
	await _press_main()
	_expect(not air.runs(), "the lever does not stop the fan")
	await _until(func(): return air.people_feel() > 0.3)
	await _shot("air_1_headache")
	await _until(air.stay.harms)
	notes["hours_without_the_fan"] = snappedf(air.stay.hours(), 0.01)
	_expect(absf(air.stay.hours() - air.stay.without_fan_h()) < 0.5, "the fan's story ends after %s hours, the model's case after %s" % [air.stay.hours(), air.stay.without_fan_h()])
	await _shot("air_2_waits")
	var waits_at: float = air.stay.hours()
	await _frames(30)
	_expect(air.stay.hours() == waits_at, "time goes on although people come to harm")
	await _press_main()
	await _until(air.is_well)
	_expect(air.runs(), "the fan does not start again")
	await _press("Shut the oxygen")
	var shut_at: float = air.stay.hours()
	await _until(air.stay.harms)
	notes["hours_without_oxygen"] = snappedf(air.stay.hours() - shut_at, 0.01)
	await _shot("air_3_no_oxygen")
	await _press("Open the oxygen")
	await _until(air.is_well)
	await _take_apart(air)
	_expect(air.stay.hours() == 0.0, "the next panel does not begin with the door just shut")

func _power() -> void:
	var store := await _open(2)
	await _shot("power_0_all")
	await _press_main()
	await _until(store.is_over)
	_expect(store.has_held() and store.people_feel() == 0.0, "the full store does not last three days")
	notes["kwh_left"] = snappedf(store.kwh_left(), 0.1)
	await _shot("power_1_held")
	await _press("One store fails")
	await _shot("power_2_one_failed")
	await _press_main()
	await _until(store.is_over)
	_expect(not store.has_held() and store.dark_since_h < 72.0, "one store carries everything")
	notes["one_store_dark_after_h"] = snappedf(store.dark_since_h, 0.1)
	await _shot("power_3_dark")
	for sleeper in ["Lights", "Radio", "Heater"]:
		await _press(sleeper)
	await _shot("power_4_asleep")
	await _press_main()
	await _until(store.is_over)
	_expect(store.has_held(), "one store does not carry fan, air watch and wall pump")
	await _shot("power_5_held_with_one")
	await _press("Fan")
	await _press_main()
	await _until(store.is_over)
	_expect(not store.has_held() and store.stay.hours() < 6.0, "twelve people do without the fan")
	await _shot("power_6_no_fan")
	await _take_apart(store)

func _watch() -> void:
	var watch: WfRefugeStormWatch = await _open(3)
	await _shot("watch_0_quiet")
	for where in WfRefugeStormWatch.PLACES:
		await _press(watch.here()["name"] if where == watch.place else watch._doses[WfRefugeStormWatch.OUTSIDE].p["distance"]["places"][where]["name"])
		_expect(watch.place == where and watch.beat() == WfRefugeStormWatch.Beat.QUIET, "%s cannot be chosen" % where)
		await _press_main()
		await _until(func(): return watch.on_their_way() > 0.7)
		_expect(watch.got_msv(WfRefugeStormWatch.OUTSIDE)[1] == 0.0, "a dose arrives at %s before the particles" % where)
		await _shot("watch_1_flash_" + where)
		await _until(func(): return watch.arrived() > 0.3)
		await _shot("watch_2_storm_" + where)
		await _until(func(): return watch.beat() == WfRefugeStormWatch.Beat.OVER)
		_expect(watch.got_msv(WfRefugeStormWatch.INSIDE)[1] < 0.1 * watch.got_msv(WfRefugeStormWatch.OUTSIDE)[1], "the refuge does not help at %s" % where)
		notes["storm_" + where] = {"warning_h": snappedf(watch.first_particles_h(), 0.01), "over_h": snappedf(watch.hours(), 0.1), "outside_msv": roundi(watch.got_msv(WfRefugeStormWatch.OUTSIDE)[1]), "inside_msv": roundi(watch.got_msv(WfRefugeStormWatch.INSIDE)[1])}
		await _shot("watch_3_over_" + where)
	await _take_apart(watch)

func _take_apart(machine: WfRefugeMachine) -> void:
	var sheet := _sheet()
	if not WfInput.uses_touch_labels():
		var before := sheet.index_in_focus()
		for step in ["player.move_right", "player.move_back", "player.move_left", "player.move_forward"]:
			if sheet.index_in_focus() == before:
				await _key(step)
		_expect(sheet.index_in_focus() >= 0 and sheet.index_in_focus() != before, "the keys do not go from place to place at %s" % machine.name)
	await _press("Open it")
	_expect(sheet.page == WfMachineSheet.Page.OPEN, "%s does not open" % machine.name)
	await _frames(50)
	await _shot("%s_open" % machine.name.to_snake_case())
	for part: WfMachinePart in machine.parts():
		await _press_main()
		_expect(sheet.page == WfMachineSheet.Page.PART and sheet.title.text == part.name, "%s shows %s, not its %s" % [machine.name, sheet.title.text, part.name])
		await _shot("%s_part_%s" % [machine.name.to_snake_case(), part.name.to_snake_case()])
	await _press_main()
	_expect(sheet.page == WfMachineSheet.Page.OPEN, "the last part of %s does not lead back" % machine.name)
	if WfInput.uses_touch_labels():
		await _press("Put it together")
		await _press("Close")
	else:
		await _key("ui.cancel")
		_expect(sheet.page == WfMachineSheet.Page.TOUCH and sheet.visible, "Esc does not go one step back")
		await _key("ui.cancel")
	_expect(not sheet.visible and sheet.machine == null, "the panel of %s does not close" % machine.name)

## The lit signs over the machines, working and standing still.
func _signs() -> void:
	var camera := Camera3D.new()
	add_child(camera)
	camera.position = Vector3(0, 0, 3.4)
	var hung := []
	for i in panels.machines.size():
		var box := MeshInstance3D.new()
		box.mesh = BoxMesh.new()
		box.mesh.size = Vector3(1.2, 1.0, 0.2)
		box.position = Vector3((i - 1.5) * 1.35, 0, -0.5)
		add_child(box)
		panels.machines[i].sign_above_deck_m = 0.5
		var sign := WfMachineSign.new(panels.machines[i])
		panels.machines[i].sign_faces_x = 1.0
		sign.hang_on(box, Vector3.UP)
		hung.append(sign)
	await _frames(20)
	_expect(hung.all(func(sign): return sign._icon.modulate != WfMenuLook.WARNING), "a sign is red while its machine works")
	await _shot("signs")
	panels.machines[1].throw_the_lever()
	await _frames(20)
	_expect(hung[1]._icon.modulate == WfMenuLook.WARNING, "the air unit's sign does not turn red")
	panels.machines[1].let_go()

func _press_main() -> void:
	await _press(_sheet().main_name())

## A finger on a phone; the button itself otherwise, where the keys are tried on their own.
func _press(named: String) -> void:
	var at := _sheet()._choices.find_custom(func(place): return place.text.trim_prefix(WfMenuPlace.DONE) == named)
	_expect(at >= 0, "there is no '%s' to press" % named)
	if at < 0:
		return
	var place: WfMenuPlace = _sheet()._choices[at]
	_expect(Rect2(Vector2.ZERO, get_viewport().get_visible_rect().size).encloses(place.get_global_rect()), "'%s' lies outside the screen" % named)
	_expect(minf(place.size.x, place.size.y) >= 44.0, "'%s' is too small for a finger" % named)
	if WfInput.uses_touch_labels():
		for is_down in [true, false]:
			var finger := InputEventMouseButton.new()
			finger.button_index = MOUSE_BUTTON_LEFT
			finger.pressed = is_down
			finger.position = place.get_global_rect().get_center()
			finger.global_position = finger.position
			get_viewport().push_input(finger, true)
			await _frames(1)
	else:
		place.pressed.emit()
	await _frames(3)

func _key(action: String) -> void:
	for is_down in [true, false]:
		var key := InputEventAction.new()
		key.action = action
		key.pressed = is_down
		Input.parse_input_event(key)
		await _frames(2)

func _until(done: Callable) -> void:
	var left := WAIT_AT_MOST_FRAMES
	while not done.call() and left > 0:
		left -= 1
		await get_tree().process_frame
	_expect(left > 0, "waited in vain at %s: %s" % [_sheet().machine.name, _sheet().machine.said()])

func _shot(named: String) -> void:
	_places_stay_apart(named)
	if _shots == "" or DisplayServer.get_name() == "headless":
		return
	RenderingServer.render_loop_enabled = true
	await _frames(FRAMES_BEFORE_A_SHOT)
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_shots.path_join(named + ".png"))
	RenderingServer.render_loop_enabled = false

func _places_stay_apart(named: String) -> void:
	var choices: Array = _sheet()._choices if _sheet().visible else []
	for i in choices.size():
		for j in range(i + 1, choices.size()):
			if choices[i].get_global_rect().grow(-2.0).intersects(choices[j].get_global_rect().grow(-2.0)):
				fails.append("%s: '%s' lies on '%s'" % [named, choices[i].text, choices[j].text])

func _frames(count: int) -> void:
	for i in count:
		await get_tree().process_frame

func _expect(holds: bool, otherwise: String) -> void:
	if not holds and not otherwise in fails:
		fails.append(otherwise)
