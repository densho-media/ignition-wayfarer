class_name WfCrewAnatomy
extends RefCounted
## Joint angles of a crew figure's pose and the measured human ranges they are held to (docs/CHARACTERS.md "Trainee and engineer").
## Angles are degrees from the rest pose's anatomical neutral, in the model's axes: +Y up, +Z front, the left side at +X.

## Unsuited adult ranges, the wider of the isolated and the functional trial of NASA/TP-2010-216122, tables 3 to 9.
const HIP_FLEX := Vector2(-45.0, 165.0)
const HIP_ABDUCT := Vector2(-21.0, 63.0)
const KNEE_FLEX := Vector2(0.0, 140.0)
const ANKLE_FLEX := Vector2(-51.0, 35.0)
const ELBOW_FLEX := Vector2(0.0, 148.0)
const WRIST_FLEX := Vector2(-85.0, 62.0)
const WRIST_DEVIATE := Vector2(-32.0, 25.0)
const TORSO_TWIST := Vector2(-57.0, 47.0)
const TORSO_LEAN := Vector2(-46.0, 43.0)
## The same report's forearm turn (61 in, 35 out) holds the upper arm still; an arm that is free to turn reaches further.
const FOREARM_TURN := Vector2(-90.0, 90.0)                  # ESTIMATE
const NECK_TURN_DEG := 80.0                                 # ESTIMATE
const NECK_TILT_DEG := 60.0                                 # ESTIMATE
## How far the arm lifts from hanging, by the direction it lifts in: 0 ahead, 90 to its own side, 180 behind, -90 across the body.
## Ahead 166, sideways 154, behind 70 and across 43 are measured; the horizontal arm sweeps from 46 across to 133 behind. The rest is
## interpolated.
const SHOULDER_LIFT := [[-180.0, 70.0], [-90.0, 43.0], [-46.0, 90.0], [-20.0, 166.0], [0.0, 166.0], [90.0, 154.0], [133.0, 90.0], [180.0, 70.0]]

## Neutral body posture in weightlessness: mean and 99 % interval of Kim, Young and Rajulu, NASA NTRS 20190032496 (2019).
const NEUTRAL_POSTURE := {
	"trunk_thigh": Vector3(135.0, 129.0, 142.0), "thigh_calf": Vector3(125.0, 116.0, 134.0),
	"upperarm_forearm": Vector3(122.0, 113.0, 130.0), "upperarm_forward": Vector3(39.0, 36.0, 43.0)}

const FINGERS := ["thumb", "index", "middle", "ring", "pinky"]

var skeleton: Skeleton3D
var elbow_axis: Dictionary[String, Vector3] = {}                 # side -> the elbow's hinge in the upper arm bone's own axes
var palm: Dictionary[String, Transform3D] = {}                       # side -> contact frame in the hand bone's axes: +Y along the fingers, +Z out of the palm
var arm_length: Dictionary[String, Vector2] = {}                 # side -> Vector2(upper arm, forearm)
var _rest: Dictionary[String, Transform3D] = {}

func _init(of: Skeleton3D) -> void:
	skeleton = of
	for i in of.get_bone_count():
		_rest[of.get_bone_name(i)] = of.get_bone_global_rest(i)
	for s in ["l", "r"]:
		var upper := rest("lowerarm_" + s).origin - rest("upperarm_" + s).origin
		var fore := rest("hand_" + s).origin - rest("lowerarm_" + s).origin
		arm_length[s] = Vector2(upper.length(), fore.length())
		var hand := rest("hand_" + s)
		var fingers := (rest("middle_01_" + s).origin - hand.origin).normalized()
		var out_of_palm := rest("middle_01_" + s).basis.z
		out_of_palm = (out_of_palm - fingers * out_of_palm.dot(fingers)).normalized()
		palm[s] = Transform3D(hand.basis.inverse() * Basis(fingers.cross(out_of_palm), fingers, out_of_palm), Vector3.ZERO)
		var hinge := upper.cross(fore)
		if rad_to_deg(upper.angle_to(fore)) < 3.0:
			hinge = Vector3.LEFT - upper.normalized() * Vector3.LEFT.dot(upper.normalized())
		elbow_axis[s] = (rest("upperarm_" + s).basis.inverse() * hinge).normalized()

