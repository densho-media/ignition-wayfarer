class_name WfBodyMotion
extends SkeletonModifier3D
## The visible body's own reactions, laid over the playing clip (docs/LOCOMOTION.md "Movement design"): the head and chest turn to where
## the player looks, standing feet stay where they were put down and step after the body, and loose limbs trail behind an acceleration.
## It reads the physics body's motion through WfCharacterRig and only writes bones; it never moves the body.

const LOOK_SHARE := {"spine_02": 0.10, "spine_03": 0.14, "neck_01": 0.30, "head": 0.46}
const LOOK_YAW_MAX_DEG := 72.0
const LOOK_PITCH_MAX_DEG := 34.0
const LOOK_BEHIND_DEG := 115.0
const LOOK_RATE_S := 7.0

const STEP_AFTER_M := 0.09
const STEP_AFTER_DEG := 24.0
const STEP_TIME_S := 0.30
const STEP_LIFT_M := 0.055
const RELEASE_TIME_S := 0.22
const LEG_STRETCH := 0.995
const PELVIS_DROP_MAX_M := 0.14
const PELVIS_RATE_S := 12.0

const TRAIL := {"upperarm": 1.0, "lowerarm": 0.55, "thigh": 0.75, "calf": 0.5}
const TRAIL_MAX_DEG := 15.0
const TRAIL_FULL_M_S2 := 0.35
const TRAIL_STIFFNESS := 26.0
const TRAIL_DAMPING := 6.0
const SWING_WIDER := 2.6
const SWING_SETTLES_S := 0.9

enum Foot { FREE, HELD, STEPPING }

var look_direction := Vector3.ZERO
var ground: Node3D = null
var hold_feet := false
var linear_acceleration := Vector3.ZERO
var angular_acceleration := Vector3.ZERO
var swing := 0.0                     # 1 right after a knock: the limbs swing wider for a moment

var _yaw := 0.0
var _pitch := 0.0
var _pelvis_drop := 0.0
var _trail := {}
var _trail_speed := {}
var _feet := {"l": {}, "r": {}}

func _init() -> void:
	for side in _feet:
		_feet[side] = {"mode": Foot.FREE, "at": Transform3D(), "from": Transform3D(), "t": 0.0, "free": 1.0}

func planted_feet() -> int:
	return int(_feet["l"]["mode"] == Foot.HELD) + int(_feet["r"]["mode"] == Foot.HELD)

func look_angles_deg() -> Vector2:
	return Vector2(rad_to_deg(_yaw), rad_to_deg(_pitch))

func _process_modification_with_delta(dt: float) -> void:
	var skeleton := get_skeleton()
	if skeleton == null or dt <= 0.0:
		return
	_trail_limbs(skeleton, dt)
	_look(skeleton, dt)
	if ground != null:
		_stand(skeleton, dt)

func _look(skeleton: Skeleton3D, dt: float) -> void:
	var want_yaw := 0.0
	var want_pitch := 0.0
	if look_direction != Vector3.ZERO:
		var d := (skeleton.global_basis.orthonormalized().inverse() * look_direction).normalized()
		var yaw := atan2(d.x, d.z)
		var turned := clampf((LOOK_BEHIND_DEG + 25.0 - absf(rad_to_deg(yaw))) / 25.0, 0.0, 1.0)
		want_yaw = clampf(yaw, -deg_to_rad(LOOK_YAW_MAX_DEG), deg_to_rad(LOOK_YAW_MAX_DEG)) * turned
		want_pitch = clampf(asin(clampf(d.y, -1.0, 1.0)), -deg_to_rad(LOOK_PITCH_MAX_DEG), deg_to_rad(LOOK_PITCH_MAX_DEG)) * turned
	var k := 1.0 - exp(-dt * LOOK_RATE_S)
	_yaw = lerpf(_yaw, want_yaw, k)
	_pitch = lerpf(_pitch, want_pitch, k)
	for bone in LOOK_SHARE:
		var share: float = LOOK_SHARE[bone]
		var turn := Basis(Vector3.UP, _yaw * share)
		_turn_bone(skeleton, bone, turn * Basis(Vector3.RIGHT, -_pitch * share))

