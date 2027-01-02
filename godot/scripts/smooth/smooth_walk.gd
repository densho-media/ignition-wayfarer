class_name WfSmoothWalk
extends RefCounted
## The walk's picture between two physics steps (docs/SMOOTH_PICTURE.md). The body and its colliders lie still in the ring's index pose while only
## the drawn ring turns, so the body, the view's upright and the rings' angles are each drawn between their own last two values.

const RING_JUMPS_FROM_RAD := 0.1

var at := Vector3.ZERO               # the body's middle, index pose
var upright := Basis.IDENTITY        # the view's reference frame there
var along_line_m := 0.0
var _host: WfExcursion
var _place := WfSmoothPose.new()     # the body's place with the view's upright
var _attitude := WfSmoothPose.new()
var _along_before_m := 0.0
var _line: WfLine = null
var _angles_before := {}
var _angles_now := {}
var _angles_in_step := -1
var _carried := WfSmoothNodes.new()
var _shown_angles := {}

func _init(host: WfExcursion) -> void:
	_host = host

## At the end of every physics step.
func take(step_s: float) -> void:
	_place.take(_place_now(), step_s)
	_attitude.take(_attitude_now(), step_s)
	_carried.take(_who_and_what_moves(), step_s)
	for id in _host.frames:
		_angles_now[id] = _host.frames[id]["angle"]

## At the beginning, before anything turns or slides.
func remember() -> void:
	_along_before_m = _host.ls
	_line = _host.line
	_angles_in_step = Engine.get_physics_frames()
	for id in _host.frames:
		_angles_before[id] = _host.frames[id]["angle"]

## Before a picture.
func draw() -> void:
	var live := _place_now()
	var place := _place.drawn(live)
	at = place.origin
	upright = place.basis.orthonormalized()
	along_line_m = lerpf(_along_before_m, _host.ls, _share()) if place != live and _line == _host.line else _host.ls
	_turn_the_rings()
	_carried.draw()

func up() -> Vector3:
	return upright.y

## A frame that belongs to the body as the physics has it, moved to where the body is drawn.
func moved(model: Transform3D) -> Transform3D:
	var live := _attitude_now()
	return _attitude.drawn(live) * live.affine_inverse() * model

func _share() -> float:
	return WfSmoothPose.share_of_the_step(_angles_in_step)

func _place_now() -> Transform3D:
	return Transform3D(_host.ref_basis(), _host.actor.global_position)

func _attitude_now() -> Transform3D:
	if _host.move != "WALK":
		return _host.actor.global_transform.orthonormalized()
	var above := _host.loco.deck_up()
	var ahead := _host.loco.heading
	return Transform3D(Basis(above.cross(ahead), above, ahead).orthonormalized(), _host.actor.global_position)

func _turn_the_rings() -> void:
	var share := _share()
	for id in _host.frames:
		if id == "STATIONARY":
			continue
		var frame: Dictionary = _host.frames[id]
		var turned := angle_difference(float(_angles_before.get(id, frame["angle"])), frame["angle"])
		var jumps: bool = absf(turned) > RING_JUMPS_FROM_RAD or frame["angle"] != _angles_now.get(id)
		frame["drawn_angle"] = frame["angle"] if jumps else float(frame["angle"]) - turned * (1.0 - share)
		if _shown_angles.get(id) != frame["drawn_angle"]:
			_shown_angles[id] = frame["drawn_angle"]
			frame["node"].basis = Basis(frame["axis"], frame["drawn_angle"])
			WfShipSkin.turn(id, frame["drawn_angle"] * frame["axis"].x)

## The rings as they stand now, after a start or where time was set.
func turn_the_rings_at_once() -> void:
	for id in _host.frames:
		_angles_before[id] = _host.frames[id]["angle"]
		_angles_now[id] = _host.frames[id]["angle"]
	_turn_the_rings()

func _who_and_what_moves() -> Array:
	var moves: Array = [_host.station_root] + _host.boom_movers.map(func(stage): return stage[0])
	for leaves: Dictionary in [_host.closures, _host.circ_doors]:
		for leaf: Dictionary in leaves.values():
			if leaf["value"] != leaf["target"] and leaf["node"] != null:
				moves.append(leaf["node"])
	if _host.mentor != null:
		moves.append_array(_host.mentor.people())
		moves.append_array(_host.mentor.lessons.values().filter(func(lesson): return lesson is WfWeightLesson and lesson.ball != null).map(func(lesson): return lesson.ball))
	return moves.filter(func(node): return is_instance_valid(node) and node.is_inside_tree())
