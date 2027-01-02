class_name WfGlanceCheck
extends WfInspectionCheck
## The ship at a glance (#445, -- --check-ship-glance --with-ship-glance --tour): at the three shapes of a screen every sample moment shows its
## faulty part as the largest mark, no mark covers another, and each can be pressed by a finger or the mouse. Then the way from a part to the place
## that helps, pressed in the walk, at the helm and on a spacewalk. Prints one WF_GODOT_SHIP_GLANCE line and quits.

const SHAPES := {"upright": [Vector2i(390, 844), true], "sideways": [Vector2i(844, 390), true], "desktop": [Vector2i(1280, 720), false]}
const FAULTY := {"blade": ["blades"], "blade_answered": ["blades"], "fan_a": ["ring_a"], "pump_b": ["ring_b"], "converter": ["ring_a"], "two_faults": ["blades", "ring_b"],
	"bad_air_a": ["ring_a"], "no_water_b": ["ring_b"]}
const RELOCATED_FRAMES := 12

var touch:
	get: return WfInput.touch

func _run() -> void:
	WfInput.touch_intro_done = true
	var walk = await _scene("excursion")
	if walk == null:
		return _end()
	await _ticks(30)
	_expect(WfGlanceState.PARTS.all(func(id): return WfGlanceState.of({}, {}).part(id)["how"] == WfGlanceState.How.UNKNOWN), "a part of a ship nobody knows anything about is told as known")
	_expect(FAULTY.keys().all(func(name): return WfGlanceState.read_samples()["moments"].has(name)), "a sample moment is missing")
	for shape in SHAPES:
		await _look_at_every_moment(shape)
	await _open_at("fan_a", "sideways")
	await _press_and_follow("ring_a")
	_expect(WfMapGoal.place().get("title") == "Air bay" and WfMapGoal.place().get("zone") == "RING_A", "in the walk ring A leads to %s" % [WfMapGoal.place()])
	await _by_way_of_the_ship_brain(walk)
	WfInput.trigger("exc.helm")
	var helm = await _helm(walk)
	if helm == null:
		return _end()
	await _open_at("burn", "sideways")
	await _press_and_follow("engine")
	_expect(get_tree().current_scene == helm, "at the helm the engine leads away from it")
	await _open_at("pump_b", "upright")
	await _press_and_follow("ring_b")
	walk = await _scene("excursion", helm)
	if walk == null:
		return _end()
	await _ticks(30)
	_expect(WfMapGoal.place().get("title") == "Heat bay" and WfMapGoal.place().get("zone") == "RING_B", "from the helm ring B leads to %s" % [WfMapGoal.place()])
	WfInput.trigger("exc.eva")
	var ops = await _scene("exterior", walk)
	if ops == null:
		return _end()
	await _ticks(60)
	await _open_at("blade", "desktop")
	await _press_and_follow("blades")
	notes["outside"] = WfFlightMapGuide.new(ops).next_id()
	_expect(notes["outside"] == "RADIATORS", "outside the radiators lead to %s" % notes["outside"])
	notes["finished"] = true
	_end()

func _by_way_of_the_ship_brain(walk: WfExcursion) -> void:
	var points: WfMachinePoints = walk.learning
	var visitor := WfSenseCheck.new()
	visitor.host = walk
	visitor.player = WfCheckPlayer.new(walk)
	visitor.notes["in_the_ship"] = points.rooms().size()
	walk.enter_line("ACCESS_B", walk.lines["ACCESS_B"].length())
	walk.enter_walk("RING_B")
	for i in points.rooms():
		if points.machine_at(i).name == "Ship brain":
			notes["stands_at_the_ship_brain"] = await visitor._step_up_to(i, points.machine_at(i))
	fails.append_array(visitor.fails)
	if not notes.get("stands_at_the_ship_brain", false):
		return fail("the visitor does not get to the ship brain")
	WfGlanceState.show_moment("no_water_b")
	await _press(points.sheet.map.places().filter(func(place): return place.text == WfGlanceMenu.NAME)[0])
	_expect(touch.mode == "glance", "the ship brain does not show the whole ship")
	await _press_and_follow("ring_b")
	notes["ship_brain"] = "leads on"
	_expect(not points.sheet.visible and WfMapGoal.place().get("title") == "Water bay", "from the ship brain ring B leads to %s" % [WfMapGoal.place()])

