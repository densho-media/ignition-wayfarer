class_name WfResponseOutside
extends RefCounted
## Outside, thirty metres above the hull: the astronaut and the drone fly forward, turn and look round, with easy flight as a visitor has it.

const SETTLED_S := 6.0
const AT_REST_S := 3.0
const ABOVE_THE_HULL_M := 30.0
const LOOK_PX := 3.0

var _check: WfResponseCheck
var _ops: Node3D
var _view: WfResponseView
var _flies := ""

func _init(check: WfResponseCheck) -> void:
	_check = check

func run(part: String) -> void:
	_ops = await _check.open("res://scenes/eva_ops.tscn", func(scene): return scene.cam != null)
	if _ops == null:
		return
	WfInput.suggest_missing("exterior")
	_ops.opening.skip()
	_ops.hud.begin()
	await _check.wait(SETTLED_S)
	if part == "drone":
		await _take_the_drone()
		await _all_controls("Drone", "drone")
	else:
		await _all_controls("Spacewalk", "suit")
	_view = null

func _take_the_drone() -> void:
	_ops.start_free(false)
	await _check.wait(SETTLED_S)
	_ops.undock()
	_ops.dops.set_mode(WfDroneOps.Mode.MANUAL)
	_ops.drone_ctl.mode = WfEvaControl.Mode.ASSIST
	_ops.active = "drone"

func _all_controls(who: String, flies: String) -> void:
	_flies = flies
	_view = WfResponseView.new(_ops.get_global_transform_interpolated, _ops.suit_vis if flies == "suit" else _ops.drone_vis)
	_view.upward = func(): return _ops.world.rail_up
	_view.lights = func(): return _ops.smooth.picture_of(_ops.get(_flies)).get_node("ThrusterJets").shown.duplicate()
	var H := WfResponseHand
	for fly in [["keys", [H.key("evaops.fwd")]], ["gamepad", [H.pad_stick("left", Vector2.UP)]], ["touch", [H.thumb("left", Vector2.UP)]]]:
		await _in_the_open("%s, fly" % who, fly, "way", 4.0, 5.0)
	for turn in [["keys", [H.key("evaops.yaw_right")]], ["gamepad", [H.pad_stick("right", Vector2.RIGHT)]], ["touch", [H.thumb("right", Vector2.RIGHT)]]]:
		await _in_the_open("%s, turn the view" % who, turn, "look", 1.0, 2.0)
	await _in_the_open("%s, look round" % who, ["mouse", [H.mouse_drag(Vector2(LOOK_PX, 0))]], "look", 0.6, 2.0)

func _in_the_open(row: String, by: Array, motion: String, hold_s: float, rest_s: float) -> void:
	WfInput.set_device({"touch": "touch", "gamepad": "joypad"}.get(by[0], "keyboard"))
	_ops.backpack.tank.training_reset()
	_ops.reserve.training_reset()
	_ops.drone_gas.training_reset()
	var up: Vector3 = _ops.world.rail_up
	var attitude := Basis(up.cross(Vector3.RIGHT).normalized(), up, Vector3.RIGHT)
	if _flies == "suit":
		_ops.let_go_for_flight()
		_ops.suit_ctl.face(attitude)
	else:
		attitude = attitude.rotated(up, PI)
		_ops.drone_ctl.face(attitude)
	_ops._set_body(_ops.get(_flies), Transform3D(attitude, _ops.world.hatch + up * ABOVE_THE_HULL_M), Vector3.ZERO, Vector3.ZERO)
	_ops.stick_view.take_over(Vector3.RIGHT, up, WfEvaEye.BEHIND_PITCH_RAD)
	_ops.eye.start_afresh()
	_ops.cam_yaw = 0.0
	_ops.cam_pitch = WfEvaEye.BEHIND_PITCH_RAD
	await _check.wait(AT_REST_S)
	_view.look_around(_surface_toward)
	await _check.measure(row, by[0], _view, motion, by[1], hold_s, rest_s)

func _surface_toward(eye: Vector3, far: Vector3) -> Vector3:
	var met: Dictionary = _ops.ray(eye, far)
	return met["position"] if not met.is_empty() else far
