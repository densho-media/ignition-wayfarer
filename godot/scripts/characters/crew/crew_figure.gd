class_name WfCrewFigure
extends Node3D
## A trainee or an engineer for the ship's scenes: the shared crew model dressed for the role, its gaze, its hands, its weightless holds and
## its attachment points (docs/CHARACTERS.md "Trainee and engineer"). The caller moves this node or gives it a hold; the figure poses itself.
## The two are roles, not persons. A missing model leaves ok false.

const ROLES := {
	"trainee": {"model": "newcomer", "kit": [], "pace": 1.0, "dwell_s": Vector2(1.1, 2.6), "head_share": 0.85},
	"engineer": {"model": "instructor", "kit": ["tool_belt", "forearm_tablet", "headset"], "pace": 0.85, "dwell_s": Vector2(2.2, 4.5), "head_share": 0.65}}
const VARIANTS := {"full": "%s.glb", "mobile": "crew_%s_mobile.glb"}

const EYE_YAW_MAX_DEG := 28.0
const EYE_PITCH_MAX_DEG := 18.0
const EYE_RATE_S := 22.0
const HEAD_FREE_DEG := 8.0                                  # the eyes alone cover a glance this small
const GLANCE_NEAR_M := 2.5

const SWAY_DEG := 1.6
const SETTLE_STIFFNESS := 7.0
const SETTLE_DAMPING := 3.2
## The held hand from its shoulder in the body's axes (outward, up, ahead), shares of the arm's length.
const HOLD_AT := Vector3(0.16, 0.06, 0.70)
const RESTRAINED_LEAN_DEG := 6.0

## name -> [bone, where on it, way out of the surface, up]; the surface point is found on the figure's own mesh.
const SOCKETS := {
	"chest": ["spine_03", "chest", Vector3.BACK, Vector3.UP], "back": ["spine_03", "chest", Vector3.FORWARD, Vector3.UP],
	"belt_front": ["pelvis", "belt", Vector3.BACK, Vector3.UP], "belt_back": ["pelvis", "belt", Vector3.FORWARD, Vector3.UP],
	"belt_l": ["pelvis", "belt", Vector3.RIGHT, Vector3.UP], "belt_r": ["pelvis", "belt", Vector3.LEFT, Vector3.UP],
	"head_top": ["head", "skull", Vector3.UP, Vector3.BACK],
	"ear_l": ["head", "ears", Vector3.RIGHT, Vector3.UP], "ear_r": ["head", "ears", Vector3.LEFT, Vector3.UP],
	"sole_l": ["foot_l", "foot", Vector3.DOWN, Vector3.BACK], "sole_r": ["foot_r", "foot", Vector3.DOWN, Vector3.BACK],
	"forearm_l": ["lowerarm_l", "forearm", Vector3.ZERO, Vector3.ZERO], "forearm_r": ["lowerarm_r", "forearm", Vector3.ZERO, Vector3.ZERO],
	"palm_l": ["hand_l", "palm", Vector3.ZERO, Vector3.ZERO], "palm_r": ["hand_r", "palm", Vector3.ZERO, Vector3.ZERO],
	"eyes": ["head", "eyes", Vector3.ZERO, Vector3.ZERO], "neck_ring": ["neck_01", "neck", Vector3.ZERO, Vector3.ZERO]}
const FOREARM_PLACE := 0.62
const RAY_RADIUS_M := 0.022
const BODY_HALF_WIDTH_M := {"chest": 0.24, "belt": 0.24, "skull": 0.24, "ears": 0.12, "foot": 0.12, "forearm": 0.05}

var ok := false
var role := ""
var variant := ""
var rig: WfCharacterRig = null
var anatomy: WfCrewAnatomy = null
var hands: WfCrewMotion = null
var posture: WfCrewPosture = null
var skeleton: Skeleton3D = null
var body: MeshInstance3D = null

var _profile := {}
var _sockets := {}
var _eyes := []
var _eye_rest := []
var _eye_angles := Vector2.ZERO
var _watched := Callable()
var _interests: Array = []
var _dwell_left := 0.0
var _random := RandomNumberGenerator.new()
var _anchor := Callable()                                   # -> Transform3D: where the weightless body belongs in the world
var _time := 0.0
var _drift := Vector3.ZERO                                  # turn (rotation vector) away from the anchored attitude
var _drift_speed := Vector3.ZERO

