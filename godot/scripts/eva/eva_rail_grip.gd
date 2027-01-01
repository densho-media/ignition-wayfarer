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
var _blocked_toward := 0.0
var hand_speed_m_s := 0.0
var _then := Callable()
var _path: WfHandPath = null         # the way through the airlock, where the visitor came through it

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
	if _on_the_path(_x):
		return _path.basis(_x)
	return _basis_outside()

func _basis_outside() -> Basis:
	var up: Vector3 = ops.world.rail_up
	return Basis(up.cross(Vector3.RIGHT), up, Vector3.RIGHT)

func place() -> float:
	return _x

func follow(path: WfHandPath) -> void:
	_path = path

func _on_the_path(x: float) -> bool:
	return _path != null and _path.leads(x)

static func place_of(hold: Dictionary) -> float:
	return float(hold.get("u", (hold["p"] as Vector3).x))

## Where a hand of the rail clip, which knows only a straight rail, grips this one.
func bend(hand: Transform3D) -> Transform3D:
	var straight := Transform3D(basis(), rail_point())
	var local := straight.affine_inverse() * hand
	var there := _x + local.origin.z
	var on_the_bend := Transform3D(_path.basis(there), _point(there)) if _on_the_path(there) else Transform3D(_basis_outside(), _point(there))
	return on_the_bend * Transform3D(local.basis, Vector3(local.origin.x, local.origin.y, 0.0))

func bends_here() -> bool:
	return _path != null and _x < _path.joins_u + 1.0

func eye_point(standing: Vector3) -> Vector3:
	var lying := Transform3D(basis(), rail_point()) * (_head_along_the_rail + Vector3.BACK * EYE_AHEAD_OF_HEAD_M)
	return standing.lerp(lying, smoothstep(0.0, 1.0, swing))

func rail_point() -> Vector3:
	return _point(_x)

func _point(x: float) -> Vector3:
	if _on_the_path(x):
		return _path.point(x)
	return Vector3(x, 0, 0) + ops.world.rail_up * float(ops.pkg["ship"]["route"]["rail_radius_m"])

func upright_frame() -> Transform3D:
	return Transform3D(basis(), rail_point() + ops.world.rail_up * UPRIGHT_ABOVE_RAIL_M)

func _along_frame() -> Transform3D:
	return Transform3D(basis(), rail_point()) * clip_to_body.affine_inverse()

func _anchor_of(id: String) -> Dictionary:
	return ops.world.hold_by_id(id) if id.begins_with("ANC_") or id in WfAirlockPassage.HOLDS else {}

func take() -> bool:
	if _gripping:
		return true
	var anchor := _anchor_of(ops.hold_id)
	if not ops.suit.held or anchor.is_empty():
		return false
	_x = place_of(anchor)
	_from = ops.suit_frame()
	_gripping = true
	_then = Callable()
	return true

## Already lying along the rail at the held anchor.
func settle_at_the_anchor() -> void:
	if take():
		swing = 1.0
		ops.place_suit(_along_frame())

func settle_at(x: float) -> void:
	if take():
		swing = 1.0
		_x = x
		ops.place_suit(_along_frame())
		ops.suit.hold_anchor = rail_point()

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
	_blocked_toward = 0.0
	hand_speed_m_s = 0.0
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
	hand_speed_m_s = 0.0
	if absf(stick) > STICK_MOVES:
		goal_x = null
	elif goal_x != null:
		stick = signf(goal_x - _x)
	if absf(stick) <= STICK_MOVES:
		_blocked_toward = 0.0
		return
	if _something_in_the_way(signf(stick)):
		goal_x = null
		ops.say("Something stands in your way here. Move back along the rail, or let go (%s) and fly round it." % ops.key("evaops.grab"), false)
		return
	var run := _run()
	if _path != null and goal_x == null:
		ops.airlock.at_the_end_of(run, stick)
	var step_m := float(ops.pkg["rules"]["rail_pace_m_s"]) * dt * (1.0 if goal_x != null else clampf(absf(stick), 0.0, 1.0))
	var was := _x
	_x = move_toward(_x, goal_x if goal_x != null else (run[1] if stick > 0.0 else run[0]), step_m)
	moving = int(signf(_x - was))
	hand_speed_m_s = absf(_x - was) / dt
	_tell_the_anchor()
	if goal_x != null and absf(goal_x - _x) < AT_GOAL_M:
		goal_x = null

func body_hangs_back() -> bool:
	return ops.suit.carried_to != null and ops.suit.global_position.distance_to((ops.suit.carried_to as Transform3D).origin) > SLACK_M

func lies_along_the_rail() -> bool:
	return settled() and not body_hangs_back()

## The body hangs back where a part of the ship holds it: that way stays closed until the stick is let go, the way back is free.
func _something_in_the_way(toward: float) -> bool:
	var hangs_back := body_hangs_back()
	if hangs_back and _blocked_toward == 0.0:
		_blocked_toward = toward
	elif not hangs_back and toward != _blocked_toward:
		_blocked_toward = 0.0
	return toward == _blocked_toward

## The runs forward and aft of the hatch lie on one line: where that rail begins and ends.
func _run() -> Array:
	if _path != null:
		return ops.airlock.run()
	var ends: Array = ops.pkg["ship"]["route"]["runs"].values()
	return [ends.map(func(run): return float(run[0])).min(), far_end()]

func far_end() -> float:
	return ops.pkg["ship"]["route"]["runs"].values().map(func(run): return float(run[1])).max()

func _tell_the_anchor() -> void:
	var nearest := {}
	for h in ops.world.holds:
		if (str(h["id"]).begins_with("ANC_") or h["id"] in WfAirlockPassage.HOLDS) \
				and (nearest.is_empty() or absf(place_of(h) - _x) < absf(place_of(nearest) - _x)):
			nearest = h
	if nearest.is_empty() or nearest["id"] == ops.hold_id or absf(place_of(nearest) - _x) > SLACK_M:
		return
	ops.hold_id = nearest["id"]
	ops.took_hold(nearest)
