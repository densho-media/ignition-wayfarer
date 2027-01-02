class_name WfSmoothOutsidePart
extends WfResponseOutside
## Outside at steady speed: the astronaut and the drone fly and turn the view; the rings turn; a jump of place.

const WATCHED_S := 1.0
const JUMP_NEAR_M := 1.0
const JUMP_M := 40.0

func _all_controls(who: String, flies: String) -> void:
	var steady := _check as WfSmoothCheck
	_flies = flies
	_view = WfResponseView.new(_ops.get_global_transform_interpolated, _ops.suit_vis if flies == "suit" else _ops.drone_vis)
	var H := WfResponseHand
	await _in_the_open("%s, fly" % who, ["keys", [H.key("evaops.fwd")]], "way", 5.0, 1.0)
	await _in_the_open("%s, turn the view" % who, ["gamepad", [H.pad_stick("right", Vector2.RIGHT)]], "look", 1.5, 0.5)
	for id in _ops.rings:
		steady.watch({id: func(): return (_ops.rings[id]["node"] as Node3D).global_transform})
		await steady.watch_for(WATCHED_S)
		steady.keep_turning("Rings, %s" % who, id)
	var figure := func(): return _view._against_the_scenery(_view.figure)
	var from: Vector3 = figure.call().origin
	steady.watch({"figure": figure})
	_jump.call_deferred()
	await steady.watch_for(WATCHED_S)
	steady.keep_a_jump("Jump of place, %s" % who, "figure", from, figure.call().origin, JUMP_NEAR_M)

func _jump() -> void:
	var body: RigidBody3D = _ops.get(_flies)
	_ops._set_body(body, body.global_transform.translated(Vector3.RIGHT * JUMP_M), Vector3.ZERO, Vector3.ZERO)