func setup(as_role: String, records: Dictionary, dir := "res://generated/characters", as_variant := "full", kit: Variant = null) -> bool:
	role = as_role
	variant = as_variant
	_profile = ROLES[role]
	_random.seed = hash(role)
	rig = WfCharacterRig.new()
	add_child(rig)
	var file: String = VARIANTS[variant] % (_profile["model"] if variant == "full" else role)
	if not rig.setup(dir.path_join(file), records.get(_profile["model"], {})):
		return false
	skeleton = rig.motion.get_skeleton()
	for mesh in skeleton.find_children("*", "MeshInstance3D", true, false):
		if (mesh as MeshInstance3D).mesh.get_blend_shape_count() > 0:
			body = mesh
	posture = WfCrewPosture.new()
	skeleton.add_child(posture)
	skeleton.move_child(posture, rig.motion.get_index())
	hands = WfCrewMotion.new()
	skeleton.add_child(hands)
	hands.prepare(body.mesh)
	hands.legs = rig.motion
	anatomy = hands.anatomy
	posture.anatomy = anatomy
	_free_the_eyes()
	for part in _profile["kit"] if kit == null else kit:
		WfCrewKit.wear(self, part)
	rig.play("idle")
	ok = true
	return true

# Gaze ---------------------------------------------------------------------------------------------------------------------------------

## Look at a place or a node until told otherwise; null lets the eyes wander over `interests` again.
func watch(what: Variant) -> void:
	_watched = _place_of(what)

func interests(places: Array) -> void:
	_interests = places
	_dwell_left = 0.0

func _place_of(what: Variant) -> Callable:
	if what is Node3D:
		return func() -> Vector3: return (what as Node3D).global_position
	if what is Vector3:
		return func() -> Vector3: return what
	return Callable()

func eyes_position() -> Vector3:
	return skeleton.global_transform * (hands.shown_head * (_eye_rest[0] as Vector3).lerp(_eye_rest[1], 0.5))

func gaze_direction() -> Vector3:
	return (_eyes[0] as Node3D).global_basis.z.normalized()

func _look(dt: float) -> void:
	var place := _watched
	if not place.is_valid() and not _interests.is_empty():
		_dwell_left -= dt
		if _dwell_left <= 0.0:
			var dwell: Vector2 = _profile["dwell_s"]
			_dwell_left = _random.randf_range(dwell.x, dwell.y)
			_interests.append(_interests.pop_at(_random.randi_range(0, maxi(0, _interests.size() - 2))))
		place = _place_of(_interests[-1])
	var head := skeleton.global_basis.orthonormalized() * (hands.shown_head.basis * anatomy.rest("head").basis.inverse()).orthonormalized()
	var want := Vector2.ZERO
	if place.is_valid():
		var line: Vector3 = place.call() - eyes_position()
		var body_line := (skeleton.global_basis.orthonormalized().inverse() * line).normalized()
		var off_deg := rad_to_deg(body_line.angle_to(Vector3.BACK))
		var share: float = _profile["head_share"] if line.length() < GLANCE_NEAR_M else 1.0
		var turned := Vector3.BACK.slerp(body_line, share) if off_deg > HEAD_FREE_DEG and off_deg < 179.0 else Vector3.BACK
		rig.look_toward(skeleton.global_basis.orthonormalized() * turned)
		var d := (head.inverse() * line).normalized()
		want = Vector2(clampf(rad_to_deg(atan2(d.x, d.z)), -EYE_YAW_MAX_DEG, EYE_YAW_MAX_DEG),
			clampf(rad_to_deg(asin(clampf(d.y, -1.0, 1.0))), -EYE_PITCH_MAX_DEG, EYE_PITCH_MAX_DEG))
	else:
		rig.look_toward(Vector3.ZERO)
	_eye_angles = _eye_angles.lerp(want, 1.0 - exp(-dt * EYE_RATE_S))
	for eye in _eyes:
		(eye as Node3D).basis = anatomy.rest("head").basis.orthonormalized().inverse() * Basis.from_euler(Vector3(-deg_to_rad(_eye_angles.y), deg_to_rad(_eye_angles.x), 0.0))

## The model carries both eyeballs in one skinned mesh; each becomes a node of its own that turns about its centre.
func _free_the_eyes() -> void:
	var both: MeshInstance3D = null
	for mesh in skeleton.find_children("*Eyes*", "MeshInstance3D", true, false):
		both = mesh
	var head := _attachment("head")
	var to_head := anatomy.rest("head").affine_inverse()
	for out in [1.0, -1.0]:
		var pivot := Node3D.new()
		head.add_child(pivot)
		var part := WfCrewMesh.one_side(both.mesh, out)
		var centre: Vector3 = part["centre"]
		pivot.position = to_head * centre
		var ball := MeshInstance3D.new()
		ball.mesh = part["mesh"]
		pivot.add_child(ball)
		_eyes.append(pivot)
		_eye_rest.append(pivot.position)
		pivot.basis = anatomy.rest("head").basis.orthonormalized().inverse()
	both.visible = false

