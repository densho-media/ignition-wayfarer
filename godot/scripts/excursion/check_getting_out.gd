class_name WfGettingOutCheck
extends RefCounted
## The practices of getting out (#458, -- --check-getting-out --with-getting-out [--touch] [--shots=DIR]): every good and every bad way through all four, chosen on
## the drawing with the arrow keys and Enter or Use, or with --touch by a finger on a phone held either way; starting again, leaving, and that
## the walk is as it was. Prints one WF_GODOT_GETTING_OUT line and quits.

const DESKTOP := Vector2i(1280, 720)
const PHONE := [Vector2i(844, 390), Vector2i(390, 844)]
const ARROWS := {SIDE_LEFT: KEY_LEFT, SIDE_RIGHT: KEY_RIGHT, SIDE_TOP: KEY_UP, SIDE_BOTTOM: KEY_DOWN}
const DRAWN_FRAMES := 3
const PLAYS_AT_MOST_FRAMES := 60 * 30
const CARRY_WAYS := {
	"secured": [["tie the line", "push gently", "push gently", "push gently", "to the rail", "wait", "ease", "push gently"], "OUT"],
	"no line": [["push gently"], "DRIFTS_AWAY"],
	"too fast": [["tie the line", "push hard"], "BUMPS"],
	"by hand": [["tie the line", "push gently", "push gently", "push gently", "hold"], "HAND_SLIPS"],
	"no time": [["tie the line", "push gently", "push gently", "push gently", "push on"], "FALLS_ON_THE_WAY"],
	"untied": [["tie the line", "push gently", "push gently", "push gently", "to the rail", "wait", "untie"], "UNTIED_TOO_SOON"]}

var h: WfExcursion
var sheet: WfGettingOut
var by_touch := false
var shots := ""
var fails: Array = []
var notes := {}
var _uses_enter := false

func run(host: WfExcursion) -> void:
	h = host
	sheet = h.getting_out
	by_touch = WfInput.compact()
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--shots="):
			shots = argument.trim_prefix("--shots=")
			DirAccess.make_dir_recursive_absolute(shots)
			h.get_viewport().disable_3d = true
			RenderingServer.render_loop_enabled = false      # drawn only for the pictures; needs --fixed-fps
	h.get_tree().root.size = PHONE[0] if by_touch else DESKTOP
	WfInput.touch_intro_done = true
	await _frames(30)
	if sheet == null or not sheet.visible:
		fails.append("the practices are not there")
	else:
		await _go_through_all()
		notes["finished"] = true
	print("WF_GODOT_GETTING_OUT " + JSON.stringify({"result": "PASS" if fails.is_empty() and notes.has("finished") else "FAIL", "by": "touch" if by_touch else "keys", "fails": fails, "notes": notes}))
	h.get_tree().quit(0 if fails.is_empty() else 1)

func _go_through_all() -> void:
	var before := _the_walk()
	await _shot("practices")
	var ways := {"carry": CARRY_WAYS}
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(WfGettingOutAir.FILE))
	for practice in doc["checkpoints"]:
		ways[practice] = {}
		for route in doc["checkpoints"][practice]:
			var points: Array = doc["checkpoints"][practice][route]
			ways[practice][route] = [points.map(func(point): return point["does"]), points[-1]["ending"]]
	var turn := 0
	for practice in WfGettingOut.PRACTICES:
		var ended := {}
		for route in ways[practice]:
			if by_touch:
				h.get_tree().root.size = PHONE[turn % PHONE.size()]
				await _frames(3)
			turn += 1
			ended[await _go_one_way(practice, route, ways[practice][route][0], ways[practice][route][1])] = true
			await _leave_to_the_practices()
		notes[practice] = ended.keys()
		_expect(ended.has(WfGettingOutAir.OUT), "%s has no good answer" % practice)
		_expect(ended.keys().any(func(end): return end not in ["", WfGettingOutAir.OUT]), "%s has no bad answer" % practice)
	await _press("Close")
	_expect(not sheet.visible and h._page() != sheet, "Close does not lead back to the walk")
	_expect(_the_walk() == before, "a practice has changed the walk: %s, before %s" % [_the_walk(), before])

func _the_walk() -> String:
	var kept := WfSession.habitat.duplicate()
	var engineer: Dictionary = kept.get("engineer", {})
	for goes_on_with_time in ["tour", "crew", "engineer"]:
		kept.erase(goes_on_with_time)
	kept["lessons"] = [engineer.get("met"), engineer.get("done")]
	return JSON.stringify([h.move, h.walk_zone, h.closures.keys().map(func(door): return h.closures[door]["target"]), kept])

