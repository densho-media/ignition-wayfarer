class_name WfSmoothCheck
extends WfResponseCheck
## Measures how evenly the pictures follow each other at steady speed (docs/SMOOTH_PICTURE.md), with the presses of the response check.
## Prints one WF_GODOT_SMOOTH line and quits.

const UNEVEN_AT_MOST := 0.05
const STEADY_S := 0.9
const PARTS_IN_TURN := [["walk", "res://scripts/smooth/smooth_walk_part.gd"], ["spacewalk", "res://scripts/smooth/smooth_outside_part.gd"],
	["drone", "res://scripts/smooth/smooth_outside_part.gd"]]

var _watched := {}                   # what -> Callable giving its drawn Transform3D
var _seen_places: Array[Dictionary] = []

func _outlive_the_scenes() -> void:
	get_tree().current_scene = null
	get_tree().root.size = SCREEN
	hand = WfResponseHand.new(get_viewport())
	await drawn
	var wanted := PARTS_IN_TURN.map(func(part): return part[0])
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--only="):
			wanted = [argument.trim_prefix("--only=")]
	for part in PARTS_IN_TURN:
		if part[0] in wanted:
			await load(part[1]).new(self).run(part[0])
	print("WF_GODOT_SMOOTH ", JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails,
		"notes": {"pictures_per_s": roundi(1.0 / seconds_per_picture), "steps_per_s": Engine.physics_ticks_per_second, "rows": rows}}))
	get_tree().quit(0 if fails.is_empty() else 1)

func measure(row: String, _device: String, view: WfResponseView, motion: String, controls: Array, hold_s: float, rest_s: float, _is_due := func(): return true) -> void:
	_watched = {"figure": func(): return view._against_the_scenery(view.figure), "camera": func(): return view._against_the_scenery(get_viewport().get_camera_3d())}
	hand.press(controls)
	await wait(hold_s - STEADY_S)
	await watch_for(STEADY_S)
	hand.release()
	for what in _watched if motion != "look" else ["camera"]:
		keep(row, what, _steps_between(what, motion == "look"))
	await wait(rest_s)
	fails.append_array(hand.complaints.map(func(complaint): return "%s: %s" % [row, complaint]))
	hand.complaints.clear()

func watch(what: Dictionary) -> void:
	_watched = what

func watch_for(seconds: float) -> void:
	_seen_places = []
	for picture in ceili(seconds / seconds_per_picture):
		await drawn
		var places := {}
		for what in _watched:
			places[what] = (_watched[what] as Callable).call()
		_seen_places.append(places)

func places_of(what: String) -> Array:
	return _seen_places.map(func(places): return places[what])

func _steps_between(what: String, turns: bool) -> PackedFloat64Array:
	var places := places_of(what)
	var steps := PackedFloat64Array()
	for i in range(1, places.size()):
		var was: Transform3D = places[i - 1]
		var place: Transform3D = places[i]
		steps.append(_angle_between(was.basis.orthonormalized(), place.basis.orthonormalized()) if turns else was.origin.distance_to(place.origin))
	return steps

static func _angle_between(a: Basis, b: Basis) -> float:
	return 2.0 * asin(minf(1.0, sqrt(((a.x - b.x).length_squared() + (a.y - b.y).length_squared() + (a.z - b.z).length_squared()) / 8.0)))

func keep_turning(row: String, what: String) -> void:
	keep(row, what, _steps_between(what, true))

func keep_moving_along(row: String, what: String) -> void:
	keep(row, what, _steps_between(what, false))

func keep(row: String, what: String, steps: PackedFloat64Array) -> void:
	var usual := 0.0
	for step in steps:
		usual += step / steps.size()
	var farthest_off := 0.0
	for step in steps:
		farthest_off = maxf(farthest_off, absf(step - usual))
	var uneven := farthest_off / usual if usual > 0.0 else INF
	rows["%s | %s" % [row, what]] = {"per_s": snappedf(usual / seconds_per_picture, 0.001), "uneven_percent": snappedf(uneven * 100.0, 0.1)}
	if uneven > UNEVEN_AT_MOST:
		fails.append("%s, %s: a picture is %.0f %% off the usual distance" % [row, what, uneven * 100.0])

## A jump of place: no picture may show anything on the way from one place to the other.
func keep_a_jump(row: String, what: String, from: Vector3, to: Vector3, near_m: float) -> void:
	var between := 0
	for place: Transform3D in places_of(what):
		if place.origin.distance_to(from) > near_m and place.origin.distance_to(to) > near_m:
			between += 1
	rows["%s | %s" % [row, what]] = {"pictures_on_the_way": between}
	if between > 0:
		fails.append("%s, %s: %d pictures on the way" % [row, what, between])