# Hands --------------------------------------------------------------------------------------------------------------------------------

## Take hold of, touch or lay the palm on a target: a Node3D, a Transform3D or a Callable that returns one (origin on the surface, or on the
## rail's axis with `radius_m`; +Y along the fingers, +Z from the palm into the target).
func reach(side: String, target: Variant, kind := WfCrewMotion.Kind.GRIP, radius_m := 0.0) -> void:
	var at := _frame_of(target)
	if kind == WfCrewMotion.Kind.GRIP and radius_m > 0.0:
		var axis := at
		at = func() -> Transform3D: return (axis.call() as Transform3D).translated_local(Vector3(0.0, 0.0, -radius_m))
	hands.reach(side, at, kind, radius_m, _profile["pace"])

func release(side: String) -> void:
	hands.release(side)

## Point at a place with the index finger, the elbow kept low and slightly bent.
func point_at(side: String, place: Vector3) -> void:
	hands.reach(side, func() -> Transform3D: return _toward(side, place, 0.80, Vector3(0.0, -0.10, 0.0), false), WfCrewMotion.Kind.POINT, 0.0, _profile["pace"])

## Show a thing with the open hand, palm up, the upper arm near the body.
func present(side: String, place: Vector3) -> void:
	hands.reach(side, func() -> Transform3D: return _toward(side, place, 0.62, Vector3(0.0, -0.22, 0.0), true), WfCrewMotion.Kind.PALM, 0.0, _profile["pace"])

func _toward(side: String, place: Vector3, share: float, lower: Vector3, open: bool) -> Transform3D:
	var space := skeleton.global_transform
	var shoulder := anatomy.pose("upperarm_" + side).origin
	var arm: Vector2 = anatomy.arm_length[side]
	var line := (space.affine_inverse() * place - shoulder).normalized()
	var out := WfCrewAnatomy.outward(side)
	var across := Vector3(-out, 0.0, 0.0)
	var palm := (Vector3.UP * 0.85 + across * 0.5) if open else (Vector3.DOWN * 0.7 + across * 0.7)
	palm = (palm - line * palm.dot(line)).normalized()
	var at := shoulder + line * (arm.x + arm.y) * share + lower
	return space * Transform3D(Basis(line.cross(palm), line, palm), at)

func _frame_of(target: Variant) -> Callable:
	if target is Callable:
		return target
	if target is Node3D:
		return func() -> Transform3D: return (target as Node3D).global_transform
	return func() -> Transform3D: return target

# Weightless ---------------------------------------------------------------------------------------------------------------------------

## Float still in the neutral posture round the figure's own place.
func drift() -> void:
	_anchor = func() -> Transform3D: return global_transform
	_go_weightless()

## Hang on a handhold with one hand; `heading` is the way the body faces (its +Y up, +Z front). The hold may move.
func hold_on(side: String, hold: Variant, heading: Basis, radius_m := 0.0) -> void:
	var at := _frame_of(hold)
	var arm: Vector2 = anatomy.arm_length[side]
	var offset := HOLD_AT * (arm.x + arm.y)
	offset.x *= WfCrewAnatomy.outward(side)
	_anchor = func() -> Transform3D:
		var facing := heading.orthonormalized() * _drift_turn()
		return Transform3D(facing, (at.call() as Transform3D).origin - facing * (anatomy.rest("upperarm_" + side).origin + offset))
	_go_weightless()
	reach(side, hold, WfCrewMotion.Kind.GRIP, radius_m)

## Both feet flat under a foot restraint (+Y away from the deck, +Z ahead), the body in the neutral posture over it.
func stand_in_restraint(restraint: Variant) -> void:
	var at := _frame_of(restraint)
	for s in ["l", "r"]:
		var foot := anatomy.rest("foot_" + s)
		hands.held_feet[s] = func() -> Transform3D: return (at.call() as Transform3D) * foot
	_anchor = func() -> Transform3D:
		var frame: Transform3D = at.call()
		var facing := frame.basis.orthonormalized() * Basis(Vector3.RIGHT, deg_to_rad(RESTRAINED_LEAN_DEG)) * _drift_turn()
		var ankles := (_neutral_ankle("l") + _neutral_ankle("r")) * 0.5
		var above := (anatomy.rest("foot_l").origin + anatomy.rest("foot_r").origin) * 0.5
		return Transform3D(facing, frame * above - facing * ankles)
	_go_weightless()

