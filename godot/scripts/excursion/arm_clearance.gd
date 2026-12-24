class_name WfArmClearance
extends SkeletonModifier3D
## Turns each upper arm in where a wall or a shelf leaves the swinging arm too little room beside the walking body (docs/LOCOMOTION.md
## "Body"), and holds the forward swing back in front of one. It runs after the clips; the rooms are free widths from the body's middle.

const HAND_WIDTH_M := 0.11
const TURN_IN_RATE := 60.0
const RELAX_RATE := 12.0
const ACROSS_THE_BODY_M := -0.05
const ARMS := [["upperarm_l", "lowerarm_l", "hand_l", 1.0], ["upperarm_r", "lowerarm_r", "hand_r", -1.0]]

var room_m := [INF, INF]
var room_ahead_m := INF
var turned_rad := [0.0, 0.0]
var held_back_rad := [0.0, 0.0]
var _posed := {}

func _process_modification_with_delta(delta: float) -> void:
	var skeleton := get_skeleton()
	if skeleton == null:
		return
	for i in ARMS.size():
		if skeleton.find_bone(ARMS[i][0]) < 0:
			continue
		var outward: Vector3 = Vector3.RIGHT * float(ARMS[i][3])
		held_back_rad[i] = _eased(held_back_rad[i], _turn_wanted(skeleton, ARMS[i], Vector3.BACK, room_ahead_m), delta)
		_turn(skeleton, ARMS[i][0], Vector3.RIGHT, held_back_rad[i])
		turned_rad[i] = _eased(turned_rad[i], _turn_wanted(skeleton, ARMS[i], outward, room_m[i]), delta)
		_turn(skeleton, ARMS[i][0], Vector3.FORWARD * float(ARMS[i][3]), turned_rad[i])
	_remember_arms(skeleton)

static func _eased(now: float, wanted: float, delta: float) -> float:
	return lerpf(now, wanted, 1.0 - exp(-delta * (TURN_IN_RATE if wanted > now else RELAX_RATE)))

func _turn_wanted(skeleton: Skeleton3D, arm: Array, toward: Vector3, room: float) -> float:
	var shoulder := skeleton.get_bone_global_pose(skeleton.find_bone(arm[0])).origin
	var turn := 0.0
	for joint in arm.slice(1, 3):
		var tip := skeleton.get_bone_global_pose(skeleton.find_bone(joint)).origin
		turn = maxf(turn, _turn_to_fit(tip - shoulder, toward, room - HAND_WIDTH_M - shoulder.dot(toward)))
	return turn

static func _turn(skeleton: Skeleton3D, bone: String, axis: Vector3, angle: float) -> void:
	if angle < 1e-3:
		return
	var upper := skeleton.find_bone(bone)
	var pose := skeleton.get_bone_global_pose(upper)
	skeleton.set_bone_global_pose(upper, Transform3D(Basis(axis, angle) * pose.basis, pose.origin))

## The turn that brings a joint of the arm within `widest` of the shoulder, at most ACROSS_THE_BODY_M inward of hanging straight.
static func _turn_to_fit(reach: Vector3, outward: Vector3, widest: float) -> float:
	var across := reach.dot(outward)
	var length := Vector2(across, reach.y).length()
	var limit := maxf(widest, ACROSS_THE_BODY_M)
	if across <= limit or length < 0.05:
		return 0.0
	return asin(clampf(across / length, -1.0, 1.0)) - asin(clampf(limit / length, -1.0, 1.0))

## Where a joint of the figure stands with the arms turned in (skeleton space).
func posed(bone: String) -> Vector3:
	var skeleton := get_skeleton()
	return _posed.get(bone, skeleton.get_bone_global_pose(skeleton.find_bone(bone)).origin)

func _remember_arms(skeleton: Skeleton3D) -> void:
	for arm in ARMS:
		for part in arm.slice(0, 3):
			_posed[part] = skeleton.get_bone_global_pose(skeleton.find_bone(part)).origin