func _look_at_every_moment(shape: String) -> void:
	for moment in WfGlanceState.read_samples()["moments"]:
		await _open_at(moment, shape)
		var where := "%s, %s: " % [shape, moment]
		var marks := _marks()
		var screen: Rect2 = touch.get_viewport().get_visible_rect()
		var loud := marks.filter(func(mark): return mark.how() == WfGlanceState.How.BROKEN).map(func(mark): return mark.spot)
		loud.sort()
		_expect(loud == FAULTY.get(moment, []), where + "broken on the picture is %s" % [loud])
		for mark in marks:
			_expect(screen.encloses(mark.get_global_rect()), where + "%s hangs over the edge" % mark.spot)
			_expect(loud.is_empty() or mark.spot in loud or marks.all(func(other): return not other.spot in loud or other.radius() > mark.radius()), where + "%s is as large as what is broken" % mark.spot)
			for other in marks:
				_expect(mark == other or mark.get_global_rect().get_center().distance_to(other.get_global_rect().get_center()) >= mark.radius() + other.radius(), where + "%s covers %s" % [mark.spot, other.spot])
		touch.close_panel()
	await _open_at("two_faults", shape)
	await _press(touch.panel_buttons.places().filter(func(place): return place.spot == WfMenuSheet.CLOSE and not place.is_queued_for_deletion())[0])
	_expect(touch.mode == "", "%s: Close leaves the picture open" % shape)
	await _open_at("two_faults", shape)
	for id in WfGlanceState.PARTS:
		await _press(_mark(id))
		_expect(touch.glance.chosen == id, "%s: a press on %s chose '%s'" % [shape, id, touch.glance.chosen])
		_expect(_help() != null, "%s: %s leads nowhere" % [shape, id])
	touch.close_panel()
	notes[shape] = "looked at"

func _open_at(moment: String, shape: String) -> void:
	get_tree().root.size = SHAPES[shape][0]
	touch.primary = SHAPES[shape][1]
	WfInput.device = "touch" if touch.primary else "keyboard"
	await _ticks(5)
	WfGlanceState.show_moment(moment)
	_expect(touch.glance_fits_here(), "the picture is not offered in the %s" % WfSession.perspective)
	touch.open_glance()
	for i in RELOCATED_FRAMES:
		await get_tree().process_frame

func _press_and_follow(id: String) -> void:
	await _press(_mark(id))
	var help := _help()
	_expect(help != null, "%s leads nowhere" % id)
	if help != null:
		await _press(help)
	_expect(touch.mode == "" and not get_tree().paused, "the picture stays open on the way to %s" % id)

func _marks() -> Array:
	return touch.panel_buttons.places().filter(func(place): return place is WfGlancePlace and not place.is_queued_for_deletion())

func _mark(id: String) -> WfMenuPlace:
	return _marks().filter(func(mark): return mark.spot == id)[0]

func _help() -> WfMenuPlace:
	var found: Array = touch.panel_buttons.places().filter(func(place): return not place is WfGlancePlace and place.tone == WfMenuPlace.Tone.MAIN and not place.is_queued_for_deletion())
	return found[0] if not found.is_empty() else null

func _press(place: WfMenuPlace) -> void:
	var at := place.get_global_rect().get_center()
	for down in [true, false]:
		var press: InputEvent = InputEventScreenTouch.new() if touch.primary else InputEventMouseButton.new()
		if press is InputEventMouseButton:
			press.button_index = MOUSE_BUTTON_LEFT
		press.position = at
		press.pressed = down
		Input.parse_input_event(press)
		await get_tree().process_frame
		await get_tree().process_frame
	await _ticks(3)

func _helm(old):
	for i in 60 * 120:
		await get_tree().physics_frame
		var scene := get_tree().current_scene
		if scene != null and scene != old and WfSession.perspective == "helm" and scene.get("ship_map") != null:
			await _ticks(30)
			return scene
	fail("the helm did not open")
	return null

func _expect(held: bool, what: String) -> void:
	if not held:
		fail(what)

func _end() -> void:
	var held := fails.is_empty() and notes.has_all(SHAPES.keys() + ["ship_brain", "finished"])
	print("WF_GODOT_SHIP_GLANCE " + JSON.stringify({"result": "PASS" if held else "FAIL", "fails": fails, "notes": notes}))
	get_tree().quit(0 if held else 1)
