class_name WfCrewMotion
extends SkeletonModifier3D
## Deliberate movement laid over the playing clip after WfBodyMotion: arms that reach a place, take hold and let go, the trunk helping when
## an arm is too short, and feet held flat in a foot restraint. A held target may move; the hand stays on it. It only writes bones.

const REACH_BASE_S := 0.60
const REACH_PER_M_S := 1.0
const ARC_SHARE := 0.10                                     # how far a hand's path bows off the straight line, of its length
const ARM_COMFORT := 0.93                                   # share of the arm's length used before the trunk helps
const TRUNK_HELP_MAX_DEG := 32.0
const TRUNK_SHARE := {"spine_01": 0.30, "spine_02": 0.35, "spine_03": 0.35}
const CLAVICLE_HELP_MAX_DEG := 14.0
const CLAVICLE_FROM := 0.80
const FOREARM_SHARE := 0.5
const SWIVEL_TRIES_DEG := [0.0, 12.0, -12.0, 24.0, -24.0, 36.0, -36.0, 50.0, -50.0, 65.0, -65.0, 80.0, -80.0]
const SWIVEL_RATE_DEG_S := 140.0
const CURL_DEG := {"thumb": [18.0, 30.0, 34.0], "index": [58.0, 78.0, 44.0], "middle": [62.0, 80.0, 46.0], "ring": [66.0, 80.0, 46.0], "pinky": [68.0, 78.0, 44.0]}
const POINTING := {"thumb": 0.7, "index": 0.03, "middle": 0.9, "ring": 0.95, "pinky": 0.95}
const PRESS_TILT_DEG := 28.0                                # a fingertip meets a switch at this slope, the knuckles clear of the panel
const OPEN_HAND := 0.10
const CLOSE_FROM := 0.72                                    # the fingers close over the last part of a reach

enum Kind { GRIP, TOUCH, PALM, POINT }

class Arm:
	var active := false
	var target := Callable()                                # -> Transform3D, world: origin on the surface, +Y along the fingers, +Z out of the palm
	var kind := Kind.GRIP
	var radius_m := 0.0
	var progress := 0.0
	var duration := 1.0
	var weight := 0.0                                       # 0 the clip's own hand, 1 on the target
	var started_from: Variant = null                        # hand frame (chest axes) when a new target replaces a held one
	var last := Transform3D()                               # the wrist's place now and the way the hand is to end up
	var hand_from := Basis.IDENTITY                         # the hand in its forearm's axes when the movement began
	var hand_now := Basis.IDENTITY                          # and now
	var swivel_deg := 0.0
	var swivel_known := false
	var miss_m := 0.0

var anatomy: WfCrewAnatomy = null
var trunk_help_deg := 0.0
var shown_head := Transform3D()                             # as drawn last frame; a modifier's result cannot be read back from the skeleton
var _chest_before := Transform3D()
var held_feet := {}                                         # side -> Callable: the foot bone's place in the world
var legs: WfBodyMotion = null
var _arms: Dictionary[String, Arm] = {"l": Arm.new(), "r": Arm.new()}
var _grip: Dictionary[String, WfCrewGrip] = {}

func prepare(body: ArrayMesh) -> void:
	anatomy = WfCrewAnatomy.new(get_skeleton())
	for s in _arms:
		_grip[s] = WfCrewGrip.new(anatomy, body, s)

## Seconds a hand needs for a path of this length.
static func reach_time_s(distance_m: float) -> float:
	return REACH_BASE_S + REACH_PER_M_S * distance_m

func reach(side: String, target: Callable, kind: Kind, radius_m := 0.0, pace := 1.0) -> void:
	var arm: Arm = _arms[side]
	arm.started_from = _chest_before.affine_inverse() * arm.last if arm.active and arm.weight > 0.02 else null
	arm.hand_from = arm.hand_now
	var here := arm.last.origin if arm.started_from != null else anatomy.pose("hand_" + side).origin
	arm.active = true
	arm.target = target
	arm.kind = kind
	arm.radius_m = radius_m
	arm.progress = 0.0
	arm.swivel_known = arm.started_from != null
	arm.duration = reach_time_s(here.distance_to(_wrist_target(side, arm).origin)) / maxf(pace, 0.1)