func _turn_bone(skeleton: Skeleton3D, bone: String, turn: Basis) -> void:
	var i := skeleton.find_bone(bone)
	if i < 0:
		return
	var pose := skeleton.get_bone_global_pose(i)
	skeleton.set_bone_global_pose(i, Transform3D(turn * pose.basis, pose.origin))

func _stand(skeleton: Skeleton3D, dt: float) -> void:
	var to_ground := ground.global_transform.affine_inverse() * skeleton.global_transform
	var clip_foot := {}
	for side in _feet:
		clip_foot[side] = to_ground * skeleton.get_bone_global_pose(skeleton.find_bone("foot_" + side))
	for side in _feet:
		_advance_foot(_feet[side], clip_foot[side], _feet["r" if side == "l" else "l"], to_ground.basis.y.normalized(), dt)
	var from_ground := to_ground.affine_inverse()
	var target := {}
	var short_m := 0.0
	for side in _feet:
		target[side] = from_ground * (_feet[side]["at"] as Transform3D)
		var hip := skeleton.get_bone_global_pose(skeleton.find_bone("thigh_" + side)).origin
		var foot := (target[side] as Transform3D).origin
		var flat := Vector2(foot.x - hip.x, foot.z - hip.z).length()
		var leg := _leg_length(skeleton, side) * LEG_STRETCH
		short_m = maxf(short_m, hip.y - foot.y - sqrt(maxf(leg * leg - flat * flat, 0.0)))
	_pelvis_drop = lerpf(_pelvis_drop, clampf(short_m, 0.0, PELVIS_DROP_MAX_M), 1.0 - exp(-dt * PELVIS_RATE_S))
	if _feet["l"]["free"] >= 1.0 and _feet["r"]["free"] >= 1.0 and _pelvis_drop < 1e-4:
		return
	var pelvis := skeleton.find_bone("pelvis")
	var pose := skeleton.get_bone_global_pose(pelvis)
	pose.origin.y -= _pelvis_drop
	skeleton.set_bone_global_pose(pelvis, pose)
	for side in _feet:
		_bend_leg(skeleton, side, target[side])

func _advance_foot(foot: Dictionary, clip: Transform3D, other: Dictionary, up: Vector3, dt: float) -> void:
	if not hold_feet:
		foot["free"] = minf(1.0, float(foot["free"]) + dt / RELEASE_TIME_S)
		foot["mode"] = Foot.FREE
		foot["at"] = clip if foot["free"] >= 1.0 else (foot["at"] as Transform3D).interpolate_with(clip, smoothstep(0.0, 1.0, foot["free"]))
		return
	if foot["mode"] == Foot.FREE:
		if foot["free"] >= 1.0:
			foot["at"] = clip
		foot["free"] = 0.0
		var height := (clip.origin - (foot["at"] as Transform3D).origin).dot(up)
		foot["mode"] = Foot.HELD
		if absf(height) > 0.015:
			_begin_step(foot)
	var at: Transform3D = foot["at"]
	if foot["mode"] == Foot.HELD:
		var away := at.origin - clip.origin
		var turned := rad_to_deg(at.basis.get_rotation_quaternion().angle_to(clip.basis.get_rotation_quaternion()))
		if other["mode"] != Foot.STEPPING and (away.length() > STEP_AFTER_M or turned > STEP_AFTER_DEG):
			_begin_step(foot)
	if foot["mode"] == Foot.STEPPING:
		foot["t"] = minf(1.0, float(foot["t"]) + dt / STEP_TIME_S)
		var s: float = foot["t"]
		var moved := (foot["from"] as Transform3D).interpolate_with(clip, smoothstep(0.0, 1.0, s))
		var distance := clampf((foot["from"] as Transform3D).origin.distance_to(clip.origin) / 0.2, 0.4, 1.0)
		moved.origin += up * STEP_LIFT_M * distance * sin(PI * s)
		foot["at"] = moved
		if s >= 1.0:
			foot["mode"] = Foot.HELD

func _begin_step(foot: Dictionary) -> void:
	foot["mode"] = Foot.STEPPING
	foot["from"] = foot["at"]
	foot["t"] = 0.0

