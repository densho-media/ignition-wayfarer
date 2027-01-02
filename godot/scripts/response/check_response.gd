class_name WfResponseCheck
extends Node
## Measures how long the picture takes to answer a press (docs/RESPONSE.md). Prints one WF_GODOT_RESPONSE line and quits.

signal drawn(carried_a_step: bool)

const SCREEN := Vector2i(1280, 720)
const LONGEST_OPENING_S := 120.0
const CALM_S := 1.5
const PARTS := {"walk": "walk", "weightless": "walk", "spacewalk": "outside", "drone": "outside", "helm": "helm"}

var hand: WfResponseHand
var fails := []
var rows := {}
var seconds_per_picture := 0.0
var _takes_a_picture := Callable()
var _pictures: Array[Dictionary] = []
var _steps_seen := 0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = 1 << 20
	if get_parent() == get_tree().root and get_tree().current_scene == self:
		_outlive_the_scenes.call_deferred()

func _outlive_the_scenes() -> void:
	get_tree().current_scene = null
	get_tree().root.size = SCREEN
	hand = WfResponseHand.new(get_viewport())
	var wanted := "walk"
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--only="):
			wanted = argument.trim_prefix("--only=")
	await drawn
	await load("res://scripts/response/response_%s.gd" % PARTS[wanted]).new(self).run(wanted)
	print("WF_GODOT_RESPONSE ", JSON.stringify({"result": "PASS" if fails.is_empty() else "FAIL", "fails": fails,
		"notes": {"part": wanted, "pictures_per_s": roundi(1.0 / seconds_per_picture),
			"steps_per_s": Engine.physics_ticks_per_second, "rows": rows}}))
	get_tree().quit(0 if fails.is_empty() else 1)

func _process(dt: float) -> void:
	seconds_per_picture = dt
	_after_the_picture.call_deferred(Engine.get_physics_frames() != _steps_seen)
	_steps_seen = Engine.get_physics_frames()

func _after_the_picture(carried_a_step: bool) -> void:
	if _takes_a_picture.is_valid():
		var picture: Dictionary = _takes_a_picture.call()
		picture["step"] = Engine.get_physics_frames()
		_pictures.append(picture)
	if hand != null:
		hand.keep_moving()
	drawn.emit(carried_a_step)

func wait(seconds: float) -> void:
	for picture in ceili(seconds / seconds_per_picture):
		await drawn

func open(scene_path: String, is_ready: Callable) -> Node:
	get_tree().change_scene_to_file(scene_path)
	for picture in ceili(LONGEST_OPENING_S / seconds_per_picture):
		await drawn
		var scene := get_tree().current_scene
		if scene != null and scene.scene_file_path == scene_path and scene.is_node_ready() and is_ready.call(scene):
			return scene
	fails.append("%s did not open" % scene_path)
	return null

## One press by one device, watched from a calm moment before it until everything has come to rest.
func measure(row: String, device: String, view: WfResponseView, motion: String, controls: Array, hold_s: float, rest_s: float, is_due := func(): return true) -> void:
	_pictures = []
	_takes_a_picture = view.take
	await wait(CALM_S)
	while not (await drawn and is_due.call()):
		pass
	var pressed_at := _pictures.size() - 1
	hand.press(controls)
	await wait(hold_s)
	var released_at := _pictures.size() - 1
	hand.release()
	await wait(rest_s)
	_takes_a_picture = Callable()
	fails.append_array(hand.complaints.map(func(what): return "%s by %s: %s" % [row, device, what]))
	hand.complaints.clear()
	var times := WfResponseTimes.new(_pictures, pressed_at, released_at, seconds_per_picture)
	rows["%s | %s" % [row, device]] = times.of(motion)