func release(side: String) -> void:
	var arm: Arm = _arms[side]
	if arm.active:
		arm.active = false
		arm.hand_from = arm.hand_now
		arm.progress = 0.0
		arm.duration = reach_time_s(arm.last.origin.distance_to(anatomy.pose("hand_" + side).origin))
		arm.started_from = _chest_before.affine_inverse() * arm.last

func arrived(side: String) -> bool:
	return _arms[side].active and _arms[side].progress >= 1.0

## How far (m) the hand stays short of its target because the body cannot reach it.
func miss_m(side: String) -> float:
	return _arms[side].miss_m

## The touching part of the hand (palm, closed fist or fingertip) in the world, oriented like a target; read it on modification_processed.
func contact(side: String) -> Transform3D:
	var sk := get_skeleton()
	var hand := anatomy.pose("hand_" + side)
	var basis := (hand.basis.orthonormalized() * anatomy.palm[side].basis).orthonormalized()
	var kind := _arms[side].kind
	return sk.global_transform * Transform3D(basis * _slope(kind).inverse(), hand.origin + basis * touch_offset(side, kind))

func _chest() -> Transform3D:
	var chest := anatomy.pose("spine_03")
	return Transform3D(anatomy.turned("spine_03"), chest.origin)

func _process_modification_with_delta(dt: float) -> void:
	if anatomy == null or dt <= 0.0:
		return
	for s in held_feet:
		legs._bend_leg(get_skeleton(), s, get_skeleton().global_transform.affine_inverse() * (held_feet[s].call() as Transform3D))
	_chest_before = _chest()
	_move_arms(dt)
	shown_head = anatomy.pose("head")

func _move_arms(dt: float) -> void:
	var wrist := {}
	for s in _arms:
		wrist[s] = _advance(s, _arms[s], dt)
	if wrist["l"] == null and wrist["r"] == null:
		trunk_help_deg = 0.0
		return
	_lean_trunk(wrist)
	for s in _arms:
		if wrist[s] != null:
			_place_arm(s, _arms[s], wrist[s], dt)

static func eased(t: float) -> float:
	return t * t * t * (10.0 + t * (6.0 * t - 15.0))

## The wrist's place this frame (model axes), or null when the clip owns the arm.
func _advance(side: String, arm: Arm, dt: float) -> Variant:
	var clip := anatomy.pose("hand_" + side)
	clip.basis = clip.basis.orthonormalized()
	arm.progress = minf(1.0, arm.progress + dt / arm.duration)
	var s := eased(arm.progress)
	var from := clip
	if arm.started_from != null:
		from = _chest_before * (arm.started_from as Transform3D)
	if not arm.active:
		if arm.started_from == null:
			return null
		if arm.progress >= 1.0:
			arm.started_from = null
			arm.weight = 0.0
			return null
		arm.weight = 1.0 - s
		arm.last = _along(from, clip, s, side)
		return arm.last
	arm.weight = maxf(arm.weight, s) if arm.started_from != null else s
	arm.last = _along(from, _wrist_target(side, arm), s, side)
	return arm.last

func _along(from: Transform3D, to: Transform3D, s: float, side: String) -> Transform3D:
	var out := Transform3D(to.basis, from.origin.lerp(to.origin, s))
	var way := to.origin - from.origin
	var bow := Vector3(0.6 * WfCrewAnatomy.outward(side), 0.5, 0.6)
	if way.length() > 1e-4:
		bow -= way.normalized() * bow.dot(way.normalized())
	out.origin += bow * way.length() * ARC_SHARE * sin(PI * s)
	return out

func _wrist_target(side: String, arm: Arm) -> Transform3D:
	var at: Transform3D = get_skeleton().global_transform.affine_inverse() * (arm.target.call() as Transform3D)
	var grip := at.basis.orthonormalized() * _slope(arm.kind)
	return Transform3D(grip * anatomy.palm[side].basis.inverse(), at.origin - grip * touch_offset(side, arm.kind))