func _leg_length(skeleton: Skeleton3D, side: String) -> float:
	var hip := skeleton.get_bone_global_pose(skeleton.find_bone("thigh_" + side)).origin
	var knee := skeleton.get_bone_global_pose(skeleton.find_bone("calf_" + side)).origin
	return hip.distance_to(knee) + knee.distance_to(skeleton.get_bone_global_pose(skeleton.find_bone("foot_" + side)).origin)

func _bend_leg(skeleton: Skeleton3D, side: String, target: Transform3D) -> void:
	var thigh := skeleton.find_bone("thigh_" + side)
	var calf := skeleton.find_bone("calf_" + side)
	var foot := skeleton.find_bone("foot_" + side)
	var hip := skeleton.get_bone_global_pose(thigh).origin
	var knee := skeleton.get_bone_global_pose(calf).origin
	var ankle := skeleton.get_bone_global_pose(foot).origin
	var upper := hip.distance_to(knee)
	var lower := knee.distance_to(ankle)
	var reach := target.origin - hip
	var distance := clampf(reach.length(), absf(upper - lower) + 0.01, (upper + lower) * 0.9995)
	var along := reach.normalized()
	var ahead := knee - (hip + ankle) * 0.5 + target.basis.orthonormalized() * Vector3.UP * 0.02 + Vector3(0, 0, 0.03)
	ahead = (ahead - along * ahead.dot(along)).normalized()
	var cosine := clampf((upper * upper + distance * distance - lower * lower) / (2.0 * upper * distance), -1.0, 1.0)
	var new_knee := hip + (along * cosine + ahead * sqrt(1.0 - cosine * cosine)) * upper
	_aim_bone(skeleton, thigh, knee - hip, new_knee - hip)
	var bent_knee := skeleton.get_bone_global_pose(calf).origin
	_aim_bone(skeleton, calf, skeleton.get_bone_global_pose(foot).origin - bent_knee, hip + along * distance - bent_knee)
	skeleton.set_bone_global_pose(foot, Transform3D(target.basis, skeleton.get_bone_global_pose(foot).origin))

func _aim_bone(skeleton: Skeleton3D, bone: int, from: Vector3, to: Vector3) -> void:
	if from.length() < 1e-5 or to.length() < 1e-5:
		return
	var pose := skeleton.get_bone_global_pose(bone)
	skeleton.set_bone_global_pose(bone, Transform3D(Basis(Quaternion(from.normalized(), to.normalized())) * pose.basis, pose.origin))

func _trail_limbs(skeleton: Skeleton3D, dt: float) -> void:
	var to_body := skeleton.global_basis.orthonormalized().inverse()
	var push := to_body * linear_acceleration
	var spin := to_body * angular_acceleration
	if push.length() + spin.length() < 1e-4 and _trail.is_empty():
		return
	var centre := skeleton.get_bone_global_pose(skeleton.find_bone("pelvis")).origin
	var still := true
	swing = move_toward(swing, 0.0, dt / SWING_SETTLES_S)
	var reach := deg_to_rad(TRAIL_MAX_DEG) * lerpf(1.0, SWING_WIDER, swing)
	for limb in TRAIL:
		for side in ["l", "r"]:
			var bone := "%s_%s" % [limb, side]
			var i := skeleton.find_bone(bone)
			if i < 0:
				continue
			var pose := skeleton.get_bone_global_pose(i)
			var along := pose.basis.y.normalized()
			var lag := -(push + spin.cross(pose.origin + along * 0.3 - centre))
			var strength := tanh(lag.length() / TRAIL_FULL_M_S2) * reach * float(TRAIL[limb])
			var want := along.cross(lag.normalized()) * strength if lag.length() > 1e-4 else Vector3.ZERO
			var x: Vector3 = _trail.get(bone, Vector3.ZERO)
			var v: Vector3 = _trail_speed.get(bone, Vector3.ZERO)
			var step := minf(dt, 0.05)
			v += ((want - x) * TRAIL_STIFFNESS - v * TRAIL_DAMPING) * step
			x += v * step
			_trail[bone] = x
			_trail_speed[bone] = v
			if x.length() > 1e-3 or v.length() > 1e-3:
				still = false
				skeleton.set_bone_global_pose(i, Transform3D(Basis(x.normalized(), x.length()) * pose.basis, pose.origin))
	if still and push.length() + spin.length() < 1e-4:
		_trail.clear()
		_trail_speed.clear()
