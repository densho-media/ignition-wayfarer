class_name WfResponseHelm
extends RefCounted
## At the helm under way to Mars, with the controls in the visitor's hand: turn the bow, look round. The sky turns past the drawn ship.

const DESTINATION := "MARS"
const SKY_M := 1.0e6
const LOOK_PX := 3.0
const TAP_S := 0.05
const TAP_TURN_S := 12.0
const AT_REST_S := 3.0
const LONGEST_WAY_OUT_S := 120.0

var _check: WfResponseCheck
var _helm: Node3D
var _voyage: WfVoyage
var _view: WfResponseView
var _under_way := {}

func _init(check: WfResponseCheck) -> void:
	_check = check

func run(_part: String) -> void:
	WfSession.fly("voyage")
	_helm = await _check.open("res://scenes/helm.tscn", func(scene): return scene.voyage_helm != null)
	if _helm == null or not await _leave_the_yard():
		return
	_view = WfResponseView.new(func(): return Transform3D(_helm.solar.ecliptic_to_godot().orthonormalized(), _helm.cam.global_position), _helm.ship)
	_view.upward = func(): return Vector3.BACK
	var sky: Array[Vector3] = []
	for toward in [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN, Vector3.FORWARD, Vector3.BACK]:
		for beside in [Vector3.ZERO, Vector3(0.5, 0.3, 0.4), Vector3(-0.4, 0.5, -0.3)]:
			sky.append((toward + beside).normalized() * SKY_M)
	_view.fix_far_points(sky)
	var H := WfResponseHand
	await _by_hand("Helm, turn the bow", ["keys", [H.key("helm.yaw_left")]], "turn", TAP_S, TAP_TURN_S)
	await _by_hand("Helm, turn the bow", ["gamepad", [H.pad_stick("left", Vector2.LEFT)]], "turn", 3.0, 4.0)
	await _by_hand("Helm, turn the bow", ["touch", [H.thumb("left", Vector2.LEFT)]], "turn", 3.0, 4.0)
	await _by_hand("Helm, look round", ["mouse", [H.mouse_drag(Vector2(LOOK_PX, 0))]], "look", 0.6, 2.0)
	await _by_hand("Helm, look round", ["gamepad", [H.pad_stick("right", Vector2.RIGHT)]], "look", 0.6, 2.0)
	await _by_hand("Helm, look round", ["touch", [H.finger_drag(Vector2(LOOK_PX, 0))]], "look", 0.6, 2.0)
	_view = null

func _leave_the_yard() -> bool:
	_voyage = WfSession.flight
	WfInput.suggest_missing("helm")
	WfInput.trigger("helm.go")
	await _check.wait(0.2)
	_helm.voyage_helm.desk.choose(DESTINATION)
	_helm.voyage_helm.desk._go.pressed.emit()
	await _check.wait(0.2)
	_voyage.warp_i = 4
	for picture in ceili(LONGEST_WAY_OUT_S / _check.seconds_per_picture):
		if _voyage.phase == "BURN":
			break
		await _check.drawn
	if _voyage.phase != "BURN":
		_check.fails.append("the ship did not leave the yard (%s)" % _voyage.phase)
		return false
	_helm.voyage_helm.thumbs.take_the_controls()
	await _check.wait(AT_REST_S)
	_under_way = _voyage.save()
	return true

func _by_hand(row: String, by: Array, motion: String, hold_s: float, rest_s: float) -> void:
	WfInput.set_device({"touch": "touch", "gamepad": "joypad"}.get(by[0], "keyboard"))
	_voyage.restore(_under_way)
	_helm.voyage_helm.thumbs.take_the_controls()
	await _check.wait(AT_REST_S)
	await _check.measure(row, by[0], _view, motion, by[1], hold_s, rest_s, _has_just_missed_a_second)

## The ship takes an order at the next whole second of its clock, so the longest wait follows right after one.
func _has_just_missed_a_second() -> bool:
	return fposmod(_voyage.met, WfVoyage.COMMAND_GRID_S) < WfVoyage.COMMAND_GRID_S / 20.0