static func _slope(kind: Kind) -> Basis:
	return Basis(Vector3.RIGHT, deg_to_rad(PRESS_TILT_DEG)) if kind == Kind.TOUCH else Basis.IDENTITY

## From the wrist to the part that touches, in the palm's axes.
func touch_offset(side: String, kind: Kind) -> Vector3:
	match kind:
		Kind.GRIP:
			return _grip[side].rail_place()
		Kind.PALM:
			return _grip[side].panel_place()
	return _grip[side].index_tip(range(3).map(func(k: int) -> Quaternion: return _curled("index", k, POINTING["index"])))

func _lean_trunk(wrist: Dictionary) -> void:
	var head := anatomy.pose("head").basis
	var sk := get_skeleton()
	trunk_help_deg = 0.0
	for s in _arms:
		if wrist[s] == null:
			continue
		for pass_no in 2:
			var shoulder := anatomy.pose("upperarm_" + s).origin
			var arm := anatomy.arm_length[s]
			var short := (wrist[s] as Transform3D).origin.distance_to(shoulder) - (arm.x + arm.y) * ARM_COMFORT
			if short <= 0.0 or trunk_help_deg >= TRUNK_HELP_MAX_DEG:
				break
			var base := anatomy.pose("spine_01").origin
			var lever := shoulder - base
			var toward := ((wrist[s] as Transform3D).origin - shoulder).normalized()
			var axis := lever.cross(toward)
			if axis.length() < 0.02:
				break
			var turn := minf(rad_to_deg(short / axis.length()), TRUNK_HELP_MAX_DEG - trunk_help_deg) * _arms[s].weight
			trunk_help_deg += turn
			for bone in TRUNK_SHARE:
				_turn(sk.find_bone(bone), Quaternion(axis.normalized(), deg_to_rad(turn * float(TRUNK_SHARE[bone]))))
	if trunk_help_deg > 0.0:
		var i := sk.find_bone("head")
		var now := sk.get_bone_global_pose(i)
		sk.set_bone_global_pose(i, Transform3D(Basis(now.basis.get_rotation_quaternion().slerp(head.get_rotation_quaternion(), 0.8)), now.origin))

func _turn(bone: int, by: Quaternion) -> void:
	var sk := get_skeleton()
	var at := sk.get_bone_global_pose(bone)
	sk.set_bone_global_pose(bone, Transform3D(Basis(by) * at.basis, at.origin))

