class_name WfSmoothWalkPart
extends WfResponseWalk
## On ring A's deck and weightless in the trunk, at steady speed; the rings turning past the trunk; a jump of place.

const WATCHED_S := 1.0
const JUMP_NEAR_M := 1.0
const FLOATS_CLEAR_S := 9.0
const LOOK_PX_PER_S := 180.0

func _everything_on_the_deck() -> void:
	var steady := _check as WfSmoothCheck
	_choose_a_corridor()
	var H := WfResponseHand
	await _on_the_deck("Walk", ["keys", [H.key("player.move_forward")]], "way", 2.0, 0.5)
	await _on_the_deck("Run", ["keys", [H.key("exc.run"), H.key("player.move_forward")]], "way", 2.0, 0.5)
	_walk.view_out = false
	await _on_the_deck("Look round", ["mouse", [H.mouse_drag(Vector2(LOOK_PX_PER_S * steady.seconds_per_picture, 0))]], "look", 1.5, 0.5)
	_walk.view_out = true
	steady.watch({"ring A": func(): return _walk.frames[_walk.ring_ids[0]]["node"].global_transform, "ring B": func(): return _walk.frames[_walk.ring_ids[1]]["node"].global_transform})
	await steady.watch_for(WATCHED_S)
	steady.keep_turning("Rings", "ring A")
	steady.keep_turning("Rings", "ring B")
	await _jump_back_to_the_ladder(steady)
	await _float_along_the_trunk(steady)

func _jump_back_to_the_ladder(steady: WfSmoothCheck) -> void:
	var figure := func(): return _view._against_the_scenery(_walk.body_vis)
	await steady.wait(WATCHED_S)
	var from: Vector3 = figure.call().origin
	steady.watch({"figure": figure})
	_walk.training_reset.call_deferred()
	await steady.watch_for(WATCHED_S)
	steady.keep_a_jump("Jump of place in the walk", "figure", from, figure.call().origin, JUMP_NEAR_M)

func _float_along_the_trunk(steady: WfSmoothCheck) -> void:
	_speak_to("keys")
	_walk.actor.release()
	var rail: WfLine = _walk.lines["BOARD"]
	_walk.enter_line("BOARD", rail.nearest_s(FLOAT_PAST) + FREE_WAY_M)
	await steady.wait(SETTLED_S)
	_look_along(-rail.tangent(_walk.ls))
	await steady.wait(TURNED_S)
	steady.hand.press([WfResponseHand.key("exc.jump")])
	await steady.wait(TAP_S)
	steady.hand.release()
	await steady.wait(FLOATS_CLEAR_S)
	if _walk.move != "FLOAT":
		steady.fails.append("nobody floats after the push (%s)" % _walk.move)
	steady.watch({"figure": func(): return _view._against_the_scenery(_walk.body_vis), "camera": func(): return _view._against_the_scenery(_walk.camera)})
	await steady.watch_for(WATCHED_S)
	for what in ["figure", "camera"]:
		steady.keep_moving_along("Float free", what)
