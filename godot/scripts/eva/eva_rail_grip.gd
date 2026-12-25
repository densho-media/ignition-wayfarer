class_name WfRailGrip
extends RefCounted
## Hand over hand along the handrail: the suited body swings down to the rail, lies along it with the chest to the hull (the pose of the
## `eva_translate` clip) and the hands carry it. The body really takes that pose, so the docked drone and its docking approach follow it.
## Letting go swings the body upright again first. The rail, its anchors and the pace come from the package.

const CLIP := "eva_translate"
const TORSO := "spine_03"
const HEAD := "head"
const EYE_AHEAD_OF_HEAD_M := 0.3
const SWING_S := 1.4
const UPRIGHT_ABOVE_RAIL_M := 0.2
const STICK_MOVES := 0.3
const AT_GOAL_M := 0.02
const SLACK_M := 0.15

var ops
var swing := 0.0
var moving := 0                      # +1 toward the bow, -1 toward the hatch, 0 still
var goal_x = null                    # float while the hands go to an anchor by themselves
var clip_to_body := Transform3D(Basis(Vector3.RIGHT, -PI * 0.5), Vector3(0, 0.6, 0.5))
var _head_along_the_rail := Vector3(0, 0.3, 0.6)
var _x := 0.0
var _from := Transform3D()
var _gripping := false
var _then := Callable()

func _init(o) -> void:
	ops = o
	if ops.suit_model_ok and ops.suit_rig.has(CLIP):
		clip_to_body = _bone_in("eva_float", TORSO) * _bone_in(CLIP, TORSO).affine_inverse()
		_head_along_the_rail = _bone_in(CLIP, HEAD).origin

## Where a clip's first frame holds a bone, in the suit's own frame.
func _bone_in(clip: String, name: String) -> Transform3D:
	var rig: WfCharacterRig = ops.suit_rig
	var skeleton := rig.model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	rig.anim.play(clip)
	rig.anim.seek(0.0, true)
	var bone := skeleton.get_bone_global_pose(skeleton.find_bone(name)).orthonormalized()
	var node: Node = skeleton
	var placed := Transform3D.IDENTITY
	while node != rig:
		placed = (node as Node3D).transform * placed
		node = node.get_parent()
	rig.anim.stop()
	rig.current = ""
	return (placed * bone).orthonormalized()

func on() -> bool:
	return _gripping or swing > 0.0

func settled() -> bool:
	return _gripping and swing >= 1.0

func swinging_upright() -> bool:
	return on() and not _gripping

func can_take() -> bool:
	return ops.suit.held and (on() or _anchor_of(ops.hold_id) != {})

func basis() -> Basis:
	var up: Vector3 = ops.world.rail_up
	return Basis(up.cross(Vector3.RIGHT), up, Vector3.RIGHT)

func eye_point(standing: Vector3) -> Vector3:
	var lying := Transform3D(basis(), rail_point()) * (_head_along_the_rail + Vector3.BACK * EYE_AHEAD_OF_HEAD_M)
	return standing.lerp(lying, smoothstep(0.0, 1.0, swing))

func rail_point() -> Vector3:
	return _point(_x)

func _point(x: float) -> Vector3:
	return Vector3(x, 0, 0) + ops.world.rail_up * float(ops.pkg["ship"]["route"]["rail_radius_m"])

func upright_frame() -> Transform3D:
	return Transform3D(basis(), rail_point() + ops.world.rail_up * UPRIGHT_ABOVE_RAIL_M)

func _along_frame() -> Transform3D:
	return Transform3D(basis(), rail_point()) * clip_to_body.affine_inverse()

func _anchor_of(id: String) -> Dictionary:
	return ops.world.hold_by_id(id) if id.begins_with("ANC_") else {}

func take() -> bool:
	if _gripping:
		return true
	var anchor := _anchor_of(ops.hold_id)
	if not ops.suit.held or anchor.is_empty():
		return false
	_x = (anchor["p"] as Vector3).x
	_from = ops.suit_frame()
	_gripping = true
	_then = Callable()
	return true

## Already lying along the rail at the held anchor.
func settle_at_the_anchor() -> void:
	if take():
		swing = 1.0
		ops.place_suit(_along_frame())

func go_to(x: float) -> void:
	if take():
		goal_x = x

## Swing upright, then do `then`; at once where the body is not on the rail.
func let_go(then: Callable) -> void:
	if not on():
		then.call()
		return
	_from = upright_frame()
	_gripping = false
	goal_x = null
	moving = 0
	_then = then

func drop() -> void:
	_gripping = false
	swing = 0.0
	goal_x = null
	moving = 0
	_then = Callable()
	ops.suit.carried_to = null

func step(stick: float, dt: float) -> void:
	if not on():
		return
	if not ops.suit.held:
		drop()
		return
	swing = move_toward(swing, 1.0 if _gripping else 0.0, dt / SWING_S)
	moving = 0
	if swing <= 0.0:
		var then := _then
		drop()
		if then.is_valid():
			then.call()
		return
	if settled():
		_move(stick, dt)
	ops.suit.hold_anchor = rail_point()
	var frame := _from.interpolate_with(_along_frame(), smoothstep(0.0, 1.0, swing))
	ops.suit.carried_to = frame * Transform3D(Basis.IDENTITY, ops.body_offset())

func _move(stick: float, dt: float) -> void:
	if absf(stick) > STICK_MOVES:
		goal_x = null
	elif goal_x != null:
		stick = signf(goal_x - _x)
	if absf(stick) <= STICK_MOVES:
		return
	if ops.suit.carried_to != null and ops.suit.global_position.distance_to((ops.suit.carried_to as Transform3D).origin) > SLACK_M:
		goal_x = null
		ops.say("Something stands in your way here. Let go (%s) and fly round it." % ops.key("evaops.grab"), false)
		return
	var run := _run()
	var step_m := float(ops.pkg["rules"]["rail_pace_m_s"]) * dt * (1.0 if goal_x != null else clampf(absf(stick), 0.0, 1.0))
	var was := _x
	_x = move_toward(_x, goal_x if goal_x != null else (run[1] if stick > 0.0 else run[0]), step_m)
	moving = int(signf(_x - was))
	_tell_the_anchor()
	if goal_x != null and absf(goal_x - _x) < AT_GOAL_M:
		goal_x = null

## The runs forward and aft of the hatch lie on one line: where that rail begins and ends.
func _run() -> Array:
	var ends: Array = ops.pkg["ship"]["route"]["runs"].values()
	return [ends.map(func(run): return float(run[0])).min(), ends.map(func(run): return float(run[1])).max()]

func _tell_the_anchor() -> void:
	var nearest := {}
	for h in ops.world.holds:
		if str(h["id"]).begins_with("ANC_") and (nearest.is_empty() or absf(h["p"].x - _x) < absf(nearest["p"].x - _x)):
			nearest = h
	if nearest.is_empty() or nearest["id"] == ops.hold_id or absf(nearest["p"].x - _x) > SLACK_M:
		return
	ops.hold_id = nearest["id"]
	ops.took_hold(nearest)
