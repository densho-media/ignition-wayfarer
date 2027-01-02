class_name WfResponseWalk
extends RefCounted
## On ring A's deck (walk, run, turn, jump, look) and weightless in the trunk (push off, catch a rail).

const SETTLED_S := 3.0
const AT_REST_S := 3.0
const STEEPEST_LOOK_RAD := 1.45
const TURNED_S := 2.0
const WALK_PUSH := 0.6
const LOOK_PX := 3.0
const FLOAT_PAST := Vector3(73.4, 0, 0)
const FREE_WAY_M := 0.6
const START_SHARE := 0.3
const AHEAD_SHARE := 0.1
const TAP_S := 0.05
const TURN_TAP_S := 0.15

var _check: WfResponseCheck
var _walk: WfExcursion
var _view: WfResponseView
var _stand_place := Vector3.ZERO
var _stand_heading := Vector3.FORWARD

func _init(check: WfResponseCheck) -> void:
	_check = check

func run(part: String) -> void:
	_walk = await _check.open("res://scenes/excursion.tscn", func(scene): return scene.actor != null and scene.move == "WALK")
	if _walk == null:
		return
	WfInput.suggest_missing("interior")
	await _check.wait(SETTLED_S)
	_view = WfResponseView.new(_walk.view_root.get_global_transform_interpolated, _walk.body_vis)
	_view.upward = func(): return _walk.loco.deck_up() if _walk.move == "WALK" else Vector3.UP
	if part == "walk":
		await _everything_on_the_deck()
	else:
		for push in [["keys", "key"], ["gamepad", "pad_button"], ["touch", "finger_on"]]:
			await _in_the_trunk(push[0], func(action): return {"kind": push[1], "action": action})
	_view = null

func _everything_on_the_deck() -> void:
	_choose_a_corridor()
	var H := WfResponseHand
	for walk in [["keys", [H.key("player.move_forward")]], ["gamepad", [H.pad_stick("left", Vector2.UP)]], ["touch", [H.thumb("left", Vector2.UP, WALK_PUSH)]]]:
		await _on_the_deck("Walk", walk, "way", 1.5, 1.5)
	for run in [["keys", [H.key("exc.run"), H.key("player.move_forward")]], ["gamepad", [H.pad_button("exc.run"), H.pad_stick("left", Vector2.UP)]], ["touch", [H.thumb("left", Vector2.UP)]]]:
		await _on_the_deck("Run", run, "way", 2.0, 2.0)
	for turn in [["keys", [H.key("player.move_right")]], ["gamepad", [H.pad_stick("left", Vector2.RIGHT)]], ["touch", [H.thumb("left", Vector2.RIGHT, WALK_PUSH)]]]:
		await _on_the_deck("Turn round", turn, "turn", TURN_TAP_S, 1.5)
	for jump in [["keys", [H.key("exc.jump")]], ["gamepad", [H.pad_button("exc.jump")]], ["touch", [H.finger_on("exc.jump")]]]:
		await _on_the_deck("Jump", jump, "rise", TAP_S, 2.5)
	for look in [["mouse", [H.mouse_drag(Vector2(LOOK_PX, 0))]], ["gamepad", [H.pad_stick("right", Vector2.RIGHT)]], ["touch", [H.finger_drag(Vector2(LOOK_PX, 0))]]]:
		await _on_the_deck("Look round", look, "look", 0.6, 1.0)

## The longest corridor of ring A, a third of the way in, facing along it.
func _choose_a_corridor() -> void:
	var circuit: Dictionary = _walk.stages["circuit"]["RING_A"]
	var turns := func(segment): return float(segment["t_rad"][1]) - float(segment["t_rad"][0])
	var corridor: Dictionary = circuit["segments"].reduce(func(longest, segment): return segment if turns.call(segment) > turns.call(longest) else longest)
	var deck_at := func(share: float) -> Vector3:
		var angle := lerpf(corridor["t_rad"][0], corridor["t_rad"][1], share)
		var nearest := INF
		var found := Vector3.ZERO
		for point in circuit["circuit_m"]:
			var place := WfLine.g(point)
			var off := absf(angle_difference(atan2(place.y, -place.z) - float(circuit["phase_rad"]), angle))
			if off < nearest:
				nearest = off
				found = place
		return found
	var start: Vector3 = deck_at.call(START_SHARE)
	_stand_place = _walk._feet_on(start)
	var up := -Vector3(0, start.y, start.z).normalized()
	_stand_heading = (deck_at.call(START_SHARE + AHEAD_SHARE) - start).slide(up).normalized()

func _on_the_deck(row: String, by: Array, motion: String, hold_s: float, rest_s: float) -> void:
	_speak_to(by[0])
	_walk._stand_at(_stand_place)
	_walk._last_pos = Vector3.ZERO
	_walk.loco.heading = _stand_heading
	_look_along(_stand_heading)
	_walk.pitch = WfExcursion.STANDING_VIEW_PITCH
	_walk.follow_cam.restart()
	await _check.wait(AT_REST_S)
	_view.look_around(_surface_toward)
	await _check.measure(row, by[0], _view, motion, by[1], hold_s, rest_s)

func _in_the_trunk(device: String, control: Callable) -> void:
	_speak_to(device)
	_walk.actor.release()
	var rail: WfLine = _walk.lines["BOARD"]
	_walk.enter_line("BOARD", rail.nearest_s(FLOAT_PAST) + FREE_WAY_M)
	await _check.wait(SETTLED_S)
	_look_along(-rail.tangent(_walk.ls))
	await _check.wait(TURNED_S)
	_view.look_around(_surface_toward)
	await _check.measure("Push off, weightless", device, _view, "way", [control.call("exc.jump")], TAP_S, 0.5)
	if _walk.move != "FLOAT":
		_check.fails.append("nobody floats after the push by %s (%s)" % [device, _walk.move])
		return
	_view.look_around(_surface_toward)
	await _check.measure("Catch a rail, weightless", device, _view, "halt", [control.call("exc.use")], TAP_S, 1.5)
	if _walk.actor.grip == null or _check.rows["Catch a rail, weightless | %s" % device]["stop"]["ms"] < 0:
		_check.fails.append("no hand holds the rail after the catch by %s (%s)" % [device, _walk.refusal])

func _look_along(direction: Vector3) -> void:
	var view := _walk._look_along(direction)
	_walk.yaw = view.x
	_walk.pitch = clampf(view.y, -STEEPEST_LOOK_RAD, STEEPEST_LOOK_RAD)

func _speak_to(device: String) -> void:
	WfInput.set_device({"touch": "touch", "gamepad": "joypad"}.get(device, "keyboard"))

func _surface_toward(eye: Vector3, far: Vector3) -> Vector3:
	var ray := PhysicsRayQueryParameters3D.create(eye, far)
	ray.exclude = [_walk.actor.get_rid()]
	var met := _walk.get_world_3d().direct_space_state.intersect_ray(ray)
	return met["position"] if not met.is_empty() else far
