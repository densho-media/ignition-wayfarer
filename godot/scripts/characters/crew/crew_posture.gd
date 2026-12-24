class_name WfCrewPosture
extends SkeletonModifier3D
## Corrects the playing clip before the limbs react to anything: the drift clip becomes the measured neutral body posture
## (WfCrewAnatomy.NEUTRAL_POSTURE), and ankles, hips and forearms of every clip stay inside the measured human ranges.

const SETTLE_S := 0.8
const HIP_DEG := 7.0
const KNEE_DEG := 7.0
const ARM_OUT_DEG := 14.0
const ARM_BACK_DEG := 2.3
const ELBOW_DEG := -7.0
const EASE_DEG := 8.0                                       # a joint slows down over the last degrees of its range

var anatomy: WfCrewAnatomy = null
var wanted := false
var _weight := 0.0

func _process_modification_with_delta(dt: float) -> void:
	if anatomy == null:
		return
	_weight = move_toward(_weight, 1.0 if wanted else 0.0, dt / SETTLE_S)
	if _weight > 0.0:
		_to_neutral(smoothstep(0.0, 1.0, _weight))
	_keep_in_range()

func _to_neutral(w: float) -> void:
	var side_axis := anatomy.turned("pelvis").x
	var ahead := anatomy.turned("spine_03").z
	for s in ["l", "r"]:
		var out := WfCrewAnatomy.outward(s)
		_turn("thigh_" + s, side_axis, -HIP_DEG * w)
		_turn("calf_" + s, side_axis, KNEE_DEG * w)
		_turn("upperarm_" + s, ahead, ARM_OUT_DEG * out * w)
		_turn("upperarm_" + s, side_axis, ARM_BACK_DEG * w)
		var hinge := (anatomy.pose("upperarm_" + s).basis.orthonormalized() * (anatomy.elbow_axis[s] as Vector3)).normalized()
		_turn("lowerarm_" + s, hinge, ELBOW_DEG * w)

func _keep_in_range() -> void:
	var now := anatomy.angles()
	for s in ["l", "r"]:
		_turn("thigh_" + s, anatomy.turned("pelvis").x, _beyond_ease(now["hip_flex_" + s]))
		_turn("foot_" + s, anatomy.turned("calf_" + s).x, _beyond_ease(now["ankle_" + s]))
		var wrist := anatomy.pose("hand_" + s).origin - anatomy.pose("lowerarm_" + s).origin
		_turn("hand_" + s, wrist.normalized(), _beyond_ease(now["forearm_turn_" + s]) * WfCrewAnatomy.outward(s))

## Degrees to take back so that an angle eases into the end of its range instead of passing it.
static func _beyond_ease(entry: Array) -> float:
	var over_top := float(entry[0]) - (float(entry[2]) - EASE_DEG)
	var over_bottom := (float(entry[1]) + EASE_DEG) - float(entry[0])
	return maxf(0.0, over_top - _eased(over_top)) - maxf(0.0, over_bottom - _eased(over_bottom))

static func _eased(over: float) -> float:
	return EASE_DEG * (1.0 - exp(-maxf(over, 0.0) / EASE_DEG))

func _turn(bone: String, axis: Vector3, deg: float) -> void:
	if deg == 0.0:
		return
	var sk := get_skeleton()
	var i := sk.find_bone(bone)
	var at := sk.get_bone_global_pose(i)
	sk.set_bone_global_pose(i, Transform3D(Basis(axis.normalized(), deg_to_rad(deg)) * at.basis, at.origin))