func rest(bone: String) -> Transform3D:
	return _rest[bone]

func pose(bone: String) -> Transform3D:
	return skeleton.get_bone_global_pose(skeleton.find_bone(bone))

## The turn a bone has made from its rest pose, in the model's axes.
func turned(bone: String) -> Basis:
	return (pose(bone).basis * rest(bone).basis.inverse()).orthonormalized()

static func outward(side: String) -> float:
	return 1.0 if side == "l" else -1.0

static func shoulder_lift_max(azimuth_deg: float) -> float:
	for i in range(1, SHOULDER_LIFT.size()):
		if azimuth_deg <= SHOULDER_LIFT[i][0]:
			var a: Array = SHOULDER_LIFT[i - 1]
			var b: Array = SHOULDER_LIFT[i]
			return remap(azimuth_deg, a[0], b[0], a[1], b[1])
	return SHOULDER_LIFT[-1][1]

## Lift from hanging and its direction (x lift, y azimuth) of an upper arm pointing along `along`, for a chest turned by `chest`.
static func shoulder_angles(along: Vector3, chest: Basis, side: String) -> Vector2:
	var d := (chest.inverse() * along).normalized()
	return Vector2(rad_to_deg(acos(clampf(-d.y, -1.0, 1.0))), rad_to_deg(atan2(d.x * outward(side), d.z)))

## x: bend toward the palm (+) or the back of the hand (-); y: toward the thumb (-) or the little finger (+); z: the forearm's turn from
## thumb-up, palm up (+) or down (-).
func wrist_angles(side: String, upper: Basis, fore_along: Vector3, hand: Basis) -> Vector3:
	var grip := (hand * palm[side].basis).orthonormalized()
	var along := fore_along.normalized()
	var straight := Quaternion(grip.y, along) if grip.y.dot(along) > -0.9999 else Quaternion(grip.x, PI)
	var flat := (Basis(straight) * grip).orthonormalized()
	var thumb := flat.x * -outward(side)
	var fingers := flat.inverse() * grip.y
	var bend := rad_to_deg(atan2(fingers.z, fingers.y))
	var deviate := rad_to_deg(asin(clampf((grip.y).dot(-thumb), -1.0, 1.0)))
	var hinge := (upper * elbow_axis[side]).normalized()
	hinge = (hinge - along * hinge.dot(along)).normalized()
	var biceps := hinge.cross(along).normalized()
	var medial := hinge * _medial(side)
	return Vector3(bend, deviate, rad_to_deg(atan2(flat.z.dot(biceps), flat.z.dot(medial))))

## +1 when the elbow's hinge axis points to the body's middle on this side.
func _medial(side: String) -> float:
	return signf((rest("upperarm_" + side).basis * elbow_axis[side]).x * -outward(side))

