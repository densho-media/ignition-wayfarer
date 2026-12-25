class_name WfHandReach
extends SkeletonModifier3D
## Leads the hands of a rail clip onto a rail that bends: the clip was made on a straight one along its +Z, so each hand moves by the
## difference between the two rails where it grips.

const SIDES := ["l", "r"]
const ARM_STRETCH := 0.995

var bend := Callable()
var share := 0.0

func _process_modification_with_delta(_dt: float) -> void:
	var skeleton := get_skeleton()
	if skeleton == null or share <= 0.0 or not bend.is_valid():
		return
	for side in SIDES:
		var hand := skeleton.find_bone("hand_" + side)
		var pose := skeleton.get_bone_global_pose(hand)
		var led: Transform3D = bend.call(skeleton.global_transform * pose)
		_reach(skeleton, side, pose.interpolate_with(skeleton.global_transform.affine_inverse() * led, share))

func _reach(skeleton: Skeleton3D, side: String, target: Transform3D) -> void:
	var upper := skeleton.find_bone("upperarm_" + side)
	var lower := skeleton.find_bone("lowerarm_" + side)
	var hand := skeleton.find_bone("hand_" + side)
	var shoulder := skeleton.get_bone_global_pose(upper).origin
	var elbow := skeleton.get_bone_global_pose(lower).origin
	var wrist := skeleton.get_bone_global_pose(hand).origin
	var upper_m := shoulder.distance_to(elbow)
	var lower_m := elbow.distance_to(wrist)
	var reach := target.origin - shoulder
	var distance := clampf(reach.length(), absf(upper_m - lower_m) + 0.01, (upper_m + lower_m) * ARM_STRETCH)
	var along := reach.normalized()
	var aside := elbow - (shoulder + wrist) * 0.5
	aside = (aside - along * aside.dot(along)).normalized()
	var cosine := clampf((upper_m * upper_m + distance * distance - lower_m * lower_m) / (2.0 * upper_m * distance), -1.0, 1.0)
	_aim(skeleton, upper, elbow - shoulder, (along * cosine + aside * sqrt(1.0 - cosine * cosine)) * upper_m)
	var bent_elbow := skeleton.get_bone_global_pose(lower).origin
	_aim(skeleton, lower, skeleton.get_bone_global_pose(hand).origin - bent_elbow, shoulder + along * distance - bent_elbow)
	skeleton.set_bone_global_pose(hand, Transform3D(target.basis.orthonormalized() * Basis.from_scale(skeleton.get_bone_global_pose(hand).basis.get_scale()),
		skeleton.get_bone_global_pose(hand).origin))

func _aim(skeleton: Skeleton3D, bone: int, from: Vector3, to: Vector3) -> void:
	if from.length() < 1e-5 or to.length() < 1e-5:
		return
	var pose := skeleton.get_bone_global_pose(bone)
	skeleton.set_bone_global_pose(bone, Transform3D(Basis(Quaternion(from.normalized(), to.normalized())) * pose.basis, pose.origin))
