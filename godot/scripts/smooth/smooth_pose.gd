class_name WfSmoothPose
extends RefCounted
## One thing that physics moves, drawn between its last two steps (docs/SMOOTH_PICTURE.md). A jump of place is shown at once, never drawn across.

const FASTEST_M_S := 60.0
const JUMPS_FROM_M := 0.25
const TURNS_AT_ONCE_RAD := 0.25

var before := Transform3D.IDENTITY
var now := Transform3D.IDENTITY
var taken_in_step := -1

func take(pose: Transform3D, step_s: float) -> void:
	before = now if _goes_on_to(pose, step_s) else pose
	now = pose
	taken_in_step = Engine.get_physics_frames()

func jump() -> void:
	taken_in_step = -1

## Where it is drawn now. What something moved since the last step is drawn where it really is.
func drawn(live: Transform3D) -> Transform3D:
	if taken_in_step < 0 or live != now:
		return live
	return between(share_of_the_step(taken_in_step))

func between(share: float) -> Transform3D:
	return now if share >= 1.0 or before == now else before.interpolate_with(now, share)

func _goes_on_to(pose: Transform3D, step_s: float) -> bool:
	return taken_in_step == Engine.get_physics_frames() - 1 \
		and now.origin.distance_to(pose.origin) <= maxf(JUMPS_FROM_M, FASTEST_M_S * step_s) \
		and turn_between(now.basis, pose.basis) <= TURNS_AT_ONCE_RAD

static func turn_between(from: Basis, to: Basis) -> float:
	var agreement := from.x.dot(to.x) + from.y.dot(to.y) + from.z.dot(to.z)
	return acos(clampf((agreement - 1.0) * 0.5, -1.0, 1.0))

## How far the picture is from the step before last (0) to the last one (1). A step that did not move the thing (a pause) leaves it where it is.
static func share_of_the_step(taken_in: int) -> float:
	return Engine.get_physics_interpolation_fraction() if Engine.get_physics_frames() - taken_in <= 1 else 1.0