func _place_arm(side: String, arm: Arm, wrist: Transform3D, dt: float) -> void:
	var sk := get_skeleton()
	var lengths: Vector2 = anatomy.arm_length[side]
	var reachable := lengths.x + lengths.y
	var collar := sk.find_bone("clavicle_" + side)
	var shoulder := anatomy.pose("upperarm_" + side).origin
	var stretch := clampf((wrist.origin.distance_to(shoulder) / reachable - CLAVICLE_FROM) / (1.0 - CLAVICLE_FROM), 0.0, 1.0)
	if stretch > 0.0:
		var root_at := sk.get_bone_global_pose(collar).origin
		var axis := (shoulder - root_at).cross(wrist.origin - shoulder)
		if axis.length() > 1e-4:
			_turn(collar, Quaternion(axis.normalized(), deg_to_rad(CLAVICLE_HELP_MAX_DEG * stretch * arm.weight)))
		shoulder = anatomy.pose("upperarm_" + side).origin
	var line := wrist.origin - shoulder
	var distance := clampf(line.length(), absf(lengths.x - lengths.y) + 0.02, reachable * 0.9995)
	arm.miss_m = maxf(0.0, line.length() - reachable * 0.9995) if arm.active and arm.progress >= 1.0 else 0.0
	var along := line.normalized()
	var chest := anatomy.turned("spine_03")
	var clip_elbow := anatomy.pose("lowerarm_" + side).origin
	var natural := chest * Vector3(0.45 * WfCrewAnatomy.outward(side), -0.85, -0.35)
	var clip_pole := clip_elbow - (shoulder + anatomy.pose("hand_" + side).origin) * 0.5
	var pole := clip_pole.normalized().slerp(natural.normalized(), clampf(arm.weight * 3.0, 0.0, 1.0)) if clip_pole.length() > 0.01 else natural
	pole = (pole - along * pole.dot(along)).normalized()
	var want := _best_swivel(side, shoulder, along, distance, pole, wrist.basis, chest)
	if not arm.swivel_known:
		arm.swivel_known = true
		arm.swivel_deg = 0.0
	arm.swivel_deg = move_toward(arm.swivel_deg, want, SWIVEL_RATE_DEG_S * dt)
	var bent := _elbow(shoulder, along, distance, pole.rotated(along, deg_to_rad(arm.swivel_deg * clampf(arm.weight * 1.5, 0.0, 1.0))), lengths)
	var upper := _upper_arm(side, bent - shoulder, shoulder + along * distance - bent)
	var blend := clampf(arm.weight * 4.0, 0.0, 1.0)
	var clip_upper := anatomy.pose("upperarm_" + side).basis.orthonormalized()
	var swung := Basis(Quaternion((clip_elbow - shoulder).normalized(), (bent - shoulder).normalized())) * clip_upper
	upper = Basis(swung.get_rotation_quaternion().slerp(upper.get_rotation_quaternion(), blend))
	sk.set_bone_global_pose(sk.find_bone("upperarm_" + side), Transform3D(upper, shoulder))
	var elbow := sk.find_bone("lowerarm_" + side)
	var fore := sk.get_bone_global_pose(elbow)
	var fore_now := anatomy.pose("hand_" + side).origin - fore.origin
	var fore_want := shoulder + along * distance - fore.origin
	fore.basis = Basis(Quaternion(fore_now.normalized(), fore_want.normalized())) * fore.basis.orthonormalized()
	sk.set_bone_global_pose(elbow, fore)
	var hand := sk.find_bone("hand_" + side)
	var carried := sk.get_bone_global_pose(hand).basis.orthonormalized()
	var began := carried if arm.started_from == null else fore.basis * arm.hand_from
	var ends := wrist.basis if arm.active else carried
	var shown := Basis(began.get_rotation_quaternion().slerp(ends.get_rotation_quaternion(), eased(arm.progress)))
	if arm.progress < 1.0:
		shown = _wrist_in_range(side, shown, fore_want, minf(1.0, 4.0 * (1.0 - arm.progress)))
	arm.hand_now = fore.basis.inverse() * shown
	var turn := _twist_deg((shown * carried.inverse()).get_rotation_quaternion(), fore_want.normalized())
	fore.basis = Basis(fore_want.normalized(), deg_to_rad(turn * FOREARM_SHARE)) * fore.basis
	sk.set_bone_global_pose(elbow, fore)
	sk.set_bone_global_pose(hand, Transform3D(shown, sk.get_bone_global_pose(hand).origin))
	_shape_fingers(side, arm)

## On the way, a hand takes the wrist's range before the straightest turn to its target.
func _wrist_in_range(side: String, hand: Basis, fore: Vector3, share: float) -> Basis:
	var now := anatomy.wrist_angles(side, anatomy.pose("upperarm_" + side).basis.orthonormalized(), fore, hand)
	var grip := (hand * anatomy.palm[side].basis).orthonormalized()
	var sideways := now.y - clampf(now.y, WfCrewAnatomy.WRIST_DEVIATE.x, WfCrewAnatomy.WRIST_DEVIATE.y)
	var bend := now.x - clampf(now.x, WfCrewAnatomy.WRIST_FLEX.x, WfCrewAnatomy.WRIST_FLEX.y)
	return Basis(grip.x, deg_to_rad(-bend * share)) * Basis(grip.z, deg_to_rad(sideways * share * WfCrewAnatomy.outward(side))) * hand

static func _elbow(shoulder: Vector3, along: Vector3, distance: float, pole: Vector3, lengths: Vector2) -> Vector3:
	var c := clampf((lengths.x * lengths.x + distance * distance - lengths.y * lengths.y) / (2.0 * lengths.x * distance), -1.0, 1.0)
	return shoulder + (along * c + pole * sqrt(1.0 - c * c)) * lengths.x