func _neutral_ankle(side: String) -> Vector3:
	var thigh := anatomy.rest("thigh_" + side).origin
	var knee := anatomy.rest("calf_" + side).origin
	var ankle := anatomy.rest("foot_" + side).origin
	var hip_flex := deg_to_rad(180.0 - float(WfCrewAnatomy.NEUTRAL_POSTURE["trunk_thigh"].x))
	var knee_flex := deg_to_rad(180.0 - float(WfCrewAnatomy.NEUTRAL_POSTURE["thigh_calf"].x))
	return thigh + Vector3(0.0, -cos(hip_flex), sin(hip_flex)) * thigh.distance_to(knee) \
		+ Vector3(0.0, -cos(hip_flex - knee_flex), sin(hip_flex - knee_flex)) * knee.distance_to(ankle)

func _go_weightless() -> void:
	posture.wanted = true
	rig.stand_on(null, false)
	rig.play("drift", 1.0, 0.6)

## Back on a floor that carries weight; `floor_node` is the node the deck rests in.
func stand(floor_node: Node3D) -> void:
	_anchor = Callable()
	hands.held_feet.clear()
	posture.wanted = false
	rig.transform = Transform3D.IDENTITY
	rig.play("idle", 1.0, 0.6)
	rig.stand_on(floor_node, true)

## A small push the floating body answers and damps (rad/s about the body's axes).
func nudge(turn_rate: Vector3) -> void:
	_drift_speed += turn_rate

func _drift_turn() -> Basis:
	var slow := Vector3(sin(_time * 0.61), sin(_time * 0.43 + 1.0), sin(_time * 0.52 + 2.1)) * deg_to_rad(SWAY_DEG)
	var v := _drift + slow
	return Basis(v.normalized(), v.length()) if v.length() > 1e-6 else Basis.IDENTITY

func _process(dt: float) -> void:
	if not ok:
		return
	_time += dt
	var step := minf(dt, 0.05)
	_drift_speed += (-_drift * SETTLE_STIFFNESS - _drift_speed * SETTLE_DAMPING) * step
	_drift += _drift_speed * step
	if _anchor.is_valid():
		var place: Transform3D = _anchor.call()
		rig.global_transform = place
	_look(dt)

# Attachment points --------------------------------------------------------------------------------------------------------------------

## A node fixed to the body's surface for kit, tethers, a suit or a camera: +Z out of the surface, +Y up (on the forearm toward the hand, on
## the palm along the fingers). Made when first asked for.
func socket(place: String) -> Node3D:
	if not _sockets.has(place):
		var spec: Array = SOCKETS[place]
		var marker := Marker3D.new()
		marker.name = "Socket_" + place
		_attachment(spec[0]).add_child(marker)
		marker.transform = anatomy.rest(spec[0]).affine_inverse() * _on_surface(spec)
		_sockets[place] = marker
	return _sockets[place]

func _attachment(bone: String) -> BoneAttachment3D:
	var found := skeleton.get_node_or_null("At_" + bone)
	if found == null:
		found = BoneAttachment3D.new()
		found.name = "At_" + bone
		skeleton.add_child(found)
		found.bone_name = bone
	return found

func _on_surface(spec: Array) -> Transform3D:
	var bone: String = spec[0]
	var side := bone.right(1)
	var from := anatomy.rest(bone).origin
	var out: Vector3 = spec[2]
	var up: Vector3 = spec[3]
	match spec[1]:
		"chest":
			from = Vector3(0.0, lerpf(anatomy.rest("spine_03").origin.y, anatomy.rest("neck_01").origin.y, 0.42), 0.0)
		"belt":
			from = Vector3(0.0, anatomy.rest("spine_01").origin.y, anatomy.rest("spine_01").origin.z)
		"skull", "ears":
			from = _eyes_middle() + Vector3(0.0, -0.012 if spec[1] == "ears" else 0.0, -0.085)
		"foot":
			from += Vector3(0.0, 0.0, 0.05)
		"neck":
			return Transform3D(Basis.IDENTITY, from)
		"eyes":
			return Transform3D(Basis.IDENTITY, _eyes_middle())
		"palm":
			var frame := (anatomy.rest(bone).basis.orthonormalized() * anatomy.palm[side].basis).orthonormalized()
			return Transform3D(frame, from + frame * hands.touch_offset(side, WfCrewMotion.Kind.PALM))
		"forearm":
			var wrist := anatomy.rest("hand_" + side).origin
			up = (wrist - from).normalized()
			from = from.lerp(wrist, FOREARM_PLACE)
			out = -(anatomy.rest("hand_" + side).basis.orthonormalized() * anatomy.palm[side].basis).z
			out = (out - up * out.dot(up)).normalized()
	return Transform3D(Basis(up.cross(out), up, out), WfCrewMesh.surface_point(body.mesh, from, out, RAY_RADIUS_M, BODY_HALF_WIDTH_M[spec[1]]))

func _eyes_middle() -> Vector3:
	return anatomy.rest("head") * (_eye_rest[0] as Vector3).lerp(_eye_rest[1], 0.5)
