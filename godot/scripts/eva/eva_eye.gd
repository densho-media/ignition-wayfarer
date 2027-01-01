class_name WfEvaEye
extends RefCounted
## The spacewalk's third person camera: it follows what the picture stands on (the body, the rail, the way of a flight, the turn stick) and
## passes from one to the next without turning what the visitor sees. Display only.

const BEHIND_PITCH_RAD := -0.2
const RIGHTS_ITSELF_S := 1.0
const FOLLOWS_THE_WAY_PER_S := 1.6
const GIVES_ROOM_PER_S := 3.0
const STEPS_BACK_PER_S := 2.5
const LEFT_BEHIND_S2 := 0.9
const LEFT_BEHIND_MAX_M := 0.8

var ops
var axes := Basis.IDENTITY           # the frame the picture stands in, as drawn
var stands_on := ""                  # "" after a fresh start: nothing to pass on
var reach_m := 0.0
var stands_off_m := 0.0
var left_behind_m := 0.0
var _left_axes := Basis.IDENTITY
var _righted := 1.0
var _calm := WfWebPage.reduced_motion()

func _init(o) -> void:
	ops = o

func start_afresh() -> void:
	stands_on = ""
	reach_m = 0.0
	stands_off_m = 0.0
	left_behind_m = 0.0

## The frame to draw in now. A change of what the picture stands on keeps the direction of sight; only the horizon rights itself.
func follow(what: String, frame: Basis, dt: float) -> Basis:
	if stands_on == "" or what == "stick":
		axes = frame
		_righted = 1.0
	elif what != stands_on:
		if what == "way":
			ops.cam_yaw = 0.0
			ops.cam_pitch = BEHIND_PITCH_RAD
		else:
			_keep_the_sight(frame)
		_left_axes = _frame_of_the_picture()
		axes = _left_axes
		_righted = 0.0
	stands_on = what
	if what == "way":
		axes = axes.orthonormalized().slerp(frame, 1.0 - exp(-FOLLOWS_THE_WAY_PER_S * dt)).orthonormalized()
	else:
		_righted = minf(1.0, _righted + dt / RIGHTS_ITSELF_S)
		axes = frame if _righted >= 1.0 else _left_axes.slerp(frame, smoothstep(0.0, 1.0, _righted)).orthonormalized()
	return axes

func look_toward(sight: Vector3, frame: Basis) -> void:
	var local := frame.orthonormalized().transposed() * sight.normalized()
	ops.cam_yaw = atan2(local.x, local.z)
	ops.cam_pitch = clampf(asin(clampf(local.y, -1.0, 1.0)), -1.4, 1.4)

func _keep_the_sight(frame: Basis) -> void:
	look_toward(-ops.cam.global_transform.basis.orthonormalized().z, frame)

func _frame_of_the_picture() -> Basis:
	return (ops.cam.global_transform.basis.orthonormalized() * turned(ops.cam_yaw, ops.cam_pitch).transposed()).orthonormalized()

static func turned(yaw: float, pitch: float) -> Basis:
	return Basis(Vector3.UP, yaw + PI) * Basis(Vector3.RIGHT, pitch)

## Thrust along the sight leaves the camera a little behind, braking brings it nearer: the push is seen as well as its jets.
func gives_way(dt: float) -> float:
	left_behind_m = lerpf(left_behind_m, _pushed_back_m(), 1.0 - exp(-STEPS_BACK_PER_S * dt))
	return left_behind_m

func _pushed_back_m() -> float:
	var flies: WfEvaBody = ops.suit if ops.active == "suit" or ops.docked else ops.drone
	if _calm or flies.held or flies.standing:
		return 0.0
	var push_m_s2: Vector3 = flies.global_basis.orthonormalized() * flies.delivered_f / flies.mass
	return clampf(push_m_s2.dot(-ops.cam.global_basis.z.normalized()) * LEFT_BEHIND_S2, -LEFT_BEHIND_MAX_M, LEFT_BEHIND_MAX_M)

func stand_off(wanted_m: float, dt: float) -> float:
	stands_off_m = wanted_m if stands_off_m <= 0.0 else lerpf(stands_off_m, wanted_m, 1.0 - exp(-STEPS_BACK_PER_S * dt))
	return stands_off_m

## The camera comes nearer at once where something stands behind it and goes back gently.
func reach(free_m: float, dt: float) -> float:
	reach_m = free_m if reach_m <= 0.0 or free_m < reach_m else lerpf(reach_m, free_m, 1.0 - exp(-GIVES_ROOM_PER_S * dt))
	return reach_m