## Every checked joint angle of the current pose: name -> [angle, lowest, highest].
func angles() -> Dictionary:
	var out := {}
	var pelvis := turned("pelvis")
	var chest := turned("spine_03")
	var bend := pelvis.inverse() * chest
	out["torso_twist"] = _within(rad_to_deg(atan2(bend.z.x, bend.z.z)), TORSO_TWIST)
	out["torso_lean"] = _within(rad_to_deg(-asin(clampf(bend.y.x, -1.0, 1.0))), TORSO_LEAN)
	var neck := chest.inverse() * turned("head")
	out["neck_turn"] = [rad_to_deg(atan2(neck.z.x, neck.z.z)), -NECK_TURN_DEG, NECK_TURN_DEG]
	out["neck_tilt"] = [rad_to_deg(neck.y.angle_to(Vector3.UP)), 0.0, NECK_TILT_DEG]
	for s in ["l", "r"]:
		var hip := pose("thigh_" + s).origin
		var knee := pose("calf_" + s).origin
		var ankle := pose("foot_" + s).origin
		var thigh := (knee - hip).normalized()
		var calf := (ankle - knee).normalized()
		var d := pelvis.inverse() * thigh
		out["hip_flex_" + s] = _within(rad_to_deg(atan2(d.z, -d.y)), HIP_FLEX)
		out["hip_abduct_" + s] = _within(rad_to_deg(asin(clampf(d.x * outward(s), -1.0, 1.0))), HIP_ABDUCT)
		out["knee_" + s] = _within(rad_to_deg(thigh.signed_angle_to(calf, turned("thigh_" + s).x)), KNEE_FLEX)
		var foot := turned("calf_" + s).inverse() * turned("foot_" + s)
		out["ankle_" + s] = _within(rad_to_deg(atan2(foot.z.y, foot.z.z)), ANKLE_FLEX)
		var shoulder := pose("upperarm_" + s).origin
		var elbow := pose("lowerarm_" + s).origin
		var wrist := pose("hand_" + s).origin
		var lift := shoulder_angles(elbow - shoulder, chest, s)
		out["shoulder_" + s] = [lift.x, 0.0, shoulder_lift_max(lift.y)]
		out["elbow_" + s] = _within(rad_to_deg((elbow - shoulder).angle_to(wrist - elbow)), ELBOW_FLEX)
		var w := wrist_angles(s, pose("upperarm_" + s).basis.orthonormalized(), wrist - elbow, pose("hand_" + s).basis.orthonormalized())
		out["wrist_bend_" + s] = _within(w.x, WRIST_FLEX)
		out["wrist_deviate_" + s] = _within(w.y, WRIST_DEVIATE)
		out["forearm_turn_" + s] = _within(w.z, FOREARM_TURN)
	return out

static func _within(angle: float, limits: Vector2) -> Array:
	return [angle, limits.x, limits.y]

## Degrees a [angle, lowest, highest] entry lies outside its range.
static func excess(entry: Array) -> float:
	return maxf(0.0, maxf(entry[1] - entry[0], entry[0] - entry[2]))

## The four angles NEUTRAL_POSTURE lists, averaged over the two sides.
func neutral_angles() -> Dictionary:
	var out := {"trunk_thigh": 0.0, "thigh_calf": 0.0, "upperarm_forearm": 0.0, "upperarm_forward": 0.0}
	var trunk := pose("neck_01").origin - (pose("thigh_l").origin + pose("thigh_r").origin) * 0.5
	var side_axis := turned("pelvis").x
	for s in ["l", "r"]:
		var thigh := _in_side_view(pose("calf_" + s).origin - pose("thigh_" + s).origin, side_axis)
		var calf := _in_side_view(pose("foot_" + s).origin - pose("calf_" + s).origin, side_axis)
		var upper := pose("lowerarm_" + s).origin - pose("upperarm_" + s).origin
		var fore := pose("hand_" + s).origin - pose("lowerarm_" + s).origin
		out["trunk_thigh"] += rad_to_deg(_in_side_view(trunk, side_axis).angle_to(thigh)) * 0.5
		out["thigh_calf"] += (180.0 - rad_to_deg(thigh.angle_to(calf))) * 0.5
		out["upperarm_forearm"] += (180.0 - rad_to_deg(upper.angle_to(fore))) * 0.5
		out["upperarm_forward"] += rad_to_deg(_in_side_view(upper, side_axis).angle_to(_in_side_view(-trunk, side_axis))) * 0.5
	return out

static func _in_side_view(v: Vector3, side_axis: Vector3) -> Vector3:
	return v - side_axis * v.dot(side_axis)