func _go_one_way(practice: String, route: String, does: Array, ending: String) -> String:
	var what := "%s, %s" % [practice, route]
	await _press(WfGettingOut.PRACTICES[practice]["name"])
	_expect(sheet.practice == practice, "%s does not begin" % what)
	for i in does.size():
		_look_at_the_layout(what)
		if i == does.size() - 1 or i == 0:
			await _shot("%s_%s_%d" % [practice, route.replace(" ", "-"), i])
		if not await _press_what_does(does[i]):
			fails.append("%s: '%s' is not offered" % [what, does[i]])
			return ""
		for frame in PLAYS_AT_MOST_FRAMES:
			if not sheet.is_playing():
				break
			await _frames(1)
		_expect(not sheet.is_playing(), "%s: '%s' does not end" % [what, does[i]])
	await _frames(2)
	_look_at_the_layout(what)
	var came_to := sheet.ending()
	_expect(came_to == ending, "%s ends with '%s', not '%s'" % [what, came_to, ending])
	await _shot("%s_%s_end" % [practice, route.replace(" ", "-")])
	if ending != "":
		await _press("Try again")
		_expect(sheet.ending() == "" and sheet.practice == practice and (sheet.carry == null or sheet.carry.stop == 0), "%s cannot be tried again" % what)
	return came_to

func _leave_to_the_practices() -> void:
	if by_touch:
		await _press("Other practices")
	else:
		await _key(KEY_ESCAPE)
	_expect(sheet.practice == "" and sheet.visible, "the way back to the practices is missing")

## Every place on the screen, none over another, the words within their room.
func _look_at_the_layout(what: String) -> void:
	var window := Rect2(Vector2.ZERO, sheet.size).grow(1.0)
	var places := sheet.map.places()
	for i in places.size():
		var area := Rect2(places[i].position, places[i].size)
		_expect(window.encloses(area), "%s: '%s' leaves the screen %s: %s" % [what, places[i].text, window.size, area])
		for k in range(i + 1, places.size()):
			_expect(not area.grow(-1.0).intersects(Rect2(places[k].position, places[k].size).grow(-1.0)), "%s: '%s' lies over '%s' on %s" % [what, places[i].text, places[k].text, window.size])

# ---- the visitor's hands -----------------------------------------------------------------------------------------------------------------------

func _press_what_does(what: String) -> bool:
	var found := sheet.map.places().filter(func(place): return place.get_meta(WfGettingOut.DOES, "") == what)
	if found.is_empty():
		return false
	await _press_place(found[0])
	return true

func _press(name: String) -> void:
	var found := sheet.map.places().filter(func(place): return place.text == name)
	if found.is_empty():
		fails.append("'%s' is not offered" % name)
		return
	await _press_place(found[0])

func _press_place(place: WfMenuPlace) -> void:
	if by_touch:
		await _tap(place.get_global_rect().get_center())
		return
	for side in _keys_to(place):
		await _key(ARROWS[side])
	_expect(place.has_focus(), "the arrow keys do not reach '%s'" % place.text)
	_uses_enter = not _uses_enter
	if _uses_enter:
		await _key(KEY_ENTER)
	else:
		await _press_use()

## The shortest way of the arrow keys from the place in focus to another.
func _keys_to(goal: WfMenuPlace) -> Array:
	var start := sheet.get_viewport().gui_get_focus_owner()
	var came_by := {start: []}
	var open := [start]
	while not open.is_empty():
		var here: Control = open.pop_front()
		if here == goal:
			return came_by[here]
		for side in ARROWS:
			var beside := here.find_valid_focus_neighbor(side)
			if beside != null and not came_by.has(beside):
				came_by[beside] = came_by[here] + [side]
				open.append(beside)
	return []

func _tap(at: Vector2) -> void:
	for down in [true, false]:
		var finger := InputEventScreenTouch.new()
		finger.index = 0
		finger.position = h.get_tree().root.get_final_transform() * at
		finger.pressed = down
		Input.parse_input_event(finger)
		await _frames(3)

func _key(code: Key) -> void:
	for down in [true, false]:
		var event := InputEventKey.new()
		event.keycode = code
		event.physical_keycode = code
		event.pressed = down
		Input.parse_input_event(event)
		await _frames(2)

func _press_use() -> void:
	var is_key := func(bound): return str(bound.get("t", "")) == "key"
	if not WfInput.events_of("exc.use").any(is_key):
		WfInput.assign("exc.use", {"t": "key", "k": int(WfInput.action("exc.use")["keys"][0])})
	for down in [true, false]:
		var event: InputEventKey = WfInput.to_event(WfInput.events_of("exc.use").filter(is_key)[0])
		event.pressed = down
		Input.parse_input_event(event)
		await _frames(2)

func _shot(name: String) -> void:
	if shots == "":
		return
	RenderingServer.render_loop_enabled = true
	await _frames(DRAWN_FRAMES)
	await RenderingServer.frame_post_draw
	h.get_viewport().get_texture().get_image().save_png("%s/%s_%s.png" % [shots, "touch" if by_touch else "keys", name])
	RenderingServer.render_loop_enabled = false

func _frames(count: int) -> void:
	for i in count:
		await h.get_tree().process_frame

func _expect(holds: bool, otherwise: String) -> void:
	if not holds and not otherwise in fails:
		fails.append(otherwise)