## The upper arm along `upper`, rolled so that its elbow hinge bends toward `fore`.
func _upper_arm(side: String, upper: Vector3, fore: Vector3) -> Basis:
	var bone_along := (anatomy.rest("upperarm_" + side).basis.inverse() * (anatomy.rest("lowerarm_" + side).origin - anatomy.rest("upperarm_" + side).origin)).normalized()
	var hinge: Vector3 = anatomy.elbow_axis[side]
	hinge = (hinge - bone_along * hinge.dot(bone_along)).normalized()
	var d := upper.normalized()
	var normal := upper.cross(fore)
	if normal.length() < 1e-5:
		return Basis(Quaternion(anatomy.pose("upperarm_" + side).basis * bone_along, d)) * anatomy.pose("upperarm_" + side).basis
	normal = normal.normalized()
	return Basis(d, normal, d.cross(normal)) * Basis(bone_along, hinge, bone_along.cross(hinge)).inverse()

func _best_swivel(side: String, shoulder: Vector3, along: Vector3, distance: float, pole: Vector3, hand: Basis, chest: Basis) -> float:
	var best := 0.0
	var least := INF
	for deg in SWIVEL_TRIES_DEG:
		var elbow := _elbow(shoulder, along, distance, pole.rotated(along, deg_to_rad(deg)), anatomy.arm_length[side])
		var fore := shoulder + along * distance - elbow
		var lift := WfCrewAnatomy.shoulder_angles(elbow - shoulder, chest, side)
		var wrist := anatomy.wrist_angles(side, _upper_arm(side, elbow - shoulder, fore), fore, hand)
		var over := maxf(0.0, lift.x - WfCrewAnatomy.shoulder_lift_max(lift.y) + 5.0)
		over += _outside(wrist.x, WfCrewAnatomy.WRIST_FLEX) + _outside(wrist.y, WfCrewAnatomy.WRIST_DEVIATE) + _outside(wrist.z, WfCrewAnatomy.FOREARM_TURN)
		var strain := absf(wrist.x) * 0.25 + absf(wrist.y) * 0.6 + absf(wrist.z) * 0.12 + lift.x * 0.10
		var cost := over * 20.0 + strain + absf(deg) * 0.22
		if cost < least:
			least = cost
			best = deg
	return best

static func _outside(angle: float, limits: Vector2) -> float:
	return maxf(0.0, maxf(limits.x + 5.0 - angle, angle - limits.y + 5.0))

static func _twist_deg(q: Quaternion, axis: Vector3) -> float:
	var t := 2.0 * atan2(Vector3(q.x, q.y, q.z).dot(axis), q.w)
	return rad_to_deg(wrapf(t, -PI, PI))

static func _curled(finger: String, joint: int, share: float) -> Quaternion:
	return Quaternion(Vector3.RIGHT, deg_to_rad(float(CURL_DEG[finger][joint]) * share))

func _shape_fingers(side: String, arm: Arm) -> void:
	var sk := get_skeleton()
	var closing := smoothstep(CLOSE_FROM, 1.0, arm.progress) if arm.active else arm.weight
	var held := {}
	if arm.kind == Kind.GRIP:
		held = _grip[side].round_rail(arm.radius_m)
	elif arm.kind == Kind.PALM:
		held = _grip[side].on_panel()
	for finger in WfCrewAnatomy.FINGERS:
		for k in 3:
			var turn := _curled(finger, k, POINTING[finger])
			if not held.is_empty():
				turn = _curled(finger, k, OPEN_HAND).slerp(held[finger][k], closing)
			var i := sk.find_bone("%s_0%d_%s" % [finger, k + 1, side])
			var shaped := sk.get_bone_rest(i).basis.get_rotation_quaternion() * turn
			sk.set_bone_pose_rotation(i, sk.get_bone_pose_rotation(i).slerp(shaped, clampf(arm.weight * 2.0, 0.0, 1.0)))
